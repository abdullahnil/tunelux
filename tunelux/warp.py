"""Cloudflare WARP: the official client (the cloudflare-warp package: the warp-svc service
and warp-cli) does the VPN work; Tunelux drives it through warp-cli, the same way it
drives the Windscribe app through windscribe-cli.

Everything can be done from the window: installing the client from Cloudflare's own
package repository, accepting Cloudflare's terms (the user does this in a dialog;
Tunelux never accepts them on its own), registering, connecting, and the settings
(mode, 1.1.1.1 for Families, tunnel protocol, a WARP+ license key).

warp-cli talks to the warp-svc service over a local socket, so asking for the status
is cheap and starts nothing.
"""

import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

from . import ortak
from .ortak import KomutHatasi, calistir

ARAYUZ = "CloudflareWARP"   # warp-svc'nin tünel arayüzü (tüm trafik kipinde)
SERVIS = "warp-svc.service"
SARTLAR = "https://www.cloudflare.com/application/terms/"
GIZLILIK = "https://www.cloudflare.com/application/privacypolicy/"
VEKIL_PORTU = 40000         # SOCKS5 vekil kipinde warp-svc'nin dinlediği yerel port

# warp-cli, şartların kabul edildiğini kullanıcının kendi veri klasöründe tutar
_veri = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
SARTLAR_DOSYASI = _veri / "warp" / "accepted-tos.txt"

# Tunelux'taki seçim → warp-cli değeri
# tüm trafik (DNS de WARP'tan) | tüm trafik, sistemin kendi DNS'iyle | yalnızca şifreli DNS | SOCKS5 vekil
KIPLER = ("warp", "tunnel_only", "doh", "proxy")
TUNEL_KIPLERI = ("warp", "tunnel_only")          # bunlarda bütün trafik tünele gider
ACIK_DURUMLAR = ("bagli", "baglaniyor", "hata")  # "hata" (Unable): WARP açık ve bağlanmayı deniyor
AILE = ("off", "malware", "full")                # 1.1.1.1 for Families
PROTOKOLLER = ("auto", "MASQUE", "WireGuard")
VARSAYILAN = {"mod": "", "aile": "off", "protokol": "auto"}   # mod "" → zorunlu_dot()'a göre seçilir

LISANS = re.compile(r"^[A-Za-z0-9]{8}-[A-Za-z0-9]{8}-[A-Za-z0-9]{8}$")


def kurulu() -> bool:
    return shutil.which("warp-cli") is not None


def servis_calisiyor() -> bool:
    return subprocess.run(["systemctl", "is-active", "--quiet", SERVIS]).returncode == 0


def sartlar_kabul_edildi() -> bool:
    return SARTLAR_DOSYASI.exists()


_dot_onbellek: list = []


def zorunlu_dot() -> bool:
    """systemd-resolved'da DNS over TLS bütün sistem için zorunlu mu (ör. NextDNS böyle kurulur).

    O zaman WARP'ın "tüm trafik" kipi bağlanamaz: WARP DNS'i kendi yerel sunucusuna (127.0.2.2)
    yönlendirir, resolved ona da TLS ile bağlanmaya çalışır ve WARP'ın bağlantı denetimi
    "DNS Lookup Failed" ile düşer. "tunnel_only" kipi DNS'e dokunmaz, sorun çıkmaz.
    """
    simdi = time.monotonic()
    if _dot_onbellek and simdi - _dot_onbellek[0] < 60:   # pencere her 3 sn'de durum sorar
        return _dot_onbellek[1]
    try:
        cikti = calistir(["resolvectl", "status", "--no-pager"], zaman_asimi=5)
        sonuc = "+DNSOverTLS" in cikti.split("\nLink ", 1)[0]   # yalnızca "Global" bölümü
    except KomutHatasi:
        sonuc = False
    _dot_onbellek[:] = [simdi, sonuc]
    return sonuc


def ayarlar() -> dict:
    a = dict(VARSAYILAN)
    a.update({k: v for k, v in (ortak.ayar_oku().get("warp") or {}).items() if k in VARSAYILAN})
    if a["mod"] not in KIPLER:
        a["mod"] = "tunnel_only" if zorunlu_dot() else "warp"
    return a


def tunel_kipinde() -> bool:
    """WARP açıkken bütün trafik tünele mi gidiyor (yalnızca DNS ya da vekil kipinde gitmez)."""
    return ayarlar()["mod"] in TUNEL_KIPLERI


def _cli(*arg: str, zaman_asimi: float = 15, sartlari_kabul: bool = False) -> str:
    komut = ["warp-cli", "--no-ansi"]
    if sartlari_kabul:
        komut.append("--accept-tos")   # yalnızca kullanıcı şartları pencerede kabul ettiyse
    return calistir(komut + list(arg), zaman_asimi=zaman_asimi)


