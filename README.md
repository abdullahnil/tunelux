<p align="center">
  <img src="veri/io.github.abdullahnil.Tunelux.svg" width="112" alt="Tunelux logo">
</p>

<h1 align="center">Tunelux</h1>

<p align="center">
  One switchboard for your VPNs on Linux: turn <b>Windscribe</b> on and off, run <b>WireGuard</b>
  connections with the DNS you choose, and keep <b>Tailscale</b> working while a VPN is on.
</p>

<p align="center"><b>English</b> · <a href="README.tr.md">Türkçe</a> · <a href="https://abdullahnil.github.io/tunelux/">Website</a></p>

<p align="center">
  <img src="docs/screenshots/window-dns.png" width="380" alt="Tunelux window: Windscribe, WireGuard connections with DNS choice, Tailscale">
  &nbsp;
  <img src="docs/screenshots/top-bar-menu.png" width="420" alt="Top bar pill and its right-click menu">
</p>

---

## What it does

| | |
|---|---|
| **Windscribe** | Turns the official Windscribe app's VPN on and off and picks the location. Tunelux does not replace the app: it drives it through `windscribe-cli`, which ships with it, so Windscribe's firewall, ROBERT and settings keep working. |
| **WireGuard** | Imports `.conf` files (your own server, Windscribe/Mullvad/Proton config generators, AmneziaVPN's WireGuard export) into NetworkManager. Each connection gets an on/off switch and a DNS choice. |
| **DNS** | From the connection file, Cloudflare, Quad9, Google, AdGuard, Mullvad, NextDNS (with your profile ID) or your own servers, optionally encrypted with DNS over TLS. The `DNS =` line of the saved `.conf` file is rewritten to match, so an exported file always reflects what is in use. |
| **Tailscale** | A small system service keeps your Tailscale devices reachable while another VPN sends all traffic into its tunnel. Only Tailscale's own addresses are affected; everything else still goes through the VPN. |
| **Top bar indicator** | On GNOME a small extension puts a pill in the top bar next to your other extensions: **[ WS ][ ⏻ ][ WG ]**. Left click WS or WG to turn Windscribe or WireGuard (the last connection used) on and off; the power button turns everything off, or the last used VPN on when everything is off. The VPN that is on is highlighted. Right click opens a menu with a switch for every connection. Simple icons by default, or the text *WS* / *WG*, or a single tunnel icon that opens the menu on click and takes the least space (Preferences → Top bar look). It can sit on the left, in the center or on the right of the top bar (Preferences → Top bar position). Other desktops get a tray icon instead. |
| **Updates** | Once a day Tunelux checks GitHub for a new version and shows a notification with an *Update* button; it installs the new .rpm, .deb or Arch package with your package manager. You can turn this off in Preferences. |
| **Server name check** | Before a WireGuard connection is turned on, Tunelux checks that its server name resolves. If your DNS blocks it (answers `0.0.0.0`, as some NextDNS lists do for VPN domains), it tells you instead of "connecting" to nowhere. |
| **Warning** | If a VPN is on that Tunelux does not manage (Mullvad, Proton VPN, NordVPN, OpenVPN …), Tunelux says so: two VPNs at the same time can mix up your traffic. |
| **Dash shortcuts** | Right-click Tunelux in the dash or taskbar: *Windscribe on/off*, *WireGuard on/off* (the last connection used) and *Turn every VPN off*, each with a notification. |

By default only one VPN is on at a time: turning one on turns the others off, because two
tunnels that both want all traffic fight over the routes. This can be changed in Preferences.

## Install

### Fedora / RHEL (.rpm)

```sh
sudo dnf install ./tunelux-0.6.1-1.noarch.rpm
```

### Debian / Ubuntu (.deb)

```sh
sudo apt install ./tunelux_0.6.1_all.deb
```

### Arch Linux / Manjaro / EndeavourOS

Install the package from the release:

```sh
sudo pacman -U ./tunelux-0.6.1-1-any.pkg.tar.zst
```

or build it yourself with the PKGBUILD:

```sh
git clone https://github.com/abdullahnil/tunelux
cd tunelux/paketleme/arch
makepkg -si
```

All packages are built from the release files; download them from the
[Releases](https://github.com/abdullahnil/tunelux/releases) page.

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

## Screenshots

| | |
|---|---|
| ![Main window](docs/screenshots/window.png) | ![Warning when another VPN is on](docs/screenshots/window-warning.png) |
| The main window | A VPN turned on outside Tunelux is flagged |

**Top bar looks** (Preferences → Top bar look): simple icons, text, or the single tunnel icon

<img src="docs/screenshots/top-bar-looks.png" width="400" alt="The three top bar looks">

The screenshots use sample data (documentation IP ranges, example connection names).

## Requirements

- GTK 4 and libadwaita 1.5 or newer, Python 3.10+ with PyGObject
- NetworkManager (WireGuard support is built in, no `wireguard-tools` needed)
- systemd-resolved for per-connection DNS (default on Fedora and Ubuntu)
- For Windscribe: the official [Windscribe app](https://windscribe.com/download), logged in and running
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

### Other desktops (KDE Plasma …)

Everything Tunelux does lives in the `tunelux` Python package and its command line; the GNOME
extension is only a thin front end that calls `tunelux status`, `tunelux windscribe toggle`,
`tunelux wg toggle` and `tunelux on/off`. On KDE Plasma and other desktops the window and the
tray icon (StatusNotifierItem) work as they are; a native Plasma widget could call the same commands.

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
  Windscribe's firewall, again whenever Windscribe rewrites it.

Table 52 only contains routes to your actual Tailscale devices, so nothing else bypasses the VPN.
Stop it with `sudo systemctl disable --now tunelux-tailscale-uyum`; its rules are removed when it stops.

> Keep your own WireGuard server's address range outside `100.64.0.0/10` (use `10.x.x.x` or
> `192.168.x.x`), or it will overlap with Tailscale.

## Command line

```
tunelux                          Open the app
tunelux status [--no-windscribe] Print the VPN status as JSON
tunelux windscribe on [LOCATION] Connect Windscribe (city, nickname, country code or "best")
tunelux windscribe off           Disconnect Windscribe
tunelux windscribe toggle        Connect if off, disconnect if on
tunelux wg up NAME               Turn a WireGuard connection on
tunelux wg down NAME             Turn a WireGuard connection off
tunelux wg toggle [NAME]         Turn a connection on/off (default: the last one used)
tunelux wg import FILE.conf      Add a WireGuard connection
tunelux on                       Turn the last used VPN on
tunelux off                      Turn every VPN off
tunelux tray                     Show the top bar icon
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
