## 16. Monetizasyon ve fiyatlandırma

Bu bölüm fazlar arası bir başvuru bölümüdür: F2 monetizasyon hipotezini (8.x), F4 paywall ve fiyat ekranını (10.x), F5 ödeme uygulamasını (11.7), F8 fiyat değişikliğini ve F9 gelir ölçümünü (15.1) buradan okur. Hangi alt bölümün uygulanacağını `state.product.monetization`, `payer` ve `hybrid` alanları belirler (bkz. Bölüm 3.1, 3.5).

| `monetization` değeri | Dal | Uygulanan alt bölümler |
|---|---|---|
| `iap-sub` | C, H bireysel huni (mobil) | 16.1, 16.2, 16.3, 16.4 |
| `hybrid-credit` | C (AI app), B | 16.3 (C satırları ya da B güncellemesi) |
| `web-sub` | C (web), H takım hunisi | 16.4 (web checkout), 16.5 |
| `seat+usage` | B, H organizasyon hunisi | 16.1 B sütunu, 16.5, 16.7 |
| `usage` | T, B (API) | 16.1 T sütunu, 16.6 |
| `outcome-addon` | B (AI-native) | 16.5 outcome satırı |

Ortak kural: fiyat değişikliği her dalda `always_ask` kategorisidir (Ek A `defaults.always_ask: fiyat_degisikligi`); agent fiyat önerisi ve test planı hazırlar, mağazada, Stripe'ta ya da sözleşmede fiyatı insan değiştirir.

### 16.1 Para kuralları

v1 §8 giriş ilkesi (C dalı, aynen): Gün 1'den monetize et, paywall'ı hissin zirvesine koy, purchase event'ini revenue değeriyle Meta'ya gönder ve LTV > CAC olmadan reklam basma. 46.000 kullanıcı 0 gelir anti-pattern'i kullanıcı sayısını vanity metric yapar; medyan abonelik app'i launch'tan 12 ay sonra ayda 72 USD kazanır (RevenueCat 2026), yani varsayılan sonuç başarısızlıktır ve sistem bunu düzeltmek içindir.

**7 para kuralı (C dalı, v1 §8.1 aynen):**

| Kural | İçerik | 2026 verisi |
| --- | --- | --- |
| 1. Büyüme matematik | LTV vs CAC; şans değil aritmetik | Medyan RPD D60 0,34 USD; hard paywall 3,09 USD |
| 2. Gelir reklamı limitler | Ödeme aktif olmadan reklam yok |  |
| 3. Monetizasyonu geciktirme | İlk günden ücretli; Finch gün 1'den ücretli, bedava katman yok | Hard paywall D35 dönüşümü %10,7 vs freemium %2,1 |
| 4. Free ≠ payer | Meta'ya purchase event + revenue; install'a optimize edersen ödemeyen gelir | Meta learning phase: ad set başına 7 günde 50 event |
| 5. 7x7 | 7 USD/ay + 7 gün trial ile dönüşüm verisi topla | Medyan aylık fiyat 10 USD; 7 USD medyanın altı, test için uygun |
| 6. Trial'ı değer gösterdikten sonra + sosyal kanıtla | "10.000 kişi bu planı seçti" | Onboarding sonu paywall (trial ile) %1,35 vs app içi %0,89 (Adapty 2026; doğrulanmadı) |
| 7. İki taraflı referral | Hem davet eden hem edilen kazanır | Bölüm 14.3 |

