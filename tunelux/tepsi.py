"""Top bar (tray) icon with quick on/off switches.

Runs as a separate process because tray icons (StatusNotifierItem via AppIndicator)
need GTK 3, while the window uses GTK 4. On GNOME the "AppIndicator and
KStatusNotifierItem Support" extension is needed.
"""

import fcntl
import os
import signal
import subprocess
import sys
import threading

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk  # noqa: E402

try:
    gi.require_version("AyatanaAppIndicator3", "0.1")
    from gi.repository import AyatanaAppIndicator3 as AppIndicator  # noqa: E402
except (ValueError, ImportError):
    try:
        gi.require_version("AppIndicator3", "0.1")
        from gi.repository import AppIndicator3 as AppIndicator  # noqa: E402
    except (ValueError, ImportError):
        AppIndicator = None

from . import islemler, kayit, ortak, windscribe  # noqa: E402
from .ceviri import _  # noqa: E402

KAPALI_SIMGE = ortak.UYGULAMA_KIMLIGI + "-symbolic"
ACIK_SIMGE = ortak.UYGULAMA_KIMLIGI + "-bagli-symbolic"
YENILEME_SN = 4


def _arka_planda(is_, sonra):
    def calis():
        try:
            is_()
        except Exception:   # noqa: BLE001 — hata durum satırında görünür
            pass
        GLib.idle_add(sonra)
    threading.Thread(target=calis, daemon=True).start()


def _uygulamayi_ac():
    """Pencereyi açar ya da zaten açıksa öne getirir.

    Wayland'de GNOME, etkinleştirme jetonu olmadan bir pencerenin öne gelmesine izin
    vermez (odak çalma koruması): pencere arkada ya da küçültülmüşse ortada hiçbir şey
    olmaz. Masaüstü dosyası üzerinden ve bir açma bağlamıyla başlatınca jeton da gider.
    """
    try:
        bilgi = Gio.DesktopAppInfo.new(ortak.UYGULAMA_KIMLIGI + ".desktop")
    except TypeError:   # yeni PyGObject, dosya yoksa None yerine hata verir
        bilgi = None
    if bilgi is not None:
        try:
            bilgi.launch([], Gdk.Display.get_default().get_app_launch_context())
            return
        except GLib.Error:
            pass
    subprocess.Popen([sys.executable, "-P", "-m", "tunelux"], start_new_session=True)   # kaynaktan çalışırken


