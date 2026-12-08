"""Finds VPN tunnels that were turned on outside Tunelux (Mullvad, Proton, NordVPN,
OpenVPN …), so the user can be warned before two VPNs fight over the routes.

Only /sys/class/net is read: no commands run, nothing is asked of any VPN app.
"""

from pathlib import Path

NET = Path("/sys/class/net")

# arayüz adının başı → tanınan uygulama adı
BILINEN = (
    ("wg-mullvad", "Mullvad"),
    ("proton", "Proton VPN"),
    ("pvpn", "Proton VPN"),
    ("nordlynx", "NordVPN"),
    ("nordtun", "NordVPN"),
    ("expressvpn", "ExpressVPN"),
    ("CloudflareWARP", "Cloudflare WARP"),
    ("cscotun", "Cisco AnyConnect"),
    ("ppp", "PPP/L2TP"),
    ("tun", "OpenVPN"),
    ("tap", "OpenVPN"),
    ("wg", "WireGuard"),
)
YOK_SAYILAN = ("lo", "tailscale")   # Tailscale VPN'lerle yan yana çalışabilir
IFF_TAP = 0x0002   # tun_flags: tap (Ethernet) arayüzü; sanal makineler ve konteynerler de kullanır


def tur(arayuz: str) -> str | None:
    """'wireguard' | 'tun' | None"""
    try:
        if "DEVTYPE=wireguard" in (NET / arayuz / "uevent").read_text():
            return "wireguard"
    except OSError:
        return None
    try:
        bayrak = int((NET / arayuz / "tun_flags").read_text().strip(), 16)
    except (OSError, ValueError):
        return None
    if bayrak & IFF_TAP:
        # tap: sanal makinelerin (vnetN), konteynerlerin (pasta/slirp) ağı da tap'tır;
        # yalnızca OpenVPN'in tap kipi gibi adı tanınanlar VPN sayılır
        return "tap" if arayuz.startswith(("tap", "ovpn")) else None
    return "tun"


def tuneller() -> list[str]:
    try:
        return sorted(p.name for p in NET.iterdir() if tur(p.name))
    except OSError:
        return []


def windscribe_tuneli_acik() -> bool:
    """Windscribe bağlıyken utunNNN adlı bir tünel vardır; windscribe-cli'ye sormadan anlaşılır."""
    return any(a.startswith("utun") for a in tuneller())


def ad_tahmin(arayuz: str) -> str:
    for bas, ad in BILINEN:
        if arayuz.startswith(bas):
            return ad
    return arayuz


def dis_vpnler(bizimkiler: set[str], windscribe_kurulu: bool) -> list[dict]:
    """Tunelux'un yönetmediği açık tüneller: [{"arayuz": "wg-mullvad", "ad": "Mullvad"}]"""
    sonuc = []
    for arayuz in tuneller():
        if arayuz.startswith(YOK_SAYILAN) or arayuz in bizimkiler:
            continue
        if windscribe_kurulu and arayuz.startswith("utun"):
            continue
        sonuc.append({"arayuz": arayuz, "ad": ad_tahmin(arayuz)})
    return sonuc
