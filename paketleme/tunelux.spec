Name:           tunelux
Version:        %{surum}
Release:        1%{?dist}
Summary:        VPN switchboard: Windscribe and Cloudflare WARP on/off, WireGuard with your choice of DNS, Tailscale side by side
License:        MIT
URL:            https://github.com/abdullahnil/tunelux
BuildArch:      noarch

Requires:       python3
Requires:       python3-gobject
Requires:       gtk4
Requires:       libadwaita >= 1.5
Requires:       NetworkManager
Requires:       nftables
Requires:       iproute
Requires:       polkit
Recommends:     libappindicator-gtk3
Recommends:     (gnome-shell-extension-appindicator if gnome-shell)
Suggests:       cloudflare-warp

%description
Tunelux turns the official Windscribe app's VPN and Cloudflare WARP (through
Cloudflare's official client, which it can install for you) on and off, manages WireGuard
connections through NetworkManager with a DNS of your choice (Cloudflare, Quad9,
NextDNS, AdGuard, your own, encrypted with DNS over TLS), and keeps Tailscale
devices reachable while a VPN is on.

%install
cp -a %{kaynak}/. %{buildroot}/

%post
systemctl daemon-reload >/dev/null 2>&1 || :
systemctl --global enable tunelux-guncelleme.timer >/dev/null 2>&1 || :
if [ $1 -eq 1 ]; then
    systemctl enable --now tunelux-tailscale-uyum.service >/dev/null 2>&1 || :
else
    systemctl try-restart tunelux-tailscale-uyum.service >/dev/null 2>&1 || :
fi

%preun
if [ $1 -eq 0 ]; then
    systemctl disable --now tunelux-tailscale-uyum.service >/dev/null 2>&1 || :
    systemctl --global disable tunelux-guncelleme.timer >/dev/null 2>&1 || :
    rm -rf /etc/tunelux
fi

%postun
systemctl daemon-reload >/dev/null 2>&1 || :

%files
%license /usr/share/licenses/tunelux/LICENSE
%doc /usr/share/doc/tunelux/README.md
%doc /usr/share/doc/tunelux/README.tr.md
/usr/bin/tunelux
/usr/share/tunelux/
/usr/libexec/tunelux/
/usr/share/applications/io.github.abdullahnil.Tunelux.desktop
/usr/share/icons/hicolor/scalable/apps/io.github.abdullahnil.Tunelux.svg
/usr/share/icons/hicolor/symbolic/apps/io.github.abdullahnil.Tunelux-symbolic.svg
/usr/share/icons/hicolor/symbolic/apps/io.github.abdullahnil.Tunelux-bagli-symbolic.svg
%config(noreplace) /etc/xdg/autostart/io.github.abdullahnil.Tunelux.tray.desktop
/usr/lib/systemd/system/tunelux-tailscale-uyum.service
/usr/lib/systemd/user/tunelux-guncelleme.service
/usr/lib/systemd/user/tunelux-guncelleme.timer
/usr/share/gnome-shell/extensions/tunelux@abdullahnil.github.io/
%dir /usr/share/plasma
%dir /usr/share/plasma/plasmoids
/usr/share/plasma/plasmoids/io.github.abdullahnil.tunelux/

%changelog
* Wed Dec 23 2026 abdullahnil - 0.12.2-1
- Cloudflare WARP: "Accept and register" works on a computer that never used WARP. The
  computer was registered, but warp-cli refused every later command and the row stayed at
  "Installed, set it up to use it"
- "Always allow" (local network while a VPN is on): devices find each other too (local
  multicast and broadcast no longer go into the VPN), as LocalSend needs
- New option under "Always allow", off by default: let devices on this network connect to
  this computer (LocalSend, KDE Connect, Syncthing) through Windscribe's and WARP's firewalls

* Wed Dec 23 2026 abdullahnil - 0.12.1-1
- Security: "Block" (local network while a VPN is on) covers every directly connected
  network, not only 10.x, 172.16-31.x and 192.168.x, and IPv6 addresses other than
  link-local ones; the DHCP exception no longer lets other UDP packets in
- Security: updates are checked against their SHA-256 before they are installed
- Ubuntu 23.10 and later: WireGuard connections are listed (NetworkManager keeps them
  in netplan there)
- "Turn every VPN off" goes on with the other VPNs when one of them can't be turned off
- Debian/Ubuntu: an upgrade restarts the helper service, so fixes in it apply right away,
  and no longer turns it back on if you turned it off
