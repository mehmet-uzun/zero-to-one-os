## 9. F3 Marka ve iletişim platformu

F3, F2'deki konumlandırmayı adı, kalıcı tanımlayıcıları, ses kartını, görsel kimliği ve iletişim mimarisini taşıyan marka platformuna çevirir. Fazın kapısı K3 MARKA'dır. F3'te iki yan etkili iş vardır: trademark başvurusu (`legal_registration` kovası) ve domain ile handle edinimi (`tooling` kovası); ikisi de K3 sonrası yürütme alt workflow'unda, onay paketiyle ve insan tarafından yapılır. Marka metinleri yayına giderse G1 ayrıca uygulanır.

**Ortak kurallar**

| Kural | İçerik | Kaynak |
|---|---|---|
| Önce kapı, sonra ad | Hiçbir ad isim kapısının 5 adımı yeşil olmadan kullanılmaz (dosya adı, repo adı, landing dahil) | brd §1 (kural sentezi, orta güven) |
| Kalıcı tanımlayıcı nötr | Bundle ID, package name ve dizin slug'ı marka kararından bağımsız seçilir (9.2) | brd §2, tool §1 |
| Şirket kural paketi | Ses, rakam ve bölme kuralı `brand.entity` değerinden gelir (9.3 tablosu) | yapı kararı 13 |
| Yeni ses kartı onaylı | `brand.entity: new` ise ses kartı taslaktır; insan onayı olmadan hiçbir yayın metninde kullanılmaz | env §1.3; profil `brands[]` |
| Ödeme ve başvuru insanda | Agent trademark ve domain için onay paketi hazırlar (ne, nereye, tutar, kova, geri alma durumu); başvuru, satın alma ve hesap açma insan tarafından yapılır; ödemeden önce `UYARI (geri dönüşsüz)` | global İnsan kapıları; yapı kararı 12 |
| Ön arama hukuki görüş değildir | Agent'ın trademark ön araması çakışma sinyali verir; tescil edilebilirlik kararı ve başvuru metni için insan ya da vekil incelemesi gerekir (sentez) | env §1.6; hukuk yeteneği `slot:legal_review` |

### 9.1 İsim kapısı

**Ortak kural.** Her aday ad aşağıdaki beş adımdan geçer; bir adım kırmızıysa ad elenir. Sıra brd §1'deki agentic sıradır (kural sentezi, orta güven):

| # | Adım | Yeşil koşulu | Kanıt | Agent yetkisi |
|---|---|---|---|---|
| 1 | Mağaza ve kategori araması | Aynı ya da karıştırılabilir ad yok | Arama sorgusu + tarih + ilk 10 sonuç | Salt-okuma |
| 2 | Trademark ön araması (sınıf 9 ve 42) | Hedef pazar ofislerinde (USPTO, EUIPO, TÜRKPATENT) aynı ya da benzer kayıt yok | Ofis, sınıf, sorgu, tarih | Salt-okuma |
| 3 | Domain | .com, .app ya da .ai'dan en az biri alınabilir | Kayıt sorgusu çıktısı | Salt-okuma; satın alma insanda |
| 4 | Handle | TikTok, Instagram, X, YouTube, Reddit, Discord'da (dalın kanallarında) ad ya da kabul edilebilir varyantı boş | Profil URL kontrolü | Salt-okuma; hesap açma insanda |
| 5 | 30 karakter testi | Ad, mağaza ve dizin başlık alanında anlamını koruyor | Karakter sayımı | Deterministik |

Maliyet tablosu (`legal_registration` kovası; tutarlar başvuru anında resmi tarifeden yeniden okunur):

