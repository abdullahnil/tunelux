"""Tailscale status and the compatibility service that keeps it reachable while
another VPN (Windscribe, WireGuard) is on."""

import json
import subprocess

from . import ortak
from .ortak import KomutHatasi, calistir


def kurulu() -> bool:
    return ortak.var_mi("tailscale")


def durum() -> dict:
    """{"calisiyor": bool, "ad": str, "cevrimici": int, "toplam": int, "hata": str}"""
    sonuc = {"calisiyor": False, "ad": "", "cevrimici": 0, "toplam": 0, "hata": ""}
    if not kurulu():
        sonuc["hata"] = "not-installed"
        return sonuc
    try:
        veri = json.loads(calistir(["tailscale", "status", "--json"], zaman_asimi=8))
    except (KomutHatasi, json.JSONDecodeError) as e:
        sonuc["hata"] = str(e)
        return sonuc
    esler = (veri.get("Peer") or {}).values()
    sonuc.update(calisiyor=veri.get("BackendState") == "Running",
                 ad=((veri.get("Self") or {}).get("DNSName") or "").split(".")[0]
                 or (veri.get("Self") or {}).get("HostName", ""),
                 cevrimici=sum(1 for e in esler if e.get("Online")),
                 toplam=len(veri.get("Peer") or {}))
    if not sonuc["calisiyor"]:
        sonuc["hata"] = veri.get("BackendState", "")
    return sonuc


def uyum_kurulu() -> bool:
    r = subprocess.run(["systemctl", "cat", ortak.UYUM_SERVISI], capture_output=True)
    return r.returncode == 0


def uyum_aktif() -> bool:
    r = subprocess.run(["systemctl", "is-active", "--quiet", ortak.UYUM_SERVISI])
    return r.returncode == 0


def uyum_ayarla(acik: bool) -> None:
    """Uyum servisini açar/kapatır (yönetici onayı ister)."""
    calistir(["pkexec", "systemctl", "enable" if acik else "disable", "--now", ortak.UYUM_SERVISI],
             zaman_asimi=120)
