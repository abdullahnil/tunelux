import re
import unittest
from unittest import mock

import temel
from tunelux import ortak, wireguard

CONF = """[Interface]
PrivateKey = anahtar=
Address = 10.0.0.2/32
DNS = 1.1.1.1, ev.lan
PostUp = iptables -A x

[Peer]
PublicKey = acik=
Endpoint = vpn.example.com:51820
AllowedIPs = 0.0.0.0/0
"""


class Conf(unittest.TestCase):
    def test_dogrula(self):
        self.assertEqual(wireguard.conf_dogrula(CONF), {"dns": ["1.1.1.1"], "yok_sayilan": ["PostUp"]})

    def test_gecersizler(self):
        for ad, metin in (("boş", ""), ("Peer yok", CONF.split("[Peer]")[0]),
                          ("Endpoint yok", CONF.replace("Endpoint", "#Endpoint")),
                          ("anahtar yok", CONF.replace("PrivateKey", "#PrivateKey")),
                          ("AmneziaWG", CONF.replace("[Peer]", "Jc = 4\n[Peer]"))):
            with self.subTest(ad), self.assertRaises(ValueError):
                wireguard.conf_dogrula(metin)

    def test_dns_yaz(self):
        yeni = wireguard.conf_dns_yaz(CONF, ["9.9.9.9", "2620:fe::fe"])
        self.assertEqual(yeni, CONF.replace("DNS = 1.1.1.1, ev.lan", "DNS = 9.9.9.9, 2620:fe::fe"))
        self.assertNotIn("DNS", wireguard.conf_dns_yaz(CONF, []))

    def test_dns_satiri_yoksa_interface_bolumune_eklenir(self):
        dnssiz = CONF.replace("DNS = 1.1.1.1, ev.lan\n", "")
        yeni = wireguard.conf_dns_yaz(dnssiz, ["9.9.9.9"])
        self.assertEqual(wireguard.conf_dogrula(yeni)["dns"], ["9.9.9.9"])
        self.assertEqual(yeni.count("DNS = "), 1)
        # yalnızca [Interface]
        self.assertEqual(wireguard.conf_dns_yaz("[Interface]\nPrivateKey = a", ["9.9.9.9"]),
                         "[Interface]\nPrivateKey = a\nDNS = 9.9.9.9\n")

    def test_birden_cok_dns_satiri_teke_iner(self):
        yeni = wireguard.conf_dns_yaz(CONF.replace("[Peer]", "dns = 8.8.8.8\n[Peer]"), ["9.9.9.9"])
        self.assertEqual(re.findall(r"(?im)^dns.*$", yeni), ["DNS = 9.9.9.9"])


class Baglantilar(unittest.TestCase):
    NMCLI = "\n".join((
        "ev:u1:wireguard:ev:yes:/etc/NetworkManager/system-connections/ev.nmconnection",
        r"is\:ofis:u2:wireguard::no:/etc/NetworkManager/system-connections/is.nmconnection",
        "ubuntu:u3:wireguard::no:/run/NetworkManager/system-connections/netplan-NM-u3.nmconnection",
        "gecici:u4:wireguard:wg9:yes:/run/NetworkManager/system-connections/gecici.nmconnection",
        "Kablo:u5:802-3-ethernet:eno1:yes:/etc/NetworkManager/system-connections/Kablo.nmconnection"))

    def test_kalici_olanlar_listelenir(self):
        def calistir(komut, zaman_asimi=30):
            return self.NMCLI if "NAME,UUID,TYPE,DEVICE,ACTIVE,FILENAME" in komut else "1.1.1.1,9.9.9.9\n\nyes\n"
        with mock.patch.object(wireguard, "calistir", calistir):
            liste = wireguard.baglantilar()
        self.assertEqual([b["ad"] for b in liste], ["ev", "is:ofis", "ubuntu"])
        self.assertEqual([b["aktif"] for b in liste], [True, False, False])
        self.assertEqual((liste[0]["dns"], liste[0]["dot"]), (["1.1.1.1", "9.9.9.9"], "yes"))

    def test_eklentiyle_ayni_yollar(self):
        js = (temel.KOK / "eklenti" / ortak.EKLENTI / "extension.js").read_text(encoding="utf-8")
        yollar = re.search(r"const KALICI_YOLLAR = \[(.*?)\]", js, re.S).group(1)
        self.assertEqual(tuple(re.findall(r"'([^']+)'", yollar)), wireguard.KALICI_YOLLAR)


if __name__ == "__main__":
    unittest.main()
