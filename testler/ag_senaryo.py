#!/usr/bin/env python3
"""One network scenario for the root helper (veri/tunelux-tailscale-uyum), with real packets.

test_ag.py runs each of these inside `unshare` (own network, mounts and processes), so nothing
reaches the computer's real network, routes or firewall. Two virtual computers, A and B, are
on the same local network (192.168.1.0/24, a veth pair). The helper runs unmodified except for
three paths: its settings, its state file and /sys/class/net (a virtual card has no "device").

    A  192.168.1.1  card ea   tunnel tunx (10.66.66.1)
    B  192.168.1.2  card eb   tunnel tunx (10.66.66.2)
"""

import json
import os
import select
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

YARDIMCI = Path(os.environ.get("TUNELUX_YARDIMCI")
                or Path(__file__).resolve().parent.parent / "veri" / "tunelux-tailscale-uyum")
hatalar = []


def esit(ad, gercek, beklenen):
    if gercek != beklenen:
        hatalar.append(ad)
        if isinstance(gercek, set) and isinstance(beklenen, set):
            print(f"  YANLIŞ {ad}: eksik {sorted(beklenen - gercek)}, fazla {sorted(gercek - beklenen)}")
        else:
            print(f"  YANLIŞ {ad}: {gercek!r}, beklenen {beklenen!r}")
    else:
        print(f"  doğru  {ad}")


def calis(*komut, girdi=None, hata_olabilir=False):
    r = subprocess.run([str(k) for k in komut], input=girdi, capture_output=True, text=True)
    if r.returncode and not hata_olabilir:
        raise RuntimeError(f"{' '.join(map(str, komut))}: {r.stderr.strip()}")
    return r.stdout


# ---------- sanal bilgisayarlar ----------

class Bilgisayar:
    def __init__(self, ad: str, kok: Path, no: int):
        self.ad, self.no, self.adres, self.klasor = ad, no, f"192.168.1.{no}", kok / ad
        self.kart = f"e{ad.lower()}"
        (self.klasor / "etc").mkdir(parents=True)
        (self.klasor / "net").mkdir()
        betik = YARDIMCI.read_text(encoding="utf-8")
        for eski, yeni in (("ISARETLER=/etc/tunelux\n", f"ISARETLER={self.klasor}/etc\n"),
                           ("DURUM_DOSYASI=/run/tunelux/yerel.json\n", f"DURUM_DOSYASI={self.klasor}/run/yerel.json\n"),
                           ("/sys/class/net/", f"{self.klasor}/net/")):
            if eski not in betik:
                raise RuntimeError(f"the helper no longer contains {eski!r}; update ag_senaryo.py")
            betik = betik.replace(eski, yeni)
        islevler, ayrac, _ = betik.partition('\nif [ "${1:-}" = "--kaldir" ]')
        if not ayrac:
            raise RuntimeError("the helper's --kaldir block was not found; update ag_senaryo.py")
        (self.klasor / "tam.sh").write_text(betik)
        (self.klasor / "islevler.sh").write_text(islevler)
        calis("ip", "netns", "add", ad)
        self.ip("link", "set", "lo", "up")

    def komut(self, *komut):
        return ["ip", "netns", "exec", self.ad, *map(str, komut)]

    def ip(self, *arg, **k):
        return calis("ip", "-n", self.ad, *arg, **k)

    def nft(self, *arg, **k):
        return calis(*self.komut("nft", *arg), **k)

    def uygula(self, islev="yerel_koru"):
        r = subprocess.run(self.komut("bash", "-c", f". {self.klasor}/islevler.sh; {islev}"),
                           capture_output=True, text=True)
        if r.stderr.strip():
            esit(f"{self.ad}: {islev} hata yazmadı", r.stderr.strip(), "")

    def isaret(self, *adlar):
        """Ayar dosyaları: yalnızca verilenler dursun."""
        for d in (self.klasor / "etc").iterdir():
            d.unlink()
        for ad in adlar:
            (self.klasor / "etc" / ad).touch()

    def gercek_kart(self, ad):
        (self.klasor / "net" / ad / "device").mkdir(parents=True, exist_ok=True)

    def tunel_ac(self):
        (self.klasor / "net" / "tunx").mkdir(exist_ok=True)
        (self.klasor / "net" / "tunx" / "uevent").write_text("DEVTYPE=wireguard\n")

    def cikis(self, hedef, *arg):
        parca = self.ip("route", "get", hedef, *arg).split()
        return parca[parca.index("dev") + 1]

    def bizim_kurallar(self):
        return self.ip("rule").count("lookup 7731"), len(self.ip("route", "show", "table", "7731",
                                                                 hata_olabilir=True).splitlines())


