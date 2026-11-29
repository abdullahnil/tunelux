"""Turning VPNs on and off, shared by the window, the tray icon and the command line.

With the "one VPN at a time" setting (default), turning one VPN on first turns the
others off: two tunnels that both want all traffic would fight over the routes.
"""

from . import algila, ortak, windscribe, wireguard
from .ortak import KomutHatasi


def _tek_vpn() -> bool:
    return bool(ortak.ayar_oku().get("tek_vpn", True))


def _wireguardlari_kapat(haric: str = "") -> None:
    if not wireguard.nm_var():
        return
    for b in wireguard.aktif_olanlar():
        if b["ad"] != haric:
            wireguard.kapat(b["ad"])


def _son_vpn(tur: str) -> None:
    ayar = ortak.ayar_oku()
    ayar["son_vpn"] = tur
    ortak.ayar_yaz(ayar)


def windscribe_ac(konum: str | None = None) -> None:
    _son_vpn("windscribe")
    if _tek_vpn():
        _wireguardlari_kapat()
    if konum is None:
        konum = ortak.ayar_oku().get("windscribe_konum", "")
    windscribe.baglan(konum)


def windscribe_kapat() -> None:
    windscribe.kes()


def wg_ac(ad: str) -> None:
    # önce: diğer VPN'leri kapatmadan, sunucu adı gerçekten çözülüyor mu
    wireguard.uc_noktalari_denetle(ad)
    ayar = ortak.ayar_oku()
    ayar["son_wg"] = ad
    ayar["son_vpn"] = "wg"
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


def son_kullanilani_ac() -> str:
    """Son kullanılan VPN'i açar (yoksa Windscribe, o da yoksa ilk WireGuard). Dönen: ne açıldı."""
    son = ortak.ayar_oku().get("son_vpn", "")
    wg_var = wireguard.nm_var() and bool(wireguard.baglantilar())
    if son == "wg" and wg_var or (son != "windscribe" and not windscribe.kurulu() and wg_var):
        ad, _acik = wg_degistir()
        return ad
    if windscribe.kurulu():
        windscribe_ac()
        return "Windscribe"
    raise KomutHatasi("no VPN to turn on")


def hepsini_kapat() -> None:
    _wireguardlari_kapat()
    if windscribe.kurulu():
        d = windscribe.durum()
        if d["hazir"] and d["durum"] in ("bagli", "baglaniyor"):
            windscribe.kes()


def dis_vpnler(wg: list[dict] | None = None) -> list[dict]:
    if wg is None:
        try:
            wg = wireguard.baglantilar() if wireguard.nm_var() else []
        except KomutHatasi:
            wg = []
    bizimkiler = {b["ad"] for b in wg} | {b["cihaz"] for b in wg if b.get("cihaz")}
    return algila.dis_vpnler(bizimkiler, windscribe.kurulu())


def ozet(windscribe_sor: bool = True) -> dict:
    """Tepsi, eklenti ve komut satırı için toplu durum.

    windscribe_sor=False ise windscribe-cli'ye hiç sorulmaz; Windscribe'ın açık olup
    olmadığı yalnızca tünel arayüzünden anlaşılır (windscribe["tunel"]).
    """
    ws = None
    if windscribe.kurulu():
        ws = windscribe.durum() if windscribe_sor else None
        if ws is not None:
            ws["tunel"] = algila.windscribe_tuneli_acik()
    sonuc = {"windscribe": ws, "windscribe_kurulu": windscribe.kurulu(),
             "windscribe_tunel": algila.windscribe_tuneli_acik(), "wireguard": [], "disari": []}
    wg = []
    if wireguard.nm_var():
        try:
            wg = wireguard.baglantilar()
            sonuc["wireguard"] = [{k: b[k] for k in ("ad", "aktif", "dns")} for b in wg]
        except KomutHatasi:
            pass
    sonuc["disari"] = dis_vpnler(wg)
    from . import guncelle
    sonuc["guncelleme"] = guncelle.bekleyen_surum()
    return sonuc
