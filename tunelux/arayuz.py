"""Main window (GTK 4 + libadwaita)."""

import re
import subprocess
import sys
import threading

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, GObject, Gtk  # noqa: E402

from . import dns, guncelle, islemler, kayit, ortak, tailscale, warp, windscribe, wireguard, yerel  # noqa: E402
from .ceviri import DIL_ADLARI, _, _n  # noqa: E402
from .ortak import KomutHatasi  # noqa: E402

YENILEME_SN = 3

# Güç düğmesi ve WS / WG / CF rozetleri. Renkler temadan gelir (vurgu rengi, metin rengi),
# böylece açık/koyu temaya ve GNOME'un vurgu rengi seçimine uyar.
CSS = """
.tunelux-guc { min-width: 92px; min-height: 92px; padding: 0; }
.tunelux-guc image { -gtk-icon-size: 38px; }
.tunelux-guc.tunelux-acik { background-color: @accent_bg_color; color: @accent_fg_color; }
.tunelux-guc.tunelux-acik:hover { background-color: mix(@accent_bg_color, @accent_fg_color, 0.1); }
.tunelux-rozet { font-weight: bold; font-size: 0.8em; min-width: 26px; padding: 3px 6px;
                 border-radius: 7px; background-color: alpha(currentColor, 0.1); }
.tunelux-rozet.tunelux-acik { background-color: @accent_bg_color; color: @accent_fg_color; }
.tunelux-tutamak { opacity: 0.45; }
.tunelux-tutamak:hover { opacity: 0.9; }
row.tunelux-birak-ust { box-shadow: inset 0 2px @accent_color; }
row.tunelux-birak-alt { box-shadow: inset 0 -2px @accent_color; }
/* WireGuard bağlantıları açılır satırın içinde açılır satırlardır: libadwaita'nın ok kuralı
   dıştakinin açık durumunu da sayar, içtekilerin oku kapalıyken de yukarı bakar */
row.expander row.expander:not(:checked) image.expander-row-arrow { -gtk-icon-transform: rotate(0.5turn); opacity: 0.55; }
row.expander row.expander:checked image.expander-row-arrow { -gtk-icon-transform: rotate(0turn); opacity: 1; }
"""
_css_yuklu = False


def css_yukle():
    global _css_yuklu
    if _css_yuklu:
        return
    saglayici = Gtk.CssProvider()
    if hasattr(saglayici, "load_from_string"):
        saglayici.load_from_string(CSS)
    else:   # GTK 4.10 ve öncesi
        saglayici.load_from_data(CSS, -1)
    Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), saglayici,
                                              Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    _css_yuklu = True


def arka_planda(is_, bitince=None, hata=None):
    """is_() iş parçacığında çalışır; sonucu ana döngüde bitince(sonuc) / hata(istisna) alır."""
    def calis():
        try:
            sonuc = is_()
        except Exception as e:   # noqa: BLE001 — her hata kullanıcıya gösterilir
            if hata:
                GLib.idle_add(hata, e)
            return
        if bitince:
            GLib.idle_add(bitince, sonuc)
    threading.Thread(target=calis, daemon=True).start()


def _windscribe_alt_yazi(d: dict) -> str:
    if not d.get("hazir"):
        if d.get("hata") == "not-installed":
            return _("Windscribe is not installed")
        if d.get("hata") == "not-running":
            return _("The Windscribe app is closed · turning this on starts it")
        return _("The Windscribe app is not responding")
    if d["giris"] and d["giris"] != "Logged in":
        return _("Log in to the Windscribe app first")
    if d["durum"] == "bagli":
        return _("Connected · {location} · {ip}").format(location=d["konum"], ip=d["ip"])
    if d["durum"] == "baglaniyor":
        return _("Connecting to {location}…").format(location=d["konum"])
    if d["durum"] == "kesiliyor":
        return _("Disconnecting…")
    if d["durum"] == "hata":
        return _("Error: {message}").format(message=d["hata"])
    return _("Disconnected")


def _dns_ozeti(b: dict) -> str:
    if not b["dns"]:
        return _("no DNS set")
    sunucular = dns.duz(b["dns"])
    sifreli = b["dot"] == "2" or any("#" in a for a in b["dns"])
    metin = ", ".join(sunucular[:2]) + (" …" if len(sunucular) > 2 else "")
    return _("DNS {servers} (encrypted)").format(servers=metin) if sifreli else _("DNS {servers}").format(servers=metin)


class WgSatiri(Adw.ExpanderRow):
    """One WireGuard connection: on/off switch, DNS choice, export and remove."""

    def __init__(self, pencere, b: dict):
        super().__init__(title=b["ad"])
        self.pencere = pencere
        self.ad = b["ad"]
        self._sessiz = False

        self.anahtar = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.anahtar.connect("notify::active", self._anahtar_degisti)
        self.add_suffix(self.anahtar)

        secim = wireguard.dns_secimi(self.ad)
        self.dns_satiri = Adw.ComboRow(title=_("DNS"),
                                       model=Gtk.StringList.new([dns.secim_adi(k) for k in dns.SECIMLER]))
        self.dns_satiri.set_selected(dns.SECIMLER.index(secim.get("dns", "dosya"))
                                     if secim.get("dns") in dns.SECIMLER else 0)
        if secim.get("ozgun_dns"):
            self.dns_satiri.set_subtitle(_("File: {servers}").format(servers=", ".join(secim["ozgun_dns"])))
        self.dns_satiri.connect("notify::selected", self._dns_secildi)
        self.add_row(self.dns_satiri)

        self.nextdns = Adw.EntryRow(title=_("NextDNS profile ID"), text=secim.get("nextdns", ""),
                                    show_apply_button=True)
        self.nextdns.connect("apply", lambda *_a: self._uygula())
        self.add_row(self.nextdns)

        self.ozel = Adw.EntryRow(title=_("DNS servers (space separated, address#name for DoT)"),
                                 text=secim.get("ozel", ""), show_apply_button=True)
        self.ozel.connect("apply", lambda *_a: self._uygula())
        self.add_row(self.ozel)

        self.dot = Adw.SwitchRow(title=_("Encrypted DNS (DNS over TLS)"),
                                 subtitle=_("Queries are encrypted even inside the tunnel"),
                                 active=bool(secim.get("dot", True)))
        self.dot.connect("notify::active", lambda *_a: self._uygula())
        self.add_row(self.dot)

        islem = Adw.ActionRow(title=_("Connection file"))
        disa = Gtk.Button(label=_("Export…"), valign=Gtk.Align.CENTER)
        disa.set_sensitive(b["dosya"] is not None)
        if b["dosya"] is None:
            islem.set_subtitle(_("Added outside Tunelux; DNS is changed in NetworkManager only"))
        disa.connect("clicked", lambda *_a: self._disa_aktar())
        sil = Gtk.Button(label=_("Remove"), valign=Gtk.Align.CENTER, css_classes=["destructive-action"])
        sil.connect("clicked", lambda *_a: self._sil())
        islem.add_suffix(disa)
        islem.add_suffix(sil)
        self.add_row(islem)

        self._gorunurlugu_ayarla()
        self.guncelle(b)

    def _secili(self) -> str:
        return dns.SECIMLER[self.dns_satiri.get_selected()]

    def _gorunurlugu_ayarla(self):
        secili = self._secili()
        self.nextdns.set_visible(secili == "nextdns")
        self.ozel.set_visible(secili == "ozel")
        self.dot.set_visible(secili != "dosya")

    def guncelle(self, b: dict):
        self._sessiz = True
        self.anahtar.set_active(b["aktif"])
        self._sessiz = False
        durum = _("Connected") if b["aktif"] else _("Off")
        self.set_subtitle(f"{durum} · {_dns_ozeti(b)}")

    def _anahtar_degisti(self, anahtar, _p):
        if self._sessiz:
            return
        acik = anahtar.get_active()
        anahtar.set_sensitive(False)
        self.set_subtitle(_("Connecting…") if acik else _("Disconnecting…"))
        arka_planda(lambda: islemler.wg_ac(self.ad) if acik else islemler.wg_kapat(self.ad),
                    lambda _s: self._bitti(), self._hata)

    def _bitti(self):
        self.anahtar.set_sensitive(True)
        self.pencere.yenile(ws=True)

    def _hata(self, e):
        self.anahtar.set_sensitive(True)
        self.pencere.bildir(_("{name}: {message}").format(name=self.ad, message=e))
        self.pencere.yenile()

    def _dns_secildi(self, *_a):
        self._gorunurlugu_ayarla()
        secili = self._secili()
        if secili == "ozel" and not self.ozel.get_text().strip():
            self.ozel.grab_focus()
            return   # adres yazılıp uygula'ya basılınca uygulanır
        self._uygula()

    def _uygula(self):
        secim = {"dns": self._secili(), "nextdns": self.nextdns.get_text().strip(),
                 "ozel": self.ozel.get_text().strip(), "dot": self.dot.get_active()}
        if secim["dns"] == "ozel":
            try:
                dns.adresleri_ayikla(secim["ozel"])
            except ValueError:
                self.pencere.bildir(_("Enter valid IP addresses, for example: 1.1.1.1 9.9.9.9"))
                return
        arka_planda(lambda: wireguard.dns_ayarla(self.ad, secim),
                    lambda adresler: (self.pencere.bildir(
                        _("{name}: DNS set to {servers}").format(name=self.ad, servers=", ".join(dns.duz(adresler))
                                                                  or _("none"))), self.pencere.yenile()),
                    self._hata)

    def _disa_aktar(self):
        secici = Gtk.FileDialog(title=_("Export connection file"), initial_name=f"{self.ad}.conf")
        secici.save(self.pencere, None, self._disa_aktar_bitti)

    def _disa_aktar_bitti(self, secici, sonuc):
        try:
            dosya = secici.save_finish(sonuc)
        except GLib.Error:
            return
        try:
            wireguard.disa_aktar(self.ad, dosya.get_path())
            self.pencere.bildir(_("Saved. The file contains the private key; keep it safe."))
        except OSError as e:
            self.pencere.bildir(str(e))

    def _sil(self):
        soru = Adw.AlertDialog(heading=_("Remove {name}?").format(name=self.ad),
                               body=_("The connection and its saved file are deleted. "
                                      "You can import the .conf file again later."))
        soru.add_response("vazgec", _("Cancel"))
        soru.add_response("sil", _("Remove"))
        soru.set_response_appearance("sil", Adw.ResponseAppearance.DESTRUCTIVE)
        soru.connect("response", lambda _d, yanit: yanit == "sil" and arka_planda(
            lambda: wireguard.sil(self.ad), lambda _s: self.pencere.yenile(tam=True), self._hata))
        soru.present(self.pencere)