- "Local network while a VPN is on" opens a dialog that explains each choice; the row shows
  the current one in full instead of cutting it off

* Wed Dec 09 2026 abdullahnil - 0.12.0-1
- Local network while a VPN is on: Leave it to the VPN (default), Always allow (the old
  switch) or Block, for untrusted Wi-Fi: while a VPN is on, traffic to and from the local
  network is dropped (DHCP and IPv6 neighbour discovery excepted); the VPN itself keeps working

* Wed Dec 09 2026 abdullahnil - 0.11.1-1
- Security: "Keep the local network" only counts networks entirely inside 10.0.0.0/8,
  172.16.0.0/12 or 192.168.0.0/16; a malicious DHCP server handing out e.g. 10.0.0.0/7
  could otherwise have taken public addresses (11.x) out of the VPN
- Security: incoming, only replies to connections the computer started (and mDNS) are let
  in from the local network, so others on the same network (a café's Wi-Fi) can't open
  connections to the computer; printers, NAS and TVs work as before
- The switch shows the real setting when it is changed elsewhere

* Wed Dec 09 2026 abdullahnil - 0.11.0-1
- "Keep the local network while a VPN is on", one switch for every VPN instead of a
  Windscribe-only one: a route to the local network through its own card, in front of every
  VPN's rules (WireGuard connections routing the same addresses, Tailscale subnet routes),
  and allow rules in Windscribe's and WARP's firewalls
- The local network line checks where the traffic goes and the firewalls, so it names
  whichever VPN cuts the local network off, Tailscale included
- The helper service no longer checks every 2 to 5 seconds: it sleeps until a firewall rule,
  interface, route or routing rule changes, or Tunelux changes a setting. Idle it uses no
  CPU at all (before: up to 5 % of a core)

* Wed Dec 09 2026 abdullahnil - 0.10.0-1
- Local network (printer, NAS, TV) while a VPN is on: a line under the status says whether
  it is reachable with the VPN that is on, and for Windscribe, whose firewall blocks it, a
  switch (and an Allow button) lets only the network you are on through; multicast DNS too,
  so printers are found
- The helper service always runs; turning "Keep Tailscale reachable" off now only removes
  the Tailscale rules, so WARP's DNS and the local network keep working
- Update check: when GitHub's API refuses (60 requests an hour per IP, often used up on
  shared VPN addresses such as Cloudflare WARP), the version is read from the releases page
  redirect instead, so updates are still found and installed

* Wed Dec 09 2026 abdullahnil - 0.9.0-1
- KDE Plasma 6 widget (io.github.abdullahnil.tunelux): the same pill as on GNOME,
  [ ⏻ ][ WS ][ WG ][ CF ] in your order and colours, and a popup with a switch for every
  connection; no timers, it waits for network interface changes with ip monitor
- tunelux status lists the VPN slots in your order (yuvalar), so widgets can draw them
- Releases are built and published by GitHub Actions when a version tag is pushed

* Tue Dec 08 2026 abdullahnil - 0.8.0-1
- New main window: a big power button with the status on top (what is on, its location
  or mode), then one card with Windscribe, WireGuard and Cloudflare WARP as rows that
  open for their settings; each row has its own switch and a WS / WG / CF badge that
  lights up while it is on. Colours come from the GTK theme and the accent colour
- WireGuard row: one switch for the last used connection (or all off), + to import
- Top bar pill: the power button moved to the left, [ ⏻ ][ WS ][ WG ][ CF ]; while on the
  power button is green, WS purple, WG burgundy, CF orange
- Reorder the VPNs on the main page (drag the ≡ handle, or Alt+↑ / Alt+↓); the top bar pill,
  its menu and the tray menu follow the same order. Preferences → "VPNs in the top bar"
  shows only the first N (all by default)
- The VPNs are slots in one list (tunelux/kayit.py and YUVALAR in the extension), with
  room for up to seven, so new VPNs can be added later

* Tue Dec 08 2026 abdullahnil - 0.7.0-1
- Cloudflare WARP, all from the window: install Cloudflare's official client from its
  package repository (Fedora/RHEL, Debian/Ubuntu), accept Cloudflare's terms in a dialog
  and register, then turn it on and off; mode (all traffic with WARP's DNS or with your
  own DNS, encrypted DNS only, SOCKS5 proxy), 1.1.1.1 for Families, tunnel protocol
  (MASQUE/WireGuard), WARP+ license key
- When systemd-resolved forces DNS over TLS (NextDNS), "all traffic, your own DNS" is the
  default: WARP's own DNS proxy can't work there