def durum_ayikla(cikti: str) -> dict:
    """warp-cli status çıktısı → {"durum": "bagli"|"baglaniyor"|"kapali"|"hata", "kayitli": bool, "neden": str}

    Metin biçimi:   Status update: Connected
                    Status update: Disconnected
                    Reason: Manual Disconnection
    Kayıt yoksa:    Status update: Registration Missing ... (ya da "Registration Missing due to: …")
    """
    sonuc = {"durum": "kapali", "kayitli": True, "neden": ""}
    metin = cikti.strip()
    if metin.startswith("{"):          # --json ile çağrılırsa da anlaşılsın
        try:
            metin = json.dumps(json.loads(metin))
        except ValueError:
            pass
    if "Registration Missing" in metin or "RegistrationMissing" in metin:
        sonuc.update(kayitli=False, durum="kapali", neden="registration-missing")
        return sonuc
    durum_satiri = ""
    for satir in metin.splitlines():
        satir = satir.strip()
        if satir.lower().startswith("status update:"):
            durum_satiri = satir.split(":", 1)[1].strip()
        elif satir.lower().startswith("reason:"):
            sonuc["neden"] = satir.split(":", 1)[1].strip()
    if not durum_satiri:
        m = re.search(r'"status"\s*:\s*"(\w+)"', metin) or re.search(r"\b(Connected|Connecting|Disconnected|Unable)\b", metin)
        durum_satiri = m.group(1) if m else ""
    if durum_satiri.startswith("Connected"):
        sonuc["durum"] = "bagli"
    elif durum_satiri.startswith("Connecting"):
        sonuc["durum"] = "baglaniyor"
    elif durum_satiri.startswith("Unable"):
        sonuc["durum"] = "hata"
    return sonuc


def durum() -> dict:
    """Dönen anahtarlar: hazir, durum ("bagli" | "baglaniyor" | "kapali" | "hata"), kayitli, neden,
    hata ("not-installed" | "service-stopped" | "terms" | "not-registered" | başka bir ileti), tunel."""
    sonuc = {"hazir": False, "durum": "kapali", "kayitli": False, "neden": "", "hata": "",
             "tunel": (Path("/sys/class/net") / ARAYUZ).exists(), "mod": ayarlar()["mod"]}
    if not kurulu():
        sonuc["hata"] = "not-installed"
        return sonuc
    if not servis_calisiyor():
        sonuc["hata"] = "service-stopped"
        return sonuc
    if not sartlar_kabul_edildi():
        sonuc["hata"] = "terms"
        return sonuc
    try:
        cikti = _cli("status", zaman_asimi=8)
    except KomutHatasi as e:
        mesaj = str(e)
        sonuc["hata"] = "service-stopped" if "daemon" in mesaj.lower() else mesaj
        return sonuc
    sonuc.update(durum_ayikla(cikti))
    sonuc["hazir"] = sonuc["kayitli"]
    if not sonuc["kayitli"]:
        sonuc["hata"] = "not-registered"
    elif sonuc["durum"] == "hata":
        sonuc["hata"] = sonuc["neden"] or "Unable"
    return sonuc


def hesap() -> str:
    """Hesap türü: "Free", "Limited"/"Unlimited" (WARP+), "Team" … ya da bilinmiyorsa ""."""
    try:
        cikti = _cli("registration", "show", zaman_asimi=10)
    except KomutHatasi:
        return ""
    m = re.search(r"Account type:\s*(.+)", cikti)
    return m.group(1).strip() if m else ""


def kaydol() -> None:
    """Bu cihazı WARP'a kaydeder. Yalnızca kullanıcı Cloudflare'in şartlarını pencerede kabul edince çağrılır."""
    _cli("registration", "new", zaman_asimi=60, sartlari_kabul=True)
    ayarlari_uygula()


def baglan() -> None:
    # Tunelux'taki kip her bağlanışta uygulanır: WARP'ın kendi uygulamasından ya da warp-cli'den
    # değiştirilmişse de pencerede görünen kiple bağlanılsın
    ayarlari_uygula(["mod"])
    _cli("connect", zaman_asimi=20)


def kes() -> None:
    _cli("disconnect", zaman_asimi=20)