Kaynaklar: [RevenueCat State of Subscription Apps 2026](https://www.revenuecat.com/state-of-subscription-apps) (RPD, hard paywall %10,7 vs %2,1: doğrulandı, v1 §15.1), [Meta learning phase](https://developers.meta.com/horizon/resources/launch-ad-campaign/) (50 event: doğrulandı, v1 §15.1), [Adapty paywall 2026](https://adapty.io/blog/markdown/high-performing-paywall-2026.md). v1'de "doğrulanmalı" yazan satırlar v2 etiketiyle "doğrulanmadı" olarak taşındı; bu satırlar karar kuralı değildir. Kural 7'nin v1 atfı (Bölüm 11) v2'de 14.3'tür.

**B ve T karşılıkları:** C kuralları B ve T dalına aynen taşınmaz; her kuralın dal karşılığı aşağıdadır. Kuzey metrikleri Bölüm 3.2 dal profilindeki gibidir.

| C kuralı | B karşılığı | T karşılığı | Dayanak ve kanıt |
|---|---|---|---|
| 1. LTV vs CAC | NRR ve CAC payback birlikte okunur; NRR ≥ %100 hedefi (CY2025 medyan %102, üst çeyrek %108); GRR < %80 ürün/ICP sorunudur, fiyatla çözülmez | Action (tool çağrısı) başı brüt marj pozitif ve haftalık aktif bağlantı büyüyor | [Aleph x Benchmarkit 2026](https://www.getaleph.com/answers/gross-revenue-retention-saas-2026) (doğrulandı: medyan %102, GRR medyan %84; üst çeyrek %108 ve "GRR < %80" kuralı orta güvenli araştırma notu, doğrulanmadı); CAC payback medyanı 16 ay (doğrulanmadı, karar eşiği yapılmaz); T satırı sentez |
| 2. Ödeme aktif olmadan reklam yok | Ödeme ve aktivasyon event'i (`activated`) uçtan uca görünmeden paid yok (K5.event ön koşulu, Ek H) | `tool_call` meter event'i faturaya bağlanmadan paid yok | Sentez; paid `start_after` B/T için F6 (bkz. Bölüm 14.1) |
| 3. Monetizasyonu geciktirme | Varsayılan giriş 14 gün trial; freemium yalnız viral ya da ekip genişlemesi varsa (16.5) | Ücretsiz katman + credit; usage ölçümü ilk sürümde açık | [ChartMogul Conversion Report 2026](https://chartmogul.com/reports/saas-conversion-report/) (doğrulandı); T satırı b2b §12 sentez |
| 4. Free ≠ payer | Signup ya da aktif kullanıcı değil, 6 ay kohort free-to-paid ve PQL ölçülür | Kurulum ya da bağlantı ≠ ödeyen; harici checkout dönüşümü ayrı ölçülür | ChartMogul (medyan free-to-paid %8, doğrulandı); T satırı tool §12 Etki 7 |
| 5. 7x7 fiyat testi | Fiyat noktası GTM hareketinden (S5) gelir; aylık 50 USD altı AI ürününde "trial gibi churn" uyarısı: yıllık plan, ekip katmanı ya da upmarket | Abonelik taban + usage overage; birim action/task | [ChartMogul AI churn wave](https://chartmogul.com/reports/saas-retention-the-ai-churn-wave/) (< 50 USD/ay AI-native GRR %23, doğrulandı; kova başına ~50 şirket, yönsel) |
| 6. Trial'ı değerden sonra | Kartlı trial yalnız ICP net ve TTV < 1 gün ise; aksi halde kartsız trial + aktivasyon e-postası + PQL | Limit uyarısı ilk başarılı tool çağrısından sonra; dizin içinde upgrade tanıtımı yok (18.7) | ChartMogul (doğrulandı); [OpenAI submission guidelines](https://developers.openai.com/apps-sdk/app-submission-guidelines) (doğrulandı) |
| 7. İki taraflı referral | Genişleme motoru: workspace daveti, seat ve credit artışı (NRR'ı taşır) | Paylaşılabilir tarif ve şablon, birden çok host'tan çağrılma | Sentez (b2b §12, tool §10); kalibre edilecek |

### 16.2 Paywall ve fiyat tasarımı (C)

Uygulama koşulu: `type: C` ya da `hybrid: true` ve bireysel huni mobil. B dalında paywall bölümleri devre dışıdır (3.1.3(c), 16.7); T dalında dizin içi paywall yasaktır (18.7).

**Paywall yeri: hard mı soft mu? (v1 §8.2 aynen)**

| Model | Dönüşüm | Retention / LTV | Ne zaman |
| --- | --- | --- | --- |
| Hard paywall (onboarding sonunda, bedava katman yok) | D35 %10,7; RPI D60 3,09 USD ([RevenueCat](https://www.revenuecat.com/state-of-subscription-apps)) | 1 yıl retention %27 (freemium %28 ile eşit); Adapty: 1 yıl LTV +%21 ([Adapty](https://adapty.io/blog/markdown/high-performing-paywall-2026.md), iç tutarsızlık var) | His net, aha ekranı güçlü, tek etkileşimli ürün |
| Soft paywall (değer göster, sonra trial) | Daha düşük anlık dönüşüm | Daha geniş kullanıcı tabanı, organik paylaşım için | Sosyal/viral mekanik, paylaşım ekranı taşıyıcı |
| Hissin zirvesine paywall (short drama modeli) | 10 bölüm ücretsiz, 11. bölüm öpüşme anında coin | Sürekli coin geliri | Seri tüketim, merak döngüsü |
| Dakika başı (Astrotalk modeli) | Ön taahhüt yok | Kullanım arttıkça gelir | Gerçek insan veya karakterle canlı etkileşim |

Kural: Hard paywall + "3 gün sonra hatırlat" ikincil yolu ile başla; soft paywall'ı A/B test et; hangisi LTV yüksek ona git. Dönüşüm değil LTV kazanır.

**Fiyatlandırma ve paywall tasarımı (v1 §8.3 aynen)**

| Öğe | Uygulama | Dayanak |
| --- | --- | --- |
| Charm pricing | 9,99 / 59,99 | Yaygın pratik |
| 3 plan + decoy | Haftalık 9,99 (charm), Yıllık 59,99 BEST VALUE, Aylık 19,99 (decoy, yıllığı iyi göstermek için) | Kaynak doküman; RevenueCat'te haftalık planların payı yükseliyor |
| Günlük framing | Yıllık 59,99 = "günde 0,17 USD'den az" | Davranışsal ekonomi |
| Save X% rozeti | Yıllıkta "%75 tasarruf" |  |
| Kişiselleştirilmiş başlık | "Evde başlangıç kilo verme planın hazır" | Onboarding cevaplarından |
| Sosyal kanıt | "10.000 kişi bu planı seçti" |  |
| Mid-flow rating | Paywall'dan önce, aha anında puan iste |  |
| Trial süresi | 7 gün standart; 17-32 günlük trial %42,5 dönüşüyor (4 gün ve altı %25,5) | RevenueCat 2026 |

Kaynak: [RevenueCat 2026 özet](https://www.revenuecat.com/blog/growth/subscription-app-trends-benchmarks-2026.md). v2 notu: sosyal kanıt satırındaki sayı gerçek kullanıcı sayısıyla doldurulur; uydurma sayı Apple 2.3 ve tüketici hukuku riski taşır (sentez; 18.2, 18.6). Paywall metni F6'da ASC metadata kurallarıyla birlikte kontrol edilir (sağlık, kesinlik, garanti iması yok; bkz. Bölüm 8 ürün anayasası). Paywall A/B aracı ve ölçüm kaynağı 17.2'dedir (RevenueCat `paywall_conversion` chart'ı; Superwall MCP ölçüm için kullanılmaz).

### 16.3 Hybrid ve credit katmanı

**C dalı (v1 §8.4 aynen):** 2025'te app'lerin %63,5'i yalnız abonelik, %23,2'si abonelik + lifetime, %10,7'si abonelik + consumable (RevenueCat). AI app'lerde ödeyen başına gelir %41 yüksek ama churn hızlı; consumable katman bunu dengeler.

| Katman | Ne için | Örnek |
| --- | --- | --- |
| Abonelik | Günlük ritüel, karakter, plan | 7-10 USD/ay, 35-60 USD/yıl |
| Consumable / coin / credit | Yoğun AI kullanımı, bölüm açma, karakter kurtarma | Short drama coin; "ekstra analiz paketi" |
| Lifetime | Yüksek niyetli azınlık, nakit öne çekme | 4 app'ten 1'i sunuyor |
| Dakika / seans | Canlı insan veya premium karakter | Astrotalk modeli |
| Fiziksel ürün | Aynı kitleye ikinci satış | Astrotalk mağazası (yılda 140 crore rupi) |

Credit tabanlı AI fiyatlaması için 2026'da yayınlanmış benchmark yok (RevenueCat: nitel rehber); kendi verinle 7x7 testinin yanına bir credit paketi A/B'si koy. Kaynak: [RevenueCat hybrid](https://www.revenuecat.com/blog/growth/ai-hybrid-monetization.md).

**B dalı güncellemesi (düzeltildi):** "credit için benchmark yok" ifadesi yalnız consumer abonelik app'leri için geçerlidir. B2B'de credit ve consumption modeli artık ölçülüyor:

| Veri | Rakam | Kaynak | Kanıt |
|---|---|---|---|
| Credit modeli yayılımı | PricingSaaS 500 içinde credit modeli olan şirket 35 → 79 (+%126; 2024 sonu → 2025); Figma, HubSpot, Salesforce dahil | [Growth Unhinged / PricingSaaS](https://www.growthunhinged.com/p/2025-state-of-saas-pricing-changes) | doğrulandı |
| AI builder'larda model karışımı | Consumption %35 → %42, outcome %18 → %23 (6 ayda); ortalama 1,7 model | [ICONIQ State of AI 2026](https://www.iconiq.com/growth/reports/state-of-ai-2026) | doğrulandı |
| Genel B2B kayması (12 ay) | Flat-fee %29 → %22, seat %21 → %15, hybrid %27 → %41 | [Growth Unhinged 2025 State of B2B Monetization](https://kylepoyar.substack.com/p/2025-state-of-b2b-monetization) | doğrulandı |
| AI brüt marj | 2025 %45, 2026 projeksiyon %53, 2027 %59 | [ICONIQ](https://www.iconiq.com/growth/reports/state-of-ai-2026) | doğrulandı |
| Referans birim fiyat | Agentforce 1 action = 20 Flex Credit = 0,10 USD; 100.000 credit = 500 USD | [Salesforce](https://www.salesforce.com/news/press-releases/2025/05/15/agentforce-flexible-pricing-news/) | doğrulandı |

Karar kuralları (B): credit şablonu "credit paketi + aşım fiyatı + yıllık taahhüt"; AI brüt marjı < %50 ise credit ya da usage katmanı zorunlu; model yönlendirme maliyeti (Bölüm 11.3) B dalında marj kalemi olarak raporlanır.

### 16.4 Platform, web checkout ve RPD (C)

**Web checkout ve platform kararı (v1 §8.5 aynen)**

| Durum | Karar |
| --- | --- |
| Yıllık gelir 1 milyon USD altı (Small Business Program %15, Google %10) | App Store / Play'de kal; web checkout müşteri başı geliri düşürür (IAP 2,53 USD vs web 1,96 USD, %15 komisyonda) |
| Yıllık 1 milyon USD üstü, %30 dilimi | Web checkout A/B: dönüşüm -%25-35 beklenir, ARPU artabilir; ABD'de dış link %0 komisyon hukuken askıda (Yüksek Mahkeme kararı Haziran 2027'ye kadar) |
| AB | 1 Ekim 2026 şartları: link-out %15/%10; alternatif PSP %20/%10 |
| Android | İlk 1 milyon USD %10; dış link ve alternatif faturalamada ek %5 billing ücreti yok |

Kaynaklar (v1 §2.3 ve §15.2): [Apple Small Business Program](https://developer.apple.com/app-store/small-business-program/), [RevenueCat IAP vs web testi](https://revenuecat.com/blog/growth/iap-vs-web-purchases-conversion-test) (IAP %27,0 vs web %18,1, -%33), [TNW Epic v. Apple](https://thenextweb.com/news/supreme-court-apple-epic-contempt-app-store-commission), [Phiture Apple AB 2026](https://phiture.com/blog/apple-new-app-store-terms-2026/), [Google Play ücretleri](https://support.google.com/googleplay/android-developer/answer/16954621). Platform ücret tablosunun tamamı Bölüm 2.6 ve Ek G'dedir; değişiklik yalnız orada güncellenir.

**iOS ve Android ayrımı (v1 §8.6 aynen):** iOS öder, Android sorgular. iOS: trial → abonelik. Android: reklam + düşük fiyat + consumable. İlk 6 ay tek platform; Türkiye'de Android payı yüksek olsa da ödeme niyeti için iOS'ta başla, sonra Android'e Google'ın %10 komisyonuyla düşük fiyatlı plan taşı (yön kaynak dokümandan; Türkiye'ye özgü abonelik dönüşüm verisi bulunamadı, doğrulanmadı).

**RPD matematiği (v1 §8.7 aynen):** RPD = toplam gelir / toplam indirme. Örnek: 1.000 indirme, 20 ödeme × 10 USD = 200 USD, RPD = 0,20 USD; bu senin maksimum CPI'n. Hard paywall ile aynı 1.000 indirmede D35 dönüşüm %10 ise RPD 1,00 USD'ye çıkar ve reklam alanı açılır. LTV hesaplayana kadar RPD ile karar ver; LTV/CAC hedefi 3 üstü.

v2 bağlantısı: K8 ölçütü "CPI < RPD, D60 RPD > CPI ve tahmini LTV yöntemi yazılı"dır; gerçek LTV/CAC > 3 yalnız 12 ay verisiyle F9'da (K9P) değerlendirilir (bkz. Bölüm 14, 15). RPD'nin kaynağı ve sorgusu metrik sözlüğündedir (17.5).

### 16.5 B2B giriş modeli ve fiyat modeli

**Giriş modeli** ([ChartMogul SaaS Conversion Report, 4 Şubat 2026](https://chartmogul.com/reports/saas-conversion-report/), n=200; rakamlar katılımcı tahminidir, denetlenmiş ürün verisi değildir):

| Model | Pay (birincil giriş) | Free-to-paid: iyi / çok iyi | Ziyaretçi-signup | Karar kuralı | Kanıt |
|---|---|---|---|---|---|
| Kartsız free trial | Trial toplamı %57 | %4-6 / %10-15 | %4,5 | Varsayılan: 14 gün, kartsız; aktivasyon e-postası ve PQL ile birlikte | doğrulandı |
| Kartlı free trial | Trial ürünlerinin %20'si kart istiyor | %25-35 / %50-60 (ortalama ~%30) | %3,5 | Yalnız ICP net ve TTV < 1 gün ise; aksi halde huni daralır | doğrulandı |
| Freemium | %26 | %3-5 / %8-12 | %9 (ungated %7) | Yalnız viral ya da ekip genişlemesi varsa; ziyaretçi-başına-ödeyen ile ölçülür | doğrulandı |
| Reverse trial | %7 | %4-6 / %8-12 | | Varsayılan yapılmaz; freemium tabanı varken A/B | doğrulanmadı (örneklem küçük, rapor farkın anlamlı olmadığını kendisi belirtiyor) |

Ek veriler: trial süresi %62'de 14 gün, %14'te 7 gün, %14'te 30 gün (consumer'daki 7 gün B2B'ye taşınmaz); 6 ay içinde free-to-paid medyanı %8. İkinci kaynak (First Page Sage, opt-in %18,2, opt-out %48,8) yalnız yön verir, karar kuralı değildir (doğrulanmadı, düşük güven; [Fungies özeti](https://fungies.io/saas-free-trial-vs-freemium-2026.md)).

**Fiyat modeli:**

| Karar | Kural | Dayanak | Kanıt |
|---|---|---|---|
| Varsayılan model | Hybrid: platform ücreti + seat, credit ya da usage; saf seat yeni üründe varsayılan değil | Hybrid %27 → %41 ([Growth Unhinged](https://kylepoyar.substack.com/p/2025-state-of-b2b-monetization)) | doğrulandı |
| Outcome fiyatı | Yalnız sonuç ölçülebilir, atfedilebilir ve müşteri tarafında tartışmasızsa; AI-native için deneysel add-on katmanı. Outcome tanımı sözleşmede yazılır | Intercom Fin 0,99 USD / outcome, konuşma başına en fazla 1 ([Intercom](https://www.intercom.com/learning-center/intercom-pricing)); outcome payı ICONIQ'te %23 (AI builder örneklemi), Poyar'da yaklaşık %5 (genel SaaS): fark örneklem farkıdır | doğrulandı; Poyar'ın "2028'de %25" beklentisi doğrulanmadı ve kullanılmaz |
| Usage katmanı zorunluluğu | AI brüt marjı < %50 ise usage ya da credit katmanı zorunlu | AI brüt marj 2025 %45 ([ICONIQ](https://www.iconiq.com/growth/reports/state-of-ai-2026)) | doğrulandı |
| Düşük fiyatlı AI ürünü | Aylık 50 USD altı AI-native ürün "trial gibi" churn eder: yıllık plan, ekip katmanı ya da upmarket değerlendirilir; ilk 6 ay "deneyici" kohort ayrı izlenir | < 50 USD/ay GRR %23, NRR %32; > 250 USD/ay GRR %70 ([ChartMogul](https://chartmogul.com/reports/saas-retention-the-ai-churn-wave/)) | doğrulandı (fiyat kovaları yönsel) |
| Fiyat sürümü | Fiyat sayfası ve billing altyapısı ilk günden sürümlü kurulur (`pricing_version` alanı event şemasında, 11.8) | AI şirketlerinin %37'si 12 ayda AI fiyat modelini değiştirmeyi planlıyor ([SaaStr özeti](https://www.saastr.com/the-execution-era-of-ai-5-key-takeaways-from-iconiqs-state-of-ai-report)) | orta güven, ikincil özet; yön olarak kullanılır |
| Billing altyapısı | Stripe Billing (meter event) varsayılan; kurumsal commit/drawdown için ayrı metering vendoru şart değil | [Stripe Agents](https://docs.stripe.com/agents), [Token billing](https://docs.stripe.com/billing/token-billing.md) | doğrulandı; Stripe'ın Metronome satın alma tarihi doğrulanmadı |
| Ödeme kanalı | Stripe/fatura ya da sözleşme; enterprise'ta marketplace private offer (AWS SaaS public %3, private < 1 M USD TCV %3; Microsoft transactable %3) | [AWS listing fees](https://docs.aws.amazon.com/marketplace/latest/userguide/listing-fees.html), [Microsoft Learn](https://learn.microsoft.com/en-us/partner-center/marketplace-offers/marketplace-faq-publisher-guide) | doğrulandı; Salesforce AppExchange güncel oranı doğrulanmadı |

Açık iş: TR'den ödeme alan B ve T ürünleri için faturalama altyapısı karşılaştırması (Stripe'ın TR desteği, Paddle, Lemon Squeezy vb.) araştırılmadı (doğrulanmadı). F2 monetizasyon hipotezinde bu satır açık kalır; F5 ödeme uygulamasından önce `z2o-os:deep-research` ile kapatılır.

### 16.6 Tool fiyatlama ağacı

```
T dalı fiyat birimi seçimi (sentez: tool §4, §12)
  Birincil çağıran kim?
    insan kullanıcı (power user, ekip)      → koltuk / abonelik
    agent (API, MCP tool çağrısı)           → usage: her tool çağrısında Stripe meter event
    karışık                                  → abonelik taban + usage overage
  Gelir nerede tahsil edilir?
    Claude ve ChatGPT dizinleri              → dizin içinde dijital satış yok: OAuth ile kendi hesabı + kendi web checkout'u
    JetBrains, Figma, Notion şablon          → marketplace içi satış mümkün (komisyon aşağıda)
    Chrome, Slack, Raycast, CLI              → harici ödeme; Chrome'da monetizasyon listing'de beyan edilir
  Deney katmanı (ana gelir modeli yapılmaz)  → x402, Stripe MPP
```

| Kanal | Dizin içi satış | Gelir yolu | Kanıt |
|---|---|---|---|
| Claude connector ve plugin | Yok; listeleme ücretsiz, "not pay-to-play"; politika para ve kripto transferini yasaklar | Harici abonelik ya da usage + OAuth | [Partnership FAQ](https://claude.com/docs/connectors/building/partnership-faq), [Software Directory Policy](https://support.claude.com/en/articles/13145358-anthropic-software-directory-policy) (orta güven; harici abonelik kapısının politika durumu doğrulanmadı) |
| ChatGPT plugin (Apps SDK) | Dijital ürün, abonelik, token/kredi satışı yasak (freemium upsell dahil); plan gösterme, abonelik başlatma, upgrade tanıtımı yasak; yalnız bilgi amaçlı plan sayfası linki | Mevcut hesaba giriş; ChatGPT edinim hunisi değil, kullanım ve tutundurma kanalı | [OpenAI submission guidelines](https://developers.openai.com/apps-sdk/app-submission-guidelines) (doğrulandı) |
| JetBrains Marketplace | Var, %15 (tavan %25) | Marketplace lisansı | [JetBrains fees](https://plugins.jetbrains.com/docs/marketplace/revenue-sharing-and-fees.html) (doğrulandı, belge 2024) |
| Figma Community | Var, %15, en az 2 USD; yeni satıcı onayı şu an verilmiyor | Tek seferlik ya da abonelik | [Figma help](https://help.figma.com/hc/en-us/articles/12067637274519-About-selling-Community-resources) (doğrulandı); yeni satıcı kısıtının plugin'leri kapsayıp kapsamadığı doğrulanmadı |
| Notion | Şablonda var (%8, bazı dillerde %10, + 0,40 USD); entegrasyonda yok | Harici | [Notion help](https://www.notion.com/help/selling-on-marketplace) (doğrulanmadı, orta güven) |
| Chrome Web Store | Yok (mağaza ödemesi 2020-21'de kapandı) | Üçüncü taraf ödeme + listing'de beyan | [Chromium extensions grubu](https://groups.google.com/a/chromium.org/g/chromium-extensions/c/LUeUGdbQVHk/m/AjH424g2AAAJ) (doğrulanmadı, orta güven) |
| x402, Stripe MPP | Protokol düzeyi per-call ödeme | Deney | Hacim rakamları çelişkili (doğrulanmadı); [Defiprime](https://defiprime.com/stripe-mpp-vs-x402) |

Kurallar:
- Eşitlik: ChatGPT plugin'inde harici servisten daha kötü özellik ya da ChatGPT'ye özel ücret yasaktır; "lite" plugin yapılmaz ([OpenAI](https://developers.openai.com/apps-sdk/app-submission-guidelines), doğrulandı).
- Birim fiyat referansı action ya da task'tır (Agentforce 0,10 USD/action, 16.3); T dalında K8 ölçütü "action başı marj pozitif"tir.
- `payer: self` olan bir T ürünü H değildir: self-serve usage hunisi uygulanır, 16.2 paywall kuralları uygulanmaz (bkz. Bölüm 3.5).

### 16.7 B2B mobil ve hibrit ödeme

| Durum | Kural | Kaynak | Kanıt |
|---|---|---|---|
| Yalnız organizasyonlara satılan mobil app | 3.1.3(c): app yalnız organizasyonlara çalışanları ya da öğrencileri için doğrudan satılıyorsa önceden satın alınmış abonelik ve içeriğe IAP'siz erişim verilebilir; satış web ya da sözleşmeyle, app erişim istemcisidir. Consumer, tek kullanıcı ve aile satışı IAP kullanır | [App Store Review Guidelines](https://developer.apple.com/app-store/review/guidelines/) (son güncelleme 8 Haziran 2026) | doğrulandı |
| Multiplatform abonelik | 3.1.3(b): web'de alınan abonelik app'te kullanılabilir, ancak aynı öğeler app içinde IAP olarak da sunulmalıdır | aynı | doğrulandı |
| Tek müşteriye özel ya da beyaz etiket | Custom Apps (ASC "Private" dağıtım, Apple Business/School Manager); ASO gerekmez, Apple incelemesi yine var | [Apple Custom apps](https://developer.apple.com/custom-apps/) | doğrulandı |
| H (`payer: both`) | Bireysel plan IAP ile C hunisinden (16.2 paywall, ASO), takım planı web'den B hunisinden (workspace daveti, PQL); Pazartesi tablosu iki bloklu, kuzey metrikleri bloklar arasında toplanmaz (15.1) | b2b §10; Bölüm 3.5 | sentez |
| Mobilin rolü (B) | Mobil ilk günden yapılmaz; aktivasyon olayı mobilde ise ya da saha, onay, bildirim gerekçesi varsa | b2b §10 | sentez, düşük güven |

Tutarlılık kontrolü (3.6) bu bölümle bağlıdır: `type=B ∧ monetization=iap-sub ∧ payer=org` ve `hybrid=true ∧ payer≠both` yasak kombinasyondur, K0 `netleştir` olur.

**Bölüm 16 slot eşlemesi** (bağlar `.appbuilder/tool-map.yaml`'dan çözülür, Bölüm 21.1; kişisel bağlar overlay'dedir):

| İş | Slot | Destek slot'ları | Not |
|---|---|---|---|
| Fiyat modeli, paket, fiyat testi | `slot:pricing` | `slot:unit_economics` | Varsayılan bağ `library:reklam-buyume/pricing-and-offers`; fiyat değişikliği her dalda `always_ask` (AA) |
| Paywall ve upgrade ekranı (C, H) | `slot:conversion_cro` | `slot:ux_design` | Fallback: onboarding ve paywall kontrol listesi |
| B2B metrik ve birim ekonomi | `slot:unit_economics` | `slot:kpi_report`, `slot:product_analytics` | Varsayılan bağ `library:finans/saas-unit-economics` |
| Web ve usage faturalama (B, T, C web) | `slot:iap_billing` | `slot:implementation` | Varsayılan bağ `library:backend-api/payments-integration` |
| IAP uygulaması (StoreKit 2, Play Billing, RevenueCat SDK, sunucu bildirimi) | `slot:iap_billing` | `slot:conversion_cro` | `phase:iap-billing` (`taslak`; IAP ve paywall boşluğunu kapatır) |
| Mağaza komisyonu ve vergi farkındalıklı birim ekonomi | `slot:unit_economics` | `slot:pricing` | Fallback: mağaza kesintisi, vergi ve bölge fiyatı satırlı hesap tablosu (`templates/fiyat-modeli.md`) |
| Ücretli araç ya da veri harcaması | `slot:budget_check` | | `script:budget.py status`; global tavan profil `budget.cap_usd` |

