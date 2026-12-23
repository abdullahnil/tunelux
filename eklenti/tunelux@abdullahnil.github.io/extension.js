// SPDX-License-Identifier: MIT
// Tunelux top bar indicator: a pill.
//
//   [ ⏻ ][ WS ][ WG ][ CF ]   the VPN slots (YUVALAR) in the order set on the app's main page;
//                             Preferences → "VPNs in the top bar" shows only the first N
//   left click WS  → Windscribe on/off
//   left click WG  → WireGuard on/off (the last connection used)
//   left click CF  → Cloudflare WARP on/off (shown once WARP is set up)
//   left click ⏻   → everything off; when everything is off, the last used VPN on
//   right click    → the full menu
//
// While on: ⏻ green, WS purple, WG burgundy, CF orange (stylesheet.css).
//
// The "tek" look is the original single tunnel icon (a lock while a VPN is on); there
// any click opens the menu.
//
// Performance rule: nothing runs on a timer. The state comes from NetworkManager's own
// signals (a tunnel appears or disappears, a connection is added); the `tunelux`
// command runs only when the menu is opened or a part is clicked. A process spawned
// from GNOME Shell on a timer can make games stutter, so there is no polling here.

import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import NM from 'gi://NM';
import Shell from 'gi://Shell';
import St from 'gi://St';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

const TR = {
    'Loading…': 'Yükleniyor…',
    'Windscribe': 'Windscribe',
    'No VPN connections yet': 'Henüz VPN bağlantısı yok',
    'Turn every VPN off': "Bütün VPN'leri kapat",
    'Open Tunelux': "Tunelux'u aç",
    '%s is on outside Tunelux': '%s Tunelux dışından açık',
    'Two VPNs at once can mix up traffic': 'Aynı anda iki VPN trafiği karıştırabilir',
    'Tunelux is not installed': 'Tunelux kurulu değil',
    'Windscribe app closed': 'Windscribe uygulaması kapalı',
    'Windscribe on/off': 'Windscribe aç/kapat',
    'WireGuard on/off': 'WireGuard aç/kapat',
    'Cloudflare WARP on/off': 'Cloudflare WARP aç/kapat',
    'Turn the last used VPN on': 'Son kullanılan VPN’i aç',
    'Update available: Tunelux %s': 'Güncelleme var: Tunelux %s',
};

// VPN yuvaları: tunelux/kayit.py ile aynı kimlikler. Yeni bir VPN için buraya bir kayıt,
// stylesheet.css'e rengi (.tunelux-<kimlik>.tunelux-acik) ve icons/'a simgesi eklenir.
const YUVALAR = {
    ws: {yazi: 'WS', simge: 'tunelux-windscribe', ipucu: 'Windscribe on/off', komut: ['windscribe', 'toggle']},
    wg: {yazi: 'WG', simge: 'tunelux-wireguard', ipucu: 'WireGuard on/off', komut: ['wg', 'toggle']},
    cf: {yazi: 'CF', simge: 'tunelux-warp', ipucu: 'Cloudflare WARP on/off', komut: ['warp', 'toggle']},
};

// Kullanıcının sırası (ayar.json → vpn_sirasi); bilinmeyenler atılır, eksikler sona eklenir
function siraOku(ayar) {
    const sira = (Array.isArray(ayar.vpn_sirasi) ? ayar.vpn_sirasi : [])
        .filter((k, i, a) => k in YUVALAR && a.indexOf(k) === i);
    return [...sira, ...Object.keys(YUVALAR).filter(k => !sira.includes(k))];
}

// Kapsülde en fazla kaç VPN (ayar.json → panel_sayi; 0 ya da yoksa hepsi)
function panelSayisi(ayar) {
    return Number.isInteger(ayar.panel_sayi) && ayar.panel_sayi > 0 ? ayar.panel_sayi : Infinity;
}

const AYAR_YOLU = GLib.build_filenamev([GLib.get_user_config_dir(), 'tunelux', 'ayar.json']);

function ayarOku() {
    try {
        const [ok, icerik] = GLib.file_get_contents(AYAR_YOLU);
        if (ok)
            return JSON.parse(new TextDecoder().decode(icerik));
    } catch {
        // ayar dosyası henüz yok
    }
    return {};
}

function dilSec(ayar) {
    if (ayar.dil === 'tr' || ayar.dil === 'en')
        return ayar.dil;
    return GLib.get_language_names().some(d => d.startsWith('tr')) ? 'tr' : 'en';
}

