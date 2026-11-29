<p align="center">
  <img src="veri/io.github.abdullahnil.Tunelux.svg" width="112" alt="Tunelux logo">
</p>

<h1 align="center">Tunelux</h1>

<p align="center">
  One switchboard for your VPNs on Linux: turn <b>Windscribe</b> on and off, run <b>WireGuard</b>
  connections with the DNS you choose, and keep <b>Tailscale</b> working while a VPN is on.
</p>

<p align="center"><a href="README.tr.md">Türkçe</a></p>

---

## What it does

| | |
|---|---|
| **Windscribe** | Turns the official Windscribe app's VPN on and off and picks the location. Tunelux does not replace the app: it drives it through `windscribe-cli`, which ships with it, so Windscribe's firewall, ROBERT and settings keep working. |
| **WireGuard** | Imports `.conf` files (your own server, Windscribe/Mullvad/Proton config generators, AmneziaVPN's WireGuard export) into NetworkManager. Each connection gets an on/off switch and a DNS choice. |
| **DNS** | From the connection file, Cloudflare, Quad9, Google, AdGuard, Mullvad, NextDNS (with your profile ID) or your own servers, optionally encrypted with DNS over TLS. The `DNS =` line of the saved `.conf` file is rewritten to match, so an exported file always reflects what is in use. |
| **Tailscale** | A small system service keeps your Tailscale devices reachable while another VPN sends all traffic into its tunnel. Only Tailscale's own addresses are affected; everything else still goes through the VPN. |
| **Top bar icon** | Quick switches for every VPN, and the icon shows a lock while one is on. |
| **Dash shortcuts** | Right-click Tunelux in the dash or taskbar: *Windscribe on/off*, *WireGuard on/off* (the last connection used) and *Turn every VPN off*, each with a notification. |

By default only one VPN is on at a time: turning one on turns the others off, because two
tunnels that both want all traffic fight over the routes. This can be changed in Preferences.

## Install

### Fedora / RHEL (.rpm)

```sh
sudo dnf install ./tunelux-0.2.1-1.noarch.rpm
```

### Debian / Ubuntu (.deb)

```sh
sudo apt install ./tunelux_0.2.1_all.deb
```

The package enables `tunelux-tailscale-uyum.service`. It does nothing until Tailscale is running.

On GNOME the top bar icon needs the *AppIndicator and KStatusNotifierItem Support* extension
(Fedora: `gnome-shell-extension-appindicator`, already part of Ubuntu).

### From source

```sh
git clone https://github.com/abdullahnil/tunelux
cd tunelux
PYTHONPATH=. python3 -P -m tunelux
```

Running from source does not install the Tailscale service; build the packages with
`./paketleme/paketle.sh` for that.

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
tunelux status                   Print the VPN status as JSON
tunelux windscribe on [LOCATION] Connect Windscribe (city, nickname, country code or "best")
tunelux windscribe off           Disconnect Windscribe
tunelux windscribe toggle        Connect if off, disconnect if on
tunelux wg up NAME               Turn a WireGuard connection on
tunelux wg down NAME             Turn a WireGuard connection off
tunelux wg toggle [NAME]         Turn a connection on/off (default: the last one used)
tunelux wg import FILE.conf      Add a WireGuard connection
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
