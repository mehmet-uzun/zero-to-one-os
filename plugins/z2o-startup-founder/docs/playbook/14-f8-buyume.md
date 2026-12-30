## 14. F8 Büyüme motoru

Bu faz, organik tutmayı kanıtlanmış ürünü ölçülebilir bir büyüme motoruna çevirir: ödemeli edinim, kreatif üretim hattı, referral, lifecycle mesajlaşma, satış hattı (B), marketplace ve partnerlik (B, T), PR ve topluluk, destek ve müşteri başarısı. Çıktısı `{artifact_root}/<slug>/F8/` altındaki plan dosyaları (`kanal-plani.md`, `kreatif-matrisi.md`, `satis-hatti.md`, `destek-cs.md` ve diğerleri) ile K8 kapı paketidir. Kapısı **K8 BİRİM EKONOMİ**'dir. Faz F8 adını taşısa da bazı kulvarları omurga sırasından önce açılır (`start_after`, bkz. 14.5, 14.6 ve 14.13); bu bölüm o kulvarların kurallarını da tek yerde tutar.

**Ortak kurallar**

| # | Kural | Gerekçe ve kaynak |
|---|---|---|
| O1 | Giriş: C'de ödemeli edinim yalnız K7 sonrası (organik tutma kanıtı). B ve T'de ödemeli edinim F6'dan sonra açılabilir; B satış hattı F2'den, T dizin başvuruları F5 başından itibaren kulvar olarak yürür. | (c) `start_after` tablosu; RT 8 |
| O2 | Ön koşul: K5 aktivasyon event'i (`first_action` / `activated` / `tool_call`) PASS olmadan K8 değerlendirilmez ve ödemeli edinime bütçe açılmaz. Event görünmüyorsa harcanan para ölçülemez. | Ek H (K8 → K5.event) |
| O3 | Para kuralı: reklam harcaması `ad_spend` kovasındandır. Kova tavanı ve haftalık limit F0'da `state.json` `budget.ad_spend` alanına yazılır; `budget.py` bu kovayı global aylık tavana saymaz. Yeni kampanya, bütçe artışı ve teklif stratejisi değişikliği `always_ask`: onay paketi (ne, hangi hesap, ne kadar, geri alma) ve açık onay. Ücretli araç ve üretim kredisi (video üretim aracı (slot:video_production), görsel üretim aracı (slot:image_generation), Gemini API, lifecycle araç aboneliği) `tooling` kovasındandır, önce `budget.py`. | Bölüm 4.8; insan kapıları (Bölüm 0.4) |
| O4 | Üretim agent, yayın ve yükleme insan. Reklam kreatifi, lifecycle şablonu, outbound dizisi, destek makrosu, PR metni onay paketi (`slot:approval_package`) üzerinden G1'den geçer. Agent reklam hesabına yazmaz, kampanya açmaz, bütçe değiştirmez. | [Anthropic Growth Marketing](https://claude.com/blog/how-anthropic-uses-claude-marketing) (CSV yüklemeden önce elle inceleme, doğrulandı); ops §4 |
| O5 | Reklam platformu verisi salt-okuma yoluyla okunur. Meta ve TikTok resmi MCP'leri okuma ile yazmayı birlikte açar (TikTok doğrulandı; Meta için ikincil kaynakta salt-okuma kapsam katmanı var, doğrulanmadı); bu yüzden ölçüm v2.0'da export dosyasıyla, bağlantı kurulursa (Bölüm 17) yalnız okuma kapsamlı token ya da Composio insights tool'larıyla yapılır. Composio kullanılırsa `UYARI (dış veri)`. | [dat §5, §8]; [TikTok MCP](https://ads.tiktok.com/resources/help/article/about-tiktok-for-business-mcp-server) |
| O6 | Ayrım (lethal trifecta): web tarayan araştırma agent'ı ile reklam hesabı, CRM ya da kullanıcı verisi okuyan agent ayrı bağlamda çalışır; araştırma çıktısı yalnız dosya olarak aktarılır. | [Simon Willison](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/) (doğrulandı) |
| O7 | Fiyat değişikliği bu fazın kararı değildir: fiyat testi F9 deney döngüsünde (15.4) yürür; her canlı fiyat değişikliği `always_ask`. | Bölüm 8.4, 16 |
| O8 | Marka sesi `brand.entity` kural paketinden gelir (Bölüm 21.6); yayına giden metin `slot:brand_voice_check` ile en az 8/10 alır. Reklam ve pazarlama iddiaları `slot:claims_check` ile kontrol edilir; ürün anayasasındaki yasak iddialar (sağlık, kesinlik, garanti) geçerlidir. | Bölüm 8.3, 21.6 |
| O9 | AI üretimi kreatif yayından önce platform etiketleme kuralından geçer (14.2 tablosu, Bölüm 18.1). | [dsg §6] |
| O10 | Her motorun ölçüsü F9 Pazartesi tablosuna akar (15.1); F8 kendi tablosunu tutmaz. Doğrulanmamış eşik karar kuralı yapılmaz: agent sinyali işaretler, karar insanda. | Bölüm 0.5 |

**Dal özeti**

| Motor | C consumer abonelik | B B2B/SaaS | T tool/agent-native |
|---|---|---|---|
| Ödemeli edinim (14.1) | Meta merdiveni, Apple Ads, creator, TikTok Spark | LinkedIn TLA, yüksek niyetli arama, retargeting | Geliştirici içerik sponsorluğu, entegrasyon ortaklığı |
| Kreatif (14.2) | Hook bankası → kavram matrisi → AI üretim → CPP/CSL | Kanıt varlıkları: vaka çalışması, teknik doküman, webinar | Listeleme görselleri, örnek prompt seti |
| Referral (14.3) | İki taraflı ödül, paylaşım ekranı | Workspace daveti | Paylaşılabilir çıktı |
| Lifecycle (14.4) | Push, winback, In-App Events | Onboarding ve trial e-posta dizisi | Transactional + kurulum yardım dizisi |
| Satış (14.5) | Yok | PQL → AE, demo, POC/FDE, güvenlik anketi, SOC 2 | Self-serve; kurumsalda admin onayı |
| Marketplace (14.6) | Uygulanmaz | AWS, Microsoft, HubSpot, Slack, AppExchange, M365 | Claude, ChatGPT, IDE, Raycast, Gemini CLI |
| PR ve topluluk (14.7) | Basın son sırada; duyuru kanalı | Niş yayın + kurucu hikayesi; müşteri kanalı | Geliştirici bülteni, Discord, GitHub Discussions |
| Destek ve CS (14.8) | Self-servis yardım, iptal/iade yanıtı | Onboarding hizmeti, sağlık skoru, expansion | Doküman, issue, topluluk |
| K8 ölçütü | CPI < RPD, 50 event/hafta, D60 RPD > CPI | NRR ≥ %100, GRR ≥ %80 | Action başı marj > 0 |

### 14.1 Paid edinim

**v1 §10 (aynen, Andromeda satırı düzeltildi)**

Paid, organikte tutan kreatifi büyütür; kuralı tek cümle: CAC < LTV ise bas, değilse basma. 2026'da Meta'nın yapısı basitleşti (1 kampanya → 1 ad set → 3-5 kreatif, Advantage+ varsayılan), ama learning phase şartı sabit: ad set başına 7 günde en az 50 optimizasyon event'i. Bu şart, düşük bütçede purchase'a optimize etmenin neden çalışmadığını açıklar.

v2 notu (K8): lansmandan sonraki ilk 90 günde gerçek LTV yoktur. "CAC < LTV" kuralı F8'de "CPI < RPD" ve "D60 RPD > CPI + tahmini LTV yöntemi yazılı" olarak uygulanır; gerçek LTV/CAC > 3 yalnız 12 aylık veriyle F9'da (15.3, 15.7) değerlendirilir (RT 10).

**v1 §10.1 Meta Ads: kurallar ve kaynakları**

