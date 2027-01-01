<p align="right"><b>🇹🇷 Türkçe</b> · <a href="README.md">🇬🇧 English</a></p>

<p align="center">
  <img src="docs/kapak.jpg" alt="Gece sarayı" width="100%">
</p>

<h1 align="center">OpenCode Failover Dashboard</h1>

<p align="center"><i>Model yalnızca gerçek bir kota hatasında değişir.</i></p>

<p align="center">
  <a href="https://github.com/balyiyen/opencode-failover-dashboard/releases/latest"><img alt="" src="https://img.shields.io/badge/Windows-EXE-0078D4?logo=windows&logoColor=white&style=flat-square"></a>
  <a href="https://github.com/balyiyen/opencode-failover-dashboard/releases/latest"><img alt="" src="https://img.shields.io/badge/Android-APK-3DDC84?logo=android&logoColor=white&style=flat-square"></a>
  <img alt="" src="https://img.shields.io/badge/yerel%20%C3%A7al%C4%B1%C5%9F%C4%B1r-c9a24a?style=flat-square">
</p>

<p align="center"><img src="docs/ayrac.svg" alt="" width="360"></p>

[OpenCode](https://opencode.ai) için yerel panel: sohbetlerinizdeki model **yalnızca kesin bir kota/limit hatası** doğrulandığında (HTTP 402/429 veya açık bir ücretsiz kullanım/kontör mesajı) otomatik olarak sıradaki çalışan modele geçer. Zaman aşımı, ağ kopması ve diğer sağlayıcı hataları modelinizi değiştirmez.

Her şey kendi makinenizde çalışır. Panel yalnızca yerel OpenCode sunucusuyla konuşur; verilerinizi üçüncü taraf bir servise asla göndermez.

![Panel görünümü](docs/dashboard.jpeg)

> **Durum:** deneysel. Kullandığı OpenCode HTTP API'si yukarıda hâlâ deneysel olarak işaretlendiği için OpenCode sürümleri arasında uç noktalar değişebilir.

## ✨ Özellikler

- 🔁 **Otomatik failover** – tüm son sohbetleri izler. Bir modelin kotası/limiti dolunca, o gün hata vermemiş sıradaki model boş bir oturumda test edilmeden doğrudan hataya düşen sohbete uygulanır (modeli elle seçmiş olsanız bile). Modelin limiti olup olmadığı o sohbetin yanıtıyla kesinleşir. Gönderim öncesi veya hata yokken modeliniz değiştirilmez; geçici/sunucu/iptal hatalarında yeni model "kota doldu" diye işaretlenmez.
- 📨 **Gerçek yeniden deneme, kopya değil** – kota/limit hatasında yanıtlanmamış son kullanıcı mesajı geri alınır (revert) ve yeni modelle yeniden gönderilir. Tamamlanmış mesajlar asla tekrar gönderilmez. Failover sürerken siz daha yeni bir mesaj gönderdiyseniz eski mesaj tekrar gönderilmez.
- 🖼️ **Medyaya duyarlı failover** – hata alan mesajda fotoğraf, ses veya video eki varsa sıradaki model yalnızca medya destekleyenlerden seçilir. Gönder tuşuna basmadan önce modeliniz değiştirilmez; önce manuel seçtiğiniz model denenir.
- 🏷️ **Kalite puanları, sabitleme ve otomatik sıralama** – her modelde 0–100 arası tahmini kodlama kalite puanı gösterilir. Sırayı sürükle-bırak ile değiştirebilir, 📌 ile sabitleyebilirsiniz; **Otomatik sırala** sabitlenenleri yerinde bırakıp diğerlerini puana göre dizer. İsteğe bağlı olarak kendi JSON puan kaynağınızı (URL) girip günlük otomatik sıralamayı açabilirsiniz.
- ✅ **Sohbette çalışan model "Çalışıyor" sayılır** – normal kullanımda yanıt veren model, ayrıca test edilmeyi beklemeden panelde çalışıyor olarak işaretlenir (o gün için kota kanıtı varsa bu kayıt korunur).
- 🧠 **Günlük kota sıfırlama** – hata/limit kayıtları güne bağlıdır: o gün için kayıt yoksa tüm modeller yeniden "limiti var" kabul edilir. O gün hata veren model atlanır; liste tamamen biterse günlük işaretler bir kez sıfırlanıp baştan denenir.
- ⚡ **Anında sıradaki model** – o gün hata kaydı olmayan model "limiti var" kabul edilir ve ayrı sohbette test edilmeden doğrudan uygulanır. Hata taraması ~3 sn'de bir çalışır; cooldown diğer sohbetlerdeki yeni hataları bekletmez.
- 🌐 **TR / EN arayüz** – panelin en üstündeki 🇹🇷/🇬🇧 butonları tüm görünür metinleri değiştirir; tercihiniz tarayıcıda saklanır. Hata etiketleri (kota, rate limit, API anahtarı, erişim, model yok, sunucu hatası, zaman aşımı) sade ve seçili dilde gösterilir.
- 🔎 **Arama ve akıllı filtre** – model veya sohbet arayın; sadece ücretsiz/medya destekleyen modelleri gösterin. 📊 Üstteki KPI şeridi ve geçiş zaman çizelgesi durumu bir bakışta verir.
- 📱 **Mobil düzen** – telefonda sekmeli gezinme, ▲/▼ veya ☰ ile sıralama, büyük dokunma alanları. 🌙/☀️ tema seçici ve kısa bildirimler (toast) de var; tercihler tarayıcıda saklanır. Panel varsayılan olarak sistem temasını izler; elle seçilen tema kapatıp açınca korunur.
- 🪟 **Masaüstü penceresi ve tepsi** – EXE kendi penceresini açar. Pencere kapatılınca uygulama sistem tepsisinde çalışmaya devam eder ve izleme sürer; yalnızca tepsi → **Çıkış** tamamen kapatır. Windows kapanırken/oturum kapanırken uygulama kapanmayı engellemez. Pencere son konumunda açılır, 15 saniye tıklama olmazsa ekranı kaplar (görev çubuğu görünür kalır) ve arka plan komutları konsol penceresi açmaz.
- 🚀 **Windows ile başlar** – EXE kendini Windows başlangıç listesine ekler. Görev Yöneticisi → Başlangıç'tan istediğiniz zaman devre dışı bırakabilirsiniz; uygulama bu seçime saygı duyar. İkinci kez açılırsa yeni pencere açmaz, mevcut pencereyi öne getirir.
- 📱 **Telefon/LAN erişimi (isteğe bağlı)** – `--lan` ile başlatınca panelden ağınızdaki başka cihazlar da açabilir.
- 📦 **Ek bağımlılık yok** – yalnızca Python standart kütüphanesi.
- 🔄 **Otomatik güncelleme** – Windows EXE açılıştan kısa süre sonra ve her saat başı yeni sürümü kontrol eder, sessizce indirip kurar ve kendini yeniden başlatır; panelde/tepside kısa bir "güncelleniyor" bildirimi görünür. Güncelleme penceresindeki **Otomatik güncelle** anahtarını kapatabilir ya da **Güncelleme** düğmesiyle tek tıkla güncelleyebilirsiniz. Telefon uygulamasındaki güncelleme penceresinden **PC'yi güncelle** ve **Telefonu güncelle** düğmeleriyle hem PC hem telefon uygulaması ayrı ayrı elle güncellenebilir; telefon düğmesi APK'yı indirip kurulum ekranını açar.
- 🔑 **API ekle (yeni)** – sol menüden **API ekle** sayfasını açın; yalnızca Base URL ve API anahtarını girin. Desteklenen sağlayıcıların model listesi `/models` ucundan otomatik çekilir ve seçtirilir (yazım hatası olmaz), isterseniz modeli elle yazabilirsiniz. **Kaydet**'e bastığınızda panel OpenCode'ta bir sohbet açar, sağlayıcıyı o sohbet üzerinden ayar dosyasına ekler, `selamün aleyküm, sen kimsin?` ile test eder ve sonucu gösterir. Test başarısız olursa aynı sohbette panelin son çalışan modeli hatanın sebebini ve çözümünü 1-2 cümleyle anlatır. Eklenen API'ler sağdaki listede görünür; **Test** ve **Sil** de sohbet üzerinden yapılır, iş bitince sohbet silinir.

![API ekle sayfası](docs/api-add.jpeg)

## Gereksinimler

- Windows 10/11
- Microsoft Edge WebView2 Runtime (Windows 10/11'de hazır gelir; yoksa panel otomatik olarak varsayılan tarayıcıda açılır, ek kurulum gerekmez; istenirse tepsideki **WebView2 kurulumu** ile kurulabilir)
- Python 3.10 veya daha yeni
- OpenCode masaüstü uygulaması (panel yerel OpenCode sunucusunu okur)

Yollar ve süreç yönetimi Windows'a özeldir. Çekirdek API mantığı taşınabilir olabilir ama kutudan çıktığı gibi desteklenmez.

## Hızlı başlangıç

1. OpenCode'u kurun ve başlatın. Yerel sunucu ve `~/.config/opencode/service.json` oluşması için en az bir sohbet açın.
2. Bu depoyu indirin veya klonlayın.
3. Çalıştırın:

   ```bat
   python opencode_dashboard.py
   ```

4. <http://localhost:8089> adresini açın.

### 🖱️ Tek tıkla Windows (EXE)

[Son sürüm EXE](https://github.com/balyiyen/opencode-failover-dashboard/releases/latest) dosyasını indirip **çift tıklayın**. Dosya adı sürümü içerir (ör. `OpenCode.Dashboard-1.6.2.exe`); aynı sürüm EXE'nin **Özellikler → Ayrıntılar** sekmesinde de yazar. Python kurulumu, komut satırı veya bağımlılık gerekmez; panel kendi penceresini açar, OpenCode kapalıysa onu da başlatır ve telefon erişimi (LAN) hazır gelir. Durum dosyası ve pencere konumu masaüstünde görünmez; `%LOCALAPPDATA%\OpenCodeDashboard` altında tutulur. Pencere kapatılınca uygulama tepside çalışmaya devam eder; tamamen kapatmak için tepsi → **Çıkış**.

Kaynak koddan yeniden derlemek isterseniz: `python -m PyInstaller "OpenCode Dashboard.spec"` (spec, sürümü `APP_VERSION` değerinden alır).

### 📲 Telefon (APK)

[Son sürüm APK](https://github.com/balyiyen/opencode-failover-dashboard/releases/latest) dosyasını telefona indirip açın; "Bilinmeyen kaynaklardan yükleme" izni verip kurun. İlk açılışta telefon aynı ağdaki PC panelini otomatik arar ve adresi kendisi kaydeder; PC'nin IP'si değişince de bağlantı hatasında yeniden tarayıp bulur. Menüdeki **Sunucuyu bul** ile elle de taratabilir, **Adres** ile adresi elle girebilirsiniz (örn. `http://192.168.1.50:8089`). PC'de dashboard'un açık ve aynı Wi-Fi'de olduğundan emin olun.

Telefon düzeninden görseller (390×844):

| Panel | Menü | Sohbetler |
|:---:|:---:|:---:|
| <img src="docs/android-home.png" width="230" alt="Telefon paneli"> | <img src="docs/android-menu.png" width="230" alt="Telefon menüsü"> | <img src="docs/android-chats.png" width="230" alt="Telefon sohbetler"> |

APK hata ayıklama anahtarıyla imzalıdır (Play Store için sürüm imzası gerekir). Kurulum istemiyorsanız panelde **📲 Telefondan aç** ile QR okutup tarayıcıdan **Ana ekrana ekle** de kullanabilirsiniz.

Panel OpenCode CLI'yı otomatik bulur:

1. `OPENCODE_CLI` ortam değişkeni
2. `%LOCALAPPDATA%\Programs\ai.opencode.desktop\resources\opencode-cli.exe`
3. `PATH` üzerindeki `opencode-cli`

Konsol penceresi olmadan başlatmak için `pythonw.exe`:

```bat
start "" pythonw opencode_dashboard.py
```

## 📖 Nasıl çalışır

1. İzleyici, yerel OpenCode sunucusunu (`http://127.0.0.1:<port>`) yoklar; oturum ve mesajları okur. `~/.config/opencode/service.json` içindeki Basic-auth şifresini kullanır; şifre yalnızca yerelde okunur, hiçbir yerde görüntülenmez veya iletilmez.
2. Hata algılandığında hataya düşen model işaretlenir ve sıradaki modeller boş bir geçici oturumda tek tek test edilir (düşük token maliyeti).
3. İlk çalışan model hataya düşen sohbete uygulanır. Son kullanıcı mesajı yanıtlanmamışsa geri alınır ve yeni modelle yeniden gönderilir.
4. Geçici test oturumları sonradan silinir. Yarım kalmış boş `dashboard-test` oturumları da açılışta ve her 5 dakikada bir temizlenir; yan menüde test sohbeti birikmez.

Panel yalnızca kendi oluşturduğu geçici oturumları siler; sohbetlerinizi silmez.

## Medya ve model seçimi

Panel mesaj gönderilirken modelinizi **değiştirmez**. Model yalnızca kesin bir kota/limit hatası doğrulandığında değişir; zaman aşımı, ağ kopması ve diğer hatalar manuel seçtiğiniz modeli değiştirmez.

Hata alan mesajda görsel/ses/video eki varsa failover yalnızca medya destekleyen modeller arasından seçim yapar. Seçilen model ekli mesajı yine kabul etmezse panel aynı çalışmada sıradaki medya destekleyen modele geçer; sizden işlem beklemez.

Failover sürerken elle başka bir model seçerseniz panel bu seçimi korur ve otomatik değişiklik yapmaz. Geçmiş bir tura ait eski hata, yeni gönderdiğiniz mesajın modelini asla değiştirmez.

## 🔒 Ağ erişimi ve güvenlik

- Panel varsayılan olarak yalnızca **127.0.0.1** dinler.
- Telefon/LAN erişimi için `--lan` (veya `DASHBOARD_HOST=0.0.0.0`) ile başlatın. Panelin **kimlik doğrulaması yoktur**; porta ulaşabilen herkes kontrol edebilir. Yalnızca güvendiğiniz özel ağda veya Tailscale gibi şifreli bir özel ağda kullanın; gerekirse port açmak için depodaki firewall betiğini kullanın (yerel ağ + yalnızca Tailscale `100.64.0.0/10`).
- **Uzaktan erişim — OpenTunnel (kurulum gerekmez):** EXE başlatıldığında panel kendini [OpenTunnel](https://opentunnel.xyz) üzerinden HTTPS ile yayınlar (resmi OpenCode mobil uygulamasının da kullandığı tünel). Sunucuda OpenCode mobil kullanılıyorsa mevcut tünel kimliği paylaşılır; yoksa ilk açılışta otomatik oluşturulur. Telefon modalindeki **İnternetten bağlan** bölümündeki QR/adres, rastgele rota adına ek olarak otomatik üretilen bir erişim token'ı (`?k=...`) içerir; token'sız tünel istekleri 403 ile reddedilir. Adres/QR bir kez telefon uygulamasına kaydedilir. Android uygulaması Wi-Fi'de paneli açtığında OpenTunnel adresini otomatik kaydeder; mobil veriye geçince Wi-Fi adresi yerine bu adresi kullanır (beyaz ekran beklemez). Başka bir telefona/arkadaşa bağlanmak için panelin telefon modalindeki OpenTunnel adresini kopyalayıp uygulamada **Adres** penceresine yapıştırmak yeterlidir; uygulamadaki **Adres nasıl alınır?** rehberi adım adım anlatır. Android uygulaması ayrıca panel açılmasa bile GitHub sürümlerini denetler: menüdeki **Uygulamayı güncelle** düğmesi ve açılışta otomatik güncelleme (yeni APK indirilip ekranın altında Android'in kendi kurulum penceresi açılır; oradaki **Güncelle** / **Yükle** düğmesine basmak yeterlidir) çalışır. `DASHBOARD_TUNNEL=0` ile kapatılabilir.
- **Uzaktan erişim — Tailscale (yedek):** Sunucuya/PC'ye ve telefona [Tailscale](https://tailscale.com/download) kurup aynı hesapla giriş yapın. Dashboard, Tailscale IP'sini otomatik algılar; telefon modalinde **Tailscale ile uzaktan** adresi ve QR'ı görünür. APK ilk açılışta veya bağlantı hatasında aynı Wi-Fi'ye ek olarak Tailscale ağını da tarayıp sunucuyu kendisi bulur. Port yönlendirme veya ücretli plan gerekmez (Tailscale Personal ücretsiz plan). Panel'i doğrudan internete açmayın.
- Telemetri, analitik veya dış istek yoktur. Tek ağ trafiği yerel OpenCode sunucusunadır.
- Kimlik bilgileri yerel OpenCode ayarlarından okunur; hiçbir şey koda gömülü değildir.
- Yerel durum dosyası sohbet ID'leri ve oturum bilgisi içerir. `.gitignore` içinde listelidir ve kesinlikle commit edilmemelidir.

## Yapılandırma

| Ayar | Varsayılan | Açıklama |
| --- | --- | --- |
| `--lan` | kapalı | Tüm arayüzleri dinle (telefon/LAN erişimi) |
| `DASHBOARD_HOST` | `127.0.0.1` | Dinleme adresini ez |
| `DASHBOARD_PUBLIC_URL` | boş | Telefon QR/adresinde gösterilecek özel adres (örn. `https://panel.alanadi.com`) |
| `DASHBOARD_TUNNEL` | açık | `0`/`false`/`off` ise OpenTunnel yayını başlatılmaz |
| `OPENCODE_CLI` | otomatik | OpenCode CLI çalıştırılabilir dosyasının yolu |

Port: `8089`.

## Dosyalar

| Dosya | Amaç |
| --- | --- |
| `opencode_dashboard.py` | Panel, izleyici, failover mantığı, web arayüzü |
| `OpenCode-Dashboard-Opener.bat` | Paneli ve OpenCode'u konsolsuz başlatır |
| `dashboard_firewall.bat` / `.ps1` | LAN erişimi için isteğe bağlı Windows Firewall kuralı |
| `LICENSE` | MIT lisansı |

## Sınırlamalar

- Model kalite puanları tahmindir, resmi benchmark değildir.
- Otomatik failover model testleri sırasında az miktarda token harcayabilir.
- OpenCode HTTP API'si deneyseldir ve değişebilir.
- Panel OpenCode'u kontrol eder; çalıştırmadan önce kodu inceleyin.

## 📄 Lisans

MIT. Bkz. [LICENSE](LICENSE).

<p align="center"><img src="docs/ayrac.svg" alt="" width="360"></p>

<p align="center">
  <b>balyiyen</b> · <a href="https://t.me/yeb_dbm">Telegram</a> · <a href="https://github.com/balyiyen?tab=repositories">Diğer araçlar</a>
</p>

<p align="center"><sub>Vibecoding ile geliştirildi.</sub></p>

<p align="center"><sub>Kapak fotoğrafı: Topkapı Sarayı Harem — <a href="https://commons.wikimedia.org/wiki/File:Topkapi_Palace_Harem_Interior_Rococo_Room.jpg">Emirrnk1</a>, <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a></sub></p>
