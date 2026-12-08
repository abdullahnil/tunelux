"""VPN slots: the VPNs Tunelux shows as rows on the main page and as parts of the top bar pill.

Each slot has an id, a short badge (WS, WG, CF …), a name and a colour (used by the top bar
pill while it is on). The user orders the slots on the main page (drag handle or Alt+↑/↓);
the same order is used by the top bar pill, its menu and the tray menu. Preferences → "VPNs
in the top bar" shows the first N slots that are set up.

Adding a VPN later means adding a slot here and its counterparts: a row in arayuz.py, an
entry in YUVALAR in the GNOME extension (extension.js) and a colour in its stylesheet.css.
There is room for up to EN_FAZLA slots.
"""

from dataclasses import dataclass

from . import ortak


@dataclass(frozen=True)
class Yuva:
    kimlik: str   # ayarlarda ve eklentide kullanılan kısa ad
    rozet: str    # satırın ve kapsülün üstündeki iki harf
    ad: str
    renk: str     # kapsülde açıkken zemin rengi (eklentinin stylesheet.css'iyle aynı)


YUVALAR = (
    Yuva("ws", "WS", "Windscribe", "#813d9c"),        # mor
    Yuva("wg", "WG", "WireGuard", "#8b1e33"),         # bordo
    Yuva("cf", "CF", "Cloudflare WARP", "#e66100"),   # turuncu
)
# Sonraki yuvalar için ayrılmış renkler (güç düğmesinin yeşili hariç): mavi #1c71d8,
# camgöbeği #0e8a8a, sarı #c88800, pembe #c01c78
EN_FAZLA = 7
KIMLIKLER = tuple(y.kimlik for y in YUVALAR)

_ESKI_IKILILER = ("ws-wg", "ws-cf", "wg-cf")   # 0.8 öncesi "favori ikili" ayarı


def yuva(kimlik: str) -> Yuva:
    return next(y for y in YUVALAR if y.kimlik == kimlik)


def _duzelt(liste) -> list[str]:
    """Bilinmeyenleri ve tekrarları atar, eksikleri varsayılan sırayla sona ekler."""
    sonuc = []
    for k in liste if isinstance(liste, list) else []:
        if k in KIMLIKLER and k not in sonuc:
            sonuc.append(k)
    return sonuc + [k for k in KIMLIKLER if k not in sonuc]


def sira(ayar: dict | None = None) -> list[str]:
    ayar = ayar if ayar is not None else ortak.ayar_oku()
    return _duzelt(ayar.get("vpn_sirasi"))


def sira_kaydet(liste: list[str]) -> None:
    ayar = ortak.ayar_oku()
    ayar["vpn_sirasi"] = _duzelt(liste)
    ortak.ayar_yaz(ayar)


def panel_sayisi(ayar: dict | None = None) -> int:
    """Üst çubuk kapsülünde en fazla kaç VPN (0 = hepsi)."""
    ayar = ayar if ayar is not None else ortak.ayar_oku()
    try:
        n = int(ayar.get("panel_sayi", 0))
    except (TypeError, ValueError):
        return 0
    return n if 0 < n <= EN_FAZLA else 0


def eski_ayari_tasi() -> None:
    """0.8 öncesinin "favori ikili" ayarı (panel_vpnler) → o ikili başta, kapsülde 2 VPN."""
    ayar = ortak.ayar_oku()
    eski = ayar.pop("panel_vpnler", None)
    if eski is None:
        return
    if eski in _ESKI_IKILILER and "vpn_sirasi" not in ayar:
        ikili = eski.split("-")
        ayar["vpn_sirasi"] = _duzelt(ikili)
        ayar["panel_sayi"] = 2
    ortak.ayar_yaz(ayar)
