## 12. F6 Lansman hazırlığı: görünürlük, listeleme ve uyum

F6, K5 BUILD kapısı geçildikten sonra ürünün bulunacağı her yüzeyi (mağaza, web, AI asistanlar, tool dizinleri) ve lansmanı taşıyacak altyapıyı (uyum, lifecycle, destek, ölçüm, yerelleştirme, kreatif bankası) gönderime hazır hale getirir. Faz çıktısı paketlerdir; gönderim, yayın ve deploy bu fazın hazırlık alt workflow'unda yapılmaz. Çıktılar `{artifact_root}/<slug>/F6/` altına yazılır; kapı K6 HAZIR'dır (bkz. 12.10).

**Ortak kurallar**

| Kural | Açıklama | Kaynak |
|---|---|---|
| Paket hazırlanır, gönderimi insan yapar | Agent mağaza metadata'sı, CPP/CSL, creative asset, sürüm notu ve dizin listeleme paketini hazırlar; App Store Connect, Play Console ve dizin portallarına gönderimi onaylayan yapar. Paket onay paketi (`slot:approval_package`) olarak G1 onayına gider (metin, görsel, sürüm notu, kontrol listesi, geri alma notu) | insan kararı {date}; G1 tanımı (bkz. Bölüm 0.4) |
| Alt workflow sınırı | `F6-hazirlik` yan etkisizdir. Yan etkili her adım (gönderim, landing deploy, kalıcı veri bağlantısı) K6'dan sonra kendi yürütme alt workflow'unun ilk adımıdır; G1, G2, G4 yalnız bu sınırlarda yer alır | Tasarım kararı 5; RT 2 |
| Yüzeye göre uygulanır | 12.1 yalnız `product.surfaces` mobil içeriyorsa; 12.3 yalnız `surfaces` tool içeriyorsa ya da B'de entegrasyon varsa; 12.2, 12.4-12.8 her dalda | aso Etki 10; bkz. Bölüm 3.1 |
| Deterministik kontrol önce | Karakter limitleri, yasak ifadeler, locale kapsaması, DNS kayıtları script ya da kontrol listesiyle ölçülür; persona ve iddia uygunluğu ayrı bağlamda (appb-gate-reviewer) incelenir | Tasarım kararı 6 |
| Yasak iddia listesi tek kaynaktan | Mağaza, web ve kreatif metni `F2/anayasa.md`'deki yasak iddiaları (sağlık, kesinlik, garanti) ve `brand.entity` kural paketini okur; markaya ait rakamlar yalnız karar kaydından | Bölüm 8.3; Bölüm 21.6 |
| Ücretli veri önce bütçe | AppTweak, SEO veri aracı (slot:seo_geo), görsel ve video üretim araçları çağrısından önce `budget.py`; kova `tooling` | Bölüm 4.8 |
| Oturum devri | F6 işi birden çok oturuma bölünürse orkestratör devir kaydı yazar; yeni oturum `state.json` okunarak devam eder | Tasarım kararı 10; RT 3 |

**Dal özeti**

| Alt bölüm | Dal C | Dal B | Dal T |
|---|---|---|---|
| 12.1 Mağaza sistemi | Zorunlu (`surfaces` mobil) | Yalnız mobil istemci varsa | Yalnız mobil istemci varsa |
| 12.2 Web, SEO, GEO | v1 üçlü SEO; landing ve programatik sayfa | Birincil keşif kanalı: karşılaştırma, alternatif, entegrasyon, fiyat, güvenlik sayfaları, review siteleri | Doküman sitesi, llms.txt, örnek prompt ve tarif sayfaları |
| 12.3 Tool listeleme | Opsiyonel (connector varsa) | Entegrasyon marketplace'leri (Slack, HubSpot, M365) | Zorunlu; başvuru F5 başında açılır (`start_after`), F6'da paket tamamlanır |
| 12.4 Uyum | Mağaza politikası, abonelik, gizlilik, AI etiketi | + DPA, EU Data Act, güvenlik sayfası | + dizin politikaları, listing'de monetizasyon beyanı |
| 12.5 Lifecycle | Push + in-app + e-posta | E-posta (transactional + lifecycle), in-app | E-posta, hata bildirimi, changelog |
| 12.6 Kreatif bankası | Hook bankası + mağaza kreatifi | Vaka, teknik doküman, webinar kanıt varlıkları | Örnek prompt seti, demo GIF/video, README |
| 12.7 Ölçüm hazırlığı | ASC/Play/RevenueCat export şablonu | Ürün analitiği, GSC, CRM | Plugin Usage, connector sağlığı, Langfuse |
| 12.8 Yerelleştirme | Mağaza locale + uygulama içi metin | Uygulama + yasal metin + satış materyali | Tool açıklaması + doküman |

### 12.1 Mağaza sistemi (ASO 2026)

Yalnız `product.surfaces` ios ya da android içeriyorsa uygulanır. v1 §9.7'deki App Store satırı (bkz. 12.2) bu alt bölümle genişler. Birincil yetenek `slot:aso_metadata`; limit kontrolü deterministik, keyword seçimi `lead` kademesinde.

**Apple App Store metadata limitleri ve kuralları**