let DIL = 'en';
const _ = s => (DIL === 'tr' ? TR[s] ?? s : s);

function calistir(args, bitince) {
    try {
        const p = Gio.Subprocess.new(['tunelux', ...args],
            Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE);
        p.communicate_utf8_async(null, null, (_p, sonuc) => {
            let cikti = '';
            try {
                [, cikti] = p.communicate_utf8_finish(sonuc);
            } catch (e) {
                logError(e, 'Tunelux');
            }
            bitince?.(p.get_successful(), cikti);
        });
    } catch {
        bitince?.(false, '');
    }
}

function windscribeKurulu() {
    return GLib.file_test('/opt/windscribe/windscribe-cli', GLib.FileTest.IS_EXECUTABLE) ||
        GLib.find_program_in_path('windscribe-cli') !== null;
}

// Cloudflare WARP kurulu ve kullanıcı şartlarını kabul etmiş mi (warp-cli bunu kullanıcının
// veri klasöründe tutar); komut çalıştırmadan, yalnızca dosyalara bakarak
function warpKurulu() {
    return GLib.find_program_in_path('warp-cli') !== null &&
        GLib.file_test(GLib.build_filenamev([GLib.get_user_data_dir(), 'warp', 'accepted-tos.txt']),
            GLib.FileTest.EXISTS);
}

// Tunelux'un yönettiği WireGuard bağlantıları kalıcıdır (/etc/NetworkManager; Ubuntu'da netplan'in
// /run altına yazdığı netplan-… dosyaları); Windscribe'ın utunNNN'i ve Tailscale yalnızca bellekte
// (/run) yaşar. tunelux/wireguard.py'deki KALICI_YOLLAR ile aynı.
const KALICI_YOLLAR = ['/etc/', '/run/NetworkManager/system-connections/netplan-'];

function bizimWireGuard(baglanti) {
    const dosya = baglanti?.get_filename() ?? '';
    return baglanti?.get_connection_type() === 'wireguard' && KALICI_YOLLAR.some(y => dosya.startsWith(y));
}

