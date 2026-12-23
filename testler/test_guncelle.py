import hashlib
import http.server
import threading
import types
import unittest
import warnings
from unittest import mock

import temel
from tunelux import guncelle

PAKET = b"sahte paket" * 1000
OZET = hashlib.sha256(PAKET).hexdigest()
AD = "tunelux-9.9.9-1.noarch.rpm"


class Kur(unittest.TestCase):
    """Özeti tutmayan ya da özeti bulunamayan paket, paket yöneticisine hiç verilmez."""

    @classmethod
    def setUpClass(cls):
        cls.dosyalar = {}

        class Sunucu(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                veri = cls.dosyalar.get(self.path)
                self.send_response(404 if veri is None else 200)
                self.send_header("Content-Length", str(len(veri or b"")))
                self.end_headers()
                self.wfile.write(veri or b"")

            def log_message(self, *_a):
                pass
        cls.sunucu = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Sunucu)
        threading.Thread(target=cls.sunucu.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.sunucu.server_close)
        cls.addClassCleanup(cls.sunucu.shutdown)

    def setUp(self):
        warnings.simplefilter("ignore", ResourceWarning)   # 404 yanıtının gövdesi

    def kur(self, api_ozeti, sha256sums=None, govde=PAKET):
        """Paket yöneticisine verilen komutları döndürür."""
        temel.bosalt()
        komutlar = []

        def run(komut, **_a):
            komutlar.append(komut)
            return types.SimpleNamespace(returncode=0, stdout="", stderr="")
        self.dosyalar.clear()
        self.dosyalar[f"/v9.9.9/{AD}"] = govde
        if sha256sums is not None:
            self.dosyalar["/v9.9.9/SHA256SUMS"] = sha256sums.encode()
        paket = {"ad": AD, "url": f"http://127.0.0.1:{self.sunucu.server_port}/v9.9.9/{AD}", "boyut": 0}
        if api_ozeti is not None:
            paket["sha256"] = api_ozeti
        with mock.patch.object(guncelle, "subprocess", types.SimpleNamespace(run=run)), \
                mock.patch.object(guncelle, "kurulum_turu", lambda: "rpm"):
            try:
                guncelle.kur({"surum": "9.9.9", "paketler": {"rpm": paket}})
            except RuntimeError:
                self.assertEqual(komutlar, [])
                return None
        return komutlar

    def test_ozet_tutuyorsa_kurar(self):
        for ad, arg in (("API", (OZET,)), ("SHA256SUMS", (None, f"{'0' * 64}  baska.deb\n{OZET}  {AD}\n"))):
            with self.subTest(ad):
                komutlar = self.kur(*arg)
                self.assertEqual([k[:4] for k in komutlar], [["pkexec", "dnf", "install", "-y"]])

    def test_ozet_tutmuyorsa_kurmaz(self):
        self.assertIsNone(self.kur(OZET, govde=PAKET + b"x"))
        self.assertIsNone(self.kur("", f"{OZET}  {AD}\n", govde=b"kotu"))

    def test_ozet_yoksa_kurmaz(self):
        self.assertIsNone(self.kur(None))
        self.assertIsNone(self.kur("", f"{OZET}  baska.rpm\n"))
        self.assertIsNone(self.kur("bozuk"))


class Surum(unittest.TestCase):
    def test_karsilastirma(self):
        with mock.patch.object(guncelle.ortak, "SURUM", "0.12.2"):
            for surum, yeni in (("0.12.3", True), ("0.13.0", True), ("1.0.0", True), ("0.12.10", True),
                                ("0.12.2", False), ("0.12.1", False), ("0.9.9", False)):
                with self.subTest(surum=surum):
                    self.assertEqual(guncelle.yeni_mi(surum), yeni)

    def test_paket_adlari_yayin_akisiyla_ayni(self):
        akis = (temel.KOK / ".github/workflows/surum.yml").read_text(encoding="utf-8")
        for ad in guncelle.paket_adlari("${{ needs.surum.outputs.surum }}").values():
            self.assertIn(ad, akis)
        self.assertIn("SHA256SUMS", akis)


if __name__ == "__main__":
    unittest.main()