| Alan | Limit / 2026 kuralı | Karar kuralı | Kanıt | Kaynak |
|---|---|---|---|---|
| App name | 2-30 karakter | Ad = marka + 1 ana keyword; 30'u doldur. Ad yeni sürüm oluşturulduğunda değiştirilebilir | doğrulandı | [Apple Product Page](https://developer.apple.com/app-store/product-page/), [ASC App information](https://developer.apple.com/help/app-store-connect/reference/app-information/) |
| Subtitle | 30 karakter | İkinci en güçlü keyword yuvası: fayda cümlesi + keyword | doğrulandı | [Apple Product Page](https://developer.apple.com/app-store/product-page/) |
| Keyword alanı | 100 karakter, virgülle, boşluksuz; çoğul tekrar, kategori adı, "app" kaçınılacak; rakip uygulama adı kullanılmaz, uygunsuz keyword ret sebebi | Ad ve subtitle'daki kelime tekrar edilmez; rakip ve marka adı yok | doğrulandı | [Apple Product Page](https://developer.apple.com/app-store/product-page/) |
| Promotional text | 170 karakter; sürüm göndermeden değişir; aramaya etkisi yok | Kampanya, sezon, sosyal kanıt; keyword koyma | doğrulandı | [Apple Product Page](https://developer.apple.com/app-store/product-page/) |
| Açıklama | Ürün sayfası rehberi limit belirtmiyor; ilk cümle "more" öncesi görünür. Apple'ın açıklamayı indekslemediği vendor gözlemi | İlk cümle = değer önerisi (Bölüm 8.1); keyword için açıklamaya güvenme | doğrulandı (görünürlük), doğrulanmadı (indekslememe) | [Apple Product Page](https://developer.apple.com/app-store/product-page/), [Appfigures 2025](https://appfigures.com/resources/guides/app-store-algorithm-update-2025) |
| IAP adı ve açıklaması | Ad 35, açıklama 55 karakter; iki bölümde toplam en çok 20 öğe görünür | IAP adları ürün sayfasında görünür: fayda dili | doğrulandı | [Apple Product Page](https://developer.apple.com/app-store/product-page/) |
| Screenshot | Cihaz boyutu başına en çok 10; preview yoksa ilk 1-3 kare arama sonucunda görünür; iPhone tabanı 1320×2868 portre (ayrıca 1290×2796, 1260×2736), .jpg/.png, alfa yok | İlk 3 kare = kanca, aha, sosyal kanıt; tasarım tabanı 1320×2868 | doğrulandı | [ASC screenshot specs](https://developer.apple.com/help/app-store-connect/reference/screenshot-specifications) |
| Screenshot caption | Caption keyword'ünün sıralamaya katkısı gözlendi, mekanizma Apple tarafından doğrulanmadı; kontrollü testte 64 ifadeden 1'i | Caption'ı keyword setiyle hizala, keyword kaynağı sayma; karar kuralı değil | doğrulanmadı | [Appfigures 2025](https://appfigures.com/resources/guides/app-store-algorithm-update-2025) |
| Yeni cihaz | Nisan 2027'den itibaren iPhone Duo screenshot'ı zorunlu | Kreatif şablon listesine iPhone Duo eklenir | doğrulandı | [Apple What's New](https://developer.apple.com/app-store/whats-new/) |
| App preview | En çok 3, her biri en çok 30 sn, sessiz otomatik oynar | İlk 3 sn sessiz kanca, cihaz içi görüntü | doğrulandı | [Apple Product Page](https://developer.apple.com/app-store/product-page/) |
| Bundle ID | Build yüklendikten sonra değişmez | Bundle ID ve package name'e marka yazılmaz (bkz. Bölüm 9.2) | doğrulandı | [ASC App information](https://developer.apple.com/help/app-store-connect/reference/app-information/) |

**Google Play metadata limitleri ve kuralları**

| Alan | Limit / 2026 kuralı | Karar kuralı | Kanıt | Kaynak |
|---|---|---|---|---|
| Ad | 30 karakter | Marka + ana keyword | doğrulandı | [Play limits](https://support.google.com/googleplay/android-developer/answer/9859152) |
| Kısa açıklama | 80 karakter | Play'de deneyle test edilebilir (Apple'da metin test edilemez) | doğrulandı | [Play limits](https://support.google.com/googleplay/android-developer/answer/9859152) |
| Uzun açıklama | 4.000 karakter; Play'in indekslediği vendor gözlemi | Keyword doğal cümlede 3-5 kez; keyword bloğu yok | doğrulandı (limit); doğrulanmadı, orta güven (indeks) | [Play limits](https://support.google.com/googleplay/android-developer/answer/9859152) |
| Başlık, ikon, geliştirici adı | Yasak: emoji, tekrarlı özel karakter, "#1" ve "Best of Play", "App of the year", "Popular" gibi sıralama/performans ifadesi, "free for limited time" gibi fiyat/promosyon dili, "Editor's choice" ve "New" gibi Play program atfı. ALL CAPS marka adı değilse kaçınılır. "best" ve "free" tek başına değil, aldatıcı iddia ve promosyon bağlamında yasak | Başlık ve ikonda sıralama, fiyat, promosyon ifadesi yok | düzeltildi | [Play metadata policy](https://support.google.com/googleplay/android-developer/answer/9898842?hl=en) |
| Açıklama içeriği | Tekrarlı ya da ilgisiz keyword yasak; atıfsız veya anonim kullanıcı yorumu yasak | Açıklamada keyword listesi ve isimsiz testimonial yok | doğrulandı | [Play metadata policy](https://support.google.com/googleplay/android-developer/answer/9898842?hl=en) |
| Puan | Kullanıcının gördüğü puan yakın tarihli puanlara ağırlıklı; yeni sürümle sıfırlanmaz | Play'de rebrand ya da relaunch puanı sıfırlamaz; düzeltme sürümü + yanıt kampanyası (bkz. 13.6) | doğrulandı | [Play Console Help: ratings](https://support.google.com/googleplay/android-developer/answer/138230) |

**Keyword haritası (adım sırası, C dalı varsayılanı)**

1. Keyword seti S9 pazarları ve dil başına ayrı araştırılır (TR araştırması EN'den çevrilmez); kaynak `aso-mobil/aso-keyword-researcher` ve iTunes Search API.
2. Set kümelere bölünür; her küme bir CPP (iOS) ve bir CSL'ye (Play) eşlenir; Apple Ads ad group'ları aynı kümelere bağlanır (bkz. Bölüm 14.1).
3. Yuva dağıtımı: ana keyword ad'da, ikinci küme subtitle'da, kalan terimler 100 karakterde, ek locale'ler ikinci keyword alanı (bkz. 12.8).
4. Keyword kombinasyonu CPP'ler arasında çakışmaz (her kombinasyon tek CPP'ye ait olur).
5. Deterministik kontrol: limitler, tekrar, yasak ifade, rakip adı; sonuç `F6/aso-paketi.md` kontrol tablosu.

**Custom Product Pages, CSL ve test yüzeyleri**

| Konu | 2026 durumu | Karar kuralı | Kanıt | Kaynak |
|---|---|---|---|---|
| CPP sayısı | Uygulama başına 70 ek sayfa (35'ten 70'e geçiş tarihi yalnız vendor kaynağında) | Persona, kanal ve keyword kümesi başına bir CPP; pratikte 5-15 | doğrulandı (sayı) | [Apple CPP](https://developer.apple.com/app-store/custom-product-pages/), [Adapty](https://adapty.io/blog/custom-product-pages-app-store/) |
| CPP organik arama | Keyword atanan CPP o aramada varsayılan sayfa yerine görünür; her keyword kombinasyonu tek CPP'ye özgü | Keyword alanını önce CPP'lere haritala, çakışma bırakma | doğrulandı | [Apple CPP](https://developer.apple.com/app-store/custom-product-pages/) |
| CPP locale kısıtı | Tek uygulayıcı testine göre organik CPP yalnız locale ve cihaz dili eşleşince görünüyor | İlk CPP'leri birincil locale keyword'leriyle kur; diğerlerini kendi deneyinle test et; karar kuralı değil | doğrulanmadı | [MobileAction özet](https://www.mobileaction.co/?p=14101) |
| CPP deep link | CPP başına deep link, iOS/iPadOS 18+ | Her CPP o vaadin ekranına açılır (onboarding atlamalı) | doğrulandı | [Apple CPP](https://developer.apple.com/app-store/custom-product-pages/) |
| CPP etkisi | Apple: CPP'ye yönlendirmede ortalama +2,5 puan dönüşüm (varsayılan %1,6). Adapty: keyword eşleşmeli CPP ile %23 daha çok indirme (tek vendor) | Apple Ads'te her tema ad group'una CPP bağla; varsayılan sayfayla kampanya açma | doğrulandı (Apple ortalaması); doğrulandı, orta güven (Adapty, tek vendor) | [Apple CPP](https://developer.apple.com/app-store/custom-product-pages/), [Adapty](https://adapty.io/blog/custom-product-pages-app-store/) |
| CPP incelemesi | CPP metadata'sı sürümden bağımsız review'a gider; ASC API ile otomatikleşebilir | v2.0'da gönderimi insan yapar; ASC API yolu yok (mağaza API anahtarları agent tarafından okunmaz) | doğrulandı | [Apple CPP](https://developer.apple.com/app-store/custom-product-pages/) |
| PPO | Aynı anda 1 test, en çok 3 treatment, en uzun 90 gün; başladıktan sonra değişmez; alternatif ikon yoksa sürümden bağımsız review | Tek değişken (önce ilk 3 screenshot); ikon testi sürüm planına bağlanır | doğrulandı | [Apple PPO](https://developer.apple.com/app-store/product-page-optimization/), [ASC Help](https://developer.apple.com/help/app-store-connect/create-product-page-optimization-tests/create-a-test) |
| Product page preview | PPO ve CPP'leri cihaz, yön, dil ve Dark Mode'da gönderim öncesi gösterir | Gönderim öncesi zorunlu görsel QA adımı | doğrulandı | [Apple What's New](https://developer.apple.com/app-store/whats-new/) |
| Play CSL | 50 custom store listing; ülke, ön kayıt, URL, "win back inactive users" ve keyword hedefleme; Gemini önerisi. "Bir ülke aynı anda tek CSL" ikincil kaynakta | Apple CPP kümelerini CSL'ye aynala | doğrulandı (50, hedefleme), doğrulanmadı (tek ülke kuralı) | [Play CSL](https://google.play/business/customstorelistings/), [AppTweak](https://www.apptweak.com/en/aso-blog/custom-store-listings) |
| Play store listing experiments | Aynı anda 1 default graphics ya da 5'e kadar yerelleştirilmiş deney, deney başına 2 varyant + mevcut (ikincil) | Kısa açıklamayı Play'de test et; limitleri Play Console'da gör | doğrulanmadı (limitler) | [Vmobify](https://vmobify.com/blog/google-play-store-listing-experiments) |

**Yeni kreatif yüzeyler, etkinlikler ve AI yüzeyleri**

| Konu | 2026 durumu | Karar kuralı | Kanıt | Kaynak |
|---|---|---|---|---|
| Product Page Header ve arama kreatifi (WWDC26) | Ürün sayfası üstünde ayrı görsel/video alanı ve arama sonucunda görsel/video; iOS/iPadOS 27; varlıklar sürümden bağımsız onaylanır, onay sonrası ek review'sız değişir; CPP ve In-App Event'te yeniden kullanılır | Kreatif üretimi sürüm döngüsünden ayrılır; arama kreatifi ayrı brief | doğrulandı | [WWDC26 205](https://developer.apple.com/videos/play/wwdc2026/205/) |
| Creative asset spesifikasyonu | 3:2; 1920×1280 ile 3840×2560 px; video 5-30 sn, 30/60 fps, ses çalmaz; fiyat, teklif, sıralama, ödül iddiası, IAP tanıtımı yasak; metin storefront dilinde | Video sessiz anlaşılır; ekrandaki metin yerelleştirilir | doğrulandı | [Apple Ads creative assets](https://ads.apple.com/app-store/h/help/design-your-own-ads-with-creative-assets) |
| Creative asset erişim kapsamı | Vendorlara göre önce İngilizce ve sınırlı uygulama; Apple Ads tarafında "Coming soon" | Erişim ASC'de kontrol edilir; yoksa klasik screenshot seti korunur; K6'da erişim satırı | doğrulanmadı (kapsam) | [Adapty WWDC26](https://adapty.io/blog/wwdc26-summary-app-developers/) |
| Birleşik gönderim | IAP; In-App Event, CPP ve PPO ile tek gönderimde paketlenir | Lansman paketi: IAP + event + CPP tek submission | doğrulandı | [Apple What's New](https://developer.apple.com/app-store/whats-new/) |
| In-App Events | ASC'de 15 onaylı, mağazada 10 yayında; etkinlik en çok 31 gün; başlangıçtan en çok 14 gün önce tanıtılabilir; ad 30, kısa açıklama 50, uzun 120 karakter; 7 rozet; kart 16:9, detay 9:16 | Retention mekaniği aylık event'e çevrilir (challenge, yeni sezon); tanıtım süresi sabit 14 gün değil, en çok 14 gün | düzeltildi | [Apple In-App Events](https://developer.apple.com/app-store/in-app-events/) |
| Play Promotional content | Teklif, etkinlik, büyük güncelleme kartları; "premium growth tools" uygunluğuna bağlı; kaynaklar 2023-2024 | Uygunsa In-App Events takvimi Play'e aynalanır; uygunluk Play Console'da doğrulanır | doğrulanmadı (2026 uygunluk) | [Play Promotional content](https://play.google.com/console/about/programs/liveopsbeta/) |
| App Store Tags | Metadata + AI + insan kürasyonu; yalnız en_US metadata'sından üretilir, yalnız ABD'de görünür; geliştirici tag'leri kaldırabilir (deselect), ekleme seçeneği belgelenmemiş; hepsini kaldırmak keşfi etkileyebilir | en_US metadata'yı tag üretecek netlikte yaz; yanlış tag'i kaldır, hepsini kaldırma; Tags aylık kontrol listesinde | düzeltildi | [ASC Help Tags](https://developer.apple.com/help/app-store-connect/manage-app-information/manage-app-tags) |
| Apple AI yorum özetleri | LLM ile üretilir; ABD + 8 storefront (AU, CA, IN, IE, NZ, SG, ZA, UK), İngilizce, aşamalı | Yorum metni ürün sayfası içeriğidir: istemi aha anına koy, olumsuz temayı sürüm notunda çöz (bkz. 13.6) | doğrulandı | [Apple Ratings and reviews](https://developer.apple.com/app-store/ratings-and-reviews/) |
| Play AI yorum özetleri ve Ask Play | Gemini tabanlı "Users are saying" özeti; Ask Play; Gemini uygulamasından Play keşfi (ikincil) | Uzun açıklama ve yorum LLM kaynağıdır: özellik ve kullanım senaryosunu açık yaz, keyword doldurma yok | doğrulanmadı (orta güven); yön, karar kuralı değil | [9to5Google](https://9to5google.com/2026/06/26/gemini-google-play-store/) |
| Retention'ın sıralama etkisi | Vendorlar D7/D30'un sıralamaya girdiğini iddia ediyor; Apple doğrulamadı | Karar kuralı yapılmaz | doğrulanmadı | [Adapty WWDC26](https://adapty.io/blog/wwdc26-summary-app-developers/) |
| Ek locale indeksleme | Apple sayfası açıkça yazmıyor; vendorlar ek locale keyword'lerinin o storefront'ta indekslendiğini raporluyor | Ek locale'de ana locale kelimesini tekrar etme; etkiyi ana pazar sıralamasında izle | doğrulanmadı | [MobileAction](https://www.mobileaction.co/blog/app-store-cross-localization/) |

**Ratings istem kuralları (iki platform ayrı yazılır)**

| Platform | Kural | Karar kuralı | Kanıt | Kaynak |
|---|---|---|---|---|
| iOS SKStoreReviewController | 365 günde en çok 3 sistem istemi; sistem gösterip göstermemeye kendi karar verir | Üç istem anı F4 onboarding ve retention planına yazılır (bkz. 13.6) | doğrulandı | [Apple Ratings and reviews](https://developer.apple.com/app-store/ratings-and-reviews/) |
| Android In-App Review API | Kota gizli; kısa aralıkta tekrar çağrı dialog göstermeyebilir; öncesinde "beğendin mi / 5 yıldız verir misin" sorusu yasak; butonla tetikleme önerilmez; kart üstüne overlay yok | "Mutlu musun" ön filtresi Play'de kullanılmaz | doğrulandı | [Android In-App Review](https://developer.android.com/guide/playcore/in-app-review) |
| Pazarlamada puan | Apple: puan güncel puanı doğru yansıtıyorsa, yorum yalnız yazarın izniyle; Play açıklamasında atıfsız yorum yasak | Paywall ve reklamda yalnız güncel puan + izinli alıntı | doğrulandı | [Apple Ratings and reviews](https://developer.apple.com/app-store/ratings-and-reviews/), [Play metadata policy](https://support.google.com/googleplay/android-developer/answer/9898842?hl=en) |

**Ölçüm ve araç kademesi**

| Konu | Durum | Karar kuralı | Kanıt | Kaynak |
|---|---|---|---|---|
| ASC Analytics | 100+ metrik, kohort, 7 filtre, iki abonelik raporu; peer benchmark: download-to-paid ve proceeds per download (differential privacy) | K7 ve F9 tablosuna "download-to-paid, peer medyanı" satırı; RPD ile karşılaştır | doğrulandı (içerik) | [Apple Analytics](https://developer.apple.com/app-store-connect/analytics) |
| CPP ve event ölçümü | CPP başına impression, indirme, dönüşüm, retention, paying user başı gelir; event başına impression, açılış, bildirim opt-in | CPP yalnız CVR ile değil retention ve proceeds ile seçilir | doğrulandı | [Apple CPP](https://developer.apple.com/app-store/custom-product-pages/), [Apple In-App Events](https://developer.apple.com/app-store/in-app-events/) |
| Play acquisition | Ülke, dil, store listing, install state, arama terimi ve UTM kırılımı | Play arama terimi raporu = gerçek keyword verisi; haftalık manuel export | doğrulandı | [Play acquisition reporting](https://play.google.com/console/about/stats/) |
| Sales and Trends geçişi | App Store Analytics'e taşınıyor, 2027'de kapanacağı tek vendor kaynağında | Raporlama otomasyonu Analytics Reports API'ye göre tasarlanır (bkz. Bölüm 17); kapanış tarihi karar kuralı değil | doğrulanmadı (tarih) | [Adapty WWDC26](https://adapty.io/blog/wwdc26-summary-app-developers/) |
| iTunes Search API | Yaklaşık 20 çağrı/dk (değişebilir), limit 1-200; popülerlik/hacim vermez | 0-1.000 indirme: ücretsiz rank takibi (`slot:aso_audit` deseni) | doğrulandı | [Apple Search API](https://performance-partners.apple.com/search-api) |
| Astro | 9 USD/ay ya da 108 USD/yıl, yalnız iOS, Apple Ads popülerlik değeri | Tek iOS app başlangıcında en ucuz keyword aracı (`tooling`) | doğrulanmadı (orta güven); yön, karar kuralı değil | [Sonar](https://trysonar.app/blog/apptweak-pricing.md) |
| AppTweak | Essential 79 EUR/ay, Grow 249, Grow Plus 499; gösterilen aylık fiyatlar yıllık faturalama karşılığı (Essential 949 EUR/yıl) | 1.000+ indirme, çok pazar + Play gerekiyorsa; `budget.py` ile | düzeltildi | [AppTweak pricing](https://www.apptweak.com/en/pricing) |
| MobileAction, Appfigures | Fiyatlar kaynaklar arasında tutarsız | Satın almadan önce vendor sayfası | doğrulanmadı | [AppSprint](https://appsprint.app/blog/best-aso-tools) |

**Dal C.** Tüm tablolar zorunlu. Çıktı `F6/aso-paketi.md`: keyword haritası, locale başına metadata, CPP/CSL listesi ve deep link'leri, screenshot ve preview brief'i, In-App Event takvimi (ilk 3 ay), istem anları, deterministik kontrol tablosu.

**Dal B.** Yalnız mobil istemci varsa; organizasyona satılan app 3.1.3(c) ile IAP'siz erişim verir (bkz. Bölüm 16.7). Metadata ekip ve iş akışı dilini kullanır; CPP sayısı 1-3 ile sınırlı tutulur (sentez).

**Dal T.** Yalnız mobil istemci varsa. App Store 4.2: yeniden paketlenmiş web sitesi "app benzeri" değilse mağazaya ait değildir; native değer (bildirim, widget, App Intent, on-device AI) yoksa mobil listeleme açılmaz ([App Store Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)).

### 12.2 Web, SEO ve GEO

**Dal C (v1 §9.7, aynen).**

**v1 §9.7 Üçlü SEO: aynı keyword, üç yüzey**

| Yüzey | 2026 durumu | Uygulama |
| --- | --- | --- |
| Google (programmatic SEO) | AI Overview'lu sorgularda tıklama %15'ten %8'e (Pew); ABD zero-click %68 (SparkToro 2026); 1. sıra CTR AI Overview'lu keyword'lerde \~%35 düşük (Ahrefs) | 50-100 sayfa hâlâ yapılır ama beklenen getiri 2023'ün yarısı; sayfalar aynı zamanda ChatGPT/Perplexity'nin alıntıladığı kaynak olmalı ([Pew](https://www.pewresearch.org/short-reads/2025/07/22/google-users-are-less-likely-to-click-on-links-when-an-ai-summary-appears-in-the-results/), [Ahrefs](https://ahrefs.com/blog/ai-overviews-reduce-clicks/)) |
| TikTok / Instagram arama | Creator Search Insights ve Keyword Insights resmi araçlar | On-screen text, caption, hashtag, konuşulan script aynı keyword ([TikTok](https://newsroom.tiktok.com/creator-search-insights?lang=en)) |
| App Store arama | Çoklu sponsorlu slot (Mart 2026'dan itibaren tüm pazarlar); LLM üretimi App Store Tags (iOS 26) | Keyword seti + Apple Ads (Bölüm 10); tag'leri kontrol et ([Apple Ads](https://ads.apple.com/app-store/help/ad-placements/0082-search-results)) |
| AI asistanlar (GEO) | ChatGPT referansları web trafiğinin %0,32'si (Mayıs 2026); AI'da anılma ile organik trafik korelasyonu Perplexity 0,66, ChatGPT 0,33 (Ahrefs) | Marka araması ve Reddit/Wikipedia'da varlık; ChatGPT Apps listesi deneysel |

v2 notları: tablodaki "Bölüm 10" v2'de Bölüm 14.1'dir; App Store satırının ayrıntısı 12.1'dedir. "ChatGPT Apps listesi" ifadesi düzeltildi: dizin artık ChatGPT ve Codex'in ortak plugin dizinidir ([OpenAI submission guidelines](https://developers.openai.com/apps-sdk/app-submission-guidelines)); geçişin 9 Temmuz 2026 tarihi (doğrulanmadı). Programatik sayfa hattı `slot:seo_geo`, landing metni `slot:narrative_messaging`.

**Dal B: B2B GEO birinci kanaldır.**

| Bulgu | Rakam | Karar kuralı | Kanıt | Kaynak |
|---|---|---|---|---|
| AI chatbot ile başlama | B2B yazılım alıcılarının %51'i araştırmaya Google'dan çok AI chatbot ile başlıyor (2025: %29) | Karşılaştırma, alternatif, entegrasyon, fiyat ve güvenlik sayfaları LLM'in alıntılayacağı yapıda yazılır | doğrulandı | [G2 The Answer Economy](https://company.g2.com/news/g2-research-the-answer-economy) |
| Shortlist etkisi | %69 chatbot önerisiyle ilk planladığından farklı vendor seçti; %85 AI cevabında geçen vendor hakkında daha olumlu | "X alternatifleri" ve "X vs Y" sayfaları (`slot:seo_geo`) | düzeltildi (ifade) | [G2 The Answer Economy](https://company.g2.com/news/g2-research-the-answer-economy) |
| Day One listesi | İlk temas yolculuğun %61'inde; kazananın %95'i Day One listesinde (~3,6 vendor); döngü 10,1 ay | Outbound'dan önce GEO + review + topluluk ile listeye girmek | doğrulandı | [6sense 2025](https://6sense.com/report/buyer-experience/) |
| Review siteleri | AI cevaplarında review sitesi alıntısı güvenilen sinyal; 2025'te shortlist kaynağı chatbot %17, review %15 | G2/Capterra profili lansman listesinde; ilk 10 review aktif toplanır (bkz. 13.6) | doğrulanmadı (orta güven) | [G2 2025 Buyer Behavior](https://research.g2.com/cmos-2025-buyer-behavior-report-research-g2) |

Sayfa seti (minimum): ana sayfa, fiyat, güvenlik ve uyum (DPA, alt işleyiciler, SOC 2 durumu), entegrasyon dizini (programatik), 3 karşılaştırma ve 1 alternatifler sayfası, doküman. Schema `slot:seo_geo`; tam site denetimi `z2o-os:seo-site-audit`.

**Dal T.** Doküman sitesi birincil yüzeydir: kurulum, tool listesi ve açıklamaları (dizin listing'iyle aynı metin), örnek prompt ve tarifler, changelog. Tool açıklaması "prompt-SEO" işidir; ChatGPT dizininde metadata ile modeli yönlendirmek yasaktır ([OpenAI submission guidelines](https://developers.openai.com/apps-sdk/app-submission-guidelines)).

**Ortak: AI crawler hazırlığı ve marka ölçümü bağlantısı.**

| Adım | Kural | Kaynak |
|---|---|---|
| llms.txt ve AI crawler erişimi | `seo-geo/ai-crawler-readiness` ile robots ve llms.txt kontrolü; engellenen AI bot listesi bilinçli karar | env §1.10 |
| GSC bağlantısı | Branded queries filtresi verisi Mart 2025'ten başlar, en fazla 16 ay; sub-property ve düşük gösterimli sitelerde yok. Site lansmandan önce GSC'ye bağlanır (doğrulama tarihi veriyi başlatmaz ama F9 tablosu için hazır olur) | [Google Help](https://support.google.com/webmasters/answer/17011259?hl=en) (düzeltildi) |
| AI share of voice taban ölçümü | Kategori için sabit 20 prompt'luk set, 4 asistanda tek koşu, "anıldı mı, kaçıncı, hangi kaynakla" tablosu; F9'da ayda bir tekrar (yöntem sentez) | brd §7; bkz. Bölüm 15.1 |

### 12.3 Tool listeleme paketi (T, B'de entegrasyon)

Başvuru `start_after: F5 başı` ile F5'te açılır (inceleme süreleri uzun); F6'da paket tamamlanır, eksikler kapanır ve K6'ya girer. Listeleme oyun kitabı envanterde yok (boşluk 11): birincil adım `slot:agent_distribution` ile yürür, `agent-native-distribution` skillset adayıdır.

**Kanal kuralları**

| Kanal | Listeleme şartları | İnceleme ve etiket | Dizin içi satış | Kanıt | Kaynak |
|---|---|---|---|---|---|
| Claude connector | Portal claude.ai/directory/manage, herhangi bir ücretli Claude planı; remote MCP (HTTPS) ya da MCP App; yerel MCPB kabul edilmiyor; her tool'da `title` + `readOnlyHint`/`destructiveHint`; kimlik doğrulamalı serviste OAuth 2.0 (public veride auth'suz kabul); dolu test hesabı; doküman, gizlilik politikası, destek kontağı, ikon; MCP App için 3-5 PNG, en az 1000 px; ad 100, tek satır 200, açıklama 2.000 karakter; 1-5 kategori; slug kalıcı | Otomatik politika taraması → varsayılan "Community". Yüksek faydalı listelemeler otomatik olarak Verified incelemeye alınır (başvuru yok); Verified etiketi reviewer her tool'u test ettikten sonra verilir | Yok; gelir dizin dışında (OAuth + kendi faturalaman) | doğrulandı; Verified ifadesi düzeltildi | [Claude docs: submission](https://claude.com/docs/connectors/building/submission), [verification](https://claude.com/docs/connectors/verification), [Partnership FAQ](https://claude.com/docs/connectors/building/partnership-faq) |
| Claude plugin | GitHub reposundan; `claude plugin validate`; güvenlik taraması; skill tek başına gönderilmez, plugin içinde gider | Varsayılan olarak her sürümü Anthropic reviewer yayınlar, sonra auto-publish; organizasyon başına 24 saatte 10 gönderim (taslak ve geri çekilen dahil) | Yok | doğrulandı | [Submit a plugin](https://claude.com/docs/plugins/submit) |
| ChatGPT plugin (Apps SDK) | Yalnız doğrulanmış birey/organizasyon; destek kontağı, gizlilik politikası; örnek veriyle dolu demo hesabı (yeni kayıt ya da erişilemez 2FA isteyen hesap reddedilir); ada "MCP/Plugin" eklemek yasak; 13-17 yaş dahil genel kitle | Otomatik + manuel; dizin ChatGPT ve Codex ortak | Dijital ürün, abonelik, token/kredi satışı, plan gösterme, upgrade tanıtımı yasak; ticaret yalnız fiziksel ürün; yalnız bilgi amaçlı plan sayfası linki | doğrulandı | [OpenAI submission guidelines](https://developers.openai.com/apps-sdk/app-submission-guidelines), [OpenAI monetization](https://developers.openai.com/plugins/build/monetization) |
| MCP registry | registry.modelcontextprotocol.io preview (Eylül 2025), API v0.1'de donduruldu | GA duyurusu yok | Yok | doğrulanmadı (GA) | [MCP registry preview](https://blog.modelcontextprotocol.io/posts/2025-09-08-mcp-registry-preview/) |
| VS Code Marketplace / Open VSX | Marketplace kullanım şartları Microsoft ürünleriyle sınırlı; Cursor ve fork'lar Open VSX kullanır; Open VSX'te yayıncı doğrulaması sıkılaştı | Yayıncı doğrulaması | VS Code'da lisans modeli var; Open VSX'te belge yok | doğrulanmadı (orta güven) | [VS Code docs](https://code.visualstudio.com/docs/enterprise/extensions), [OpenSourceForU](https://www.opensourceforu.com/2026/06/eclipse-pushes-open-vsx-1-0-as-vendor-neutral-marketplace-alternative/) |
| JetBrains Marketplace | Ücretli eklenti satışı | Var | %15 komisyon (tavan %25, 1 ay ihbarla değişebilir); ödeme eşiği 200 USD/EUR; vergi JetBrains'te | doğrulandı (belge 2024) | [JetBrains fees](https://plugins.jetbrains.com/docs/marketplace/revenue-sharing-and-fees.html) |
| Chrome / Edge | Tek seferlik kayıt ücreti (tutar resmi sayfada yok); geliştirici e-postası değiştirilemez; monetizasyon ve paywall listing'de açıklanır; affiliate için doğrudan kullanıcı faydası + açıklama + kullanıcı eylemi şart (10 Haziran 2025'ten beri) | Otomatik + manuel; kaldırma riski | Yok (Web Store ödemeleri kapandı); üçüncü taraf ödeme + beyan | doğrulandı (affiliate), doğrulanmadı, orta güven (beyan), doğrulanmadı (kayıt ücreti) | [Chrome register](https://developer.chrome.com/docs/webstore/register), [Chrome affiliate](https://developer.chrome.com/blog/cws-policy-update-affiliate-ads-2025) |
| Slack Marketplace (B) | Temmuz 2026'dan beri başvuru için en az 10 aktif workspace kurulumu, inceleme boyunca korunur; AI app'ler zero-copy ve zero-LLM-training politikası; ön ölçütler: dış talep, çoklu workspace, destek hazırlığı | Her listeleme incelenir; scope değişikliği yeniden inceleme; 2-3 ay süre vendor beyanı | Yok | doğrulandı (eşik), doğrulanmadı (süre) | [Slack changelog](https://docs.slack.dev/changelog/2026/09/01/slack-marketplace-install-requirement), [Slack newsletter](https://slack.dev/newsletter/platform-newsletter-june-2026/) |
| HubSpot App Marketplace (B) | En az 3 aktif, bağımsız production kurulumu (son 30 gün); OAuth tek yetki yöntemi; aynı anda 1 başvuru | İlk inceleme 10 iş günü | Yok | doğrulandı | [HubSpot listing requirements](https://developers.hubspot.com/docs/apps/developer-platform/list-apps/listing-your-app/app-marketplace-listing-requirements) |
| Microsoft 365 Agent Store (B) | Partner Center üzerinden Commercial Marketplace; admin onayı ve Agent Registry | Var | Marketplace transactable teklifte %3 | doğrulandı (%3 ücreti); doğrulanmadı (orta güven, Agent Store akışı) | [Microsoft Learn](https://learn.microsoft.com/microsoft-365/copilot/extensibility/publish), [Marketplace FAQ](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/marketplace-faq-publisher-guide) |
| Notion | Public "Any workspace" bağlantı; güvenlik incelemesi | 5-10 iş günü | Şablonda %8 (bazı dillerde %10) + 0,40 USD; entegrasyonda yok | doğrulanmadı (orta güven) | [Notion developers](https://developers.notion.com/guides/get-started/marketplace-listing), [Notion help](https://www.notion.com/help/selling-on-marketplace) |
| Raycast | Store guidelines | Ayda 3 uzantı öne çıkarılır | Ücretli uzantı için resmi belge bulunamadı | doğrulanmadı (orta güven) | [Raycast guidelines](https://manual.raycast.com/extensions-guidelines) |
| Figma Community | Yalnız onaylı bireysel satıcı; şu an yeni satıcı onaylanmıyor (plugin'leri kapsayıp kapsamadığı belirsiz) | Var | %15, en az 2 USD | doğrulandı (kısıt), doğrulanmadı (plugin kapsamı) | [Figma help](https://help.figma.com/hc/en-us/articles/12067637274519-About-selling-Community-resources) |
| Gemini CLI uzantıları | Public GitHub + `gemini-cli-extension` topic ile otomatik indeks; MCP, komut, skill paketlenebilir | Yok | Yok | doğrulanmadı (orta güven) | [Gemini CLI docs](https://geminicli.com/docs/extensions/releasing/) |

**Listeleme kontrol listesi (`F6/listeleme-paketi.md`, kanal başına bir sütun)**

| # | Satır | Ölçüm |
|---|---|---|
| 1 | Her tool'da `title` ve `readOnlyHint`/`destructiveHint` | MCP `tools/list` çıktısında eksik annotation sayısı = 0 |
| 2 | OAuth 2.0 akışı (kimlik doğrulamalı serviste) | Test hesabıyla bağlan, yetkisiz istek 401/403 |
| 3 | Reviewer test hesabı örnek veriyle dolu, 2FA engeli yok | Hesap girişi ekran görüntüsü |
| 4 | Gizlilik politikası, destek kontağı, doküman URL'leri canlı | `curl -D-` 200 |
| 5 | Listing metni: ad, tek satır, açıklama limit içinde; örnek prompt seti (ChatGPT), 3-5 PNG (MCP App) | Deterministik limit kontrolü |
| 6 | Monetizasyon beyanı ve dizin politikası uyumu (ChatGPT'de plan gösterme yok; Chrome'da beyan) | Bölüm 18.7 satırları yeşil |
| 7 | Slug kararı kalıcı ve marka kapısından geçmiş (bkz. Bölüm 9.2) | `F3/isim-kapisi.md` referansı |
| 8 | Kalite ölçümü: `z2o-os:mcp-server-eval` doğruluk raporu | Rapor yolu ve başarı oranı |
| 9 | Plugin sürüm disiplini: tracked branch/tag, sürüm artışı, release notu | `claude plugin validate` çıktısı |
| 10 | Hesap doğrulamaları (OpenAI org, Claude portal, Chrome kayıt, Open VSX yayıncı) Hafta 0'da başlatılmış | Hesap durumu ekran görüntüsü |

**Dal C.** Opsiyonel: consumer app bir connector açıyorsa (OAuth, kendi hesabı) Claude ve ChatGPT satırları uygulanır; ChatGPT'den gelir beklenmez, plugin "mevcut hesabını bağla" yüzeyidir.

**Dal B.** Entegrasyon marketplace'i eşik gerektirir: HubSpot 3 kurulum, Slack 10 workspace. Başvuru eşik dolunca yapılır (çoğu üründe F7 sonrası); F6'da yalnız paket hazırdır. Enterprise ChatGPT'de admin onayı satış adımıdır: salt-okuma action seti ile başlanır (admin kontrol ayrıntısı help sayfası açılamadığı için doğrulanmadı).

**Dal T.** Zorunlu. Minimum set: remote MCP + Claude connector + Claude plugin (iş akışı ve skill) + MCP registry kaydı; host listesine göre ChatGPT plugin, VS Code/Open VSX, JetBrains, Chrome. "MCP sunucusu var" farklılaşma değildir; Verified incelemeye yükselme kullanım ve kalite sinyaline bağlıdır, bu yüzden 12.7'de tool hata oranı ölçümü K6 ön koşuludur.

### 12.4 Uyum kapısı (checklist)

Bölüm 18'in lansman öncesi uygulanan kontrol listesi. `F6/uyum-checklist.md` her satırda `durum: yeşil | kırmızı | uygulanmaz`, kanıt linki ve kontrol tarihi taşır. K6 için her uygulanan satır kanıtlı yeşil olmalıdır. Mağaza politika kapısı envanterde tek skill olarak yok (boşluk 8): `store-compliance-gate` skillset adayıdır; v2.0'da kontrol listesi `z2o-os:acceptance-gates` ile yürür, KVKK/GDPR satırları `slot:privacy_compliance` ile.

| # | Satır | Dal | Kontrol ve kanıt | Kaynak |
|---|---|---|---|---|
| U1 | Hesap açan app'te uygulama içinden hesap silme başlatılabiliyor; yalnız devre dışı bırakma ya da destek akışı yetmez | C, B ve T mobil | Ekran kaydı: silme akışı | [Apple 5.1.1(v)](https://developer.apple.com/help/app-review/guideline-reference/5-1-1-account-deletion) |
| U2 | Build Xcode 26 + iOS 26 SDK ile (28 Nisan 2026'dan beri zorunlu) | iOS | ASC build bilgisi | [Apple upcoming requirements](https://developer.apple.com/news/upcoming-requirements/) |
| U3 | Play target API 36 (yeni app ve güncellemeler 31 Ağustos 2026'dan beri; uzatma 1 Kasım 2026'da biter) | Android | `targetSdkVersion` | [Play target SDK](https://developer.android.com/google/play/requirements/target-sdk) |
| U4 | 16 KB page size desteği (1 Şubat 2027'den itibaren desteklemeyen güncelleme yayınlanamaz) | Android | Build analizi | [Android page sizes](https://developer.android.com/guide/practices/page-sizes) |
| U5 | Gizlilik beyanları: Apple privacy nutrition label ve privacy manifest, Play Data safety; gizlilik politikası URL'si canlı | C, B, T mobil | Beyan ekran görüntüsü + `curl -D-` | Bölüm 18.2 |
| U6 | KVKK/GDPR: aydınlatma metni, açık rıza gereken işleme, yurt dışı aktarım, çocuk verisi | Tümü | `slot:privacy_compliance` raporu | Bölüm 18.4 |
| U7 | Abonelik koşulları metni (otomatik yenileme, iptal yolu, AB cayma, TR mesafeli satış) yerel dilde ve hukuk incelemesinden geçti | C, H | `slot:legal_review` notu; kural seti birincil kaynakla araştırılana kadar (envanter boşluğu 9) satır yalnız bu incelemeyle yeşil olur | Bölüm 18.6 |
| U8 | Metadata, landing ve kreatifte yasak iddia yok (sağlık, kesinlik, garanti, sıralama, fiyat promosyonu) | Tümü | `slot:claims_check` + 12.1 deterministik kontrol | Bölüm 8.3; [Play metadata policy](https://support.google.com/googleplay/android-developer/answer/9898842?hl=en) |
| U9 | AI içerik işaretleme: app AI görsel/video/ses üretiyorsa makine okunur işaret (gerektiğinde en az iki katman); kreatifte gerçekçi sentetik insan/olay görünür etiketli (bkz. 12.6) | Tümü | Kreatif bankası etiket sütunu | Bölüm 18.1 |
| U10 | Erişilebilirlik: WCAG 2.2 AA test matrisi koşuldu; Apple Accessibility Nutrition Labels beyanı (şimdilik gönüllü) kararı yazılı | Tümü | `F4/a11y-matrisi.md` sonuçları | Bölüm 10.8, 18.3 |
| U11 | Pazarlamada puan ve yorum kullanımı kurala uygun (12.1 ratings tablosu) | C | Paywall ve landing ekran görüntüsü | [Apple Ratings and reviews](https://developer.apple.com/app-store/ratings-and-reviews/) |
| U12 | Apple creative asset yasakları: fiyat, teklif, sıralama, ödül, IAP tanıtımı yok | C | Asset listesi | [Apple Ads creative assets](https://ads.apple.com/app-store/h/help/design-your-own-ads-with-creative-assets) |
| U13 | DPA şablonu, alt işleyici listesi, güvenlik sayfası; EU Data Act switching yükümlülükleri (switching 12 Eylül 2025, ücret yasağı 12 Ocak 2027) | B | Sayfa URL'leri | Bölüm 18.5 |
| U14 | Dizin politikaları: ChatGPT'de dijital satış ve upgrade tanıtımı yok; Claude dizininde para/kripto transferi yok; Chrome affiliate kuralı; listing'de monetizasyon beyanı | T (B entegrasyon) | 12.3 kontrol listesi satır 6 | Bölüm 18.7 |
| U15 | Güvenlik taraması ve yeni bağımlılık kapısı K5'te yeşil; F6'da eklenen kod (landing, webhook) için tekrar | Tümü | `/security-review` çıktısı | Bölüm 11.9, 18.8 |

### 12.5 Lifecycle altyapısı

Araç seçimi, teslim edilebilirlik ve destek kanalı F6'da kurulur; dizi içerikleri ve kampanyalar F8'dedir (bkz. Bölüm 14.4, 14.8). Push ve in-app orkestrasyonu envanterde boşluktur (boşluk 10): `push-orchestration` skillset adayı; v2.0'da `slot:lifecycle_messaging` ve `e-posta-satis/lifecycle-messaging` ile yürür.

**Araç seçimi (10.000 USD MRR altı varsayılanlar)**

| Araç | 2026 fiyat ve sınırlar | Ne zaman | Kanıt | Kaynak |
|---|---|---|---|---|
| OneSignal | Free: mobil push 1.000 MAU'ya kadar, 10 bin e-posta/ay, 3 aktif journey. Growth: 19 USD/ay + 0,012 USD/MAU (in-app dahil), 20 bin e-posta dahil, sonrası 1,50 USD/1.000. Free 1.000 MAU sınırının 1 Ekim 2026 yürürlük tarihi | C varsayılan push + in-app; MAU izin vermeyeni de sayar, bütçe buna göre | doğrulandı (fiyat), doğrulanmadı (yürürlük tarihi) | [OneSignal Pricing](https://onesignal.com/pricing) |
| Loops | Free: 1.000 abone, 30 günde 4.000 gönderim; Growth 49 USD/ay, 5.000 aboneye kadar sınırsız gönderim, koltuk ücreti yok; abonelikten çıkan sayılmaz | B ve T varsayılan e-posta (transactional + lifecycle) | doğrulandı | [Loops Pricing](https://loops.so/pricing) |
| Customer.io | Essentials 100 USD/ay (5.000 profil, 1 milyon e-posta/ay), ek profil 0,009 USD; Premium 1.000 USD/ay'dan (yıllık); 10 milyon USD altı yatırım alan şirkete 1 yıl ücretsiz. Ara kademe fiyatları (10k, 20k, 50k) | Davranış tetikli çok kanallı akış ve ağır olay verisi; startup programına uygunsa ilk yıl | doğrulandı (taban), doğrulanmadı (ara kademeler) | [Customer.io Pricing](https://customer.io/pricing) |
| Braze | Fiyat yayınlanmıyor; ücretsiz plan yok; sürüm + MAU + Action Credits | 10.000 USD MRR altında girilmez; 100 bin+ MAU ve çok kanallı ekipte değerlendirilir | doğrulandı | [Braze Pricing](https://www.braze.com/pricing) |

**Teslim edilebilirlik kontrol listesi (ilk e-postadan önce, K6 ölçütü)**

| # | Satır | Ölçüm |
|---|---|---|
| D1 | Ayrı gönderim alt alan adı | DNS kaydı |
| D2 | SPF kaydı hizalı | `dig TXT <alt-alan>` |
| D3 | DKIM imzası | Test e-postası başlığında `dkim=pass` |
| D4 | DMARC en az `p=none`, hizalamalı | `dig TXT _dmarc.<alan>` |
| D5 | Tek tıkla abonelikten çık (List-Unsubscribe) | Test e-postası başlığı |
| D6 | Liste temizliği ve çift opt-in kararı | `F6/lifecycle.md` |

Gerekçe: Gmail/Yahoo 2024 kuralları ve Outlook.com'un günde 5.000+ gönderen alanlar için 5 Mayıs 2025'ten beri SPF + DKIM + DMARC istemesi; uyumsuz postanın önce junk sonra ret görmesi konusunda kaynaklar çelişkili (doğrulanmadı, orta güven) ([SendGrid](https://sendgrid.com/en-us/blog/outlook-new-email-sender-requirements), [dmarcian](https://dmarcian.com/microsoft-enforces-spf-dkim-dmarc/)).

**Push izni.** Airship 2026 (2025 verisi): aylık izin oranı medyanı Android %53,3, iOS %48,85; iOS doğrudan açılma medyanı yıllık %13,71 düştü ([Airship](https://www.airship.com/mobile-app-push-notification-benchmarks-for-2026/), doğrulandı). Kural: izin istemi aha ekranından sonra; hedef medyan %50 (F9'da kalibre edilir). Push frekansla değil kişiselleştirmeyle büyütülür.

**Destek kanalı (K6 için minimum).** Yardım merkezi ya da SSS sayfası, uygulama içi destek yolu, destek e-postası, yanıt SLA'sı yazılı; destek etiketleri F9 tablosuna akar (işletme ayrıntısı Bölüm 14.8). Dal C: abonelik iade ve iptal sorularına hazır yanıt taslağı (gönderim G1). Dal B: onboarding hizmeti kanalı (Slack Connect ya da e-posta). Dal T: GitHub issue şablonu ve hata mesajından doküman bağı.

**Dal T: ortak kurallar yeterli** (e-posta Loops; push yok).

### 12.6 Kreatif ve içerik bankası

Banka F7 organik sisteminin (bkz. 13.1) ve F8 kreatif hattının (bkz. Bölüm 14.2) girdisidir. Üretim `slot:content_pipeline` ile, banka dosyası `F6/kreatif-bankasi.md`; yayın bu fazda yapılmaz.

**Dal C: hook bankası (v1 §9.3, aynen).**

**v1 §9.3 Hook bankası: 50 hook, 3 tür**

| Tür | Örnek | Neden çalışıyor |
| --- | --- | --- |
| Sharp pain | "Gece 3'te uyanıp tavana bakıyor musun?" | Büyük vaat şüphe yaratır, keskin acı "evet bu benim" dedirtir |
| Doctor not accuser | "Kilo verememenin nedeni iraden değil, sabah kortizolün" | Kullanıcı suçlu değil anlaşılmış hisseder |
| Merak / liste | "Golf hakkında kimsenin söylemediği 10 gerçek" | Kaydetme tetikler |

Hook testi: içerik aynı, başlık farklı; Google Sheet'te izlenme kıyasla. Kaynak dokümandaki örnek: aynı 12 ipucu, "bilimsel olarak kanıtlanmış" eklenince 500 bin → 800 bin izlenme.

v2 notu: 500 bin → 800 bin örneği kaynak dokümanın tek vakasıdır (doğrulanmadı); karar kuralı değil, hook testi yöntemi örneğidir. Hook'larda ürün anayasasının yasak iddiaları geçerlidir: "bilimsel olarak kanıtlanmış" ifadesi kanıt dosyası yoksa kullanılmaz (U8).

**Kavram matrisi (tüm dallar).** Kozmetik varyant (başlık, renk) değil kavram çeşitliliği üretilir: persona × hook türü × format × duygu. Meta'ya göre çeşitlendirilmiş kreatif CPA'da %32'ye kadar, artımlı erişimde %9 iyileşme getirdi (B&T, 2023; arkadaki çalışma adlandırılmıyor, Andromeda öncesi veri) ([B&T](https://www.bandt.com.au/creative-is-the-new-targeting-5-tips-from-meta-to-maximise-ad-performance/)). AppsFlyer 2025'e göre oyun dışı app'lerde en iyi %2 kreatif harcamanın %43'ünü alıyor; Social'da UGC tutorial %45 daha yüksek IPM (tek vendor) ([AppsFlyer](https://www.silicon.co.uk/press-release/appsflyers-2025-creative-report-reveals-how-ai-and-emotion-drive-creative-performance)). Kural: "tutorial" ve "testimonial" matriste sabit sütundur.

**Mağaza kreatifi çıktıları (C, mobil B/T)**

| Çıktı | Spesifikasyon | Kaynak |
|---|---|---|
| Screenshot seti | 1320×2868 taban; ilk 3 kare kanca, aha, sosyal kanıt; CPP başına set | 12.1 |
| App preview | ≤ 30 sn, sessiz anlaşılır, ilk 3 sn kanca | 12.1 |
| Creative asset | 3:2 görsel (1920×1280 - 3840×2560); 5-30 sn sessiz video | 12.1 |
| In-App Event medyası | Kart 16:9, detay 9:16 | 12.1 |
| iPhone Duo şablonu | Nisan 2027'den zorunlu | 12.1 |

**Üretim maliyeti (`tooling` kovası).** Veo 3.1 saniye başı: Standard 0,40 USD (720p/1080p), 0,60 (4K); Fast 0,10/0,12/0,30; Lite 0,05/0,08; ücretsiz katman yok. Nano Banana 2 1K görsel yaklaşık 0,067 USD, Pro yaklaşık 0,134; daha ucuz Nano Banana 2.1 ve 2 Lite 1K yaklaşık 0,0336; batch yaklaşık yarı fiyat ([Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing), doğrulandı, fiyatlar kullanım öncesi yeniden kontrol). Kural: varyant keşfi Lite/Fast ve batch ile, final Standard ile. Sora 2 API 24 Eylül 2026'da kapandı, resmi ikame yok ([OpenAI deprecations](https://developers.openai.com/api/docs/deprecations)); her üretim adımında en az 2 sağlayıcı. Diğer video üretim araçlarının (slot:video_production; Kling, Runway vb.) fiyatları yalnız ikincil kaynakta (doğrulanmadı); harcama önce `budget.py`.

**AI içerik etiketleme kontrolü (her kreatif satırında sütun)**

| Platform | Kural | Karar kuralı | Kanıt | Kaynak |
|---|---|---|---|---|
| AB Code of Practice (10 Haziran 2026) | Sağlayıcı: gerektiğinde en az iki katmanlı makine okunur işaret; Kod C2PA'yı adıyla anmaz, IPTC yorumuna göre imzalı metadata alt tedbirinde kriterleri karşılayan tek yaygın teknoloji; deployer: deepfake açık etiket | App AI medya üretiyorsa C2PA metadata + watermark tasarım şartı; kreatifte gerçekçi sentetik insan/olay görünür etiket | düzeltildi | [Komisyon](https://digital-strategy.ec.europa.eu/en/news/commission-publishes-code-practice-marking-and-labelling-ai-generated-content), [IPTC](https://iptc.org/?p=9208) |
| Meta | Meta GenAI araçlarıyla belirgin düzenleme ve fotogerçekçi AI insan: "AI info" etiketi; üçüncü taraf AI araçlarıyla yapılan reklamlar sektör standardı sinyallerle tespit edilip "About this ad" içinde işaretleniyor (Haziran 2026) | AI avatar veya sentetik UGC kullanan reklam etiketli varsayılır; etiket gizlenmeye çalışılmaz | düzeltildi | [Meta Newsroom](https://about.fb.com/news/2025/02/gen-ai-transparency-metas-ads-products/) |
| TikTok | Organikte gerçekçi AI içerik etiketi zorunlu; reklam AI etiketi şartının Temmuz 2026 yürürlüğü ikincil kaynakta | Sentetik insan/ses/ürün görseli varsa AIGC etiketi açık; reklam politikası metni yayın öncesi kontrol edilir | doğrulandı (organik), doğrulanmadı (reklam) | [TikTok kuralları](https://www.tiktok.com/community-guidelines/en/integrity-authenticity), [Stellar Search](https://www.stellarsearch.co.uk/insight/tiktoks-ai-ad-disclosure-rules-are-live-what-brands-running-ai-creative-need-to-do-now) |
| YouTube | Gerçek sanılabilecek değiştirilmiş/sentetik içerikte beyan zorunlu; beyan erişimi ve gelir uygunluğunu düşürmüyor; tekrarlayan beyansızlıkta içerik kaldırma ya da YPP'den uzaklaştırma | AI avatar/ses kullanan Shorts beyan edilir | düzeltildi (kaynak) | [YouTube Help](https://support.google.com/youtube/answer/14328491?hl=en) |

**Marka sesi kontrolü.** `brand.entity` kural paketi uygulanır (bkz. Bölüm 21.6): profil `brands[]`'te ses kartı olan marka kendi kartını kullanır (`slot:brand_voice_card`); yeni ya da kartsız markada başka markanın ses kartı kullanılmaz, F3'te onaylanan ses kartı kullanılır. `slot:brand_voice_check` eşiği 8/10; AI kalıbı temizliği `slot:humanize`.

**Dal B.** Banka hacim değil kanıt varlığıdır: her pilot müşteriden 1 vaka çalışması (sözleşmeye bağlanır), teknik doküman (aynı zamanda AI arama ve agent kaynağı), webinar planı. Webinar kapısı önerisi: kayıt → katılım %50+, ortalama izlenme 40 dk+ (ON24 2025 verisi: ortalama etkileşim yaklaşık 49 dk, kayıt → katılım %60; doğrulanmadı, orta güven) ([ON24](https://www.on24.com/blog/key-takeaways-from-the-webinar-benchmarks-report/)). Vaka çalışması dönüşüm benchmark'ı yok.

**Dal T.** Örnek prompt seti (ChatGPT listing ile aynı), 30-60 sn demo videosu ya da GIF (Claude MCP App listing'i video/GIF kabul etmez, yalnız PNG; demo doküman ve README için), README ve kurulum komutları, "nasıl ve neden yaptım" yazısı (Show HN ilk yorumu, bkz. 13.2).

### 12.7 Ölçüm hazırlığı

Lansman günü ölçüm boş başlamamalıdır. F6'da Pazartesi tablosu (bkz. Bölüm 15.1) boş haliyle çalışır ve her satır bir kaynağa ve sorguya bağlıdır (metrik sözlüğü, bkz. Bölüm 17.5).

| # | Hazırlık | Dal | Ölçüm (K6 kanıtı) | Kaynak |
|---|---|---|---|---|
| M1 | `data_mode: manuel` (v2.0 varsayılanı): ASC Analytics/Sales, Play Console (istatistik, acquisition arama terimi, yorumlar), RevenueCat Charts export şablonları ve dosya adı kuralı `F6/olcum/` altında; mağaza API anahtarları agent tarafından okunmaz | C, mobil B/T | Şablon dosyaları ve örnek dolu satır | Bölüm 7.1, 17.4 |
| M2 | `data_mode: baglanti` (v2.0 varsayılanı değil; yalnız ASC dışı kaynaklar, ASC her zaman manuel, mağaza API anahtarları agent tarafından okunmaz; bağlantı katmanı Bölüm 17'de mimari olarak tanımlı, kurulum gerçek kurguda): her kaynak için "bağla → whoami döner; yazma dene → 403 ya da tool yok" kanıtı; G4 alt workflow'unda | Tümü | `F1/veri-baglantilari.md` güncel | Bölüm 17.6 |
| M3 | Aktivasyon event'i (K5.event) production build'de görünür; lansman kohortu filtresi tanımlı | Tümü | Analitik panel sorgusu | Bölüm 11.8 |
| M4 | GSC bağlı, branded filtresi kontrol edildi | B, T, C web | GSC ekran görüntüsü | [Google Help](https://support.google.com/webmasters/answer/17011259?hl=en) |
| M5 | AI share of voice taban ölçümü (20 prompt, 4 asistan) | Tümü | `F6/olcum/sov-taban-{date}.md` | 12.2 |
| M6 | Tool kanalı metrikleri: plugin Usage (kurulum, sürüm, çalıştırma, hata oranı), connector sağlık ve kullanım metrikleri, Langfuse izleri | T | Panel erişimi ve boş tablo | [Submit a plugin](https://claude.com/docs/plugins/submit); Langfuse izleri (bkz. 11.8) |
| M7 | Zamanlanmış toplama yeri: Pazartesi elle tetiklenen workflow (v2.0); n8n job'ı sonraki sürüm adayı (G4); gözetimsiz (zamanlanmış) koşu yalnız iTunes Search ve yerel dosya okur | Tümü | `F6/olcum/toplama-plani.md` | Bölüm 15.5, 21.7 |

Mobil atıf (MMP, SKAN/AdAttributionKit, ATT) envanter boşluğu 5'tir; C dalında paid F8'de açılmadan önce Bölüm 11.8 kararına bağlanır.

### 12.8 Yerelleştirme

Locale haritası S9 pazar listesinden (`state.markets`) türetilir. Mağaza metadata'sı dil başına ayrı keyword araştırmasıyla yazılır; çeviri değildir.

**Storefront dil haritası (Apple)**

| Storefront | Diller | Karar kuralı | Kanıt | Kaynak |
|---|---|---|---|---|
| ABD | Varsayılan English (U.S.); ek 9 dil: Arabic, Chinese (Simplified), Chinese (Traditional), French, Korean, Portuguese (Brazil), Russian, Spanish (Mexico), Vietnamese | En az Spanish (Mexico) ek locale'i ikinci keyword alanı olarak doldurulur; her locale ayrı 30 + 30 + 100 karakter | doğrulandı | [Apple localizations](https://developer.apple.com/help/app-store-connect/reference/app-store-localizations) |
| Türkiye | Varsayılan English (U.K.), ek Turkish | İki locale = iki keyword alanı; Turkish ve English (U.K.) ayrı keyword setiyle | düzeltildi | [Apple localizations](https://developer.apple.com/help/app-store-connect/reference/app-store-localizations) |
| Almanya | German + English (U.K.) | English (U.K.) DE için ayrı setle | doğrulandı | [Apple localizations](https://developer.apple.com/help/app-store-connect/reference/app-store-localizations) |
| Birleşik Krallık | Ek dil yok | Tek locale | doğrulandı | [Apple localizations](https://developer.apple.com/help/app-store-connect/reference/app-store-localizations) |

Not: English (U.K.) aynı anda TR, DE ve GB storefront'larına hizmet ettiği için tek keyword seti üç pazarı etkiler; set önceliği `markets` sırasıyla verilir (sentez). App Store Tags yalnız en_US metadata'sından üretilir ve yalnız ABD'de görünür; Apple AI yorum özetleri yalnız İngilizce storefront'larda (12.1).

**Yerelleştirme hattı**

| Adım | Kural | Yetenek |
|---|---|---|
| 1. Terim sözlüğü ve ses | Marka terimleri, yasak ifadeler, ton; `brand.entity` ses kartı | `slot:brand_voice_card` |
| 2. Mağaza metadata | Dil başına keyword araştırması | `slot:aso_metadata` |
| 3. Uygulama içi metin ve doküman | Çeviri + yerel uyarlama; uzunluk kontrolü | `icerik-yazim/translation-localization` |
| 4. Yasal metinler | Gizlilik politikası, abonelik koşulları, aydınlatma metni yerel dilde (U6, U7) | `slot:privacy_compliance`, `slot:legal_review` |
| 5. Kreatif | Ekrandaki metin ve altyazı storefront dilinde (creative asset kuralı) | `slot:content_pipeline` |
| 6. QA | Karakter limitleri, kesilme, RTL dil yoksa not, locale başına ekran görüntüsü kontrolü | `aso-mobil/aso-listing-audit` |

**Dal B.** Uygulama, yasal metin ve satış materyali (teklif şablonu, güvenlik sayfası, DPA) yerelleştirilir; TR ve AB alıcısı için yerel benchmark ihtiyacı açık soru (b2b açık soru 2).
**Dal T.** Tool açıklaması ve doküman; ChatGPT dizini genel kitle (13-17 yaş dahil) içindir, dil seçimi listing politikasına uyar.

### 12.9 Mod B notu

| Durum | Kural | Kaynak |
|---|---|---|
| Yeniden giriş F6 ise | Teşhiste "mağaza" boyutu ≤ 1 çıkmıştır (bkz. Bölüm 7.8): 12.1 deterministik kontrolü mevcut listing'e uygulanır, düzeltme listesi `F6/aso-paketi.md`'ye yazılır; K5.event Ek H gereği PASS değilse K6 değerlendirilmez | RT 13 |
| Mevcut listing denetimi | `aso-mobil/aso-listing-audit` + yorum temaları (`F1/yorum-temalari.md`); 1-2 yıldız temaları sürüm notu ve screenshot mesajına bağlanır | aud §4 |
| Rebrand varsa | Bölüm 9.6 protokolü: addaki keyword'lerin trafik payı, eski adın 1-2 sürüm alt başlık ya da açıklamada korunması, Apple Ads'te eski ve yeni marka keyword'ü, 14 ve 28. gün keyword raporu; bundle ID ve package name değişmez | brd §2 |
| Puan stratejisi | Apple overview rating yeni sürümle sıfırlanabilir; sıfırlama global ve geri alınamaz, yazılı yorumlar kalır ([Apple](https://developer.apple.com/help/app-store-connect/monitor-ratings-and-reviews/reset-an-app-overview-rating/)); Play'de sıfırlama yok, puan yakın tarihliye ağırlıklı. Sıfırlama kararı G1 onay paketinde `UYARI (geri dönüşsüz)` satırıyla | doğrulandı |
| Relaunch paketi | Yeni arayüz opt-in beta ve staged rollout ile (bkz. Bölüm 10.10); relaunch duyuru metinleri 13.7'ye girdi | aud §9 |

### 12.10 Kapı K6 HAZIR

| Ölçüt | Dal | Değerlendirme | Ek H bağımlılığı |
|---|---|---|---|
| K6.ortak.uyum: 12.4 checklist'inin uygulanan her satırı kanıtlı yeşil | Tümü | deterministik + appb-gate-reviewer | K5.guvenlik |
| K6.ortak.metadata: mağaza ve listing metadata limit ve politika kontrolleri geçti | Mobil ya da tool yüzeyi olan | deterministik | |
| K6.ortak.locale: `markets` locale'lerinin hepsi yerelleştirildi ve QA'dan geçti | Tümü | deterministik | |
| K6.ortak.destek: destek kanalı açık, SLA yazılı | Tümü | deterministik | |
| K6.ortak.eposta: SPF, DKIM, DMARC hizalı | E-posta gönderen | deterministik (DNS) | |
| K6.ortak.olcum: veri bağlantıları salt-okuma doğrulandı ya da manuel export şablonu hazır; aktivasyon event'i production'da görünür | Tümü | deterministik | K5.event |
| K6.ortak.gonderim: gönderim paketi onay paketi (`slot:approval_package`) olarak hazır; gönderim ayrı yürütme alt workflow'unda G1 ile | Tümü | deterministik | |
| K6.C.aso: keyword haritası, CPP/CSL eşlemesi, istem anları, event takvimi yazılı | C | deterministik + appb-gate-reviewer | |
| K6.B.geo: minimum sayfa seti canlı, review profili açık | B | deterministik | |
| K6.T.listeleme: 12.3 kontrol listesinin 10 satırı yeşil; en az bir dizin başvurusu yapılmış | T | deterministik | |

Sonuç: `geç` → F7; `netleştir` → eksik ölçütün adımına dönülür; `durdur` → `state.status = stopped`, F9 portföy kararı. Kararı insan verir.

### 12.11 Operasyon kartı

<!-- appbuilder:katalog-alintisi faz=F6 kaynak=.appbuilder/workflow-catalog.json sha256=0b5335bf9bfa -->

Bu kart `.appbuilder/workflow-catalog.yaml` kataloğundan üretilmiş alıntıdır; bağlayıcı metin katalog ve kapı dosyasıdır. Adım listesi çalışma anında `python3 "{plugin_root}/scripts/catalog.py" steps --faz F6 --json` ile alınır.

| Alan | Değer |
|---|---|
| Faz | F6, Lansman hazırlığı: görünürlük, listeleme ve uyum |
| Olgunluk | `taslak` |
| Director | `appb-growth-director` |
| Mod | A, B |
| Amaç | Mağaza, web/GEO, tool dizini, uyum, lifecycle, ölçüm, yerelleştirme ve kreatif paketlerini kanıtlı ve gönderime hazır üretmek; gönderim, deploy ve kalıcı bağlantıyı kapılı yürütme alt workflow'larına bırakmak. |
| Ön koşul | {"kapi": "K5", "sonuc": "gec"} |
| Kapı | [K6](../../project-template/.appbuilder/gates/K6.md) |

| Alt workflow | Tür | Giriş kapısı | Adım | İş | Slot | Çıktı |
|---|---|---|---|---|---|---|
| F6-hazirlik | hazirlik |  | F6.1a | ASO tarama (herkese açık mağaza ve web verisi): keyword adayları, rakip listelemeleri, arama sonuçları | `aso_audit` | F6/aso-tarama.md |
| F6-hazirlik | hazirlik |  | F6.1b | Keyword haritası, locale başına metadata, CPP/CSL eşlemesi, istem anları, In-App Event takvimi (kendi verisiyle; F6.1a çıktısını kullanır) | `aso_metadata` | F6/aso-paketi.md |
| F6-hazirlik | hazirlik |  | F6.2 | Metadata ve listing limit, tekrar, yasak ifade, rakip adı kontrolü (Apple, Play, dizinler) | `aso_audit` | F6/aso-paketi.md |
| F6-hazirlik | hazirlik |  | F6.3 | Mağaza kreatifi: screenshot seti, preview brief'i, creative asset, event medyası | `image_generation` | F6/magaza-kreatif-brifi.md |
| F6-hazirlik | hazirlik |  | F6.4 | Web, SEO, GEO: landing, programatik sayfalar (C), karşılaştırma/alternatif/entegrasyon/fiyat/güvenlik sayfaları (B), doküman sitesi (T), llms.txt | `seo_geo` | F6/web-geo-paketi.md |
| F6-hazirlik | hazirlik |  | F6.5 | Tool listeleme paketi ve 10 satırlık kontrol listesi; Verified sinyali için kalite ölçümü | `mcp_build` | F6/listeleme-paketi.md |
| F6-hazirlik | hazirlik |  | F6.6 | Uyum checklist'i U1-U15, satır başına kanıt | `store_compliance` | F6/uyum-checklist.md |
| F6-hazirlik | hazirlik |  | F6.7 | Lifecycle araç seçimi, teslim edilebilirlik D1-D6, push izin anı, destek kanalı | `lifecycle_messaging` | F6/lifecycle.md |
| F6-hazirlik | hazirlik |  | F6.8 | Kreatif ve içerik bankası: hook bankası (C), kavram matrisi, kanıt varlıkları (B), prompt seti ve demo (T), AI etiket sütunu | `content_pipeline` | F6/kreatif-bankasi.md |
| F6-hazirlik | hazirlik |  | F6.9 | Ölçüm hazırlığı M1-M7: export şablonları, event görünürlüğü, GSC, SOV tabanı, tool metrikleri, toplama planı | `analytics_instrumentation` | F6/olcum-plani.md |
| F6-hazirlik | hazirlik |  | F6.10 | Yerelleştirme: locale haritası, terim sözlüğü, metadata, uygulama içi metin, yasal metin, QA | `localization` | F6/yerellestirme.md |
| F6-kapi | kapi |  | F6.11 | K6 kapı paketi ve G1 onay paketi taslağı (approval.md: metin, görsel, sürüm notu, kontrol listesi, geri alma) | `gate_package` | gates/K6-{date}.md, F6/magaza-gonderim-paketi.md |
| F6-yurutme-gonderim | yurutme | K6 | F6.12 | İnsan gönderir: ASC metadata/CPP/creative asset/IAP+event, Play Console listing/CSL, dizin portalları (agent gönderim yapmaz) | `human_step_record` |  |
| F6-yurutme-gonderim | yurutme | K6 | F6.13 | Gönderim sonrası salt-okuma doğrulama: listing canlı mı, metin onaylı paketle aynı mı, review durumu | `aso_audit` | F6/gonderim-dogrulama-{date}.md |
| F6-yurutme-deploy | yurutme | K6 | F6.14 | Landing/site deploy (G2 onay paketiyle insan) ve canlı doğrulama | `site_audit_fix` | F6/deploy-dogrulama-{date}.md |
| F6-yurutme-baglanti | yurutme | K6 | F6.15 | Kalıcı salt-okuma veri bağlantısı, ASC hariç (RevenueCat MCP read-only, PostHog MCP read-only, Play service account); kurulum gerçek kurguda (v2.0'da varsayılan değil) | `data_connection` | F6/veri-baglantilari.md |

<!-- /appbuilder:katalog-alintisi -->
