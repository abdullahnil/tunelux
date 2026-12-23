"""The local network (printer, NAS, TV) while a VPN is on.

Two things can cut it off, whatever the VPN:

- routing: its traffic goes into a tunnel instead of out of the Ethernet/Wi-Fi card
  (a WireGuard connection that routes the same addresses, a Tailscale subnet route, a WARP
  split tunnel without the private ranges, …);
- a firewall: Windscribe's kill switch, Cloudflare WARP's firewall.

"Keep the local network" (/etc/tunelux/yerel) has the root helper (tunelux-tailscale-uyum)
fix both: a route to each local network through its own card in a table of its own (7731),
with a rule in front of every VPN's rules, and allow rules in those firewalls. Incoming, those
let in only replies and mDNS, unless "Let devices on this network connect to this computer"
(/etc/tunelux/yerel-gelen) is on too.

The checks here are cheap: one `ip route get` per local network and the helper's state
file /run/tunelux/yerel.json. Nothing is sent to the devices.
"""

import ipaddress
import json
import re
import subprocess
from pathlib import Path

from . import ortak
from .ortak import KomutHatasi, calistir

DURUM_DOSYASI = Path("/run/tunelux/yerel.json")
ISARET = "yerel"
ESKI_ISARET = "windscribe-yerel"   # 0.10.0
# arayüz adının başı → onu kullanan (kayit.py yuvası ya da Tailscale)
SAHIPLER = (("utun", "ws"), ("CloudflareWARP", "cf"), ("tailscale", "ts"))
GUVENLIK_DUVARLARI = {"ws": "windscribe", "cf": "cloudflare-warp"}


ENGEL_ISARETI = "yerel-engel"
GELEN_ISARETI = "yerel-gelen"       # yalnız "izin" kipinde: ağdaki cihazlar da bu bilgisayara bağlanabilsin
KIPLER = ("vpn", "izin", "engel")   # VPN'e bırak | her zaman izin ver | engelle


def koruma_acik() -> bool:
    return ortak.isaret_var(ISARET) or ortak.isaret_var(ESKI_ISARET)


def kip() -> str:
    if ortak.isaret_var(ENGEL_ISARETI):
        return "engel"
    return "izin" if koruma_acik() else "vpn"


def gelen_acik() -> bool:
    return kip() == "izin" and ortak.isaret_var(GELEN_ISARETI)


def kip_ayarla(yeni: str, gelen: bool = False) -> None:
    """gelen yalnızca "izin" kipinde anlamlı; başka kipe geçince kapanır, geri dönünce kendiliğinden açılmaz."""
    if yeni not in KIPLER:
        raise ValueError(yeni)
    isaretler = {ISARET: yeni == "izin", ENGEL_ISARETI: yeni == "engel", GELEN_ISARETI: yeni == "izin" and gelen}
    if ortak.isaret_var(ESKI_ISARET):
        isaretler[ESKI_ISARET] = False
    ortak.isaretleri_ayarla(isaretler)


OZEL_ARALIKLAR = tuple(ipaddress.ip_network(a) for a in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))


def ozel_ag_mi(ag) -> bool:
    """Ağ tamamen bir RFC 1918 aralığının içinde mi (ör. 10.0.0.0/7 değil: 11.x genel adresleri de kapsar)."""
    return ag.version == 4 and any(ag.subnet_of(a) for a in OZEL_ARALIKLAR)


def servis_durumu() -> dict:
    try:
        return json.loads(DURUM_DOSYASI.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def yerel_aglar(d: dict | None = None) -> list[str]:
    """Bilgisayarın bulunduğu özel ağlar (yardımcı servisten; yoksa yönlendirme tablosundan)."""
    d = servis_durumu() if d is None else d
    if d.get("aglar"):
        return list(d["aglar"])
    try:
        cikti = calistir(["ip", "-4", "-o", "route", "show", "table", "main", "proto", "kernel", "scope", "link"], 5)
    except KomutHatasi:
        return []
    aglar = []
    for satir in cikti.splitlines():
        p = satir.split()
        if len(p) >= 3 and Path(f"/sys/class/net/{p[2]}/device").exists():
            try:
                if ozel_ag_mi(ipaddress.ip_network(p[0])):
                    aglar.append(p[0])
            except ValueError:
                pass
    return aglar


def cikis_arayuzu(ag: str) -> str:
    """Yerel ağdaki bir adrese giden trafik hangi arayüzden çıkıyor."""
    agi = ipaddress.ip_network(ag)
    ilk = str(next(agi.hosts(), agi.network_address))
    try:
        cikti = subprocess.run(["ip", "-4", "route", "get", ilk], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""
    m = re.search(r"\bdev (\S+)", cikti)
    return m.group(1) if m else ""


def _sahip(arayuz: str, wg_cihazlari: set[str]) -> str:
    if arayuz in wg_cihazlari:
        return "wg"
    for bas, kimlik in SAHIPLER:
        if arayuz.startswith(bas):
            return kimlik
    return arayuz


def durum(ws: dict | None, wg: list[dict], wp: dict | None) -> dict:
    """{"aglar", "koruma", "vpn": {kimlik: bool} (açık VPN'ler), "engelleyenler": [kimlik|arayüz]}

    vpn[kimlik] False: o VPN yerel ağı kesiyor (yönlendirme ya da güvenlik duvarı)."""
    d = servis_durumu()
    aglar = yerel_aglar(d)
    acik = set()
    if ws and ws.get("durum") in ("bagli", "baglaniyor"):
        acik.add("ws")
    acik_wg = [b for b in wg if b.get("aktif")]
    if acik_wg:
        acik.add("wg")
    if wp and wp.get("hazir") and wp.get("durum") in ("bagli", "baglaniyor"):
        acik.add("cf")
    engelleyen = set()
    wg_cihazlari = {b.get("cihaz") or b["ad"] for b in acik_wg}
    for ag in aglar:
        arayuz = cikis_arayuzu(ag)
        if arayuz and not Path(f"/sys/class/net/{arayuz}/device").exists():
            engelleyen.add(_sahip(arayuz, wg_cihazlari))     # trafik bir tünele gidiyor
    duvarlar = d.get("guvenlik_duvarlari") or {}
    for kimlik, tablo in GUVENLIK_DUVARLARI.items():
        if kimlik not in acik:
            continue
        bilgi = duvarlar.get(tablo)
        if bilgi is None:      # yardımcı servis çalışmıyor: Windscribe'ın duvarı kesin engeller
            if kimlik == "ws" and (ws or {}).get("firewall") == "On":
                engelleyen.add("ws")
        elif bilgi.get("var") and not bilgi.get("gecer"):
            engelleyen.add(kimlik)
    if d.get("engel_etkin") and acik:
        engelleyen.add("kullanici")   # "Engelle": senin ayarın
    # kip işaretlerden okunur: servis yeni ayarı kendi dosyasına bir iki saniye sonra yazar
    return {"aglar": aglar, "kip": kip(), "koruma": bool(d.get("koruma")) if d else koruma_acik(),
            "vpn": {k: k not in engelleyen for k in acik},
            "engelleyenler": sorted(engelleyen)}