const Gosterge = GObject.registerClass(
class TuneluxGosterge extends PanelMenu.Button {
    _init(eklenti) {
        super._init(0.5, 'Tunelux');
        this.track_hover = false;   // vurgu kapsülün parçalarında
        this._eklenti = eklenti;
        this._simge = ad => Gio.FileIcon.new(eklenti.dir.resolve_relative_path(`icons/${ad}-symbolic.svg`));

        // Sol tık parçalara, sağ tık menüye. GNOME 48+ menüyü bir tıklama hareketiyle
        // açar: onu yalnızca sağ tuşa bağla. Daha eski sürümler vfunc_event kullanır (aşağıda).
        this._yeniShell = !!this._clickGesture;
        if (this._yeniShell) {
            this._sagTik = new Clutter.ClickGesture({required_button: Clutter.BUTTON_SECONDARY});
            this._sagTik.set_recognize_on_press(true);
            this._sagTik.connect('recognize', () => this.menu.toggle());
            this.add_action(this._sagTik);
        }

        // Panel düğmesi boyutunu yalnızca İLK çocuğuna göre hesaplar: iki görünüm tek bir
        // kutuda durur, yoksa kapsüle yer kalmaz ve hiç görünmez
        this._icerik = new St.BoxLayout({y_align: Clutter.ActorAlign.CENTER});
        this.add_child(this._icerik);

        // tek simge görünümü (ilk tasarım)
        this._tekSimge = new St.Icon({gicon: this._simge('tunelux-kapali'), style_class: 'system-status-icon'});
        this._icerik.add_child(this._tekSimge);

        this._kapsul = new St.BoxLayout({style_class: 'tunelux-kapsul', y_align: Clutter.ActorAlign.CENTER});
        this._icerik.add_child(this._kapsul);
        this._guc = this._parca('tunelux-guc', '', () => this._calistir(this._herhangi ? ['off'] : ['on']));
        this._parcalar = {};
        for (const [kimlik, y] of Object.entries(YUVALAR))
            this._parcalar[kimlik] = this._parca(`tunelux-${kimlik}`, _(y.ipucu), () => this._calistir(y.komut));
        this._guc.set_child(new St.Icon({gicon: this._simge('tunelux-guc'), style_class: 'system-status-icon'}));

        this._ayar = ayarOku();
        this._gorunumuKur();
        this._siralamayiKur();
        this._wsKurulu = windscribeKurulu();
        this._herhangi = false;

        this._durum = null;
        this._sorguda = false;
        this._basarisiz = false;
        this._menuyuKur();
        this.menu.connect('open-state-changed', (_m, acik) => {
            if (acik)
                this._durumuAl();
        });

        // Tercihlerde görünüm/dil değişince (dosya izleme olaya dayalı, zamanlayıcı değil)
        try {
            this._izleyici = Gio.File.new_for_path(AYAR_YOLU).monitor_file(Gio.FileMonitorFlags.NONE, null);
            this._izleyici.connect('changed', (_m, _f, _o, olay) => {
                if (olay === Gio.FileMonitorEvent.CHANGES_DONE_HINT || olay === Gio.FileMonitorEvent.CREATED)
                    this._ayarDegisti();
            });
        } catch (e) {
            logError(e, 'Tunelux');
        }

        this._nmSinyalleri = [];
        NM.Client.new_async(null, (_o, sonuc) => {
            try {
                this._nm = NM.Client.new_finish(sonuc);
            } catch (e) {
                logError(e, 'Tunelux');
                return;
            }
            if (this._yokEdildi)
                return;
            for (const sinyal of ['device-added', 'device-removed', 'active-connection-added',
                'active-connection-removed', 'connection-added', 'connection-removed'])
                this._nmSinyalleri.push(this._nm.connect(sinyal, () => this._durumuGuncelle()));
            this._durumuGuncelle();
        });
    }

    vfunc_event(event) {
        // GNOME 48+: tıklamaları hareketler (gesture) yönetir; burada yapılacak bir şey yok.
        // Üst sınıfın bu fonksiyonu yoktur, çağrılmamalı.
        if (this._yeniShell)
            return Clutter.EVENT_PROPAGATE;
        // GNOME 46/47: üst sınıf her basışta menüyü açar
        if (this._tek)
            return super.vfunc_event(event);
        // kapsülde yalnızca sağ tık menüyü açar; sol tık parçalara kalır
        if (event.type() === Clutter.EventType.BUTTON_PRESS && event.get_button() === Clutter.BUTTON_SECONDARY) {
            this.menu.toggle();
            return Clutter.EVENT_STOP;
        }
        return Clutter.EVENT_PROPAGATE;
    }

    _parca(sinif, ipucu, tiklaninca) {
        const dugme = new St.Button({style_class: `tunelux-parca ${sinif}`, can_focus: true,
            accessible_name: ipucu, y_align: Clutter.ActorAlign.CENTER});
        dugme.connect('clicked', tiklaninca);
        this._kapsul.add_child(dugme);
        return dugme;
    }

    _gorunumuKur() {
        this._tek = this._ayar.panel_gorunum === 'tek';
        this._tekSimge.visible = this._tek;
        this._kapsul.visible = !this._tek;
        this.track_hover = this._tek;   // tek simgede vurgu düğmenin tamamında
        if (this._yeniShell) {
            // tek simge: her tık menüyü açar; kapsül: sol tık parçalara, sağ tık menüye
            this._clickGesture.set_enabled(this._tek);
            this._sagTik.set_enabled(!this._tek);
        }
        const yazi = this._ayar.panel_gorunum === 'yazi';
        for (const [kimlik, y] of Object.entries(YUVALAR)) {
            this._parcalar[kimlik].set_child(yazi
                ? new St.Label({text: y.yazi, style_class: 'tunelux-yazi', y_align: Clutter.ActorAlign.CENTER})
                : new St.Icon({gicon: this._simge(y.simge), style_class: 'system-status-icon'}));
        }
    }

    // Parçaları kullanıcının sırasına diz (güç düğmesi hep en solda)
    _siralamayiKur() {
        for (const kimlik of siraOku(this._ayar)) {
            const dugme = this._parcalar[kimlik];
            this._kapsul.remove_child(dugme);
            this._kapsul.add_child(dugme);
        }
    }

    _ayarDegisti() {
        const yeni = ayarOku();
        const gorunum = yeni.panel_gorunum !== this._ayar.panel_gorunum;
        const konum = (yeni.panel_konum ?? 'sag') !== (this._ayar.panel_konum ?? 'sag');
        const sira = siraOku(yeni).join() !== siraOku(this._ayar).join();
        const sayi = panelSayisi(yeni) !== panelSayisi(this._ayar);
        this._ayar = yeni;
        DIL = dilSec(yeni);
        if (gorunum)
            this._gorunumuKur();
        if (sira)
            this._siralamayiKur();
        if (sira || sayi)
            this._durumuGuncelle();
        if (konum)
            this._eklenti.konumuDegistir();   // göstergeyi yeni bölümde yeniden kurar
    }

    // Hangi VPN açık: yalnızca NetworkManager'ın bildiklerinden, komut çalıştırmadan
    _durumuGuncelle() {
        if (!this._nm)
            return;
        const cihazlar = this._nm.get_devices();
        const wsAcik = this._wsKurulu && cihazlar.some(d => (d.get_iface() ?? '').startsWith('utun'));
        const wgAcik = this._nm.get_active_connections().some(a => bizimWireGuard(a.get_connection()));
        const wgVar = this._nm.get_connections().some(bizimWireGuard);
        // WARP'ın tüneli (tüm trafik kipinde); kurulum bilgisi her olayda yeniden okunur ki
        // pencereden kurulup kaydolunca kapsülde hemen görünsün
        const cfVar = warpKurulu();
        const cfAcik = cfVar && cihazlar.some(d => d.get_iface() === 'CloudflareWARP');
        this._herhangi = wsAcik || wgAcik || cfAcik;
        this._tekSimge.gicon = this._simge(this._herhangi ? 'tunelux-acik' : 'tunelux-kapali');

        // her yuva: kurulu/ayarlı mı (kapsülde yer alabilir) ve açık mı
        const durum = {
            ws: {var: this._wsKurulu, acik: wsAcik},
            wg: {var: wgVar, acik: wgAcik},
            cf: {var: cfVar, acik: cfAcik},
        };
        // sıraya göre, var olanlardan ilk N tanesi (Tercihler → Üst çubukta kaç VPN)
        const gosterilen = siraOku(this._ayar).filter(k => durum[k]?.var).slice(0, panelSayisi(this._ayar));
        const isaretler = [[this._guc, this._herhangi]];
        for (const [kimlik, dugme] of Object.entries(this._parcalar)) {
            dugme.visible = gosterilen.includes(kimlik);
            isaretler.push([dugme, !!durum[kimlik]?.acik]);
        }
        for (const [dugme, acik] of isaretler) {
            if (acik)
                dugme.add_style_class_name('tunelux-acik');
            else
                dugme.remove_style_class_name('tunelux-acik');
        }
        this._guc.accessible_name = this._herhangi ? _('Turn every VPN off') : _('Turn the last used VPN on');
        if (this.menu.isOpen)
            this._durumuAl();
    }

    _calistir(args) {
        if (this._bekliyor)
            return;
        this._bekliyor = true;
        this._kapsul.opacity = 140;
        calistir([...args, '--notify'], () => {
            this._bekliyor = false;
            if (this._yokEdildi)
                return;
            this._kapsul.opacity = 255;
            this._durumuGuncelle();
        });
    }

    _durumuAl() {
        if (this._sorguda)
            return;
        this._sorguda = true;
        calistir(['status'], (ok, cikti) => {
            this._sorguda = false;
            if (this._yokEdildi)
                return;
            try {
                this._durum = ok ? JSON.parse(cikti) : null;
            } catch {
                this._durum = null;
            }
            this._basarisiz = this._durum === null;
            this._menuyuKur();
        });
    }

    _islem(args) {
        this.menu.close();
        this._calistir(args);
    }

    _menuyuKur() {
        this.menu.removeAll();
        const d = this._durum;
        if (!d) {
            this.menu.addMenuItem(new PopupMenu.PopupMenuItem(
                this._basarisiz ? _('Tunelux is not installed') : _('Loading…'), {reactive: false}));
        } else {
            // menüdeki sıra da kullanıcının sırası
            const bolumler = {ws: [], wg: [], cf: []};
            if (d.windscribe_kurulu) {
                const ws = d.windscribe;
                const acik = ws ? ['bagli', 'baglaniyor'].includes(ws.durum) : d.windscribe_tunel;
                let etiket = _('Windscribe');
                if (ws?.konum)
                    etiket += ` — ${ws.konum}`;
                else if (ws?.hata === 'not-running')
                    etiket += ` (${_('Windscribe app closed')})`;
                const oge = new PopupMenu.PopupSwitchMenuItem(etiket, acik);
                oge.connect('toggled', (_o, durum) => this._islem(['windscribe', durum ? 'on' : 'off']));
                bolumler.ws.push(oge);
            }
            if (d.warp?.hazir) {
                const oge = new PopupMenu.PopupSwitchMenuItem('Cloudflare WARP',
                    ['bagli', 'baglaniyor', 'hata'].includes(d.warp.durum));
                oge.connect('toggled', (_o, durum) => this._islem(['warp', durum ? 'on' : 'off']));
                bolumler.cf.push(oge);
            }
            for (const b of d.wireguard) {
                const oge = new PopupMenu.PopupSwitchMenuItem(`WireGuard — ${b.ad}`, b.aktif);
                oge.connect('toggled', (_o, durum) => this._islem(['wg', durum ? 'up' : 'down', b.ad]));
                bolumler.wg.push(oge);
            }
            for (const kimlik of siraOku(this._ayar)) {
                for (const oge of bolumler[kimlik] ?? [])
                    this.menu.addMenuItem(oge);
            }
            if (!d.windscribe_kurulu && d.wireguard.length === 0 && !d.warp?.hazir) {
                this.menu.addMenuItem(new PopupMenu.PopupMenuItem(_('No VPN connections yet'),
                    {reactive: false}));
            }
            if (d.disari.length > 0) {
                const adlar = [...new Set(d.disari.map(x => x.ad))].join(', ');
                this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
                this.menu.addMenuItem(new PopupMenu.PopupImageMenuItem(
                    _('%s is on outside Tunelux').replace('%s', adlar), 'dialog-warning-symbolic',
                    {reactive: false}));
                this.menu.addMenuItem(new PopupMenu.PopupMenuItem(_('Two VPNs at once can mix up traffic'),
                    {reactive: false}));
            }
        }
        if (d?.guncelleme) {
            // son günlük denetimin bulduğu sürüm; eklentinin kendisi GitHub'a sormaz
            this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
            const yeni = new PopupMenu.PopupImageMenuItem(
                _('Update available: Tunelux %s').replace('%s', d.guncelleme), 'software-update-available-symbolic');
            yeni.connect('activate', () => calistir(['update']));
            this.menu.addMenuItem(yeni);
        }
        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        const kapat = new PopupMenu.PopupMenuItem(_('Turn every VPN off'));
        kapat.connect('activate', () => this._islem(['off']));
        this.menu.addMenuItem(kapat);
        const ac = new PopupMenu.PopupMenuItem(_('Open Tunelux'));
        ac.connect('activate', () => {
            // GNOME Shell'in kendisi açınca pencere arkada ya da küçültülmüş olsa da öne gelir;
            // düz bir komutla açmak Wayland'in odak çalma korumasına takılır
            const uygulama = Shell.AppSystem.get_default().lookup_app('io.github.abdullahnil.Tunelux.desktop');
            const pencereler = uygulama?.get_windows() ?? [];
            if (pencereler.length > 0)
                Main.activateWindow(pencereler[0]);   // küçültülmüşse açar, başka çalışma alanındaysa oraya geçer
            else if (uygulama)
                uygulama.activate();
            else
                calistir([]);
        });
        this.menu.addMenuItem(ac);
    }

    destroy() {
        this._yokEdildi = true;
        this._izleyici?.cancel();
        if (this._nm) {
            for (const id of this._nmSinyalleri)
                this._nm.disconnect(id);
            this._nm = null;
        }
        super.destroy();
    }
});

