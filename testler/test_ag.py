"""Runs the network scenarios of ag_senaryo.py, all at once, each in a network of its own.

Needs util-linux, iproute2, nftables and either root or unprivileged user namespaces. Skipped
where that is missing, unless TUNELUX_AG_TESTI=zorunlu (CI), where it is a failure.
"""

import os
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor

import temel
from ag_senaryo import SENARYOLAR

YALIT = ["unshare", *([] if os.geteuid() == 0 else ["--map-root-user"]), "--net", "--mount", "--pid", "--fork",
         "--kill-child", "--mount-proc"]


def yalitilmis(*komut):
    try:
        r = subprocess.run([*YALIT, *komut], capture_output=True, text=True, timeout=120)
    except FileNotFoundError:
        return 1, "unshare is not installed"
    except subprocess.TimeoutExpired as e:
        return 1, f"{(e.stdout or b'').decode()}\ntimed out"
    return r.returncode, r.stdout + r.stderr


class Ag(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        kod, cikti = yalitilmis("sh", "-c", "mount -t tmpfs t /run && ip netns add x && ip netns exec x nft list ruleset")
        if kod:
            if os.environ.get("TUNELUX_AG_TESTI") == "zorunlu":
                raise RuntimeError(f"the network tests can't run here: {cikti}")
            raise unittest.SkipTest(f"no isolated network here: {cikti.strip().splitlines()[-1:]}")
        with ThreadPoolExecutor(max_workers=max(4, os.cpu_count() or 4)) as havuz:
            cls.sonuclar = dict(zip(SENARYOLAR, havuz.map(
                lambda ad: yalitilmis(sys.executable, "-B", temel.KOK / "testler" / "ag_senaryo.py", ad), SENARYOLAR)))


def _ekle(ad, islev):
    def test(self):
        kod, cikti = self.sonuclar[ad]
        self.assertEqual(kod, 0, f"{islev.__doc__}\n{cikti}")
    test.__doc__ = islev.__doc__
    setattr(Ag, f"test_{ad}", test)


for _ad, _islev in SENARYOLAR.items():
    _ekle(_ad, _islev)


if __name__ == "__main__":
    unittest.main()
