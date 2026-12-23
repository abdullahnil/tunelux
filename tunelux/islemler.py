"""Turning VPNs on and off, shared by the window, the tray icon and the command line.

With the "one VPN at a time" setting (default), turning one VPN on first turns the
others off: two tunnels that both want all traffic would fight over the routes.
"""

from . import algila, kayit, ortak, warp, windscribe, wireguard
from .ortak import KomutHatasi


def _tek_vpn() -> bool:
    return bool(ortak.ayar_oku().get("tek_vpn", True))


def _hepsini_dene(isler) -> None:
    """İşlerin hepsini çalıştırır: biri hata verirse ötekiler yine yapılır, hatalar en sonda bildirilir."""
    hatalar = []
    for ad, is_ in isler:
        try:
            is_()
        except KomutHatasi as e:
            hatalar.append(f"{ad}: {e}" if ad else str(e))
    if hatalar:
        raise KomutHatasi("; ".join(hatalar))


def wireguardlari_kapat(haric: str = "") -> None:
    if not wireguard.nm_var():
        return
    _hepsini_dene([(b["ad"], lambda ad=b["ad"]: wireguard.kapat(ad))
                   for b in wireguard.aktif_olanlar() if b["ad"] != haric])


def _warp_kapat(yalnizca_tunel: bool = True) -> None:
    """WARP açıksa kapatır. yalnizca_tunel: yalnızca DNS ya da vekil kipindeyse dokunma
    (o kiplerde trafik tünele gitmez, başka bir VPN'le birlikte çalışabilir)."""
    if not warp.kurulu() or (yalnizca_tunel and not warp.tunel_kipinde()):
        return
    d = warp.durum()
    if d["hazir"] and d["durum"] in warp.ACIK_DURUMLAR:
        warp.kes()


def _windscribe_kapat_aciksa() -> None:
    if windscribe.kurulu():
        d = windscribe.durum()
        if d["hazir"] and d["durum"] in ("bagli", "baglaniyor"):
            windscribe.kes()


def _son_vpn(tur: str) -> None:
    ayar = ortak.ayar_oku()
    ayar["son_vpn"] = tur
    ortak.ayar_yaz(ayar)


def windscribe_ac(konum: str | None = None) -> None:
    _son_vpn("windscribe")
    if _tek_vpn():
        wireguardlari_kapat()
        _warp_kapat()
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
        wireguardlari_kapat(haric=ad)
        _windscribe_kapat_aciksa()
        _warp_kapat()
    wireguard.ac(ad)


def wg_kapat(ad: str) -> None:
    wireguard.kapat(ad)


def warp_ac() -> None:
    _son_vpn("warp")
    if _tek_vpn() and warp.tunel_kipinde():
        wireguardlari_kapat()
        _windscribe_kapat_aciksa()
    warp.baglan()


def warp_kapat() -> None:
    warp.kes()


def warp_degistir() -> bool:
    """Açıksa kapatır, kapalıysa açar. Dönen: sonra açık mı."""
    d = warp.durum()
    if not d["hazir"]:
        raise KomutHatasi({"not-installed": "Cloudflare WARP is not installed",
                           "service-stopped": "the Cloudflare WARP service is not running",
                           "terms": "set up Cloudflare WARP in Tunelux first",
                           "not-registered": "set up Cloudflare WARP in Tunelux first"}.get(d["hata"], d["hata"]))
    if d["durum"] in warp.ACIK_DURUMLAR:
        warp_kapat()
        return False
    warp_ac()
    return True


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
    if son == "warp" and warp.kurulu() and warp.durum()["hazir"]:
        warp_ac()
        return "Cloudflare WARP"
    wg_var = wireguard.nm_var() and bool(wireguard.baglantilar())
    if son == "wg" and wg_var or (son != "windscribe" and not windscribe.kurulu() and wg_var):
        ad, _acik = wg_degistir()
        return ad
    if windscribe.kurulu():
        windscribe_ac()
        return "Windscribe"
    raise KomutHatasi("no VPN to turn on")


def hepsini_kapat() -> None:
    _hepsini_dene([("", wireguardlari_kapat),
                   ("Windscribe", _windscribe_kapat_aciksa),
                   ("Cloudflare WARP", lambda: _warp_kapat(yalnizca_tunel=False))])


def dis_vpnler(wg: list[dict] | None = None) -> list[dict]:
    if wg is None:
        try:
            wg = wireguard.baglantilar() if wireguard.nm_var() else []
        except KomutHatasi:
            wg = []
    bizimkiler = {b["ad"] for b in wg} | {b["cihaz"] for b in wg if b.get("cihaz")}
    if warp.kurulu():
        bizimkiler.add(warp.ARAYUZ)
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
             "windscribe_tunel": algila.windscribe_tuneli_acik(), "wireguard": [], "disari": [],
             "warp": warp.durum() if warp.kurulu() else None}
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
    sonuc["yuvalar"] = yuvalar(sonuc)
    sonuc["panel_sayi"] = kayit.panel_sayisi()
    sonuc["panel_gorunum"] = ortak.ayar_oku().get("panel_gorunum", "simge")
    from .ceviri import etkin_dil
    sonuc["dil"] = etkin_dil()   # Tercihler → Dil (ya da sistem dili); bileşenler de bunu kullanır
    return sonuc


# her yuvanın aç/kapat komutu (tunelux …) — üst çubuk bileşenleri bunu çalıştırır
_KOMUTLAR = {"ws": ["windscribe", "toggle"], "wg": ["wg", "toggle"], "cf": ["warp", "toggle"]}


def yuvalar(o: dict) -> list[dict]:
    """Kullanıcının sırasıyla yuvalar; KDE Plasma bileşeni bunları olduğu gibi çizer.

    [{"kimlik", "rozet", "ad", "renk", "var" (kurulu/ayarlı), "acik", "ayrinti", "komut"}]
    """
    ws, wp = o.get("windscribe"), o.get("warp")
    wg_acik = [b["ad"] for b in o["wireguard"] if b["aktif"]]
    durum = {
        "ws": (o["windscribe_kurulu"],
               (ws["durum"] in ("bagli", "baglaniyor")) if ws else o["windscribe_tunel"],
               (ws or {}).get("konum", "")),
        "wg": (bool(o["wireguard"]), bool(wg_acik), ", ".join(wg_acik)),
        "cf": (bool(wp and wp.get("hazir")), bool(wp and wp.get("hazir") and wp["durum"] in warp.ACIK_DURUMLAR), ""),
    }
    sonuc = []
    for kimlik in kayit.sira():
        y = kayit.yuva(kimlik)
        var, acik, ayrinti = durum.get(kimlik, (False, False, ""))
        sonuc.append({"kimlik": kimlik, "rozet": y.rozet, "ad": y.ad, "renk": y.renk, "var": var,
                      "acik": acik, "ayrinti": ayrinti, "komut": _KOMUTLAR[kimlik]})
    return sonuc
