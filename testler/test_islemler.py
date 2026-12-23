import unittest
from unittest import mock

import temel
from tunelux import islemler, ortak


class HepsiniKapat(unittest.TestCase):
    def setUp(self):
        temel.bosalt()
        self.kapanan, self.bozuk = [], set()
        acik = {"hazir": True, "durum": "bagli"}

        def kapat(ad):
            if ad in self.bozuk:
                raise ortak.KomutHatasi("timed out")
            self.kapanan.append(ad)
        for modul, ad, deger in (
                (islemler.wireguard, "nm_var", lambda: True), (islemler.wireguard, "kapat", kapat),
                (islemler.wireguard, "aktif_olanlar", lambda: [{"ad": "ev"}, {"ad": "is"}]),
                (islemler.windscribe, "kurulu", lambda: True), (islemler.windscribe, "durum", lambda: dict(acik)),
                (islemler.windscribe, "kes", lambda: kapat("windscribe")),
                (islemler.warp, "kurulu", lambda: True), (islemler.warp, "durum", lambda: dict(acik)),
                (islemler.warp, "kes", lambda: kapat("warp"))):
            yama = mock.patch.object(modul, ad, deger)
            yama.start()
            self.addCleanup(yama.stop)

    def test_hepsi(self):
        islemler.hepsini_kapat()
        self.assertEqual(self.kapanan, ["ev", "is", "windscribe", "warp"])

    def test_biri_kapanmazsa_digerleri_yine_kapanir(self):
        self.bozuk = {"ev", "windscribe"}
        with self.assertRaises(ortak.KomutHatasi) as hata:
            islemler.hepsini_kapat()
        self.assertEqual(self.kapanan, ["is", "warp"])
        self.assertIn("ev: timed out", str(hata.exception))
        self.assertIn("Windscribe: timed out", str(hata.exception))

    def test_haric(self):
        islemler.wireguardlari_kapat(haric="ev")
        self.assertEqual(self.kapanan, ["is"])

    def test_ayni_anda_tek_vpn(self):
        with mock.patch.object(islemler.windscribe, "baglan", lambda konum: self.kapanan.append(f"aç:{konum}")):
            islemler.windscribe_ac("DE")
            self.assertEqual(self.kapanan, ["ev", "is", "warp", "aç:DE"])
            self.kapanan.clear()
            ortak.ayar_yaz({**ortak.ayar_oku(), "tek_vpn": False})
            islemler.windscribe_ac("DE")
            self.assertEqual(self.kapanan, ["aç:DE"])


if __name__ == "__main__":
    unittest.main()
