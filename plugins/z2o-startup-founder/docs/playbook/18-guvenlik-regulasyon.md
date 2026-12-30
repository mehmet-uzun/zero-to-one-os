## 18. Güvenlik, regülasyon ve platform politikası

Bu bölümün satırları F6 uyum checklist'ine (12.4) ve F1-B teşhisinin güvenlik ve regülasyon boyutuna (7.2) girer; F5 güvenlik raporu 18.8'i uygular. Kurallar:
- Her satır her denetimde yeniden kontrol edilir; ceza ve tarih rakamları yalnız birincil kaynakla yazılır.
- Doğrulanmamış satır karar kuralı değildir; checklist'te `NOT_ASSESSED` ya da `CONCERNS` olarak görünür, karar insandadır.
- Hukuki yorum gerektiren satırlar "hukuki görüş gerekli" etiketi taşır; bu playbook hukuki tavsiye değildir.

`markets` (S9) alanına göre uygulanan paketler:

| Pazar | Uygulanan alt bölümler |
|---|---|
| Her pazar | 18.2 mağaza politikaları (yüzeye göre), 18.7 (T), 18.8 |
| EU | 18.1 AI Act ve Code of Practice, 18.3 EAA, 18.4 GDPR, 18.5 Data Act (B), 18.6 AB tüketici kuralları |
| TR | 18.4 KVKK, 18.6 mesafeli satış |
| US | 18.4 eyalet yaş ve app store yasaları, 18.6 otomatik yenileme kuralları |

