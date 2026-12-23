<p align="center">
  <img src="veri/io.github.abdullahnil.Tunelux.svg" width="112" alt="Tunelux logosu">
</p>

<h1 align="center">Tunelux</h1>

<p align="center">
  Linux'ta VPN'lerin için tek kontrol paneli: <b>Windscribe</b>'ı ve <b>Cloudflare WARP</b>'ı aç/kapat,
  <b>WireGuard</b> bağlantılarını istediğin DNS ile kullan, VPN açıkken <b>Tailscale</b> çalışmaya devam etsin.
</p>

<p align="center"><a href="README.md">English</a> · <b>Türkçe</b> · <a href="https://tunelux.abdullahnil.com/">Web sitesi</a></p>

<p align="center">
  <img src="docs/screenshots/window-tr.png" width="380" alt="Tunelux penceresi: Windscribe, DNS seçimli WireGuard bağlantıları, Tailscale">
  &nbsp;
  <img src="docs/screenshots/top-bar-menu.png" width="363" alt="Üst çubuk kapsülü ve sağ tık menüsü">
</p>

---

## Ne yapar

| | |
|---|---|
| **Windscribe** | Resmi Windscribe uygulamasının VPN'ini açıp kapatır ve konum seçer. Henüz kurulu değil mi? *Kur…* resmi uygulamayı Windscribe'ın kendi GitHub sürümlerinden indirir, SHA-256'sını denetler ve paket yöneticinle kurar. Uygulamanın yerine geçmez: onunla birlikte gelen `windscribe-cli` aracıyla uygulamayı yönetir, böylece Windscribe'ın firewall'ı, ROBERT ve ayarları çalışmaya devam eder. |
| **Cloudflare WARP** | Cloudflare'in ücretsiz VPN'i (1.1.1.1 + WARP), resmi istemcisiyle ve hepsi pencereden: Tunelux istemciyi Cloudflare'in kendi paket deposundan kurar (Fedora/RHEL, Debian/Ubuntu), Cloudflare'in şartlarını bir pencerede sen kabul edersin ve bilgisayar kaydedilir. Sonra bir aç/kapa düğmesi ve ayarlar: tüm trafik (WARP'ın DNS'iyle ya da NextDNS gibi kendi DNS'inle), yalnızca şifreli DNS (1.1.1.1) ya da yerel SOCKS5 vekil sunucu; 1.1.1.1 for Families (zararlı yazılımları ya da zararlı yazılımları ve yetişkin içeriği engelle); tünel protokolü (MASQUE ya da WireGuard); WARP+ lisans anahtarı. |
| **WireGuard** | `.conf` dosyalarını (kendi sunucun, Windscribe/Mullvad/Proton yapılandırma üreticileri, AmneziaVPN'in WireGuard dışa aktarımı) NetworkManager'a ekler. Her bağlantının bir aç/kapa düğmesi ve DNS seçimi olur. |
| **DNS** | Bağlantı dosyasındaki, Cloudflare, Quad9, Google, AdGuard, Mullvad, NextDNS (profil kimliğinle) ya da kendi sunucuların; istersen DNS over TLS ile şifreli. Kayıtlı `.conf` dosyasındaki `DNS =` satırı da buna göre yeniden yazılır, yani dışa aktarılan dosya her zaman kullanılanla aynıdır. |
| **Tailscale** | Küçük bir sistem servisi, başka bir VPN bütün trafiği kendi tüneline gönderirken Tailscale cihazlarına erişimi korur. Yalnızca Tailscale'in kendi adresleri etkilenir; geri kalan her şey VPN'den gider. |
| **Üst çubuk göstergesi** | GNOME'da küçük bir eklenti üst çubukta diğer eklentilerinin yanına bir kapsül koyar: **[ ⏻ ][ WS ][ WG ][ CF ]**. WS'ye, WG'ye ya da CF'ye sol tıklayınca Windscribe, WireGuard (son kullanılan bağlantı) ya da Cloudflare WARP açılıp kapanır; güç düğmesi her şeyi kapatır, her şey kapalıyken son kullanılan VPN'i açar. Açıkken güç düğmesi yeşil, WS mor, WG bordo, CF turuncu olur. Parçalar ana sayfadaki sırayı izler; satırları ≡ tutamağından sürükleyerek (ya da Alt+↑ / Alt+↓ ile) yeniden sıralarsın. Tercihler → *Üst çubukta kaç VPN* yalnızca ilk bir, iki … tanesini gösterir. Sağ tık, her bağlantı için aç/kapa düğmesi olan menüyü açar. Varsayılan olarak sade simgeler; istersen *WS* / *WG* / *CF* yazısı ya da en az yer kaplayan, tıklayınca menüyü açan tek tünel simgesi (Tercihler → Üst çubuk görünümü). Üst çubuğun solunda, ortasında ya da sağında durabilir (Tercihler → Üst çubuktaki yeri). Diğer masaüstlerinde bunun yerine tepsi simgesi çıkar. |
| **Güncellemeler** | Tunelux günde bir kez GitHub'da yeni sürüm olup olmadığına bakar ve *Güncelle* düğmeli bir bildirim gösterir; yeni .rpm, .deb ya da Arch paketini indirir, SHA-256'sını denetler ve paket yöneticinle kurar. Tercihler'den kapatılabilir. |
| **Sunucu adı denetimi** | Bir WireGuard bağlantısı açılmadan önce Tunelux sunucu adının çözüldüğünü kontrol eder. DNS'in bu adı engelliyorsa (bazı NextDNS listelerinin VPN alan adlarına yaptığı gibi `0.0.0.0` cevabı veriyorsa) hiçbir yere "bağlanmak" yerine bunu söyler. |
| **Uyarı** | Tunelux'un yönetmediği bir VPN açıksa (Mullvad, Proton VPN, NordVPN, OpenVPN …) Tunelux bunu söyler: aynı anda iki VPN trafiğini karıştırabilir. |
| **Dash kısayolları** | Dash'te ya da görev çubuğunda Tunelux'a sağ tıkla: *Windscribe aç/kapat*, *WireGuard aç/kapat* (son kullanılan bağlantı), *Cloudflare WARP aç/kapat* ve *Bütün VPN'leri kapat*; her biri sonucu bildirimle gösterir. |

Varsayılan olarak aynı anda tek VPN açık olur: biri açılınca diğerleri kapanır, çünkü bütün
trafiği isteyen iki tünel yönlendirmede birbiriyle çakışır. Bu, Tercihler'den değiştirilebilir.

## Kurulum

### Fedora / RHEL (.rpm)

```sh
sudo dnf install ./tunelux-*.noarch.rpm
```

### Debian / Ubuntu (.deb)

```sh
sudo apt install ./tunelux_*_all.deb
```

### Arch Linux / Manjaro / EndeavourOS

Sürümdeki paketi kur:

```sh
sudo pacman -U ./tunelux-*-any.pkg.tar.zst
```

ya da PKGBUILD ile kendin derle:

```sh
git clone https://github.com/abdullahnil/tunelux
cd tunelux/paketleme/arch
makepkg -si
```

Bütün paketler sürüm dosyalarından derlenir; [Releases](https://github.com/abdullahnil/tunelux/releases)
sayfasından indir ve komutu indirdiğin klasörde çalıştır.

Paket `tunelux-tailscale-uyum.service` servisini açar. Tailscale çalışmıyorsa hiçbir şey yapmaz.

GNOME'da kurulumdan sonra üst çubuk göstergesini aç (GNOME Shell yeni eklentiyi görsün diye önce
bir kez oturumu kapatıp aç):

```sh
gnome-extensions enable tunelux@abdullahnil.github.io
```

Eklenti olmadan Tunelux bunun yerine tepsi simgesi gösterir; bu da GNOME'da *AppIndicator and
KStatusNotifierItem Support* eklentisini gerektirir (Fedora: `gnome-shell-extension-appindicator`).

### Kaynaktan

```sh
git clone https://github.com/abdullahnil/tunelux
cd tunelux
PYTHONPATH=. python3 -P -m tunelux
```

Kaynaktan çalıştırınca Tailscale servisi kurulmaz; bunun için `./paketleme/paketle.sh` ile paket oluştur.

### Testler

```sh
python3 -m unittest discover -s testler
```

Ayarlarına, VPN'lerine ve ağına dokunmazlar: Tunelux'un kullandığı istemcilerin yerine sahteleri geçer,
pencere görünmez bir ekranda açılır, yardımcı servisin kuralları kendi yalıtılmış ağlarındaki iki sanal
bilgisayar arasında gerçek paketlerle denenir. Sisteminde çalışamayanlar atlanır (ağ testleri `nftables`
ve `iproute2`, pencere testleri `mutter` ister). GitHub her push'ta ve her sürümden önce çalıştırır;
testi geçmeyen sürüm yayınlanmaz.

## Ekran görüntüleri

| | |
|---|---|
| ![Ana pencere](docs/screenshots/window.png) | ![Başka bir VPN açıkken uyarı](docs/screenshots/window-warning.png) |
| Ana pencere | Tunelux dışından açılmış bir VPN için uyarı |
| ![Cloudflare WARP ve ayarları](docs/screenshots/window-warp.png) | ![DNS seçimiyle bir WireGuard bağlantısı](docs/screenshots/window-tr.png) |
| Cloudflare WARP ve ayarları | DNS seçimiyle bir WireGuard bağlantısı |

**Üst çubuk görünümleri** (Tercihler → Üst çubuk görünümü): sade simgeler ya da yazı; üçüncü görünüm, menüyü açan tek bir tünel simgesi

<img src="docs/screenshots/top-bar-looks.png" width="400" alt="Sade simgeli ve yazılı üst çubuk kapsülü">

Pencere görüntülerinde örnek veriler var (belgeler için ayrılmış IP aralıkları, örnek bağlantı adları).

## Gerekenler

- GTK 4 ve libadwaita 1.5 ya da daha yenisi, PyGObject ile Python 3.10+
- NetworkManager (WireGuard desteği içinde, `wireguard-tools` gerekmez)
- Bağlantıya özel DNS için systemd-resolved (Fedora ve Ubuntu'da varsayılan)
- Windscribe için: resmi [Windscribe uygulaması](https://windscribe.com/download), oturum açık ve çalışır durumda
  (Tunelux kurabilir: Fedora/RHEL, openSUSE, Debian/Ubuntu, Arch)
- Cloudflare WARP için: önceden bir şey gerekmez; Tunelux, Cloudflare'in `cloudflare-warp` paketini kurar
  (Arch'ta AUR'dan `cloudflare-warp-bin` paketini kur)
- Tailscale için: [Tailscale](https://tailscale.com/download)

## Nasıl çalışır

### Windscribe

Windscribe uygulaması `windscribe-cli` adında, çalışan uygulamayla konuşan bir komut satırı aracıyla
gelir. Tunelux `status`, `connect -n [konum]`, `disconnect` ve `locations` komutlarını kullanır.
Tunelux Windscribe'ın sunucularına hiçbir şey göndermez ve şifrene hiç ihtiyaç duymaz.

`windscribe-cli`, uygulama kapalıyken kendisine bir şey sorulursa Windscribe uygulamasını başlatır.
Bu yüzden Tunelux Windscribe'ı arka planda kontrol etmez: yalnızca uygulama zaten açıksa (işlem
listesinden bakar) ve yalnızca Tunelux penceresi açıldığında ya da öne geldiğinde, bir de bir düğmeyi
kullandığın anda sorar. Windscribe uygulamasını kapatırsan kapalı kalır; Tunelux'tan Windscribe'ı
açarsan uygulama yeniden başlar. Uygulama kapalıyken konum listesi önbellekten gösterilir.

### Cloudflare WARP

WARP, Windscribe ile aynı şekilde çalışır: VPN işini Cloudflare'in resmi istemcisi (`warp-svc`
servisi ve `warp-cli`) yapar, Tunelux onu `warp-cli` ile yönetir. Durumu sormak servise yerel bir
çağrıdır; bir maliyeti yoktur, hiçbir şeyi başlatmaz.

- **Kurulum** (`warp-cli` yoksa): onaylayınca Tunelux, Cloudflare'in paket deposunu
  (`pkg.cloudflareclient.com`) ekler, `cloudflare-warp` paketini dnf ya da apt ile kurar ve
  `warp-svc` servisini başlatır; parolan bir kez istenir. Depodan geldiği için sistemin geri
  kalanıyla birlikte güncellenir.
- **Kayıt**: bir pencere Cloudflare'in Hizmet Şartları'na ve Gizlilik Politikası'na bağlantı verir.
  Tunelux yalnızca sen *Kabul et ve kaydol*'a basınca kabulünü `warp-cli` için kaydeder (terminaldeki
  kendi sorusunun yazdığı yere, `~/.local/share/warp/`) ve `warp-cli registration new` komutunu
  çalıştırır; şartları hiçbir zaman kendi başına kabul etmez.
- **Ayarlar** (`warp-cli mode`, `dns families`, `tunnel protocol`, `registration license`) Tunelux'un
  ayarlarında tutulur ve değiştirdiğinde servise uygulanır.
- İki *Tüm trafik* kipi yalnızca DNS'te ayrılır: *WARP'ın DNS'iyle (1.1.1.1)* ya da *kendi DNS'inle*.
  *Tüm trafik, kendi DNS'inle* bütün trafiği WARP'tan geçirir ama DNS'i sistemine bırakır.
  systemd-resolved DNS over TLS'i bütün sistem için zorunlu tutuyorsa (yaygın bir NextDNS kurulumu),
  *Tüm trafik, WARP'ın DNS'iyle* kipi kendi başına bağlanamaz ("DNS Lookup Failed": WARP DNS'i kendi yerel sunucusuna yönlendirir,
  o da TLS konuşmaz); bu yüzden Tunelux orada varsayılan olarak bu kipi seçer. Tunelux'ta seçilen kip
  WARP her açıldığında uygulanır.
- Orada da *Tüm trafik, WARP'ın DNS'iyle (1.1.1.1)* kipini kullanmak için onu seçmen yeter: Tunelux
  neyin değişeceğini anlatır ve izin ister (parolan, bir kez). Yardımcı servis o zaman DNS over TLS'i
  yalnızca `CloudflareWARP` arayüzünde ve yalnızca o arayüz varken kapatır; sistem geneli ayarın
  (NextDNS) değişmez ve WARP sorguları Cloudflare'e yine şifreli gönderir. İzin `/etc/tunelux/warp-dns`
  dosyasıdır; diğer kiplerde bir etkisi yoktur.
- Yalnızca *Tüm trafik* kipleri bütün trafiği tünele gönderen VPN'lerdir; bu yüzden (*Aynı anda tek
  VPN* açıksa) yalnızca onlar diğer VPN'leri kapatır. *Yalnızca şifreli DNS* ve *SOCKS5 vekil sunucu*
  (`127.0.0.1:40000`) yönlendirmeye dokunmaz.
- `cloudflare-warp` paketi Cloudflare'in kendi tepsi uygulamasını (*Cloudflare One Client*) da ekler. WARP
  ona ihtiyaç duymaz (bağlantıyı `warp-svc` kurar); WARP ayarlarındaki *Cloudflare One Client*
  anahtarı onu durdurur ve oturum açılınca başlamasını engeller (yalnızca senin kullanıcın için).

### Kurulum betikleri

*Kur…* düğmeleri iki küçük betiği root olarak (`pkexec` ile) çalıştırır; betikler
`tunelux/kurulum/` klasöründedir ve tek başlarına da çalışır, örneğin Tunelux'un olmadığı bir
bilgisayarda:

```sh
sudo sh tunelux/kurulum/windscribe.sh   # resmi Windscribe uygulaması, github.com/Windscribe/Desktop-App'ten
sudo sh tunelux/kurulum/warp.sh         # Cloudflare WARP, Cloudflare'in paket deposundan
```

`windscribe.sh` son sürümden sistemine uyan paketi seçer (Fedora/RHEL ve openSUSE `.rpm`,
Debian/Ubuntu `.deb`, Arch `.pkg.tar.zst`; x86_64 ve arm64) ve yalnızca GitHub'ın verdiği SHA-256
ile eşleşirse kurar. `warp.sh` `pkg.cloudflareclient.com` deposunu ekler (dnf ya da apt, Cloudflare'in
imza anahtarıyla), böylece WARP sisteminle birlikte güncellenir.

### Yerel ağ (yazıcı, NAS, TV)

Bir VPN açıkken bulunduğun ağdaki yazıcıyı, NAS'ı ya da TV'yi iki şey kesebilir: oraya giden
trafiğin bir tünele girmesi (aynı adresleri yönlendiren bir WireGuard bağlantısı, bir Tailscale
alt ağ rotası, özel aralıkları dışarıda bırakmayan bir WARP) ya da bir VPN'in güvenlik duvarı
(Windscribe'ın kill switch'i, WARP'ın güvenlik duvarı).

Durumun altındaki satır yerel ağın erişilebilir olup olmadığını, değilse hangi VPN'in kestiğini
söyler. Yerel ağa giden trafiğin nereye gittiğine (`ip route get`) ve güvenlik duvarlarına bakar;
cihazlara hiçbir şey gönderilmez.

**VPN açıkken yerel ağ** her VPN için üç seçenek sunar: *VPN'e bırak* (varsayılan: Tunelux karışmaz),
*Engelle* (güvenmediğin Wi-Fi'ler için: VPN açıkken Tunelux'un kendi tablosu yerel ağa giden ve oradan
gelen trafiği, hangi adresleri kullanırsa kullansın, IPv4'te de IPv6'da da keser; DHCP ve IPv6 komşu
bulma hariç. O ağdaki bir DNS sunucusu, ör. modem, de kesilir) ve *Her zaman izin ver* (ya da uyarının
yanındaki *İzin ver*); sonuncusu yardımcı servise şunları yaptırır:

- her yerel ağa kendi Ethernet/Wi-Fi kartından giden bir rota, kendine ait bir tabloda (7731),
  her VPN'in kurallarının önünde bir kuralla. Cihazların birbirini bulduğu adresler (224.0.0.x,
  239.255.255.250 ve 255.255.255.255) de aynı yoldan gider; böylece LocalSend diğer cihazlarını
  görür. *Her zaman izin ver*'i seçtiğinde ya da VPN'i açtığında LocalSend zaten açıksa yeniden başlat;
- Windscribe'ın ve WARP'ın güvenlik duvarına o ağlar ve adresler için, yalnızca o arayüzlerde izin
  kuralları. Gelen trafikte yalnızca bilgisayarının başlattığı bağlantıların yanıtları ve mDNS
  (yazıcıların bulunması için) içeri alınır; böylece bu duvarlar aynı ağdaki başkalarının (kafe
  Wi-Fi'si) bilgisayarına bağlantı açmasını önler.

LocalSend, KDE Connect ya da Syncthing gibi diğer cihazların sana bağlandığı programlar, Windscribe
ve WARP'ta bir şey daha ister: *Her zaman izin ver*'in altındaki *Bu ağdaki cihazlar bu bilgisayara
bağlanabilsin* kutusunu işaretle (varsayılan olarak kapalı). O zaman bu iki güvenlik duvarı yerel
ağdan gelen her şeyi geçirir ve VPN'siz olduğu gibi sisteminin kendi güvenlik duvarı (firewalld, ufw)
karar verir. WireGuard bağlantılarında böyle bir duvar yoktur; orada *Her zaman izin ver* yeter. Bunu
VPN'i açık olan her bilgisayarda yap.

*Her zaman izin ver* yalnızca tamamen 10.0.0.0/8, 172.16.0.0/12 ya da 192.168.0.0/16 içinde kalan
ağlara izin verir; böylece tuhaf, geniş bir alt ağ veren bir ağ genel adresleri VPN'in dışına
çıkaramaz. Güvenmediğin ağlarda bunun yerine *Engelle*'yi seç.

Geri kalan her şey yine VPN'den gider. Uzaktaki bir ağ aynı adresleri kullanıyorsa (ev
modemlerinde yaygın: iki 192.168.1.x ağı) yerel ağ kazanır. Evdeki yazıcıya dışarıdan ulaşmak
için evdeki kendi WireGuard sunucunu ya da bir Tailscale alt ağ yönlendiricisini kullan.

### WireGuard ve DNS

İçe aktarılan bağlantılar NetworkManager bağlantılarıdır; GNOME Ayarlar'da da görünürler ve
yönetici yetkisi olmadan açılıp kapatılabilirler. Tunelux her `.conf` dosyasının bir kopyasını
`~/.config/tunelux/wireguard/` klasöründe tutar (özel anahtar içerdiği için yalnızca sen okuyabilirsin).

Bir DNS seçtiğinde Tunelux:

1. sunucuları NetworkManager'da bağlantıya yazar; yönlendirme alanı `~.` ve DNS önceliği eksi
   olur, böylece tünel açıkken bütün sorgular bu sunuculara gider, normal ağının DNS'ine sızmaz;
2. sağlayıcı destekliyorsa DNS over TLS'i açar (`adres#sunucu-adı`), kendi VPN sunucunun DNS'i
   gibi düz sunucularda kapatır;
3. kayıtlı `.conf` dosyasının `DNS =` satırını yeniden yazar.

`.conf` dosyasındaki `PostUp`/`PreDown` satırları yok sayılır: NetworkManager bunları çalıştırmaz.
Dosyada böyle satırlar varsa Tunelux bunu söyler.

> **Düz sunucularda DNS over TLS neden kapatılıyor:** sistem her yerde DNS over TLS'i zorunlu
> tutuyorsa (`resolved.conf` içinde `DNSOverTLS=yes`; NextDNS kullananlarda yaygın), DNS sunucusu
> yalnızca düz DNS konuşan bir VPN hiçbir adı çözemez ve birkaç saniye sonra düşer. Tunelux her
> bağlantıya doğru kipi ayarlar, böylece bu olmaz.

### Üst çubuk göstergesi ve performans

GNOME eklentisinde hiç zamanlayıcı yok. Simgesi NetworkManager'ın kendi bildirimlerini izler (bir
tünel açılır ya da kapanır) ve `tunelux status` komutunu yalnızca menüsünü açtığında çalıştırır.
Birkaç saniyede bir komut çalıştıran eklentiler oyunlarda takılmaya yol açabilir; bu eklenti açmaz.

