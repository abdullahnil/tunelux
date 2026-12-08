// SPDX-License-Identifier: MIT
// Tunelux for KDE Plasma 6: the same pill as the GNOME top bar indicator.
//
//   [ ⏻ ][ WS ][ WG ][ CF ]   the VPN slots in the order set on the app's main page
//   click a part   → that VPN on/off       click ⏻ → everything off / the last used VPN on
//   ▾ (or the single icon look) → a popup with a switch for every connection
//
// Performance rule, as in the GNOME extension: nothing runs on a timer. A tiny
// `ip monitor link` sleeps until the kernel reports a network interface change (a tunnel
// coming up or going down); only then, when the popup opens or after a click is
// `tunelux status` run once. Everything the widget shows comes from that command, so new
// VPN slots show up here without changes.

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PlasmaComponents3
import org.kde.plasma.extras as PlasmaExtras
import org.kde.plasma.plasma5support as P5Support
import org.kde.kirigami as Kirigami

PlasmoidItem {
    id: root

    property var durum: null          // `tunelux status` çıktısı
    property bool basarisiz: false     // tunelux bulunamadı ya da çıktı okunamadı
    property bool mesgul: false        // bir aç/kapat komutu çalışıyor

    readonly property string gucRengi: "#26a269"
    readonly property var simgeler: ({ws: "tunelux-windscribe", wg: "tunelux-wireguard", cf: "tunelux-warp"})
    readonly property var yuvalar: durum && durum.yuvalar ? durum.yuvalar : []
    readonly property bool herhangi: yuvalar.some(y => y.acik)
    // sıraya göre, kurulu/ayarlı olanlardan ilk N tanesi (Tercihler → Üst çubukta kaç VPN)
    readonly property var gosterilen: {
        const varolan = yuvalar.filter(y => y.var);
        const n = durum && durum.panel_sayi > 0 ? durum.panel_sayi : varolan.length;
        return varolan.slice(0, n);
    }
    readonly property string gorunum: durum && durum.panel_gorunum ? durum.panel_gorunum : "simge"

    // ---------- çeviri: Tunelux'un dil ayarı (status → dil), yoksa sistem dili ----------
    readonly property bool turkce: durum && durum.dil ? durum.dil === "tr" : Qt.locale().name.startsWith("tr")
    readonly property var tr: ({
        "Turn every VPN off": "Bütün VPN'leri kapat",
        "Turn the last used VPN on": "Son kullanılan VPN'i aç",
        "Open Tunelux": "Tunelux'u aç",
        "No VPN is on": "Hiçbir VPN açık değil",
        "No VPN connections yet": "Henüz VPN bağlantısı yok",
        "Tunelux is not installed": "Tunelux kurulu değil",
        "Loading…": "Yükleniyor…",
        "Windscribe app closed": "Windscribe uygulaması kapalı",
        "%1 is on outside Tunelux": "%1 Tunelux dışından açık",
        "Two VPNs at once can mix up traffic": "Aynı anda iki VPN trafiği karıştırabilir",
        "Update available: Tunelux %1": "Güncelleme var: Tunelux %1",
        "Protected: %1": "Korunuyor: %1",
        "%1 on/off": "%1 aç/kapat",
        "All connections": "Bütün bağlantılar",
    })
    function t(s) { return turkce && tr[s] ? tr[s] : s }

    // ---------- komutlar ----------
    readonly property string durumKomutu: "tunelux status"
    readonly property string izleKomutu: "timeout 600 sh -c 'ip -o monitor link | { read -r _; pkill -P $$ -x ip; }'"

    function tirnak(s) { return "'" + String(s).replace(/'/g, "'\\''") + "'" }
    function calistir(k) { kabuk.connectSource(k) }
    function durumuAl() { calistir(durumKomutu) }
    function komut(argumanlar) {
        if (mesgul)
            return;
        mesgul = true;
        calistir("tunelux " + argumanlar.map(tirnak).join(" ") + " --notify");
    }
    function tunelux() { calistir("gtk-launch io.github.abdullahnil.Tunelux") }

    P5Support.DataSource {
        id: kabuk
        engine: "executable"
        connectedSources: []
        onNewData: (kaynak, veri) => {
            disconnectSource(kaynak);
            if (kaynak === root.durumKomutu) {
                try {
                    root.durum = JSON.parse(veri["stdout"]);
                    root.basarisiz = false;
                } catch (e) {
                    root.basarisiz = true;
                }
            } else if (kaynak === root.izleKomutu) {
                // bir arayüz geldi ya da gitti: durumu bir kez oku, sonra yeniden bekle
                root.durumuAl();
                root.calistir(root.izleKomutu);
            } else if (kaynak.startsWith("tunelux ")) {
                root.mesgul = false;
                root.durumuAl();
            }
        }
    }

    Component.onCompleted: {
        durumuAl();
        calistir(izleKomutu);
    }
    onExpandedChanged: if (expanded) durumuAl()

    Plasmoid.icon: herhangi ? "network-vpn" : "network-vpn-disconnected"
    toolTipMainText: "Tunelux"
    toolTipSubText: {
        const acik = yuvalar.filter(y => y.acik).map(y => y.ayrinti ? y.ad + " · " + y.ayrinti : y.ad);
        return acik.length ? t("Protected: %1").arg(acik.join(", ")) : t("No VPN is on");
    }
    preferredRepresentation: compactRepresentation

    // ---------- kapsülün bir parçası ----------
    component Parca: Rectangle {
        id: parca
        property string simge: ""
        property string yazi: ""
        property color renk: root.gucRengi
        property bool acik: false
        property string ipucu: ""
        signal tiklandi()

        implicitHeight: Math.max(Kirigami.Units.iconSizes.small + Kirigami.Units.smallSpacing * 2,
                                 Kirigami.Units.gridUnit)
        implicitWidth: (simgeResmi.visible ? simgeResmi.width : etiket.implicitWidth) + Kirigami.Units.largeSpacing * 1.5
        radius: height / 2
        color: acik ? renk : (fare.containsMouse ? Qt.alpha(Kirigami.Theme.textColor, 0.14) : "transparent")
        opacity: root.mesgul ? 0.55 : 1

        Kirigami.Icon {
            id: simgeResmi
            anchors.centerIn: parent
            visible: parca.simge !== ""
            width: Kirigami.Units.iconSizes.small
            height: width
            source: parca.simge ? Qt.resolvedUrl("../icons/" + parca.simge + "-symbolic.svg") : ""
            isMask: true
            color: parca.acik ? "white" : Kirigami.Theme.textColor
        }
        PlasmaComponents3.Label {
            id: etiket
            anchors.centerIn: parent
            visible: parca.simge === ""
            text: parca.yazi
            font.bold: true
            font.pointSize: Kirigami.Theme.smallFont.pointSize
            color: parca.acik ? "white" : Kirigami.Theme.textColor
        }
        MouseArea {
            id: fare
            anchors.fill: parent
            hoverEnabled: true
            onClicked: parca.tiklandi()
        }
        PlasmaComponents3.ToolTip.text: parca.ipucu
        PlasmaComponents3.ToolTip.visible: fare.containsMouse && parca.ipucu !== ""
        PlasmaComponents3.ToolTip.delay: Kirigami.Units.toolTipDelay
    }

    // ---------- panelde: kapsül ----------
    compactRepresentation: Item {
        Layout.minimumWidth: root.gorunum === "tek" ? tekSimge.width : kapsul.implicitWidth
        Layout.preferredWidth: Layout.minimumWidth
        Layout.minimumHeight: kapsul.implicitHeight

        // "tek" görünüm: tek simge, tıklayınca menü
        Kirigami.Icon {
            id: tekSimge
            visible: root.gorunum === "tek"
            anchors.centerIn: parent
            width: Kirigami.Units.iconSizes.smallMedium
            height: width
            source: Qt.resolvedUrl("../icons/" + (root.herhangi ? "tunelux-acik" : "tunelux-kapali") + "-symbolic.svg")
            isMask: true
            color: Kirigami.Theme.textColor
            MouseArea { anchors.fill: parent; onClicked: root.expanded = !root.expanded }
        }

        Rectangle {
            id: kapsul
            visible: root.gorunum !== "tek"
            anchors.centerIn: parent
            implicitWidth: satir.implicitWidth + 4
            implicitHeight: satir.implicitHeight + 4
            radius: height / 2
            color: Qt.alpha(Kirigami.Theme.textColor, 0.08)

            RowLayout {
                id: satir
                anchors.centerIn: parent
                spacing: 2

                Parca {
                    simge: "tunelux-guc"
                    acik: root.herhangi
                    ipucu: root.herhangi ? root.t("Turn every VPN off") : root.t("Turn the last used VPN on")
                    onTiklandi: root.komut([root.herhangi ? "off" : "on"])
                }
                Repeater {
                    model: root.gosterilen
                    delegate: Parca {
                        required property var modelData
                        simge: root.gorunum === "yazi" ? "" : (root.simgeler[modelData.kimlik] || "")
                        yazi: modelData.rozet
                        renk: modelData.renk
                        acik: modelData.acik
                        ipucu: root.t("%1 on/off").arg(modelData.ad)
                        onTiklandi: root.komut(modelData.komut)
                    }
                }
                PlasmaComponents3.ToolButton {
                    icon.name: "pan-down-symbolic"
                    implicitWidth: Kirigami.Units.iconSizes.small + Kirigami.Units.smallSpacing * 2
                    implicitHeight: implicitWidth
                    onClicked: root.expanded = !root.expanded
                    PlasmaComponents3.ToolTip.text: root.t("All connections")
                    PlasmaComponents3.ToolTip.visible: hovered
                }
            }
        }
    }

    // ---------- açılır pencere: her bağlantı için bir anahtar ----------
    // her satır: {etiket, acik, ac: [...], kapat: [...]} — sırası kullanıcının sırası
    function satirlar() {
        if (!durum)
            return [];
        const sonuc = [];
        for (const y of yuvalar) {
            if (y.kimlik === "ws" && durum.windscribe_kurulu) {
                const ws = durum.windscribe;
                let etiket = "Windscribe";
                if (ws && ws.konum)
                    etiket += " — " + ws.konum;
                else if (ws && ws.hata === "not-running")
                    etiket += " (" + t("Windscribe app closed") + ")";
                sonuc.push({etiket: etiket, acik: y.acik, ac: ["windscribe", "on"], kapat: ["windscribe", "off"]});
            } else if (y.kimlik === "wg") {
                for (const b of durum.wireguard)
                    sonuc.push({etiket: "WireGuard — " + b.ad, acik: b.aktif, ac: ["wg", "up", b.ad], kapat: ["wg", "down", b.ad]});
            } else if (y.kimlik === "cf" && y.var) {
                sonuc.push({etiket: "Cloudflare WARP", acik: y.acik, ac: ["warp", "on"], kapat: ["warp", "off"]});
            } else if (y.var && y.komut) {
                // ileride eklenecek yuvalar: tek anahtar, aç/kapat komutuyla
                sonuc.push({etiket: y.ad, acik: y.acik, ac: y.komut, kapat: y.komut});
            }
        }
        return sonuc;
    }

    fullRepresentation: PlasmaExtras.Representation {
        Layout.minimumWidth: Kirigami.Units.gridUnit * 16
        Layout.preferredWidth: Kirigami.Units.gridUnit * 18
        Layout.preferredHeight: icerik.implicitHeight + Kirigami.Units.largeSpacing * 2
        collapseMarginsHint: true

        ColumnLayout {
            id: icerik
            anchors.fill: parent
            anchors.margins: Kirigami.Units.largeSpacing
            spacing: Kirigami.Units.smallSpacing

            PlasmaComponents3.Label {
                visible: !root.durum
                text: root.basarisiz ? root.t("Tunelux is not installed") : root.t("Loading…")
                opacity: 0.7
            }
            PlasmaComponents3.Label {
                visible: !!root.durum && root.satirlar().length === 0
                text: root.t("No VPN connections yet")
                opacity: 0.7
            }
            Repeater {
                model: root.satirlar()
                delegate: RowLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    PlasmaComponents3.Label {
                        Layout.fillWidth: true
                        text: modelData.etiket
                        elide: Text.ElideRight
                    }
                    PlasmaComponents3.Switch {
                        checked: modelData.acik
                        enabled: !root.mesgul
                        onToggled: root.komut(checked ? modelData.ac : modelData.kapat)
                    }
                }
            }

            // Tunelux dışından açık bir VPN
            Kirigami.InlineMessage {
                Layout.fillWidth: true
                visible: !!root.durum && root.durum.disari.length > 0
                type: Kirigami.MessageType.Warning
                text: root.durum && root.durum.disari.length
                    ? root.t("%1 is on outside Tunelux").arg([...new Set(root.durum.disari.map(x => x.ad))].join(", "))
                      + ". " + root.t("Two VPNs at once can mix up traffic")
                    : ""
            }

            Kirigami.Separator { Layout.fillWidth: true }

            PlasmaComponents3.ToolButton {
                Layout.fillWidth: true
                visible: !!root.durum && !!root.durum.guncelleme
                icon.name: "system-software-update"
                text: root.durum && root.durum.guncelleme ? root.t("Update available: Tunelux %1").arg(root.durum.guncelleme) : ""
                onClicked: root.calistir("tunelux update")
            }
            PlasmaComponents3.ToolButton {
                Layout.fillWidth: true
                icon.name: "system-shutdown"
                text: root.t("Turn every VPN off")
                enabled: !root.mesgul
                onClicked: root.komut(["off"])
            }
            PlasmaComponents3.ToolButton {
                Layout.fillWidth: true
                icon.name: "io.github.abdullahnil.Tunelux"
                text: root.t("Open Tunelux")
                onClicked: { root.tunelux(); root.expanded = false }
            }
        }
    }
}
