"""What has to match before a release: version numbers, translations, script syntax."""

import json
import shutil
import subprocess
import sys
import unittest

import temel
from tunelux import ortak

KOK = temel.KOK
BETIKLER = ["veri/tunelux-tailscale-uyum", "veri/tunelux.sh", "paketleme/agac.sh", "paketleme/paketle.sh",
            "paketleme/postinst", "paketleme/prerm"]


class Surum(unittest.TestCase):
    def test_surum_her_yerde_ayni(self):
        eklenti = json.loads((KOK / "eklenti" / ortak.EKLENTI / "metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(eklenti["version-name"], ortak.SURUM)
        spec = (KOK / "paketleme/tunelux.spec").read_text(encoding="utf-8")
        self.assertRegex(spec.split("%changelog\n", 1)[1].splitlines()[0], rf" - {ortak.SURUM}-1$")


class Dosyalar(unittest.TestCase):
    def test_ceviriler_tam(self):
        r = subprocess.run([sys.executable, KOK / "paketleme/ceviri-kontrol.py"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_betiklerin_soz_dizimi(self):
        for betik in BETIKLER:
            with self.subTest(betik):
                r = subprocess.run(["bash", "-n", KOK / betik], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)

    @unittest.skipUnless(shutil.which("shellcheck"), "shellcheck is not installed")
    def test_yardimci_servis_shellcheck(self):
        r = subprocess.run(["shellcheck", "-S", "warning", KOK / BETIKLER[0]], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)


if __name__ == "__main__":
    unittest.main()