Kapsüldeki simgeler sade, genel simgelerdir (rüzgâr, kalkan); sahiplerinin tescilli markası olan
Windscribe ve WireGuard logoları değildir.

### KDE Plasma ve diğer masaüstleri

**KDE Plasma 6**'da paket bir panel bileşeni de kurar: panele sağ tıkla → *Bileşen Ekle…* →
**Tunelux**. GNOME'daki kapsülün aynısıdır: **[ ⏻ ][ WS ][ WG ][ CF ]** senin sıran, renklerin ve
görünümünle; ▾ ile açılan pencerede her bağlantı için bir aç/kapa düğmesi vardır. Bileşen panele
eklenince Tunelux'un tepsi simgesi kenara çekilir.

GNOME eklentisi gibi bileşen de zamanlayıcıyla hiçbir şey çalıştırmaz: küçük bir `ip monitor link`
çekirdek bir ağ arayüzü değişikliği bildirene kadar uyur; yalnızca o zaman (ya da pencere açılınca,
bir düğmeye basılınca) `tunelux status` bir kez çalışır. Gösterdiği her şey bu komuttan gelir; komut
VPN yuvalarını senin sıranla verir (`yuvalar`), bu yüzden yeni VPN'ler için bileşeni değiştirmek gerekmez.

Diğer masaüstlerinde pencere ve tepsi simgesi (StatusNotifierItem) olduğu gibi çalışır.

