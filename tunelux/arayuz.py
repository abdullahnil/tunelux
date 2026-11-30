"""Main window (GTK 4 + libadwaita)."""

import re
import subprocess
import sys
import threading

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, Gtk  # noqa: E402

from . import dns, guncelle, islemler, ortak, tailscale, windscribe, wireguard  # noqa: E402
from .ceviri import DIL_ADLARI, _  # noqa: E402
from .ortak import KomutHatasi  # noqa: E402

YENILEME_SN = 3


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


class Pencere(Adw.ApplicationWindow):
    def __init__(self, uygulama):
        super().__init__(application=uygulama, title="Tunelux", default_width=480, default_height=720)
        self._sessiz = False
        self._wg_satirlari: dict[str, WgSatiri] = {}
        self._yenileniyor = False
        self._konumlar: list[dict] = []

        ust = Adw.HeaderBar()
        menu = Gio.Menu()
        menu.append(_("Preferences"), "app.tercihler")
        menu.append(_("Check for updates"), "app.guncelle")
        menu.append(_("About Tunelux"), "app.hakkinda")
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

        # ---------- Windscribe ----------
        grup = Adw.PreferencesGroup(title="Windscribe",
                                    description=_("Turns the official Windscribe app's VPN on and off"))
        try:
            self.ws_uygulamasi = Gio.DesktopAppInfo.new("windscribe.desktop")
        except TypeError:   # yeni PyGObject, dosya yoksa None yerine hata verir
            self.ws_uygulamasi = None
        if self.ws_uygulamasi:
            ac = Gtk.Button(label=_("Open Windscribe"), css_classes=["flat"], valign=Gtk.Align.CENTER,
                            tooltip_text=_("Open the Windscribe app for its settings, favourites and account"))
            ac.connect("clicked", lambda *_a: self._windscribe_ac())
            grup.set_header_suffix(ac)
        self.ws_satiri = Adw.ActionRow(title=_("Windscribe VPN"), subtitle=_("Checking…"))
        self.ws_anahtar = Gtk.Switch(valign=Gtk.Align.CENTER, sensitive=False)
        self.ws_anahtar.connect("notify::active", self._ws_anahtar)
        self.ws_satiri.add_suffix(self.ws_anahtar)
        self.ws_satiri.set_activatable_widget(self.ws_anahtar)
        grup.add(self.ws_satiri)
        self.konum_satiri = Adw.ComboRow(title=_("Location"), enable_search=True,
                                         model=Gtk.StringList.new([_("Last used")]))
        self.konum_satiri.set_expression(Gtk.PropertyExpression.new(Gtk.StringObject, None, "string"))
        self.konum_satiri.connect("notify::selected", self._konum_secildi)
        grup.add(self.konum_satiri)
        sayfa.add(grup)

        # ---------- WireGuard ----------
        self.wg_grubu = Adw.PreferencesGroup(
            title="WireGuard", description=_("Your own server or a provider's .conf files, with your choice of DNS"))
        ekle = Gtk.Button(icon_name="list-add-symbolic", tooltip_text=_("Import a .conf file"),
                          css_classes=["flat"], valign=Gtk.Align.CENTER)
        ekle.connect("clicked", lambda *_a: self._ice_aktar())
        self.wg_grubu.set_header_suffix(ekle)
        self.wg_bos = Adw.ActionRow(title=_("No WireGuard connections yet"),
                                    subtitle=_("Import a .conf file from your VPN provider or your own server "
                                               "with the + button"))
        self.wg_grubu.add(self.wg_bos)
        sayfa.add(self.wg_grubu)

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
            return ws, wg, wg_hata, ts, uyum

        def bitti(veri):
            self._yenileniyor = False
            self._goster(*veri, tam=tam)

        def hata(e):
            self._yenileniyor = False
            self.bildir(e)

        arka_planda(topla, bitti, hata)

    def _goster(self, ws, wg, wg_hata, ts, uyum, tam=False):
        adlar = sorted({d["ad"] for d in self._disari})
        if adlar:
            self.uyari.set_title(_("{vpn} is on outside Tunelux. Two VPNs at the same time can mix up "
                                   "your traffic; turn one of them off.").format(vpn=", ".join(adlar)))
        self.uyari.set_revealed(bool(adlar))
        # Windscribe (ws None ise bu turda sorulmadı: son bilinen durum kalır)
        if ws is not None and not self._ws_bekliyor:
            self._sessiz = True
            self.ws_satiri.set_subtitle(_windscribe_alt_yazi(ws))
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
                self.wg_grubu.remove(satir)
            self._wg_satirlari = {}
            for b in wg:
                satir = WgSatiri(self, b)
                self._wg_satirlari[b["ad"]] = satir
                self.wg_grubu.add(satir)
        else:
            for b in wg:
                if self._wg_satirlari[b["ad"]].anahtar.get_sensitive():
                    self._wg_satirlari[b["ad"]].guncelle(b)
        self.wg_bos.set_visible(not wg)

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
    _uyum_bekliyor = False
    _disari: list = []

    # ---------- Windscribe ----------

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
        self.pencere = None
        for ad, islev in (("tercihler", self._tercihler), ("hakkinda", self._hakkinda),
                          ("guncelle", self.guncellemeyi_goster)):
            eylem = Gio.SimpleAction.new(ad, None)
            eylem.connect("activate", lambda *_a, f=islev: f())
            self.add_action(eylem)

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
        gorunumler = [("simge", _("Simple icons")), ("yazi", _("Text (WS, WG)")),
                      ("tek", _("Single icon (menu on click)"))]
        panel = Adw.ComboRow(title=_("Top bar look"), subtitle=_("For the GNOME top bar indicator"),
                             model=Gtk.StringList.new([ad for _k, ad in gorunumler]))
        panel.set_selected(next((i for i, (k, _a) in enumerate(gorunumler) if k == ayar.get("panel_gorunum")), 0))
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
            a["panel_konum"] = konumlar[konum.get_selected()][0]
            ortak.ayar_yaz(a)
            if a["tepsi"]:
                tepsiyi_baslat()

        for satir in (tek, tepsi, guncel):
            satir.connect("notify::active", kaydet)
            grup.add(satir)
        dil.connect("notify::selected", kaydet)
        panel.connect("notify::selected", kaydet)
        konum.connect("notify::selected", kaydet)
        grup.add(panel)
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
                        comments=_("One switchboard for Windscribe, WireGuard and Tailscale"),
                        license_type=Gtk.License.MIT_X11).present(self.pencere)


def tepsiyi_baslat():
    if ortak.ayar_oku().get("tepsi", True) and not ortak.eklenti_acik():
        subprocess.Popen([sys.executable, "-P", "-m", "tunelux", "tray"], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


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
