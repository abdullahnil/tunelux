"""Uygulama, tepsi simgesi ve komut satırının ortak kullandığı ayarlar ve yardımcılar."""

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

SURUM = "0.12.0"
UYGULAMA_KIMLIGI = "io.github.abdullahnil.Tunelux"
UYUM_SERVISI = "tunelux-tailscale-uyum.service"
EKLENTI = "tunelux@abdullahnil.github.io"   # GNOME Shell üst çubuk göstergesi

_config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
_state = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")

AYAR_DOSYASI = _config / "tunelux" / "ayar.json"
WG_KLASORU = _config / "tunelux" / "wireguard"     # içe aktarılan .conf dosyalarının kopyaları
DURUM_KLASORU = _state / "tunelux"

VARSAYILAN_AYAR = {
    "dil": "auto",          # "auto" | "en" | "tr"
    "tepsi": True,          # üst çubukta simge gösterilsin mi
    "guncelleme_kontrol": True,  # günde bir kez yeni sürüm denetlensin mi
    "tek_vpn": True,        # bir VPN açılınca diğerleri kapansın mı
    "windscribe_konum": "", # boşsa Windscribe'ın son kullandığı konum
    "son_wg": "",           # dash'teki "WireGuard aç/kapat" kısayolunun kullanacağı bağlantı
    "son_vpn": "",          # "windscribe" | "wg" | "warp": güç düğmesi her şey kapalıyken bunu açar
    "panel_konum": "sag",   # üst çubukta yeri: "sol" | "orta" | "sag"
    # "vpn_sirasi": ["ws", "wg", "cf"]  ana sayfadaki ve kapsüldeki sıra (kayit.py; yoksa varsayılan sıra)
    # "panel_sayi": 0                   kapsülde en fazla kaç VPN, 0 = hepsi (kayit.py)
    "panel_gorunum": "simge",  # üst çubuk: "simge" (kapsül, sade simgeler) | "yazi" (kapsül, WS/WG) | "tek" (tek simge)
    "warp": {},             # {"mod": "warp"|"doh"|"proxy", "aile": "off"|"malware"|"full", "protokol": "auto"|"MASQUE"|"WireGuard"}
    "wg": {},               # bağlantı adı → {"dns": seçim, "nextdns": profil, "ozel": "1.1.1.1 ...", "dot": bool}
}


def _atomik_yaz(dosya: Path, veri, kip: int = 0o644) -> None:
    dosya.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=dosya.parent, delete=False, encoding="utf-8") as f:
        if isinstance(veri, str):
            f.write(veri)
        else:
            json.dump(veri, f, ensure_ascii=False, indent=2)
        gecici = f.name
    os.chmod(gecici, kip)
    os.replace(gecici, dosya)


def ayar_oku() -> dict:
    ayar = json.loads(json.dumps(VARSAYILAN_AYAR))
    try:
        ayar.update(json.loads(AYAR_DOSYASI.read_text(encoding="utf-8")))
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    return ayar


def ayar_yaz(ayar: dict) -> None:
    _atomik_yaz(AYAR_DOSYASI, ayar)


def dosya_yaz_gizli(dosya: Path, metin: str) -> None:
    """Özel anahtar içeren dosyaları yalnızca kullanıcının okuyabileceği şekilde yazar."""
    dosya.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    _atomik_yaz(dosya, metin, kip=0o600)


class KomutHatasi(RuntimeError):
    pass


def calistir(komut: list[str], zaman_asimi: float = 30) -> str:
    """Komutu çalıştırır, çıktısını döndürür; başarısız olursa KomutHatasi fırlatır."""
    try:
        r = subprocess.run(komut, capture_output=True, text=True, timeout=zaman_asimi)
    except FileNotFoundError:
        raise KomutHatasi(f"{komut[0]}: not found") from None
    except subprocess.TimeoutExpired:
        raise KomutHatasi(f"{' '.join(komut[:2])}: timed out") from None
    if r.returncode != 0:
        mesaj = (r.stderr or r.stdout).strip().splitlines()
        raise KomutHatasi(mesaj[-1] if mesaj else f"{komut[0]} exited with {r.returncode}")
    return r.stdout