def ag_kur(vpn=("A", "B")) -> tuple[Bilgisayar, Bilgisayar]:
    calis("mount", "-t", "tmpfs", "t", "/run")
    kok = Path(tempfile.mkdtemp(prefix="tunelux-ag-", dir="/run"))
    a, b = Bilgisayar("A", kok, 1), Bilgisayar("B", kok, 2)
    calis("ip", "link", "add", a.kart, "netns", "A", "type", "veth", "peer", "name", b.kart, "netns", "B")
    for x in (a, b):
        x.ip("addr", "add", f"{x.adres}/24", "brd", "+", "dev", x.kart)
        x.ip("link", "set", x.kart, "up")
        x.ip("route", "add", "default", "via", "192.168.1.254", "dev", x.kart, "metric", "100")
        x.gercek_kart(x.kart)
        if x.ad in vpn:
            wireguard_ac(x)
    return a, b


def wireguard_ac(x):
    """NetworkManager'ın tüm trafik WireGuard'ı gibi: kendi tablosu, önünde main'in özel rotaları."""
    x.ip("link", "add", "tunx", "type", "dummy")
    x.ip("addr", "add", f"10.66.66.{x.no}/32", "dev", "tunx")
    x.ip("link", "set", "tunx", "up", "multicast", "on")
    x.ip("route", "add", "default", "dev", "tunx", "table", "52205")
    x.ip("rule", "add", "not", "fwmark", "0xcbed", "lookup", "52205", "priority", "30811")
    x.ip("rule", "add", "lookup", "main", "suppress_prefixlength", "0", "priority", "30810")
    x.tunel_ac()


def duvar_kur(x, tablo="windscribe"):
    """Windscribe'ın kill switch'i / WARP'ın güvenlik duvarı gibi: tünel dışında her şey kesik."""
    x.nft("-f", "-", girdi=f"""table inet {tablo} {{
        chain input {{ type filter hook input priority 0; policy drop; iifname {{ "lo", "tunx" }} accept; }}
        chain output {{ type filter hook output priority 0; policy drop; oifname {{ "lo", "tunx" }} accept; }}
    }}""")


def degisiklikler(x, islev) -> str:
    """islev çalışırken x'in rota, yönlendirme kuralı ve güvenlik duvarında olan değişiklikler."""
    izleyenler = [subprocess.Popen(x.komut(*k), stdout=subprocess.PIPE, text=True) for k in (
        ("ip", "monitor", "route", "rule"), ("nft", "monitor"))]
    time.sleep(.5)
    islev()
    time.sleep(.5)
    for i in izleyenler:
        i.terminate()
    return "".join(i.communicate()[0] for i in izleyenler)


# ---------- gerçek paketler ----------
# paket: (ad, "udp"|"tcp", hedef adres, port, kaynak portu)

