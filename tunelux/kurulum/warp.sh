#!/bin/sh
# Installs Cloudflare WARP (the cloudflare-warp package) from Cloudflare's own package
# repository, pkg.cloudflareclient.com, and starts its service. As it comes from a
# repository, it is updated with the rest of the system.
#
# Tunelux's "Install…" button runs this with pkexec. It can also be run by hand:
#     sudo sh warp.sh
#
# Exit codes: 0 done, 1 not root, 2 this system is not supported, 3 download failed,
#             4 the package manager failed
set -eu
DEPO_URL="https://pkg.cloudflareclient.com"
ANAHTARLIK=/usr/share/keyrings/cloudflare-warp-archive-keyring.gpg

hata() { echo "$2" >&2; exit "$1"; }
[ "$(id -u)" = 0 ] || hata 1 "Run it as root: sudo sh $0"
command -v curl >/dev/null || hata 2 "curl is needed"

[ -r /etc/os-release ] && . /etc/os-release
KIMLIK=" ${ID:-} ${ID_LIKE:-} "
icinde() { case "$KIMLIK" in *" $1 "*) return 0 ;; esac; return 1; }

if command -v dnf >/dev/null && { icinde fedora || icinde rhel || icinde centos; }; then
    echo "Adding Cloudflare's package repository…"
    curl -fsSL "$DEPO_URL/cloudflare-warp-ascii.repo" -o /etc/yum.repos.d/cloudflare-warp.repo ||
        hata 3 "Couldn't download Cloudflare's repository file"
    echo "Installing cloudflare-warp…"
    dnf install -y cloudflare-warp || hata 4 "The package manager reported an error"
elif command -v apt-get >/dev/null && { icinde debian || icinde ubuntu; }; then
    KOD="${UBUNTU_CODENAME:-${VERSION_CODENAME:-}}"
    case "$KOD" in ""|*[!a-z]*) hata 2 "Unknown Debian/Ubuntu release" ;; esac
    command -v gpg >/dev/null || hata 2 "gpg is needed"
    echo "Adding Cloudflare's package repository…"
    curl -fsSL "$DEPO_URL/pubkey.gpg" | gpg --yes --dearmor --output "$ANAHTARLIK" ||
        hata 3 "Couldn't download Cloudflare's signing key"
    echo "deb [signed-by=$ANAHTARLIK] $DEPO_URL/ $KOD main" > /etc/apt/sources.list.d/cloudflare-client.list
    apt-get update || hata 3 "apt-get update failed"
    echo "Installing cloudflare-warp…"
    DEBIAN_FRONTEND=noninteractive apt-get install -y cloudflare-warp || hata 4 "The package manager reported an error"
elif command -v pacman >/dev/null && icinde arch; then
    hata 2 "Cloudflare has no Arch package; install cloudflare-warp-bin from the AUR"
else
    hata 2 "This system is not supported (Fedora/RHEL or Debian/Ubuntu)"
fi
systemctl enable --now warp-svc.service
echo "Cloudflare WARP is installed."