| Ofis | Ücret | Etiket ve kaynak |
|---|---|---|
| USPTO | Sınıf başına 350 USD base application (18 Ocak 2025'ten beri); ID Manual dışı serbest tanım +200 USD/sınıf, eksik bilgi +100 USD/sınıf, 1.000 karakteri aşan her 1.000 karakter +200 USD/sınıf | doğrulandı, [USPTO fee schedule](https://www.uspto.gov/learning-and-resources/fees-and-payment/uspto-fee-schedule), [Reed Smith](https://www.reedsmith.com/en/perspectives/2025/01/uspto-announces-trademark-fee-increases-effective) |
| EUIPO | Elektronik başvuru tek sınıf 850 EUR, 2. sınıf +50 EUR, 3. ve sonraki her sınıf +150 EUR | doğrulanmadı (EUIPO ücret sayfası doğrudan okunmadı), [Avusturya Patent Ofisi](https://www.patentamt.at/en/trademarks/apply-for-trademarks/international-trademark/eu-trademark) |
| TÜRKPATENT | 2026 tarifesi 31.12.2025 Resmî Gazete ile yürürlükte; tek sınıf başvuru tutarı için kaynaklar çelişkili, playbook'a sabit TL yazılmaz | doğrulanmadı (tutar), [Lexpera tebliğ kaydı](https://www.lexpera.com.tr/mevzuat/tebligler/turk-patent-ve-marka-kurumunca-2026-yilinda-uygulanacak-ucret-tarifesine-iliskin-teblig-bik-2) |

Karar kuralları: mal ve hizmet tanımı ID Manual'dan birebir seçilir (serbest metin maliyeti artırır; doğrulandı); ABD hedef pazardaysa başvuru lansmandan önce yapılır; AB hedefteyse ülke ülke yerine tek EUIPO başvurusu değerlendirilir; Türkiye ana pazarsa ilk başvuru TÜRKPATENT'e. Başvuru yapılmayacaksa gerekçesi `F3/isim-kapisi.md`'ye yazılır (K3 ölçütü).

**Dal C.** Adım 1 App Store ve Google Play araması (iTunes Search API, `slot:aso_metadata`). Adım 5: App Store adı 2-30 karakter, alt başlık en fazla 30 (doğrulandı, [App Store Connect: App information](https://developer.apple.com/help/app-store-connect/reference/app-information/)); Play başlığı 30 karakter. Play başlık, ikon ve geliştirici adında "#1" ya da "Best of Play" gibi sıralama ifadesi, "free for limited time" gibi fiyat ve promosyon dili, Play program atfı ("Editor's choice", "New"), emoji ve tekrarlı özel karakter yasaktır; ALL CAPS marka adı dışında kaçınılır (düzeltildi: "best" ve "free" tek başına değil, bu bağlamlarda yasak; [Play metadata politikası](https://support.google.com/googleplay/android-developer/answer/9898842?hl=en)). Marka adı kısa tutulur ve kalan karakterler kategori keyword'üne bırakılır ("Ad: fayda keyword'ü"; uzunluk önerisi 6-12 karakter, sentez). Sınıf 9 öncelikli.

**Dal B.** Adım 1 mağaza yerine kategori araması: web, review siteleri (G2, Capterra) ve AI asistanı cevabında kategori sorgusu (sentez). Sınıf 9 ve 42 birlikte. LinkedIn şirket sayfası adı adım 4'e eklenir.

**Dal T.** Adım 1: Claude dizini, ChatGPT plugin dizini, MCP registry ve hedef IDE ya da tarayıcı mağazası araması. Adım 5 yerine dizin limitleri: Claude'da ad 100, tek satır 200, açıklama 2.000 karakter, 1-5 kategori (doğrulandı, [Claude submission](https://claude.com/docs/connectors/building/submission)); ChatGPT'de ada "MCP" ya da "Plugin" eklenmez ([OpenAI guidelines](https://developers.openai.com/apps-sdk/app-submission-guidelines)). Adım 4'e GitHub organizasyon adı ve npm ya da PyPI paket adı eklenir.

### 9.2 Kalıcı tanımlayıcılar

**Ortak kural.** Değiştirilemeyen ya da değişince geçmişi kaybettiren tanımlayıcılara marka adı yazılmaz; nötr ters domain (ör. `com.sirket.app1`) kullanılır. Böylece rebrand yalnız görünen katmanı değiştirir (9.6).

| Tanımlayıcı | Kural | Etiket ve kaynak |
|---|---|---|
| iOS bundle ID | Build yüklendikten sonra değiştirilemez; rebrand'de aynı kalır, App Store ID ve puan mirası korunur | doğrulandı, [App Store Connect: App information](https://developer.apple.com/help/app-store-connect/reference/app-information/) |
| Android package name | Yayından sonra değiştirilemez; değişirse Play yeni app sayar, kullanıcı, yorum ve puan taşınmaz | doğrulanmadı (Google'ın kendi sayfası okunmadı; genel kabul gören kural olarak uygulanır, kapı ölçütü yalnız "marka adı içermiyor" kontrolüdür) |
| Claude dizin slug'ı | Yayımlandıktan sonra kalıcı | doğrulandı, [Claude submission](https://claude.com/docs/connectors/building/submission) |

**Dal C.** Bundle ID ve package name F3'te yazılır, F5'te proje iskeletine girer. Mevcut portföyde (Mod B) bu alanlarda marka adı varsa rebrand riski 9.6'da kayıt altına alınır (brd açık soru 8).

**Dal B.** Mobil istemci varsa C kuralı; web alt alan adları (app., api.) nötr tutulur. E-posta gönderim alt alanı F6'da ayrı seçilir (Bölüm 12.5).

**Dal T.** Dizin slug'ı marka kararıyla aynı ciddiyetle verilir; MCP sunucu adı ve paket adı (npm, PyPI) değişirse kurulum talimatları kırılır, bu yüzden kalıcı kabul edilir (sentez).

### 9.3 Marka platformu tek sayfa ve ses kartı

**Ortak kural.** Marka platformu tek sayfadır (`F3/marka-platformu.md`); içerik: konumlandırma cümlesi (8.1'deki değer önerisinden), 3 ses sıfatı + 3 yasak ifade, renk ve tipografi token'ları, maskot kararı. Bu yapı sentezdir; 2026'ya özgü birincil veri yoktur (brd §1). Token'lar F4'te DTCG token dosyasına aktarılır (Bölüm 10.7). Yasak ifadeler ürün anayasasının (8.3) yasak iddialarını içerir.

Ses kartı kaynağı `brand.entity` kural paketinden gelir:

| `brand.entity` türü | Ses kaynağı | Rakam kaynağı | Ek kural |
|---|---|---|---|
| Profildeki marka (`brands[]`) | Markanın ses kartı (`slot:brand_voice_card`); kart yolu profil `brands[]` kaydında | Kaynak linkli | Puanlama `slot:brand_voice_check`, eşik 8 |
| Karar kaydı tutan marka | Aynı ses kartları (ürün kartı katmanıyla) | Yalnız markanın karar kaydı dosyası; kamu metninde quarantine rakamı yok | Puanlama `slot:brand_voice_check`, eşik 8 |
| Ayrı kural paketli şirket | Diğer markaların ses kartları kullanılmaz | Kaynak linkli | Bölme kuralları ayrı dosyada |
| yeni | `slot:brand_voice_card` ile kart taslağı; gerçek örnek varsa `writing-voice-profile` ile kör test | Kaynak linkli | İnsan onayı (`state.brand.voice_card_approved`), sonra profil `brands[]` kaydı (insan yazar) |

**Dal C.** Ses, B2C kitle katmanında yazılır; karakter varsa karakterin kişiliği ses kartının parçasıdır ve push, onboarding ve paywall aynı kişiliği taşır (v1 §7.4 madde 3).

**Dal B.** Ses kartına B2B ve Investor kitle katmanları eklenir (çekirdek ses üstüne ürün ve kitle katmanı, env §2.2); kanıt ve sayı dili öndedir, yasak ifadeler listesine doğrulanmamış performans iddiası girer.

**Dal T.** Ses, tool açıklaması, hata mesajı ve dokümanda yaşar; ses kartına tool `title` adlandırma kuralı ve örnek prompt dili eklenir (8.2 T madde 4). Kısa, fiil öncelikli, host'un diliyle uyumlu.

### 9.4 Görsel kimlik, ikon, karakter

**Ortak kural.** Görsel kimlik, marka platformundaki token'ları, logo, uygulama ikonu ve favicon'u kapsar. İkon ve favicon boyutları `logo-icon-identity` yöntemiyle, her platformun güncel birincil dokümanından okunur; playbook'a sabit boyut listesi yazılmaz. Ücretli görsel üretim (logo ve görsel üretimi, `slot:image_generation`) `tooling` kovasından ve önce `budget.py` ile yapılır. AI ile üretilmiş görsellerin etiketlenmesi Bölüm 18.1'e tabidir.

Maskot kuralı: maskot yalnız bir retention mekaniğine bağlıysa yapılır (duygusal kanca); "süs" maskot yapılmaz (brd §1, sentez). Karakter tasarımının dört kuralı v1 §7.4 Finch modelindedir (bkz. Bölüm 10.9).

**Dal C.** İkon mağaza dönüşümünün parçasıdır: Play'de ikonda emoji, sıralama ve promosyon ifadesi yasaktır (9.1 Dal C); ikon varyantları F6'da PPO ile test edilir ve alternatif ikon testi sürüm planına bağlıdır (bkz. Bölüm 12.1).

**Dal B.** Görsel kimlik ürün kabuğu, landing, güvenlik ve Trust Center sayfası, satış sunumu arasında tek token setiyle tutarlı olur; maskot varsayılan olarak yoktur.

**Dal T.** Dizin listelemesi ikon ister; MCP App listelemesi için 3-5 PNG görsel, en az 1000 px gerekir (doğrulandı, [Claude submission](https://claude.com/docs/connectors/building/submission)). ChatGPT dizininde ekran görüntüsü yoktur, görsel yük örnek prompt'a kayar (8.2 T madde 4).

### 9.5 İletişim mimarisi

**Ortak kural.** Tek hikaye ilkesi: tüm kitlelere aynı gerçek, kitleye göre çerçeve (`slot:narrative_messaging`). İletişim mimarisi `F3/iletisim-mimarisi.md`'dir ve üç katman taşır:

| Katman | İçerik | Kural |
|---|---|---|
| Mesaj hiyerarşisi | 1 ana mesaj (değer önerisi), en çok 3 destek mesajı, her destek mesajı için kanıt noktası | Kanıtı olmayan destek mesajı yazılmaz; kanıt anayasanın rakam kaynağı kuralına uyar |
| Kitle katmanları | B2C, B2B, Investor (dala göre geçerli olanlar) | Kitle katmanı çekirdek sesin üstüne eklenir, sesi değiştirmez (9.3) |
| Kanal başına ton | Dalın ilk kanalı (8.5) ve lansman kanalları için ton ve format satırı | Kanal listesi Bölüm 13.2'deki lansman kanalları tablosundan gelir |

Sosyal kanıt kuralı: pazarlamada App Store puanı yalnız güncel puanı doğru yansıtıyorsa, yorum yalnız yazarın izniyle kullanılır (doğrulandı, [Apple ratings and reviews](https://developer.apple.com/app-store/ratings-and-reviews/)); Google Play açıklamasında isimsiz testimonial yasaktır ([Play metadata politikası](https://support.google.com/googleplay/android-developer/answer/9898842?hl=en)).

Marka ölçümüne bağ: iletişim mimarisi F9'daki marka satırlarının ölçtüğü şeyi tanımlar. GSC branded queries filtresi verisi Mart 2025'ten başlar, en fazla 16 ay geriye gider; sub-property ve düşük gösterimli sitelerde yoktur (düzeltildi: "geriye dönük değil" ifadesi yanlış; [Google Help](https://support.google.com/webmasters/answer/17011259?hl=en)). AI share of voice için Ahrefs Brand Radar metodolojisi referanstır ([Ahrefs](https://ahrefs.com/blog/brand-radar-methodology/)); ücretsiz yöntem (kategori için sabit 20 prompt, 4 asistan, ayda bir) sentezdir. Uygulama Bölüm 15.1'de.

**Dal C.** Ana kanal kısa video ve mağaza sayfasıdır; mesaj hiyerarşisi hook bankasına (Bölüm 12.6) ve mağaza alt başlığına aynı ana mesajla iner.

**Dal B.** Investor katmanı ve satış materyali aynı mesaj hiyerarşisini kullanır; ana mesaj Day One sayfalarında (kategori, karşılaştırma, güvenlik) aynı ifadeyle geçer (8.2 Dal B madde 4).

**Dal T.** Ana kanal doküman, README ve dizin açıklamasıdır; mesaj hiyerarşisi "ne yapar, hangi host'ta, nasıl bağlanır" sırasıyla yazılır.

### 9.6 Rebrand protokolü (Mod B)

Bu alt bölüm F3'ün Mod B notudur. Mod B'de F3 iki biçimde koşar: rebrand yoksa yalnız mevcut marka platformu ve ses kartı belgelenir (9.3 tablosuna göre); rebrand varsa aşağıdaki protokol uygulanır. Rebrand değerlendirmesi F2'de "konum değişir" kararı ya da teşhiste marka boyutu ≤ 1 ile açılır (8.6, Bölüm 7.8).

| # | Adım | Kural | Etiket ve kaynak |
|---|---|---|---|
| 1 | Kalıcı tanımlayıcı kontrolü | Bundle ID değişmez; rebrand bir sürüm güncellemesidir: iOS'ta ad yeni sürüm oluşturulduğunda ya da sürüm durumu izin verdiğinde değişir; ad, alt başlık, ikon, ekran görüntüsü ve keyword aynı sürümde değişir | doğrulandı, [App Store Connect: App information](https://developer.apple.com/help/app-store-connect/reference/app-information/) |
| 2 | Yeni ad isim kapısından geçer | 9.1'in 5 adımı yeni ad için tekrarlanır | 9.1 |
| 3 | Addaki keyword'lerin trafik payı | Mevcut addaki keyword'lerin arama kaynaklı kurulum payı ölçülür (ASC arama kaynağı, manuel export ya da `slot:aso_audit`) | brd §2 (kural); ölçüm verisi F1/raw |
| 4 | Eski adın korunması | Eski marka 1-2 sürüm alt başlıkta ya da açıklamada "eski adıyla X" olarak tutulur | sentez (brd §2) |
| 5 | Apple Ads marka koruması | Eski ve yeni marka keyword'ü 60 gün korunur (`ad_spend` kovası, `always_ask`) | sentez (brd §2) |
| 6 | iOS puan sıfırlama kararı | Apple terimi "overview rating"; sıfırlama tüm ülkeleri aynı anda etkiler, sürüm yayınlandıktan sonra geri alınamaz, yazılı yorumlar kalır. Kural: varsayılan sıfırlama yok; yalnız eski puan 4,0 altında ve yeni sürüm şikayet nedenini kesin çözdüyse sıfırlanır; öncesinde istem akışı hazır olur (365 günde en çok 3 istem) | düzeltildi (global, yeni URL), [Apple: reset overview rating](https://developer.apple.com/help/app-store-connect/monitor-ratings-and-reviews/reset-an-app-overview-rating/); istem sınırı doğrulandı, [Apple ratings and reviews](https://developer.apple.com/app-store/ratings-and-reviews/) |
| 7 | Google Play puanı | Sıfırlama yok; kullanıcının gördüğü puan yakın tarihli puanlara ağırlıklıdır, iyi sürümlerle toparlanır | doğrulandı, [Play Console Help](https://support.google.com/googleplay/android-developer/answer/138230) |
| 8 | Kullanıcı iletişim takvimi | Öneri sıra: 2 hafta önce in-app banner ve e-posta, sürüm notunda eski ad, ikon değişirse ilk açılışta tek ekran açıklama, eski domain'den 301, sosyal bio'da eski ad 90 gün. Birincil kaynak yok; kapı ölçütü değil, kontrol listesi | doğrulanmadı (uygulama kuralı) |
| 9 | 14. ve 28. gün kontrolü | Keyword sıra raporu ve dönüşüm karşılaştırması; düşüş varsa adım 4'teki eski ad korunması uzatılır | sentez (brd §2) |
| 10 | Mağaza gönderimi | Yeni metadata, ikon ve ekran görüntüleri G1 onay paketiyle hazırlanır; App Store Connect ve Play Console gönderimini insan yapar | kesinleşmiş karar; env §2.1 G1 |

Örnek vaka: ReelMeal ad değişikliği sonrası ABD dönüşümünün %0,19'dan %0,45'e çıktığı ve hedef keyword'de sıranın iyileştiği bildiriliyor (doğrulanmadı: tek geliştiricinin kendi verisi, [Sonar](https://trysonar.app/blog/reelmeal-app-title-case-study)); yalnız örnek, karar kuralı değil.

Erteleme kuralı: marka araması toplam kurulumun büyük kısmını oluşturuyorsa rebrand ertelenir (brd §2 karar kuralı, sentez); eşik ilk Mod B koşusunda (ilk gerçek app) kalibre edilir.

Relaunch bağı: ad değişikliği yeni arayüzle birlikte geliyorsa yeni arayüz opt-in beta ve staged rollout ile çıkar, özellik paritesi olmadan zorunlu geçiş yapılmaz (bkz. Bölüm 10.10).

**Dal B.** Rebrand'de mevcut müşteri sözleşmeleri, fatura üzerindeki ad ve marketplace listelemeleri güncellenir; müşteri bildirimi hesap yöneticisi üzerinden yapılır (sentez). **Dal T.** Dizin slug'ı kalıcıdır (9.2); rebrand yalnız görünen ad ve açıklamayı değiştirir, kurulum talimatı ve paket adı değişirse deprecation notu yayımlanır.

### 9.7 Operasyon kartı

<!-- appbuilder:katalog-alintisi faz=F3 kaynak=.appbuilder/workflow-catalog.json sha256=0b5335bf9bfa -->

Bu kart `.appbuilder/workflow-catalog.yaml` kataloğundan üretilmiş alıntıdır; bağlayıcı metin katalog ve kapı dosyasıdır. Adım listesi çalışma anında `python3 "{plugin_root}/scripts/catalog.py" steps --faz F3 --json` ile alınır.

| Alan | Değer |
|---|---|
| Faz | F3, Marka ve iletişim platformu |
| Olgunluk | `taslak` |
| Director | `appb-product-director` |
| Mod | A, B |
| Amaç | İsim kapısından geçmiş ad, nötr kalıcı tanımlayıcılar, brand.entity kural paketine uygun ses kartı, görsel kimlik ve iletişim mimarisini üretip K3 MARKA kapısından geçirmek; trademark ve domain işlerini onay paketiyle insana devretmek |
| Ön koşul | {"mod": {"A": {"kapi": "K2", "sonuc": "gec"}, "B": {"kapi": "K2", "not": "reentry_phase = F3 ya da F2 kararı rebrand değerlendirmesi açtıysa", "sonuc": "gec"}}} |
| Kapı | [K3](../../project-template/.appbuilder/gates/K3.md) |

| Alt workflow | Tür | Giriş kapısı | Adım | İş | Slot | Çıktı |
|---|---|---|---|---|---|---|
| F3-hazirlik | hazirlik |  | F3.1 | İsim adayları (en az 5) ve konumlandırmayla uyum gerekçesi | `brand_identity` | F3/isim-adaylari.md |
| F3-hazirlik | hazirlik |  | F3.2 | İsim kapısı 5 adım (salt-okuma), aday başına paralel | `name_check` | F3/isim-kapisi.md |
| F3-hazirlik | hazirlik |  | F3.3 | Kalıcı tanımlayıcılar: bundle ID, package name, dizin slug'ı, paket adları | `mobile_release` | F3/marka-platformu.md |
| F3-hazirlik | hazirlik |  | F3.4 | Marka platformu tek sayfa ve ses kartı (brand.entity kural paketi) | `brand_voice_card` | F3/marka-platformu.md, F3/ses-karti.md |
| F3-hazirlik | hazirlik |  | F3.5 | Görsel kimlik: token'lar, logo, ikon, favicon; maskot kararı | `brand_identity` | F3/gorsel-kimlik.md |
| F3-hazirlik | hazirlik |  | F3.6 | İletişim mimarisi: mesaj hiyerarşisi, kitle katmanları, kanal başına ton | `narrative_messaging` | F3/iletisim-mimarisi.md |
| F3-hazirlik | hazirlik |  | F3.7 | Mod B rebrand etki analizi (9.6 adım 3, 6, 7; erteleme kuralı) | `rebrand` | F3/rebrand-etki-analizi.md |
| F3-kapi | kapi |  | F3.8 | K3 kapı paketi + legal_registration ve tooling onay paketleri | `gate_package` | gates/K3-{date}.md, F3/onay-paketi-trademark.md, F3/onay-paketi-domain.md |
| F3-yurutme | yurutme | K3 | F3.9 | Trademark başvurusu ve ödemesi (insan) | `human_step_record` | F3/trademark-kaydi.md |
| F3-yurutme | yurutme | K3 | F3.10 | Domain satın alma ve handle edinimi (insan) | `human_step_record` | F3/varliklar.md |
| F3-yurutme | yurutme | K3 | F3.11 | Onaylı ses kartının kaydı (yeni markada profil brands[] kaydını insan yapar) | `brand_voice_card` | F3/ses-karti-kaydi.md |
| F3-yurutme | yurutme | K3 | F3.12 | Marka metinleri yayın paketi (duyuru, landing metni) ya da Mod B rebrand mağaza paketi | `content_pipeline` | F3/yayin-paketi-{date}.md |
| F3-yayin | yurutme | K3 | F3.13 | Onaylı paketin yayını; mağaza metadata gönderimi insan tarafından | `publish_handoff` | F3/yayin-kaydi-{date}.md |

<!-- /appbuilder:katalog-alintisi -->
