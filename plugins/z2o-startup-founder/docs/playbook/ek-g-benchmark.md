## Ek G. Benchmark ve pazar verisi

Bu ek, playbook'taki tüm benchmark ve pazar tablolarının tek kaynağıdır. Bölüm 2 yalnız karar cümlesini taşır; kapılar (Ek C) ve hedef tabloları (15.3) eşiği buradan okur. Benchmark değiştiğinde önce bu ek güncellenir, karar cümlesi değişiyorsa Bölüm 2 ve ilgili kapı ayrıca düzeltilir.

### G.0 Okuma ve güncelleme kuralları

| Kural | Uygulama |
|---|---|
| Etiket | Her satırda kanıt etiketi (0.5). "doğrulandı" düşük güvenli olabilir; güven notu etiketin yanında yazılır ve o satır kapı ölçütü yapılmaz. "doğrulanmadı" satırı yalnız bağlamdır |
| Tarih | "Veri" sütunu verinin dönemini ya da yayın tarihini verir. Son kontrol tarihi tüm satırlarda 14 Ekim 2026'dır; farklıysa satırda yazılır |
| Bölge | B ve T verisinin çoğu ABD ağırlıklıdır (ICONIQ %87 Kuzey Amerika, High Alpha %69 ABD). TR için C dalında Batı Avrupa'nın altı varsayılır; B ve T için yerel benchmark yoktur (açık soru, 22.4) |
| Peer önceliği | Mod B'de ve F9'da kendi peer grubun (ASC, Play Console) bu ekteki genel medyanların önüne geçer |
| Güncelleme yeri | F9 aylık portföy kararı (15.7) sırasında yaşı 12 ayı geçen satırlar listelenir; güncelleme bu ekte yapılır, eski değer 22.2'ye taşınır |
| Hukuken belirsiz satırlar | Platform ekonomisinde "hukuken belirsiz" notlu satırlar her denetimde ve her fiyat kararında yeniden okunur |
| v1 tabloları | G.2, G.3 ve G.10'un ilk tablosu v1 §2.1, §2.2, §2.3'ten, G.11 v1 §4.3'ten aynen taşındı; yalnız etiket, veri ve peer sütunları eklendi. v1 §2.3'ün karar kuralı Bölüm 2.6 ve 16.4'te durur |

### G.1 Pazar büyüklüğü ve trend verisi