def rozet(metin: str) -> Gtk.Label:
    """Satırların başındaki WS / WG / CF etiketi; o VPN açıkken vurgu rengini alır."""
    return Gtk.Label(label=metin, valign=Gtk.Align.CENTER, css_classes=["tunelux-rozet"])


def acilabilir(satir: Adw.ExpanderRow, evet: bool):
    """set_enable_expansion(True) satırı kendiliğinden açar; yalnızca durum değişince ve kapalı bırakarak."""
    if satir.get_enable_expansion() != evet:
        satir.set_enable_expansion(evet)
        satir.set_expanded(False)


def tutamak() -> Gtk.Image:
    """Satırın en solundaki ≡ sürükleme tutamağı (rozetten önce eklenir: ön ekler soldan sağa dizilir)."""
    return Gtk.Image(icon_name="list-drag-handle-symbolic", valign=Gtk.Align.CENTER,
                     css_classes=["tunelux-tutamak"],
                     tooltip_text=_("Drag to change the order (or Alt+↑ / Alt+↓)"))


def rozeti_isaretle(etiket: Gtk.Label, acik: bool):
    if acik:
        etiket.add_css_class("tunelux-acik")
    else:
        etiket.remove_css_class("tunelux-acik")


class WarpSatiri(Adw.ExpanderRow):
    """Cloudflare WARP: install, set up (terms + registration), on/off and, inside, the settings."""

    KIP_ADLARI = {"warp": _("All traffic, WARP's DNS (1.1.1.1)"), "tunnel_only": _("All traffic, your own DNS"),
                  "doh": _("Encrypted DNS only (1.1.1.1)"),
                  "proxy": _("SOCKS5 proxy (127.0.0.1:{port})")}
    AILE_ADLARI = {"off": _("Off"), "malware": _("Block malware"), "full": _("Block malware and adult content")}
    PROTOKOL_ADLARI = {"auto": _("Automatic"), "MASQUE": "MASQUE", "WireGuard": "WireGuard"}

    def __init__(self, pencere):
        super().__init__(title="Cloudflare WARP", subtitle=_("Checking…"))
        self.pencere = pencere
        self.tutamak = tutamak()
        self.add_prefix(self.tutamak)
        self.rozet = rozet(kayit.yuva("cf").rozet)
        self.add_prefix(self.rozet)
        self._sessiz = False
        self._bekliyor = False
        self._d = None
        self._hesap = None

        self.eylem = Gtk.Button(valign=Gtk.Align.CENTER, visible=False, css_classes=["suggested-action"])
        self.eylem.connect("clicked", lambda *_a: self._eylem())
        self.add_suffix(self.eylem)
        self.anahtar = Gtk.Switch(valign=Gtk.Align.CENTER, sensitive=False, visible=False)
        self.anahtar.connect("notify::active", self._anahtar_degisti)
        self.add_suffix(self.anahtar)

        a = warp.ayarlar()
        self.kip = self._secim(_("Mode"), warp.KIPLER,
                               [self.KIP_ADLARI[k].format(port=warp.VEKIL_PORTU) for k in warp.KIPLER], a["mod"], "mod")
        self.aile = self._secim(_("1.1.1.1 for Families"), warp.AILE,
                                [self.AILE_ADLARI[k] for k in warp.AILE], a["aile"], "aile")
        self.protokol = self._secim(_("Tunnel protocol"), warp.PROTOKOLLER,
                                    [self.PROTOKOL_ADLARI[k] for k in warp.PROTOKOLLER], a["protokol"], "protokol")
        self.protokol.set_subtitle(_("If WARP does not connect on your network, try the other one"))
        self.lisans = Adw.EntryRow(title=_("WARP+ license key"), show_apply_button=True)
        self.lisans.connect("apply", lambda *_a: self._lisans())
        self.istemci = Adw.SwitchRow(
            title=_("Cloudflare One Client"),
            subtitle=_("Cloudflare's own tray app, started when you log in. WARP works without it."),
            active=warp.istemci_acik(), visible=warp.istemci_kurulu())
        self.istemci.connect("notify::active", self._istemci_degisti)
        for satir in (self.kip, self.aile, self.protokol, self.lisans, self.istemci):
            self.add_row(satir)
        self.set_enable_expansion(False)

    def _secim(self, baslik, anahtarlar, adlar, secili, ayar_adi):
        satir = Adw.ComboRow(title=baslik, model=Gtk.StringList.new(adlar))
        satir.set_selected(anahtarlar.index(secili) if secili in anahtarlar else 0)
        satir.connect("notify::selected", lambda r, _p: self._ayar(ayar_adi, anahtarlar[r.get_selected()]))
        return satir

    # ---------- durum ----------

    def guncelle(self, d: dict | None):
        if self._bekliyor:
            return
        self._d = d
        hata = (d or {}).get("hata", "not-installed")
        eylem = ""
        if d is None or hata == "not-installed":
            yol = warp.kurulum_yolu()
            if yol in ("rpm", "apt"):
                alt, eylem = _("Not installed · Tunelux can install Cloudflare's official client"), _("Install…")
            elif yol == "aur":
                alt, eylem = _("Not installed · on Arch it comes from the AUR (cloudflare-warp-bin)"), _("Open AUR page")
            else:
                alt, eylem = _("Not installed · get the cloudflare-warp package from Cloudflare"), _("Open download page")
        elif hata == "service-stopped":
            alt, eylem = _("The WARP service (warp-svc) is not running"), _("Start")
        elif hata in ("terms", "not-registered"):
            alt, eylem = _("Installed · set it up to use it"), _("Set up…")
        elif d["durum"] == "bagli":
            alt = _("Connected")
            if d["mod"] == "doh":
                alt = _("On · encrypted DNS only (1.1.1.1)")
            elif d["mod"] == "proxy":
                alt = _("On · SOCKS5 proxy at 127.0.0.1:{port}").format(port=warp.VEKIL_PORTU)
            if self._hesap:
                alt += f" · {self._hesap}"
        elif d["durum"] == "baglaniyor":
            alt = _("Connecting…")
        elif d["durum"] == "hata":
            alt = _("Can't connect: {reason}").format(reason=d["neden"] or hata)
            if "DNS" in (d["neden"] or "") and d["mod"] == "warp" and warp.dns_sorunu_var():
                alt += " · " + _("Your system forces DNS over TLS: choose the mode again and allow the DNS change, "
                                 "or use “All traffic, your own DNS”")
        else:
            alt = _("Disconnected")
        hazir = bool(d and d.get("hazir"))
        self.set_subtitle(alt)
        rozeti_isaretle(self.rozet, hazir and d["durum"] == "bagli")
        self.eylem.set_label(eylem)
        self.eylem.set_visible(bool(eylem))
        self.eylem.set_sensitive(True)
        self._sessiz = True
        self.anahtar.set_visible(hazir)
        self.anahtar.set_sensitive(hazir)
        self.anahtar.set_active(hazir and d["durum"] in warp.ACIK_DURUMLAR)
        self._sessiz = False
        acilabilir(self, hazir)
        if hazir and self._hesap is None:
            self._hesap = ""
            arka_planda(warp.hesap, lambda h: (setattr(self, "_hesap", h), self.guncelle(self._d)), lambda e: None)

    def _bekle(self, metin: str):
        self._bekliyor = True
        self.eylem.set_sensitive(False)
        self.anahtar.set_sensitive(False)
        self.set_subtitle(metin)

    def _serbest(self, *_a):
        self._bekliyor = False
        self.pencere.yenile()
        return GLib.SOURCE_REMOVE

    def _hata(self, e):
        self._serbest()
        mesaj = {"cancelled": _("Cancelled"), "unsupported": _("This system is not supported")}.get(str(e), str(e))
        self.pencere.bildir(_("Cloudflare WARP: {message}").format(message=mesaj))

    # ---------- düğmeler ----------

    def _eylem(self):
        hata = (self._d or {}).get("hata", "not-installed")
        if self._d is None or hata == "not-installed":
            yol = warp.kurulum_yolu()
            if yol in ("rpm", "apt"):
                self._kurulum_sor()
            else:
                adres = ("https://aur.archlinux.org/packages/cloudflare-warp-bin" if yol == "aur"
                         else "https://pkg.cloudflareclient.com/")
                Gio.AppInfo.launch_default_for_uri(adres, None)
        elif hata == "service-stopped":
            self._bekle(_("Starting…"))
            arka_planda(warp.servisi_baslat, self._serbest, self._hata)
        else:
            self._sartlari_sor()

    def _kurulum_sor(self):
        dlg = Adw.AlertDialog(
            heading=_("Install Cloudflare WARP?"),
            body=_("Cloudflare's package repository is added and its official client (cloudflare-warp) is "
                   "installed, so it is updated with your system. You'll be asked for your password."))
        dlg.add_response("vazgec", _("Cancel"))
        dlg.add_response("kur", _("Install"))
        dlg.set_response_appearance("kur", Adw.ResponseAppearance.SUGGESTED)
        dlg.set_default_response("kur")

        def yanit(_d, r):
            if r != "kur":
                return
            self._bekle(_("Installing… (you'll be asked for your password)"))
            arka_planda(warp.kur, lambda _s: (self._serbest(), self.pencere.bildir(
                _("Cloudflare WARP is installed. Set it up to use it."))), self._hata)
        dlg.connect("response", yanit)
        dlg.present(self.pencere)

    def _sartlari_sor(self):
        kutu = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, halign=Gtk.Align.CENTER)
        kutu.append(Gtk.LinkButton(uri=warp.SARTLAR, label=_("Cloudflare WARP Terms of Service")))
        kutu.append(Gtk.LinkButton(uri=warp.GIZLILIK, label=_("Cloudflare Privacy Policy")))
        dlg = Adw.AlertDialog(
            heading=_("Set up Cloudflare WARP"),
            body=_("This computer is registered with Cloudflare as a new WARP device. To use WARP you need to "
                   "accept Cloudflare's Terms of Service and Privacy Policy. Tunelux never accepts them for you."))
        dlg.set_extra_child(kutu)
        dlg.add_response("vazgec", _("Cancel"))
        dlg.add_response("kabul", _("Accept and register"))
        dlg.set_response_appearance("kabul", Adw.ResponseAppearance.SUGGESTED)

        def yanit(_d, r):
            if r != "kabul":
                return
            self._bekle(_("Registering…"))
            arka_planda(warp.kaydol, lambda _s: (self._serbest(), self.pencere.bildir(
                _("Cloudflare WARP is ready"))), self._hata)
        dlg.connect("response", yanit)
        dlg.present(self.pencere)

    def _anahtar_degisti(self, anahtar, _p):
        if self._sessiz:
            return
        acik = anahtar.get_active()
        self._bekle(_("Connecting…") if acik else _("Disconnecting…"))

        def bitti(_s):
            # warp-cli connect beklemeden döner; durum birkaç saniye "Connecting" kalır
            GLib.timeout_add_seconds(2, self._serbest)
            self.pencere.yenile(ws=True)
        arka_planda(islemler.warp_ac if acik else islemler.warp_kapat, bitti, self._hata)

    def _ayar(self, ad: str, deger: str):
        if self._sessiz:
            return
        if ad == "mod" and deger == "warp" and warp.dns_sorunu_var():
            self._dns_izni_sor()
            return
        arka_planda(lambda: warp.ayar_degistir(**{ad: deger}),
                    lambda _s: (self.pencere.bildir(_("Cloudflare WARP settings saved")), self.pencere.yenile()),
                    self._hata)

    def _kipi_geri_al(self):
        self._sessiz = True
        self.kip.set_selected(warp.KIPLER.index(warp.ayarlar()["mod"]))
        self._sessiz = False

    def _dns_izni_sor(self):
        """DNS over TLS zorunlu bir sistemde "Tüm trafik, WARP'ın DNS'iyle" seçilince."""
        dlg = Adw.AlertDialog(
            heading=_("Use WARP's DNS?"),
            body=_("Your system forces DNS over TLS (for example for NextDNS), and WARP's DNS can't work with that. "
                   "Tunelux will turn it off only on WARP's own interface and only while WARP is on; your "
                   "system-wide DNS setting is not changed. While WARP is on, DNS goes to Cloudflare (encrypted) "
                   "instead of your usual DNS. You'll be asked for your password once."))
        dlg.add_response("vazgec", _("Cancel"))
        dlg.add_response("izin", _("Allow"))
        dlg.set_response_appearance("izin", Adw.ResponseAppearance.SUGGESTED)
        dlg.set_close_response("vazgec")

        def yanit(_d, r):
            if r != "izin":
                self._kipi_geri_al()
                return
            self.kip.set_sensitive(False)

            def is_():
                warp.dns_ayarla(True)
                warp.ayar_degistir(mod="warp")

            def bitti(_s):
                self.kip.set_sensitive(True)
                self.pencere.bildir(_("Cloudflare WARP settings saved"))
                self.pencere.yenile()

            def hata(e):
                self.kip.set_sensitive(True)
                self._kipi_geri_al()
                self._hata(e)
            arka_planda(is_, bitti, hata)
        dlg.connect("response", yanit)
        dlg.present(self.pencere)

    def _istemci_degisti(self, satir, _p):
        if self._sessiz:
            return
        arka_planda(lambda: warp.istemci_ayarla(satir.get_active()), None, self._hata)

    def _lisans(self):
        anahtar = self.lisans.get_text().strip()
        if not warp.LISANS.match(anahtar):
            self.pencere.bildir(_("A WARP+ key looks like this: xxxxxxxx-xxxxxxxx-xxxxxxxx"))
            return

        def bitti(_s):
            self.lisans.set_text("")
            self._hesap = None
            self.pencere.bildir(_("WARP+ license added"))
            self.pencere.yenile()
        arka_planda(lambda: warp.lisans_ekle(anahtar), bitti, self._hata)


