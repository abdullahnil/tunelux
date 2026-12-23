"""Turkish translations, keyed by the English text."""

TR = {
    # genel
    "About Tunelux": "Tunelux Hakkında",
    "Automatic": "Otomatik",
    "English": "English",
    "Türkçe": "Türkçe",
    "Cancel": "Vazgeç",
    "Apply": "Uygula",
    "Checking…": "Denetleniyor…",
    "Connected": "Bağlı",
    "Connecting…": "Bağlanıyor…",
    "Disconnected": "Bağlı değil",
    "Disconnecting…": "Bağlantı kesiliyor…",
    "Off": "Kapalı",
    "Error: {message}": "Hata: {message}",
    "Language": "Dil",
    "Main menu": "Ana menü",
    "Preferences": "Tercihler",
    "Takes effect after restarting Tunelux": "Tunelux yeniden açılınca geçerli olur",
    "Top bar icon": "Üst çubuk simgesi",
    "One VPN at a time": "Aynı anda tek VPN",
    "Turning a VPN on turns the others off": "Bir VPN açılınca diğerleri kapanır",
    "One switchboard for Windscribe, Cloudflare WARP, WireGuard and Tailscale":
        "Windscribe, Cloudflare WARP, WireGuard ve Tailscale için tek kontrol paneli",
    "none": "yok",

    # Windscribe
    "Windscribe is not installed": "Windscribe kurulu değil",
    "The Windscribe app is closed · turning this on starts it":
        "Windscribe uygulaması kapalı · açarsan uygulama da başlar",
    "The Windscribe app is not responding": "Windscribe uygulaması yanıt vermiyor",
    "Log in to the Windscribe app first": "Önce Windscribe uygulamasında oturum aç",
    "Connected · {location} · {ip}": "Bağlı · {location} · {ip}",
    "Connecting to {location}…": "{location} konumuna bağlanıyor…",
    "Location": "Konum",
    "Last used": "Son kullanılan",
    "Best location": "En iyi konum",
    "Switching location…": "Konum değiştiriliyor…",
    "Windscribe: {message}": "Windscribe: {message}",

    # WireGuard
    "Import a .conf file": ".conf dosyası içe aktar",
    "No WireGuard connections yet": "Henüz WireGuard bağlantısı yok",
    "Import a .conf file from your VPN provider or your own server with the + button":
        "VPN sağlayıcından ya da kendi sunucundan aldığın .conf dosyasını + düğmesiyle ekle",
    "NetworkManager is needed for WireGuard connections": "WireGuard bağlantıları için NetworkManager gerekli",
    "Import WireGuard connection": "WireGuard bağlantısı içe aktar",
    "WireGuard configuration (*.conf)": "WireGuard yapılandırması (*.conf)",
    "{name} added": "{name} eklendi",
    "ignored: {keys}": "yok sayılan: {keys}",
    "Could not import: {message}": "İçe aktarılamadı: {message}",
    "{name}: {message}": "{name}: {message}",
    "Connection file": "Bağlantı dosyası",
    "Added outside Tunelux; DNS is changed in NetworkManager only":
        "Tunelux dışında eklenmiş; DNS yalnızca NetworkManager'da değişir",
    "Export…": "Dışa aktar…",
    "Export connection file": "Bağlantı dosyasını dışa aktar",
    "Saved. The file contains the private key; keep it safe.":
        "Kaydedildi. Dosyada özel anahtar var; güvenli bir yerde sakla.",
    "Remove": "Kaldır",
    "Remove {name}?": "{name} kaldırılsın mı?",
    "The connection and its saved file are deleted. You can import the .conf file again later.":
        "Bağlantı ve kayıtlı dosyası silinir. .conf dosyasını daha sonra yeniden içe aktarabilirsin.",

    # DNS
    "DNS": "DNS",
    "From the connection file": "Bağlantı dosyasındaki",
    "Custom": "Özel",
    "Cloudflare": "Cloudflare",
    "Cloudflare (malware blocking)": "Cloudflare (zararlı yazılım engelli)",
    "Quad9": "Quad9",
    "Google": "Google",
    "AdGuard (ad blocking)": "AdGuard (reklam engelli)",
    "Mullvad (ad blocking)": "Mullvad (reklam engelli)",
    "File: {servers}": "Dosyada: {servers}",
    "NextDNS profile ID": "NextDNS profil kimliği",
    "DNS servers (space separated, address#name for DoT)":
        "DNS sunucuları (boşlukla ayır; DoT için adres#ad)",
    "Encrypted DNS (DNS over TLS)": "Şifreli DNS (DNS over TLS)",
    "Queries are encrypted even inside the tunnel": "Sorgular tünelin içinde de şifrelenir",
    "Enter valid IP addresses, for example: 1.1.1.1 9.9.9.9":
        "Geçerli IP adresleri yaz, örneğin: 1.1.1.1 9.9.9.9",
    "{name}: DNS set to {servers}": "{name}: DNS {servers} olarak ayarlandı",
    "no DNS set": "DNS ayarlı değil",
    "DNS {servers}": "DNS {servers}",
    "DNS {servers} (encrypted)": "DNS {servers} (şifreli)",

    # Tailscale
    "Tailscale": "Tailscale",
    "Tailscale is not installed": "Tailscale kurulu değil",
    "Connected as {name} · {online} of {total} devices online":
        "{name} olarak bağlı · {total} cihazdan {online} tanesi çevrim içi",
    "Not connected ({state})": "Bağlı değil ({state})",
    "Keep Tailscale reachable while a VPN is on": "VPN açıkken Tailscale'e erişimi koru",
    "Tailscale devices go through Tailscale; everything else through the VPN":
        "Tailscale cihazlarına Tailscale'den, geri kalan her şeye VPN'den gidilir",
    "The helper service is not installed (it comes with the Tunelux package)":
        "Yardımcı servis kurulu değil (Tunelux paketiyle gelir)",

    # Windscribe uygulaması ve hızlı geçiş
    "Open Windscribe": "Windscribe'ı aç",
    "Open the Windscribe app for its settings, favourites and account":
        "Ayarlar, favoriler ve hesap için Windscribe uygulamasını aç",
    "Windscribe is connecting…": "Windscribe bağlanıyor…",
    "Windscribe is off": "Windscribe kapatıldı",
    "{name} is on": "{name} açıldı",
    "{name} is off": "{name} kapatıldı",
    "All VPNs are off": "Bütün VPN'ler kapatıldı",

    # dışarıdan açılmış VPN uyarısı
    "{vpn} is on outside Tunelux. Two VPNs at the same time can mix up your traffic; turn one of them off.":
        "{vpn} Tunelux dışından açık. Aynı anda iki VPN trafiğini karıştırabilir; birini kapat.",

    # üst çubuk görünümü
    "Top bar look": "Üst çubuk görünümü",
    "For the GNOME top bar indicator": "GNOME üst çubuk göstergesi için",
    "Simple icons": "Sade simgeler",
    "Text (WS, WG, CF)": "Yazı (WS, WG, CF)",
    "Single icon (menu on click)": "Tek simge (tıklayınca menü)",
    "Top bar position": "Üst çubuktaki yeri",
    "Where the indicator sits in the GNOME top bar": "Göstergenin GNOME üst çubuğunda duracağı yer",
    "Left": "Sol",
    "Center": "Orta",
    "Right": "Sağ",
    "{name} is turning on…": "{name} açılıyor…",

    # güncellemeler
    "Check for updates": "Güncellemeleri denetle",
    "Once a day; you get a notification when a new version is out":
        "Günde bir kez; yeni sürüm çıkınca bildirim gelir",
    "Update": "Güncelle",
    "Update now": "Şimdi güncelle",
    "Later": "Sonra",
    "Release page": "Sürüm sayfası",
    "No release notes.": "Sürüm notu yok.",
    "Tunelux {version} is available": "Tunelux {version} çıktı",
    "You have {current}.": "Sendeki sürüm: {current}.",
    "You have {current}. Your connections and settings are kept.":
        "Sendeki sürüm: {current}. Bağlantıların ve ayarların korunur.",
    "Tunelux is up to date ({version})": "Tunelux güncel ({version})",
    "Couldn't check for updates: {error}": "Güncellemeler denetlenemedi: {error}",
    "Update available: Tunelux {version}": "Güncelleme var: Tunelux {version}",
    "Updating Tunelux": "Tunelux güncelleniyor",
    "This takes a minute.": "Bu bir dakika sürer.",
    "Starting…": "Başlıyor…",
    "Downloading {file}…": "{file} indiriliyor…",
    "Installing… (you'll be asked for your password)": "Kuruluyor… (şifren sorulacak)",
    "Installation was cancelled.": "Kurulum iptal edildi.",
    "The package manager reported an error.": "Paket yöneticisi bir hata bildirdi.",
    "The download is incomplete. Please try again.": "İndirme yarım kaldı. Lütfen yeniden dene.",
    "Couldn't get the checksum of the new version, so nothing was installed. Try again later, or download it from the "
    "releases page.":
        "Yeni sürümün sağlama toplamı alınamadı, bu yüzden hiçbir şey kurulmadı. Daha sonra yeniden dene ya da "
        "sürümler sayfasından indir.",
    "The download doesn't match its checksum, so nothing was installed. Please try again.":
        "İndirilen dosya sağlama toplamıyla eşleşmiyor, bu yüzden hiçbir şey kurulmadı. Lütfen yeniden dene.",
    "This release has no package for your system.": "Bu sürümde sisteminin paketi yok.",
    "Tunelux was not installed from a package; update it with git pull, or download the new version from the releases page.":
        "Tunelux bir paketle kurulmamış; git pull ile güncelle ya da yeni sürümü sürümler sayfasından indir.",
    "Update failed": "Güncelleme başarısız",
    "Close": "Kapat",
    "Done": "Tamam",
    "Tunelux {version} is installed": "Tunelux {version} kuruldu",
    "Restart Tunelux to use the new version. On GNOME, log out and back in once so the top bar indicator is updated too.":
        "Yeni sürümü kullanmak için Tunelux'u yeniden başlat. GNOME'da üst çubuk göstergesi de güncellensin diye bir kez oturumu kapatıp aç.",
    "Restart Tunelux": "Tunelux'u yeniden başlat",

    # sunucu adı denetimi
    "The server name {host} could not be resolved. Check your internet connection and DNS.":
        "{host} sunucu adı çözülemedi. İnternet bağlantını ve DNS'ini kontrol et.",
    "Your DNS blocks the server name {host} (it answers {answer}). Allow it in your DNS filter, for example the NextDNS allowlist, or write the server's IP address in the Endpoint line.":
        "DNS'in {host} sunucu adını engelliyor ({answer} cevabını veriyor). DNS filtrende, örneğin NextDNS'in izin listesinde, bu ada izin ver ya da Endpoint satırına sunucunun IP adresini yaz.",

    # tepsi
    "No VPN connections yet": "Henüz VPN bağlantısı yok",
    "No VPN is on": "Açık VPN yok",
    "Protected: {vpn}": "Korunuyor: {vpn}",
    "Open Tunelux": "Tunelux'u aç",
    "Hide this icon": "Bu simgeyi gizle",

    # Cloudflare WARP
    "Mode": "Kip",
    "All traffic, WARP's DNS (1.1.1.1)": "Tüm trafik, WARP'ın DNS'iyle (1.1.1.1)",
    "Encrypted DNS only (1.1.1.1)": "Yalnızca şifreli DNS (1.1.1.1)",
    "SOCKS5 proxy (127.0.0.1:{port})": "SOCKS5 vekil sunucu (127.0.0.1:{port})",
    "All traffic, your own DNS": "Tüm trafik, kendi DNS'inle",
    "Your system forces DNS over TLS: choose the mode again and allow the DNS change, or use "
    "“All traffic, your own DNS”":
        "Sisteminde DNS over TLS zorunlu: kipi yeniden seçip DNS değişikliğine izin ver ya da "
        "“Tüm trafik, kendi DNS'inle” kipini kullan",
    "Use WARP's DNS?": "WARP'ın DNS'i kullanılsın mı?",
    "Your system forces DNS over TLS (for example for NextDNS), and WARP's DNS can't work with that. Tunelux will "
    "turn it off only on WARP's own interface and only while WARP is on; your system-wide DNS setting is not "
    "changed. While WARP is on, DNS goes to Cloudflare (encrypted) instead of your usual DNS. You'll be asked for "
    "your password once.":
        "Sisteminde DNS over TLS zorunlu (örneğin NextDNS için) ve WARP'ın DNS'i bununla çalışamıyor. Tunelux "
        "bunu yalnızca WARP'ın kendi arayüzünde ve yalnızca WARP açıkken kapatacak; sistem geneli DNS ayarın "
        "değişmez. WARP açıkken DNS her zamanki DNS'in yerine Cloudflare'e (şifreli) gider. Parolan bir kez "
        "istenecek.",
    "Allow": "İzin ver",
    "Cloudflare One Client": "Cloudflare One Client",
    "Cloudflare's own tray app, started when you log in. WARP works without it.":
        "Cloudflare'in kendi tepsi uygulaması, oturum açılınca başlar. WARP onsuz da çalışır.",
    "Quit Tunelux": "Tunelux'tan çık",
    "1.1.1.1 for Families": "1.1.1.1 for Families (aile filtresi)",
    "Block malware": "Zararlı yazılımları engelle",
    "Block malware and adult content": "Zararlı yazılımları ve yetişkin içeriği engelle",
    "Tunnel protocol": "Tünel protokolü",
    "If WARP does not connect on your network, try the other one": "WARP ağında bağlanmazsa diğerini dene",
    "WARP+ license key": "WARP+ lisans anahtarı",
    "A WARP+ key looks like this: xxxxxxxx-xxxxxxxx-xxxxxxxx":
        "WARP+ anahtarı şöyle görünür: xxxxxxxx-xxxxxxxx-xxxxxxxx",
    "WARP+ license added": "WARP+ lisansı eklendi",
    "Not installed · Tunelux can install Cloudflare's official client":
        "Kurulu değil · Tunelux, Cloudflare'in resmi istemcisini kurabilir",
    "Not installed · on Arch it comes from the AUR (cloudflare-warp-bin)":
        "Kurulu değil · Arch'ta AUR'dan kurulur (cloudflare-warp-bin)",
    "Not installed · get the cloudflare-warp package from Cloudflare":
        "Kurulu değil · cloudflare-warp paketini Cloudflare'in sitesinden kur",
    "Install…": "Kur…",
    "Install": "Kur",
    "Open AUR page": "AUR sayfasını aç",
    "Open download page": "İndirme sayfasını aç",
    "The WARP service (warp-svc) is not running": "WARP servisi (warp-svc) çalışmıyor",
    "Start": "Başlat",
    "Installed · set it up to use it": "Kurulu · kullanmak için kurulumu tamamla",
    "Set up…": "Kur ve kaydol…",
    "On · encrypted DNS only (1.1.1.1)": "Açık · yalnızca şifreli DNS (1.1.1.1)",
    "On · SOCKS5 proxy at 127.0.0.1:{port}": "Açık · SOCKS5 vekil sunucu 127.0.0.1:{port}",
    "Can't connect: {reason}": "Bağlanamıyor: {reason}",
    "Cancelled": "İptal edildi",
    "This system is not supported": "Bu sistem desteklenmiyor",
    "Cloudflare WARP: {message}": "Cloudflare WARP: {message}",
    "Install Cloudflare WARP?": "Cloudflare WARP kurulsun mu?",
    "Cloudflare's package repository is added and its official client (cloudflare-warp) is installed, so it is "
    "updated with your system. You'll be asked for your password.":
        "Cloudflare'in paket deposu eklenir ve resmi istemcisi (cloudflare-warp) kurulur; böylece sisteminle "
        "birlikte güncellenir. Parolan istenecek.",
    "Cloudflare WARP is installed. Set it up to use it.": "Cloudflare WARP kuruldu. Kullanmak için kaydol.",
    "Set up Cloudflare WARP": "Cloudflare WARP'ı kur",
    "This computer is registered with Cloudflare as a new WARP device. To use WARP you need to accept "
    "Cloudflare's Terms of Service and Privacy Policy. Tunelux never accepts them for you.":
        "Bu bilgisayar Cloudflare'e yeni bir WARP cihazı olarak kaydedilir. WARP'ı kullanmak için "
        "Cloudflare'in Hizmet Şartları'nı ve Gizlilik Politikası'nı kabul etmen gerekiyor. Tunelux bunları "
        "hiçbir zaman senin yerine kabul etmez.",
    "Cloudflare WARP Terms of Service": "Cloudflare WARP Hizmet Şartları",
    "Cloudflare Privacy Policy": "Cloudflare Gizlilik Politikası",
    "Accept and register": "Kabul et ve kaydol",
    "Registering…": "Kaydediliyor…",
    "Cloudflare WARP is ready": "Cloudflare WARP hazır",
    "Cloudflare WARP settings saved": "Cloudflare WARP ayarları kaydedildi",
    "Cloudflare WARP is connecting…": "Cloudflare WARP bağlanıyor…",
    "Cloudflare WARP is off": "Cloudflare WARP kapalı",

    # Windscribe kurulumu
    "Not installed · Tunelux can install the official Windscribe app":
        "Kurulu değil · Tunelux resmi Windscribe uygulamasını kurabilir",
    "Install Windscribe?": "Windscribe kurulsun mu?",
    "The official Windscribe app is downloaded from Windscribe's own GitHub releases, checked against its SHA-256 "
    "and installed with your package manager. You'll be asked for your password. Afterwards, open Windscribe once "
    "and log in (a free account is enough).":
        "Resmi Windscribe uygulaması Windscribe'ın kendi GitHub sürümlerinden indirilir, SHA-256'sı denetlenir ve "
        "paket yöneticinle kurulur. Parolan istenecek. Sonra Windscribe'ı bir kez açıp giriş yap (ücretsiz hesap "
        "yeter).",
    "Windscribe is installed. Open it once and log in.": "Windscribe kuruldu. Bir kez açıp giriş yap.",
    "Downloading and installing… (you'll be asked for your password)":
        "İndiriliyor ve kuruluyor… (parolan istenecek)",

    # ana sayfa
    "No VPN is on": "Hiçbir VPN açık değil",
    "Press the button to turn the last used VPN on": "Son kullanılan VPN'i açmak için düğmeye bas",
    "Connected · {vpn}": "Bağlı · {vpn}",
    "Connecting… · {vpn}": "Bağlanıyor… · {vpn}",
    "Turn every VPN off": "Bütün VPN'leri kapat",
    "Turn the last used VPN on": "Son kullanılan VPN'i aç",
    "Turns the last used connection on, or every connection off":
        "Son kullanılan bağlantıyı açar ya da bütün bağlantıları kapatır",
    "Connected · {name}": "Bağlı · {name}",
    "{n} connection · off": "{n} bağlantı · kapalı",
    "{n} connections · off": "{n} bağlantı · kapalı",
    "No connections yet": "Henüz bağlantı yok",
    "Windscribe app": "Windscribe uygulaması",

    # üst çubuktaki VPN'ler

    # VPN sırası
    "Drag to change the order (or Alt+↑ / Alt+↓)": "Sırayı değiştirmek için sürükle (ya da Alt+↑ / Alt+↓)",
    "VPNs in the top bar": "Üst çubukta kaç VPN",
    "In the order of the main page; the first ones that are set up": "Ana sayfadaki sırayla, kurulu olanlardan ilkleri",
    "All": "Hepsi",

    # yerel ağ
    "Local network": "Yerel ağ",
    "Local network while a VPN is on": "VPN açıkken yerel ağ",
    "Leave it to the VPN": "VPN'e bırak",
    "Always allow": "Her zaman izin ver",
    "Block": "Engelle",
    "your setting": "senin ayarın",
    "Tunelux doesn't interfere. WireGuard and Cloudflare WARP usually leave the local network reachable; Windscribe's "
    "firewall blocks it.":
        "Tunelux karışmaz. WireGuard ve Cloudflare WARP yerel ağı genelde açık bırakır; Windscribe'ın güvenlik duvarı "
        "keser.",
    "The printer, NAS and TV stay reachable, even if the VPN would cut them off. A remote network with the same "
    "addresses then can't be reached.":
        "Yazıcı, NAS ve TV, VPN kesecek olsa bile erişilebilir kalır. Aynı adresleri kullanan uzak bir ağa o zaman "
        "ulaşılamaz.",
    "Always allow · devices can connect to this computer too":
        "Her zaman izin ver · cihazlar da bu bilgisayara bağlanabilir",
    "Let devices on this network connect to this computer": "Bu ağdaki cihazlar bu bilgisayara bağlanabilsin",
    "For LocalSend, KDE Connect, Syncthing… Needed with Windscribe and WARP, whose firewalls block incoming "
    "connections. Your system's own firewall still applies.":
        "LocalSend, KDE Connect, Syncthing… için. Windscribe ve WARP'ta gerekir; güvenlik duvarları gelen bağlantıları "
        "keser. Sisteminin kendi güvenlik duvarı yine geçerlidir.",
    "For untrusted Wi-Fi: nothing on this network can be reached, and devices on it can't connect to this computer. "
    "The internet keeps working through the VPN.":
        "Güvenmediğin Wi-Fi'ler için: bu ağdaki hiçbir şeye ulaşılamaz, ağdaki cihazlar da bu bilgisayara bağlanamaz. "
        "İnternet VPN üzerinden çalışmaya devam eder.",
    "The printer, NAS and TV on the network you are on. You'll be asked for your password once.":
        "Bulunduğun ağdaki yazıcı, NAS ve TV için. Parolan bir kez istenir.",
    "Local network blocked by {vpn} · printer, NAS, TV": "Yerel ağ {vpn} tarafından engelli · yazıcı, NAS, TV",
    "Local network reachable · {networks}": "Yerel ağ erişilebilir · {networks}",

    # güncelleme
    "Couldn't find the latest release on GitHub.": "GitHub'da son sürüm bulunamadı.",
}