**v1 çekirdek tablosu (v1 §4.7 aynen; satırların v2 güncellemeleri 18.1, 18.2 ve 18.4'te):**

| Kural | Yürürlük | Tasarım etkisi | Kaynak |
| --- | --- | --- | --- |
| EU AI Act Madde 50 (şeffaflık) | 2 Ağustos 2026; Omnibus ile değişmedi; ceza 15 milyon EUR veya cironun %3'ü | Chatbot/karakter olduğunu açıkla; duygu tanıma kullanıyorsan bildir; üretilen içeriği işaretle (makine okunur işaretleme için 2 Aralık 2026'ya geçiş süresi) | [McCann FitzGerald](https://www.mccannfitzgerald.com/knowledge/technology-and-innovation/one-month-to-go-eu-ai-act-transparency-compliance) |
| Apple 5.1.2(i) | 13 Kasım 2025 | Kişisel veriyi üçüncü taraf AI'a göndermeden önce açık izin | [Apple Guidelines](https://developer.apple.com/app-store/review/guidelines/) |
| Apple yaş derecelendirme | 13+/16+/18+ kademeleri; anket "AI assistant ve chatbot" işlevini sayıyor; Declared Age Range API (iOS 26+) | Companion/karakter app'leri 13+ veya üstü; bölgesel yaş doğrulama tetikleyicileri | [Apple News](https://developer.apple.com/news/) |
| Google Play AI üretimi içerik ve Temmuz 2026 güncellemesi | 31 Ağustos 2026 (target API 36) | Yasaklı içeriği engelle, uygulama içi şikayet; üçüncü taraf AI entegrasyonlarına da User Data kuralları | [Google Play](https://support.google.com/googleplay/android-developer/answer/17134731?hl=en) |

### 18.1 AI şeffaflığı ve içerik işaretleme

| Kural | 2026 durumu | Tasarım ve operasyon etkisi | Kaynak | Kanıt |
|---|---|---|---|---|
| EU AI Act Madde 50 | v1 çekirdek tablosu (yukarıda) | Chatbot ya da karakter olduğu açıklanır; app içi AI medya üretimi işaretlenir. Tüm dallarda geçerli (T'de tool bir AI çıktısı üretiyorsa da) | McCann FitzGerald | v1'den, birincil hukuk metniyle yeniden okunmadı |
| AB işaretleme ve etiketleme Code of Practice | Komisyon 10 Haziran 2026'da final kodu yayımladı; gönüllü, Madde 50 uyumu için referans; henüz yeterlilik onayı almadı. Sağlayıcı: gerektiğinde en az iki katmanlı makine okunur işaret. Deployer: deepfake ve kamu yararı metni açıkça etiketlenir | App AI görsel, video ya da ses üretiyorsa iki katman tasarım şartıdır: imzalı metadata + watermark. C2PA Kod'da adıyla geçmez; IPTC yorumuna göre yalnız imzalı metadata alt tedbiri için kriterleri karşılayan tek yaygın teknolojidir, watermark katmanı için değil | [Komisyon](https://digital-strategy.ec.europa.eu/en/news/commission-publishes-code-practice-marking-and-labelling-ai-generated-content), [Jones Day](https://www.jonesday.com/de/insights/2026/06/european-commission-publishes-final-code-of-practice-on-marking-and-labelling-aigenerated-content), [IPTC](https://iptc.org/?p=9208) | düzeltildi ("gerektiğinde" kaydı ve C2PA yorumu) |
| Meta reklam "AI info" | Meta'nın kendi GenAI araçlarıyla belirgin düzenleme ve fotogerçekçi AI insan: etiket "Sponsored" yanında (Şubat 2025). Üçüncü taraf AI araçlarıyla yapılan reklamlar sektör standardı sinyallerle tespit edilip "About this ad" içinde AI info ile işaretleniyor (Haziran 2026) | AI avatar ya da sentetik UGC'li Meta reklamı etiketli varsayılır; etiketin etkisi A/B ile ölçülür, gizlenmeye çalışılmaz (14.2) | [Meta Newsroom](https://about.fb.com/news/2025/02/gen-ai-transparency-metas-ads-products/) | düzeltildi (üçüncü taraf etiketinin yeri). Siyasi ve sosyal reklamda gerçekçi AI beyanı zorunluluğu doğrulanmadı |
| TikTok | Organikte gerçekçi AI içerik etiketi 2023'ten beri zorunlu; dışarıdan yüklenen AIGC C2PA Content Credentials ile otomatik etiketleniyor | Sentetik insan, ses ya da ürün fotoğrafı içeren TikTok içeriğinde AIGC etiketi açık | [TikTok topluluk kuralları](https://www.tiktok.com/community-guidelines/en/integrity-authenticity), [Maginative](https://www.maginative.com/article/tiktok-partners-with-c2pa-to-label-ai-generated-content-and-promote-media-literacy/) | orta. Reklamlar için görünür etiket şartının yürürlüğü (Temmuz 2026) doğrulanmadı; yayından önce Business Help Center'da kontrol edilir |
| YouTube | Gerçek kişi, yer ya da olay sanılabilecek değiştirilmiş veya sentetik içerikte Creator Studio beyanı zorunlu; açıkça gerçek dışı, animasyon, senaryo yardımı muaf. Beyan izleyici kitlesini ve para kazanma uygunluğunu düşürmüyor; tekrarlayan beyansızlıkta içerik kaldırma ya da YPP'den uzaklaştırma | AI avatar ya da ses kullanan Shorts ve founder içeriği beyan edilir | [YouTube blog](https://blog.youtube/news-and-events/disclosing-ai-generated-content), [YouTube Help](https://support.google.com/youtube/answer/14328491?hl=en) | doğrulandı (kaynak düzeltmesiyle: erişim ve yaptırım Help sayfasında) |

Operasyon kuralı: G1 onay paketinde (`templates/onay-paketi.md`) her görsel ve video öğe için "AI üretimi: evet/hayır, etiket: platform adı" satırı bulunur; `slot:brand_voice_check` ve `slot:claims_check` kontrolü bu satırı okur.

### 18.2 Mağaza politikaları

Uygulama koşulu: `surfaces` mobil içeriyorsa. Mod B'de bu satırlar F1-B teşhisinin P0 adaylarıdır; eksik olan mağaza reddi ya da görünürlük kaybı riskidir.

**Apple App Store:**

| Kural | Durum | Tasarım ve operasyon etkisi | Kaynak | Kanıt |
|---|---|---|---|---|
| 5.1.2(i) üçüncü taraf AI'a veri | 13 Kasım 2025 | Kişisel veri harici model API'sine gitmeden önce açık izin ekranı | [Guidelines](https://developer.apple.com/app-store/review/guidelines/) | v1'den |
| 5.1.1(v) hesap silme | Yürürlükte | Hesap açılan her app'te silme uygulama içinden başlatılabilir; yalnız devre dışı bırakma ya da düzenlenmemiş sektörde telefon, e-posta, destek akışı yetmez. Eksikse P0 | [App Review Help](https://developer.apple.com/help/app-review/guideline-reference/5-1-1-account-deletion) | doğrulandı |
| Yaş derecelendirme | 4+, 9+, 13+, 16+, 18+; yeni soru seti 31 Ocak 2026'ya kadar yanıtlanmalıydı; AI asistan ve chatbot işlevi değerlendirmeye girer | Yanıtsız soru seti güncellemeyi engelleyebilir; AI chatbot'lu app'te 16+ ya da 18+ değerlendirilir | [9to5Mac](https://9to5mac.com/2025/07/24/apple-notifies-developers-of-new-app-store-age-rating-system/), [Apple Forum](https://developer.apple.com/forums/thread/810473) | doğrulanmadı (orta güven; ikincil kaynak) |
| Privacy manifest | 1 Mayıs 2024'ten beri Required Reason API'ler için `PrivacyInfo.xcprivacy` gerekçesi | Her SDK'nın manifest'i kontrol edilir; eksikse yükleme reddi riski | [Airship docs](https://docs.airship.com/reference/data-collection/apple-privacy-manifest) | doğrulanmadı (orta güven; Apple sayfası doğrudan okunmadı) |
| 4.2 minimum işlev | Yürürlükte | Web sitesini yeniden paketleyen, "app-like" olmayan uygulama mağazaya "ait değildir"; native değer (bildirim, widget, App Intent, on-device AI) yoksa web | [Guidelines](https://developer.apple.com/app-store/review/guidelines/) | doğrulandı (metin "reddedilir" değil "doesn't belong") |
| 3.1.3(b), 3.1.3(c) | Yürürlükte | Bkz. 16.7 | aynı | doğrulandı |
| SDK zorunluluğu | 28 Nisan 2026'dan beri yüklenen build'ler Xcode 26 ve iOS 26 SDK ile | Mod B'de ilk kontrol: son build SDK sürümü; eski SDK'lı app güncelleme çıkaramaz | [Apple upcoming requirements](https://developer.apple.com/news/upcoming-requirements/) | doğrulandı |
| İnceleme sırası | Platform başına aynı anda bir sürüm gönderimi incelemede; en fazla iki gönderim (biri yalnız öğe) | G1 gönderim paketleri platform başına sıralanır | [Apple Help](https://developer.apple.com/help/app-store-connect/manage-submissions-to-app-review/overview-of-submitting-for-review) | doğrulandı |
| Accessibility Nutrition Labels | Gönüllü | Bkz. 18.3 | | |

**Google Play:**

| Kural | Durum | Tasarım ve operasyon etkisi | Kaynak | Kanıt |
|---|---|---|---|---|
| Target API | 31 Ağustos 2026'dan beri yeni app ve güncellemeler API 36; talep üzerine uzatma 1 Kasım 2026'da bitiyor; API 35 altındaki mevcut app'ler yeni cihazlarda yeni kullanıcıya görünmez | Hedef API eskiyse "kurtar" planının ilk işi; uzatmanın bitiş tarihi (1 Kasım 2026) takvime alınır | [Target SDK](https://developer.android.com/google/play/requirements/target-sdk) | doğrulandı |
| 16 KB page size | 1 Şubat 2027'den itibaren 16 KB desteklemeyen güncellemeler yayınlanamaz | NDK ya da native SDK kullanan app'te rebuild | [Page sizes](https://developer.android.com/guide/practices/page-sizes) | doğrulandı (ilk duyuru tarihi ikincil, doğrulanmadı) |
| Core vitals görünürlük | Crash %1,09, ANR %0,47 (genel), 28 gün; aşımda görünürlük düşüşü ve mağaza uyarısı; aşırı wake lock 1 Mart 2026'dan beri; bellek ve DEX eşikleri Şubat 2027'den itibaren | Ayrıntı ve eşik tablosu Bölüm 7.2 ve 11.x'te | [Android vitals](https://developer.android.com/topic/performance/vitals) | doğrulandı |
| AI ve User Data kuralı | v1: AI üretimi içerikte yasaklı içerik engeli ve uygulama içi şikayet; 15 Temmuz 2026 açıklamasına göre User Data kuralları üçüncü taraf AI entegrasyonlarına da uygulanır | Harici model API'si çağıran Android app'te Data safety formu ve rıza akışı yeniden denetlenir | [Google Play](https://support.google.com/googleplay/android-developer/answer/17134731?hl=en); [ecorpit](https://ecorpit.com/google-play-july-2026-policy-update-ai-user-data-compliance/) | Temmuz 2026 genişlemesi doğrulanmadı (Google birincil metni okunmadı) |
| Data safety | Yürürlükte | Toplanan ve paylaşılan veri, üçüncü taraf AI dahil, formla birebir eşleşir; F6 checklist satırı | Play Console | Formun 2026 alanları bu çalışmada okunmadı (mağaza uyumu boşluğu; `phase:store-compliance`) |
| Geliştirici doğrulama | 30 Eylül 2026'da devreye girdiği bildiriliyor | Hesap doğrulaması F5 ön koşulu olarak kontrol edilir | [appsops](https://appsops.store/news/google-play-august-2026-deadlines-api36-ai-policy) | doğrulanmadı |
| Age Signals API | Google Play Age Signals 2026 sonuna kadar küresel; yaşı doğrulamaz | Bkz. 18.4 | [Android Developers](https://developer.android.com/google/play/age-signals/understand-age-signals-responses) | doğrulanmadı (orta güven) |

Mağaza metadata kuralları (karakter sınırları, "best" ve "free" kullanımı, sağlık iması yasağı) F6 ASO bölümündedir (bkz. Bölüm 12.1).

### 18.3 Erişilebilirlik hukuku

| Kural | Durum | Etki | Kaynak | Kanıt |
|---|---|---|---|---|
| European Accessibility Act (EAA) | 28 Haziran 2025'ten beri uygulanıyor; web sitesi ya da mobil app üzerinden tüketici sözleşmesi kurulan e-ticaret hizmetleri, bankacılık, e-kitap, ulaşım; AB'ye satan AB dışı şirketler de kapsamda | AB'ye B2C satan app'te erişilebilirlik denetimi zorunlu checklist satırı. IAP aboneliğinin "e-ticaret hizmeti" sayılması üye devlet uygulamasına bağlı bir hukuki yorumdur: hukuki görüş gerekli | [Direktif 2019/882](https://eur-lex.europa.eu/eli/dir/2019/882/oj), [Travers Smith](https://www.traverssmith.com/knowledge/knowledge-container/a-new-milestone-for-accessibility-the-european-accessibility-act-now-applies/) | orta; IAP kapsamı doğrulanmadı |
| Mikro işletme istisnası | 10'dan az çalışan ve ciro ya da bilanço 2 milyon EUR altı: hizmet sağlayıcılar için istisna, ürünler için değil | 2-7 kişilik ekip hizmet tarafında muaf olabilir; istisnaya güvenilmez, çünkü kamu ihalesi ve kurumsal satış EN 301 549 isteyebilir | [Level Access](https://www.levelaccess.com/blog/eu-accessibility-requirements-and-eaa-compliance/), [Clifford Chance 2026](https://www.cliffordchance.com/content/dam/cliffordchance/briefings/2026/05/bridging-the-accessibility-gap-the-strategic-imperative-of-the-european-accessibility-act.pdf) | doğrulanmadı (orta güven) |
| EN 301 549 | V4.1.1 ETSI tarafından 2 Eylül 2026'da yayımlandı (web, doküman, yazılımda WCAG 2.2 AA); OJEU atfı için beklenen tarih 16 Aralık 2026; o tarihe kadar yasal referans V3.2.1 (WCAG 2.1) | Yeni build'lerde hedef WCAG 2.2 AA (24x24 hedef boyutu, odak gizlenmemesi, sürükleme alternatifi, erişilebilir kimlik doğrulama, tekrar giriş, tutarlı yardım); test matrisi F4'te (`F4/a11y-matrisi.md`) | [NDA](https://nda.ie/news/en301549-published), [WCAG 2.2](https://www.w3.org/TR/WCAG22/) | doğrulandı (16 Aralık tarihi "beklenen") |
| Apple Accessibility Nutrition Labels | 9 özellik beyanı; şimdilik gönüllü, Apple ileride zorunlu olacağını söylüyor, tarih yok; beyan için tüm ortak görevler o özellikle tamamlanabilmeli; yanıltıcı beyan Guideline 2.3 ihlali | F6 checklist'i: en az VoiceOver, Larger Text, Dark Interface, Sufficient Contrast; yalnız ortak görev testinden geçen işaretlenir | [Apple ASC Help](https://developer.apple.com/help/app-store-connect/manage-app-accessibility/overview-of-accessibility-nutrition-labels) | doğrulandı (zorunluluk tarihi yok) |
| Google Play | Play'deki erişilebilirlik beyanı yalnız AccessibilityService API kullanan app'ler için | Android'de iç QA (TalkBack, font ölçeği); mağaza beyanı gerekmez | [Play Console Help](https://support.google.com/googleplay/android-developer/answer/10964491?hl=en) | doğrulandı; "Apple benzeri etiket yok" yokluk iddiası doğrulanmadı |

Dal notu: B dalında kurumsal ve kamu alıcısı için WCAG 2.2 AA uyum beyanı satış materyalidir (14.5); T dalında web dokümantasyon ve ödeme sayfası aynı hedefe tabidir.

### 18.4 Veri ve gizlilik

| Konu | Kural | Kaynak | Kanıt |
|---|---|---|---|
| KVKK ve GDPR süreci | Her app için veri envanteri, hukuki dayanak, aydınlatma metni, gerekiyorsa açık rıza ve DPIA F5'te üretilir (`F5/gizlilik-dosyasi.md`); yurt dışı aktarım (bulut LLM, analitik, Composio) envanterde ayrı satır | Birincil slot `slot:privacy_compliance` | Süreç sentez; bu araştırma turunda KVKK ve GDPR birincil metni okunmadı (doğrulanmadı). Yükümlülük ve ceza rakamı yazılmadan önce birincil kaynak taraması yapılır |
| Üçüncü taraf AI | Apple 5.1.2(i) açık izin (18.2); Play User Data kuralı üçüncü taraf AI'a (18.2, doğrulanmadı); müşteri verisi üçüncü taraf servise giderken `UYARI (dış veri): <ne> → <servis>` satırı | Apple Guidelines; dış veri bildirimi kuralı | Apple doğrulandı |
| Çocuk ve genç verisi | 13-17 kitlesi olabilecek app'te yaş sinyali entegrasyonu kontrol edilir: Apple Declared Age Range (Şubat 2026'da küresel), Google Play Age Signals (2026 sonuna kadar küresel); ikisi de yaşı doğrulamaz. Çocuk verisinde güvenlik profili MASTG L2 (18.8). ChatGPT plugin'leri 13-17 dahil genel kitleye açık, 18+ ürün ChatGPT'ye girmez (18.7) | [Android Age Signals](https://developer.android.com/google/play/age-signals/understand-age-signals-responses), [Expo AgeRange](https://docs.expo.dev/versions/latest/sdk/age-range), [OpenAI guidelines](https://developers.openai.com/apps-sdk/app-submission-guidelines) | yaş sinyali orta; OpenAI doğrulandı |
| ABD eyalet yasaları | Texas SB 2420 Aralık 2025'te ihtiyati tedbirle durduruldu, 28 Mayıs 2026'da Fifth Circuit tedbiri geçici olarak askıya aldı; Utah zaman çizelgesi değişti. ABD'ye satan app'te her denetimde yeniden kontrol | [ZwillGen](https://alerts.zwillgen.com/alerts/injunction-temporarily-lifted-for-texas-app-store-accountability-law), [Wiley](https://www.wiley.law/alert-State-App-Store-Accountability-Acts-Introduce-New-Obligations-for-App-Developers) | orta; Mayıs 2026 sonrası durum doğrulanmadı |
| Veri minimizasyonu ve analitik | Event şemasında (11.8) kişisel veri alanı yok; kullanıcı kimliği takma adla; analitik kaynaklarına salt-okuma bağlantı (17.1) | Sentez | sentez |

### 18.5 B2B'ye özgü

| Konu | Kural | Kaynak | Kanıt |
|---|---|---|---|
| EU Data Act, switching | 12 Eylül 2025'ten beri SaaS dahil veri işleme hizmetlerinde geçiş engelleri kaldırılır: en fazla 2 ay fesih bildirimi, 30 günlük geçiş dönemi, taşınabilir veri listesi. AB müşterisi olan B ürününde export/API ve "çıkış planı" ürün özelliğidir; sözleşme şablonu güncellenir | [Latham & Watkins](https://www.lw.com/en/insights/2025/08/EU-Data-Act-Significant-New-Switching-Requirements-Due-to-Take-Effect-for-Data-Processing-Services), [Regulation (EU) 2023/2854](https://eur-lex.europa.eu/eli/reg/2023/2854/oj) | doğrulandı; mevcut sözleşmelere de uygulanması doğrulanmadı (regülasyon metninden teyit edilecek) |
| EU Data Act, ücret yasağı | 12 Ocak 2027'den itibaren switching ücreti yasak (orantılı erken fesih ücreti ve standart hizmet ücreti hariç). Lock-in'e dayalı retention AB'de geçersiz; NRR ürün değeriyle kazanılır (16.1) | [Mishcon de Reya](https://www.mishcon.com/news/eu-data-act-what-cloud-service-vendors-need-to-know-about-new-switching-rights) | doğrulandı |
| DPA ve sözleşme | Veri işleme sözleşmesi (DPA) şablonu ve alt işleyen listesi ilk kurumsal fırsattan önce hazır; sözleşme incelemesi `slot:legal_review` | Sentez (b2b §12) | sentez |
| SOC 2 ve ISO 27001 | `start_after: F2` (Bölüm 4, 19.2): enterprise ICP varsa ilk 3 enterprise fırsatta başlatılır; yaygın taktik önce Type I (4-8 hafta), Type II 6-12 ay; Trust Center sayfası lansmanda | [Iomergent](https://iomergent.com/soc-2-for-startups/), [Promise.legal](https://promise.legal/guides/soc2-roadmap) | düşük (vendor); süre ve ilk yıl maliyeti (~40-125 bin USD) doğrulanmadı, karar eşiği yapılmaz. Talep oranları (%51 ACC, %61 Secureframe) doğrulanmadı. AB alıcısı için ISO 27001'in önce gelmesi gerektiği doğrulanmadı |
| Güvenlik anketi | CAIQ ya da SIG Lite cevap kütüphanesi ilk enterprise deal'den önce; anket cevaplama agent'a doküman tabanlı verilir, insan onayıyla gönderilir (G1) | [Vanta](https://www.vanta.com/resources/time-consuming-security-functions-to-automate) | anket süresi (5-15 saat) düşük güven, yön |
| AI güvenlik pratikleri | Enterprise satışta prompt injection tespiti (%44), veri sızdırma önleme (%38) ve proaktif adversarial test (%21) güvenlik sayfasında açıklanır (18.8) | [ICONIQ 2026](https://www.iconiq.com/growth/reports/state-of-ai-2026) | doğrulandı |
| Marketplace güvenlik şartları | Slack Marketplace AI app'leri zero-copy ve zero-LLM-training politikasına uyar; Salesforce AppExchange ücretli app için security review zorunlu | [Slack AI apps](https://slack.com/help/articles/33076000248851), [Salesforce packaging](https://developer.salesforce.com/docs/atlas.en-us.252.0.packagingGuide.meta/packagingGuide/appexchange_checkout_rev_share.htm) | Slack doğrulandı; Salesforce orta |
| AI Act deployer yükümlülükleri | B müşterisi AI sistemini kendi işinde kullanıyorsa sağlayıcı ve deployer rolleri ayrılır; risk sınıfı `slot:privacy_compliance` ile belirlenir | b2b §12 | sentez; yükümlülük ayrıntısı bu turda araştırılmadı |

### 18.6 Abonelik tüketici hukuku

Durum: abonelik hukuku boşluğu; `phase:subscription-law` (`taslak`) kapsar. Bu konu v2 araştırma turunda birincil kaynakla araştırılmadı; aşağıdaki satırlar yalnız kapsam listesidir, içerik kuralı değildir.

| Satır | Pazar | Ne kontrol edilecek | Kanıt |
|---|---|---|---|
| Otomatik yenileme bildirimi | US, EU, TR | Yenileme öncesi bildirim ve açık onay şartları | doğrulanmadı (araştırılmadı) |
| Cayma hakkı | EU, TR | Dijital içerik ve abonelikte cayma hakkı ve istisna koşulları | doğrulanmadı (araştırılmadı) |
| Kolay iptal | US, EU | Abonelik kadar kolay iptal şartı; cancel flow (14.4, `slot:retention_mechanics`) bu kurala tabidir | doğrulanmadı (araştırılmadı) |
| Mesafeli satış ön bilgilendirme | TR | Web checkout ve B sözleşmelerinde ön bilgilendirme ve sözleşme metni | doğrulanmadı (araştırılmadı) |
| Sunset ve iade | Hepsi | 15.8 sunset protokolünde iade ve bildirim adımları | doğrulanmadı (araştırılmadı) |

Kurallar:
- Birincil kaynak (resmi mevzuat metni ve mağaza politikası) gelmeden bu satırlardan karar kuralı türetilmez; 15.8 sunset adımları ve 14.4 cancel flow tasarımı bu bölüme bağlıdır.
- K6'da bu satırların kanıtı `F6/abonelik-hukuku-{date}.md` araştırma notudur; not yoksa ölçüt `CONCERNS` olur ve karar insandadır.
- Araştırma işi F2 monetizasyon hipotezinden sonra açılır: `z2o-os:deep-research` (ücretli sağlayıcı yalnız `paid_ok` ve `budget.py` ile) ya da oturum içi `slot:web_research`; reklam ve paywall metni iddiaları `slot:claims_check` ile ayrıca kontrol edilir.
- Yöntem: `phase:subscription-law` (slot `consumer_subscription_law`, `taslak`); sonuç birincil kaynak gelene kadar "doğrulanmadı" etiketiyle yazılır.

### 18.7 Dizin ve kanal politikaları (T)

Uygulama koşulu: `surfaces` içinde `tool:` varsa (B'de entegrasyon listelemesi de aynı tabloyu kullanır). Listeleme paketi F6'da (12.3), başvurular `start_after: F5 başı`.

| Kanal | Politika kuralı | Etkisi | Kaynak | Kanıt |
|---|---|---|---|---|
| Claude connector ve plugin dizini | Her ücretli Claude planı başvurabilir; her tool'da `title` + `readOnlyHint`/`destructiveHint`; kimlik doğrulamalı serviste OAuth 2.0; dolu test hesabı; gizlilik politikası, destek kontağı; yerel MCPB kabul edilmiyor; skill yalnız plugin içinde. Politika para ve kripto transferini yasaklar; uyum adımında "financial transactions" ve "sponsored content" beyanı | Build checklist'ine annotation, OAuth, test hesabı ve gizlilik politikası ilk sprintte girer; `destructiveHint` taşıyan tool'lar G kapısı mantığıyla tasarlanır | [Submission](https://claude.com/docs/connectors/building/submission), [Software Directory Policy](https://support.claude.com/en/articles/13145358-anthropic-software-directory-policy) | doğrulandı; harici abonelik kapısının politika durumu doğrulanmadı |
| Claude Verified | Varsayılan listeleme "Community"; yüksek faydalı listelemeler otomatik olarak Verified incelemesine alınır (başvuru yok); etiket reviewer'ın her tool'u test etmesinden sonra verilir | Verified bir kapı ölçütü değildir; tool hata oranı ve kullanım ilk 30 gün izlenir | [Verification](https://claude.com/docs/connectors/verification) | düzeltildi (otomatik olan etiket değil, incelemeye yükseltme) |
| ChatGPT plugin dizini | Yalnız doğrulanmış birey ya da organizasyon; dolu demo hesabı; dijital ürün, abonelik, token/kredi satışı ve upgrade tanıtımı yasak; eşitlik kuralı; ada "MCP/Plugin" eklemek ve metadata ile modeli yönlendirmek yasak; 13-17 yaş dahil genel kitle, 18+ yok. Dizin ChatGPT ve Codex'te ortak | OpenAI org doğrulaması hafta 0'da (19.3); listing = örnek prompt seti + tool açıklaması | [OpenAI submission guidelines](https://developers.openai.com/apps-sdk/app-submission-guidelines) | doğrulandı; app dizininin Plugin Directory'ye taşınma tarihi (9 Temmuz 2026) doğrulanmadı |
| Chrome Web Store | Affiliate politikası 10 Haziran 2025'ten beri uygulamada: kullanıcı eylemi ve o andaki doğrudan fayda şart, açıklama listing, UI ve kurulum öncesinde; monetizasyon ve paywall listing'de açıklanır | Affiliate ya da kupon enjeksiyonu iş modeli yapılmaz; uzantı tek gelir kanalı olmaz (toplu kaldırma riski) | [Chrome blog](https://developer.chrome.com/blog/cws-policy-update-affiliate-ads-2025), [Chromium grubu](https://groups.google.com/a/chromium.org/g/chromium-extensions/c/LUeUGdbQVHk/m/AjH424g2AAAJ) | affiliate doğrulandı; listing beyanı orta; kayıt ücreti tutarı doğrulanmadı |
| Slack Marketplace | Temmuz 2026'dan beri başvuru için en az 10 aktif workspace kurulumu, inceleme boyunca korunur; scope değişikliği yeniden inceleme ister | Slack başvurusu ilk 10 müşteriden sonra; inceleme süresi (2-3 ay) vendor beyanı, doğrulanmadı | [Slack changelog](https://docs.slack.dev/changelog/2026/09/01/slack-marketplace-install-requirement) | doğrulandı |
| HubSpot App Marketplace | En az 3 aktif, bağımsız production kurulumu; yalnız OAuth; ilk inceleme 10 iş günü; aynı anda 1 başvuru | 3 pilot müşteriyle başvuru | [HubSpot docs](https://developers.hubspot.com/docs/apps/developer-platform/list-apps/listing-your-app/app-marketplace-listing-requirements) | doğrulandı |
| Open VSX ve VS Code | VS Code Marketplace kullanım şartları Microsoft ürünleriyle sınırlı; fork'lar (Cursor vb.) Open VSX kullanır; Open VSX yayıncı doğrulaması 2026'da sıkılaştı | İki yere yayın; yayıncı doğrulaması baştan | [VS Code docs](https://code.visualstudio.com/docs/enterprise/extensions), [OpenSourceForU](https://www.opensourceforu.com/2026/06/eclipse-pushes-open-vsx-1-0-as-vendor-neutral-marketplace-alternative/) | doğrulanmadı (orta güven) |

### 18.8 Uygulama güvenliği

**Standartlar ve zorunlu taramalar:**

| Konu | Kural | Kaynak | Kanıt |
|---|---|---|---|
| Mobil güvenlik standardı | OWASP MASVS v2.1 (8 kategori, 24 kontrol, MASVS-PRIVACY eklendi), seviyeler MASTG profilleri; MASTG v2.0.0 ilk stabil sürüm. Varsayılan profil L1; sağlık, finans ve çocuk verisinde L2 | [MASTG releases](https://github.com/OWASP/mastg/releases), [MASVS releases](https://github.com/OWASP/owasp-masvs/releases) | doğrulanmadı (orta güven) |
| AI üretimi kod riski | Veracode 2025: 80 görev, 100+ LLM, vakaların %45'inde güvenlik açığı; XSS'te %86, log injection'da %88 başarısızlık. v1: 198 iOS AI app'inin 196'sında yanlış yapılandırma, Android AI app'lerinin %72'sinde hardcoded secret | [Veracode](https://www.veracode.com/press-release/ai-generated-code-poses-major-security-risks-in-nearly-half-of-all-development-tasks-veracode-research-reveals/), [CSA](https://labs.cloudsecurityalliance.org/research/csa-research-note-ai-codegen-vulnerability-debt-2026) | doğrulandı (vendor araştırması) |
| Paket halüsinasyonu | USENIX Security 2025: 16 model, 576 bin örnek; önerilen paketlerin %19,7'si yok; 205.474 benzersiz uydurma ad; açık modeller en az %21,7, ticari en az %5,2. Agent'ın eklediği her bağımlılık kayıt defteri kontrolünden geçer (paket var mı, yaşı, indirme sayısı); yeni bağımlılık insan kapısıdır (K5) | [arXiv](https://arxiv.org/abs/2406.10279), [arXiv HTML Bölüm 5.1](https://arxiv.org/html/2406.10279v3) | düzeltildi (%19,7 özette değil, gövdede) |
| Üç zorunlu tarama (v1 §5.3) | Her build'de: secret taraması (hardcoded anahtar), bağımlılık doğrulama (var olmayan paket), backend kural denetimi (Supabase RLS / Firestore rules). F5 güvenlik raporu `F5/guvenlik-raporu-{date}.md`, K5 ölçütü | v1 §4.6, §5.3 | v1'den |
| Web ve B, T yüzeyleri | OWASP web kontrolleri ve API güvenliği `/security-review` ile; repo çapı tarama `z2o-os:security-scan` (maliyet onayıyla) | Claude Code yerleşik komutu; z2o-os workflow'u | sentez |

**LLM uygulama güvenliği:**
- Lethal trifecta (17.1): kullanıcı verisine erişen, güvenilmeyen içerik işleyen ve dışarı iletişim kurabilen bir LLM özelliği bu üçünü aynı bağlamda birleştirmez; birleşmesi gerekiyorsa dışarı iletişim adımı kullanıcı onaylı aksiyondur.
- Enterprise ve B dalında prompt injection tespiti, veri sızdırma önleme ve adversarial test güvenlik sayfasında beyan edilir (18.5; ICONIQ, doğrulandı).
- MCP sunucusu (T): her tool'da `readOnlyHint`/`destructiveHint` doğru işaretlenir (18.7); yazma tool'ları ayrı kimlik ve kapsamla çalışır; tool açıklamalarına kullanıcı içeriği gömülmez.
- Kritik kapılarda en az bir deterministik kontrol + ayrı bağlamda şüpheci inceleme: aynı modelin farklı prompt'la "bağımsız" incelemesi gerçek bağımsızlık değildir (ops §6, orta güven).

**OWASP Top 10 for Agentic Applications 2026 eşlemesi** (yayın 9 Aralık 2025, [OWASP](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/); başlık adları ve sırası ikincil kaynaktan, [Modulos](https://docs.modulos.ai/frameworks/owasp-top-10-agentic); orta güven). Eşleme iki katmanlıdır: playbook'u yürüten agent ekibi ve ürünün kendi agentic yüzeyi.

| Başlık | Playbook agent ekibindeki kontrol | Ürün (T ve AI özellikli C/B) kontrolü |
|---|---|---|
| ASI01 Goal Hijack | Dış içerik (yorum, rakip sayfası) yalnız veri; talimat olarak işlenmez | Kullanıcı ve araç çıktısı sistem talimatından ayrılır |
| ASI02 Tool Misuse | Ölçüm agent'ı yalnız salt-okuma tool'u görür (17.1) | Yazma tool'ları `destructiveHint`, onay ve kapsamla |
| ASI03 Identity & Privilege Abuse | `ro-` önekli ayrı key; ASC `.p8` okunmaz (17.4) | Kullanıcı başına OAuth, en az yetki |
| ASI04 Supply Chain | Yeni bağımlılık insan kapısı; plugin kurulumu G4 | Bağımlılık doğrulama her build'de |
| ASI05 Unexpected Code Execution | Workflow adımları yalnız katalogdaki slot'larla; slot bağı `toolmap.py resolve` ile çözülür, bağ yoksa görünür fallback (Bölüm 21.1) | Kod çalıştıran özellik sandbox'ta |
| ASI06 Memory & Context Poisoning | Dış içerik memory, kural ve `state.json` karar alanlarına yazılmaz; `criteria[]` yalnız `gate.py derive` ile türetilir (Ek B) | Kalıcı kullanıcı belleğine yazım doğrulamalı |
| ASI07 Insecure Inter-Agent Communication | Alt workflow'lar yalnız dosya artefaktı üzerinden konuşur (Bölüm 4.1) | Agent'lar arası mesajda kimlik ve şema |
| ASI08 Cascading Failures | Kapı `durdur` ya da `netleştir` ise sonraki faz başlamaz | Hata yayılımında devre kesici |
| ASI09 Human-Agent Trust Exploitation | Karar her zaman insanda; onay paketi diff ve geri alma komutu taşır | Kritik aksiyonda açık kullanıcı onayı |
| ASI10 Rogue Agents | `guided` otomasyon; yan etkili adım yalnız kapıdan sonraki alt workflow'un ilk adımı (karar 5) | Aksiyon log'u ve kill switch |

**Bölüm 18 slot eşlemesi** (Bölüm 21.1):

| İş | Slot | Destek slot'ları | Not |
|---|---|---|---|
| Kod güvenliği incelemesi | `slot:security_review` | `slot:code_review` | `/security-review` yerleşik komutu ve `z2o-os:secure-coding` ana oturumda ayrıca kullanılabilir |
| Repo çapı tarama | `slot:security_review` | | `workflow:z2o-os:security-scan` (maliyet onayıyla) |
| KVKK, GDPR, DPIA | `slot:privacy_compliance` | `slot:legal_review` | `library:hukuk-uyum/privacy-compliance` |
| AI Act | `slot:privacy_compliance` | `slot:legal_review` | `library:hukuk-uyum/ai-governance` ana oturumda yolla okunur |
| SOC 2, ISO 27001 | `slot:legal_review` | `slot:privacy_compliance` | `library:hukuk-uyum/compliance-program` |
| Sözleşme ve DPA | `slot:legal_review` | | `library:hukuk-uyum/contract-review`; hukuki tavsiye değildir notu |
| Reklam ve paywall iddiaları | `slot:claims_check` | `slot:brand_voice_check` | Varsayılan bağ `hukuk-uyum` kümesinin uyum denetimi yöntemi (adı `tool-map.yaml`'da) |
| Mağaza uyumu kapısı (privacy label, Data safety, yaş, hesap silme, inceleme reddi) | `slot:store_compliance` | `slot:store_reviews` (red yanıtı), `slot:privacy_compliance` | `phase:store-compliance` (`taslak`); U1-U15 kontrol listesi |
| Abonelik tüketici hukuku kontrolü | `slot:consumer_subscription_law` | `slot:retention_mechanics`, `slot:claims_check` | `phase:subscription-law` (`taslak`) |

