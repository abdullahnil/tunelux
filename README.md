<p align="center">
  <img src="veri/io.github.abdullahnil.Tunelux.svg" width="112" alt="Tunelux logo">
</p>

<h1 align="center">Tunelux</h1>

<p align="center">
  One switchboard for your VPNs on Linux: turn <b>Windscribe</b> and <b>Cloudflare WARP</b> on and off,
  run <b>WireGuard</b> connections with the DNS you choose, and keep <b>Tailscale</b> working while a VPN is on.
</p>

<p align="center"><b>English</b> · <a href="README.tr.md">Türkçe</a> · <a href="https://tunelux.abdullahnil.com/">Website</a></p>

<p align="center">
  <img src="docs/screenshots/window-dns.png" width="380" alt="Tunelux window: Windscribe, WireGuard connections with DNS choice, Tailscale">
  &nbsp;
  <img src="docs/screenshots/top-bar-menu.png" width="363" alt="Top bar pill and its right-click menu">
</p>

---

## What it does

| | |
|---|---|
| **Windscribe** | Turns the official Windscribe app's VPN on and off and picks the location. Not installed yet? *Install…* downloads the official app from Windscribe's own GitHub releases, checks its SHA-256 and installs it with your package manager. Tunelux does not replace the app: it drives it through `windscribe-cli`, which ships with it, so Windscribe's firewall, ROBERT and settings keep working. |
| **Cloudflare WARP** | Cloudflare's free VPN (1.1.1.1 with WARP) through its official client, and all of it from the window: Tunelux installs the client from Cloudflare's own package repository (Fedora/RHEL, Debian/Ubuntu), you accept Cloudflare's terms in a dialog and the computer is registered. Then an on/off switch and the settings: all traffic (with WARP's DNS, or with your own DNS such as NextDNS), encrypted DNS only (1.1.1.1) or a local SOCKS5 proxy; 1.1.1.1 for Families (block malware, or malware and adult content); the tunnel protocol (MASQUE or WireGuard); a WARP+ license key. |
| **WireGuard** | Imports `.conf` files (your own server, Windscribe/Mullvad/Proton config generators, AmneziaVPN's WireGuard export) into NetworkManager. Each connection gets an on/off switch and a DNS choice. |
| **DNS** | From the connection file, Cloudflare, Quad9, Google, AdGuard, Mullvad, NextDNS (with your profile ID) or your own servers, optionally encrypted with DNS over TLS. The `DNS =` line of the saved `.conf` file is rewritten to match, so an exported file always reflects what is in use. |
| **Tailscale** | A small system service keeps your Tailscale devices reachable while another VPN sends all traffic into its tunnel. Only Tailscale's own addresses are affected; everything else still goes through the VPN. |
| **Top bar indicator** | On GNOME a small extension puts a pill in the top bar next to your other extensions: **[ ⏻ ][ WS ][ WG ][ CF ]**. Left click WS, WG or CF to turn Windscribe, WireGuard (the last connection used) or Cloudflare WARP on and off; the power button turns everything off, or the last used VPN on when everything is off. While on, the power button is green, WS purple, WG burgundy and CF orange. The parts follow the order of the main page, where you drag the rows by their ≡ handle (or press Alt+↑ / Alt+↓) to reorder them; Preferences → *VPNs in the top bar* shows only the first one, two … of them. Right click opens a menu with a switch for every connection. Simple icons by default, or the text *WS* / *WG* / *CF*, or a single tunnel icon that opens the menu on click and takes the least space (Preferences → Top bar look). It can sit on the left, in the center or on the right of the top bar (Preferences → Top bar position). Other desktops get a tray icon instead. |
| **Updates** | Once a day Tunelux checks GitHub for a new version and shows a notification with an *Update* button; it downloads the new .rpm, .deb or Arch package, checks its SHA-256 and installs it with your package manager. You can turn this off in Preferences. |
| **Server name check** | Before a WireGuard connection is turned on, Tunelux checks that its server name resolves. If your DNS blocks it (answers `0.0.0.0`, as some NextDNS lists do for VPN domains), it tells you instead of "connecting" to nowhere. |
| **Warning** | If a VPN is on that Tunelux does not manage (Mullvad, Proton VPN, NordVPN, OpenVPN …), Tunelux says so: two VPNs at the same time can mix up your traffic. |
| **Dash shortcuts** | Right-click Tunelux in the dash or taskbar: *Windscribe on/off*, *WireGuard on/off* (the last connection used), *Cloudflare WARP on/off* and *Turn every VPN off*, each with a notification. |

By default only one VPN is on at a time: turning one on turns the others off, because two
tunnels that both want all traffic fight over the routes. This can be changed in Preferences.

## Install

### Fedora / RHEL (.rpm)

```sh
sudo dnf install ./tunelux-*.noarch.rpm
```

### Debian / Ubuntu (.deb)

```sh
sudo apt install ./tunelux_*_all.deb
```

### Arch Linux / Manjaro / EndeavourOS

Install the package from the release:

```sh
sudo pacman -U ./tunelux-*-any.pkg.tar.zst
```

or build it yourself with the PKGBUILD:

```sh
git clone https://github.com/abdullahnil/tunelux
cd tunelux/paketleme/arch
makepkg -si
```

All packages are built from the release files; download them from the
[Releases](https://github.com/abdullahnil/tunelux/releases) page and run the command in the
folder you downloaded to.

The package enables `tunelux-tailscale-uyum.service`. It does nothing until Tailscale is running.

On GNOME, turn on the top bar indicator after installing (log out and back in once first, so
GNOME Shell sees the new extension):

```sh
gnome-extensions enable tunelux@abdullahnil.github.io
```

Without the extension Tunelux shows a tray icon instead, which on GNOME needs the
*AppIndicator and KStatusNotifierItem Support* extension (Fedora: `gnome-shell-extension-appindicator`).

### From source

```sh
git clone https://github.com/abdullahnil/tunelux
cd tunelux
PYTHONPATH=. python3 -P -m tunelux
```

Running from source does not install the Tailscale service; build the packages with
`./paketleme/paketle.sh` for that.

### Tests

```sh
python3 -m unittest discover -s testler
```

They don't touch your settings, VPNs or network: the clients Tunelux drives are stand-ins, the window
opens on an invisible screen, and the helper service's rules are tried with real packets between two
virtual computers in networks of their own. What your system can't run is skipped (the network tests
need `nftables` and `iproute2`, the window tests `mutter`). GitHub runs them on every push and before
every release; a release with a failing test isn't published.

### Releasing

Bump `SURUM` in `tunelux/ortak.py` (and `version-name` in the extension's `metadata.json`), add
an entry to `paketleme/tunelux.spec`'s changelog and, if you like, release notes in
`paketleme/notlar/<version>.md`, then push a tag:

```sh
git tag -a v1.2.3 -m "Tunelux 1.2.3" && git push origin v1.2.3
```

GitHub Actions (`.github/workflows/surum.yml`) builds the .rpm, .deb and Arch packages, publishes
the release with a `SHA256SUMS` file (Tunelux checks its own updates against it; keep the file and
package names) and writes the source tarball's checksum into the PKGBUILD. *Actions → Release → Run
workflow* is a dry run that only builds the packages.

## Screenshots

| | |
|---|---|
| ![Main window](docs/screenshots/window.png) | ![Warning when another VPN is on](docs/screenshots/window-warning.png) |
| The main window | A VPN turned on outside Tunelux is flagged |
| ![Cloudflare WARP and its settings](docs/screenshots/window-warp.png) | ![A WireGuard connection with its DNS choice](docs/screenshots/window-dns.png) |
| Cloudflare WARP and its settings | A WireGuard connection with its DNS choice |

**Top bar looks** (Preferences → Top bar look): simple icons or text; a third look is a single tunnel icon that opens the menu

<img src="docs/screenshots/top-bar-looks.png" width="400" alt="The top bar pill with simple icons and with text">

The window screenshots use sample data (documentation IP ranges, example connection names).

## Requirements

- GTK 4 and libadwaita 1.5 or newer, Python 3.10+ with PyGObject
- NetworkManager (WireGuard support is built in, no `wireguard-tools` needed)
- systemd-resolved for per-connection DNS (default on Fedora and Ubuntu)
- For Windscribe: the official [Windscribe app](https://windscribe.com/download), logged in and running
  (Tunelux can install it: Fedora/RHEL, openSUSE, Debian/Ubuntu, Arch)
- For Cloudflare WARP: nothing beforehand; Tunelux installs Cloudflare's `cloudflare-warp` package
  (on Arch, install `cloudflare-warp-bin` from the AUR)
- For Tailscale: [Tailscale](https://tailscale.com/download)

## How it works

### Windscribe

The Windscribe app comes with `windscribe-cli`, a command line tool that talks to the running app.
Tunelux uses `status`, `connect -n [location]`, `disconnect` and `locations`. Nothing is sent to
Windscribe's servers by Tunelux and your password is never needed.

`windscribe-cli` starts the Windscribe app whenever it is asked something while the app is closed.
So Tunelux does not check Windscribe in the background: it asks only when the app is already
running (seen in the process list), and only when the Tunelux window opens or comes to the front,
or right after you use a switch. Closing the Windscribe app keeps it closed; turning Windscribe on
from Tunelux starts it again. The location list is kept in a cache for when the app is closed.

### Cloudflare WARP

WARP works the same way as Windscribe: Cloudflare's official client (the `warp-svc` service and
`warp-cli`) does the VPN work and Tunelux drives it with `warp-cli`. Asking for the status is a
local call to the service, so it costs nothing and starts nothing.

- **Install** (when `warp-cli` is missing): after you confirm, Tunelux adds Cloudflare's package
  repository (`pkg.cloudflareclient.com`), installs `cloudflare-warp` with dnf or apt, and starts
  `warp-svc`; you are asked for your password once. As it comes from a repository, it is updated
  with the rest of your system.
- **Set up**: a dialog links to Cloudflare's Terms of Service and Privacy Policy. Only when you press
  *Accept and register* does Tunelux record that for `warp-cli` (in `~/.local/share/warp/`, where its
  own question in a terminal does) and run `warp-cli registration new`; it never accepts the terms on
  its own.
- **Settings** (`warp-cli mode`, `dns families`, `tunnel protocol`, `registration license`) are kept
  in Tunelux's settings and applied to the service when you change them.
- The two *All traffic* modes differ only in DNS: *WARP's DNS (1.1.1.1)* or *your own DNS*.
  *All traffic, your own DNS* sends everything through WARP but leaves DNS to your system. If
  systemd-resolved forces DNS over TLS for the whole system (a common NextDNS setup), *All traffic,
  WARP's DNS* can't connect by itself ("DNS Lookup Failed": WARP points DNS at its local proxy, which
  doesn't speak TLS), so Tunelux picks this mode by default there. The mode chosen in Tunelux is
  applied every time WARP is turned on.
- To use *All traffic, WARP's DNS (1.1.1.1)* there anyway, just choose it: Tunelux explains what
  changes and asks for your permission (your password, once). The helper service then turns DNS
  over TLS off for the `CloudflareWARP` interface only, and only while it exists; your system-wide
  setting (NextDNS) is not changed, and WARP still sends the queries to Cloudflare encrypted. The
  permission is the file `/etc/tunelux/warp-dns`; it has no effect in the other modes.
- Only the *All traffic* modes are full-tunnel VPNs, so only they turn the other VPNs off (with
  *One VPN at a time*). *Encrypted DNS only* and the *SOCKS5 proxy* (`127.0.0.1:40000`) leave the
  routes alone.
- The `cloudflare-warp` package also adds Cloudflare's own tray app (*Cloudflare One Client*). WARP
  doesn't need it (the connection is made by `warp-svc`); the *Cloudflare One Client* switch in the
  WARP settings stops it and keeps it from starting at login, for your user only.

### Install scripts

The *Install…* buttons run two small scripts as root (with `pkexec`); they live in
`tunelux/kurulum/` and also work on their own, for example on a machine without Tunelux:

```sh
sudo sh tunelux/kurulum/windscribe.sh   # official Windscribe app, from github.com/Windscribe/Desktop-App
sudo sh tunelux/kurulum/warp.sh         # Cloudflare WARP, from Cloudflare's package repository
```

`windscribe.sh` picks the package for your system (Fedora/RHEL and openSUSE `.rpm`, Debian/Ubuntu
`.deb`, Arch `.pkg.tar.zst`; x86_64 and arm64) from the latest release and installs it only if
it matches the SHA-256 GitHub lists for it. `warp.sh` adds `pkg.cloudflareclient.com` (dnf or apt,
with Cloudflare's signing key) so WARP is updated with your system.

### Local network (printer, NAS, TV)

Two things can cut off the printer, NAS or TV on the network you are on while a VPN is on:
its traffic going into a tunnel (a WireGuard connection that routes the same addresses, a
Tailscale subnet route, a WARP split tunnel without the private ranges) or a VPN's firewall
(Windscribe's kill switch, WARP's firewall).

A line under the status says whether the local network is reachable, and if not, which VPN
cuts it off. It checks where the traffic to the local network goes (`ip route get`) and the
firewalls; nothing is sent to the devices.

**Local network while a VPN is on** has three choices for every VPN: *Leave it to the VPN* (the
default: Tunelux doesn't interfere), *Block* (for untrusted Wi-Fi: while a VPN is on, a table of
Tunelux's own drops traffic to and from the local network, IPv4 and IPv6, whatever addresses it
uses, except DHCP and IPv6 neighbour discovery; a DNS server on that network, such as the router,
is blocked too) and *Always allow* (or *Allow* next to the warning), which has the helper service:

- add a route to each local network through its own Ethernet/Wi-Fi card, in a table of its own
  (7731), with a rule in front of every VPN's rules. The addresses devices use to find each other
  (224.0.0.x, 239.255.255.250 and 255.255.255.255) go the same way, so LocalSend sees your other
  devices; if it was already open when you chose *Always allow* or turned the VPN on, restart it;
- add allow rules to Windscribe's and WARP's firewalls for those networks and addresses, on those
  interfaces only. Incoming, only replies to connections your computer started and mDNS (so printers
  are found) are let in, so those firewalls keep others on the same network (a café's Wi-Fi) from
  opening connections to it.

Programs that other devices connect to, such as LocalSend, KDE Connect or Syncthing, need one more
thing with Windscribe or WARP: tick *Let devices on this network connect to this computer* under
*Always allow* (off by default). Those two firewalls then let in everything from the local network,
and your system's own firewall (firewalld, ufw) decides, as it does without a VPN. WireGuard
connections have no such firewall, so *Always allow* is enough there. Do this on every computer that
has a VPN on.

*Always allow* only lets in networks entirely inside 10.0.0.0/8, 172.16.0.0/12 or 192.168.0.0/16,
so a network handing out an odd, wide subnet can't take public addresses out of the VPN. On
networks you don't trust, choose *Block* instead.

Everything else still goes through the VPN. If a remote network uses the same addresses (two
192.168.1.x networks, common with home routers), the local one wins. To reach the printer at
home from elsewhere, use your own WireGuard server at home or a Tailscale subnet router.

### WireGuard and DNS

Imported connections are NetworkManager connections, so they also appear in GNOME Settings and
can be turned on and off without root. Tunelux keeps a copy of each `.conf` file in
`~/.config/tunelux/wireguard/` (readable only by you, since it holds the private key).

When you choose a DNS, Tunelux:

1. sets the servers on the connection in NetworkManager, with `~.` as the routing domain and a
   negative DNS priority, so while the tunnel is on every lookup goes to these servers and
   nothing leaks to your normal network's DNS;
2. turns DNS over TLS on (`address#server-name`) when the provider supports it, or off for plain
   servers such as your own VPN server's DNS;
3. rewrites the `DNS =` line of the saved `.conf` file.

`PostUp`/`PreDown` lines in a `.conf` file are ignored: NetworkManager does not run them.
Tunelux tells you when a file had them.

> **Why DNS over TLS is switched off for plain servers:** if your system forces DNS over TLS
> everywhere (`DNSOverTLS=yes` in `resolved.conf`, common with NextDNS), a VPN whose DNS
> server only speaks plain DNS cannot resolve anything and drops after a few seconds. Tunelux
> sets the right mode on each connection so this does not happen.

### Top bar indicator and performance

The GNOME extension has no timers. Its icon follows NetworkManager's own signals (a tunnel
appears or disappears), and it runs `tunelux status` only when you open its menu. Extensions that
start a process every few seconds can make games stutter; this one does not.

The icons in the pill are simple generic symbols (wind, shield), not the Windscribe or WireGuard
logos, which are trademarks of their owners.

### KDE Plasma and other desktops

On **KDE Plasma 6** the package also installs a panel widget: right-click the panel → *Add
Widgets…* → **Tunelux**. It is the same pill as on GNOME, **[ ⏻ ][ WS ][ WG ][ CF ]** in your
order, colours and look, with a popup (▾) that has a switch for every connection. Once the widget
is on a panel, Tunelux's tray icon steps aside.

Like the GNOME extension, the widget runs nothing on a timer: a tiny `ip monitor link` sleeps
until the kernel reports a network interface change, and only then (or when the popup opens, or
after a click) does it run `tunelux status` once. Everything it shows comes from that command,
which lists the VPN slots in your order (`yuvalar`), so new VPNs need no widget changes.

On other desktops the window and the tray icon (StatusNotifierItem) work as they are.

### Other VPN apps

Tunelux leaves other VPN apps alone: their tunnels are never turned off by the "one VPN at a time"
setting. It only reads `/sys/class/net` to notice them and shows a warning in the window and in the
top bar menu when one is on.

### Tailscale next to another VPN

Tailscale devices use addresses in `100.64.0.0/10`. Full-tunnel VPNs add routing rules that
send all traffic into their tunnel, ahead of Tailscale's, and Windscribe's firewall blocks every
interface except its own. The `tunelux-tailscale-uyum` service:

- keeps a routing rule *to Tailscale's per-device routes (table 52)* in front of the other VPN's
  rules, and moves it back to the front when a VPN adds its own;
- adds an allow rule for the `tailscale0` interface (and Tailscale's DNS, `100.100.100.100`) to
  Windscribe's firewall and to Cloudflare WARP's (`inet cloudflare-warp`), again whenever they are
  rewritten.

Table 52 only contains routes to your actual Tailscale devices, so nothing else bypasses the VPN.

The same helper also does WARP's DNS and *Local network while a VPN is on*; each setting has its own
file in `/etc/tunelux` (`tailscale-kapali`, `warp-dns`, `yerel`, `yerel-gelen`, `yerel-engel`), so
turning Tailscale compatibility off only removes the Tailscale rules. It runs nothing on a timer: it sleeps until a firewall rule, a
network interface, a route or a routing rule changes (`nft monitor`, `ip monitor`), or until
Tunelux changes a setting, and checks once every 2 minutes at most otherwise. Stop it with
`sudo systemctl disable --now tunelux-tailscale-uyum`; its rules are removed when it stops.

> Keep your own WireGuard server's address range outside `100.64.0.0/10` (use `10.x.x.x` or
> `192.168.x.x`), or it will overlap with Tailscale.

## Command line

```
tunelux                          Open the app
tunelux status [--no-windscribe] Print the VPN status as JSON
tunelux windscribe on [LOCATION] Connect Windscribe (city, nickname, country code or "best")
tunelux windscribe off           Disconnect Windscribe
tunelux windscribe toggle        Connect if off, disconnect if on
tunelux warp on|off|toggle       Turn Cloudflare WARP on / off / the other way
tunelux wg up NAME               Turn a WireGuard connection on
tunelux wg down NAME             Turn a WireGuard connection off
tunelux wg toggle [NAME]         Turn a connection on/off (default: the last one used)
tunelux wg import FILE.conf      Add a WireGuard connection
tunelux on                       Turn the last used VPN on
tunelux off                      Turn every VPN off
tunelux tray                     Show the top bar icon
tunelux quit                     Close the window and the tray icon (VPNs stay as they are)
tunelux update                   Check for a new version and offer to install it
```

Add `--notify` to show the result as a desktop notification (the dash shortcuts do this).

## Files

| Path | What |
|---|---|
| `~/.config/tunelux/ayar.json` | Settings and the DNS choice of each connection |
| `~/.config/tunelux/wireguard/*.conf` | Copies of imported connections (mode 600) |
| `/usr/libexec/tunelux/tunelux-tailscale-uyum` | The Tailscale compatibility script |

## Not (yet) supported

- AmneziaWG connections with obfuscation parameters (`Jc`, `S1`, `H1` …): NetworkManager cannot
  run them. Plain WireGuard exports from AmneziaVPN work.
- Windscribe's own WireGuard servers through `.conf` files work like any other WireGuard
  connection, but the location list in Tunelux only drives the Windscribe app.

## License

MIT, see [LICENSE](LICENSE).