def gecenler(gonderen, alan, paketler) -> set:
    """Paketlerden alıcıya ulaşanların adları. Alıcı, programların çoğu gibi arayüz seçmeden dinler."""
    alici = subprocess.Popen(alan.komut(sys.executable, "-I", __file__, "_dinle", json.dumps(paketler)),
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    alici.stdout.readline()
    subprocess.run(gonderen.komut(sys.executable, "-I", __file__, "_gonder", json.dumps(paketler)), check=True)
    return set(json.loads(alici.communicate("")[0]))


def _soket(hedef, tur):
    s = socket.socket(socket.AF_INET6 if ":" in hedef else socket.AF_INET, tur)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    if ":" in hedef:
        s.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
    return s


def _dinle(paketler):
    soketler = {}
    for _ad, tur, hedef, port, _kaynak in paketler:
        anahtar = (tur, ":" in hedef, port)
        if anahtar not in soketler:
            s = soketler[anahtar] = _soket(hedef, socket.SOCK_DGRAM if tur == "udp" else socket.SOCK_STREAM)
            s.bind(("::" if ":" in hedef else "", port))
            if tur == "tcp":
                s.listen()
        if hedef.startswith(("224.", "239.")):
            soketler[anahtar].setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP,
                                         socket.inet_aton(hedef) + b"\0" * 4)
    print("hazir", flush=True)
    ulasan, son = [], None
    while son is None or time.monotonic() < son:
        for s in select.select([*soketler.values(), *([sys.stdin] if son is None else [])], [], [], .1)[0]:
            if s is sys.stdin:                       # gönderen bitirdi: yoldakiler için biraz daha bekle
                son = time.monotonic() + .4
            elif s.type == socket.SOCK_STREAM:
                c, _ = s.accept()
                c.settimeout(2)
                ulasan.append(c.recv(99).decode())
            else:
                ulasan.append(s.recv(99).decode())
    print(json.dumps(ulasan))


