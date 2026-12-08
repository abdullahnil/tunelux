"""Windscribe: the official app does the VPN work; Tunelux only drives it through
windscribe-cli (shipped with the Windscribe app).

windscribe-cli starts the Windscribe app when it is not running. So Tunelux never asks
it anything unless the app is already running (checked from the process list) or the
user has just pressed a button: closing Windscribe keeps it closed.
"""

import json
import os
import platform
import shutil
import subprocess
from pathlib import Path

from . import ortak
from .ortak import KomutHatasi, calistir

KONUM_ONBELLEGI = ortak.DURUM_KLASORU / "windscribe-konumlar.json"

_ADAYLAR = ("/opt/windscribe/windscribe-cli", "/usr/bin/windscribe-cli", "/usr/local/bin/windscribe-cli")


def cli() -> str | None:
    for yol in _ADAYLAR:
        if os.access(yol, os.X_OK):
            return yol
    return shutil.which("windscribe-cli")


def kurulu() -> bool:
    return cli() is not None


def calisiyor() -> bool:
    """Windscribe uygulaması açık mı (windscribe-cli'ye dokunmadan, işlem listesinden)."""
    return subprocess.run(["pgrep", "-x", "Windscribe"], capture_output=True).returncode == 0


def durum() -> dict:
    """windscribe-cli status çıktısını sözlüğe çevirir.

    Dönen anahtarlar: hazir (uygulamaya ulaşılabildi mi), giris, baglanti, durum
    ("bagli" | "baglaniyor" | "kesiliyor" | "kapali" | "hata"), konum, protokol, ip, firewall, hata.
    """
    sonuc = {"hazir": False, "durum": "kapali", "konum": "", "protokol": "", "ip": "",
             "firewall": "", "giris": "", "hata": ""}
    yol = cli()
    if not yol:
        sonuc["hata"] = "not-installed"
        return sonuc
    if not calisiyor():
        sonuc["hata"] = "not-running"   # uygulama kapalıysa VPN de kapalıdır; uygulamayı başlatma
        return sonuc
    try:
        cikti = calistir([yol, "status"], zaman_asimi=8)
    except KomutHatasi as e:
        sonuc["hata"] = str(e)   # çoğunlukla: Windscribe uygulaması çalışmıyor
        return sonuc
    alanlar = {}
    for satir in cikti.splitlines():
        if ":" in satir:
            anahtar, deger = satir.split(":", 1)
            alanlar[anahtar.strip().lower()] = deger.strip()
    sonuc["hazir"] = True
    sonuc["giris"] = alanlar.get("login", "")
    baglanti = alanlar.get("connection", "")
    if baglanti.startswith("Connected to "):
        sonuc["durum"], sonuc["konum"] = "bagli", baglanti.removeprefix("Connected to ")
    elif baglanti.startswith("Connecting to "):
        sonuc["durum"], sonuc["konum"] = "baglaniyor", baglanti.removeprefix("Connecting to ")
    elif baglanti.startswith("Disconnecting"):
        sonuc["durum"] = "kesiliyor"
    elif baglanti.startswith("Error"):
        sonuc["durum"], sonuc["hata"] = "hata", baglanti.removeprefix("Error:").strip()
    sonuc["protokol"] = alanlar.get("protocol", "")
    sonuc["ip"] = alanlar.get("ip", "").split(" (")[0]
    sonuc["firewall"] = alanlar.get("firewall", "")
    return sonuc


def baglan(konum: str = "") -> None:
    """Bağlanma isteğini gönderir ve beklemeden döner (-n)."""
    komut = [cli() or "windscribe-cli", "connect", "-n"]
    if konum:
        komut.append(konum)
    calistir(komut, zaman_asimi=15)


def kes() -> None:
    calistir([cli() or "windscribe-cli", "disconnect"], zaman_asimi=30)


def konumlar() -> list[dict]:
    """[{"ad": "Istanbul - Lygos", "bolge": "Turkey", "kullanilabilir": bool, "pro": bool}, ...]

    windscribe-cli connect bir şehir ya da takma ad kabul eder; "ad" doğrudan verilebilecek
    en belirgin parçadır (takma ad).
    """
    yol = cli()
    if not yol:
        return []
    if not calisiyor():
        try:
            return json.loads(KONUM_ONBELLEGI.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
    sonuc = []
    for satir in calistir([yol, "locations"], zaman_asimi=15).splitlines():
        satir = satir.strip()
        if not satir:
            continue
        etiketler = []
        while satir.endswith(")") and " (" in satir:
            satir, etiket = satir.rsplit(" (", 1)
            etiketler.append(etiket.rstrip(")"))
        parcalar = [p.strip() for p in satir.split(" - ")]
        if parcalar[0] == "Best Location":
            continue
        sonuc.append({
            "bolge": parcalar[0],
            "sehir": parcalar[1] if len(parcalar) > 1 else parcalar[0],
            "takma": parcalar[-1],
            "etiket": " - ".join(parcalar[1:]) or parcalar[0],
            "kullanilabilir": "Disabled" not in etiketler,
            "pro": "Pro" in etiketler,
        })
    if sonuc:
        KONUM_ONBELLEGI.parent.mkdir(parents=True, exist_ok=True)
        KONUM_ONBELLEGI.write_text(json.dumps(sonuc, ensure_ascii=False), encoding="utf-8")
    return sonuc


# ---------- kurulum (Windscribe'ın kendi GitHub sürümlerinden, kurulum/windscribe.sh) ----------

def kurulabilir() -> bool:
    """kurulum/windscribe.sh bu sistemde çalışır mı (paket yöneticisi ve işlemci)."""
    mimari = platform.machine()
    if mimari not in ("x86_64", "aarch64", "arm64"):
        return False
    try:
        alanlar = dict(s.split("=", 1) for s in Path("/etc/os-release").read_text().splitlines() if "=" in s)
    except OSError:
        return False
    kimlik = (alanlar.get("ID", "") + " " + alanlar.get("ID_LIKE", "")).replace('"', "").split()
    if shutil.which("dnf") and {"fedora", "rhel", "centos"} & set(kimlik):
        return True
    if shutil.which("zypper") and {"suse", "opensuse"} & set(kimlik):
        return True
    if shutil.which("apt-get") and {"debian", "ubuntu"} & set(kimlik):
        return True
    return bool(shutil.which("pacman") and "arch" in kimlik and mimari == "x86_64")


def kur() -> None:
    """Resmi Windscribe uygulamasını indirir, SHA-256'sını denetler ve kurar (parola istenir)."""
    ortak.kurulum_betigi("windscribe")


# ---------- yerel ağ (yazıcı, NAS, TV) Windscribe açıkken ----------
# windscribe-cli bu ayarı sunmaz; yardımcı servis Windscribe'ın güvenlik duvarına yalnızca
# bilgisayarın bulunduğu yerel ağlar için izin ekler (/etc/tunelux/windscribe-yerel).
YEREL_ISARETI = "windscribe-yerel"


def yerel_izin_acik() -> bool:
    return ortak.isaret_var(YEREL_ISARETI)


def yerel_izin_ayarla(acik: bool) -> None:
    ortak.isaret_ayarla(YEREL_ISARETI, acik)
