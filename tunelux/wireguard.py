"""WireGuard connections through NetworkManager.

NetworkManager brings the tunnels up and down (no root or wg-quick needed for the
active user) and hands the DNS servers to systemd-resolved. Tunelux keeps a copy of
each imported .conf file and rewrites its DNS line whenever the DNS choice changes,
so the file always matches what is in use and can be exported again.

Connections created by other VPN apps (Windscribe's utun420, Tailscale) exist only in
memory (/run/NetworkManager); they are left alone. On Ubuntu 23.10 and later saved
connections are under /run too: NetworkManager keeps them in /etc/netplan, and netplan
writes the profile as /run/NetworkManager/system-connections/netplan-….nmconnection.
"""

import ipaddress
import re
import tempfile
from pathlib import Path

from . import dns, ortak
from .ortak import KomutHatasi, calistir

AD_KALIBI = re.compile(r"^[A-Za-z0-9_=+.-]{1,15}$")   # Linux arayüz adı sınırı
CALISTIRILAN_ANAHTARLAR = ("preup", "postup", "predown", "postdown")
AMNEZIA_ANAHTARLARI = {"jc", "jmin", "jmax", "s1", "s2", "s3", "s4", "h1", "h2", "h3", "h4", "i1", "i2", "i3", "i4", "i5"}


def _ayir(satir: str) -> list[str]:
    """nmcli -t çıktısında kaçışlı (\\:) iki noktaları koruyarak alanlara böler."""
    alanlar, parca, i = [], "", 0
    while i < len(satir):
        c = satir[i]
        if c == "\\" and i + 1 < len(satir):
            parca += satir[i + 1]
            i += 2
            continue
        if c == ":":
            alanlar.append(parca)
            parca = ""
        else:
            parca += c
        i += 1
    alanlar.append(parca)
    return alanlar


# kalıcı bağlantıların dosyaları (eklentideki KALICI_YOLLAR ile aynı); ikincisi Ubuntu'nun netplan'i
KALICI_YOLLAR = ("/etc/", "/run/NetworkManager/system-connections/netplan-")


def nm_var() -> bool:
    return ortak.var_mi("nmcli")


def baglantilar() -> list[dict]:
    """[{"ad", "uuid", "aktif", "cihaz", "dns": [...], "dot": str, "dosya": Path|None}]"""
    cikti = calistir(["nmcli", "-t", "-f", "NAME,UUID,TYPE,DEVICE,ACTIVE,FILENAME", "connection", "show"])
    sonuc = []
    for satir in cikti.splitlines():
        alan = _ayir(satir)
        if len(alan) < 6 or alan[2] != "wireguard" or not alan[5].startswith(KALICI_YOLLAR):
            continue
        ad, uuid = alan[0], alan[1]
        ayrinti = calistir(["nmcli", "-t", "-g", "ipv4.dns,ipv6.dns,connection.dns-over-tls",
                            "connection", "show", uuid]).splitlines() + ["", "", ""]
        dns_listesi = [a for a in (ayrinti[0] + "," + ayrinti[1]).replace("\\", "").split(",") if a.strip()]
        kopya = ortak.WG_KLASORU / f"{ad}.conf"
        sonuc.append({"ad": ad, "uuid": uuid, "aktif": alan[4] == "yes", "cihaz": alan[3],
                      "dns": [a.strip() for a in dns_listesi], "dot": ayrinti[2].strip(),
                      "dosya": kopya if kopya.exists() else None})
    return sorted(sonuc, key=lambda b: b["ad"].lower())


def aktif_olanlar() -> list[dict]:
    return [b for b in baglantilar() if b["aktif"]]


# ---------- .conf dosyası ----------

def conf_oku(metin: str) -> list[tuple[str, list[tuple[str, str]]]]:
    """.conf dosyasını [(bölüm, [(anahtar, değer), ...]), ...] olarak döndürür."""
    bolumler: list[tuple[str, list]] = []
    for ham in metin.splitlines():
        satir = ham.split("#", 1)[0].strip()
        if not satir:
            continue
        if satir.startswith("[") and satir.endswith("]"):
            bolumler.append((satir[1:-1].strip(), []))
        elif "=" in satir and bolumler:
            anahtar, deger = satir.split("=", 1)
            bolumler[-1][1].append((anahtar.strip(), deger.strip()))
    return bolumler