def _gonder(paketler):
    def tcp(ad, hedef, port):
        s = _soket(hedef, socket.SOCK_STREAM)
        s.settimeout(1.5)
        try:
            s.connect((hedef, port))
            s.sendall(ad.encode())
        except OSError:
            pass
    # Çok noktaya yayından SONRA yerel ağa TCP sürüyor mu: "metric 1" olmazsa çekirdek ikisinin rotasını aynı
    # önbellekte tutar ve TCP "Network is unreachable" olur. Önbellek işlemci başına: hep aynı işlemcide kal.
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    for ad, tur, hedef, port, kaynak in paketler:
        if tur == "udp":
            s = _soket(hedef, socket.SOCK_DGRAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            try:
                s.bind(("::" if ":" in hedef else "", kaynak))
                s.sendto(ad.encode(), (hedef, port))
            except OSError:
                pass
    isler = [threading.Thread(target=tcp, args=(p[0], p[2], p[3])) for p in paketler if p[1] == "tcp"]
    for i in isler:
        i.start()
    for i in isler:
        i.join()


def kanallar(alan):
    """Yerel ağdaki programların kullandığı yollar."""
    return [("LocalSend duyurusu", "udp", "224.0.0.167", 53317, 0), ("mDNS", "udp", "224.0.0.251", 5353, 0),
            ("SSDP", "udp", "239.255.255.250", 1900, 0), ("yayın", "udp", "255.255.255.255", 9999, 0),
            ("UDP", "udp", alan.adres, 7777, 0), ("TCP", "tcp", alan.adres, 22, 0),
            ("LocalSend aktarımı", "tcp", alan.adres, 53317, 0)]


HEPSI = {"LocalSend duyurusu", "mDNS", "SSDP", "yayın", "UDP", "TCP", "LocalSend aktarımı"}


def olc(gonderen, alan):
    return gecenler(gonderen, alan, kanallar(alan))


# ---------- senaryolar ----------

def izin_wireguard():
    """Always allow, WireGuard: cihazlar iki yönde birbirini bulur ve bağlanır; gerisi tünelde kalır."""
    a, b = ag_kur()
    esit("ayar yokken duyurular tünele gidiyor (deneme geçerli)", olc(a, b), {"UDP", "TCP", "LocalSend aktarımı"})
    for x in (a, b):
        x.isaret("yerel")
        x.uygula()
    esit("A→B", olc(a, b), HEPSI)
    esit("B→A", olc(b, a), HEPSI)
    esit("internet ve diğer çok noktaya yayın tünelde",
         {h: a.cikis(h) for h in ("1.1.1.1", "11.0.0.1", "225.1.2.3", "239.1.1.1")},
         dict.fromkeys(("1.1.1.1", "11.0.0.1", "225.1.2.3", "239.1.1.1"), "tunx"))
    esit("arayüzünü kendi seçen program etkilenmiyor", a.cikis("224.0.0.251", "oif", "tunx"), "tunx")


def _izin_duvarli(tablo):
    a, b = ag_kur()
    for x in (a, b):
        duvar_kur(x, tablo)
        x.isaret("yerel")
        x.uygula()
    esit("kutu kapalı, A→B: yalnızca yazıcı bulma", olc(a, b), {"mDNS"})
    esit("kutu kapalı, B→A: yalnızca yazıcı bulma", olc(b, a), {"mDNS"})
    for x in (a, b):
        x.isaret("yerel", "yerel-gelen")
        x.uygula()
    esit("kutu açık, A→B", olc(a, b), HEPSI)
    esit("kutu açık, B→A", olc(b, a), HEPSI)


def izin_windscribe():
    """Always allow, Windscribe'ın duvarı: gelen bağlantılar yalnızca kutu açıkken."""
    _izin_duvarli("windscribe")


def izin_warp():
    """Always allow, WARP'ın duvarı: gelen bağlantılar yalnızca kutu açıkken."""
    _izin_duvarli("cloudflare-warp")


def yazici():
    """VPN'i ve duvarı olmayan bir cihaz (yazıcı, NAS): ona ulaşılır, o bağlantı başlatamaz."""
    a, b = ag_kur(vpn=("A",))
    duvar_kur(a)
    a.uygula()
    esit("VPN'e bırak: Windscribe yerel ağı kesiyor", olc(a, b), set())
    a.isaret("yerel")
    a.uygula()
    esit("A→yazıcı", olc(a, b), HEPSI)
    esit("yazıcı→A", olc(b, a), {"mDNS"})


def yalnizca_yerel_ag():
    """Kutu açıkken bile yerel ağın dışındaki bir adres içeri giremez."""
    a, b = ag_kur(vpn=("A",))
    b.ip("addr", "add", "203.0.113.9/32", "dev", b.kart)
    a.ip("route", "add", "203.0.113.9", "dev", a.kart)
    paket = [("dışarıdan", "udp", a.adres, 7777, 0)]
    b.ip("route", "replace", f"{a.adres}/32", "dev", b.kart, "src", "203.0.113.9")
    esit("duvar yokken ulaşıyor (deneme geçerli)", gecenler(b, a, paket), {"dışarıdan"})
    duvar_kur(a)
    a.isaret("yerel", "yerel-gelen")
    a.uygula()
    esit("duvar varken kesiliyor", gecenler(b, a, paket), set())
    b.ip("route", "del", f"{a.adres}/32")
    esit("aynı cihaz yerel ağ adresiyle ulaşıyor", gecenler(b, a, paket), {"dışarıdan"})


def ayar_degisince():
    """Kurallar ayarı izler, gereksiz yere yeniden yazılmaz, kapatınca iz kalmaz."""
    a, _b = ag_kur()
    duvar_kur(a)
    a.ip("rule", "add", "to", "172.31.9.0/24", "lookup", "999", "priority", "30809")   # başkasının kuralı
    temiz = a.ip("rule"), a.nft("list", "ruleset")
    a.isaret("yerel")
    a.uygula()
    esit("rota ve kural sayısı", a.bizim_kurallar(), (4, 4))
    once = a.ip("rule"), a.nft("-a", "list", "ruleset")
    olaylar = degisiklikler(a, a.uygula)
    esit("değişiklik yokken dokunmuyor", (a.ip("rule"), a.nft("-a", "list", "ruleset"), olaylar), (*once, ""))
    a.isaret("yerel", "yerel-gelen")
    a.uygula()
    esit("kutu açılınca duvar yenileniyor", a.nft("list", "ruleset") == once[1], False)
    a.isaret("yerel")
    a.uygula()
    a.isaret("yerel-gelen")   # kutunun dosyası unutulmuş olsa bile
    a.uygula()
    esit("VPN'e bırak: her şey eskisi gibi", (a.ip("rule"), a.nft("list", "ruleset")), temiz)
    esit("tablo boş", a.bizim_kurallar(), (0, 0))


def ag_degisince():
    """Başka ağa geçince kurallar yeni ağa ve karta geçer; aynı ağa iki kartla bağlıyken varsayılan kart."""
    a, _b = ag_kur()
    a.isaret("yerel")
    a.ip("link", "add", "wa", "type", "veth", "peer", "name", "wb")
    a.ip("link", "set", "wb", "up")
    a.ip("addr", "add", "192.168.1.77/24", "dev", "wa")
    a.ip("link", "set", "wa", "up")
    a.ip("route", "add", "default", "via", "192.168.1.254", "dev", "wa", "metric", "600")
    a.gercek_kart("wa")
    a.uygula()
    esit("iki kart, aynı ağ: metric'i küçük olan", (a.cikis("192.168.1.9"), a.cikis("224.0.0.167")), (a.kart, a.kart))
    a.ip("addr", "flush", "dev", a.kart)
    a.ip("addr", "flush", "dev", "wa")
    a.ip("addr", "add", "192.168.50.7/24", "dev", "wa")
    a.uygula()
    esit("yeni ağ", (a.cikis("192.168.50.9"), a.cikis("224.0.0.167"), a.cikis("192.168.1.9")), ("wa", "wa", "tunx"))
    a.ip("addr", "flush", "dev", "wa")
    a.uygula()
    esit("ağ yokken kural da yok", a.bizim_kurallar(), (0, 0))
    a.ip("addr", "add", "10.0.0.5/7", "dev", "wa")
    a.uygula()
    esit("genel adresleri de kapsayan ağ yerel sayılmıyor", a.bizim_kurallar(), (0, 0))


def engelle():
    """Block: yerel ağın hangi adresleri kullanırsa kullansın kesilmesi; DHCP ve internet hariç."""
    a, b = ag_kur(vpn=())
    a.ip("route", "del", "default")
    a.ip("route", "add", "default", "via", b.adres, "dev", a.kart)
    for x, son in ((a, 5), (b, 66)):
        x.ip("addr", "add", f"11.0.0.{son}/8", "dev", x.kart)
        x.ip("addr", "add", f"2001:db8:1::{son}/64", "dev", x.kart, "nodad")
    b.ip("addr", "add", "198.51.100.7/32", "dev", b.kart)      # yönlendiricinin ardı (ör. VPN sunucusu)
    gelen = [("192.168.x", "udp", a.adres, 9001, 0), ("genel aralık 11.x", "udp", "11.0.0.5", 9002, 0),
             ("genel IPv6", "udp", "2001:db8:1::5", 9003, 0), ("kaynak portu 67", "udp", a.adres, 9004, 67),
             ("TCP", "tcp", a.adres, 9005, 0), ("DHCP yanıtı", "udp", a.adres, 68, 67)]
    giden = [("192.168.x", "udp", b.adres, 9001, 0), ("genel aralık 11.x", "udp", "11.0.0.66", 9002, 0),
             ("genel IPv6", "udp", "2001:db8:1::66", 9003, 0), ("yayın", "udp", "255.255.255.255", 9004, 0),
             ("LocalSend duyurusu", "udp", "224.0.0.167", 53317, 0), ("TCP", "tcp", b.adres, 9005, 0),
             ("DHCP isteği", "udp", b.adres, 67, 68), ("internet", "udp", "198.51.100.7", 9006, 0)]
    a.isaret("yerel-engel")
    a.uygula("yerel_engelle")
    esit("VPN kapalıyken hiçbir şey kesilmiyor", (gecenler(b, a, gelen), gecenler(a, b, giden)),
         ({p[0] for p in gelen}, {p[0] for p in giden}))
    a.tunel_ac()
    a.uygula("yerel_engelle")
    esit("gelen: yalnızca DHCP", gecenler(b, a, gelen), {"DHCP yanıtı"})
    esit("giden: yalnızca DHCP ve internet", gecenler(a, b, giden), {"DHCP isteği", "internet"})
    esit("değişiklik yokken dokunmuyor", degisiklikler(a, lambda: a.uygula("yerel_engelle")), "")
    a.ip("addr", "add", "172.20.0.5/16", "dev", a.kart)
    a.uygula("yerel_engelle")
    esit("yeni ağ da kesiliyor", "172.20.0.0/16" in a.nft("list", "ruleset"), True)
    a.isaret()
    a.uygula("yerel_engelle")
    esit("kapatınca tablo kalkıyor", a.nft("list", "ruleset"), "")


def tailscale():
    """Tailscale adresleri başka bir VPN'in kurallarının önünde; ayar kapalıyken hiçbir şey yok."""
    a, _b = ag_kur()
    a.ip("link", "add", "tailscale0", "type", "dummy")
    a.ip("link", "set", "tailscale0", "up")
    a.ip("route", "add", "100.64.0.9", "dev", "tailscale0", "table", "52")
    a.ip("rule", "add", "lookup", "52", "priority", "5270")
    a.ip("rule", "add", "not", "fwmark", "0xcbed", "lookup", "52205", "priority", "5000")   # VPN sonra bağlandı
    duvar_kur(a)
    esit("servis yokken tünele gidiyor (deneme geçerli)", a.cikis("100.64.0.9"), "tunx")
    a.uygula("uygula")
    esit("Tailscale'e gidiyor", (a.cikis("100.64.0.9"), a.cikis("1.1.1.1")), ("tailscale0", "tunx"))
    esit("duvarda izin", a.nft("list", "ruleset").count('"tailscale0" accept'), 2)
    a.isaret("yerel")
    a.uygula("uygula")
    a.ip("rule", "add", "not", "fwmark", "0xcbed", "lookup", "52205", "priority", "3000")   # yeniden bağlandı
    esit("VPN yeniden bağlanınca öne geçiyor (deneme geçerli)", (a.cikis("100.64.0.9"), a.cikis("192.168.1.2")),
         ("tunx", "tunx"))
    a.uygula("uygula")
    esit("Tailscale ve yerel ağ yeniden önde", (a.cikis("100.64.0.9"), a.cikis("192.168.1.2"), a.cikis("1.1.1.1")),
         ("tailscale0", a.kart, "tunx"))
    a.isaret("tailscale-kapali")
    a.uygula("uygula")
    esit("ayar kapalı", (a.cikis("100.64.0.9"), a.nft("list", "ruleset").count("tailscale0")), ("tunx", 0))


def servis():
    """Servisin tamamı: ayar değişince (USR1) hemen uygular, sonra uyur, --kaldir iz bırakmaz."""
    a, _b = ag_kur()
    duvar_kur(a)
    temiz = a.ip("rule"), a.nft("list", "ruleset")
    s = subprocess.Popen(a.komut("bash", a.klasor / "tam.sh"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def durum():
        try:
            return json.loads((a.klasor / "run" / "yerel.json").read_text())
        except (OSError, ValueError):
            return {}

    def bekle(ad, kosul, en_cok=15):
        son = time.monotonic() + en_cok
        while not kosul() and time.monotonic() < son:
            time.sleep(.05)
        esit(ad, kosul(), True)
    bekle("durum dosyası", lambda: durum().get("aglar") == ["192.168.1.0/24"])
    time.sleep(1.5)          # servis izlemeye dönsün; USR1 beklerken gelsin
    for isaret, alan in (("yerel-engel", "engel_etkin"), ("yerel", "koruma")):
        a.isaret(isaret)
        s.send_signal(signal.SIGUSR1)
        bekle(f"{isaret} uygulandı", lambda alan=alan: durum().get(alan) is True)
        time.sleep(1.5)
    esit("oturduktan sonra kendi kendini tetiklemiyor", degisiklikler(a, lambda: time.sleep(2.5)), "")
    s.terminate()
    s.wait(5)
    calis(*a.komut("bash", a.klasor / "tam.sh", "--kaldir"))
    esit("--kaldir iz bırakmıyor", (a.ip("rule"), a.nft("list", "ruleset")), temiz)


SENARYOLAR = {f.__name__: f for f in (izin_wireguard, izin_windscribe, izin_warp, yazici, yalnizca_yerel_ag,
                                      ayar_degisince, ag_degisince, engelle, tailscale, servis)}

if __name__ == "__main__":
    if sys.argv[1] in ("_dinle", "_gonder"):
        globals()[sys.argv[1]](json.loads(sys.argv[2]))
    else:
        SENARYOLAR[sys.argv[1]]()
        sys.exit(bool(hatalar))