class Pencere(Adw.ApplicationWindow):
    def __init__(self, uygulama):
        super().__init__(application=uygulama, title="Tunelux", default_width=480, default_height=720)
        css_yukle()
        self._sessiz = False
        self._wg_satirlari: dict[str, WgSatiri] = {}
        self._yenileniyor = False
        self._konumlar: list[dict] = []

        ust = Adw.HeaderBar()
        menu = Gio.Menu()
        menu.append(_("Preferences"), "app.tercihler")
        menu.append(_("Check for updates"), "app.guncelle")
        menu.append(_("About Tunelux"), "app.hakkinda")
        cikis = Gio.Menu()
        cikis.append(_("Quit Tunelux"), "app.cikis")
        menu.append_section(None, cikis)
        ust.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu,
                                    tooltip_text=_("Main menu")))

        self.bildirimler = Adw.ToastOverlay()
        sayfa = Adw.PreferencesPage()
        self.bildirimler.set_child(sayfa)
        govde = Adw.ToolbarView()
        govde.add_top_bar(ust)
        # Tunelux dışından açılmış bir VPN varsa uyarı
        self.uyari = Adw.Banner(revealed=False)
        govde.add_top_bar(self.uyari)
        # yeni sürüm şeridi
        self.serit = Adw.Banner(revealed=False, button_label=_("Update"))
        self.serit.connect("button-clicked", lambda *_a: self.guncelleme_sor(self._yeni_surum))
        govde.add_top_bar(self.serit)
        self._yeni_surum = None
        govde.set_content(self.bildirimler)
        self.set_content(govde)

        # ---------- durum: büyük güç düğmesi ----------
        ust_grup = Adw.PreferencesGroup()
        kutu = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, halign=Gtk.Align.CENTER,
                       margin_top=6, margin_bottom=6)
        self.guc = Gtk.Button(icon_name="system-shutdown-symbolic", halign=Gtk.Align.CENTER,
                              css_classes=["circular", "tunelux-guc"], margin_bottom=8)
        self.guc.connect("clicked", lambda *_a: self._guc_tiklandi())
        self.durum_baslik = Gtk.Label(label=_("Checking…"), css_classes=["title-2"], wrap=True,
                                      justify=Gtk.Justification.CENTER)
        self.durum_alt = Gtk.Label(css_classes=["dim-label"], wrap=True, justify=Gtk.Justification.CENTER)
        # yerel ağ (yazıcı, NAS, TV) açık VPN'le erişilebilir mi
        self.yerel_kutusu = Gtk.Box(spacing=6, halign=Gtk.Align.CENTER, visible=False, margin_top=4)
        self.yerel_simge = Gtk.Image(icon_name="network-workgroup-symbolic")
        self.yerel_yazi = Gtk.Label(css_classes=["caption"], wrap=True, justify=Gtk.Justification.CENTER)
        self.yerel_izin = Gtk.Button(label=_("Allow"), css_classes=["suggested-action"], visible=False,
                                     valign=Gtk.Align.CENTER)
        self.yerel_izin.connect("clicked", lambda *_a: self._yerel_kipi_uygula("izin"))
        for w in (self.yerel_simge, self.yerel_yazi, self.yerel_izin):
            self.yerel_kutusu.append(w)
        for w in (self.guc, self.durum_baslik, self.durum_alt, self.yerel_kutusu):
            kutu.append(w)
        ust_grup.add(kutu)
        sayfa.add(ust_grup)

        # ---------- VPN'ler: WS / WG / CF (kayit.YUVALAR; sırası kullanıcının) ----------
        vpn_grubu = Adw.PreferencesGroup()
        self.vpn_grubu = vpn_grubu

        # Windscribe
        self.ws_satiri = Adw.ExpanderRow(title="Windscribe", subtitle=_("Checking…"))
        self.ws_tutamak = tutamak()
        self.ws_satiri.add_prefix(self.ws_tutamak)
        self.ws_rozet = rozet(kayit.yuva("ws").rozet)
        self.ws_satiri.add_prefix(self.ws_rozet)
        self.ws_kur = Gtk.Button(label=_("Install…"), valign=Gtk.Align.CENTER, visible=False,
                                 css_classes=["suggested-action"])
        self.ws_kur.connect("clicked", lambda *_a: self._windscribe_kurulum_sor())
        self.ws_satiri.add_suffix(self.ws_kur)
        self.ws_anahtar = Gtk.Switch(valign=Gtk.Align.CENTER, sensitive=False)
        self.ws_anahtar.connect("notify::active", self._ws_anahtar)
        self.ws_satiri.add_suffix(self.ws_anahtar)
        self.konum_satiri = Adw.ComboRow(title=_("Location"), enable_search=True,
                                         model=Gtk.StringList.new([_("Last used")]))
        self.konum_satiri.set_expression(Gtk.PropertyExpression.new(Gtk.StringObject, None, "string"))
        self.konum_satiri.connect("notify::selected", self._konum_secildi)
        self.ws_satiri.add_row(self.konum_satiri)
        self.ws_uygulamasi = None
        self._ws_ac_dugmesi()
        vpn_grubu.add(self.ws_satiri)

        # WireGuard
        self.wg_satiri = Adw.ExpanderRow(title="WireGuard", subtitle=_("Checking…"))
        self.wg_tutamak = tutamak()
        self.wg_satiri.add_prefix(self.wg_tutamak)
        self.wg_rozet = rozet(kayit.yuva("wg").rozet)
        self.wg_satiri.add_prefix(self.wg_rozet)
        # sonradan eklenen sonek solda durur: anahtar oka bitişik kalsın diye önce o
        self.wg_anahtar = Gtk.Switch(valign=Gtk.Align.CENTER, sensitive=False,
                                     tooltip_text=_("Turns the last used connection on, or every connection off"))
        self.wg_anahtar.connect("notify::active", self._wg_anahtar)
        self.wg_satiri.add_suffix(self.wg_anahtar)
        ekle = Gtk.Button(icon_name="list-add-symbolic", tooltip_text=_("Import a .conf file"),
                          css_classes=["flat"], valign=Gtk.Align.CENTER)
        ekle.connect("clicked", lambda *_a: self._ice_aktar())
        self.wg_satiri.add_suffix(ekle)
        self.wg_bos = Adw.ActionRow(title=_("No WireGuard connections yet"),
                                    subtitle=_("Import a .conf file from your VPN provider or your own server "
                                               "with the + button"))
        self.wg_satiri.add_row(self.wg_bos)
        vpn_grubu.add(self.wg_satiri)

        # Cloudflare WARP
        self.warp_satiri = WarpSatiri(self)
        vpn_grubu.add(self.warp_satiri)
        sayfa.add(vpn_grubu)

        # ---------- yerel ağ (her VPN için ortak) ----------
        yerel_grubu = Adw.PreferencesGroup(title=_("Local network"))
        # kip → (ad, açıklama); satırda yalnızca geçerli seçim durur, açıklamalar seçim penceresinde
        self._yerel_kipler = {
            "vpn": (_("Leave it to the VPN"),
                    _("Tunelux doesn't interfere. WireGuard and Cloudflare WARP usually leave the local network "
                      "reachable; Windscribe's firewall blocks it.")),
            "izin": (_("Always allow"),
                     _("The printer, NAS and TV stay reachable, even if the VPN would cut them off. A remote network "
                       "with the same addresses then can't be reached.")),
            "engel": (_("Block"),
                      _("For untrusted Wi-Fi: nothing on this network can be reached, and devices on it can't connect "
                        "to this computer. The internet keeps working through the VPN.")),
        }
        self.yerel_satiri = Adw.ActionRow(title=_("Local network while a VPN is on"),
                                          subtitle=self._yerel_ozet(), activatable=True)
        self.yerel_satiri.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
        self.yerel_satiri.connect("activated", lambda *_a: self._yerel_kipi_sor())
        yerel_grubu.add(self.yerel_satiri)
        sayfa.add(yerel_grubu)

        # yuva kimliği → satır; her satıra sürükleme tutamağı ve Alt+↑/↓
        self._vpn_satirlari = {"ws": self.ws_satiri, "wg": self.wg_satiri, "cf": self.warp_satiri}
        for kimlik, satir, tutamak_ in (("ws", self.ws_satiri, self.ws_tutamak),
                                        ("wg", self.wg_satiri, self.wg_tutamak),
                                        ("cf", self.warp_satiri, self.warp_satiri.tutamak)):
            self._siralanabilir_yap(kimlik, satir, tutamak_)
        self._siralamayi_uygula()

        # ---------- Tailscale ----------
        grup = Adw.PreferencesGroup(title="Tailscale")
        self.ts_satiri = Adw.ActionRow(title=_("Tailscale"), subtitle=_("Checking…"))
        grup.add(self.ts_satiri)
        self.uyum_satiri = Adw.SwitchRow(
            title=_("Keep Tailscale reachable while a VPN is on"),
            subtitle=_("Tailscale devices go through Tailscale; everything else through the VPN"))
        self.uyum_satiri.connect("notify::active", self._uyum_degisti)
        grup.add(self.uyum_satiri)
        sayfa.add(grup)

        self.yenile(tam=True, ws=True)
        self._konumlari_yukle()
        # Windscribe yalnızca pencere açılınca/öne gelince ve düğmelerden sonra okunur
        self.connect("notify::is-active", lambda *_a: self.is_active() and self.yenile(ws=True))
        GLib.timeout_add_seconds(YENILEME_SN, self._zamanli)
        if ortak.ayar_oku().get("guncelleme_kontrol", True):
            GLib.timeout_add_seconds(3, lambda: (self.guncelleme_denetle(), False)[1])

    # ---------- güncellemeler ----------

    def guncelleme_denetle(self, elle: bool = False):
        def bitti(bilgi):
            if bilgi:
                self._yeni_surum = bilgi
                self.serit.set_title(_("Tunelux {version} is available").format(version=bilgi["surum"]))
                self.serit.set_revealed(True)
                if elle:
                    self.guncelleme_sor(bilgi)
            elif elle:
                self.bildir(_("Tunelux is up to date ({version})").format(version=ortak.SURUM))

        def hata(e):
            if elle:
                self.bildir(_("Couldn't check for updates: {error}").format(error=str(e)[:80]))
        arka_planda(lambda: guncelle.kontrol_et(zorla=elle), bitti, hata)

    def guncelleme_sor(self, bilgi: dict | None):
        if not bilgi:
            return
        # GitHub sürüm notları Markdown: işaretleri ve tabloları sade metne çevir
        metin = "\n".join(s for s in bilgi["notlar"].splitlines() if not re.fullmatch(r"\s*\|?[\s|:-]*\|?\s*", s) or not s.strip())
        metin = re.sub(r"[*`]|^#+\s*", "", metin, flags=re.M).replace("|", "  ")
        notlar = Gtk.Label(label=metin.strip()[:3000] or _("No release notes."), wrap=True,
                           xalign=0, selectable=True, css_classes=["caption"])
        kaydir = Gtk.ScrolledWindow(child=notlar, min_content_height=160, max_content_height=260,
                                    propagate_natural_height=True)
        dlg = Adw.AlertDialog(
            heading=_("Tunelux {version} is available").format(version=bilgi["surum"]),
            body=_("You have {current}. Your connections and settings are kept.").format(current=ortak.SURUM))
        dlg.set_extra_child(kaydir)
        dlg.add_response("sonra", _("Later"))
        dlg.add_response("sayfa", _("Release page"))
        if guncelle.kurulum_turu() in guncelle.UZANTILAR:
            dlg.add_response("kur", _("Update now"))
            dlg.set_response_appearance("kur", Adw.ResponseAppearance.SUGGESTED)
            dlg.set_default_response("kur")

        def yanit(_d, r):
            if r == "kur":
                self.guncelleme_kur(bilgi)
            elif r == "sayfa":
                Gio.AppInfo.launch_default_for_uri(bilgi["sayfa"], None)
        dlg.connect("response", yanit)
        dlg.present(self)

    def guncelleme_kur(self, bilgi: dict):
        cubuk = Gtk.ProgressBar(show_text=True, text=_("Starting…"))
        dlg = Adw.AlertDialog(heading=_("Updating Tunelux"), body=_("This takes a minute."))
        dlg.set_extra_child(cubuk)
        dlg.set_can_close(False)
        dlg.present(self)
        nabiz = GLib.timeout_add(300, lambda: (cubuk.pulse() if cubuk.get_fraction() in (0, 1) else None, True)[1])

        def ilerleme(oran):
            GLib.idle_add(cubuk.set_fraction, oran)

        def durum(metin):
            GLib.idle_add(cubuk.set_text, metin)

        def son(sonuc):
            GLib.source_remove(nabiz)
            dlg.set_can_close(True)
            if isinstance(sonuc, Exception):
                dlg.set_heading(_("Update failed"))
                dlg.set_body(str(sonuc))
                cubuk.set_visible(False)
                dlg.add_response("tamam", _("Close"))
                return
            cubuk.set_fraction(1)
            cubuk.set_text(_("Done"))
            self.serit.set_revealed(False)
            dlg.set_heading(_("Tunelux {version} is installed").format(version=bilgi["surum"]))
            dlg.set_body(_("Restart Tunelux to use the new version. On GNOME, log out and back in once "
                           "so the top bar indicator is updated too."))
            dlg.add_response("sonra", _("Later"))
            dlg.add_response("yeniden", _("Restart Tunelux"))
            dlg.set_response_appearance("yeniden", Adw.ResponseAppearance.SUGGESTED)
            dlg.connect("response", lambda _d, r: r == "yeniden" and self.get_application().yeniden_baslat())
        arka_planda(lambda: guncelle.kur(bilgi, ilerleme, durum), son, son)

    # ---------- genel ----------

    def bildir(self, metin: str):
        self.bildirimler.add_toast(Adw.Toast(title=GLib.markup_escape_text(str(metin)), timeout=4))

    def _zamanli(self):
        if self.get_visible():
            self.yenile()
        return GLib.SOURCE_CONTINUE

    def yenile(self, tam=False, ws=False):
        """WireGuard ve Tailscale'i okur; ws=True ise Windscribe'ı da (yalnızca uygulaması açıksa)."""
        if self._yenileniyor:
            if ws:
                GLib.timeout_add(500, lambda: (self.yenile(tam, ws), GLib.SOURCE_REMOVE)[1])
            return
        self._yenileniyor = True
        ws_sor = ws

        def topla():
            ws = None
            if ws_sor:
                ws = windscribe.durum() if windscribe.kurulu() else {"hazir": False, "hata": "not-installed"}
            wg, wg_hata = [], ""
            if wireguard.nm_var():
                try:
                    wg = wireguard.baglantilar()
                except KomutHatasi as e:
                    wg_hata = str(e)
            ts = tailscale.durum()
            uyum = (tailscale.uyum_kurulu(), tailscale.uyum_aktif())
            self._disari = islemler.dis_vpnler(wg)
            wp = warp.durum() if warp.kurulu() else None
            ws_son = ws if ws is not None else self._ws_son
            try:
                self._yerel = yerel.durum(ws_son, wg, wp)
            except Exception:   # noqa: BLE001 — gösterge yalnızca bilgi
                self._yerel = {"aglar": [], "vpn": {}}
            return ws, wg, wg_hata, ts, uyum, wp

        def bitti(veri):
            self._yenileniyor = False
            self._goster(*veri, tam=tam)

        def hata(e):
            self._yenileniyor = False
            self.bildir(e)

        arka_planda(topla, bitti, hata)

    def _goster(self, ws, wg, wg_hata, ts, uyum, wp, tam=False):
        self.warp_satiri.guncelle(wp)
        if ws is not None:
            self._ws_son = ws
        adlar = sorted({d["ad"] for d in self._disari})
        if adlar:
            self.uyari.set_title(_("{vpn} is on outside Tunelux. Two VPNs at the same time can mix up "
                                   "your traffic; turn one of them off.").format(vpn=", ".join(adlar)))
        self.uyari.set_revealed(bool(adlar))
        # Windscribe (ws None ise bu turda sorulmadı: son bilinen durum kalır)
        if ws is not None and not self._ws_bekliyor:
            self._sessiz = True
            kurulu_degil = ws.get("hata") == "not-installed"
            self.ws_satiri.set_subtitle(
                _("Not installed · Tunelux can install the official Windscribe app")
                if kurulu_degil and windscribe.kurulabilir() else _windscribe_alt_yazi(ws))
            self.ws_kur.set_visible(kurulu_degil and windscribe.kurulabilir())
            self.ws_anahtar.set_visible(not kurulu_degil)
            acilabilir(self.ws_satiri, not kurulu_degil)
            rozeti_isaretle(self.ws_rozet, ws.get("durum") == "bagli")
            # uygulama kapalıysa da açılabilir: bağlanma isteği uygulamayı başlatır
            kullanilir = ws.get("hata") == "not-running" or (ws.get("hazir") and ws.get("giris") == "Logged in")
            self.ws_anahtar.set_sensitive(bool(kullanilir))
            self.ws_anahtar.set_active(ws.get("durum") in ("bagli", "baglaniyor"))
            self.konum_satiri.set_sensitive(bool(kullanilir))
            self._sessiz = False

        # WireGuard
        if not wireguard.nm_var():
            self.wg_bos.set_title(_("NetworkManager is needed for WireGuard connections"))
        elif wg_hata:
            self.wg_bos.set_subtitle(wg_hata)
        adlar = [b["ad"] for b in wg]
        if tam or adlar != list(self._wg_satirlari):
            for satir in self._wg_satirlari.values():
                self.wg_satiri.remove(satir)
            self._wg_satirlari = {}
            for b in wg:
                satir = WgSatiri(self, b)
                self._wg_satirlari[b["ad"]] = satir
                self.wg_satiri.add_row(satir)
        else:
            for b in wg:
                if self._wg_satirlari[b["ad"]].anahtar.get_sensitive():
                    self._wg_satirlari[b["ad"]].guncelle(b)
        self.wg_bos.set_visible(not wg)
        acik_wg = [b["ad"] for b in wg if b["aktif"]]
        if acik_wg:
            self.wg_satiri.set_subtitle(_("Connected · {name}").format(name=", ".join(acik_wg)))
        elif wg:
            self.wg_satiri.set_subtitle(_n("{n} connection · off", "{n} connections · off", len(wg)).format(n=len(wg)))
        else:
            self.wg_satiri.set_subtitle(_("No connections yet"))
        if not self._wg_bekliyor:
            self._sessiz = True
            self.wg_anahtar.set_sensitive(bool(wg))
            self.wg_anahtar.set_active(bool(acik_wg))
            self._sessiz = False
        rozeti_isaretle(self.wg_rozet, bool(acik_wg))
        self._durumu_goster(acik_wg, wp)
        self._yereli_goster()

        # Tailscale
        if ts.get("hata") == "not-installed":
            self.ts_satiri.set_subtitle(_("Tailscale is not installed"))
        elif ts["calisiyor"]:
            self.ts_satiri.set_subtitle(_("Connected as {name} · {online} of {total} devices online").format(
                name=ts["ad"], online=ts["cevrimici"], total=ts["toplam"]))
        else:
            self.ts_satiri.set_subtitle(_("Not connected ({state})").format(state=ts["hata"] or "?"))
        kurulu, aktif = uyum
        self._sessiz = True
        self.uyum_satiri.set_sensitive(kurulu and not self._uyum_bekliyor)
        if not self._uyum_bekliyor:
            self.uyum_satiri.set_active(aktif)
        if not kurulu:
            self.uyum_satiri.set_subtitle(_("The helper service is not installed (it comes with the Tunelux package)"))
        self._sessiz = False

    _ws_bekliyor = False
    _wg_bekliyor = False
    _guc_bekliyor = False
    _ws_son: dict | None = None
    _uyum_bekliyor = False
    _disari: list = []

    # ---------- VPN satırlarının sırası ----------

    def _siralanabilir_yap(self, kimlik: str, satir: Adw.ExpanderRow, tutamak_: Gtk.Image):
        """Soldaki ≡ tutamağından sürükle-bırak; klavyeyle Alt+↑ / Alt+↓."""

        kaynak = Gtk.DragSource(actions=Gdk.DragAction.MOVE)
        kaynak.connect("prepare", lambda _k, _x, _y: Gdk.ContentProvider.new_for_value(kimlik))

        def basladi(k, _surukleme):
            satir.set_expanded(False)
            k.set_icon(Gtk.WidgetPaintable.new(satir), 24, 20)
        kaynak.connect("drag-begin", basladi)
        tutamak_.add_controller(kaynak)

        hedef = Gtk.DropTarget.new(GObject.TYPE_STRING, Gdk.DragAction.MOVE)

        def isaretle(_h, _x, y):
            ust = y < satir.get_height() / 2
            satir.remove_css_class("tunelux-birak-alt" if ust else "tunelux-birak-ust")
            satir.add_css_class("tunelux-birak-ust" if ust else "tunelux-birak-alt")
            return Gdk.DragAction.MOVE

        def temizle(*_a):
            satir.remove_css_class("tunelux-birak-ust")
            satir.remove_css_class("tunelux-birak-alt")

        def birak(_h, deger, _x, y):
            temizle()
            return self._yuvayi_tasi(str(deger), kimlik, once=y < satir.get_height() / 2)
        hedef.connect("enter", isaretle)
        hedef.connect("motion", isaretle)
        hedef.connect("leave", temizle)
        hedef.connect("drop", birak)
        satir.add_controller(hedef)

        kisayollar = Gtk.ShortcutController()
        for tus, yon in (("<Alt>Up", -1), ("<Alt>Down", 1)):
            kisayollar.add_shortcut(Gtk.Shortcut.new(
                Gtk.ShortcutTrigger.parse_string(tus),
                Gtk.CallbackAction.new(lambda *_a, y=yon: self._yuvayi_kaydir(kimlik, y) or True)))
        satir.add_controller(kisayollar)

    def _yuvayi_tasi(self, kaynak: str, hedef: str, once: bool) -> bool:
        if kaynak == hedef or kaynak not in self._vpn_satirlari:
            return False
        sira = [k for k in kayit.sira() if k != kaynak]
        sira.insert(sira.index(hedef) + (0 if once else 1), kaynak)
        kayit.sira_kaydet(sira)
        self._siralamayi_uygula()
        return True

    def _yuvayi_kaydir(self, kimlik: str, yon: int):
        sira = kayit.sira()
        i = sira.index(kimlik)
        j = i + yon
        if not 0 <= j < len(sira):
            return
        sira[i], sira[j] = sira[j], sira[i]
        kayit.sira_kaydet(sira)
        self._siralamayi_uygula()
        GLib.idle_add(lambda: (self._vpn_satirlari[kimlik].grab_focus(), False)[1])

    def _siralamayi_uygula(self):
        """Satırları kayıtlı sıraya dizer (grup sıralamayı desteklemez: çıkar, sırayla yeniden ekle)."""
        for kimlik in kayit.sira():
            satir = self._vpn_satirlari.get(kimlik)
            if satir is not None:
                self.vpn_grubu.remove(satir)
                self.vpn_grubu.add(satir)

    # ---------- üstteki durum ve güç düğmesi ----------

    def _durumu_goster(self, acik_wg: list[str], wp: dict | None):
        """Hangi VPN açık: başlık, ayrıntı ve güç düğmesinin rengi."""
        aciklar, baglaniyor = [], False
        ws = self._ws_son or {}
        if ws.get("durum") in ("bagli", "baglaniyor"):
            aciklar.append(("Windscribe", ws.get("konum", "")))
            baglaniyor |= ws["durum"] == "baglaniyor"
        if wp and wp.get("hazir") and wp["durum"] in warp.ACIK_DURUMLAR:
            aciklar.append(("Cloudflare WARP", WarpSatiri.KIP_ADLARI.get(wp["mod"], "").format(port=warp.VEKIL_PORTU)))
            baglaniyor |= wp["durum"] != "bagli"
        for ad in acik_wg:
            aciklar.append(("WireGuard", ad))
        if self._guc_bekliyor:
            return
        if not aciklar:
            self.durum_baslik.set_label(_("No VPN is on"))
            self.durum_alt.set_label(_("Press the button to turn the last used VPN on"))
        else:
            adlar = ", ".join(dict.fromkeys(ad for ad, _d in aciklar))
            self.durum_baslik.set_label((_("Connecting… · {vpn}") if baglaniyor else _("Connected · {vpn}"))
                                        .format(vpn=adlar))
            self.durum_alt.set_label(" · ".join(d for _a, d in aciklar if d))
        self._herhangi_acik = bool(aciklar)
        if aciklar:
            self.guc.add_css_class("tunelux-acik")
        else:
            self.guc.remove_css_class("tunelux-acik")
        self.guc.set_tooltip_text(_("Turn every VPN off") if aciklar else _("Turn the last used VPN on"))

    _herhangi_acik = False
    _yerel: dict = {"aglar": [], "vpn": {}}

    def _yereli_goster(self):
        """Açık VPN'lerle yerel ağ erişilebilir mi: durum alanının altında tek satır."""
        # satır gerçek ayarı göstersin (başka yerden, ör. komut satırından değişmiş olabilir)
        self.yerel_satiri.set_subtitle(self._yerel_ozet())
        vpn = {k: v for k, v in self._yerel.get("vpn", {}).items() if v is not None}
        aglar = ", ".join(self._yerel.get("aglar", []))
        # VPN kapalıyken de görünür: bir Tailscale alt ağ rotası yerel ağı kesebilir
        if not aglar or not (vpn or self._yerel.get("engelleyenler")):
            self.yerel_kutusu.set_visible(False)
            return
        adlar = {**{y.kimlik: y.ad for y in kayit.YUVALAR}, "ts": "Tailscale", "kullanici": _("your setting")}
        engelli = [adlar.get(k, k) for k in self._yerel.get("engelleyenler", [])]
        if engelli:
            self.yerel_simge.set_from_icon_name("dialog-warning-symbolic")
            self.yerel_yazi.set_label(_("Local network blocked by {vpn} · printer, NAS, TV").format(vpn=", ".join(engelli)))
        else:
            self.yerel_simge.set_from_icon_name("network-workgroup-symbolic")
            self.yerel_yazi.set_label(_("Local network reachable · {networks}").format(networks=aglar))
        self.yerel_izin.set_visible(bool(engelli) and self._yerel.get("kip") == "vpn")
        self.yerel_kutusu.set_visible(True)

    def _yerel_ozet(self) -> str:
        if yerel.gelen_acik():
            return _("Always allow · devices can connect to this computer too")
        return self._yerel_kipler[yerel.kip()][0]

    def _yerel_kipi_sor(self):
        """VPN açıkken yerel ağ: üç seçenek, her biri kendi açıklamasıyla ayrı bir pencerede."""
        simdiki = yerel.kip()
        gelen = Gtk.CheckButton(valign=Gtk.Align.CENTER, margin_start=24, active=yerel.gelen_acik())
        liste = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
        dugmeler: dict[str, Gtk.CheckButton] = {}
        for kip, (ad, aciklama) in self._yerel_kipler.items():
            dugme = Gtk.CheckButton(valign=Gtk.Align.CENTER, group=next(iter(dugmeler.values()), None))
            dugme.set_active(kip == simdiki)
            satir = Adw.ActionRow(title=ad, subtitle=aciklama)
            satir.add_prefix(dugme)
            satir.set_activatable_widget(dugme)
            liste.append(satir)
            dugmeler[kip] = dugme
            if kip == "izin":   # onun alt seçeneği; yalnızca o seçiliyken görünür
                alt_satir = Adw.ActionRow(
                    title=_("Let devices on this network connect to this computer"),
                    subtitle=_("For LocalSend, KDE Connect, Syncthing… Needed with Windscribe and WARP, whose firewalls "
                               "block incoming connections. Your system's own firewall still applies."))
                alt_satir.add_prefix(gelen)
                alt_satir.set_activatable_widget(gelen)
                dugme.bind_property("active", alt_satir, "visible", GObject.BindingFlags.SYNC_CREATE)
                liste.append(alt_satir)
        dlg = Adw.AlertDialog(heading=_("Local network while a VPN is on"),
                              body=_("The printer, NAS and TV on the network you are on. You'll be asked for your "
                                     "password once."))
        dlg.set_extra_child(liste)
        dlg.add_response("vazgec", _("Cancel"))
        dlg.add_response("uygula", _("Apply"))
        dlg.set_response_appearance("uygula", Adw.ResponseAppearance.SUGGESTED)
        dlg.set_default_response("uygula")
        dlg.set_close_response("vazgec")

        def yanit(_d, r):
            secilen = next(k for k, d in dugmeler.items() if d.get_active())
            gelsin = secilen == "izin" and gelen.get_active()
            if r == "uygula" and (secilen, gelsin) != (yerel.kip(), yerel.gelen_acik()):
                self._yerel_kipi_uygula(secilen, gelsin)
        dlg.connect("response", yanit)
        dlg.present(self)

    def _yerel_kipi_uygula(self, secilen: str, gelen: bool = False):
        self.yerel_satiri.set_sensitive(False)
        self.yerel_izin.set_sensitive(False)

        def son(_x=None):
            self.yerel_satiri.set_sensitive(True)
            self.yerel_satiri.set_subtitle(self._yerel_ozet())
            self.yerel_izin.set_sensitive(True)
            # yardımcı servis değişikliği birkaç saniye içinde uygular
            GLib.timeout_add_seconds(3, lambda: (self.yenile(ws=True), GLib.SOURCE_REMOVE)[1])

        def hata(e):
            son()
            self.bildir(_("Cancelled") if str(e) == "cancelled" else str(e))
        arka_planda(lambda: yerel.kip_ayarla(secilen, gelen), son, hata)

    def _guc_tiklandi(self):
        acik = self._herhangi_acik
        self._guc_bekliyor = True
        self.guc.set_sensitive(False)
        self.durum_baslik.set_label(_("Disconnecting…") if acik else _("Connecting…"))
        self.durum_alt.set_label("")

        def son(_x=None):
            self._guc_bekliyor = False
            self.guc.set_sensitive(True)
            self.yenile(ws=True)
            # Windscribe ve WARP bağlanma isteği beklemeden döner; birazdan yeniden bak
            GLib.timeout_add_seconds(3, lambda: (self.yenile(ws=True), GLib.SOURCE_REMOVE)[1])

        def hata(e):
            son()
            self.bildir(e)
        arka_planda(islemler.hepsini_kapat if acik else islemler.son_kullanilani_ac, son, hata)

    # ---------- WireGuard (başlıktaki anahtar) ----------

    def _wg_anahtar(self, anahtar, _p):
        if self._sessiz:
            return
        acik = anahtar.get_active()
        self._wg_bekliyor = True
        anahtar.set_sensitive(False)
        self.wg_satiri.set_subtitle(_("Connecting…") if acik else _("Disconnecting…"))

        def is_():
            if acik:
                islemler.wg_degistir()
            else:
                islemler.wireguardlari_kapat()

        def son(_x=None):
            self._wg_bekliyor = False
            anahtar.set_sensitive(True)
            self.yenile(ws=True)

        def hata(e):
            son()
            self.bildir(e)
        arka_planda(is_, son, hata)

    # ---------- Windscribe ----------

    def _ws_ac_dugmesi(self):
        """Windscribe kuruluysa satırın içine "Windscribe'ı aç" (kurulumdan sonra da çağrılır)."""
        if self.ws_uygulamasi:
            return
        try:
            self.ws_uygulamasi = Gio.DesktopAppInfo.new("windscribe.desktop")
        except TypeError:   # yeni PyGObject, dosya yoksa None yerine hata verir
            self.ws_uygulamasi = None
        if self.ws_uygulamasi:
            satir = Adw.ActionRow(title=_("Windscribe app"),
                                  subtitle=_("Open the Windscribe app for its settings, favourites and account"))
            ac = Gtk.Button(label=_("Open Windscribe"), valign=Gtk.Align.CENTER)
            ac.connect("clicked", lambda *_a: self._windscribe_ac())
            satir.add_suffix(ac)
            satir.set_activatable_widget(ac)
            self.ws_satiri.add_row(satir)

    def _windscribe_kurulum_sor(self):
        dlg = Adw.AlertDialog(
            heading=_("Install Windscribe?"),
            body=_("The official Windscribe app is downloaded from Windscribe's own GitHub releases, checked "
                   "against its SHA-256 and installed with your package manager. You'll be asked for your "
                   "password. Afterwards, open Windscribe once and log in (a free account is enough)."))
        dlg.add_response("vazgec", _("Cancel"))
        dlg.add_response("kur", _("Install"))
        dlg.set_response_appearance("kur", Adw.ResponseAppearance.SUGGESTED)
        dlg.set_default_response("kur")
        dlg.set_close_response("vazgec")

        def bitti(_s):
            self._ws_bekliyor = False
            self.ws_kur.set_sensitive(True)
            self._ws_ac_dugmesi()
            self.bildir(_("Windscribe is installed. Open it once and log in."))
            self.yenile(ws=True)
            self._konumlari_yukle()

        def hata(e):
            self._ws_bekliyor = False
            self.ws_kur.set_sensitive(True)
            mesaj = _("Cancelled") if str(e) == "cancelled" else str(e)
            self.bildir(_("Windscribe: {message}").format(message=mesaj))
            self.yenile(ws=True)

        def yanit(_d, r):
            if r != "kur":
                return
            self._ws_bekliyor = True
            self.ws_kur.set_sensitive(False)
            self.ws_satiri.set_subtitle(_("Downloading and installing… (you'll be asked for your password)"))
            arka_planda(windscribe.kur, bitti, hata)
        dlg.connect("response", yanit)
        dlg.present(self)

    def _windscribe_ac(self):
        try:
            self.ws_uygulamasi.launch([], self.get_display().get_app_launch_context())
        except GLib.Error as e:
            self.bildir(e.message)

    def _ws_anahtar(self, anahtar, _p):
        if self._sessiz:
            return
        acik = anahtar.get_active()
        self._ws_bekliyor = True
        anahtar.set_sensitive(False)
        self.ws_satiri.set_subtitle(_("Connecting…") if acik else _("Disconnecting…"))

        def bitti(_s):
            # bağlanma isteği beklemeden döner; birkaç saniye sonra anahtarı yeniden serbest bırak
            GLib.timeout_add_seconds(4 if acik else 1, self._ws_serbest)

        def hata(e):
            self._ws_serbest()
            self.bildir(_("Windscribe: {message}").format(message=e))

        arka_planda(islemler.windscribe_ac if acik else islemler.windscribe_kapat, bitti, hata)

    def _ws_serbest(self):
        self._ws_bekliyor = False
        self.yenile(ws=True)
        if not self._konumlar:
            self._konumlari_yukle()   # uygulama yeni başladıysa konum listesi artık alınabilir
        return GLib.SOURCE_REMOVE

    def _konumlari_yukle(self):
        if not windscribe.kurulu():
            return

        def bitti(liste):
            self._konumlar = [k for k in liste if k["kullanilabilir"]]
            secili = ortak.ayar_oku().get("windscribe_konum", "")
            adlar = [_("Last used"), _("Best location")] + [f"{k['etiket']} ({k['bolge']})" for k in self._konumlar]
            self._sessiz = True
            self.konum_satiri.set_model(Gtk.StringList.new(adlar))
            sira = 1 if secili == "best" else next(
                (i + 2 for i, k in enumerate(self._konumlar) if k["takma"] == secili), 0)
            self.konum_satiri.set_selected(sira)
            self._sessiz = False

        arka_planda(windscribe.konumlar, bitti, lambda e: None)

    def _konum_secildi(self, satir, _p):
        if self._sessiz:
            return
        sira = satir.get_selected()
        konum = "" if sira == 0 else "best" if sira == 1 else self._konumlar[sira - 2]["takma"]
        ayar = ortak.ayar_oku()
        ayar["windscribe_konum"] = konum
        ortak.ayar_yaz(ayar)
        # bağlıysa yeni konuma geç
        if self.ws_anahtar.get_active() and konum:
            self._ws_bekliyor = True
            self.ws_anahtar.set_sensitive(False)
            self.ws_satiri.set_subtitle(_("Switching location…"))
            arka_planda(lambda: islemler.windscribe_ac(konum),
                        lambda _s: GLib.timeout_add_seconds(4, self._ws_serbest),
                        lambda e: (self._ws_serbest(), self.bildir(e)))

    # ---------- WireGuard ----------

    def _ice_aktar(self):
        suzgec = Gtk.FileFilter(name=_("WireGuard configuration (*.conf)"))
        suzgec.add_pattern("*.conf")
        suzgecler = Gio.ListStore.new(Gtk.FileFilter)
        suzgecler.append(suzgec)
        secici = Gtk.FileDialog(title=_("Import WireGuard connection"), filters=suzgecler)
        secici.open(self, None, self._ice_aktar_bitti)

    def _ice_aktar_bitti(self, secici, sonuc):
        try:
            dosya = secici.open_finish(sonuc)
        except GLib.Error:
            return

        def bitti(bilgi):
            mesaj = _("{name} added").format(name=bilgi["ad"])
            if bilgi["yok_sayilan"]:
                mesaj += " · " + _("ignored: {keys}").format(keys=", ".join(bilgi["yok_sayilan"]))
            self.bildir(mesaj)
            self.yenile(tam=True)

        arka_planda(lambda: wireguard.ice_aktar(dosya.get_path()), bitti,
                    lambda e: self.bildir(_("Could not import: {message}").format(message=e)))

    # ---------- Tailscale ----------

    def _uyum_degisti(self, satir, _p):
        if self._sessiz:
            return
        self._uyum_bekliyor = True
        satir.set_sensitive(False)

        def son(_x=None):
            self._uyum_bekliyor = False
            self.yenile()

        arka_planda(lambda: tailscale.uyum_ayarla(satir.get_active()), son,
                    lambda e: (son(), self.bildir(e)))


