#!/usr/bin/env python3
"""One scenario in the real window, on an invisible screen (test_pencere.py starts it inside mutter).

Settings, VPN clients and the password prompt are the stand-ins of temel.py.
"""

import json
import sys
import time

import temel

senaryo, dil = sys.argv[1:3]
(temel.GECICI / "config" / "tunelux").mkdir()
(temel.GECICI / "config" / "tunelux" / "ayar.json").write_text(json.dumps({"dil": dil, "guncelleme_kontrol": False}))

from tunelux import algila, arayuz, ortak, windscribe, yerel  # noqa: E402
from gi.repository import Adw, GLib, Gtk  # noqa: E402

ortak.ISARET_KLASORU = temel.GECICI / "config" / "etc-tunelux"
ortak.ISARET_KLASORU.mkdir()
yerel.DURUM_DOSYASI = temel.GECICI / "state" / "yerel.json"
algila.NET = temel.GECICI / "state"
windscribe.kurulu = lambda: False
arayuz.tepsiyi_baslat = lambda: None
uygulama = arayuz.Uygulama()


def bekle(kosul, en_cok=10):
    son = time.monotonic() + en_cok
    while not kosul() and time.monotonic() < son:
        GLib.MainContext.default().iteration(False)
        time.sleep(.005)
    assert kosul(), "timed out"


def bul(kok, tur):
    c = kok.get_first_child()
    while c:
        if isinstance(c, tur):
            yield c
        yield from bul(c, tur)
        c = c.get_next_sibling()


def pencere_yaniti(yanit):
    d = uygulama.pencere.get_visible_dialog()
    d.set_close_response(yanit)
    d.close()
    bekle(lambda: uygulama.pencere.get_visible_dialog() is None)


def warp_kur():
    """Set up… → Accept and register: satır aç/kapat anahtarına döner."""
    satir = next(bul(uygulama.pencere, arayuz.WarpSatiri))
    bekle(satir.eylem.get_visible)
    assert (satir.eylem.get_label(), satir.anahtar.get_visible()) == ("Set up…", False)
    satir.eylem.emit("clicked")
    bekle(uygulama.pencere.get_visible_dialog)
    pencere_yaniti("vazgec")
    assert not (temel.GECICI / "data" / "warp").exists(), "vazgeçince kabul kaydedilmemeli"
    satir.eylem.emit("clicked")
    bekle(uygulama.pencere.get_visible_dialog)
    pencere_yaniti("kabul")
    bekle(satir.anahtar.get_visible)
    assert (satir.get_subtitle(), satir.eylem.get_visible()) == ("Disconnected", False)


def warp_takilmis():
    """Kayıtlı ama kabulü kaydedilmemiş (0.12.1 ve öncesi)."""
    (temel.GECICI / "data" / "sahte-warp-kaydi").touch()
    warp_kur()


def yerel_ag():
    """Yerel ağ penceresi: seçim ve altındaki kutu ayar dosyalarına doğru yazılır."""
    p = uygulama.pencere
    izin, izin_gelen, engel, birak = {
        "en": ("Always allow", "Always allow · devices can connect to this computer too", "Block", "Leave it to the VPN"),
        "tr": ("Her zaman izin ver", "Her zaman izin ver · cihazlar da bu bilgisayara bağlanabilir", "Engelle",
               "VPN'e bırak")}[dil]

    def sec(kip, kutu, yanit, dosyalar, ozet):
        onceki = yerel.kip(), yerel.gelen_acik()
        p.yerel_satiri.emit("activated")
        bekle(p.get_visible_dialog)
        satirlar = list(bul(p.get_visible_dialog(), Adw.ActionRow))
        vpn, izinli, alt, engelli = satirlar
        isaretli = [next(bul(s, Gtk.CheckButton)) for s in satirlar]
        assert [i.get_active() for i in isaretli] == [onceki[0] == "vpn", onceki[0] == "izin", onceki[1],
                                                      onceki[0] == "engel"], "geçerli ayar işaretli açılmalı"
        {"vpn": vpn, "izin": izinli, "engel": engelli}[kip].activate()
        bekle(isaretli[{"vpn": 0, "izin": 1, "engel": 3}[kip]].get_active)
        assert alt.get_visible() == (kip == "izin"), "kutu yalnızca Always allow seçiliyken görünmeli"
        if isaretli[2].get_active() != kutu:
            alt.activate()
            bekle(lambda: isaretli[2].get_active() == kutu)
        pencere_yaniti(yanit)
        bekle(lambda: p.yerel_satiri.get_sensitive() and p.yerel_satiri.get_subtitle() == ozet)
        assert sorted(d.name for d in ortak.ISARET_KLASORU.iterdir()) == dosyalar

    assert p.yerel_satiri.get_subtitle() == birak
    sec("izin", False, "uygula", ["yerel"], izin)
    sec("izin", True, "uygula", ["yerel", "yerel-gelen"], izin_gelen)
    sec("izin", False, "vazgec", ["yerel", "yerel-gelen"], izin_gelen)
    sec("engel", False, "uygula", ["yerel-engel"], engel)
    sec("izin", False, "uygula", ["yerel"], izin)       # kutu kendiliğinden geri gelmez
    sec("vpn", False, "uygula", [], birak)


def basla():
    try:
        globals()[senaryo]()
        print("TAMAM", flush=True)
    finally:
        uygulama.quit()


uygulama.connect("activate", lambda *_a: GLib.idle_add(basla))
uygulama.run([])