| Kural | Resmi mi? | Detay | Kaynak |
| --- | --- | --- | --- |
| 50 event / 7 gün / ad set | Evet | Meta örneği: 10 USD CPI'da günde ~80 USD gerekir | [Meta](https://developers.meta.com/horizon/resources/launch-ad-campaign/) |
| "25 event'e indi" | Hayır, doğrulanmadı | Üçüncü taraf iddiası |  |
| Bütçeyi 3 günde bir en fazla %20 artır | Hayır, folklor | Meta sayfasında bulunamadı; pratikte ani artış learning'i sıfırlıyor |  |
| Advantage+ app campaigns | Evet | Hedefler: APP_INSTALLS, OFFSITE_CONVERSIONS (purchase), ikisi birlikte, VALUE (purchase + revenue); AEM veya SKAdNetwork; 50 kreatif kombinasyonu sınırı | [Meta](https://developers.facebook.com/docs/app-ads/advantage-app-campaigns) |
| Value optimization | Evet (Meta iç deneyi) | Hacim optimizasyonuna göre %12-29 daha yüksek ROAS iddiası | [PPC Land](https://ppc.land/meta-enhances-ai-optimization-for-app-and-gaming-campaigns/) |
| Andromeda | Evet (düzeltildi) | Meta Engineering (2 Aralık 2024): retrieval aşaması, hiyerarşik indeks; model kapasitesinde 10.000x artış (v1'deki "10.000x karmaşıklık" ifadesi yanlıştı); inference QPS 3x+, özellik çıkarma 100x+; odak niş hedeflemeden kreatif çeşitliliğine kaydı | [Meta Engineering](https://engineering.fb.com/2024/12/02/production-engineering/meta-andromeda-advantage-automation-next-gen-personalized-ads-retrieval-engine/), [Jon Loomer](https://www.jonloomer.com/meta-andromeda/) |

**v1 §10.2 Optimizasyon merdiveni (bütçeye göre)**

| Günlük bütçe | Haftalık event | Optimize et | Yapı |
| --- | --- | --- | --- |
| 5-50 USD (test) | 50 purchase yok | Install veya qualified install (onboarding_complete custom conversion) | 8-10 ad set × 5-10 USD, aynı videonun 10 farklı hook'u, 72 saat bekle |
| 50-150 USD | 50+ trial / purchase | Purchase (revenue değeriyle) | 1 CBO kampanya, 1 geniş ad set (ilgi alanı yok), 3-5 kreatif: 2 tutan slideshow + 2 founder video |
| 150 USD üstü | 50+ purchase sürekli | Value optimization (min ROAS) | Kazanan 2-3 kreatife odak; yeni kreatif haftada 2 |

Türkiye için 5 USD/gün test yeterli; ABD için 10-15 USD. Ölçüt: beğeni ve yorum değil, CPI ve trial başlatma maliyeti; hedef CPI < RPD.

v2 notu: merdivenin her basamak geçişi bir bütçe değişikliğidir ve `ad_spend` onay paketinden geçer (O3). v1 §13.4'teki test (5 USD × 8 ad set) haftalık limit hesabına girer.

**v1 §10.3 Apple Ads (eski Apple Search Ads)**

| Konu | Durum | Kaynak |
| --- | --- | --- |
| Çoklu arama pozisyonu | Reklam üstte veya daha aşağıda çıkar; pozisyon seçilemez, ayrı teklif yok; iOS 26.2+; Mart 2026'da tüm pazarlar | [Apple Ads](https://ads.apple.com/app-store/help/ad-placements/0082-search-results) |
| Resmi dönüşüm | Üst pozisyon reklamlarında tap → install %60 üstü (Kas 2024-Eki 2025) | [Apple Ads](https://ads.apple.com/) |
| 2025 benchmark (üçüncü taraf) | TTR %9,7; CR %66,2; CPT 2,25 USD; CPA 3,76 USD; Kuzey Amerika en pahalı | [SplitMetrics](https://splitmetrics.com/blog/apple-search-ads-cost) |
| Aramadan gelen indirme | "%65" rakamı Apple'ın 2017 açıklaması; 2026 için yeniden açıklanmadı | [Marketing Dive](https://www.marketingdive.com/news/apple-rides-momentum-of-app-store-search-ads-into-new-countries/440932) |

Uygulama: Marka keyword'ü (SEARCH CTA'nın yarattığı aramayı rakipten koru) + 5-10 kategori keyword'ü; CPA < RPD olan keyword'leri büyüt.

v2 eki (Apple Ads ve CPP):

| Konu | Kural | Kaynak ve etiket |
|---|---|---|
| Ad group ↔ CPP | Ad group = tek keyword teması = tek CPP; CPP'den ad variation açılır, birini aktif etmek diğer custom ad'i duraklatır | [Apple Ads ad variations](https://ads.apple.com/app-store/help/ads/0078-manage-ad-variations) (doğrulandı) |
| CPP etkisi | Apple: CPP'ye yönlendirmede ortalama +2,5 puan dönüşüm (varsayılan %1,6'ya göre); Adapty (1M+ ad group): keyword eşleşmeli CPP ile %23 daha çok indirme | [Apple CPP](https://developer.apple.com/app-store/custom-product-pages/) (doğrulandı, Apple ortalaması); [Adapty](https://adapty.io/blog/custom-product-pages-app-store/) (doğrulandı, orta güven; tek vendor) |
| API geçişi | Campaign Management API v5'in 26 Ocak 2027'de kapanacağı ve Apple Ads Platform API 1.0'ın yerini aldığı | [PPC Land](https://ppc.land/apple-ads-platform-api-debuts-as-old-api-faces-2027-shutdown/) (doğrulandı, tek ikincil kaynak; Apple'ın kendi kapanış duyurusu açılmadı, geçiş takvimi Apple changelog'unda yeniden kontrol edilir). Platform API rate limit header'ları Apple dokümanında var ([Apple](https://developer.apple.com/documentation/apple-ads-platform-api/rate-limits.md), doğrulandı). Ölçüm entegrasyonu Bölüm 17'de |

**v1 §10.4 Creator ekonomisi: gerçekçi rakamlar**

| Model | 2026 verisi | Kaynak |
| --- | --- | --- |
| Sabit ücret | Anlaşmaların ~%80'i 300 USD altı; ortalama ödeme TikTok 186 USD, Instagram 193 USD; UGC ortalama 197 USD | [Collabstr 2026](https://collabstr.com/2026-influencer-marketing-report) |
| Nano (1-10 bin takipçi) | Reel/TikTok 200-500 USD; micro (10-100 bin) 800-2.500 USD | [Later 2026](https://later.com/blog/influencer-pricing-benchmarks-the-complete-2026-guide/) |
| Görüntüleme başı (clipping) | 1.000 izlenme başına 1-3 USD standart; 2026 ortasında tipik 0,50-1,50 USD | [Opus](https://www.opus.pro/blog/whop-content-rewards), düşük güven |
| Kaynak dokümandaki "5-15 USD CPM" | Doğrulanamadı; fetch edilen kaynaklar 3 USD üstünü olağandışı sayıyor |  |

Kural: İlk 1.000 indirme için 10 micro/nano creator ile görüntüleme başı anlaşma (1.000 izlenme başına 1-3 USD, SEARCH CTA zorunlu, %20 affiliate kodu); 100 bin izlenme ≈ 100-300 USD; %1-3 dönüşümle 1.000-3.000 indirme. Büyük creator CPM kabul etmez; alternatif, creator'ın tutan videosunu Spark Ads ile büyütmek.

v2 notu: creator ödemesi `ad_spend` kovasından, sözleşme ve ödeme onay paketiyle; creator videosu sentetik insan ya da ses içeriyorsa 14.2 etiketleme tablosu uygulanır. "5-15 USD CPM" (doğrulanmadı) bütçe hesabına girmez.

**v1 §10.5 72 saat ve ölçek kuralları**

1. Kampanyayı 3 saat sonra kapatma; 72 saat beklemeden karar yok.
2. Hedef CPI/RPD üstündeki ad set kapanır; altındaki 2-3 günde bir kademeli artar (ani büyük artış learning'i sıfırlar; %20 rakamı folklor ama ihtiyatlı).
3. Kazanan 2-3 ad sete odaklan; kaybedenleri kapat.
4. Tutan organik video bulundu mu, 10 USD ile Meta'da bas; zaten tuttuğu kanıtlı.
5. first_action %70 altındaysa paid durur (Bölüm 6).

v2 notu: madde 5'teki "Bölüm 6" v2'de Bölüm 10 (F4) ve 11.8'dir. %70 eşiği v1 kaynak dokümanındandır, bağımsız benchmark değildir (K5'te yönlendirici); paid durdurma kararı insan verir. Kapatma ve artırma kararlarını agent önerir, insan uygular (O3, O4).

**v1 §10.6 Kanal karışımı özeti**

| Aşama | Kanal | Bütçe | Çıkış ölçütü |
| --- | --- | --- | --- |
| 0-1.000 indirme | TikTok/IG organik + founder video + creator görüntüleme başı | 0-300 USD | RPD ölçüldü |
| 1.000-10.000 | Meta test (install/qualified install) + Apple Ads marka keyword | 150-1.500 USD/ay | CPI < RPD, 50 event/hafta |
| 10.000+ | Meta purchase / value, Apple Ads kategori, TikTok Ads (Spark) | RPD × indirme hedefi | LTV/CAC > 3 |

**Dal B: ödemeli edinim**

| Kural | Açıklama | Kaynak ve etiket |
|---|---|---|
| Önce Day One listesi | Kazanan vendor'ların %95'i alıcının ilk günkü listesinde; ilk temas yolculuğun %61'inde, temasın %79'unu alıcı başlatıyor. Bütçe önce GEO, review siteleri ve karşılaştırma sayfalarına (12.2), sonra paid'e | [6sense 2025](https://6sense.com/report/buyer-experience/) (doğrulandı) |
| AI chatbot kanalı | B2B alıcılarının %51'i araştırmaya AI chatbot ile başlıyor; %69'u chatbot önerisiyle ilk planladığından farklı vendor seçti | [G2](https://company.g2.com/news/g2-research-the-answer-economy) (doğrulandı; "vendor değiştirdi" ifadesi düzeltildi) |
| LinkedIn Thought Leader Ads | Kurucu ya da uzman profilinden TLA, şirket sayfası reklamından önce; ölçüt CTR değil pipeline. Tek ajans verisi: medyan CTR %2,68, CPC 2,29 USD; single image CTR %0,42, CPC 13,23 USD; aynı veri yüksek CTR'nin pipeline'ı öngörmediğini söylüyor | [ZenABM](https://zenabm.com/blog/linkedin-ads-benchmarks) (doğrulanmadı, tek ajans; rakamlar karar eşiği değil) |
| Yüksek niyetli arama | Google Ads'te kategori, "alternatif" ve "vs" sorguları; açılış sayfası 12.2'deki karşılaştırma ve fiyat sayfaları | [b2b §8] (sentez) |
| Retargeting | Fiyat, güvenlik ve entegrasyon sayfasını ziyaret eden hesaplara; PQL tanımıyla hizalı (14.5) | (sentez) |
| Marka ve talep ayrımı | Bütçede marka/talep yaratma ile aktivasyon ayrı satırlar. "95-5 kuralı" ve "%60/40" oranı | [CustomerThink](https://customerthink.com/?p=1033473) (doğrulanmadı, sezgisel; oran karar kuralı değil) |

**Dal T: ödemeli edinim**

Tool/agent-native üründe klasik paid neredeyse yoktur (b2b §12, sentez). Kanallar: geliştirici bülteni ve podcast sponsorluğu, entegrasyon ortaklığı (ortak ürünün dokümanında ve dizininde yer), içerik sponsorluğu. Ölçüt kurulum ve haftalık aktif bağlantıdır, tıklama değil. Bütçe `ad_spend` kovasından; `start_after: F6`.

**Dal H:** iki huni ayrı bütçelenir: bireysel plan C kurallarıyla (mobilse Meta ve Apple Ads), takım planı B kurallarıyla. Pazartesi tablosu iki blokludur (15.1).

### 14.2 Kreatif üretim hattı ve yorgunluk

**Ortak: hat**

| Adım | İş | Kural | Kaynak ve etiket |
|---|---|---|---|
| 1 | Hook bankası (F6, 12.6) | v1 §9.3 bankası tek kaynak; yeni hook'lar F9 hook testinden gelir | v1 §9.3 |
| 2 | Kavram matrisi | Persona × hook türü × format × duygu. Kozmetik varyant (başlık, renk) kavram sayılmaz | [dsg §7] (sentez); Meta'ya göre çeşitlendirilmiş kreatif CPA'da %32'ye kadar iyileşme ([B&T, 2023](https://www.bandt.com.au/creative-is-the-new-targeting-5-tips-from-meta-to-maximise-ad-performance/), doğrulandı, zayıf kaynak, Andromeda öncesi) |
| 3 | Sabit format sütunları | "Tutorial" ve "testimonial" matriste sabit sütun; before/after yalnız install ile değil D7 ile değerlendirilir. AppsFlyer 2025: Social'da UGC tutorial %45 daha yüksek IPM ve %17 daha güçlü D7; GenAI'da UGC testimonial %36 daha yüksek retention; before/after 3,68 IPM ama en düşük D7 | [AppsFlyer (Silicon)](https://www.silicon.co.uk/press-release/appsflyers-2025-creative-report-reveals-how-ai-and-emotion-drive-creative-performance) (doğrulandı, tek vendor kaynağı) |
| 4 | Haftalık kavram kotası | Kazanan nadirdir: oyun dışı app'lerde en iyi %2 kreatif harcamanın %43'ünü alıyor. Test hacmi "kazananı bulana kadar" değil sabit haftalık kota. Ölçek basamağında (150 USD+/gün) haftada 2 yeni kreatif (v1 §10.2); kavram başına 2-3 varyasyon | AppsFlyer (doğrulandı); kavram başına varyasyon sayısı [Segwise](https://segwise.ai/blog/meta-andromeda-update-creative-strategy-2026) (doğrulanmadı, vendor) |
| 5 | AI üretim | Keşif Veo Lite/Fast ve Nano Banana batch; final Veo Standard. Her üretim adımında en az 2 sağlayıcı (kapanan araç riski) | Aşağıdaki araç tablosu |
| 6 | Etiketleme kontrolü | Platform kuralı tablosu (aşağıda) ve Bölüm 18.1; app kendi içinde AI medya üretiyorsa C2PA metadata ürün gereksinimidir (F5) | [dsg §6] |
| 7 | Marka ve iddia | `slot:brand_voice_check` ≥ 8; `slot:claims_check`; ürün anayasası | O8 |
| 8 | Mağaza eşleme (C) | Her reklam kavramı bir mağaza sayfasıyla eşleşir: iOS CPP (en çok 70), Play CSL (en çok 50) | [Apple CPP](https://developer.apple.com/app-store/custom-product-pages/), [Google Play CSL](https://google.play/business/customstorelistings/) (doğrulandı) |
| 9 | G1 ve yükleme | Onay paketi (`slot:approval_package`); yükleme insan | O4 |
| 10 | Yenileme sinyali | Aşağıdaki yorgunluk tablosu; sinyal agent'tan, karar insandan | |

**AI üretim araçları (fiyatlar kullanmadan önce yeniden kontrol edilir)**

| Araç | Durum ve fiyat | Kural | Kaynak ve etiket |
|---|---|---|---|
| Veo 3.1 (Gemini API) | Saniye başına, sesli: Standard 0,40 USD (720p/1080p), 0,60 (4K); Fast 0,10 / 0,12 / 0,30; Lite 0,05 / 0,08, 4K yok; ücretsiz katman yok; yalnız başarılı üretim ücretlenir | Varyant keşfi Lite/Fast, final Standard. Örnek: 20 varyant × 8 sn Fast 1080p ≈ 19 USD (sentez hesap) | [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing) (doğrulandı) |
| Nano Banana | Nano Banana 2 ≈ 0,067 USD (1K), Pro ≈ 0,134 (1K/2K), batch yaklaşık yarı fiyat; daha ucuz Nano Banana 2.1 ve 2 Lite (1K ≈ 0,0336); Gemini 2.5 Flash Image 2 Ekim 2026'da kapandı | Statik reklam ve mağaza görseli varyantında batch ve ucuz modeller; eski model ID'leri pipeline'dan çıkar | [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing) (doğrulandı) |
| Sora 2 | API 24 Eylül 2026'da kaldırıldı, resmi ikame yok (duyuru 24 Mart 2026); consumer app kapanış tarihi (26 Nisan 2026) | Playbook ve pipeline'da Sora referansı yok | [OpenAI deprecations](https://developers.openai.com/api/docs/deprecations) (doğrulandı); consumer app tarihi (doğrulanmadı, ikincil) |
| Kling, Runway ve diğer video üretim araçları (`slot:video_production`) | Plan ve kredi fiyatları yalnız ikincil kaynaklarda; bazı araçların ücretsiz planında ticari hak yok | Ticari reklamda yalnız ücretli plan; harcama `tooling` kovası ve global aylık tavan (`budget.py`) | [dsg §5] (doğrulanmadı, ikincil fiyatlar) |
| Yerel programatik video aracı (`slot:video_production`) | Ücretsiz | Hareketli metin, ürün ekranı ve altyazılı kurgu için ilk tercih | Envanter §1.8 |

**AI içerik etiketleme (yayın öncesi kontrol)**

| Platform | Kural | Kaynak ve etiket |
|---|---|---|
| Meta | Meta'nın kendi GenAI araçlarıyla belirgin düzenleme ve fotogerçekçi AI insan: "AI info" etiketi. Üçüncü taraf AI araçlarıyla yapılan reklamlar sektör standardı sinyallerle tespit edilip "About this ad" içinde AI info ile işaretleniyor (Haziran 2026). Sentetik insan ya da UGC kullanan reklam "etiketli" varsayılır; etiketin performans etkisi A/B ile ölçülür, gizlenmeye çalışılmaz. Siyasi reklamda gerçekçi AI beyanı zorunluluğu | [Meta Newsroom](https://about.fb.com/news/2025/02/gen-ai-transparency-metas-ads-products/) (düzeltildi: etiket yeri); siyasi reklam beyanı (doğrulanmadı) |
| TikTok | Organikte gerçekçi AI içerik etiketi zorunlu; C2PA ile dışarıdan yüklenen AIGC otomatik etiket. Reklamda görünür AI etiketi şartı (Temmuz 2026) | [TikTok topluluk kuralları](https://www.tiktok.com/community-guidelines/en/integrity-authenticity); reklam kuralı ve tarihi (doğrulanmadı): yayından önce Business Help Center'da kontrol |
| YouTube | Gerçek sanılabilecek sentetik içerikte beyan zorunlu; açıkça gerçek dışı, animasyon, senaryo yardımı muaf. Beyan erişimi ve para kazanma uygunluğunu düşürmez; tekrarlayan beyansızlıkta içerik kaldırma ya da YPP'den uzaklaştırma | [YouTube blog](https://blog.youtube/news-and-events/disclosing-ai-generated-content), [YouTube Help](https://support.google.com/youtube/answer/14328491?hl=en) (doğrulandı) |
| AB | Etiketleme Code of Practice (10 Haziran 2026): sağlayıcı için gerektiğinde en az iki katmanlı makine okunur işaret; C2PA Kod'da adıyla geçmez, imzalı metadata alt tedbiri için kriterleri karşılayan tek yaygın teknoloji olarak yorumlanır | [Komisyon](https://digital-strategy.ec.europa.eu/en/news/commission-publishes-code-practice-marking-and-labelling-ai-generated-content), [IPTC](https://iptc.org/?p=9208) (düzeltildi, nüans); ayrıntı Bölüm 18.1 |

**Yorgunluk ve yenileme**

| Konu | Kural | Kaynak ve etiket |
|---|---|---|
| Yenileme tetikleyici (başlangıç önerisi) | Soğuk kitlede frekans 2,5 üstü; CTR'de 3-7 günde %20-30 düşüş; açıklayıcı açık artırma olayı yokken CPA artışı. Takvim tabanı: Meta 3 hafta, TikTok 1 hafta | [Admiral Media](https://admiral.media/?p=282319), [Superads](https://www.superads.ai/blog/creative-refresh-cadence) (doğrulanmadı, vendor). Karar kuralı değil: agent sinyali işaretler, yenileme kararı insan; eşikler ilk 90 günde kendi hesap verisiyle kalibre edilir |
| Meta Creative Diversity skoru | Ads Manager'da ad set başına çeşitlilik değerlendirmesi ve benzerlik eşikleri iddiası | [Common Thread](https://commonthreadco.com/blogs/coachs-corner/metas-new-creative-diversity-score-is-live-in-ads-manager-what-ecommerce-brands-must-act-on-now) (doğrulanmadı); skor görünürse bilgi satırı, eşik karar kuralı değil |
| Reklam yenileme döngüsü (haftalık) | Performans export'u (`F9/raw/`) → düşük performanslı kreatif tespiti → kavram matrisinden varyant üretimi (evaluator-optimizer: marka sesi, karakter limiti, iddia kontrolü) → G1 onay paketi → insan yükler | [Anthropic Growth Marketing](https://claude.com/blog/how-anthropic-uses-claude-marketing) (doğrulandı, reklam başına 30 dk'dan 30 sn'ye, şirket anlatımı); döngü ayrıntısı ([Anthropic case study](https://www.anthropic.com/news/how-anthropic-teams-use-claude-code), doğrulanmadı, sayfa açılmadı) |

**Dal B: kanıt varlıkları.** B2B'de kreatif hacim değil kanıttır: vaka çalışması, teknik doküman (aynı zamanda AI arama ve agent'lar için kaynak), webinar. Her tasarım ortağı ya da pilot müşteriden bir vaka çalışması sözleşmeye bağlanır (sentez; vaka çalışması için güvenilir benchmark yok). Webinar hedef önerisi kayıt→katılım %50+ ve ortalama izlenme 40 dk+; ON24 2025 verisi ortalama etkileşim ≈ 49 dk, kayıt→katılım %60 ([ON24](https://www.on24.com/blog/key-takeaways-from-the-webinar-benchmarks-report/), doğrulanmadı, orta güven; hedef sentez). Paid kreatifte TLA metni kurucu sesiyle, iddialar vaka çalışmasına bağlı.

**Dal T: listeleme kreatifi.** Claude dizininde MCP App için 3-5 PNG, en az 1000 px; video ve GIF kabul edilmez ([Claude docs](https://claude.com/docs/connectors/building/submission), doğrulandı). ChatGPT dizininde ekran görüntüsü yerine örnek prompt seti ve tool açıklaması öne çıkar; ada "MCP/Plugin" eklemek ve metadata ile modeli yönlendirmek yasak ([OpenAI](https://developers.openai.com/apps-sdk/app-submission-guidelines)). Kreatif iş paketi = örnek prompt seti + tool açıklaması + kısa demo videosu (web ve README için).

### 14.3 Referral ve viralite

**v1 §11 (aynen)**

Referral iki taraflı, activation milestone anında ve ödülü düşük maliyetli yüksek değerli (premium erişim) olduğunda çalışır; indirim değil. Kanıt kalitesi düşük: iki taraflı ödülün etkisi için satıcı verileri çelişiyor (+%85'e karşı +%29 katılım), "CAC'ı %50 düşürür" iddiası ve "ödül maliyeti CAC'ın %30'unu geçmesin" kuralı kaynaksız; en sağlam veri, referansla gelen müşterinin yaşam boyu değerinin %16-25 daha yüksek olduğu akademik çalışma ([AMA](https://www.ama.org/2019/11/20/maximizing-the-benefits-of-customer-referrals/)).

**v1 §11.1 Tasarım kuralları**

| Öğe | Kural | Örnek |
| --- | --- | --- |
| Ödül | İki taraflı; premium gün, kredi, ek karakter; indirim değil | "Sen de 7 gün Pro kazan, arkadaşın da" |
| Zamanlama | first_meaningful_action tetiklenince, dopamin anında; 3 gün sonra değil, signup'ta değil | "Harikasın, ilk seansını bitirdin. Bir arkadaşına da hediye et." |
| Hook | Referral mesajı da kancalı | "Pro sporcuların antrenörü var, arkadaşınla paylaş, ikinizin de olsun" |
| Maliyet | Ödülün marjinal maliyeti sıfıra yakın (7 gün Pro), algılanan değeri yüksek (5 USD) | Kaynak dokümanın "%30 CAC" kuralı kaynaksız; kendi hesabın: ödül maliyeti ≤ referansla gelen kullanıcının ilk ay brüt kârı |
| Takip | Referral source alanı CRM/PostHog'da | Referansla gelen kullanıcının D30 retention'ını ayrı kohort olarak izle |

**v1 §11.2 Paylaşım ekranı (sendability'nin ürünleşmiş hali)**

1. Tek ekran görüntüsünde anlaşılır: skor, karakter durumu, seri.
2. Marka adı ve SEARCH CTA görüntünün içinde; link yok.
3. Duygusal: gurur ("bugün main character oldun"), utanç ("hayvanın aç"), merak ("aura skorun 30 düştü").
4. Her gün yeni bir paylaşılabilir durum üretir (günlük sıfırlanan problem ile aynı mekanik).

**v1 §11.3 Sosyal mekaniklerle birleşme**

İki kişilik mekanikler (Pengu, couple app'leri, ikili nefes) referral'ı ürüne gömer: ikinci kullanıcı olmadan ürün çalışmaz. Bu, "davet et" butonundan daha güçlü bir viral katsayı üretir ve Day 30 retention'ı da taşır (Bölüm 7.3).

**v1 §11.4 Ölçüm**

| Metrik | Hedef | Not |
| --- | --- | --- |
| Referral ile gelen indirme payı | %10-20 (satıcı verileri %20-40 SaaS, consumer için daha düşük varsay) | Kaynak: [GrowSurf](https://growsurf.com/statistics/saas-referral-statistics/), düşük güven |
| Aktif kullanıcı katılım oranı | %10-15 |  |
| Referansla gelen D30 retention | Organikten yüksek olmalı | AMA çalışması yönü |
| Blended CAC değişimi | Referral açıldıktan 4 hafta sonra | Hedef -%20; "-%50" iddiası doğrulanmadı |

v2 notları: v1'deki "Bölüm 6" ve "Bölüm 7.3" atıfları v2'de Bölüm 10.5 ve 10.9'dur. "CAC -%50" ve "ödül ≤ %30 CAC" (doğrulanmadı) karar kuralı değildir; maliyet kuralı v1'in kendi hesabıdır (ödül maliyeti ≤ ilk ay brüt kâr). Paylaşım ekranında ve referral mesajında sosyal kanıt yalnız güncel puan ve yazarı izin vermiş yorumla kullanılır; Google Play açıklamasında atıfsız ya da anonim kullanıcı yorumu yasaktır ([Apple](https://developer.apple.com/app-store/ratings-and-reviews/), [Google Play metadata](https://support.google.com/googleplay/android-developer/answer/9898842?hl=en), doğrulandı).

**Dal B: workspace daveti.** Viralite ekip genişlemesidir: ekip daveti aktivasyon ve PQL tanımının bileşenidir (14.5) ve `workspace_invite` event'iyle ölçülür (11.8). Freemium yalnız viral ya da ekip genişlemesi varsa seçilir ([ChartMogul](https://chartmogul.com/reports/saas-conversion-report/), doğrulandı). Marketplace eşikleri de ekip yayılımına bağlıdır (HubSpot 3, Slack 10 aktif kurulum; 14.6).

**Dal T: paylaşılabilir çıktı.** Aracın ürettiği çıktı (rapor, MCP App arayüzü, CLI çıktısı bağlantısı) markayı ve kurulum yolunu taşır; paylaşım alıcıyı dizin listesine götürür (sentez). Ölçüm: paylaşımdan gelen kurulum (`connection_added`, kaynak alanı).

### 14.4 Lifecycle mesajlaşma

**v1 §7.5 Push ve winback (aynen)**

| Tetik | Mesaj | Kural |
| --- | --- | --- |
| Seri tehlikede | "12 saat kaldı, 5 dakikada kurtar" | Davranış tetiklemeli, saat tetiklemeli değil |
| Yarım kalan seans | "Dün başladığın şeyi bitirmeye ne dersin?" | Zeigarnik |
| 7 gün gelmedi | "Programın seni özledi" + aha ekranı görseli | Winback, yeni kullanıcıdan ucuz |
| Haftalık hedef | "%75 tamamlandı" | Açık döngü |

Daha az ve daha akıllı push: günde 1 sabit bildirim değil, davranış tetiklemeli. Retention'da %5 artışın kârı %25-95 artırdığı iddiası yaygın ama kaynağı 1990'ların Bain çalışmasına dayanır; 2026 consumer app'i için yön doğru, rakam doğrulanmalı.

v2 notu: "%5 retention = %25-95 kâr" (doğrulanmadı, rakam eski) hiçbir hesaba girmez.

**Ortak: kurallar**

| Kural | Açıklama | Kaynak ve etiket |
|---|---|---|
| Push izni | Aylık izin oranı medyanı Android %53,3, iOS %48,85 (2025 verisi); dikey dağılım geniş (iOS Retail tabanı %18,1). İzin istemi aha ekranından sonra. Hedef: medyan civarı (%50) taban, üstü iyi; "iyi %65+" eşiği öneri | [Airship 2026](https://www.airship.com/mobile-app-push-notification-benchmarks-for-2026/) (doğrulandı); %65 eşiği (sentez) |
| Push açılma | iOS doğrudan açılma medyanı yıllık %13,71 düştü: push frekansla değil kişiselleştirmeyle büyür | Airship (doğrulandı) |
| Teslim edilebilirlik | İlk e-postadan önce ayrı gönderim alt alan adı, SPF + DKIM + DMARC hizalı, tek tıkla abonelikten çık, liste temizliği. K6 ölçütü; F8'de yeni akış açılmadan yeniden kontrol | [SendGrid](https://sendgrid.com/en-us/blog/outlook-new-email-sender-requirements) (doğrulanmadı, orta güven); Bölüm 12.5 |
| Araç maliyeti büyümesi | Araç seçimi 12.5'te. F8'de MAU büyüdükçe `tooling` kovası izlenir: OneSignal Growth 19 USD/ay + 0,012 USD/MAU (in-app dahil), MAU izin vermeyeni de sayar; 10 bin MAU ≈ 139 USD/ay. Loops Growth 49 USD/ay (5.000 aboneye kadar). Customer.io Essentials 100 USD/ay (5.000 profil), 10 milyon USD altı yatırım almış şirkete 1 yıl ücretsiz | [OneSignal](https://onesignal.com/pricing), [Loops](https://loops.so/pricing), [Customer.io](https://customer.io/pricing) (doğrulandı); 10 bin MAU hesabı (sentez; 1.000 MAU üstü tüm MAU mu aşan kısım mı ücretleniyor, doğrulanmadı); OneSignal Free 1.000 MAU sınırının 1 Ekim 2026 yürürlüğü (doğrulanmadı) |
| Onay | Akış şablonu ve metinleri G1 onay paketinden geçer; akışın araçta canlıya alınması insan tarafından, onaylı paketten yapılır. Agent lifecycle aracında akış yayınlamaz | O4 |

**Dal C.** v1 §7.5 tetikleri + In-App Events (App Store): ASC'de 15 onaylı, mağazada 10 yayında, en çok 31 gün, başlangıçtan en çok 14 gün önce tanıtılabilir ([Apple](https://developer.apple.com/app-store/in-app-events/), doğrulandı). Winback e-postası yalnız e-posta izni olan kullanıcıya. Mobil abonelik hunisinde cancel flow ve dunning `slot:retention_mechanics` ile (Bölüm 16).

**Dal B.** Onboarding ve trial dizisi: trial ürünlerinin %62'si 14 gün kullanıyor, 14 gün varsayılan. Kartsız trial free-to-paid iyi %4-6, çok iyi %10-15; kartlı ortalama ~%30 (kartsızın 5x+). Kartsız trial geniş huni ve düşük dönüşüm demektir; aktivasyon e-postası ve PQL ile birlikte işler ([ChartMogul](https://chartmogul.com/reports/saas-conversion-report/), doğrulandı; rakamlar katılımcı tahmini, denetlenmiş ürün verisi değil). Varsayılan araç Loops (≤ 5.000 abone), davranış tetikli çok kanallı akış gerekiyorsa Customer.io.

**Dal T.** Transactional + lifecycle tek araçta (Loops). Tetikler: bağlantı eklendi ama ilk başarılı `tool_call` yok → kurulum yardım e-postası; `tool_error` art arda → hata dokümanı bağlantısı; kullanım limiti yaklaştı → plan bilgisi (dizin içinde değil, kendi kanalımızda; dizinlerde upgrade tanıtımı yasak, Bölüm 18.7). Tetik seti sentezdir.

### 14.5 Satış hattı (B)

Kulvar: `motion` plg+sales ya da sales-led ise `start_after: F2` (outbound ve güvenlik anketi kütüphanesi F2-F4 sırasında açılır; tasarım ortağı outbound'u F1'den, Bölüm 6.5). Bölüm burada durur, işletme F8'i beklemez. `motion: self-serve` ise yalnız PQL izlenir, AE yok.

| Aşama | Kural | Kaynak ve etiket |
|---|---|---|
| PQL tanımı | İlk sürüm: aktivasyon olayı + ekip daveti + fiyat sayfası ziyareti. PQL dönüşümü ~%25, ~3x lift (2022 verisi). PQL'ler AE ya da CS'e gider ("ürün kazanır, insan genişletir") | [ProductLed](https://productled.com/blog/product-led-growth-benchmarks) (doğrulanmadı, 2022 verisi, eski); tanım (sentez) |
| Döngü ve nakit | Mid-market/enterprise döngü ortalama 10,1 ay (2024: 11,3); alıcıların %58'i AI uygulamasını değerlendirmek için vendor'a daha erken geldi. Nakit planı 9-12 aylık döngüye göre | [6sense 2025](https://6sense.com/report/buyer-experience/) (doğrulandı) |
| Demo | "AI nasıl çalışıyor, veri nereye gidiyor" slaytı zorunlu; güvenlik sayfasında prompt injection tespiti, veri sızdırma önleme ve adversarial test açıklanır (AI şirketlerinde uygulama oranları %44, %38, %21) | [ICONIQ 2026](https://www.iconiq.com/growth/reports/state-of-ai-2026) (doğrulandı) |
| POC ve FDE | Enterprise AI üründe POC'yi forward-deployed engineer yürütür; AI şirketlerinin yarısı FDE'yi kalıcı GTM hareketi olarak büyütmeyi planlıyor, %38'i gelir rolü olarak kullanıyor. FDE maliyeti fiyatta (platform ücreti) | ICONIQ (doğrulandı) |
| Güvenlik anketi kütüphanesi | CAIQ ya da SIG Lite cevap kütüphanesi ilk enterprise fırsattan önce; agent doküman tabanlı (RAG) taslak, insan onayı. Tek anketin 5-15 saat sürdüğü tahmini | [Vanta](https://www.vanta.com/resources/time-consuming-security-functions-to-automate) (doğrulanmadı, müşteri tahmini) |
| SOC 2 | Enterprise ICP varsa ilk 3 enterprise fırsatta başlat, önce Type I (4-8 hafta) ile kilit aç, sonra Type II; Trust Center sayfası lansmanda. Karar `start_after: F2` (Bölüm 18.5). Maliyet ve süre (Type II ilk yıl ~40-125 bin USD, 6-12 ay) ve talep oranları (%51 ACC, %61 Secureframe) | [Iomergent](https://iomergent.com/soc-2-for-startups/) (doğrulanmadı, vendor); talep oranları (doğrulanmadı). AB alıcısı için ISO 27001 önceliği (doğrulanmadı, açık soru) |
| Outbound | Sinyal tabanlı (`slot:b2b_outbound`); dizi metni G1'den geçer, gönderimi insan yapar. Prospect ya da CRM verisi bağlantısı `slot:data_connection` kuralıyla (G0, G4) açılır | (sentez) |
| Admin onayı | ChatGPT Enterprise/Edu'da plugin'ler varsayılan kapalı, RBAC ve action düzeyi kontrol: read-only action seti ile başla | [b2b §8] (doğrulanmadı, OpenAI Help 403) |

Pipeline ölçüsü F9 B tablosuna akar (PQL, CAC payback, burn multiple; 15.1). Bütçe: SOC 2 denetim ücreti üç kovanın hiçbirine doğal olarak oturmaz; v2.0'da `legal_registration` kovasında tek seferlik kalem olarak onay paketiyle izlenir (sentez; kova tanımı genişletmesi skillset kurulumunda onaylanır).

**Dal C:** satış hattı yoktur. **Dal T:** self-serve; kurumsal müşteride admin RBAC ve action düzeyi izin satış adımıdır (yukarıdaki son satır).

### 14.6 Marketplace ve partnerlik (B, T)

Kulvar: T'de dizin başvuruları F5 başında (12.3, `start_after: F5 başı`); B'de entegrasyon marketplace'leri ilk müşteri eşiğinden sonra. Listeleme paketi Bölüm 12.3'tedir; bu bölüm F8'deki işletme ve kanal ekonomisini tutar.

| Kanal | Dal | Eşik ve ekonomi | Kural | Kaynak ve etiket |
|---|---|---|---|---|
| AWS Marketplace | B | SaaS public offer %3; private offer < 1M USD TCV %3, 1-10M %2, 10M+ %1,5; yenileme %1,5; CPPO +%0,5 | Enterprise'ta procurement kısayolu: private offer | [AWS](https://docs.aws.amazon.com/marketplace/latest/userguide/listing-fees.html) (doğrulandı) |
| Microsoft Marketplace | B | Transactable tekliflerde %3 standart hizmet ücreti; listeleme ücretsiz | Alıcının bulut taahhüdü bütçesinden satın alma; mid-market+ | [Microsoft Learn](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/marketplace-faq-publisher-guide) (doğrulandı) |
| HubSpot App Marketplace | B | En az 3 aktif, bağımsız production kurulumu (son 30 gün); yalnız OAuth; ilk inceleme 10 iş günü; aynı anda 1 başvuru | CRM odaklı üründe en hızlı giriş; 3 pilot müşteriyle başvur | [HubSpot](https://developers.hubspot.com/docs/apps/developer-platform/list-apps/listing-your-app/app-marketplace-listing-requirements) (doğrulandı) |
| Slack Marketplace | B | Temmuz 2026'dan beri en az 10 aktif workspace kurulumu, inceleme boyunca korunmalı; AI app'ler zero-copy ve LLM eğitimi yok politikası | "İlk 10 müşteri" sonrası başvur; lansman planına 8-12 hafta önden koy | [Slack changelog](https://docs.slack.dev/changelog/2026/09/01/slack-marketplace-install-requirement) (doğrulandı); inceleme süresi 2-3 ay (doğrulanmadı, vendor beyanı) |
| Salesforce AppExchange | B | Checkout rev share %15 (+kartta 0,30 USD), ücretli app için security review zorunlu | Enterprise CRM ICP'si varsa; security review maliyeti planlanır | [Salesforce](https://developer.salesforce.com/docs/atlas.en-us.252.0.packagingGuide.meta/packagingGuide/appexchange_checkout_rev_share.htm) (doğrulanmadı, orta güven); güncel oran (doğrulanmadı) |
| Microsoft 365 Agent Store | B | Partner Center üzerinden Commercial Marketplace; admin onayı ve Agent Registry | M365 müşterisi varsa Copilot ajanı kurumsal kanal | [Microsoft devblog](https://devblogs.microsoft.com/microsoft365dev/introducing-the-agent-store-build-publish-and-discover-agents-in-microsoft-365-copilot/) (doğrulanmadı, orta güven) |
| Claude connector ve plugin dizini | T (B'de entegrasyon) | Listeleme ücretsiz, dizin içi satış yok; varsayılan "Community", yüksek faydalı listelemeler otomatik olarak Verified incelemeye alınır (başvuru yok), etiket reviewer testinden sonra; plugin için organizasyon başına 24 saatte en çok 10 gönderim | Gelir dizin dışında (OAuth + kendi faturalama); Verified hedefi = kullanım ve kalite, ilk 30 gün hata oranı ve kullanım izlenir | [Claude verification](https://claude.com/docs/connectors/verification) (düzeltildi, nüans); [Submit a plugin](https://claude.com/docs/plugins/submit) (doğrulandı) |
| ChatGPT plugin dizini | T | Ticaret yalnız fiziksel ürün; dijital ürün, abonelik, kredi ve upgrade tanıtımı yasak; ChatGPT ve Codex ortak dizin | "Mevcut hesabını bağla" yüzeyi; edinim hunisi değil kullanım kanalı. Dizin geçiş tarihi (9 Temmuz 2026) | [OpenAI](https://developers.openai.com/apps-sdk/app-submission-guidelines) (doğrulandı); geçiş tarihi (doğrulanmadı) |
| JetBrains Marketplace | T | Komisyon %15, tavan %25; vergi JetBrains'te | IDE içi doğrudan satış gereken dev-tool için | [JetBrains](https://plugins.jetbrains.com/docs/marketplace/revenue-sharing-and-fees.html) (doğrulandı) |
| Figma Community | T | %15; tek seferlik ya da abonelik, en az 2 USD; yeni satıcı onayı şu an verilmiyor | Gelir planından önce satıcı onayını doğrula; aksi halde freemium + harici hesap | [Figma help](https://help.figma.com/hc/en-us/articles/12067637274519-About-selling-Community-resources) (doğrulandı); plugin'leri kapsayıp kapsamadığı (doğrulanmadı) |
| Gemini CLI uzantı galerisi | T | Public GitHub + topic ile otomatik indeksleme; MCP, komut, skill paketlenebilir | Aynı MCP + skill paketiyle sıfır maliyetli ek kanal | [Gemini CLI docs](https://geminicli.com/docs/extensions/releasing/) (doğrulanmadı, orta güven) |
| Raycast, Notion | T, B | Raycast: ücretli uzantı için resmi belge yok; Notion: güvenlik incelemesi, yanıt 5-10 iş günü | Ücretsiz keşif ve tutundurma yüzeyi | [tool §7] (doğrulanmadı, orta güven); Raycast ücretli uzantı (doğrulanmadı) |
| MCP registry | T | Ücretsiz, keşif metadata'sı; GA duyurusu yok | Kaydol ama trafik kanalı sayma | [MCP blog](https://blog.modelcontextprotocol.io/posts/2025-09-08-mcp-registry-preview/); GA (doğrulanmadı) |

**Dal C:** marketplace uygulanmaz; partnerlik yalnız ortak pazarlama (co-marketing) olarak ve 14.7 kurallarıyla.

### 14.7 PR ve topluluk büyütme

**Basın sırası (dal başına).** 2026'ya özgü birincil veri yoktur; sıra uygulama kuralıdır (doğrulanmadı, [brd §3]).

| Dal | Sıra | Not |
|---|---|---|
| C | Önce kanıtlanmış organik ve rakamlar, basın son sırada | Rakam yalnız `brand.entity` kural paketinin izin verdiği kaynaktan (markaya ait rakamlar yalnız karar kaydından, Bölüm 21.6) |
| B | Niş yayın + kurucu hikayesi; vaka çalışması ve müşteri izniyle | Basın bülteni G1 |
| T | Geliştirici bülteni, podcast, teknik blog | Show HN kuralları 13.2'de |

**Lansman kanalı yeniden kullanımı.** Product Hunt'ta önemli yeni iterasyonla tekrar launch serbesttir; doğrudan upvote istemek ve şirket hesabı yasaktır ([Product Hunt](https://www.producthunt.com/launch), doğrulandı). F8'de relaunch yalnız büyük sürümle ve hedef metrik yorum sayısı ve trial'dır (featured kriterleri yalnız ikincil kaynakta, doğrulanmadı).

**Topluluk ölçekleme**

| Kanal | Kural | Kaynak ve etiket |
|---|---|---|
| Discord | T ve geliştirici ürünlerinde destek + roadmap kanalı; güçlü hobi kimliği olan C'de. Açılış kapısı: 100 aktif kullanıcı olmadan sunucu açılmaz (boş sunucu negatif sinyal) | Discord 200 milyon+ MAU şirket beyanı ([Bloomberg](https://www.bloomberg.com/news/articles/2026-01-12/discord-s-ipo-will-test-whether-its-freewheeling-culture-can-survive-wall-street), doğrulanmadı, orta güven); 100 kullanıcı kapısı (sentez) |
| WhatsApp Kanalları, Telegram | TR ve gelişen pazarda tek yönlü duyuru kanalı, push'un yedeği; iki yönlü topluluk değil | WhatsApp 3 milyar+ MAU (doğrulanmadı, orta güven); Kanallar 500 milyon MAU tarihi çelişkili (doğrulanmadı); Telegram (doğrulanmadı) |
| Reddit | Önce katılım, sonra tanıtım: kurucu hesabı 30 gün katkı, bağlılık açık yazılır, çoklu hesap ve DM yok. Agent Reddit'e post atmaz, yalnız taslak ve izleme. "%10 kuralı" | Site geneli manipülasyon yasağı (doğrulanmadı, orta güven); "%10 kuralı" (doğrulanmadı); Reddit'in 2026 ChatGPT atıf payı (doğrulanmadı) |
| Slack/Discord müşteri kanalı (B) | Müşteri başına paylaşımlı kanal ya da topluluk; CS sahibi 14.8 | [brd §8] (sentez) |
| GitHub Discussions (T) | Destek ve roadmap; issue şablonları 14.8 | [brd §8] (sentez) |

Kriz iletişimi tek hikaye ilkesiyle (`slot:narrative_messaging`); yorum krizi tetikleyicisi ve adımları Bölüm 13.6'da.

### 14.8 Destek ve müşteri başarısı

**Ortak**

| Öğe | Kural | Kaynak ve etiket |
|---|---|---|
| Yardım merkezi | En sık 10 sorunun cevabı lansmanda; her cevap ürün anayasasına uygun | (sentez) |
| Uygulama içi destek kanalı | K6'da açıldı; F8'de yük ve yanıt süresi izlenir | Bölüm 12 K6 |
| Yanıt SLA'sı | Dal ve plan başına hedef süre F8 planında yazılır; yayınlanmış benchmark kullanılmaz | (sentez, değer app başına) |
| Etiket taksonomisi | Destek biletleri yorum madenciliğiyle aynı sabit taksonomiyle etiketlenir (hata/çökme, performans, fiyat/paywall, onboarding, eksik özellik, içerik kalitesi, destek, gizlilik/güven, marka/duygu); haftalık sayım F9 Pazartesi tablosuna akar ve 15.2 %30 kuralına girer | [aud §4] (sentez yöntem) |
| Makrolar | Hazır yanıtlar ve makrolar G1'den geçer; agent taslak yazar, gönderim insan ya da onaylı makro | O4 |

**Dal C.** Self-servis yardım; abonelik iptal ve iade soruları için hazır yanıt (G1). App Store faturası ve indirme sorunlarında kullanıcı Apple Support'a yönlendirilir ([Apple](https://developer.apple.com/app-store/ratings-and-reviews/), doğrulandı). İade ve cayma hakkının hukuki çerçevesi (AB cayma, TR mesafeli satış, otomatik yenileme bildirimi) Bölüm 18.6'ya bağlıdır (doğrulanmadı, envanter boşluğu 9); hazır yanıt hukuki taahhüt içermez.

**Dal B.** Onboarding hizmeti (kurulum çağrısı, entegrasyon yardımı), sağlık skoru (kullanım derinliği, aktif koltuk, entegrasyon sayısı, destek bileti trendi; ağırlıklar sentez), QBR, expansion playbook (koltuk, kullanım, üst plan). NRR'yi üreten hareket budur: NRR %100'ün altındaysa genişleme motoru yok demektir; GRR %80'in altı ürün ya da ICP sorunudur, fiyatla çözülmez ([Aleph x Benchmarkit](https://www.getaleph.com/answers/gross-revenue-retention-saas-2026) verisine dayalı kural, sentez). AB'de lock-in'e dayalı retention geçersizdir: EU Data Act switching hakları 12 Eylül 2025'ten beri, switching ücreti yasağı 12 Ocak 2027'den itibaren (orantılı erken fesih ücreti ve standart hizmet ücreti hariç; mevcut sözleşmelere uygulanma biçimi doğrulanmadı) ([Latham & Watkins](https://www.lw.com/en/insights/2025/08/EU-Data-Act-Significant-New-Switching-Requirements-Due-to-Take-Effect-for-Data-Processing-Services), [Mishcon de Reya](https://www.mishcon.com/news/eu-data-act-what-cloud-service-vendors-need-to-know-about-new-switching-rights), doğrulandı); NRR ürün değeriyle kazanılır.

**Dal T.** Kurulum dokümanı; her hata mesajı bir doküman sayfasına bağlanır; GitHub issue şablonları ve topluluk kanalı (14.7). Dizinde Verified incelemeye yükselme kullanım ve kaliteye bağlı olduğu için tool hata oranı destek ölçüsünün parçasıdır (14.6).

### 14.9 Dal C

- Sıra: K7 → paid test (v1 §10.2 ilk basamak) → K8. Paid başlamadan önce RPD ölçülmüş olmalıdır (v1 §10.6 ilk satır çıkış ölçütü).
- Zorunlu motorlar: 14.1 (Meta + Apple Ads marka keyword), 14.2 (kavram matrisi, CPP eşleme), 14.3 (iki taraflı referral, paylaşım ekranı), 14.4 (push + winback), 14.8 (self-servis + iptal/iade yanıtı). 14.5 ve 14.6 uygulanmaz.
- Ölçüm: mobil atıf (MMP, SKAdNetwork/AdAttributionKit, ATT) mevcut yeteneklerle kapanmaz (envanter boşluğu 5, skillset adayı); v2.0'da reklam platformu raporu + RevenueCat ile CPI ve RPD hesaplanır ve kapı paketinde atıf yöntemi yazılır.
- Birincil yetenekler: `slot:paid_ads` (Meta ve Apple Ads), `slot:ad_creative`, `slot:referral_program`, `slot:lifecycle_messaging`, `slot:retention_mechanics`.

### 14.10 Dal B

- Sıra: tasarım ortağı outbound F1'den, satış hattı ve güvenlik anketi F2'den, paid F6'dan, marketplace ilk müşteri eşiğinden sonra; K8 F7 sonrası değerlendirilir.
- Zorunlu motorlar: 14.1 (TLA, yüksek niyetli arama), 14.2 (kanıt varlıkları), 14.4 (14 gün trial dizisi), 14.5 (`motion` plg+sales ya da sales-led ise), 14.6 (ICP'ye uyan marketplace), 14.8 (sağlık skoru, expansion).
- Ölçüm: NRR, GRR, CAC payback, PQL dönüşümü; burn multiple yalnız izlenir (doğrulanmamış eşik, 15.3).
- Birincil yetenekler: `slot:paid_ads`, `slot:b2b_sales`, `slot:b2b_outbound`, `slot:privacy_compliance` (SOC 2 hazırlığı), `slot:unit_economics`.

### 14.11 Dal T

- Sıra: dizin başvuruları F5 başında; paid (sponsorluk) F6'dan; K8 F7 sonrası.
- Zorunlu motorlar: 14.2 (listeleme kreatifi, örnek prompt), 14.3 (paylaşılabilir çıktı), 14.4 (kurulum yardım dizisi), 14.6 (dizinler, IDE, Gemini CLI), 14.7 (Discord, GitHub Discussions), 14.8 (doküman, issue).
- Ölçüm: action başı marj = action başı gelir (Stripe meter) eksi action başı LLM ve altyapı maliyeti (Langfuse); haftalık aktif bağlantı; tool hata oranı. AI brüt marjı %50'nin altındaysa usage katmanı zorunlu (Bölüm 16.5; [ICONIQ](https://www.iconiq.com/growth/reports/state-of-ai-2026), doğrulandı).
- Dağıtım ve listeleme oyun kitabı mevcut yeteneklerle tam kapanmaz (envanter boşluğu 11, skillset adayı); v2.0'da `slot:mcp_build`, `z2o-os:mcp-server-eval`, `slot:seo_geo` zinciriyle elle yürür.

### 14.12 Mod B notu

- F8'e yeniden giriş: teşhiste "edinim" boyutu ≤ 1 ise yeniden giriş fazı F7/F8'dir (7.8); lifecycle ve retention mekaniği zayıfsa F4 öncelikli olabilir. Paid durunca kurulum sıfıra iniyorsa edinim boyutu 0 puanlanmıştır (aud §1); bu durumda önce organik ve mağaza (F6, F7) düzeltilir, paid bütçesi artırılmaz.
- Ek H zorunluluğu: K8 değerlendirilmeden önce K5.event PASS olmalıdır; atlanan F5 için yalnız event görünürlüğü testi yapılır (diğer K5 ölçütleri `NOT_ASSESSED` kalabilir).
- Mevcut reklam hesapları için başlangıç denetimi `z2o-os:paid-media-audit` ile salt-okuma yapılır (hesaba yazmaz); bulgular F8 kanal planına girer.
- Rebrand sonrası (9.6): eski ve yeni marka keyword'leri Apple Ads'te 60 gün korunur (uygulama kuralı, [brd §2], doğrulanmadı, tek vaka); 14 ve 28. gün keyword raporu.
- Relaunch sonrası puan toparlanması büyüme demek değildir; 90 gün edinim ve retention izlenir ([VentureBeat, Foursquare](https://venturebeat.com/business/as-relaunch-hype-subsides-will-foursquare-survive), doğrulanmadı, orta güven, eski vaka).

### 14.13 Operasyon kartı

<!-- appbuilder:katalog-alintisi faz=F8 kaynak=.appbuilder/workflow-catalog.json sha256=0b5335bf9bfa -->

Bu kart `.appbuilder/workflow-catalog.yaml` kataloğundan üretilmiş alıntıdır; bağlayıcı metin katalog ve kapı dosyasıdır. Adım listesi çalışma anında `python3 "{plugin_root}/scripts/catalog.py" steps --faz F8 --json` ile alınır.

| Alan | Değer |
|---|---|
| Faz | F8, Büyüme motoru |
| Olgunluk | `taslak` |
| Director | `appb-growth-director` |
| Mod | A, B |
| Amaç | Organik tutmayı kanıtlanmış ürünü dal başına ölçülebilir edinim, tutundurma ve genişleme motoruna çevir; birim ekonomiyi K8 ile kanıtla |
| Ön koşul | {"ek_h": "K5.event PASS", "kapi": "K7", "not": "B: kulvarlar start_after ile daha önce açılır; T: dizin başvuruları F5 başında", "sonuc": "gec"} |
| Kapı | [K8](../../project-template/.appbuilder/gates/K8.md) |

| Alt workflow | Tür | Giriş kapısı | Adım | İş | Slot | Çıktı |
|---|---|---|---|---|---|---|
| F8-plan | hazirlik |  | F8.1 | Kanal planı ve birim ekonomi modeli (CPI, RPD, D60, tahmini LTV yöntemi; B NRR/GRR/payback; T action başı marj) | `paid_ads` | F8/kanal-plani.md |
| F8-plan | hazirlik |  | F8.2 | Paid edinim kurgusu: C Meta merdiveni + Apple Ads (CPP eşli); B TLA + arama + retargeting; T sponsorluk | `paid_ads` | F8/paid-kurgu.md |
| F8-plan | hazirlik |  | F8.3 | Kreatif kavram matrisi ve haftalık kota | `ad_creative` | F8/kreatif-matrisi.md |
| F8-plan | hazirlik |  | F8.4 | Referral ve paylaşım ekranı tasarımı (C); workspace daveti (B); paylaşılabilir çıktı (T) | `referral_program` | F8/referral.md |
| F8-plan | hazirlik |  | F8.5 | Lifecycle akışları: C push + winback + In-App Events; B onboarding/trial dizisi; T kurulum yardım dizisi | `lifecycle_messaging` | F8/lifecycle-akislari.md |
| F8-plan | hazirlik |  | F8.6 | Destek ve müşteri başarısı planı (yardım merkezi, SLA, etiket taksonomisi, makrolar; B sağlık skoru ve expansion) | `support_ops` | F8/destek-cs.md |
| F8-plan | hazirlik |  | F8.7 | PR ve topluluk planı (basın sırası, kanal açılış kapıları) | `gtm_launch_plan` | F8/pr-topluluk.md |
| F8-plan | hazirlik |  | F8.8 | Satış hattı: PQL tanımı, demo, POC/FDE, güvenlik anketi kütüphanesi, SOC 2 kararı | `b2b_sales` | F8/satis-hatti.md |
| F8-plan | hazirlik |  | F8.9 | Marketplace ve partnerlik planı (eşik, ücret, inceleme süresi, başvuru sırası) | `positioning` | F8/marketplace-plani.md |
| F8-uretim | hazirlik |  | F8.10 | İçerik ve paket üretimi: kreatif varyantlar, lifecycle metinleri, outbound dizileri, makrolar, PR metni → onay bekleyen paketler | `content_pipeline` | F8/icerik-paketi-{date}.md |
| F8-yayin | yurutme |  | F8.Y1 | İnsan reklamı yükler ve bütçeyi açar (agent yazmaz); ad_spend olayı state.budget.events[] | `human_step_record` |  |
| F8-yayin | yurutme |  | F8.Y2 | Organik ve PR yayını: slot:publish_handoff (onaylı paketten zamanlayıcı taslağı), yalnız onaylı paketten | `publish_handoff` | F8/yayin-kaydi-{date}.md |
| F8-yayin | yurutme |  | F8.Y3 | Lifecycle akışını insan canlıya alır (onaylı şablondan) | `human_step_record` |  |
| F8-yayin | yurutme |  | F8.Y4 | Outbound gönderimi insan yapar | `human_step_record` |  |
| F8-dongu | hazirlik |  | F8.11 | Haftalık performans okuma ve yorgunluk sinyali (export → düşük performans → varyant önerisi) | `channel_analytics` | F8/haftalik-performans-{week}.md |
| F8-dongu | hazirlik |  | F8.12 | Ölçek, durdurma ve bütçe değişikliği önerisi (72 saat kuralı, merdiven basamağı) | `paid_ads` | gates/ad-spend-{week}.md |
| F8-kapi | kapi |  | F8.13 | K8 kapı paketi | `gate_package` | F8/birim-ekonomi-{date}.md, gates/K8-{date}.md |

<!-- /appbuilder:katalog-alintisi -->
