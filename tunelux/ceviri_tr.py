"""Turkish translations, keyed by the English text."""

TR = {
    # genel
    "About Tunelux": "Tunelux Hakkında",
    "Automatic": "Otomatik",
    "English": "English",
    "Türkçe": "Türkçe",
    "Cancel": "Vazgeç",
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
    "One switchboard for Windscribe, WireGuard and Tailscale":
        "Windscribe, WireGuard ve Tailscale için tek kontrol paneli",
    "none": "yok",

    # Windscribe
    "Turns the official Windscribe app's VPN on and off": "Resmi Windscribe uygulamasının VPN'ini açıp kapatır",
    "Windscribe VPN": "Windscribe VPN",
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
    "Your own server or a provider's .conf files, with your choice of DNS":
        "Kendi sunucun ya da bir sağlayıcının .conf dosyaları, istediğin DNS ile",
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
    "Text (WS, WG)": "Yazı (WS, WG)",
    "Single icon (menu on click)": "Tek simge (tıklayınca menü)",
    "Top bar position": "Üst çubuktaki yeri",
    "Where the indicator sits in the GNOME top bar": "Göstergenin GNOME üst çubuğunda duracağı yer",
    "Left": "Sol",
    "Center": "Orta",
    "Right": "Sağ",
    "{name} is turning on…": "{name} açılıyor…",

    # tepsi
    "No VPN connections yet": "Henüz VPN bağlantısı yok",
    "No VPN is on": "Açık VPN yok",
    "Protected: {vpn}": "Korunuyor: {vpn}",
    "Open Tunelux": "Tunelux'u aç",
    "Hide this icon": "Bu simgeyi gizle",
}
