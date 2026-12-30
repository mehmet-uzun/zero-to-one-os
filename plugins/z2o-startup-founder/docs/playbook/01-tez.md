## 1. Özet ve ana tez

### 1.1 Ana tez (dal başına)

v2'nin ortak tezi: kazanan şey özellik değil sistemdir ve sistem ürün tipine göre farklı kurulur. Tek omurga (F0-F9), üç dal (C, B, T), iki giriş (Mod A, Mod B); her faz bir artefakt üretir, her kapıda insan karar verir, agent hazırlar ve yürütür.

| Dal | Tez | Dayanak |
|---|---|---|
| C | 2026'da consumer app'te kazanan şey özellik değil sistemdir: tek bir hissi satan ultra basit ürün, 60 saniyede değer veren onboarding, her gün geri getiren bir retention mekaniği, ilk günden açık bir paywall ve tek bir içerik formatını aylarca döndüren organik dağıtım (v1 §1, aynen) | v1 §1-2; [RevenueCat State of Subscription Apps 2026](https://www.revenuecat.com/state-of-subscription-apps) |
| B | Day One listesine girmek + genişleme motoru. Alıcı ilk temastan önce yolculuğun büyük kısmını tamamlar ve kazanan çoğunlukla ilk kısa listededir; bu yüzden GEO, review siteleri ve kurucu içeriği outbound'dan önce gelir. Büyüme yeni logodan çok mevcut hesabın genişlemesinden (koltuk, credit, workspace) gelir | [6sense 2025](https://6sense.com/report/buyer-experience/): Day One listesinde ~3,6 vendor, kazananın %95'i bu listede (doğrulandı); [G2](https://company.g2.com/news/g2-research-the-answer-economy): alıcıların %51'i araştırmaya AI chatbot ile başlıyor (doğrulandı); [Aleph x Benchmarkit](https://www.getaleph.com/answers/gross-revenue-retention-saas-2026): NRR medyanı %102 (doğrulandı, orta güven) |
| T | Değer başka bir host'ta teslim edilir, dağıtım dizinlerden gelir. Ürün bir aksiyon ya da veri kaynağıdır; kullanıcı zaten Claude, ChatGPT, IDE ya da tarayıcıda çalışır. Dizinler dağıtım kanalıdır, satış kanalı değildir: gelir dizin dışında, kendi hesabın ve faturalamanla alınır | [Claude docs: submission](https://claude.com/docs/connectors/building/submission) (doğrulandı); [OpenAI submission guidelines](https://developers.openai.com/apps-sdk/app-submission-guidelines): plugin'lerde dijital ürün, abonelik ve upgrade tanıtımı yasak (doğrulandı) |
| H | İki ödeme hunisi tek üründe: bireysel plan kendi hunisinden (mobilse IAP), organizasyon planı web'den B hunisinden; ikisi ayrı ölçülür | [App Store Review Guidelines 3.1.3(b), (c)](https://developer.apple.com/app-store/review/guidelines/) (doğrulandı) |

Kaynak dokümanlardaki gelir rakamları Sensor Tower ve AppFigures tahminleridir, resmi açıklama değildir (v1 §1 notu, aynen); doğrulama durumu Bölüm 2 ve Bölüm 22'de.

### 1.2 Eski ve yeni yaklaşım tablosu

C dalı için v1 tablosu aynen korunur:

| Alan | Eski yaklaşım (ölüyor) | 2026 yaklaşımı (kazanan) | Neden |
| --- | --- | --- | --- |
| Ürün | Tool, özellik listesi, ChatGPT wrapper | Tek his, tek etkileşim, bir karakter veya ritüel | Özellik 2 haftada kopyalanır; alışkanlık ve bağ kopyalanmaz |
| Değer önerisi | "Herkes için akıllı asistan" | Beachhead: en yanıcı köşe, tek cümle sonuç | Nişte hakimiyet FOMO yaratır, orta segment para kazanmaz |
| Mimari | Her şey bulutta, tek LLM çağrısı | AI-native hibrit: on-device + cloud, agentic akış, kullanıcı verisi hendek | Maliyet, gecikme ve gizlilik ürün deneyiminin parçası |
| Onboarding | Form, "test", erken kayıt | 3 adım, tap > type, 60 sn içinde aha ekranı | Aha ekranı görmeyen kullanıcı 2. gün gitmiyor |
| Monetizasyon | Önce kullanıcı, sonra para | Gün 1 paywall, purchase event, 7x7 test, hybrid (abonelik + coin/dakika) | 46k kullanıcı 0 gelir anti-pattern'i |
| Dağıtım | Product Hunt + Facebook Ads | TikTok tek format, founder video, SEARCH ON APP STORE CTA, sonra paid | Reklam sadece tutan organiği büyütür |
| Ekip | Yatırım al, büyü | 2-7 kişi, AI destekli geliştirme, 8 haftada pazar testi | Öğrenme hızı tek sürdürülebilir avantaj |

Not: v1'in ekip satırına dayanak olarak kullanılan "100 bin USD/ay bandını geçenlerin çoğu 10 kişiden küçük" ifadesi kaynak doküman tahminidir (doğrulanmadı); karar kuralı değildir.

B ve T karşılıkları (2026 yaklaşımı; tam dal profili Bölüm 3.2):

| Alan | C | B | T |
|---|---|---|---|
| Alıcı | Kullanıcı = alıcı | Kullanıcı, champion, ekonomik alıcı, güvenlik/procurement ayrı | Geliştirici ya da power user; kurumda admin onayı |
| Keşif | ASO, TikTok/Reels, creator | GEO (alıcıların %51'i chatbot ile başlıyor, doğrulandı), review siteleri, LinkedIn kurucu içeriği, marketplace | Claude ve ChatGPT dizinleri, GitHub, doküman, MCP registry |
| Giriş | Trial, onboarding sonu paywall | 14 günlük trial varsayılan (trial ürünlerinin %62'si, [ChartMogul](https://chartmogul.com/reports/saas-conversion-report/), doğrulandı), demo talebi | Ücretsiz katman + credit, OAuth connector, API anahtarı |
| Fiyat birimi | Aylık/yıllık abonelik + consumable | Platform ücreti + koltuk/credit/usage hybrid (hybrid payı %27 → %41, [Growth Unhinged](https://kylepoyar.substack.com/p/2025-state-of-b2b-monetization), doğrulandı) | Çağrı, action ya da outcome (referans: [Agentforce](https://www.salesforce.com/news/press-releases/2025/05/15/agentforce-flexible-pricing-news/) 0,10 USD/action, [Intercom Fin](https://www.intercom.com/learning-center/intercom-pricing) 0,99 USD/outcome, doğrulandı) |
| Kuzey metriği | Trial → ödeme, D30 retention, RPD | NRR, GRR, CAC payback | Haftalık aktif bağlantı, action başı marj |

### 1.3 Sistemin kuralları

C sütunu v1'in 7 kuralıdır (aynen). B ve T sütunları aynı işlevi gören karşılık kurallardır (sentez; dayanak satırları Bölüm 2 ve ilgili faz bölümlerinde).

| # | C (v1, aynen) | B karşılığı | T karşılığı |
|---|---|---|---|
| 1 | Tek his, tek cümle, tek ekran görüntüsü. Sendability testini geçmeyen fikir büyütülmez. | Tek acı, tek ICP, tek ölçülebilir sonuç. Day One testini geçmeyen fikir büyütülmez (bkz. 6.3). | Tek aksiyon ya da veri kaynağı, tek ilk host. Tool-first 3 koşulunu geçmeyen fikir tool olarak yapılmaz (bkz. 6.3). |
| 2 | GTM Hexagon (Who/What/Why/Where/How/When) dolmadan reklam basılmaz. | ICP, ekonomik alıcı ve GTM hareketi (self-serve / PLG+sales / sales-led) yazılmadan outbound ve paid açılmaz. | Host listesi ve birincil çağıran (insan mı agent mı) yazılmadan dizin başvurusu yapılmaz. |
| 3 | Time-to-value 60 saniye; activation milestone Day 1'de yaptırılır. | İlk oturumda 5 dakikada ilk çıktı, ekip değeri 1-7 gün; aktivasyon olayı ve PQL tanımı ilk sürümde. Dayanak: üst çeyrek ilk değeri 5 dakikanın altında veriyor ([Userpilot](https://userpilot.com/saas-product-metrics/), vendor verisi, orta güven; bağımsız doğrulama turunda kontrol edilmedi). 5 dakika eşiği sentezdir, kalibre edilecek. | İlk konuşmada ilk başarılı tool çağrısı; tool hata oranı ilk günden ölçülür. |
| 4 | Gün 1'den monetize edilir; LTV > CAC değilse scale yoktur. | Fiyat sürümü ilk günden; NRR ve CAC payback birlikte okunmadan ölçek yok. AI brüt marjı %50'nin altındaysa usage ya da credit katmanı zorunlu (AI ürün brüt marjı 2025 %45, [ICONIQ](https://www.iconiq.com/growth/reports/state-of-ai-2026), doğrulandı). | Gelir dizin dışında alınır; her tool çağrısı meter event üretir; action başı marj pozitif olmadan ölçek yok. |
| 5 | Retention yeni kullanıcıdan önce fonlanır; en büyük kâr kaldıracı burasıdır. | Genişleme (koltuk, credit, workspace) yeni logodan önce fonlanır. GRR %80'in altındaysa sorun ürün ya da ICP'dir, fiyatlamayla çözülmez (GRR medyanı %84, [Aleph x Benchmarkit](https://www.getaleph.com/answers/gross-revenue-retention-saas-2026), doğrulandı, orta güven). | İş akışına gömülme (entegrasyon derinliği, birden çok yüzeyden çağrılma) yeni host'tan önce fonlanır. |
| 6 | Bir format bulunur ve 6 hafta döndürülür; hook değişir, format değişmez. | Bir içerik kümesi (karşılaştırma, alternatif, entegrasyon sayfaları) ve bir kurucu kanalı seçilir, sürekli beslenir; review toplama kesintisiz. | Bir örnek prompt seti ve tool açıklaması ("prompt-SEO") seçilir, her sürümde ölçüme göre iyileştirilir. |
| 7 | Her Pazartesi 8 metrik okunur, o hafta yalnız en büyük funnel düşüşü düzeltilir. | Aynı ritim, B tablosuyla (visitor → signup, aktivasyon, PQL, 6 ay free-to-paid, NRR, GRR, CAC payback, burn multiple; bkz. 15.1). | Aynı ritim, T tablosuyla (kurulum, aktif bağlantı, kullanıcı başı çağrı, hata oranı, harici checkout; bkz. 15.1). |

Erken aşamada C kuralı 4'ün ölçümü: gerçek LTV lansmandan sonraki ilk 90 günde yoktur; K8 bu yüzden "D60 RPD > CPI ve tahmini LTV yöntemi yazılı" ölçütünü kullanır, gerçek LTV/CAC yalnız 12 ay verisiyle F9'da okunur (bkz. Bölüm 14).
