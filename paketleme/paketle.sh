#!/bin/bash
# Builds the .rpm and .deb packages into dist/.
#   ./paketleme/paketle.sh
# Needs: rpmbuild (Fedora: rpm-build), dpkg-deb (Fedora: dpkg)
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."

SURUM="$(python3 -c 'import sys; sys.path.insert(0, "."); from tunelux import ortak; print(ortak.SURUM)')"
KIMLIK="io.github.abdullahnil.Tunelux"
DIST="$PWD/dist"
IS="$(mktemp -d)"
trap 'rm -rf "$IS"' EXIT
mkdir -p "$DIST"

python3 paketleme/ceviri-kontrol.py

# ---------- shared file tree ----------
K="$IS/kok"
install -d "$K/usr/bin" "$K/usr/share/tunelux" "$K/usr/share/applications" "$K/usr/libexec/tunelux" \
           "$K/usr/share/icons/hicolor/scalable/apps" "$K/usr/share/icons/hicolor/symbolic/apps" \
           "$K/etc/xdg/autostart" "$K/usr/lib/systemd/system" \
           "$K/usr/share/doc/tunelux" "$K/usr/share/licenses/tunelux"
cp -r tunelux "$K/usr/share/tunelux/"
find "$K" -name __pycache__ -prune -exec rm -rf {} +
sed "s|@PYDIR@|/usr/share/tunelux|" veri/tunelux.sh > "$K/usr/bin/tunelux"
chmod 755 "$K/usr/bin/tunelux"
install -m 755 veri/tunelux-tailscale-uyum "$K/usr/libexec/tunelux/"
install -m 644 veri/tunelux.desktop "$K/usr/share/applications/$KIMLIK.desktop"
install -m 644 "veri/$KIMLIK.svg" "$K/usr/share/icons/hicolor/scalable/apps/"
install -m 644 veri/$KIMLIK-symbolic.svg veri/$KIMLIK-bagli-symbolic.svg "$K/usr/share/icons/hicolor/symbolic/apps/"
install -m 644 veri/tunelux-tray.desktop "$K/etc/xdg/autostart/$KIMLIK.tray.desktop"
install -d "$K/usr/share/gnome-shell/extensions"
cp -r "eklenti/tunelux@abdullahnil.github.io" "$K/usr/share/gnome-shell/extensions/"
sed "s|@LIBEXECDIR@|/usr/libexec/tunelux|g" systemd/tunelux-tailscale-uyum.service \
    > "$K/usr/lib/systemd/system/tunelux-tailscale-uyum.service"
install -m 644 README.md README.tr.md "$K/usr/share/doc/tunelux/"
install -m 644 LICENSE "$K/usr/share/licenses/tunelux/"
find "$K" -type d -exec chmod 755 {} +
find "$K/usr/share" "$K/usr/lib" "$K/etc" -type f -exec chmod 644 {} +

# ---------- .rpm ----------
if command -v rpmbuild >/dev/null; then
    rpmbuild -bb paketleme/tunelux.spec --quiet \
        --define "_topdir $IS/rpm" --define "surum $SURUM" --define "kaynak $K" \
        --define "dist %{nil}" --define "_rpmdir $DIST" --define "_build_name_fmt %%{NAME}-%%{VERSION}-%%{RELEASE}.%%{ARCH}.rpm"
    echo "RPM: $DIST/tunelux-$SURUM-1.noarch.rpm"
else
    echo "rpmbuild not found, skipping .rpm (Fedora: sudo dnf install rpm-build)"
fi

# ---------- .deb ----------
if command -v dpkg-deb >/dev/null; then
    D="$IS/deb"
    cp -a "$K" "$D"
    rm -rf "$D/usr/share/licenses"
    install -m 644 LICENSE "$D/usr/share/doc/tunelux/copyright"
    install -d "$D/DEBIAN"
    sed "s|@SURUM@|$SURUM|" paketleme/control > "$D/DEBIAN/control"
    echo "Installed-Size: $(du -sk "$D/usr" | cut -f1)" >> "$D/DEBIAN/control"
    install -m 755 paketleme/postinst paketleme/prerm "$D/DEBIAN/"
    dpkg-deb --root-owner-group -Zxz --build "$D" "$DIST/tunelux_${SURUM}_all.deb" >/dev/null
    echo "DEB: $DIST/tunelux_${SURUM}_all.deb"
else
    echo "dpkg-deb not found, skipping .deb (Fedora: sudo dnf install dpkg)"
fi