class Tepsi:
    def __init__(self):
        self.gosterge = AppIndicator.Indicator.new(
            "tunelux", KAPALI_SIMGE, AppIndicator.IndicatorCategory.APPLICATION_STATUS)
        for yol in (os.path.join(GLib.get_user_data_dir(), "icons"), "/usr/share/icons"):
            if os.path.exists(os.path.join(yol, "hicolor/symbolic/apps", KAPALI_SIMGE + ".svg")):
                self.gosterge.set_icon_theme_path(os.path.join(yol, "hicolor/symbolic/apps"))
                break
        self.gosterge.set_title("Tunelux")
        self.gosterge.set_status(AppIndicator.IndicatorStatus.ACTIVE)
        self.menu = Gtk.Menu()
        self.gosterge.set_menu(self.menu)
        self._imza = None
        self._mesgul = False
        self._ws_son = None              # Windscribe'ın son bilinen durumu
        self._ws_calisiyordu = None      # uygulama son bakışta açık mıydı
        self._ws_sor = True              # bir sonraki turda windscribe-cli'ye sorulsun mu
        self.yenile()
        GLib.timeout_add_seconds(YENILEME_SN, self.yenile)

    def yenile(self):
        if not ortak.ayar_oku().get("tepsi", True) or ortak.ust_cubuk_gostergesi_var():
            Gtk.main_quit()
            return GLib.SOURCE_REMOVE
        if not self._mesgul:
            threading.Thread(target=self._topla, daemon=True).start()
        return GLib.SOURCE_CONTINUE

    def _topla(self):
        # Windscribe'a sürekli sorulmaz: yalnızca uygulama az önce açıldıysa/kapandıysa
        # ya da tepsiden bir düğmeye basıldıysa. Kapalı uygulamaya hiç dokunulmaz.
        kurulu = windscribe.kurulu()
        calisiyor = kurulu and windscribe.calisiyor()
        sor = kurulu and (self._ws_sor or calisiyor != self._ws_calisiyordu)
        self._ws_calisiyordu = calisiyor
        self._ws_sor = False
        ozet = islemler.ozet(windscribe_sor=sor)
        if sor:
            self._ws_son = ozet["windscribe"]
        ozet["windscribe"] = self._ws_son
        GLib.idle_add(self._goster, ozet)

    def _goster(self, ozet):
        ws = ozet["windscribe"]
        wg = ozet["wireguard"]
        wp = ozet.get("warp")
        imza = repr((ws and (ws["hazir"], ws["durum"], ws["konum"], ws["ip"]), wp and (wp["hazir"], wp["durum"]),
                     [(b["ad"], b["aktif"]) for b in wg], self._mesgul, ozet.get("guncelleme")))
        if imza == self._imza:
            return GLib.SOURCE_REMOVE
        self._imza = imza
        for cocuk in self.menu.get_children():
            self.menu.remove(cocuk)

        acik_olan = ""
        bolumler = {k: [] for k in kayit.KIMLIKLER}   # menüdeki sıra: ana sayfadaki sıra
        if ws is not None:
            if ws["durum"] in ("bagli", "baglaniyor"):
                acik_olan = f"Windscribe · {ws['konum']}"
            oge = Gtk.CheckMenuItem(label="Windscribe" + (f" — {ws['konum']}" if ws["konum"] else ""))
            oge.set_active(ws["durum"] in ("bagli", "baglaniyor"))
            oge.set_sensitive((ws["hazir"] or ws["hata"] == "not-running") and not self._mesgul)
            oge.connect("toggled", lambda o: self._calistir(
                islemler.windscribe_ac if o.get_active() else islemler.windscribe_kapat))
            bolumler["ws"].append(oge)
        if wp is not None and wp["hazir"]:
            if wp["durum"] in ("bagli", "baglaniyor"):
                acik_olan = acik_olan or "Cloudflare WARP"
            oge = Gtk.CheckMenuItem(label="Cloudflare WARP")
            oge.set_active(wp["durum"] in ("bagli", "baglaniyor", "hata"))
            oge.set_sensitive(not self._mesgul)
            oge.connect("toggled", lambda o: self._calistir(
                islemler.warp_ac if o.get_active() else islemler.warp_kapat))
            bolumler["cf"].append(oge)
        for b in wg:
            if b["aktif"]:
                acik_olan = acik_olan or f"WireGuard · {b['ad']}"
            oge = Gtk.CheckMenuItem(label=f"WireGuard — {b['ad']}")
            oge.set_active(b["aktif"])
            oge.set_sensitive(not self._mesgul)
            oge.connect("toggled", lambda o, ad=b["ad"]: self._calistir(
                (lambda: islemler.wg_ac(ad)) if o.get_active() else (lambda: islemler.wg_kapat(ad))))
            bolumler["wg"].append(oge)
        for kimlik in kayit.sira():
            for oge in bolumler[kimlik]:
                self.menu.append(oge)
        if ws is None and not wg and not (wp and wp["hazir"]):
            self.menu.append(Gtk.MenuItem(label=_("No VPN connections yet"), sensitive=False))

        if ozet.get("guncelleme"):
            self.menu.append(Gtk.SeparatorMenuItem())
            yeni = Gtk.MenuItem(label=_("Update available: Tunelux {version}").format(version=ozet["guncelleme"]))
            yeni.connect("activate", lambda *_a: subprocess.Popen(
                [sys.executable, "-P", "-m", "tunelux", "update"], start_new_session=True))
            self.menu.append(yeni)
        self.menu.append(Gtk.SeparatorMenuItem())
        durum = _("Protected: {vpn}").format(vpn=acik_olan) if acik_olan else _("No VPN is on")
        self.menu.append(Gtk.MenuItem(label=durum, sensitive=False))
        ac = Gtk.MenuItem(label=_("Open Tunelux"))
        ac.connect("activate", lambda *_a: _uygulamayi_ac())
        self.menu.append(ac)
        gizle = Gtk.MenuItem(label=_("Hide this icon"))
        gizle.connect("activate", lambda *_a: self._gizle())
        self.menu.append(gizle)
        cik = Gtk.MenuItem(label=_("Quit Tunelux"))
        cik.connect("activate", lambda *_a: self._cik())
        self.menu.append(cik)
        self.menu.show_all()
        self.gosterge.set_secondary_activate_target(ac)

        self.gosterge.set_icon_full(ACIK_SIMGE if acik_olan else KAPALI_SIMGE, durum)
        self.gosterge.set_title(f"Tunelux — {durum}")
        return GLib.SOURCE_REMOVE

    def _calistir(self, is_):
        if self._mesgul:
            return
        self._mesgul = True

        def bitti():
            self._mesgul = False
            self._ws_sor = True
            # Windscribe bağlanma isteği beklemeden döner; durumu biraz sonra yeniden oku
            GLib.timeout_add_seconds(3, lambda: (setattr(self, "_ws_sor", True), self.yenile(),
                                                 GLib.SOURCE_REMOVE)[2])
            self.yenile()

        _arka_planda(is_, bitti)

    def _cik(self):
        # açık bir Tunelux penceresi varsa o da kapansın; sonra bu süreç
        subprocess.Popen([sys.executable, "-P", "-m", "tunelux", "quit"], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        Gtk.main_quit()

    def _gizle(self):
        ayar = ortak.ayar_oku()
        ayar["tepsi"] = False
        ortak.ayar_yaz(ayar)
        Gtk.main_quit()


def main() -> int:
    if AppIndicator is None:
        print("Tray icon needs the AppIndicator library "
              "(Fedora: libappindicator-gtk3, Ubuntu/Debian: gir1.2-ayatanaappindicator3-0.1).", file=sys.stderr)
        return 1
    if not ortak.ayar_oku().get("tepsi", True) or ortak.ust_cubuk_gostergesi_var():
        return 0
    ortak.DURUM_KLASORU.mkdir(parents=True, exist_ok=True)
    kilit = open(ortak.DURUM_KLASORU / "tepsi.kilit", "a+")   # "w" kilidi alamayanın da dosyayı boşaltırdı
    try:
        fcntl.flock(kilit, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return 0   # bu oturumda zaten bir simge var
    kilit.seek(0)
    kilit.truncate()
    kilit.write(str(os.getpid()))   # "Tunelux'tan çık" bu süreci bulup kapatabilsin
    kilit.flush()
    signal.signal(signal.SIGTERM, lambda *_a: GLib.idle_add(Gtk.main_quit))
    Tepsi()
    Gtk.main()
    return 0