def conf_dogrula(metin: str) -> dict:
    """Dosyanın gerçekten bir WireGuard yapılandırması olduğunu denetler.

    Dönen: {"dns": [...], "yok_sayilan": [...]} — yok_sayılan, NetworkManager'ın
    çalıştırmadığı PostUp gibi komut satırlarıdır. Geçersizse ValueError.
    """
    bolumler = conf_oku(metin)
    arayuz = [b for b in bolumler if b[0].lower() == "interface"]
    esler = [b for b in bolumler if b[0].lower() == "peer"]
    if len(arayuz) != 1 or not esler:
        raise ValueError("needs one [Interface] and at least one [Peer] section")
    anahtarlar = {k.lower(): v for k, v in arayuz[0][1]}
    gizleme = sorted(k for k in anahtarlar if k in AMNEZIA_ANAHTARLARI)
    if gizleme:
        raise ValueError("this is an AmneziaWG file (" + ", ".join(gizleme) + "); "
                         "NetworkManager cannot run AmneziaWG obfuscation")
    if "privatekey" not in anahtarlar:
        raise ValueError("[Interface] has no PrivateKey")
    if not any(k.lower() == "endpoint" for _b, alanlar in esler for k, _v in alanlar):
        raise ValueError("[Peer] has no Endpoint")
    dns_satiri = anahtarlar.get("dns", "")
    dns_listesi = []
    for parca in re.split(r"[\s,]+", dns_satiri):
        try:
            ipaddress.ip_address(parca)
            dns_listesi.append(parca)
        except ValueError:
            pass   # arama alanı (search domain) olabilir
    yok_sayilan = sorted({k for _b, alanlar in bolumler for k, _v in alanlar
                          if k.lower() in CALISTIRILAN_ANAHTARLAR})
    return {"dns": dns_listesi, "yok_sayilan": yok_sayilan}


def conf_dns_yaz(metin: str, adresler: list[str]) -> str:
    """[Interface] bölümündeki DNS satırını değiştirir (yoksa ekler)."""
    satirlar = metin.splitlines()
    yeni = f"DNS = {', '.join(adresler)}" if adresler else None
    bolum, arayuz_sonu, degisti = "", None, False
    cikti = []
    for satir in satirlar:
        sade = satir.split("#", 1)[0].strip()
        if sade.startswith("[") and sade.endswith("]"):
            if bolum == "interface" and arayuz_sonu is None:
                arayuz_sonu = len(cikti)
            bolum = sade[1:-1].strip().lower()
        elif bolum == "interface" and "=" in sade and sade.split("=", 1)[0].strip().lower() == "dns":
            if yeni and not degisti:
                cikti.append(yeni)
            degisti = True
            continue
        cikti.append(satir)
    if yeni and not degisti:
        konum = arayuz_sonu if arayuz_sonu is not None else len(cikti)
        while konum > 0 and not cikti[konum - 1].strip():
            konum -= 1
        cikti.insert(konum, yeni)
    return "\n".join(cikti) + "\n"


def uygun_ad(ham: str) -> str:
    ad = re.sub(r"[^A-Za-z0-9_=+.-]", "-", ham)[:15].strip("-") or "wg"
    mevcut = {b["ad"] for b in baglantilar()}
    if ad not in mevcut:
        return ad
    for i in range(2, 100):
        aday = f"{ad[:13]}-{i}"
        if aday not in mevcut:
            return aday
    raise ValueError("too many connections with this name")


def ice_aktar(dosya: Path, ad: str | None = None) -> dict:
    """.conf dosyasını NetworkManager'a ekler. Dönen: {"ad", "yok_sayilan"}"""
    metin = Path(dosya).read_text(encoding="utf-8")
    bilgi = conf_dogrula(metin)
    ad = ad or uygun_ad(Path(dosya).stem)
    if not AD_KALIBI.match(ad):
        raise ValueError(f"invalid name: {ad}")
    # nmcli bağlantı (ve arayüz) adını dosya adından alır
    with tempfile.TemporaryDirectory() as gecici:
        yol = Path(gecici) / f"{ad}.conf"
        yol.write_text(metin, encoding="utf-8")
        yol.chmod(0o600)
        calistir(["nmcli", "connection", "import", "type", "wireguard", "file", str(yol)])
    # NetworkManager içe aktarılan bağlantıyı hemen açar; kullanıcı istemeden açık kalmasın
    calistir(["nmcli", "connection", "modify", "id", ad, "connection.autoconnect", "no"])
    try:
        calistir(["nmcli", "connection", "down", "id", ad])
    except KomutHatasi:
        pass   # zaten kapalı
    ortak.dosya_yaz_gizli(ortak.WG_KLASORU / f"{ad}.conf", metin)
    ayar = ortak.ayar_oku()
    ayar["wg"][ad] = {"dns": "dosya", "ozgun_dns": bilgi["dns"], "dot": True, "nextdns": "", "ozel": ""}
    ortak.ayar_yaz(ayar)
    return {"ad": ad, "yok_sayilan": bilgi["yok_sayilan"]}


def uc_noktalar(ad: str) -> list[str]:
    """Kayıtlı .conf kopyasındaki [Peer] Endpoint sunucu adları (IP olanlar hariç)."""
    kopya = ortak.WG_KLASORU / f"{ad}.conf"
    if not kopya.exists():
        return []
    adlar = []
    for bolum, alanlar in conf_oku(kopya.read_text(encoding="utf-8")):
        if bolum.lower() != "peer":
            continue
        for k, v in alanlar:
            if k.lower() != "endpoint":
                continue
            sunucu = v.rsplit(":", 1)[0].strip("[]")
            try:
                ipaddress.ip_address(sunucu)
            except ValueError:
                adlar.append(sunucu)
    return adlar


ENGEL_CEVAPLARI = {"0.0.0.0", "::", "127.0.0.1", "::1"}


