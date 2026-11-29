"""Turning VPNs on and off, shared by the window, the tray icon and the command line.

With the "one VPN at a time" setting (default), turning one VPN on first turns the
others off: two tunnels that both want all traffic would fight over the routes.
"""

from . import ortak, windscribe, wireguard
from .ortak import KomutHatasi


def _tek_vpn() -> bool:
    return bool(ortak.ayar_oku().get("tek_vpn", True))


def _wireguardlari_kapat(haric: str = "") -> None:
    if not wireguard.nm_var():
        return
    for b in wireguard.aktif_olanlar():
        if b["ad"] != haric:
            wireguard.kapat(b["ad"])


def windscribe_ac(konum: str | None = None) -> None:
    if _tek_vpn():
        _wireguardlari_kapat()
    if konum is None:
        konum = ortak.ayar_oku().get("windscribe_konum", "")
    windscribe.baglan(konum)


def windscribe_kapat() -> None:
    windscribe.kes()


def wg_ac(ad: str) -> None:
    ayar = ortak.ayar_oku()
    ayar["son_wg"] = ad
    ortak.ayar_yaz(ayar)
    if _tek_vpn():
        _wireguardlari_kapat(haric=ad)
        if windscribe.kurulu():
            d = windscribe.durum()
            if d["hazir"] and d["durum"] in ("bagli", "baglaniyor"):
                windscribe.kes()
    wireguard.ac(ad)


def wg_kapat(ad: str) -> None:
    wireguard.kapat(ad)


def windscribe_degistir() -> bool:
    """Açıksa kapatır, kapalıysa açar (uygulama kapalıysa onu da başlatır). Dönen: sonra açık mı."""
    if not windscribe.kurulu():
        raise KomutHatasi("Windscribe is not installed")
    d = windscribe.durum()
    if d["hazir"] and d["durum"] in ("bagli", "baglaniyor"):
        windscribe_kapat()
        return False
    windscribe_ac()
    return True


def wg_degistir(ad: str = "") -> tuple[str, bool]:
    """Verilen (yoksa son kullanılan, o da yoksa ilk) WireGuard bağlantısını açar/kapatır."""
    liste = wireguard.baglantilar()
    if not liste:
        raise KomutHatasi("no WireGuard connections")
    adlar = [b["ad"] for b in liste]
    son = ortak.ayar_oku().get("son_wg", "")
    ad = ad or (son if son in adlar else adlar[0])
    if ad not in adlar:
        raise KomutHatasi(f"no WireGuard connection named {ad}")
    if next(b for b in liste if b["ad"] == ad)["aktif"]:
        wg_kapat(ad)
        return ad, False
    wg_ac(ad)
    return ad, True


def hepsini_kapat() -> None:
    _wireguardlari_kapat()
    if windscribe.kurulu():
        d = windscribe.durum()
        if d["hazir"] and d["durum"] in ("bagli", "baglaniyor"):
            windscribe.kes()


def ozet(windscribe_sor: bool = True) -> dict:
    """Tepsi ve komut satırı için toplu durum. windscribe_sor=False ise Windscribe'a hiç sorulmaz."""
    sonuc = {"windscribe": windscribe.durum() if windscribe.kurulu() and windscribe_sor else None,
             "wireguard": []}
    if wireguard.nm_var():
        try:
            sonuc["wireguard"] = [{k: b[k] for k in ("ad", "aktif", "dns")} for b in wireguard.baglantilar()]
        except KomutHatasi:
            pass
    return sonuc