def eklenti_acik() -> bool:
    """GNOME Shell göstergesi açıksa GTK tepsi simgesine gerek yok (iki simge olmasın)."""
    try:
        from gi.repository import Gio
        kaynak = Gio.SettingsSchemaSource.get_default()
        if kaynak is None or kaynak.lookup("org.gnome.shell", True) is None:
            return False
        ayar = Gio.Settings.new("org.gnome.shell")
        if EKLENTI not in ayar.get_strv("enabled-extensions") or ayar.get_boolean("disable-user-extensions"):
            return False
        # açık olarak işaretli ama GNOME Shell henüz yüklememiş olabilir (kurulumdan sonra oturum
        # yeniden açılmadıysa): gerçekten çalışıyor mu, Shell'e bir kez sor
        from gi.repository import GLib
        bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        cevap = bus.call_sync("org.gnome.Shell.Extensions", "/org/gnome/Shell/Extensions",
                              "org.gnome.Shell.Extensions", "GetExtensionInfo",
                              GLib.Variant("(s)", (EKLENTI,)), None, 0, 2000, None)
        bilgi = cevap.unpack()[0]
        return bilgi.get("state") == 1.0   # 1 = ENABLED/ACTIVE
    except Exception:   # noqa: BLE001 — GNOME dışı masaüstleri
        return False


PLASMA_BILESENI = "io.github.abdullahnil.tunelux"   # KDE Plasma paneli için bileşen (plasmoid/)


def plasma_bileseni_acik() -> bool:
    """Tunelux bileşeni bir Plasma paneline eklenmiş mi: o zaman tepsi simgesine gerek yok."""
    dosya = _config / "plasma-org.kde.plasma.desktop-appletsrc"
    try:
        return f"plugin={PLASMA_BILESENI}" in dosya.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False


def ust_cubuk_gostergesi_var() -> bool:
    """GNOME eklentisi ya da Plasma bileşeni çalışıyor mu (tepsi simgesi kenara çekilir)."""
    return eklenti_acik() or plasma_bileseni_acik()


def var_mi(program: str) -> bool:
    return shutil.which(program) is not None


KURULUM_KLASORU = Path(__file__).resolve().parent / "kurulum"


def kurulum_betigi(ad: str) -> None:
    """kurulum/<ad>.sh betiğini yönetici olarak çalıştırır (pkexec parola ister).

    Betiklerin çıkış kodları: 1 root değil, 2 sistem desteklenmiyor, 3 indirme/denetim
    başarısız, 4 paket yöneticisi hata verdi. KomutHatasi'nın iletisi betiğin son satırıdır;
    pkexec'te vazgeçilirse ileti "cancelled" olur.
    """
    betik = KURULUM_KLASORU / f"{ad}.sh"
    try:
        r = subprocess.run(["pkexec", "sh", str(betik)], capture_output=True, text=True, timeout=1800)
    except subprocess.TimeoutExpired:
        raise KomutHatasi("timed out") from None
    if r.returncode in (126, 127) and not r.stderr.strip():
        raise KomutHatasi("cancelled")
    if r.returncode != 0:
        satirlar = [s for s in (r.stderr or r.stdout).strip().splitlines() if s.strip()]
        raise KomutHatasi(satirlar[-1] if satirlar else f"{ad}.sh exited with {r.returncode}")


ISARET_KLASORU = Path("/etc/tunelux")   # yardımcı servisin (tunelux-tailscale-uyum) ayarları


def isaret_var(ad: str) -> bool:
    return (ISARET_KLASORU / ad).exists()


def isaret_ayarla(ad: str, acik: bool) -> None:
    isaretleri_ayarla({ad: acik})


def isaretleri_ayarla(isaretler: dict) -> None:
    """/etc/tunelux/<ad> dosyasını oluşturur ya da siler (yönetici parolası bir kez istenir) ve
    yardımcı servisin çalıştığından emin olur; servis değişikliği birkaç saniye içinde uygular."""
    if not all(re.fullmatch(r"[a-z-]+", ad) for ad in isaretler):
        raise ValueError(isaretler)
    islem = f"mkdir -p {ISARET_KLASORU} && " + " && ".join(
        f"touch {ISARET_KLASORU / ad}" if acik else f"rm -f {ISARET_KLASORU / ad}" for ad, acik in isaretler.items())
    ad = next(iter(isaretler)) if len(isaretler) == 1 else ""
    # servis ayar dosyalarını izlemez: değişikliği hemen uygulaması için USR1
    betik = (f"{islem} && systemctl enable --now {UYUM_SERVISI} && "
             f"systemctl kill --kill-whom=main --signal=USR1 {UYUM_SERVISI}")
    if ad != "tailscale-kapali":
        # servis şimdiye kadar kapalıysa Tailscale uyumu da kapalıydı: öyle kalsın
        betik = (f"systemctl is-active --quiet {UYUM_SERVISI} || "
                 f"{{ mkdir -p {ISARET_KLASORU} && touch {ISARET_KLASORU}/tailscale-kapali; }}; {betik}")
    r = subprocess.run(["pkexec", "sh", "-c", betik], capture_output=True, text=True, timeout=120)
    if r.returncode == 126:
        raise KomutHatasi("cancelled")
    if r.returncode != 0:
        cikti = (r.stderr or r.stdout).strip().splitlines()
        raise KomutHatasi(cikti[-1] if cikti else "pkexec failed")
