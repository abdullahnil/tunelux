"""Usage:
  tunelux                          Open the app
  tunelux status                   Print the VPN status as JSON
  tunelux windscribe on [LOCATION] Connect Windscribe (city, nickname, country code or "best")
  tunelux windscribe off           Disconnect Windscribe
  tunelux wg up NAME               Turn a WireGuard connection on
  tunelux wg down NAME             Turn a WireGuard connection off
  tunelux wg import FILE.conf      Add a WireGuard connection
  tunelux tray                     Show the top bar icon
"""

import json
import sys


def main() -> int:
    arg = sys.argv[1:]
    komut = arg[0] if arg else ""
    try:
        if komut in ("", "app"):
            from .arayuz import main as arayuz
            return arayuz()
        if komut == "tray":
            from .tepsi import main as tepsi
            return tepsi()
        from . import islemler, wireguard
        if komut == "status":
            print(json.dumps(islemler.ozet(), ensure_ascii=False, indent=2, default=str))
        elif komut == "windscribe" and arg[1:2] == ["on"]:
            islemler.windscribe_ac(arg[2] if len(arg) > 2 else None)
        elif komut == "windscribe" and arg[1:2] == ["off"]:
            islemler.windscribe_kapat()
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
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
