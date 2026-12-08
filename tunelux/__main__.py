"""Usage:
  tunelux                          Open the app
  tunelux status [--no-windscribe] Print the VPN status as JSON
                                   (--no-windscribe: do not ask the Windscribe app)
  tunelux windscribe on [LOCATION] Connect Windscribe (city, nickname, country code or "best")
  tunelux windscribe off           Disconnect Windscribe
  tunelux windscribe toggle        Connect if off, disconnect if on
  tunelux warp on|off|toggle       Turn Cloudflare WARP on / off / the other way
  tunelux wg up NAME               Turn a WireGuard connection on
  tunelux wg down NAME             Turn a WireGuard connection off
  tunelux wg toggle [NAME]         Turn a connection on/off (default: the last one used)
  tunelux wg import FILE.conf      Add a WireGuard connection
  tunelux on                       Turn the last used VPN on
  tunelux off                      Turn every VPN off
  tunelux tray                     Show the top bar icon
  tunelux quit                     Close the window and the tray icon (VPNs stay as they are)
  tunelux update                   Check for a new version and offer to install it
  tunelux update-check [--notify]  Check once a day (used by tunelux-guncelleme.timer)

Add --notify to show the result as a desktop notification.
"""

import json
import shutil
import subprocess
import sys


def _bildir(baslik: str, govde: str = "", hata: bool = False) -> None:
    if shutil.which("notify-send"):
        subprocess.run(["notify-send", "-a", "Tunelux", "-i",
                        "dialog-error" if hata else "io.github.abdullahnil.Tunelux", baslik, govde])


def main() -> int:
    arg = sys.argv[1:]
    bildir = "--notify" in arg
    arg = [a for a in arg if a != "--notify"]
    komut = arg[0] if arg else ""
    try:
        if komut in ("", "app"):
            from .arayuz import main as arayuz
            return arayuz()
        if komut == "update":
            from .arayuz import guncelleme_ac
            return guncelleme_ac()
        if komut == "update-check":
            from . import guncelle
            if bildir:
                guncelle.bildirim_gonder()
            else:
                bilgi = guncelle.kontrol_et(zorla=True)
                print(f"Tunelux {bilgi['surum']} is available" if bilgi else "Tunelux is up to date")
            return 0
        if komut == "quit":
            from .arayuz import cikis_komutu
            return cikis_komutu()
        if komut == "tray":
            from .tepsi import main as tepsi
            return tepsi()
        from . import islemler, wireguard
        from .ceviri import _
        if komut == "status":
            ozet = islemler.ozet(windscribe_sor="--no-windscribe" not in arg)
            print(json.dumps(ozet, ensure_ascii=False, indent=2, default=str))
        elif komut == "windscribe" and arg[1:2] == ["on"]:
            islemler.windscribe_ac(arg[2] if len(arg) > 2 else None)
        elif komut == "windscribe" and arg[1:2] == ["off"]:
            islemler.windscribe_kapat()
        elif komut == "windscribe" and arg[1:2] == ["toggle"]:
            acik = islemler.windscribe_degistir()
            mesaj = _("Windscribe is connecting…") if acik else _("Windscribe is off")
            print(mesaj)
            if bildir:
                _bildir(mesaj)
        elif komut == "warp" and arg[1:2] in (["on"], ["off"], ["toggle"]):
            if arg[1] == "on":
                islemler.warp_ac()
                acik = True
            elif arg[1] == "off":
                islemler.warp_kapat()
                acik = False
            else:
                acik = islemler.warp_degistir()
            mesaj = _("Cloudflare WARP is connecting…") if acik else _("Cloudflare WARP is off")
            print(mesaj)
            if bildir:
                _bildir(mesaj)
        elif komut == "wg" and arg[1:2] == ["toggle"]:
            ad, acik = islemler.wg_degistir(arg[2] if len(arg) > 2 else "")
            mesaj = (_("{name} is on") if acik else _("{name} is off")).format(name=ad)
            print(mesaj)
            if bildir:
                _bildir(mesaj)
        elif komut == "on":
            ad = islemler.son_kullanilani_ac()
            mesaj = _("{name} is turning on…").format(name=ad)
            print(mesaj)
            if bildir:
                _bildir(mesaj)
        elif komut == "off":
            islemler.hepsini_kapat()
            print(_("All VPNs are off"))
            if bildir:
                _bildir(_("All VPNs are off"))
        elif komut == "wg" and len(arg) == 3 and arg[1] == "up":
            islemler.wg_ac(arg[2])
        elif komut == "wg" and len(arg) == 3 and arg[1] == "down":
            islemler.wg_kapat(arg[2])
        elif komut == "wg" and len(arg) == 3 and arg[1] == "import":
            bilgi = wireguard.ice_aktar(arg[2])
            print(f"{bilgi['ad']} added" + (f" (ignored: {', '.join(bilgi['yok_sayilan'])})"
                                             if bilgi["yok_sayilan"] else ""))
        else:
            print(__doc__)
            return 0 if komut in ("-h", "--help", "help") else 1
    except Exception as e:   # noqa: BLE001
        print(f"tunelux: {e}", file=sys.stderr)
        if bildir:
            _bildir("Tunelux", str(e), hata=True)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