| Gösterge | Değer | Kaynak | Veri | Etiket |
|---|---|---|---|---|
| Küresel in-app harcama | 167 milyar USD (+%10); oyun dışı uygulamalar 85,6 milyar USD (+%21), oyunlar 81,8 milyar USD (+%1); uygulamalar ilk kez oyunları geçti | [Sensor Tower 2025 özet](https://tools.prnewswire.com/en-us/live/20813/release/20260121EN66586) | 2025 | doğrulandı |
| AI uygulamaları in-app geliri | H1 2026'da 4 milyar USD üstü (bir önceki yarıyıla göre +%36) | [Sensor Tower State of AI 2026](https://sensortower.com/press/sensor-tower-state-of-ai-2026-report-global-time-spent-on-generative-ai-apps-projected-to-more-than-double-year-over-year) | H1 2026 | doğrulandı |
| GenAI ve oyun harcaması | Q2 2026'da GenAI harcaması yıllık +%108, oyun harcaması -%4,5 | aynı | Q2 2026 | doğrulandı |
| AI'ın abonelik app payı | 2025'te abonelik app'lerinin %27,1'i AI | [RevenueCat State of Subscription Apps 2026](https://www.revenuecat.com/state-of-subscription-apps) | 2025 | doğrulandı |
| Kutuplaşma | Üst %25 app MRR'ı yıllık +%80, alt %25 -%33 | aynı | 2025 | doğrulandı |

### G.2 Kazanan kategoriler (C, v1 §2.1 aynen)

| Kategori | Örnek | Doğrulanmış rakam | Satılan his | Kaynak dokümandaki iddia ile uyum | Veri | Etiket |
| --- | --- | --- | --- | --- | --- | --- |
| Short drama | [ReelShort, DramaBox](https://sensortower.com/blog/state-of-short-drama-apps-2026-report) | Kategori Q1 2026'da ~750 milyon USD IAP (+%20); iki lider ~140 milyon USD/çeyrek; 2025 toplam 2,98 milyar USD, indirme +%278 | "Sonra ne olacak" merakı; 11. bölümde coin | Uyumlu (aylık 40-43 milyon USD, çeyrekte 130-140 milyon USD eder) | Q1 2026 | doğrulandı |
| AI assistant / GenAI | ChatGPT ve diğerleri | 2025 AI assistant IAP 3,4 milyar USD; H1 2026 AI app IAP 4 milyar USD üstü; ChatGPT GenAI kategorisinin ~%60'ı | Üretkenlik, yardım | Yeni veri | 2025, H1 2026 | doğrulandı ([Sensor Tower State of AI 2026](https://sensortower.com/press/sensor-tower-state-of-ai-2026-report-global-time-spent-on-generative-ai-apps-projected-to-more-than-double-year-over-year)) |
| AI companion | 337 gelir üreten app (Tem 2025) | Üst %10 gelirin %89'unu alıyor; indirme başı gelir 0,52 USD'den 1,18 USD'ye; H1 2026 romantik 162,8 milyon USD + PG 164,8 milyon USD ([Appfigures via TechCrunch](https://techcrunch.com/2025/08/12/ai-companion-apps-on-track-to-pull-in-120m-in-2025), [Decrypt](https://decrypt.co/373395/how-much-your-boyfriend-spending-ai-girlfriends)) | "Biri beni dinlesin" | Uyumlu; geç kalınmış kategori | Tem 2025, H1 2026 | doğrulandı |
| Self-care pet | [Finch](https://sensortower.com/blog/2025-q2-unified-top-5-health%20and%20fitness-units-us-600af518241bc16eb8dce802) | ABD haftalık ~380 bin USD (Haz 2025), ~8,3 milyon aktif kullanıcı | "Bana ihtiyacı olan bir şey var" | Dokümandaki 2,5 milyon USD/ay doğrulanamadı; ABD run-rate 1,5-1,7 milyon USD/ay görünüyor (doğrulanmalı) | Haz 2025 | ABD haftalık rakam doğrulandı; 2,5 milyon USD/ay ve ABD run-rate türetmesi doğrulanmadı |
| AI sağlık tarayıcı | [Cal AI](https://techcrunch.com/?p=3098039) | MyFitnessPal satın aldı (kapanış Ara 2025, duyuru Mar 2026); yıllık gelir 30 milyon USD üstü, 15 milyon üstü indirme | "Beni aptal gibi hissettirme" | Uyumlu (2,5 milyon USD/ay, yılda 30 milyon USD) | Mar 2026 | doğrulandı |
| Ücretli insan tavsiyesi | [Astrotalk](https://www.outlookbusiness.com/start-up/news/astrotalk-reports-85-revenue-growth-in-fy25-as-tier-i-cities-boost-platform-activity) | FY25 operasyon geliri 1.176 crore rupi (+%85), düzeltilmiş vergi öncesi kâr 285 crore rupi; mağaza 140 crore rupi | "Biri beni gerçekten dinlesin" | Uyumlu (88 rupi/USD ile aylık ~11 milyon USD) | FY25 | doğrulandı (şirket beyanı, denetlenmemiş) |

Bu kategoride kullanılmayan iddia: Pengu 470 bin USD/ay, 580 bin indirme (doğrulanmadı; v1 §15.1, Instagram carousel iddiası).

### G.3 Abonelik ekonomisi (C, v1 §2.2 aynen + kendi peer grubun)

Kaynak: [State of Subscription Apps 2026](https://www.revenuecat.com/state-of-subscription-apps) ve [özet](https://www.revenuecat.com/blog/growth/subscription-app-trends-benchmarks-2026.md). RevenueCat, 115 bin+ app, 2025 verisi. "Kendi peer grubun" sütunu App Store Connect Analytics'in peer benchmark'ıdır ([Apple](https://developer.apple.com/app-store-connect/analytics)): download-to-paid ve proceeds per download, differential privacy ile, peer grubu kategori, iş modeli ve indirme hacmine göre, haftalık aralıklarla gösterilir (doğrulandı; "Mart 2026" duyuru tarihi Apple sayfasında yok, doğrulanmadı).

| Metrik | Değer | Playbook için anlamı | Kendi peer grubun (ASC) | Veri | Etiket |
| --- | --- | --- | --- | --- | --- |
| İndirme → ödeme (D35, küresel medyan) | %2,0 (Kuzey Amerika %2,6-2,8; Batı Avrupa %2,0; Hindistan/SEA %0,7-1,4) | RPD hedefin bölgeye göre değişir; Türkiye için Batı Avrupa'nın altını varsay | download-to-paid peer medyanı | 2025 | doğrulandı |
| Hard paywall vs freemium (D35) | %10,7 vs %2,1 | 5x fark; ama 1 yıl retention eşit (%27 vs %28) | yok | 2025 | doğrulandı |
| İndirme başı gelir (D60) | Medyan 0,34 USD; hard paywall 3,09 USD, freemium 0,38 USD | CPI tavanın bu sayı; hard paywall tavanı 8x yükseltiyor | proceeds per download peer medyanı | 2025 | doğrulandı |
| Trial → ödeme | Kuzey Amerika %34,2; Batı Avrupa %29,7; 17-32 günlük trial %42,5, 4 gün ve altı %25,5 | 7 günlük trial standart ama daha uzun trial daha iyi dönüşüyor | yok (ASC abonelik raporlarından kendi oranın) | 2025 | doğrulandı |
| Medyan fiyat | Haftalık 5,99 USD, aylık 10 USD, yıllık 34,80 USD | 7x7 testi (7 USD/ay) medyanın hemen altı, veri toplamak için uygun | yok | 2025 | doğrulandı |
| Plan karışımı | %42 aylık, %34 yıllık (yıllık payı düşüyor) | Haftalık planlar yükseliyor; paywall'da 3 plan + decoy | yok | 2025 | doğrulandı |
| Monetizasyon modeli | Yalnız abonelik %63,5; abonelik + lifetime %23,2; abonelik + consumable %10,7 | Hybrid hâlâ azınlık; AI app'te credit/consumable katmanı fark yaratır | yok | 2025 | doğrulandı |
| Web gelir payı | %3,2 küresel, %4,9 Kuzey Amerika | Web checkout istisna, kural değil | yok | 2025 | doğrulandı |
| AI app'ler | Ödeyen başına %41 daha fazla gelir, ama churn %30 daha hızlı; 12 ay retention aylık planda AI %6,1 vs diğer %9,5 | AI app'te retention mekaniği şart, yoksa yüksek ARPU buharlaşır | yok | 2025 | doğrulandı |
| Launch'tan 12 ay sonra aylık gelir | Medyan ~72 USD; üst çeyrek 429 USD üstü; üst %10 2.574 USD üstü | Medyan app para kazanmaz; sistem üst %10'a girmek için | yok | 2025 | doğrulandı |
| 2 yıl içinde 1.000 USD/ay'a ulaşan | %17,3; 10.000 USD/ay'a ulaşan %4,6 | Hedef: 10.000 USD/ay = üst %5 | yok | 2025 | doğrulandı |

### G.4 Consumer huni, retention, mağaza ve lifecycle

Bu tablo C dalının teşhis (7.5) ve hedef (15.3) bölümlerine bağlam verir. v1 §12.4 hedefleri (D1 %30 / D7 %15 / D30 %5) bu aralıklarla uyumludur ama medyan değil "üst yarı hedefi"dir.

| Gösterge | Değer | Kaynak | Veri | Etiket |
|---|---|---|---|---|
| Sektörler arası retention | D1 %25-26, D7 %11-13, D30 %5-7; bir kaynak medyan app için D30 < %4 diyor | [Phiture](https://phiture.com/mobilegrowthstack/managing-retention-rate-benchmarks-and-expectations/) | 2025-2026 derlemesi | doğrulanmadı (ikincil derleme, düşük güven) |
| Ülke retention (Android D30) | Japonya %4,15, İngiltere %2,73; Android D1 ve D3 hafif düştü, D14 ve D30 sabit; iOS sabit | [AppsFlyer 2025](https://appsflyer.com/?p=453529) | 2025 | doğrulanmadı (orta güven; bağımsız doğrulama turunda kontrol edilmedi) |
| Kategori retention | Finans D1 %12, D7 %6, D30 %2; Shopping D1 %12, D30 %2; Marketplace D1 %24, D30 %8 | [Promodo (Adjust verisi)](https://www.promodo.com/blog/mobile-marketing-benchmarks) | tarih belirtilmedi | doğrulanmadı (ikincil, düşük güven) |
| Push izin oranı | Aylık izin oranı medyanı Android %53,3, iOS %48,85; iOS Retail tabanı %18,1; iOS doğrudan açılma medyanı yıllık %13,71 düştü | [Airship 2026](https://www.airship.com/mobile-app-push-notification-benchmarks-for-2026/) | 2025 verisi | doğrulandı; iOS Education %88,7 değerinin "90. yüzdelik" olduğu doğrulanmadı |
| Crash-free oturum | Medyan %99,95 (P25 %99,77, P75 %99,99) | [Luciq/Instabug](https://www.luciq.ai/mobile-app-stability-outlook-2025) | 2024 | doğrulandı (vendor verisi, yalnız Instabug müşterileri) |
| CPP dönüşüm etkisi | Apple: CPP'ye yönlendirmede ortalama +2,5 puan dönüşüm (varsayılan %1,6'ya göre %156) | [Apple CPP](https://developer.apple.com/app-store/custom-product-pages/) | 14 Ekim 2026 sayfası | doğrulandı (ortalama, garanti değil) |
| CPP keyword eşleşmesi | Keyword eşleşmeli CPP ile %23 daha çok indirme; TTR %9,72 → %10,90; tap-to-install %63,91 → %70,05 (1M+ Apple Ads ad group) | [Adapty](https://adapty.io/blog/custom-product-pages-app-store/) | tarih belirtilmedi | doğrulandı (orta güven, vendor verisi) |
| Puan eşiği | 3 → 4 yıldız geçişinin dönüşüm etkisi kaynaklara göre %46 ile %89 arası; tutarlı bulgu 4,0 eşiğinin kritik olması | [NP Digital](https://neilpatel.com/marketing-stats/app-downloads-vs-ratings/), [Business of Apps](https://www.businessofapps.com/?p=57962) | tarih belirtilmedi | doğrulanmadı (vendor, metodoloji zayıf) |
| Uygulama boyutu | 100 MB altı app'lerde her 6 MB artış kurulum dönüşümünü yaklaşık %1 düşürüyor (korelasyon) | [Google Play (Medium)](https://medium.com/googleplaydev/shrinking-apks-growing-installs-5d3fcba23ce2) | Kas 2017 | doğrulandı (yalnız arama özetinden, veri eski) |

Apple Ads, Meta ve creator benchmark'ları v1 §10'daki yerinde, 14.1'de tutulur; teknik sağlık eşikleri (Play vitals, hang rate, Core Web Vitals) 7.3'tedir.

### G.5 B2B giriş modeli, dönüşüm, aktivasyon ve fiyat modeli

| Gösterge | Değer | Kaynak | Veri | Etiket |
|---|---|---|---|---|
| Giriş modeli payı | Free trial %57, freemium %26, reverse trial %7 (birincil giriş noktası) | [ChartMogul Conversion Report](https://chartmogul.com/reports/saas-conversion-report/) | Anket Ocak 2026, yayın 4 Şub 2026, n=200 | doğrulandı (katılımcı tahmini, denetlenmiş ürün verisi değil) |
| Kartsız trial | Free-to-paid iyi %4-6, çok iyi %10-15; ziyaretçi-signup %4,5 | aynı | aynı | doğrulandı (katılımcı tahmini) |
| Kartlı trial | İyi %25-35, çok iyi %50-60; ortalama ~%30; ziyaretçi-signup %3,5; trial ürünlerinin %20'si kart istiyor | aynı | aynı | doğrulandı (katılımcı tahmini) |
| Trial süresi | 14 gün %62, 7 gün %14, 30 gün %14 | aynı | aynı | doğrulandı |
| Freemium | İyi %3-5, çok iyi %8-12; ziyaretçi-signup %9 (ungated %7) | aynı | aynı | doğrulandı (katılımcı tahmini) |
| Reverse trial | İyi %4-6, çok iyi %8-12 | aynı | aynı | doğrulandı; örneklem istatistiksel olarak anlamsız derecede küçük (rapor kendisi belirtiyor), karar kuralı yapılmaz |
| Free-to-paid medyanı | %8 (6 ay içinde ödeyen) | aynı | aynı | doğrulandı (katılımcı tahmini) |
| Opt-in vs opt-out | Opt-in trial %18,2, opt-out %48,8, freemium %2,6 free-to-paid; ziyaretçi-ödeyen opt-in %1,55 | [First Page Sage via Fungies](https://fungies.io/saas-free-trial-vs-freemium-2026.md) | Q1 2022-Q3 2025, n=86 | doğrulanmadı (düşük güven, ChartMogul ile çelişkili; yalnız yön) |
| Aktivasyon (Lenny) | B2B/SaaS ortalama %36, medyan %30; tüm ürünlerde ortalama %34, medyan %25 | [Lenny's Newsletter](https://www.lennysnewsletter.com/p/what-is-a-good-activation-rate) | anket, 500+ yanıt | düzeltildi (B2B medyanı %25 değil %30) |
| Aktivasyon (Userpilot) | Ortalama %37,5, medyan %37,04 (62 B2B SaaS); AI/ML araçları %54,8, FinTech %5 | [Userpilot](https://userpilot.com/saas-product-metrics/) | 2025 | doğrulanmadı (orta güven, vendor verisi; bağımsız doğrulama turunda kontrol edilmedi) |
| Time-to-value | Ortalama ~1 gün 12 saat; üst çeyrek ilk değeri 5 dakikanın altında veriyor | aynı | 2025 | doğrulanmadı (orta güven, vendor verisi) |
| Self-serve TTV | Self-serve medyan 22 dakika; B2B genel medyan 9 gün, üst çeyrek < 3 gün | [GrowthSpree](https://www.growthspreeofficial.com/blogs/b2b-saas-time-to-first-value-ttfv-benchmarks-2026-by-product-category-onboarding-impact-conversion) | 2026 | doğrulanmadı (tek kaynak, vendor) |
| PQL | PLG şirketlerinin ~%24-25'i PQL kullanıyor; PQL dönüşümü ~%25 (ACV 1-5 bin USD %30, 5-10 bin %39); yalnız %34'ü aktivasyonu izliyor | [ProductLed](https://productled.com/blog/product-led-growth-benchmarks) | 2022 verisi | doğrulanmadı (bayat, düşük güven) |
| Fiyat modeli kayması | Flat-fee %29 → %22, seat %21 → %15, hybrid %27 → %41 (12 ay) | [Growth Unhinged, State of B2B Monetization](https://kylepoyar.substack.com/p/2025-state-of-b2b-monetization) | Anket Nis-May 2025, yayın 4 Haz 2025, n=240+ | doğrulandı |
| Outcome-based (genel SaaS) | Birincil model olarak yaklaşık %5 ("outcome-based pricing %95 için hâlâ ulaşılamaz" ifadesinden çıkarım) | aynı | aynı | doğrulandı (çıkarım); "2028'e kadar %25" beklentisi doğrulanmadı |
| AI builder fiyat modelleri | Consumption %35 → %42, outcome %18 → %23 (6 ayda); ortalama 1,7 model karışımı | [ICONIQ State of AI 2026](https://www.iconiq.com/growth/reports/state-of-ai-2026) | Q2 2026, yayın Tem 2026, n~300 | doğrulandı |
| Outcome payı çelişkisi | ICONIQ %23 (AI builder'lar), Poyar ~%5 (genel SaaS, birincil model) | iki kaynak | 2025-2026 | sentez: fark örneklemden; outcome AI-native için deneysel katman |
| AI brüt marjı | AI ürün brüt marjı 2025 %45, 2026 projeksiyon %53, 2027 %59 | [ICONIQ](https://www.iconiq.com/growth/reports/state-of-ai-2026) | Tem 2026 | doğrulandı |
| AI-native marj farkı | AI-native brüt marj B2B SaaS'tan ~5 puan düşük; erken aşama marjı yıllık ~10 puan düştü | [High Alpha + Growth Unhinged 2025](https://www.growthunhinged.com/p/2025-saas-benchmarks-report) | Yayın 12 Kas 2025, n=800+ | doğrulandı |
| Credit modeli yayılımı | PricingSaaS 500 içinde credit modeli olan şirket 35 → 79 (+%126); Figma, HubSpot, Salesforce dahil | [Growth Unhinged / PricingSaaS](https://www.growthunhinged.com/p/2025-state-of-saas-pricing-changes) | 2024 sonu → 2025, yayın 7 Oca 2026 | doğrulandı |
| Referans fiyat: action | Salesforce Agentforce: 1 action = 20 Flex Credit = 0,10 USD; 100.000 credit = 500 USD | [Salesforce](https://www.salesforce.com/news/press-releases/2025/05/15/agentforce-flexible-pricing-news/) | 15 May 2025 | doğrulandı |
| Referans fiyat: outcome | Intercom Fin: 0,99 USD / outcome, konuşma başına en fazla 1 outcome; lead qualification 9,99 USD | [Intercom](https://www.intercom.com/learning-center/intercom-pricing) | sayfada tarih yok | doğrulandı |
| Fiyat değiştirme niyeti | AI şirketlerinin %37'si 12 ay içinde AI fiyat modelini değiştirmeyi planlıyor | [SaaStr özeti, ICONIQ](https://www.saastr.com/the-execution-era-of-ai-5-key-takeaways-from-iconiqs-state-of-ai-report) | Oca 2026 | doğrulandı (orta güven, ikincil özet) |

### G.6 B2B verimlilik ve retention

| Gösterge | Değer | Kaynak | Veri | Etiket |
|---|---|---|---|---|
| NRR (B2B SaaS) | Medyan %102, üst çeyrek %108 | [Aleph x Benchmarkit 2026](https://www.getaleph.com/guides-and-templates/2026-saas-benchmarks) ([GRR özeti](https://www.getaleph.com/answers/gross-revenue-retention-saas-2026)) | CY2025, yayın 1 Haz 2026, n=342 | doğrulandı (medyan %102, orta güven); üst çeyrek %108 doğrulanmadı |
| GRR (B2B SaaS) | Medyan %84 (önceki yıl %88), üst çeyrek %91, alt çeyrek %76 | aynı | CY2025, GRR n=226 | doğrulandı (orta güven) |
| GRR hareket türüne göre | Sales-led %88, hybrid %80, PLG %79 | aynı | CY2025 | doğrulandı (orta güven) |
| GRR ACV'ye göre | ACV 50-100 bin USD: %91; ACV < 5 bin USD: %80 | aynı | CY2025 | doğrulandı (orta güven) |
| NRR çelişkisi | 2025 NRR medyanı kaynaklara göre %82 (ChartMogul, ≥ 250 bin USD ARR) ile %102-106 arasında | ChartMogul ve Aleph | 2025 | sentez: örneklem farkı; B hedefi Aleph medyanına göre NRR ≥ %100 |
| NRR x CAC payback matrisi | Yüksek NRR + düşük payback: şirketlerin %13'ü, ort. büyüme %71, Rule of 40 %47. Düşük NRR + yüksek payback: %12, büyüme %10, R40 %5 | [High Alpha / Growth Unhinged](https://www.growthunhinged.com/p/2025-saas-benchmarks-report) | Yayın 12 Kas 2025, n=800+ | doğrulandı |
| AI-native vs SaaS büyüme | Medyan büyüme: <1M ARR AI-native %100 vs SaaS %75; 1-5M %110 vs %40; 5-20M %90 vs %30 | aynı | aynı | doğrulandı |
| CAC payback | Medyan 16 ay (18'den iyileşti), üst çeyrek ≤ 6 ay (n=198) | Aleph x Benchmarkit 2026 (ikincil özetlerden) | CY2025 | doğrulanmadı (birincilde görülemedi; kapı ölçütü yapılmaz) |
| Burn multiple | Özel SaaS medyanı ~1,8x, üst çeyrek 1,1x (KeyBanc 2024 atfı); kural: < 1 çok iyi, 1-1,5 iyi, > 2 alarm (Craft Ventures) | [ikincil özet](https://www.ideaplan.io/metrics/burn-multiple) | 2024 | doğrulanmadı (birincil 2025 medyanı bulunamadı; kapı ölçütü yapılmaz) |
| Verimlilik eğilimi | 2025, beş yılın en büyük verimlilik iyileşmesi; kaynak maliyet kesintisi, kalıcı büyüme değil | [Aleph webinar](https://www.getaleph.com/webinar-replay/2026-financial-benchmarks) | 2025 | doğrulandı (orta güven) |
| SaaS büyüme (eski seri) | Medyan yıllık büyüme ~%30, üst çeyrek %60-70; NRR > %100 olanlar %54, NRR %60-80 olanlar %12 büyüdü | [ChartMogul SaaS Growth Report](https://chartmogul.com/reports/saas-growth-report/) | Haz 2023'e kadar 12 ay | doğrulandı (veri eski, yalnız yön) |
| GTM sahipliği | Şirketlerin %23'ünde free-to-paid dönüşümünü sales sahipleniyor; upsell'lerin %58'i sales + CS | [ProductLed](https://productled.com/blog/product-led-growth-benchmarks) | 2022 verisi | doğrulanmadı (bayat, düşük güven) |

### G.7 AI-native retention

| Gösterge | Değer | Kaynak | Veri | Etiket |
|---|---|---|---|---|
| AI-native medyan | GRR %40, NRR %48; karşılaştırma: B2B SaaS NRR %82 (üst çeyrek %97), B2C NRR %49 | [ChartMogul "The AI churn wave"](https://chartmogul.com/reports/saas-retention-the-ai-churn-wave/) | Yayın 10 Ara 2025; ~3.500 şirket, AI-native ~200; ≥ 250 bin USD ARR | doğrulandı |
| Fiyat noktasına göre | > 250 USD/ay: GRR %70, NRR %85; 50-249 USD: %45 / %61; < 50 USD: %23 / %32 | aynı | aynı | doğrulandı (fiyat kovaları yönsel, kova başına ~50 şirket) |
| Yıl içi iyileşme | AI-native medyan GRR Ocak %27 → Eylül %40 | aynı | 2025 | doğrulandı |
| Consumer AI app (birleşik okuma) | Ödeyen başına %41 daha fazla gelir, churn %30 daha hızlı; 12 ay retention aylık planda AI %6,1 vs diğer %9,5 | [RevenueCat](https://www.revenuecat.com/state-of-subscription-apps) | 2025 | doğrulandı |
| AI-native NRR %132 | Ayrı bir benchmark iddiası | [ikincil](https://www.withorb.com/blog/net-revenue-retention-statistics) | belirsiz | doğrulanmadı (kaynağı belirsiz; kullanılmaz) |

### G.8 B2B alıcı davranışı, kanal ve satış hattı

| Gösterge | Değer | Kaynak | Veri | Etiket |
|---|---|---|---|---|
| AI chatbot ile başlama | B2B yazılım alıcılarının %51'i araştırmaya Google'dan çok AI chatbot ile başlıyor (2025: %29); %71 araştırmanın bir noktasında kullanıyor | [G2 "The Answer Economy"](https://company.g2.com/news/g2-research-the-answer-economy) | Anket Mart 2026, yayın 15 Nis 2026, n=1.076 | doğrulandı |
| Chatbot'un shortlist etkisi | %69 chatbot önerisiyle ilk planladığından farklı vendor seçti; %85 AI cevabında geçen vendor hakkında daha olumlu; 3'te 1 hiç duymadığı vendordan aldı | aynı | aynı | düzeltildi ("vendor değiştirdi" değil "ilk planladığından farklı vendor seçti") |
| Review siteleri | Shortlist kaynağı olarak chatbot %17, review %15 | [G2 2025 Buyer Behavior](https://research.g2.com/cmos-2025-buyer-behavior-report-research-g2) | 2025 | doğrulanmadı (orta güven; bağımsız doğrulama turunda kontrol edilmedi) |
| Day One ve döngü | İlk temas yolculuğun %61'inde (önceki %69); temasın %79'unu alıcı başlatıyor; Day One listesinde ~3,6 vendor, kazananın %95'i o listede (önceki %85); döngü 10,1 ay (önceki 11,3); alıcıların %94'ü LLM kullanıyor; %58'i AI uygulamasını değerlendirmek için vendor'a daha erken geldi | [6sense 2025 Buyer Experience Report](https://6sense.com/report/buyer-experience/) | 2025, n~4.000 + 766 | doğrulandı |
| LinkedIn Thought Leader Ads | Medyan CTR %2,68, CPC 2,29 USD; single image CTR %0,42, CPC 13,23 USD (161 bin reklam, 211 şirket); yüksek CTR pipeline'ı öngörmüyor | [ZenABM](https://zenabm.com/blog/linkedin-ads-benchmarks) | tarih belirtilmedi | doğrulanmadı (tek ajans verisi) |
| 95-5 kuralı | Alıcıların ~%95'i herhangi bir anda pazarda değil | [CustomerThink](https://customerthink.com/?p=1033473) | tarih belirtilmedi | doğrulanmadı (sezgisel, düşük güven) |
| FDE | AI şirketlerinin yarısı FDE'yi kalıcı GTM hareketi olarak büyütmeyi planlıyor; %38'i FDE'yi öncelikle gelir rolü olarak kullanıyor | [ICONIQ State of AI 2026](https://www.iconiq.com/growth/reports/state-of-ai-2026) | Tem 2026 | doğrulandı |
| AI güvenlik pratikleri | Prompt injection tespiti %44, veri sızdırma önleme %38, proaktif adversarial test %21 | aynı | Tem 2026 | doğrulandı |
| SOC 2 maliyet ve süre | Type II ilk yıl toplam ~40-125 bin USD; Type II 6-12 ay (3-12 ay gözlem); önce Type I (4-8 hafta) | [Iomergent](https://iomergent.com/soc-2-for-startups/), [Promise.legal](https://promise.legal/guides/soc2-roadmap) | 2026 | doğrulanmadı (vendor tahmini) |
| Uyum talebi | ACC 2025: kurumların %51'i vendor'dan sertifika/güvence kanıtı istiyor; "%61 sözleşme için şart" birincilde bulunamadı | [Bright Defense özeti](https://www.brightdefense.com/resources/soc-2-for-saas/) | 2025-2026 | doğrulanmadı |
| Güvenlik anketi yükü | Tek anket 5-15 saat; vendor risk değerlendirmesine haftada 6,5 saat | [Vanta](https://www.vanta.com/resources/time-consuming-security-functions-to-automate) | 2024 | doğrulanmadı (vendor tahmini) |

### G.9 Tool ve agent-native ekosistem

| Gösterge | Değer | Kaynak | Veri | Etiket |
|---|---|---|---|---|
| MCP benimseme | Tier 1 SDK'lar toplamı ayda yaklaşık yarım milyar indirme; TypeScript ve Python SDK'ları ayrı ayrı 1 milyar toplam indirmeyi geçti (v1'deki "97 milyon+ aylık" yerine) | [MCP blog](https://blog.modelcontextprotocol.io/tags/protocol/) | 28 Tem 2026 | düzeltildi |
| MCP spesifikasyonu | 2026-07-28: stateless core, uzantılar (MCP Apps, Tasks), OAuth/OIDC hizalı yetkilendirme, resmi deprecation politikası (RC 21 May 2026) | aynı | 28 Tem 2026 | doğrulandı |
| MCP Apps | SEP-1865 Final, ilk resmi MCP uzantısı; 26 Oca 2026'da Claude ve VS Code Insiders, aynı hafta ChatGPT'ye açılmaya başladı | [SEP-1865](https://modelcontextprotocol.io/seps/1865-mcp-apps-interactive-user-interfaces-for-mcp), [MCP blog](https://blog.modelcontextprotocol.io/posts/2026-01-26-mcp-apps/) | 26 Oca 2026 | doğrulandı; host'lar arası özellik farkları doğrulanmadı (ikincil) |
| Resmi MCP registry | Preview Eylül 2025; API Ekim 2025'te v0.1'de donduruldu; ~9.652 kayıt | [MCP blog](https://blog.modelcontextprotocol.io/posts/2025-09-08-mcp-registry-preview/), [Atlan](https://atlan.com/know/ai-agent/what-is-an-mcp-registry.md) | Eyl-Eki 2025 | preview doğrulandı; GA durumu ve kayıt sayısı doğrulanmadı |
| Ekosistem büyüklüğü | Glama: 97.619 sunucu, 29.561 remote connector | [tech-insider özeti](https://tech-insider.org/ie/model-context-protocol-mcp-update-2026/) | 11 Eki 2026 | doğrulanmadı (tek ikincil kaynak) |
| Claude dizini | Tek portal claude.ai/directory/manage; her ücretli plan; remote MCP ve MCP App; MCPB kabul edilmiyor; skill yalnız plugin içinde; ad 100, tek satır 200, açıklama 2.000 karakter, 1-5 kategori, slug kalıcı; MCP App için 3-5 PNG (en az 1000 px) | [Claude docs](https://claude.com/docs/connectors/building/submission) | 14 Ekim 2026 | doğrulandı |
| Claude dizini etiketleri | Varsayılan Community; yüksek faydalı listelemeler otomatik olarak Verified incelemeye alınır (başvuru yok), etiket reviewer testinden sonra | [Claude docs: verification](https://claude.com/docs/connectors/verification) | 14 Ekim 2026 | düzeltildi (otomatik olan etiket değil, incelemeye yükseltme) |
| Claude plugin gönderimi | Organizasyon başına 24 saatte en fazla 10 gönderim (taslak ve geri çekilenler dahil); varsayılan olarak her sürümü Anthropic reviewer yayınlar | [Submit a plugin](https://claude.com/docs/plugins/submit) | 14 Ekim 2026 | doğrulandı |
| ChatGPT dizini | Dizin ChatGPT ve Codex arasında ortak; yalnız doğrulanmış birey ya da organizasyon; dolu demo hesabı şart; Plugin Directory geçişi 9 Tem 2026 | [OpenAI submission guidelines](https://developers.openai.com/apps-sdk/app-submission-guidelines), [Alpic](https://alpic.ai/blog/in-chatgpt-codex-merge-openai-combines-apps-and-plugins-all-based-on-mcp) | 14 Ekim 2026 | ortak dizin ve gönderim şartları doğrulandı; 9 Tem 2026 tarihi doğrulanmadı |
| ChatGPT ticaret kuralı | Ticaret yalnız fiziksel ürün; dijital ürün, abonelik, token/kredi satışı ve upgrade tanıtımı yasak; payment sheet private beta | [OpenAI submission guidelines](https://developers.openai.com/apps-sdk/app-submission-guidelines), [OpenAI monetization](https://developers.openai.com/plugins/build/monetization) | 14 Ekim 2026 | doğrulandı |
| Tarayıcı uzantısı dağılımı | 2024: uzantıların %85'i 1.000 kullanıcı altı, %0,22'si 1 milyon üstü; 2026 izleyici: medyan ~9 kullanıcı, %9,1'i 1.000 ve üstü | [Backlinko/DebugBear](https://backlinko.com/chrome-users), [profitable.app](https://profitable.app/chrome/stats) | 2024, 2026 | doğrulanmadı (orta güven; ikincil kaynak, bağımsız doğrulama turunda kontrol edilmedi) |
| Open VSX | 1.0 sürümü (Haziran 2026); ayda 600 milyon+ indirme; Cursor ve fork'lar Open VSX kullanır | [OpenSourceForU](https://www.opensourceforu.com/2026/06/eclipse-pushes-open-vsx-1-0-as-vendor-neutral-marketplace-alternative/) | Haz 2026 | doğrulanmadı (orta güven; ikincil kaynak) |
| Slack Marketplace | 2.600+ app; ön gönderim ölçütleri dış talep, çoklu workspace, destek hazırlığı; Temmuz 2026'dan beri başvuru için en az 10 aktif workspace kurulumu | [Slack newsletter](https://slack.dev/newsletter/platform-newsletter-june-2026/), [Slack changelog](https://docs.slack.dev/changelog/2026/09/01/slack-marketplace-install-requirement) | Haz-Eyl 2026 | doğrulandı; 2-3 aylık inceleme süresi doğrulanmadı (vendor beyanı) |
| HubSpot App Marketplace | En az 3 aktif, bağımsız production kurulumu (son 30 gün); yalnız OAuth; ilk inceleme 10 iş günü; aynı anda 1 başvuru | [HubSpot developer docs](https://developers.hubspot.com/docs/apps/developer-platform/list-apps/listing-your-app/app-marketplace-listing-requirements) | 14 Ekim 2026 | doğrulandı; sayfa tarihi (22 Ağustos 2025) doğrulanmadı |
| Raycast Store | 2.000+ uzantı; ayda 3 uzantı öne çıkarılır | [Raycast guidelines](https://manual.raycast.com/extensions-guidelines) | 2026 | doğrulanmadı (sayı ikincil) |
| AppFunctions | Jetpack `appfunctions` 1.0.0-alpha13 (7 Eki 2026), stabil, RC ve beta yok; Gemini entegrasyonu private preview | [Android](https://developer.android.com/jetpack/androidx/releases/appfunctions) | 7 Eki 2026 | düzeltildi (alpha10 yerine alpha13) |
| x402 ve MPP hacmi | Kümülatif 50 milyon USD ile yıllık 600 milyon USD arasında çelişkili rakamlar | [Defiprime](https://defiprime.com/stripe-mpp-vs-x402), [Dwellir](https://www.dwellir.com/blog/x402-vs-mpp-machine-payment-protocols) | 2026 | doğrulanmadı |
| Tool kanalı gelir verisi | Claude ve ChatGPT dizininden gelen dönüşüm ve gelir verisi yayımlanmış değil | yok | 14 Ekim 2026 | sentez: ilk T ürününde kendi ölçümüyle benchmark kurulur (15.3) |

### G.10 Platform ekonomisi

v1 §2.3 tablosu (aynen):

| Konu | Durum | Kaynak | Veri | Etiket |
| --- | --- | --- | --- | --- |
| Apple ABD, dış ödeme linki | Nisan 2025 kararıyla %0 komisyon ve serbest link hâlâ yürürlükte; Aralık 2025'te temyiz "makul" ücrete kapı açtı; Yüksek Mahkeme 30 Haz 2026'da davayı aldı, karar Haziran 2027'ye kadar; Apple %15 / %10 / %5 önerdi, onaylanmadı | [TNW](https://thenextweb.com/news/supreme-court-apple-epic-contempt-app-store-commission), [Courthouse News](https://courthousenews.com/apples-fight-over-commissions-for-linked-out-app-store-purchases-continues-in-federal-court/) | 30 Haz 2026 | doğrulandı; hukuken belirsiz, her fiyat kararında yeniden okunur |
| Apple Small Business Program | 1 milyon USD altı gelirde %15; 2. yıl aboneliklerde %15 | [Apple](https://developer.apple.com/app-store/small-business-program/) | 14 Ekim 2026 | doğrulandı |
| Apple AB (DMA), 1 Ekim 2026 | Core Technology Fee kalktı; mağaza dışı dağıtımda %5 Core Technology Commission; IAP %26/%15; alternatif PSP %20/%10; link-out %15/%10 | [Phiture](https://phiture.com/blog/apple-new-app-store-terms-2026/) | 1 Eki 2026 | doğrulandı |
| Google Play, 30 Haz 2026 (ABD/AEA/UK) | İlk 1 milyon USD %10; abonelikler %10; tek seferlik yeni kurulum %20; Play Billing kullanılırsa +%5; dış link ve alternatif faturalama ek ücretsiz | [Google](https://support.google.com/googleplay/android-developer/answer/16954621) | 30 Haz 2026 | doğrulandı |
| Web checkout etkisi | RevenueCat/Dipsea A/B: IAP %27,0 vs web %18,1 dönüşüm (-%33); %15 komisyonda müşteri başı gelir IAP 2,53 USD vs web 1,96 USD | [RevenueCat](https://revenuecat.com/blog/growth/iap-vs-web-purchases-conversion-test) | test tarihi belirtilmedi | düzeltildi (kaynak dokümandaki %15-20 kayıp ve 10.000 USD MRR eşiği yerine) |

Karar kuralı bu ekte tekrarlanmaz: Bölüm 2.6 ve 16.4.

B2B marketplace ve tool kanalı ücretleri:

| Kanal | Ücret ve koşul | Kaynak | Veri | Etiket |
|---|---|---|---|---|
| AWS Marketplace | SaaS public offer %3; private offer < 1 M USD TCV %3, 1-10 M %2, 10 M+ %1,5; yenileme %1,5; CPPO +%0,5; Güney Kore alıcılarında +%1 bölgesel ücret (1 Nis 2025) | [AWS listing fees](https://docs.aws.amazon.com/marketplace/latest/userguide/listing-fees.html) | 5 Oca 2024'ten beri | doğrulandı |
| Microsoft Marketplace | Transactable tekliflerde %3 standart hizmet ücreti; listeleme ücretsiz | [Microsoft Learn](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/marketplace-faq-publisher-guide) | 23 Tem 2026 | doğrulandı |
| Salesforce AppExchange | Checkout rev share %15 (+kartta 0,30 USD); ücretli app için security review zorunlu; eski dokümanda partner tier oranları %15-25 | [Salesforce packaging guide](https://developer.salesforce.com/docs/atlas.en-us.252.0.packagingGuide.meta/packagingGuide/appexchange_checkout_rev_share.htm) | eski doküman (sürüm 252) | doğrulandı (orta güven); güncel partner oranı doğrulanmadı |
| JetBrains Marketplace | Komisyon %15, tavan %25 (1 ay ihbarla değişebilir); vergi JetBrains'te; ödeme eşiği 200 USD/EUR | [JetBrains](https://plugins.jetbrains.com/docs/marketplace/revenue-sharing-and-fees.html) | sayfa 23 Oca 2024 | doğrulandı |
| Figma Community | %15; tek seferlik ya da abonelik, en az 2 USD; yalnız onaylı bireysel satıcı; yeni satıcı onayı şu an verilmiyor | [Figma help](https://help.figma.com/hc/en-us/articles/12067637274519-About-selling-Community-resources) | 14 Ekim 2026 | doğrulandı; kısıtın plugin'leri kapsayıp kapsamadığı doğrulanmadı |
| Notion | Şablon satışında %8 (bazı dil sürümlerinde %10) + 0,40 USD; entegrasyon listelemesinde satış yok; güvenlik incelemesi 5-10 iş günü | [Notion help](https://www.notion.com/help/selling-on-marketplace), [Notion developers](https://developers.notion.com/guides/get-started/marketplace-listing) | 2026 | doğrulanmadı (orta güven; bağımsız doğrulama turunda kontrol edilmedi) |
| Chrome Web Store | Mağaza içi ödeme 2020-21'de kapandı; üçüncü taraf ödeme serbest, monetizasyon listing'de açıklanmalı; affiliate politikası 10 Haz 2025'ten beri uygulamada; kayıt ücreti tarihsel olarak 5 USD | [Chrome blog](https://developer.chrome.com/blog/cws-policy-update-affiliate-ads-2025), [Chrome docs](https://developer.chrome.com/docs/webstore/register) | 2025-2026 | affiliate politikası doğrulandı; kayıt ücreti tutarı doğrulanmadı (resmi sayfa tutarı göstermiyor) |
| Claude ve ChatGPT dizinleri | Dizin içinde dijital satış ve ödeme mekanizması yok; listeleme ücretsiz | [Claude Partnership FAQ](https://claude.com/docs/connectors/building/partnership-faq), [OpenAI submission guidelines](https://developers.openai.com/apps-sdk/app-submission-guidelines) | 14 Ekim 2026 | doğrulandı (Claude için abonelik kapısına dair açık metin bulunamadı, orta güven) |
| Geliştirici hesapları | Apple Developer 99 USD/yıl, Play 25 USD | v1 "hafıza" | yok | doğrulanmadı; `legal_registration` kovasında tutar resmi sayfadan okunur |

### G.11 Bulut LLM fiyatları (v1 §4.3 aynen)

Birim: USD / 1 milyon token, Ekim 2026, resmi fiyat sayfaları. Kaynaklar: [Anthropic](https://platform.claude.com/docs/en/about-claude/pricing), [OpenAI](https://developers.openai.com/api/docs/pricing), [Google](https://ai.google.dev/gemini-api/docs/pricing). Etiket: doğrulandı (v1 yazımında resmi sayfalardan, 14 Ekim 2026). F5'te `F5/ai-yonlendirme.md` yazılırken üç sayfa yeniden okunur; güncelleme önce bu tabloda yapılır (G.0), 11.3'teki kopya aynı değerlerle düzeltilir.

| Katman | Model | Girdi | Çıktı | Cache okuma | Not | Veri | Etiket |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Ucuz (varsayılan) | Claude Haiku 5.5 | 0,10 | 0,50 | 0,01 | 100K üstü prompt'ta 0,50 / 2,50 | Eki 2026 | doğrulandı |
| Ucuz (varsayılan) | gpt-6-luna | 0,10 | 0,50 | 0,01 | OpenAI'nin en ucuz metin modeli | Eki 2026 | doğrulandı |
| Ucuz (varsayılan) | Gemini 3.5 Flash-Lite | 0,30 | 2,50 | 0,03 | Flash ailesinde ücretsiz katman var | Eki 2026 | doğrulandı |
| Orta | Claude Sonnet 5.5 | 2,00 | 10,00 | 0,10 |  | Eki 2026 | doğrulandı |
| Orta | gpt-6.1-sol | 2,00 | 10,00 | 0,10 |  | Eki 2026 | doğrulandı |
| Orta | Gemini 3.8 Flash | 0,75 | 3,75 | 0,075 | 1 Ocak 2027'den itibaren 1,50 / 7,50 | Eki 2026 | doğrulandı |
| Üst | Claude Opus 5.5 | 4,00 | 20,00 | 0,20 |  | Eki 2026 | doğrulandı |
| Üst | Gemini 4 Argon | 2,00 | 10,00 | 0,10 | 1 Aralık 2026'dan itibaren 4,00 / 20,00 | Eki 2026 | doğrulandı |
| Üst | gpt-6-astra | 10,00 | 50,00 | 1,00 |  | Eki 2026 | doğrulandı |

Üç sağlayıcıda da batch %50 indirimli; Anthropic'te cache okuma girdi fiyatının %5-10'u. Yönlendirme kuralı ve kullanıcı başı maliyet hesabı: 11.3.

