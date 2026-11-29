"""Windscribe: the official app does the VPN work; Tunelux only drives it through
windscribe-cli (shipped with the Windscribe app). The Windscribe app must be running.
"""

import os
import shutil

from .ortak import KomutHatasi, calistir

_ADAYLAR = ("/opt/windscribe/windscribe-cli", "/usr/bin/windscribe-cli", "/usr/local/bin/windscribe-cli")


def cli() -> str | None:
    for yol in _ADAYLAR:
        if os.access(yol, os.X_OK):
            return yol
    return shutil.which("windscribe-cli")


def kurulu() -> bool:
    return cli() is not None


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
    return sonuc
