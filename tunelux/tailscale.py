"""Tailscale status and the compatibility service that keeps it reachable while
another VPN (Windscribe, WireGuard) is on."""

import json
import subprocess

from . import ortak
from .ortak import KomutHatasi, calistir  # noqa: F401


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


KAPALI_ISARETI = "tailscale-kapali"   # yardımcı servis Tailscale kurallarını uygulamasın


def uyum_aktif() -> bool:
    r = subprocess.run(["systemctl", "is-active", "--quiet", ortak.UYUM_SERVISI])
    return r.returncode == 0 and not ortak.isaret_var(KAPALI_ISARETI)


def uyum_ayarla(acik: bool) -> None:
    """Tailscale uyumunu açar/kapatır (yönetici onayı ister).

    Yardımcı servis çalışmaya devam eder: WARP'ın DNS'i ve Windscribe'da yerel ağ izni de onun
    işidir. Kapalıyken yalnızca Tailscale kuralları kaldırılır."""
    ortak.isaret_ayarla(KAPALI_ISARETI, not acik)
