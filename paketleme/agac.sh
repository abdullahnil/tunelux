#!/bin/bash
# Installs Tunelux into a file tree, the same way for every package format.
#   ./paketleme/agac.sh HEDEF [LIBEXECDIR]
# HEDEF: the root of the tree (a package build root such as $pkgdir)
# LIBEXECDIR: where the Tailscale helper goes (default /usr/libexec/tunelux;
#             Arch uses /usr/lib/tunelux)
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
K="$1"
LIBEXEC="${2:-/usr/libexec/tunelux}"
KIMLIK="io.github.abdullahnil.Tunelux"

install -d "$K/usr/bin" "$K/usr/share/tunelux" "$K/usr/share/applications" "$K$LIBEXEC" \
           "$K/usr/share/icons/hicolor/scalable/apps" "$K/usr/share/icons/hicolor/symbolic/apps" \
           "$K/etc/xdg/autostart" "$K/usr/lib/systemd/system" "$K/usr/lib/systemd/user" \
           "$K/usr/share/gnome-shell/extensions" "$K/usr/share/plasma/plasmoids" \
           "$K/usr/share/doc/tunelux" "$K/usr/share/licenses/tunelux"
cp -r tunelux "$K/usr/share/tunelux/"
find "$K/usr/share/tunelux" -name __pycache__ -prune -exec rm -rf {} +
sed "s|@PYDIR@|/usr/share/tunelux|" veri/tunelux.sh > "$K/usr/bin/tunelux"
install -m 755 veri/tunelux-tailscale-uyum "$K$LIBEXEC/"
install -m 644 veri/tunelux.desktop "$K/usr/share/applications/$KIMLIK.desktop"
install -m 644 "veri/$KIMLIK.svg" "$K/usr/share/icons/hicolor/scalable/apps/"
install -m 644 "veri/$KIMLIK-symbolic.svg" "veri/$KIMLIK-bagli-symbolic.svg" "$K/usr/share/icons/hicolor/symbolic/apps/"
install -m 644 veri/tunelux-tray.desktop "$K/etc/xdg/autostart/$KIMLIK.tray.desktop"
cp -r "eklenti/tunelux@abdullahnil.github.io" "$K/usr/share/gnome-shell/extensions/"
cp -r "plasmoid/io.github.abdullahnil.tunelux" "$K/usr/share/plasma/plasmoids/"
sed "s|@LIBEXECDIR@|$LIBEXEC|g" systemd/tunelux-tailscale-uyum.service \
    > "$K/usr/lib/systemd/system/tunelux-tailscale-uyum.service"
for birim in tunelux-guncelleme.service tunelux-guncelleme.timer; do
    sed "s|@BINDIR@|/usr/bin|g" "systemd/$birim" > "$K/usr/lib/systemd/user/$birim"
done
chmod 644 "$K"/usr/lib/systemd/user/tunelux-guncelleme.*
install -m 644 README.md README.tr.md "$K/usr/share/doc/tunelux/"
install -m 644 LICENSE "$K/usr/share/licenses/tunelux/"
find "$K/usr/share/tunelux" "$K/usr/share/gnome-shell" "$K/usr/share/plasma" -type d -exec chmod 755 {} +
find "$K/usr/share/tunelux" "$K/usr/share/gnome-shell" "$K/usr/share/plasma" -type f -exec chmod 644 {} +
chmod 755 "$K/usr/bin/tunelux"
