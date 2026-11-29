// SPDX-License-Identifier: MIT
// Tunelux top bar indicator.
//
// Performance rule: nothing runs on a timer. The icon follows NetworkManager's own
// device signals (a tunnel appears or disappears); the `tunelux` command runs only
// when the menu is opened or a switch is used. A process spawned from GNOME Shell on
// a timer can make games stutter, so there is deliberately no polling here.

import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import NM from 'gi://NM';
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
};

function dilSec() {
    // Tunelux'un kendi dil ayarı, yoksa sistem dili
    try {
        const yol = GLib.build_filenamev([GLib.get_user_config_dir(), 'tunelux', 'ayar.json']);
        const [ok, icerik] = GLib.file_get_contents(yol);
        if (ok) {
            const dil = JSON.parse(new TextDecoder().decode(icerik)).dil;
            if (dil === 'tr' || dil === 'en')
                return dil;
        }
    } catch {
        // ayar dosyası yok
    }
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
    } catch (e) {
        bitince?.(false, '');
    }
}

const Gosterge = GObject.registerClass(
class TuneluxGosterge extends PanelMenu.Button {
    _init(eklenti) {
        super._init(0.5, 'Tunelux');
        this._simgeler = {
            kapali: Gio.FileIcon.new(eklenti.dir.resolve_relative_path('icons/tunelux-kapali-symbolic.svg')),
            acik: Gio.FileIcon.new(eklenti.dir.resolve_relative_path('icons/tunelux-acik-symbolic.svg')),
        };
        this._simge = new St.Icon({gicon: this._simgeler.kapali, style_class: 'system-status-icon'});
        this.add_child(this._simge);

        this._durum = null;
        this._sorguda = false;
        this._basarisiz = false;
        this._menuyuKur();
        this.menu.connect('open-state-changed', (_m, acik) => {
            if (acik)
                this._durumuAl();
        });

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
            for (const sinyal of ['device-added', 'device-removed', 'active-connection-added', 'active-connection-removed'])
                this._nmSinyalleri.push(this._nm.connect(sinyal, () => this._simgeyiGuncelle()));
            this._simgeyiGuncelle();
        });
    }

    // Tailscale dışında bir tünel (WireGuard/tun) varsa bir VPN açıktır
    _simgeyiGuncelle() {
        if (!this._nm)
            return;
        const acik = this._nm.get_devices().some(d => {
            const tur = d.get_device_type();
            const ad = d.get_iface() ?? '';
            return (tur === NM.DeviceType.WIREGUARD || tur === NM.DeviceType.TUN) &&
                !ad.startsWith('tailscale') && d.get_state() !== NM.DeviceState.UNAVAILABLE;
        });
        this._simge.gicon = acik ? this._simgeler.acik : this._simgeler.kapali;
        if (this.menu.isOpen)
            this._durumuAl();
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
        calistir([...args, '--notify'], () => this._simgeyiGuncelle());
    }

    _menuyuKur() {
        this.menu.removeAll();
        const d = this._durum;
        if (!d) {
            this.menu.addMenuItem(new PopupMenu.PopupMenuItem(
                this._basarisiz ? _('Tunelux is not installed') : _('Loading…'),
                {reactive: false}));
        } else {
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
                this.menu.addMenuItem(oge);
            }
            for (const b of d.wireguard) {
                const oge = new PopupMenu.PopupSwitchMenuItem(`WireGuard — ${b.ad}`, b.aktif);
                oge.connect('toggled', (_o, durum) => this._islem(['wg', durum ? 'up' : 'down', b.ad]));
                this.menu.addMenuItem(oge);
            }
            if (!d.windscribe_kurulu && d.wireguard.length === 0) {
                this.menu.addMenuItem(new PopupMenu.PopupMenuItem(_('No VPN connections yet'),
                    {reactive: false}));
            }
            if (d.disari.length > 0) {
                const adlar = [...new Set(d.disari.map(x => x.ad))].join(', ');
                this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
                const uyari = new PopupMenu.PopupImageMenuItem(
                    _('%s is on outside Tunelux').replace('%s', adlar), 'dialog-warning-symbolic',
                    {reactive: false});
                this.menu.addMenuItem(uyari);
                this.menu.addMenuItem(new PopupMenu.PopupMenuItem(_('Two VPNs at once can mix up traffic'),
                    {reactive: false}));
            }
        }
        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        const kapat = new PopupMenu.PopupMenuItem(_('Turn every VPN off'));
        kapat.connect('activate', () => this._islem(['off']));
        this.menu.addMenuItem(kapat);
        const ac = new PopupMenu.PopupMenuItem(_('Open Tunelux'));
        ac.connect('activate', () => calistir([]));
        this.menu.addMenuItem(ac);
    }

    destroy() {
        this._yokEdildi = true;
        if (this._nm) {
            for (const id of this._nmSinyalleri)
                this._nm.disconnect(id);
            this._nm = null;
        }
        super.destroy();
    }
});

export default class TuneluxEklentisi extends Extension {
    enable() {
        DIL = dilSec();
        this._gosterge = new Gosterge(this);
        Main.panel.addToStatusArea(this.uuid, this._gosterge);
    }

    disable() {
        this._gosterge?.destroy();
        this._gosterge = null;
    }
}