### Diğer VPN uygulamaları

Tunelux diğer VPN uygulamalarına dokunmaz: "aynı anda tek VPN" ayarı onların tünellerini kapatmaz.
Onları fark etmek için yalnızca `/sys/class/net` klasörünü okur ve biri açıksa pencerede ve üst çubuk
menüsünde uyarı gösterir.

### Başka bir VPN'in yanında Tailscale

Tailscale cihazları `100.64.0.0/10` aralığındaki adresleri kullanır. Bütün trafiği tünele gönderen
VPN'ler, Tailscale'inkilerden önce gelen yönlendirme kuralları ekler; Windscribe'ın firewall'ı da
kendi arayüzü dışındaki her şeyi engeller. `tunelux-tailscale-uyum` servisi:

- *Tailscale'in cihaz başına rotalarına (tablo 52)* giden bir yönlendirme kuralını diğer VPN'in
  kurallarının önünde tutar; bir VPN kendi kuralını öne eklerse onu yeniden öne alır;
- Windscribe'ın ve Cloudflare WARP'ın (`inet cloudflare-warp`) firewall'ına `tailscale0` arayüzü
  (ve Tailscale DNS'i, `100.100.100.100`) için izin kuralı ekler; kurallar baştan yazıldığında yine ekler.

Tablo 52'de yalnızca gerçek Tailscale cihazlarına giden rotalar vardır; başka hiçbir trafik
VPN'i atlamaz.

Aynı servis WARP'ın DNS'ini ve *VPN açıkken yerel ağ*'ı da yapar; her ayarın `/etc/tunelux` altında kendi
dosyası vardır (`tailscale-kapali`, `warp-dns`, `yerel`, `yerel-gelen`, `yerel-engel`), bu yüzden Tailscale uyumunu kapatmak
yalnızca Tailscale kurallarını kaldırır. Zamanlayıcıyla hiçbir şey çalıştırmaz: bir güvenlik
duvarı kuralı, ağ arayüzü, rota ya da yönlendirme kuralı değişene (`nft monitor`, `ip monitor`)
ya da Tunelux bir ayarı değiştirene kadar uyur; aksi hâlde en fazla 2 dakikada bir bakar.
Durdurmak için `sudo systemctl disable --now tunelux-tailscale-uyum`; durunca kuralları da kaldırılır.

> Kendi WireGuard sunucunun adres aralığını `100.64.0.0/10` dışında tut (`10.x.x.x` ya da
> `192.168.x.x` kullan), yoksa Tailscale ile çakışır.

## Komut satırı

```
tunelux                          Uygulamayı aç
tunelux status [--no-windscribe] VPN durumunu JSON olarak yaz
tunelux windscribe on [KONUM]    Windscribe'ı bağla (şehir, takma ad, ülke kodu ya da "best")
tunelux windscribe off           Windscribe bağlantısını kes
tunelux windscribe toggle        Kapalıysa bağla, açıksa kes
tunelux warp on|off|toggle       Cloudflare WARP'ı aç / kapat / tersine çevir
tunelux wg up AD                 Bir WireGuard bağlantısını aç
tunelux wg down AD               Bir WireGuard bağlantısını kapat
tunelux wg toggle [AD]           Bağlantıyı aç/kapat (verilmezse son kullanılan)
tunelux wg import DOSYA.conf     WireGuard bağlantısı ekle
tunelux on                       Son kullanılan VPN'i aç
tunelux off                      Bütün VPN'leri kapat
tunelux tray                     Üst çubuk simgesini göster
tunelux quit                     Pencereyi ve tepsi simgesini kapat (VPN'ler olduğu gibi kalır)
tunelux update                   Yeni sürüm var mı bak, varsa kurmayı öner
```

Sonucu masaüstü bildirimiyle görmek için `--notify` ekle (dash kısayolları bunu kullanır).

## Dosyalar

| Yol | Ne |
|---|---|
| `~/.config/tunelux/ayar.json` | Ayarlar ve her bağlantının DNS seçimi |
| `~/.config/tunelux/wireguard/*.conf` | İçe aktarılan bağlantıların kopyaları (izin 600) |
| `/usr/libexec/tunelux/tunelux-tailscale-uyum` | Tailscale uyum betiği |

## (Henüz) desteklenmeyenler

- Gizleme parametreli AmneziaWG bağlantıları (`Jc`, `S1`, `H1` …): NetworkManager bunları
  çalıştıramaz. AmneziaVPN'in düz WireGuard dışa aktarımları çalışır.
- Windscribe'ın kendi WireGuard sunucularının `.conf` dosyaları diğer WireGuard bağlantıları gibi
  çalışır; Tunelux'taki konum listesi ise yalnızca Windscribe uygulamasını yönetir.

## Lisans

MIT, bkz. [LICENSE](LICENSE).
