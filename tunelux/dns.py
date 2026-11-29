"""DNS choices for WireGuard connections.

Each preset has plain addresses (written to the .conf file's DNS line) and, where the
provider supports it, a DNS-over-TLS server name. NetworkManager passes "address#name"
to systemd-resolved, which then encrypts the queries.
"""

import ipaddress
import re

from .ceviri import _

# kimlik → (görünen ad, IPv4, IPv6, DoT sunucu adı)
HAZIR = {
    "cloudflare": ("Cloudflare", ["1.1.1.1", "1.0.0.1"], ["2606:4700:4700::1111", "2606:4700:4700::1001"],
                   "cloudflare-dns.com"),
    "cloudflare-guvenli": ("Cloudflare (malware blocking)", ["1.1.1.2", "1.0.0.2"],
                           ["2606:4700:4700::1112", "2606:4700:4700::1002"], "security.cloudflare-dns.com"),
    "quad9": ("Quad9", ["9.9.9.9", "149.112.112.112"], ["2620:fe::fe", "2620:fe::9"], "dns.quad9.net"),
    "google": ("Google", ["8.8.8.8", "8.8.4.4"], ["2001:4860:4860::8888", "2001:4860:4860::8844"], "dns.google"),
    "adguard": ("AdGuard (ad blocking)", ["94.140.14.14", "94.140.15.15"],
                ["2a10:50c0::ad1:ff", "2a10:50c0::ad2:ff"], "dns.adguard-dns.com"),
    "mullvad": ("Mullvad (ad blocking)", ["194.242.2.3"], ["2a07:e340::3"], "adblock.dns.mullvad.net"),
}

# NextDNS: profil numarası DoT sunucu adına yazılır; düz DNS'te profil tanınmaz
NEXTDNS_V4 = ["45.90.28.0", "45.90.30.0"]
NEXTDNS_V6 = ["2a07:a8c0::", "2a07:a8c1::"]
NEXTDNS_PROFIL = re.compile(r"^[0-9a-f]{6}$")

SECIMLER = ["dosya", *HAZIR, "nextdns", "ozel"]


def secim_adi(kimlik: str) -> str:
    if kimlik == "dosya":
        return _("From the connection file")
    if kimlik == "nextdns":
        return "NextDNS"
    if kimlik == "ozel":
        return _("Custom")
    return _(HAZIR[kimlik][0])


def adresleri_ayikla(metin: str) -> list[str]:
    """Boşluk ya da virgülle ayrılmış IP adreslerini doğrular; geçersiz olanda ValueError."""
    adresler = []
    for parca in re.split(r"[\s,]+", metin.strip()):
        if not parca:
            continue
        adres, _ayirac, ad = parca.partition("#")
        ipaddress.ip_address(adres)   # geçersizse ValueError
        if ad and not re.fullmatch(r"[A-Za-z0-9.-]+", ad):
            raise ValueError(parca)
        adresler.append(parca)
    if not adresler:
        raise ValueError("empty")
    return adresler


def cozumle(secim: dict, dosyadaki: list[str]) -> tuple[list[str], bool]:
    """Seçimi NetworkManager'a verilecek adres listesine çevirir.

    secim: {"dns": kimlik, "nextdns": profil, "ozel": metin, "dot": bool}
    dosyadaki: .conf dosyasının özgün DNS satırındaki adresler
    Dönen: (adresler — DoT açıksa "adres#ad" biçiminde, DoT kullanılsın mı)
    """
    kimlik = secim.get("dns", "dosya")
    dot = bool(secim.get("dot", True))
    if kimlik in HAZIR:
        _ad, v4, v6, sunucu = HAZIR[kimlik]
        adresler = v4 + v6
        return ([f"{a}#{sunucu}" for a in adresler] if dot else adresler), dot
    if kimlik == "nextdns":
        profil = secim.get("nextdns", "").strip().lower()
        adresler = NEXTDNS_V4 + NEXTDNS_V6
        if dot and NEXTDNS_PROFIL.match(profil):
            return [f"{a}#{profil}.dns.nextdns.io" for a in adresler], True
        if dot:
            return [f"{a}#dns.nextdns.io" for a in adresler], True
        return adresler, False
    if kimlik == "ozel":
        adresler = adresleri_ayikla(secim.get("ozel", ""))
        # özel adreste DoT yalnızca "adres#ad" yazıldıysa anlamlı
        return adresler, dot and any("#" in a for a in adresler)
    # dosyadaki DNS: VPN sunucusunun kendi DNS'i genelde DoT desteklemez
    return list(dosyadaki), False


def duz(adresler: list[str]) -> list[str]:
    """'adres#ad' biçimini .conf dosyası için düz adrese çevirir."""
    return [a.split("#", 1)[0] for a in adresler]
