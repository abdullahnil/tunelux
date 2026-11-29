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
    if _tek_vpn():
        _wireguardlari_kapat(haric=ad)
        if windscribe.kurulu():
            d = windscribe.durum()
            if d["hazir"] and d["durum"] in ("bagli", "baglaniyor"):
                windscribe.kes()
    wireguard.ac(ad)


def wg_kapat(ad: str) -> None:
    wireguard.kapat(ad)


def ozet() -> dict:
    """Tepsi ve komut satırı için toplu durum."""
    sonuc = {"windscribe": windscribe.durum() if windscribe.kurulu() else None, "wireguard": []}
    if wireguard.nm_var():
        try:
            sonuc["wireguard"] = [{k: b[k] for k in ("ad", "aktif", "dns")} for b in wireguard.baglantilar()]
        except KomutHatasi:
            pass
    return sonuc
