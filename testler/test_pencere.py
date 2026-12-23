"""Runs the window scenarios of pencere_senaryo.py on an invisible screen (headless mutter).

Skipped where mutter, GTK 4 or libadwaita 1.5 is missing, as on GitHub's runners.
"""

import os
import shutil
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor

import temel

SENARYOLAR = (("warp_kur", "en"), ("warp_takilmis", "en"), ("yerel_ag", "en"), ("yerel_ag", "tr"))


def calistir(s):
    r = subprocess.run(["dbus-run-session", "--", "mutter", "--headless", "--wayland", "--no-x11",
                        "--virtual-monitor", "800x900", "--wayland-display", f"tunelux-test-{os.getpid()}-{s[0]}-{s[1]}", "--",
                        sys.executable, "-B", temel.KOK / "testler" / "pencere_senaryo.py", *s],
                       capture_output=True, text=True, timeout=120)
    return r.stdout + r.stderr


class Pencere(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        eksik = [k for k in ("mutter", "dbus-run-session") if not shutil.which(k)]
        gtk = "import gi; gi.require_version('Adw', '1'); from gi.repository import Adw; Adw.AlertDialog"
        if eksik or subprocess.run([sys.executable, "-c", gtk], capture_output=True).returncode:
            raise unittest.SkipTest(f"the window can't be opened here ({', '.join(eksik) or 'libadwaita 1.5'} missing)")
        with ThreadPoolExecutor() as havuz:
            cls.sonuclar = dict(zip(SENARYOLAR, havuz.map(calistir, SENARYOLAR)))

    def test_senaryolar(self):
        for s, cikti in self.sonuclar.items():
            with self.subTest(senaryo=s[0], dil=s[1]):
                if "TAMAM" not in cikti.splitlines():
                    self.fail(cikti[max(0, cikti.find("Traceback")):][:3000])   # öncesi mutter'ın günlüğü


if __name__ == "__main__":
    unittest.main()