// Tercihlerdeki "sol" / "orta" / "sag" → üst çubuğun bölümü. Solda ve ortada mevcut
// öğelerin sonuna (ör. saatin sağına), sağda en başa (sistem simgelerinin soluna) eklenir.
const BOLUMLER = {sol: 'left', orta: 'center', sag: 'right'};

export default class TuneluxEklentisi extends Extension {
    enable() {
        const ayar = ayarOku();
        DIL = dilSec(ayar);
        const bolum = BOLUMLER[ayar.panel_konum] ?? 'right';
        const kutu = {left: Main.panel._leftBox, center: Main.panel._centerBox}[bolum];
        this._gosterge = new Gosterge(this);
        Main.panel.addToStatusArea(this.uuid, this._gosterge, kutu ? kutu.get_n_children() : 0, bolum);
    }

    disable() {
        if (this._konumKaynagi) {
            GLib.source_remove(this._konumKaynagi);
            this._konumKaynagi = 0;
        }
        this._gosterge?.destroy();
        this._gosterge = null;
    }

    konumuDegistir() {
        // göstergenin kendi dosya izleme geri çağrısının içinden yok etmemek için bir sonraki turda
        if (this._konumKaynagi)
            return;
        this._konumKaynagi = GLib.idle_add(GLib.PRIORITY_DEFAULT, () => {
            this._konumKaynagi = 0;
            this._gosterge?.destroy();
            this._gosterge = null;
            this.enable();
            return GLib.SOURCE_REMOVE;
        });
    }
}
