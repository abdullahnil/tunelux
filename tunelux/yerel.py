"""Is the local network (printer, NAS, TV) reachable while a VPN is on?

Cheap checks only, no probing of devices:

- Windscribe: its firewall blocks the local network unless it is allowed. The root helper
  (tunelux-tailscale-uyum) writes /run/tunelux/yerel.json with the local networks and
  whether Windscribe's firewall lets them through (Tunelux's permission or Windscribe's own
  "Allow LAN traffic").
- Cloudflare WARP: its split tunnel leaves private ranges out of the tunnel by default;
  checked against `warp-cli settings list`.
- WireGuard: the local network's route must not go into the tunnel (`ip route get`).
"""

import ipaddress
import json
import re
import subprocess
import time
from pathlib import Path

from . import warp
from .ortak import KomutHatasi, calistir

DURUM_DOSYASI = Path("/run/tunelux/yerel.json")
_warp_onbellek: list = []   # [zaman, [ağlar]]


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
                if ipaddress.ip_network(p[0]).is_private:
                    aglar.append(p[0])
            except ValueError:
                pass
    return aglar


def _warp_istisnalari() -> list:
    simdi = time.monotonic()
    if _warp_onbellek and simdi - _warp_onbellek[0] < 60:
        return _warp_onbellek[1]
    aglar = []
    try:
        cikti = calistir(["warp-cli", "--no-ansi", "settings", "list"], 8)
        bolum = cikti.split("Exclude mode", 1)[1] if "Exclude mode" in cikti else ""
        for s in re.findall(r"^\s+([0-9a-f:.]+/\d+)\s*$", bolum, re.M):
            try:
                aglar.append(ipaddress.ip_network(s, strict=False))
            except ValueError:
                pass
    except KomutHatasi:
        pass
    _warp_onbellek[:] = [simdi, aglar]
    return aglar


def _wg_gecer(ag: str, wg_cihazlar: set[str]) -> bool:
    ilk = str(next(ipaddress.ip_network(ag).hosts(), ipaddress.ip_network(ag).network_address))
    try:
        cikti = subprocess.run(["ip", "-4", "route", "get", ilk], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        return True
    m = re.search(r"\bdev (\S+)", cikti)
    return not (m and m.group(1) in wg_cihazlar)


def durum(ws: dict | None, wg: list[dict], wp: dict | None) -> dict:
    """{"aglar": [...], "vpn": {kimlik: True | False | None}} — yalnızca açık VPN'ler için.

    True: yerel ağ erişilebilir, False: engelli, None: bilinmiyor."""
    d = servis_durumu()
    aglar = yerel_aglar(d)
    sonuc = {}
    if ws and ws.get("durum") in ("bagli", "baglaniyor"):
        if not d:
            sonuc["ws"] = None if ws.get("firewall") == "On" else True
        else:
            sonuc["ws"] = (not d.get("windscribe_guvenlik_duvari")) or bool(d.get("windscribe_yerel"))
    acik_wg = [b for b in wg if b.get("aktif")]
    if acik_wg:
        cihazlar = {b.get("cihaz") or b["ad"] for b in acik_wg}
        sonuc["wg"] = all(_wg_gecer(a, cihazlar) for a in aglar) if aglar else None
    if wp and wp.get("hazir") and wp["durum"] in ("bagli", "baglaniyor"):
        if wp.get("mod") not in warp.TUNEL_KIPLERI:
            sonuc["cf"] = True   # yalnızca DNS ya da vekil: trafik tünele gitmiyor
        else:
            istisnalar = _warp_istisnalari()
            sonuc["cf"] = (all(any(ipaddress.ip_network(a).subnet_of(i) for i in istisnalar
                                   if i.version == 4) for a in aglar) if aglar and istisnalar else None)
    return {"aglar": aglar, "vpn": sonuc}