- WARP in the top bar pill ([ CF ]), the top bar and tray menus, the dash shortcuts and
  on the command line (tunelux warp on|off|toggle); "one VPN at a time" includes it
- Tailscale compatibility: the helper also allows tailscale0 through WARP's firewall
- The WARP tunnel no longer counts as "a VPN outside Tunelux"
- With DNS over TLS forced system-wide, choosing "all traffic, WARP's DNS" asks for
  permission once; the helper then turns DNS over TLS off on WARP's interface only, while
  WARP is on, so it connects
- A switch to stop Cloudflare's own tray app (Cloudflare One Client); WARP doesn't need it
- One-click install for Windscribe too: the official app from Windscribe's GitHub
  releases, checked against its SHA-256 (tunelux/kurulum/windscribe.sh; warp.sh for WARP;
  both also work on their own with sudo)
- Quit Tunelux (main menu, Ctrl+Q, tray menu, tunelux quit): closes the window and the
  tray icon in the background; VPNs stay as they are

* Mon Nov 30 2026 abdullahnil - 0.6.1-1
- Fix: the window did not open when the Windscribe app was not installed; newer
  PyGObject raises an error instead of returning None for a missing desktop file

* Mon Nov 30 2026 abdullahnil - 0.6.0-1
- Update notifications: a daily systemd user timer checks GitHub and shows a
  notification with an Update button; a banner in the window, an entry in the
  top bar and tray menus; installs with dnf, apt or pacman (Preferences → Check for updates)
- Before a WireGuard connection is turned on, its server name is checked: if your DNS
  blocks it (answers 0.0.0.0) or it can't be resolved, Tunelux says so instead of
  "connecting" to nowhere

* Mon Nov 30 2026 abdullahnil - 0.5.1-1
- Fix: "Open Tunelux" in the tray icon and in the top bar menu did nothing when the
  window was already open but behind other windows, minimized or on another workspace
  (Wayland focus-stealing prevention); it now opens through the desktop file / GNOME
  Shell, so the window always comes to the front

* Mon Nov 30 2026 abdullahnil - 0.5.0-1
- Top bar position: left, center or right (Preferences → Top bar position), applied at once
- Arch Linux package (PKGBUILD)
- Fix: tap interfaces of virtual machines and containers no longer count as "another VPN"

* Sun Nov 29 2026 abdullahnil - 0.4.2-1
- Fix: the top bar pill did not show on GNOME 48+ (the panel button sizes itself from
  its first child only; both looks now live in one box)
- Fix: errors on every pointer event on GNOME 48+ (no parent vfunc_event to chain to)
- Power and wind icons redrawn with filled shapes so GNOME recolours them correctly

* Sun Nov 29 2026 abdullahnil - 0.4.1-1
- The original single tunnel icon is back as a third top bar look (Preferences → Top bar look)

* Sun Nov 29 2026 abdullahnil - 0.4.0-1
- Top bar pill [ WS ][ power ][ WG ]: left click turns Windscribe / WireGuard on and off,
  power turns everything off (or the last used VPN on); right click opens the menu
- Simple generic icons by default, WS/WG text as an option (Preferences → Top bar look)
- tunelux on: turn the last used VPN on

* Sun Nov 29 2026 abdullahnil - 0.3.0-1
- GNOME Shell top bar indicator (extension tunelux@abdullahnil.github.io) next to the
  other extensions: VPN switches, lock icon while a VPN is on; no timers, it follows
  NetworkManager signals and runs tunelux only when the menu opens
- Warning when a VPN is on outside Tunelux (Mullvad, Proton, NordVPN, OpenVPN …)
- The GTK tray icon steps aside while the extension is on
- tunelux status --no-windscribe

* Sun Nov 29 2026 abdullahnil - 0.2.1-1
- Windscribe is no longer checked in the background: windscribe-cli starts the
  Windscribe app, so closing Windscribe made it come back. Tunelux now asks only
  when the app is already running, and only when its window opens or a button is used

* Sun Nov 29 2026 abdullahnil - 0.2.0-1
- Quick switches in the dash / taskbar right-click menu: Windscribe on/off,
  WireGuard on/off (last used), turn every VPN off; with a notification
- "Open Windscribe" button next to the Windscribe section
- New commands: tunelux windscribe toggle, tunelux wg toggle [NAME], tunelux off

* Sun Nov 29 2026 abdullahnil - 0.1.0-1
- First release: Windscribe on/off and location, WireGuard import with DNS choice
  (DNS over TLS), Tailscale compatibility service, top bar icon