def uc_noktalari_denetle(ad: str) -> None:
    """Sunucu adı çözülemiyorsa ya da DNS onu engelliyorsa (0.0.0.0) anlaşılır bir hata verir.

    NetworkManager böyle bir bağlantıyı yine "bağlandı" sayar, ama hiçbir paket karşıya
    ulaşmaz: dışarıdan bakınca sadece internet kesilmiş gibi görünür.
    """
    import socket
    from .ceviri import _
    for sunucu in uc_noktalar(ad):
        try:
            cevaplar = {b[4][0] for b in socket.getaddrinfo(sunucu, None)}
        except socket.gaierror:
            raise KomutHatasi(_("The server name {host} could not be resolved. Check your internet connection "
                                "and DNS.").format(host=sunucu)) from None
        if cevaplar and cevaplar <= ENGEL_CEVAPLARI:
            raise KomutHatasi(_("Your DNS blocks the server name {host} (it answers {answer}). Allow it in your "
                                "DNS filter, for example the NextDNS allowlist, or write the server's IP address "
                                "in the Endpoint line.").format(host=sunucu, answer=", ".join(sorted(cevaplar))))


def ac(ad: str) -> None:
    calistir(["nmcli", "connection", "up", "id", ad], zaman_asimi=60)


def kapat(ad: str) -> None:
    calistir(["nmcli", "connection", "down", "id", ad], zaman_asimi=30)


def sil(ad: str) -> None:
    calistir(["nmcli", "connection", "delete", "id", ad])
    (ortak.WG_KLASORU / f"{ad}.conf").unlink(missing_ok=True)
    ayar = ortak.ayar_oku()
    ayar["wg"].pop(ad, None)
    ortak.ayar_yaz(ayar)


def dns_secimi(ad: str) -> dict:
    """Bağlantının kayıtlı DNS seçimi; Tunelux dışında eklenmişse şu anki DNS'i 'dosya' sayar."""
    ayar = ortak.ayar_oku()
    if ad in ayar["wg"]:
        return dict(ayar["wg"][ad])
    simdiki = next((b["dns"] for b in baglantilar() if b["ad"] == ad), [])
    return {"dns": "dosya", "ozgun_dns": dns.duz(simdiki), "dot": True, "nextdns": "", "ozel": ""}


def dns_ayarla(ad: str, secim: dict) -> list[str]:
    """DNS seçimini NetworkManager'a ve .conf kopyasına uygular. Dönen: kullanılan adresler."""
    eski = dns_secimi(ad)
    secim = {**eski, **secim}
    adresler, dot = dns.cozumle(secim, eski.get("ozgun_dns", []))
    v4 = [a for a in adresler if ipaddress.ip_address(a.split("#")[0]).version == 4]
    v6 = [a for a in adresler if ipaddress.ip_address(a.split("#")[0]).version == 6]
    ipv6_kipi = calistir(["nmcli", "-t", "-g", "ipv6.method", "connection", "show", "id", ad]).strip()
    if ipv6_kipi in ("disabled", "ignore"):
        v6 = []   # tünelde IPv6 yoksa IPv6 DNS sunucularına ulaşılamaz
    komut = ["nmcli", "connection", "modify", "id", ad,
             "ipv4.dns", ",".join(v4), "ipv4.ignore-auto-dns", "yes",
             # bu bağlantı açıkken bütün sorgular onun DNS'ine gitsin (sızıntı olmasın)
             "ipv4.dns-search", "~." if v4 or v6 else "", "ipv4.dns-priority", "-50" if v4 or v6 else "0",
             "connection.dns-over-tls", "yes" if dot else "no"]
    if ipv6_kipi not in ("disabled", "ignore"):
        komut += ["ipv6.dns", ",".join(v6), "ipv6.ignore-auto-dns", "yes"]
    calistir(komut)
    kopya = ortak.WG_KLASORU / f"{ad}.conf"
    if kopya.exists():
        ortak.dosya_yaz_gizli(kopya, conf_dns_yaz(kopya.read_text(encoding="utf-8"), dns.duz(v4 + v6)))
    ayar = ortak.ayar_oku()
    ayar["wg"][ad] = {k: secim.get(k, "") for k in ("dns", "nextdns", "ozel")} | {
        "dot": bool(secim.get("dot", True)), "ozgun_dns": eski.get("ozgun_dns", [])}
    ortak.ayar_yaz(ayar)
    # açıksa yeni DNS'i bağlantıyı koparmadan uygula
    cihaz = next((b["cihaz"] for b in baglantilar() if b["ad"] == ad and b["aktif"]), "")
    if cihaz:
        try:
            calistir(["nmcli", "device", "reapply", cihaz])
        except KomutHatasi:
            kapat(ad)
            ac(ad)
    return v4 + v6


def disa_aktar(ad: str, hedef: Path) -> None:
    kopya = ortak.WG_KLASORU / f"{ad}.conf"
    if not kopya.exists():
        raise FileNotFoundError(kopya)
    ortak.dosya_yaz_gizli(Path(hedef), kopya.read_text(encoding="utf-8"))