class Uygulama(Adw.Application):
    def __init__(self):
        super().__init__(application_id=ortak.UYGULAMA_KIMLIGI, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        kayit.eski_ayari_tasi()
        self.pencere = None
        for ad, islev in (("tercihler", self._tercihler), ("hakkinda", self._hakkinda),
                          ("guncelle", self.guncellemeyi_goster), ("cikis", self.cik)):
            eylem = Gio.SimpleAction.new(ad, None)
            eylem.connect("activate", lambda *_a, f=islev: f())
            self.add_action(eylem)
        self.set_accels_for_action("app.cikis", ["<Primary>q"])

    def do_activate(self):
        if self.pencere is None:
            self.pencere = Pencere(self)
            self.pencere.connect("destroy", lambda *_a: setattr(self, "pencere", None))
        self.pencere.unminimize()
        self.pencere.present()
        tepsiyi_baslat()

    def guncellemeyi_goster(self):
        """Pencereyi açıp güncellemeyi denetler (tepsi, eklenti ve bildirim bunu kullanır)."""
        self.activate()
        if self.pencere:
            self.pencere.guncelleme_denetle(elle=True)

    def cik(self):
        """Pencereyi ve arka plandaki tepsi simgesini kapatır. Açık VPN'ler açık kalır."""
        tepsiyi_kapat()
        self.quit()

    def yeniden_baslat(self):
        """Kapanır ve bu kopya D-Bus adını bıraktıktan sonra yeniden başlar."""
        subprocess.Popen(["sh", "-c", 'sleep 1; exec "$0" -P -m tunelux', sys.executable], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.quit()

    def _tercihler(self):
        ayar = ortak.ayar_oku()
        pencere = Adw.PreferencesDialog(title=_("Preferences"))
        sayfa = Adw.PreferencesPage()
        grup = Adw.PreferencesGroup()

        tek = Adw.SwitchRow(title=_("One VPN at a time"),
                            subtitle=_("Turning a VPN on turns the others off"), active=ayar["tek_vpn"])
        tepsi = Adw.SwitchRow(title=_("Top bar icon"), active=ayar["tepsi"])
        guncel = Adw.SwitchRow(title=_("Check for updates"),
                               subtitle=_("Once a day; you get a notification when a new version is out"),
                               active=ayar.get("guncelleme_kontrol", True))
        gorunumler = [("simge", _("Simple icons")), ("yazi", _("Text (WS, WG, CF)")),
                      ("tek", _("Single icon (menu on click)"))]
        panel = Adw.ComboRow(title=_("Top bar look"), subtitle=_("For the GNOME top bar indicator"),
                             model=Gtk.StringList.new([ad for _k, ad in gorunumler]))
        panel.set_selected(next((i for i, (k, _a) in enumerate(gorunumler) if k == ayar.get("panel_gorunum")), 0))
        # 0 = hepsi; sonra 1 … yuva sayısı (kayit.EN_FAZLA yuvaya kadar büyüyebilir)
        sayilar = [0, *range(1, len(kayit.YUVALAR) + 1)]
        vpnler = Adw.ComboRow(title=_("VPNs in the top bar"),
                              subtitle=_("In the order of the main page; the first ones that are set up"),
                              model=Gtk.StringList.new([_("All") if n == 0 else str(n) for n in sayilar]))
        vpnler.set_selected(sayilar.index(kayit.panel_sayisi(ayar)) if kayit.panel_sayisi(ayar) in sayilar else 0)
        konumlar = [("sol", _("Left")), ("orta", _("Center")), ("sag", _("Right"))]
        konum = Adw.ComboRow(title=_("Top bar position"), subtitle=_("Where the indicator sits in the GNOME top bar"),
                             model=Gtk.StringList.new([ad for _k, ad in konumlar]))
        konum.set_selected(next((i for i, (k, _a) in enumerate(konumlar) if k == ayar.get("panel_konum")), 2))
        dil = Adw.ComboRow(title=_("Language"), subtitle=_("Takes effect after restarting Tunelux"),
                           model=Gtk.StringList.new([_(ad) for _k, ad in DIL_ADLARI]))
        dil.set_selected(next((i for i, (k, _a) in enumerate(DIL_ADLARI) if k == ayar["dil"]), 0))

        def kaydet(*_a):
            a = ortak.ayar_oku()
            a["tek_vpn"] = tek.get_active()
            a["tepsi"] = tepsi.get_active()
            a["guncelleme_kontrol"] = guncel.get_active()
            a["dil"] = DIL_ADLARI[dil.get_selected()][0]
            a["panel_gorunum"] = gorunumler[panel.get_selected()][0]
            a["panel_sayi"] = sayilar[vpnler.get_selected()]
            a["panel_konum"] = konumlar[konum.get_selected()][0]
            ortak.ayar_yaz(a)
            if a["tepsi"]:
                tepsiyi_baslat()

        for satir in (tek, tepsi, guncel):
            satir.connect("notify::active", kaydet)
            grup.add(satir)
        dil.connect("notify::selected", kaydet)
        panel.connect("notify::selected", kaydet)
        vpnler.connect("notify::selected", kaydet)
        konum.connect("notify::selected", kaydet)
        grup.add(panel)
        grup.add(vpnler)
        grup.add(konum)
        grup.add(dil)
        sayfa.add(grup)
        pencere.add(sayfa)
        pencere.present(self.pencere)

    def _hakkinda(self):
        Adw.AboutDialog(application_name="Tunelux", application_icon=ortak.UYGULAMA_KIMLIGI,
                        version=ortak.SURUM, developer_name="abdullahnil",
                        website="https://github.com/abdullahnil/tunelux",
                        issue_url="https://github.com/abdullahnil/tunelux/issues",
                        comments=_("One switchboard for Windscribe, Cloudflare WARP, WireGuard and Tailscale"),
                        license_type=Gtk.License.MIT_X11).present(self.pencere)


def tepsiyi_baslat():
    if ortak.ayar_oku().get("tepsi", True) and not ortak.ust_cubuk_gostergesi_var():
        subprocess.Popen([sys.executable, "-P", "-m", "tunelux", "tray"], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def tepsiyi_kapat():
    """Arka planda çalışan tepsi simgesi sürecini durdurur (pid'i kilit dosyasında)."""
    import os
    import signal
    try:
        pid = int((ortak.DURUM_KLASORU / "tepsi.kilit").read_text().strip())
    except (OSError, ValueError):
        return
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            if b"tunelux" not in f.read():
                return   # pid başka bir sürece geçmiş
        os.kill(pid, signal.SIGTERM)
    except OSError:
        pass


def cikis_komutu() -> int:
    """tunelux quit: açık pencereyi ve tepsi simgesini kapatır."""
    uyg = Uygulama()
    uyg.register(None)
    if uyg.get_is_remote():
        uyg.activate_action("cikis", None)
    tepsiyi_kapat()
    return 0


def main() -> int:
    return Uygulama().run([sys.argv[0]])


def guncelleme_ac() -> int:
    """tunelux update: güncelleme penceresini, açık bir Tunelux varsa onda gösterir."""
    uyg = Uygulama()
    uyg.register(None)
    if uyg.get_is_remote():
        uyg.activate_action("guncelle", None)
        return 0

    def ilk_acilis(*_a):
        uyg.disconnect(kimlik)            # yalnızca bir kez: guncellemeyi_goster() yine activate eder
        GLib.idle_add(lambda: (uyg.guncellemeyi_goster(), False)[1])
    kimlik = uyg.connect("activate", ilk_acilis)
    return uyg.run([sys.argv[0]])
