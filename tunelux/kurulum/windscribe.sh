#!/bin/sh
# Installs the official Windscribe desktop app from Windscribe's own GitHub releases
# (github.com/Windscribe/Desktop-App), checks the download against the SHA-256 that GitHub
# lists for it, and installs it with the system's package manager.
#
# Tunelux's "Install…" button runs this with pkexec. It can also be run by hand:
#     sudo sh windscribe.sh
#
# Exit codes: 0 done, 1 not root, 2 this system is not supported, 3 download or check failed,
#             4 the package manager failed
set -eu
DEPO="Windscribe/Desktop-App"

hata() { echo "$2" >&2; exit "$1"; }
[ "$(id -u)" = 0 ] || hata 1 "Run it as root: sudo sh $0"
command -v curl >/dev/null || hata 2 "curl is needed"
command -v python3 >/dev/null || hata 2 "python3 is needed"
command -v sha256sum >/dev/null || hata 2 "sha256sum is needed"

[ -r /etc/os-release ] && . /etc/os-release
KIMLIK=" ${ID:-} ${ID_LIKE:-} "
icinde() { case "$KIMLIK" in *" $1 "*) return 0 ;; esac; return 1; }

case "$(uname -m)" in
    x86_64) MIMARI=amd64 ;;
    aarch64|arm64) MIMARI=arm64 ;;
    *) hata 2 "Windscribe has no Linux package for $(uname -m)" ;;
esac

if command -v dnf >/dev/null && { icinde fedora || icinde rhel || icinde centos; }; then
    SON="${MIMARI}_fedora.rpm"; TUR=dnf
elif command -v zypper >/dev/null && { icinde suse || icinde opensuse; }; then
    SON="${MIMARI}_opensuse.rpm"; TUR=zypper
elif command -v apt-get >/dev/null && { icinde debian || icinde ubuntu; }; then
    SON="${MIMARI}.deb"; TUR=apt
elif command -v pacman >/dev/null && icinde arch; then
    SON="${MIMARI}.pkg.tar.zst"; TUR=pacman
else
    hata 2 "This system is not supported (Fedora/RHEL, openSUSE, Debian/Ubuntu or Arch)"
fi

IS=$(mktemp -d)
trap 'rm -rf "$IS"' EXIT
chmod 755 "$IS"

echo "Looking up the latest Windscribe release…"
curl -fsSL --retry 2 -H "Accept: application/vnd.github+json" \
    "https://api.github.com/repos/$DEPO/releases/latest" -o "$IS/surum.json" ||
    hata 3 "Couldn't reach GitHub"

# "ad url sha256" for the GUI app package (not windscribe-cli, the headless edition)
SATIR=$(python3 -I - "$IS/surum.json" "$SON" <<'PY'
import json, re, sys
veri = json.load(open(sys.argv[1]))
for a in veri.get("assets", []):
    if re.fullmatch(r"windscribe_[0-9][0-9.]*_" + re.escape(sys.argv[2]), a["name"]):
        ozet = (a.get("digest") or "").removeprefix("sha256:")
        if re.fullmatch(r"[0-9a-f]{64}", ozet) and a["browser_download_url"].startswith("https://github.com/"):
            print(a["name"], a["browser_download_url"], ozet)
            break
PY
) || true
[ -n "$SATIR" ] || hata 2 "The latest Windscribe release has no package for this system ($SON)"
set -f   # the fields are checked above; split them without globbing
# shellcheck disable=SC2086
set -- $SATIR
set +f
AD=$1 ADRES=$2 OZET=$3

echo "Downloading $AD…"
curl -fL --retry 2 --progress-bar "$ADRES" -o "$IS/$AD" || hata 3 "The download failed"
echo "$OZET  $IS/$AD" | sha256sum -c --status || hata 3 "The download doesn't match its SHA-256; nothing was installed"
chmod 644 "$IS/$AD"

echo "Installing…"
case $TUR in
    dnf) dnf install -y "$IS/$AD" ;;
    zypper) zypper --non-interactive install --allow-unsigned-rpm "$IS/$AD" ;;
    apt) DEBIAN_FRONTEND=noninteractive apt-get install -y "$IS/$AD" ;;
    pacman) pacman -U --noconfirm "$IS/$AD" ;;
esac || hata 4 "The package manager reported an error"
echo "Windscribe is installed. Open it once and log in."
