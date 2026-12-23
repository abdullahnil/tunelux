import unittest

import temel
from tunelux import ortak, warp


class DurumAyikla(unittest.TestCase):
    def test_ciktilar(self):
        for cikti, durum, kayitli, neden in (
                ("Status update: Connected\n", "bagli", True, ""),
                ("Status update: Connecting\nReason: Performing DNS lookups\n", "baglaniyor", True, "Performing DNS lookups"),
                ("Status update: Disconnected\nReason: Manual Disconnection\n", "kapali", True, "Manual Disconnection"),
                ("Status update: Unable\nReason: DNS Lookup Failed\n", "hata", True, "DNS Lookup Failed"),
                ("Status update: Unable\nReason: Registration Missing due to: Manual deletion", "kapali", False,
                 "registration-missing"),
                ('{"status": "Connected"}', "bagli", True, ""),
                ("", "kapali", True, "")):
            with self.subTest(cikti=cikti):
                self.assertEqual(warp.durum_ayikla(cikti), {"durum": durum, "kayitli": kayitli, "neden": neden})


class Kurulum(unittest.TestCase):
    """0.7.0–0.12.1: kayıt oluyordu ama kabul kaydedilmediği için satır "Set up…"ta kalıyordu."""

    def setUp(self):
        temel.bosalt()

    def komutlar(self):
        try:
            return (temel.GECICI / "data" / "sahte-warp-gunlugu").read_text().splitlines()
        except FileNotFoundError:
            return []

    def test_sormadan_kabul_etmez(self):
        self.assertEqual(warp.durum()["hata"], "terms")
        with self.assertRaises(ortak.KomutHatasi):
            warp.baglan()
        self.assertFalse(warp.SARTLAR_DOSYASI.exists())
        self.assertFalse([k for k in self.komutlar() if "--accept-tos" in k])

    def test_sifirdan(self):
        warp.kaydol()
        d = warp.durum()
        self.assertTrue(d["hazir"])
        self.assertEqual(d["hata"], "")
        self.assertIn("registration new", self.komutlar())

    def test_kayitli_ama_kabul_kaydedilmemis(self):
        (temel.GECICI / "data" / "sahte-warp-kaydi").touch()
        self.assertEqual(warp.durum()["hata"], "terms")
        warp.kaydol()
        self.assertTrue(warp.durum()["hazir"])
        self.assertNotIn("registration new", self.komutlar())

    def test_ayarlar_uygulanir(self):
        warp.kaydol()
        warp.ayar_degistir(mod="proxy", aile="malware", protokol="MASQUE")
        self.assertEqual(self.komutlar()[-3:], ["mode proxy", "dns families malware", "tunnel protocol set MASQUE"])
        self.assertEqual(warp.ayarlar(), {"mod": "proxy", "aile": "malware", "protokol": "MASQUE"})
        with self.assertRaises(ValueError):
            warp.ayar_degistir(mod="yok")


if __name__ == "__main__":
    unittest.main()