def ayar_degistir(**degerler) -> None:
    """Tunelux'taki WARP ayarını kaydeder ve warp-svc'ye uygular."""
    for anahtar, deger in degerler.items():
        izinli = {"mod": KIPLER, "aile": AILE, "protokol": PROTOKOLLER}[anahtar]
        if deger not in izinli:
            raise ValueError(deger)
    ayar = ortak.ayar_oku()
    warp_ayari = dict(ayar.get("warp") or {})
    warp_ayari.update(degerler)
    ayar["warp"] = warp_ayari
    ortak.ayar_yaz(ayar)
    ayarlari_uygula(list(degerler))


def ayarlari_uygula(hangileri: list[str] | None = None) -> None:
    a = ayarlar()
    hangileri = hangileri or list(VARSAYILAN)
    if "mod" in hangileri:
        _cli("mode", a["mod"])
    if "aile" in hangileri:
        _cli("dns", "families", a["aile"])
    if "protokol" in hangileri:
        if a["protokol"] == "auto":
            _cli("tunnel", "protocol", "reset")
        else:
            _cli("tunnel", "protocol", "set", a["protokol"])


def lisans_ekle(anahtar: str) -> None:
    """WARP+ lisans anahtarı (xxxxxxxx-xxxxxxxx-xxxxxxxx) ile kaydı o hesaba bağlar."""
    anahtar = anahtar.strip()
    if not LISANS.match(anahtar):
        raise ValueError(anahtar)
    _cli("registration", "license", anahtar, zaman_asimi=30)


# ---------- kurulum (Cloudflare'in kendi paket deposundan) ----------

_RPM_DEPO = "https://pkg.cloudflareclient.com/cloudflare-warp-ascii.repo"
_ANAHTAR = "https://pkg.cloudflareclient.com/pubkey.gpg"
_APT_ANAHTARLIK = "/usr/share/keyrings/cloudflare-warp-archive-keyring.gpg"

# pkexec ile root olarak çalışır; tek değişken $1 (Debian/Ubuntu sürüm kod adı), aşağıda denetlenir
_KUR_RPM = f"""set -e
curl -fsSL {_RPM_DEPO} -o /etc/yum.repos.d/cloudflare-warp.repo
dnf install -y cloudflare-warp
systemctl enable --now {SERVIS}
"""
_KUR_APT = f"""set -e
curl -fsSL {_ANAHTAR} | gpg --yes --dearmor --output {_APT_ANAHTARLIK}
echo "deb [signed-by={_APT_ANAHTARLIK}] https://pkg.cloudflareclient.com/ $1 main" > /etc/apt/sources.list.d/cloudflare-client.list
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y cloudflare-warp
systemctl enable --now {SERVIS}
"""


def _os_release() -> dict:
    alanlar = {}
    try:
        for satir in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
            if "=" in satir:
                k, v = satir.split("=", 1)
                alanlar[k] = v.strip().strip('"')
    except OSError:
        pass
    return alanlar


def kurulum_yolu() -> str:
    """'rpm' | 'apt' | 'aur' (Arch: Cloudflare paket vermiyor) | '' (desteklenmiyor)"""
    os_ = _os_release()
    kimlik = " ".join((os_.get("ID", ""), os_.get("ID_LIKE", ""))).split()
    if shutil.which("dnf") and any(k in kimlik for k in ("fedora", "rhel", "centos")):
        return "rpm"
    if shutil.which("apt-get") and any(k in kimlik for k in ("debian", "ubuntu")):
        return "apt"
    if shutil.which("pacman") and "arch" in kimlik:
        return "aur"
    return ""


def kur() -> None:
    """İstemciyi Cloudflare'in deposundan kurar ve servisi başlatır (yönetici parolası istenir)."""
    yol = kurulum_yolu()
    if yol == "rpm":
        komut = ["pkexec", "sh", "-c", _KUR_RPM]
    elif yol == "apt":
        os_ = _os_release()
        kod = os_.get("UBUNTU_CODENAME") or os_.get("VERSION_CODENAME", "")
        if not re.fullmatch(r"[a-z]+", kod):
            raise KomutHatasi("unknown Debian/Ubuntu release")
        if not (shutil.which("curl") and shutil.which("gpg")):
            raise KomutHatasi("curl and gpg are needed")
        komut = ["pkexec", "sh", "-c", _KUR_APT, "sh", kod]
    else:
        raise KomutHatasi("unsupported")
    r = subprocess.run(komut, capture_output=True, text=True, timeout=900)
    if r.returncode == 126:
        raise KomutHatasi("cancelled")
    if r.returncode != 0:
        cikti = (r.stderr or r.stdout).strip().splitlines()
        raise KomutHatasi(cikti[-1] if cikti else "the package manager reported an error")


def servisi_baslat() -> None:
    calistir(["pkexec", "systemctl", "enable", "--now", SERVIS], zaman_asimi=120)
