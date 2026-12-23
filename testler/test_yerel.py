import ipaddress
import subprocess
import unittest
from unittest import mock

import temel
from tunelux import ortak, yerel

YARDIMCI = temel.KOK / "veri" / "tunelux-tailscale-uyum"


class OzelAg(unittest.TestCase):
    AGLAR = {"192.168.1.0/24": True, "192.168.0.0/16": True, "10.0.0.0/8": True, "10.8.0.0/24": True,
             "172.16.0.0/12": True, "172.31.255.0/24": True,
             # genel adresleri de kapsayan geniş ağlar yerel sayılmaz (0.11.1)
             "10.0.0.0/7": False, "192.168.0.0/15": False, "172.16.0.0/11": False, "0.0.0.0/0": False,
             "11.0.0.0/8": False, "172.32.0.0/16": False, "192.169.0.0/16": False, "100.64.0.0/10": False}

    def test_python(self):
        for ag, beklenen in self.AGLAR.items():
            with self.subTest(ag=ag):
                self.assertEqual(yerel.ozel_ag_mi(ipaddress.ip_network(ag, strict=False)), beklenen)

    def test_yardimci_servis_ayni_yaniti_verir(self):
        metin = YARDIMCI.read_text(encoding="utf-8")
        islev = metin[metin.index("ozel_ag_mi() {"):]
        islev = islev[:islev.index("\n}\n") + 3]
        betik = islev + 'for ag; do ozel_ag_mi "$ag" && echo "$ag"; done; true'
        cikti = subprocess.run(["bash", "-c", betik, "bash", *self.AGLAR, "192.168.1.0/x", "", "192.168.1.0/40"],
                               capture_output=True, text=True, check=True).stdout.split()
        self.assertEqual(cikti, [ag for ag, b in self.AGLAR.items() if b])


class Kip(unittest.TestCase):
    def setUp(self):
        temel.bosalt()
        self.klasor = temel.GECICI / "config" / "etc-tunelux"
        self.klasor.mkdir()
        yama = mock.patch.object(ortak, "ISARET_KLASORU", self.klasor)
        yama.start()
        self.addCleanup(yama.stop)

    def isaretler(self):
        return sorted(p.name for p in self.klasor.iterdir())

    def test_her_kip_yalnizca_kendi_dosyalarini_birakir(self):
        for kip, gelen, dosyalar in (("izin", True, ["yerel", "yerel-gelen"]), ("engel", False, ["yerel-engel"]),
                                     ("izin", False, ["yerel"]), ("vpn", False, []),
                                     # kutu yalnızca "izin" kipinde anlamlı
                                     ("engel", True, ["yerel-engel"]), ("vpn", True, [])):
            with self.subTest(kip=kip, gelen=gelen):
                yerel.kip_ayarla(kip, gelen)
                self.assertEqual(self.isaretler(), dosyalar)
                self.assertEqual((yerel.kip(), yerel.gelen_acik()), (kip, kip == "izin" and gelen))

    def test_eski_isaret_tasinir(self):
        (self.klasor / "windscribe-yerel").touch()   # 0.10.0
        self.assertEqual(yerel.kip(), "izin")
        yerel.kip_ayarla("vpn")
        self.assertEqual(self.isaretler(), [])

    def test_gecersiz(self):
        with self.assertRaises(ValueError):
            yerel.kip_ayarla("baska")
        with self.assertRaises(ValueError):
            ortak.isaretleri_ayarla({"a; rm -rf x": True})   # ad kabuğa gider


if __name__ == "__main__":
    unittest.main()
