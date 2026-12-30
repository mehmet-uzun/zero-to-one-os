## 15. F9 Ölçüm, öğrenme ve portföy kararı

Bu faz bir döngüdür, bitmez: haftalık olarak Pazartesi tablosu, tek funnel düşüşü, deney backlog'u, yorum ve SOV takibi; ayda bir portföy kararı (ölçek, bakım, pivot, öldür) ve gerekiyorsa sunset protokolü. Eski F10 bu fazın aylık katmanıdır. Çıktıları `{artifact_root}/<slug>/F9/pazartesi-{date}.md`, `{artifact_root}/<slug>/experiments.json`, `F9/portfoy-karari-{date}.md` ve gerektiğinde `F9/sunset-plani.md`'dir. Kapıları **K9 HAFTALIK** ve **K9P AYLIK PORTFÖY**'dür. Mod B'de teşhis puan kartı ayda bir aynı şablonla yeniden skorlanır.

**Ortak kurallar**

| # | Kural | Gerekçe ve kaynak |
|---|---|---|
| O1 | Ritim: her Pazartesi tablo, tek düşüş ve deney kararı; her ayın ilk Pazartesisi K9P portföy paketi. Tarih ve dosya adları {date}. | v1 §12.2; yapı (c) |
| O2 | Veri yolu v2.0'da `data_mode: manuel`: insan export'ları `F9/raw/{date}/` altına koyar, agent yalnız dosya okur. Mağaza API anahtarları agent tarafından okunmaz (17.4); ASC verisi her durumda manuel export'tur. API toplama yalnız bağlantı katmanı kurulmuşsa (Bölüm 17, G4) Pazartesi elle tetiklenen workflow ile yapılır; n8n job'ı sonraki sürüm adayıdır (G4). | insan kararı {date}; RT 1, 4 |
| O3 | Gözetimsiz (zamanlanmış) koşu yalnız kurallarına uyan işleri yapar: aylık `slot:aso_audit` (iTunes Search API) ve yerel dosya işleri (Pazartesi tablosu iskeleti, kapı paketi yaşlanma kontrolü). ASC, Play, RevenueCat, PostHog toplama ve AI SOV gözetimsiz koşuda yapılmaz. | Bölüm 21.7; gözetimsiz koşu kuralı (web yok, dışarı yazma yok, ücretli model yok) |
| O4 | Tutarlılık: örtüşen metrik çiftlerinde kaynaklar arası fark %10'u aşarsa o hafta ölçüm düzeltme işi açılır ve ilgili satır "ölçüm güveni düşük" etiketiyle yazılır. Bu bir K9 ölçütüdür; teşhiste (K1B) değil burada kapıdır. | RT 5; [aud §1] |
| O5 | Haftada tek düşüş düzeltilir (v1 §12.3). Diğer düşüşler backlog'a yazılır. | v1 §12.3 |
| O6 | Deney tasarımı ve analizi agent; rollout ve kill kararı insan. Agent hipotez silemez, yalnız durum ve kanıt yazar. Canlı fiyat değişikliği `always_ask`. | [Amplitude](https://amplitude.com/press/amplitude-introduces-agentic-ai-analytics-for-the-next-era-of-product-experiences) deseni (doğrulandı, duyuru); [Anthropic Engineering](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) (doğrulandı) |
| O7 | Hedefler "medyan" değil "üst yarı" hedefidir; peer önceliği: birinci taraf peer verisi (App Store Connect peer benchmark'ları), sonra RevenueCat ve B2B anket medyanları, ikincil derlemeler yalnız bağlam. Doğrulanmamış eşik izlenir ama karar kuralı yapılmaz. | [aud §5]; Bölüm 0.5 |
| O8 | Portföy kararı ve sunset insandadır. Sunset'te her geri dönüşsüz adımdan hemen önce `UYARI (geri dönüşsüz): <işlem>` ve onay paketi (G1 duyuru, G2 kaldırma ve iade). | İnsan kapıları (Bölüm 0.4); RT 12 |
| O9 | Öğrenme: tekrar eden bir hatanın kök nedeni bulunduğunda ders adayı `slot:lesson_capture` ile yazılır; terfi G3 (kural terfisi insan onayıyla). | Öğrenme kuralı (G3) |
| O10 | Kullanıcı verisi içeren export'lar `F9/raw/` dışına kopyalanmaz; bulut araca çıkarsa `UYARI (dış veri)`. Ücretli veri `tooling` kovasından, önce `budget.py`. | Bölüm 4.8 |

**Dal özeti**

| Öğe | C | B | T |
|---|---|---|---|
| Kuzey metriği | Trial → ödeme, D30, RPD | NRR, GRR, CAC payback | Haftalık aktif bağlantı, action başı marj |
| Pazartesi tablosu | v1 8 metrik + retention + RPD | Visitor→signup, aktivasyon, PQL, 6 ay free-to-paid, NRR, GRR, CAC payback, burn multiple | Kurulum, aktif bağlantı, kullanıcı başı çağrı, hata oranı, harici checkout |
| Tipik deney | Paywall, onboarding, hook, ASO (PPO/CSL) | Trial türü, onboarding, fiyat sayfası | Tool açıklaması, örnek prompt, OAuth akışı |
| Sunset özeli | İade, mağazadan kaldırma, veri silme | Sözleşme, veri taşınabilirliği (EU Data Act) | Dizinden kaldırma, bağlantı kapatma, deprecation notu |

### 15.1 Pazartesi tablosu

**v1 §12.2 Pazartesi tablosu: 8 metrik, sabit sıra (C, aynen)**

| Sıra | Metrik | Kaynak | Haftalık karşılaştırma |
| --- | --- | --- | --- |
| 1 | Impressions | TikTok / IG |  |
| 2 | Reach | TikTok / IG |  |
| 3 | Clicks (veya marka araması) | App Store Connect arama kaynağı |  |
| 4 | Installs | App Store Connect / Play Console |  |
| 5 | Registrations (onboarding_complete) | Firebase / PostHog |  |
| 6 | Trials | RevenueCat |  |
| 7 | Purchases | RevenueCat |  |
| 8 | Revenue | RevenueCat |  |

Bu tablo bir Google Sheet veya PostHog dashboard'unda haftalık sütunlarla tutulur; yanına Day 1 / Day 7 / Day 30 retention ve RPD eklenir.

v2 notu: tablonun kaynak dosyası `F9/pazartesi-{date}.md`'dir (şablon `templates/pazartesi-C.md`); Google Sheet ya da dashboard görünüm katmanıdır. Her satır kaynak dosya yolu ve okuma tarihi taşır. C mobilde sağlık satırları eklenir: user-perceived crash (kötü davranış eşiği %1,09) ve ANR (%0,47), 28 günlük pencere ([Android vitals](https://developer.android.com/topic/performance/vitals), doğrulandı); iOS için App Store Connect crash peer benchmark'ı ([Apple](https://developer.apple.com/app-store-connect/analytics), doğrulandı).

**Dal B tablosu**

| Sıra | Metrik | Tanım | Kaynak (v2.0 manuel export) |
|---|---|---|---|
| 1 | Visitor → signup | Ziyaretçi başına kayıt | GA4 ya da PostHog |
| 2 | Aktivasyon | Kayıtlardan `activated` event'ine ulaşan pay | PostHog ya da Amplitude |
| 3 | PQL | `pql` event'i sayısı ve PQL → ödeme | PostHog + CRM |
| 4 | 6 ay free-to-paid | 6 ay içinde ödeyen kohort payı | Stripe + ürün analitiği |
| 5 | NRR | Aylık, yıllıklaştırma yöntemi yazılı | Stripe ya da fatura |
| 6 | GRR | Aylık | Stripe ya da fatura |
| 7 | CAC payback | CAC / yeni müşteri başı aylık brüt kâr | Kanal harcaması + CRM + Stripe |
| 8 | Burn multiple | Net yakım / net yeni ARR (çeyreklik) | Muhasebe + Stripe |

`motion: self-serve` ise PQL satırı yalnız sayımdır (AE yok). Pipeline (aşama başına fırsat ve değer) `motion` plg+sales ya da sales-led ise ek bloktur.

**Dal T tablosu**

| Sıra | Metrik | Tanım | Kaynak |
|---|---|---|---|
| 1 | Kurulum | Kanal başına yeni kurulum / bağlantı | Claude plugin Usage sekmesi (kurulum, sürüm, çalıştırma, hata oranı), connector sağlık ve kullanım metrikleri ([Claude docs](https://claude.com/docs/plugins/submit), doğrulandı), diğer dizin konsolları |
| 2 | Haftalık aktif bağlantı | Haftada en az 1 başarılı `tool_call` yapan bağlantı | Sunucu logu ya da Langfuse |
| 3 | Kullanıcı başı çağrı | Aktif bağlantı başına `tool_call` | LLM iz aracı (ör. Langfuse) |
| 4 | Tool hata oranı | `tool_error` / `tool_call` | Langfuse, sunucu logu |
| 5 | Harici checkout | Plan sayfası ziyareti → ödeme | Stripe |
| 6 | Action başı marj | Action başı gelir - action başı LLM ve altyapı maliyeti | Stripe meter + Langfuse |

**Ortak marka ve itibar satırları**

| Satır | Sıklık | Yöntem | Kaynak ve etiket |
|---|---|---|---|
| GSC branded tıklama | Haftalık | Search Console branded queries filtresi; branded ve non-branded tıklama payı | [Google Help](https://support.google.com/webmasters/answer/17011259?hl=en) (düzeltildi: filtre verisi Mart 2025'ten başlar, en fazla 16 ay; sub-property ve düşük gösterimli sitelerde yok) |
| Mağaza markalı arama (C) | Haftalık | App Store Connect arama kaynağı + Apple Ads marka keyword raporu | v1 §12.2 |
| Yorum | Haftalık | 1-2 yıldız payı, etiket dağılımı, yanıt oranı; Apple AI yorum özeti tonu (ABD + 8 storefront, İngilizce) | [Apple](https://developer.apple.com/app-store/ratings-and-reviews/) (doğrulandı); yöntem 7.4 |
| Review siteleri (B) | Aylık | G2/Capterra profil puanı ve yorum sayısı | G2/Capterra yorum yönetimi araştırılmadı (doğrulanmadı) |
| GitHub (T) | Haftalık | Açık issue, yanıt süresi, yıldız | (sentez) |
| AI share of voice | Aylık | Kategori için sabit 20 prompt'luk set, 4 asistanda ayda bir: "anıldı mı, kaçıncı, hangi kaynakla" tablosu; SOV = kendi marka anılması / (kendi + ilk 3 rakip) anılması | Yöntem [Ahrefs Brand Radar metodolojisi](https://ahrefs.com/blog/brand-radar-methodology/) üzerine kurulu (sentez); SOV formülü (doğrulanmadı, sentez, eşik yok); ücretli SOV araç fiyatları (doğrulanmadı); YouTube anılmasının AI görünürlüğüyle korelasyonu (doğrulanmadı, düşük) |

AI SOV ölçümü asistan arayüzlerinde elle ya da API ile koşar; gözetimsiz koşuda koşmaz (O3). API ile koşarsa maliyet `tooling` kovasındandır.

**Dal H:** tablo iki bloklu tutulur: bireysel huni C tablosuyla (mobilse), organizasyon hunisi B tablosuyla.

### 15.2 Tek funnel düşüşü kuralı

**v1 §12.3 Tek funnel düşüşünü düzelt (C, aynen)**

| Düşüş | Olası neden | Düzelt |
| --- | --- | --- |
| Impressions 10.000 → Reach 2.000 (%80) | Hook zayıf, feature-heavy içerik | Hook testi (Bölüm 9.3) |
| Reach → Clicks / marka araması düşük | CTA zayıf, aha ekranı yok | SEARCH CTA + aha görseli |
| Installs 500 → Registrations 100 (%80) | Onboarding uzun, kelime kaygısı | 3 adım, reframe (Bölüm 6) |
| Registrations → first_meaningful_action %70 altı | Time-to-value 60 saniyeyi aşıyor | Aha ekranını öne al; paid durur |
| Trials 50 → Purchases 5 (%90) | Paywall, fiyat, trial süresi | Hard/soft A/B, 7x7, trial uzat |
| Day 1 %30 altı | Retention mekaniği yok | Streak, karakter, push (Bölüm 7) |

Kural: Haftada tek düşüş; her şeyi aynı anda düzeltme.

v2 notu: v1 bölüm atıfları v2'de şöyledir: Bölüm 9.3 → 12.6 (hook bankası), Bölüm 6 → 10.3-10.5, Bölüm 7 → 10.9.

**Yorum madenciliği bağlantısı (%30 kuralı, sentez).** Haftalık yorum ve destek etiketlemesinde tek bir etiket 1-2 yıldızlı yorumların (ya da destek biletlerinin) %30'undan fazlasını açıklıyorsa, o hafta seçilecek tek düşüş o etiketin bağlı olduğu adımdır ([aud §4], yöntem sentez). Teknik etiketler Android vitals ve Xcode Organizer ile çapraz kontrol edilir.

**Dal B düşüş tablosu (sentez)**

| Düşüş | Olası neden | Düzelt |
|---|---|---|
| Visitor → signup düşük | Sayfa ICP'ye konuşmuyor, AI cevaplarında görünmüyor | Karşılaştırma, alternatif, fiyat sayfaları ve GEO (12.2) |
| Signup → aktivasyon B2B/SaaS medyanının (%30) altında | İlk çıktı 5 dakikayı aşıyor, entegrasyon kurulumu zor | Onboarding ve TTV (10.3, 10.4). Medyan: [Lenny](https://www.lennysnewsletter.com/p/what-is-a-good-activation-rate) (düzeltildi: B2B/SaaS ortalama %36, medyan %30) |
| Aktivasyon → PQL düşük | Ekip daveti yok, değer tek kişide kalıyor | Workspace daveti (14.3), PQL tanımı (14.5) |
| Kartsız trial free-to-paid %4 altı | Aktivasyon e-postası ve insan dokunuşu yok | Trial dizisi (14.4), PQL'e AE. Eşik: iyi bant %4-6'nın altı ([ChartMogul](https://chartmogul.com/reports/saas-conversion-report/), doğrulandı) |
| GRR %80 altı | Ürün ya da ICP uyumsuz | Fiyatla çözülmez; F1-B/F2 yeniden giriş adayı |
| NRR %100 altı (GRR iyi) | Genişleme motoru yok | Sağlık skoru ve expansion playbook (14.8), credit/usage katmanı (16.5) |

**Dal T düşüş tablosu (sentez)**

| Düşüş | Olası neden | Düzelt |
|---|---|---|
| Kurulum → ilk başarılı `tool_call` düşük | OAuth akışı, tool açıklaması belirsiz | 10.3 bağlantı akışı; tool açıklaması ve örnek prompt (12.3) |
| Tool hata oranı artışı | Şema, zaman aşımı, host farkı | Teknik düzeltme; MCP Apps host farkları test matrisi (11.4) |
| Haftalık aktif bağlantı düşüşü | İş akışına gömülmedi | Çoklu yüzeyden çağrılma, iş akışı tetikleri (10.9) |
| Harici checkout düşük | Plan sayfası ve limit iletişimi zayıf | Kendi kanalımızda plan bilgisi (dizinde upgrade tanıtımı yasak, 18.7) |

### 15.3 Benchmark hedefleri (dal başına)

Tam benchmark tabloları Ek G'dedir; bu alt bölüm F9'un kullandığı hedefleri ve kanıt etiketlerini tutar.

**Dal C: v1 §12.4 Benchmark hedefleri (ilk 90 gün, aynen)**

| Metrik | Hedef | Kaynak |
| --- | --- | --- |
| first_action rate | %70+ | Kaynak doküman |
| Day 1 / 7 / 30 retention | %30 / %15 / %5 | Kaynak doküman |
| İndirme → ödeme D35 | Soft: %2; hard: %8-10 | RevenueCat medyanları |
| Trial → ödeme | %30 (Batı Avrupa medyanı %29,7) | RevenueCat |
| RPD D60 | Soft: 0,34 USD; hard: 1-3 USD | RevenueCat |
| CPI | < RPD |  |
| Organik kaydetme oranı | %5+ | Kaynak doküman |
| LTV / CAC | > 3 | Standart |
| Launch'tan 12 ay sonra MRR | 2.574 USD üstü = üst %10 | RevenueCat |

**Dal C: v1 §7.6 Retention kontrol tablosu (aynen)**

| Metrik | Hedef | Kaynak |
| --- | --- | --- |
| first_action rate | %70+ | Firebase / PostHog |
| Day 1 retention | %30+ | Firebase |
| Day 7 retention | %15+ | Firebase |
| Day 30 retention | %5+ | Firebase |
| Streak freeze kullanımı | Ölç, artıyorsa mekanik çalışıyor | PostHog |
| Paylaşım ekranı gönderimi / aktif kullanıcı | %5+ | PostHog |

Hedefler kaynak dokümandan; kategoriye göre değişir, kendi kohort verinle 4. haftada güncelle.

**Dal C: v2 etiketleri ve peer sütunu**

| Metrik | Etiket | Peer ve not |
|---|---|---|
| D1 / D7 / D30 (%30 / %15 / %5) | Üst yarı hedefi, medyan değil | Sektörler arası derleme D1 %25-26, D7 %11-13, D30 %5-7 ([Phiture](https://phiture.com/mobilegrowthstack/managing-retention-rate-benchmarks-and-expectations/), düşük, ikincil); kategori farkı 3-4 kat; karar için App Store Connect retention peer benchmark'ı kullanılır |
| İndirme → ödeme, RPD | RevenueCat medyanı | Yanına App Store Connect peer benchmark'ları: download-to-paid ve proceeds per download ([Apple](https://developer.apple.com/app-store-connect/analytics), doğrulandı; haftalık aralıkla gösterim, differential privacy) |
| first_action %70+ | v1 kaynak dokümanı, bağımsız benchmark yok | K5'te yönlendirici; F9'da trend metriği |
| LTV / CAC > 3 | Gerçek değer yalnız 12 aylık veriyle | İlk 12 ay K8 vekilleri (CPI < RPD, D60 RPD > CPI) kullanılır; K9P ilk 12 ayda bu satırı `NOT_ASSESSED` yazar |
| 12 ay MRR | RevenueCat | Medyan ~72 USD/ay, üst çeyrek 429 USD üstü (v1 §2.2); 15.7 bakım kuralının referansı |

**Dal B hedefleri**

| Metrik | Hedef | Veri | Kaynak ve etiket |
|---|---|---|---|
| Aktivasyon | %35+ (AI araç %50+) | B2B/SaaS ortalama %36, medyan %30; tüm ürünlerde ortalama %34, medyan %25. Userpilot: ortalama %37,5, AI/ML %54,8 | [Lenny](https://www.lennysnewsletter.com/p/what-is-a-good-activation-rate) (düzeltildi); [Userpilot](https://userpilot.com/saas-product-metrics/) (doğrulanmadı, orta güven, vendor); hedef b2b kuralı (sentez) |
| Time-to-value | İlk oturumda 5 dakikada ilk çıktı | Üst çeyrek ilk değeri 5 dakikanın altında; ortalama ~1,5 gün | Userpilot (doğrulanmadı, orta güven) |
| 6 ay free-to-paid | Medyan %8 referans | Kartsız trial iyi %4-6, çok iyi %10-15; kartlı iyi %25-35, ortalama ~%30; freemium iyi %3-5; reverse trial farkı istatistiksel olarak anlamsız | [ChartMogul](https://chartmogul.com/reports/saas-conversion-report/) (doğrulandı; katılımcı tahmini) |
| NRR | ≥ %100 | Medyan %102, üst çeyrek %108 (CY2025) | [Aleph x Benchmarkit](https://www.getaleph.com/answers/gross-revenue-retention-saas-2026) (doğrulandı: medyan; üst çeyrek doğrulanmadı) |
| GRR | ≥ %80 | Medyan %84, üst çeyrek %91, alt çeyrek %76; sales-led %88, hybrid %80, PLG %79 (GRR n=226) | Aleph x Benchmarkit (doğrulandı) |
| CAC payback | İzlenir, eşik yok | Medyan 16 ay, üst çeyrek ≤ 6 ay iddiası | (doğrulanmadı, birincil raporda görülemedi) |
| Burn multiple | İzlenir, eşik yok | < 1 çok iyi, 1-1,5 iyi, > 2 alarm sezgisi; özel SaaS medyanı ~1,8x | (doğrulanmadı, ikincil özet); "2 çeyrek üst üste > 2 ise dondur" kuralı karar kuralı yapılmaz |
| AI-native retention | Fiyat bandına göre okunur | > 250 USD/ay GRR %70, NRR %85; 50-249 USD %45 / %61; < 50 USD %23 / %32; medyan GRR %40, NRR %48 | [ChartMogul AI churn wave](https://chartmogul.com/reports/saas-retention-the-ai-churn-wave/) (doğrulandı; kova başına ~50 şirket, yönsel) |
| Büyüme | Segment başına | AI-native vs SaaS medyan büyüme: < 1M ARR %100 vs %75; 1-5M %110 vs %40; 5-20M %90 vs %30 | [High Alpha + Growth Unhinged](https://www.growthunhinged.com/p/2025-saas-benchmarks-report) (doğrulandı) |

Tüm B verileri ağırlıkla ABD örneklemlidir; TR/AB yerel benchmark yoktur (açık soru, kalibre edilecek).

**Dal T hedefleri.** Tool/agent-native ürünler için yayınlanmış dönüşüm ya da retention benchmark'ı yoktur; ilk üründe kendi ölçümümüzle taban oluşturulur (b2b açık soru 7). İlk 4 hafta taban haftasıdır, hedefler 5. haftada yazılır (sentez). Sabit yönler: haftalık aktif bağlantı artışı, tool hata oranında düşüş (Verified incelemeye yükselme kullanım ve kaliteye bağlı; [Claude docs](https://claude.com/docs/connectors/verification), düzeltildi), action başı marj > 0 (K8), AI brüt marjı %50'nin altındaysa usage katmanı ([ICONIQ](https://www.iconiq.com/growth/reports/state-of-ai-2026), doğrulandı: AI ürün brüt marjı 2025 %45, 2026 projeksiyon %53).

### 15.4 Deney döngüsü

**v1 §5.4 Günlük öğrenme döngüsü (aynen)**

| Zaman | İş | Araç |
| --- | --- | --- |
| Sabah | 1 hipotez ("ilk ekranda video daha iyi tutar") | PostHog flag |
| Öğle | 1 varyasyon canlıya | Remote Config / Superwall |
| Akşam | Karar: tut, at, büyüt | PostHog deney paneli |

Haftada 1 test eden değil, günde 1 test eden kazanır; 2026'da öğrenme hızı tek sürdürülebilir avantaj.

**v2 kuralları**

| Kural | Açıklama | Kaynak ve etiket |
|---|---|---|
| Rol ayrımı | Hipotez, tasarım, örneklem hesabı ve analiz agent; "canlıya" ve "akşam kararı" insan. Agent flag açmaz, Superwall kampanyasını değiştirmez | [Amplitude](https://amplitude.com/press/amplitude-introduces-agentic-ai-analytics-for-the-next-era-of-product-experiences) (doğrulandı, duyuru); Superwall MCP yazma yetkisi kısıtlanamıyor ([Superwall](https://superwall.com/docs/dashboard/guides/superwall-mcp.md), doğrulanmadı, orta güven) |
| Örneklem önce | Her deneyde minimum örneklem ve pencere deney açılmadan yazılır; örneklemsiz deney "karar_bekliyor" durumuna geçemez | `slot:experiment_design` |
| Durum dosyası JSON | Backlog `experiments.json`; agent öğe ekleyebilir (yeni hipotez) ama silemez, metni değiştiremez; yalnız `durum`, `kanit`, `analiz` yazar; `karar` ve `karar_veren` yalnız insan onayından sonra | [Anthropic Engineering](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) (doğrulandı; JSON modelin daha az bozduğu format) |
| Tek düşüşe bağlılık | Haftanın deneyleri 15.2'de seçilen düşüşe bağlanır; bağlı olmayan deney backlog'da bekler | v1 §12.3 |
| Fiyat testi | Bölüm 8.4 hipotezinin testi burada; her canlı fiyat değişikliği `always_ask`. B'de reverse trial varsayılan yapılmaz, freemium tabanı varken A/B | Bölüm 16; [ChartMogul](https://chartmogul.com/reports/saas-conversion-report/) (doğrulandı) |
| Mağaza deneyleri (C) | Apple PPO: aynı anda 1 test, en çok 3 treatment, en çok 90 gün; Play store listing experiments | [Apple PPO](https://developer.apple.com/app-store/product-page-optimization/) (doğrulandı); `store-listing-experiment` |
| Rollout | Kazanan staged rollout ile; yeni arayüzde opt-in beta (10.10) | [aud §9] |

`experiments.json` öğe şeması (Ek B'nin parçası):

```json
{
  "id": "EXP-{date}-01",
  "hipotez": "İlk ekranda video, statik görsele göre onboarding_complete oranını artırır",
  "bagli_dusus": "Installs → Registrations",
  "metrik": "onboarding_complete / app_installed",
  "min_orneklem": 1200,
  "pencere": "14 gün",
  "varyantlar": ["kontrol", "video"],
  "durum": "taslak",
  "kanit": null,
  "analiz": null,
  "karar": null,
  "karar_veren": null,
  "karar_tarihi": null
}
```

`durum` değerleri: `taslak | onaylandi | calisiyor | analiz | karar_bekliyor | kapandi`. `karar` değerleri: `rollout | kill | uzat`. Ölçüm düzeltme işleri (O4) aynı dosyada `tur: olcum` alanıyla tutulur. Örnekteki örneklem sayısı yalnız biçim örneğidir.

Metrikle deney döngüsü için varsayılan yöntem z2o-os `orkestrasyon/metric-experiment-loop`'tur (`slot:metric_loop`); bağlanamazsa döngü `slot:experiment_design` ve `experiment-program` ile elle yürür.

### 15.5 Haftalık veri toplama sıklığı ve yeri

**Akış (v2.0)**

| Adım | Ne | Kim | Nerede |
|---|---|---|---|
| 1 | Export'lar | İnsan, Pazartesi sabahı | `F9/raw/{date}/` + `MANIFEST.md` (şablon 7.1 adlandırmasıyla aynı) |
| 2 | MANIFEST kontrolü | Agent (specialist) | Dosya listesi, tarih aralığı, başlık satırı, sha256 |
| 3 | Bağlantı modunda API toplama | Pazartesi elle tetiklenen workflow (yalnız Bölüm 17 kurulumu ve G4 sonrası) | Aynı klasör; ASC hariç |
| 4 | Tutarlılık hesabı | Agent | Örtüşen çiftler, %10 kuralı (O4) |
| 5 | Tablo, tek düşüş, deney önerisi | Agent (lead) | `F9/pazartesi-{date}.md`, `experiments.json` |
| 6 | K9 paketi ve karar | Agent hazırlar, insan karar verir | `gates/K9-{date}.md` |

Yerel ve kuralına uygun işler gözetimsiz (zamanlanmış) koşuya verilebilir: tablo iskeleti yerel dosyalardan, kapı paketi yaşlanma kontrolü, aylık `slot:aso_audit` (yalnız iTunes Search API ve App Store).

**Kaynak başına sıklık kısıtı**

| Kaynak | Kısıt | v2.0 yolu | Bağlantı modunda (Bölüm 17) | Kaynak ve etiket |
|---|---|---|---|---|
| App Store Connect | Analytics Reports `ONGOING` isteği uzun süre çekilmezse `stoppedDueToInactivity` olur; ilk rapor 1-2 günde | Manuel export (Sales and Trends, abonelik raporları, Analytics); mağaza API anahtarları agent tarafından okunmaz | Yok (17.4) | [Apple](https://developer.apple.com/documentation/appstoreconnectapi/downloading-analytics-reports.md) (doğrulandı) |
| Google Play yorumları | API yalnız son bir hafta içinde yazılan ya da düzenlenen yorumları döndürür; yalnız production; yanıt en fazla 350 karakter | Console'dan haftalık yorum export'u; Console export'unun tarih kapsamı ilk koşuda kontrol edilir | Haftalık en az bir kez çekim, yerelde arşiv | [Google](https://developers.google.com/android-publisher/reply-to-reviews) (doğrulandı); Console export kapsamı (doğrulanmadı) |
| Google Play vitals | Reporting API varsayılan kota 10 QPS; 28 günlük pencere | Console export | Service account, "View app information" | [Play Reporting](https://developers.google.com/play/developer/reporting/limits) (doğrulandı) |
| RevenueCat | Charts & Metrics 25 istek/dk, API key başına (app-level) ya da developer başına | Charts CSV export | MCP + read-only v2 key | [RevenueCat](https://www.revenuecat.com/docs/api-v2.md) (düzeltildi: proje başına değil) |
| PostHog | Limitler takım geneli: analytics 240/dk ve 1.200/saat, query 2.400/saat | Insight export | MCP + `x-posthog-read-only: true` | [PostHog](https://posthog.com/docs/api.md) (doğrulandı) |
| GA4 | Standart mülk 200.000 core token/gün, 40.000/saat | Rapor export | Resmi MCP, `analytics.readonly` | [GA4 quotas](https://developers.google.com/analytics/devguides/reporting/data/v1/quotas) (doğrulandı) |
| Meta, TikTok Ads | Resmi MCP'ler yazmayı da açar; TikTok REST raporunda ~11 saat gecikme | Ads Manager export | Okuma kapsamlı token ya da Composio insights (`UYARI (dış veri)`) | [dat §5] (TikTok doğrulandı; Meta salt-okuma katmanı doğrulanmadı) |
| Google Ads | Resmi MCP doğuştan salt-okuma; developer token 9 Eylül 2026'da emekliye ayrıldı | Export | Resmi MCP | [Google Ads MCP](https://developers.google.com/google-ads/api/docs/developer-toolkit/mcp-server) (doğrulandı) |
| Apple Ads | Platform API rate limit header'ları; v5 kapanış tarihi | Export | Platform API, read-only rol | [Apple](https://developer.apple.com/documentation/apple-ads-platform-api/rate-limits.md) (doğrulandı); v5 kapanışı 26 Ocak 2027 ([PPC Land](https://ppc.land/apple-ads-platform-api-debuts-as-old-api-faces-2027-shutdown/), doğrulandı, tek ikincil kaynak) |
| GSC | Branded filtre 16 ay geçmiş | Export | Bölüm 17 | Google Help (düzeltildi) |
| Claude plugin Usage, connector metrikleri | Konsol ekranı | Elle not ya da export | Yok | [Claude docs](https://claude.com/docs/plugins/submit) (doğrulandı) |
| Langfuse | Yerel kurulum | Yerel export | Yerel | Envanter §1.14 |

**Tutarlılık çiftleri (O4)**

| Çift | Dal |
|---|---|
| ASC trial başlatma ↔ RevenueCat trials | C |
| ASC proceeds ↔ RevenueCat revenue (aynı vergi ve komisyon tabanında) | C |
| Installs (ASC/Play) ↔ `app_installed` event'i | C |
| Stripe yeni abonelik ↔ ürün analitiği ödeme event'i | B, T |
| Signup (veritabanı) ↔ signup event'i | B |
| Stripe meter event ↔ Langfuse `tool_call` sayısı | T |

Hesap: `|a - b| / max(a, b)`, aynı pencere, aynı saat dilimi (ASC PT, diğerleri UTC: hizalama satırı yazılır).

### 15.6 Araç kurulumu

**v1 §12.5 Araç kurulumu (aynen)**

| İş | Araç | Neden |
| --- | --- | --- |
| Event ve kohort | Firebase (GA4) + PostHog | Ücretsiz; PostHog'da flag ve deney aynı yerde |
| Abonelik gerçeği | RevenueCat | Trial, yenileme, iade tek kaynak |
| Paywall A/B | RevenueCat Paywalls veya Superwall | Kod deploy'u olmadan test |
| Reklam event'i | Meta SDK (AEM + SKAdNetwork), TikTok SDK | Learning phase için 50 event |
| Haftalık tablo | Google Sheet | 8 metrik, Pazartesi 09:00 |
| Hook testi | Google Sheet | İçerik aynı, başlık farklı, izlenme |

**v2 ekleri**

| İş | Araç | Dal | Not |
|---|---|---|---|
| Teknik sağlık | Android vitals (Play Console), Xcode Organizer, Crashlytics | C | Eşikler 7.3; mobil gözlemlenebilirlik skill'i envanter boşluğu 12 (skillset adayı) |
| Mağaza peer | App Store Connect Analytics (peer benchmark'ları) | C | Ücretsiz birinci taraf peer verisi |
| Branded arama | Google Search Console | C, B, T | 15.1 satırı |
| Gelir ve kullanım (B, T) | Stripe (abonelik, meter event) | B, T | Bölüm 11.7 |
| Ürün analitiği alternatifi | Amplitude (MCP'de yalnız "Use MCP (read)" izni) | B, T | [Amplitude](https://amplitude.com/docs/amplitude-ai/amplitude-mcp) (doğrulandı) |
| Tool kullanımı | Claude plugin Usage, connector metrikleri, Langfuse | T | 15.1 T tablosu |
| Haftalık tablo kaynağı | `F9/pazartesi-{date}.md` (Sheet görünüm katmanı) | Tümü | Kaynak dosya her zaman markdown |
| Birleşik KPI raporu | Mevcut yeteneklerle tam kapanmaz | Tümü | Envanter boşluğu 6, skillset adayı (`app-kpi-report`, durum: yok) |

Bağlantı mimarisi (resmi salt-okuma MCP, yerel `app-data` MCP, Composio, ELT) ve secret yönetimi Bölüm 17'dedir; kurulum gerçek kurguda G4 ile yapılır.

### 15.7 Aylık portföy kararı (eski F10)

Her ayın ilk Pazartesisi, haftalık K9'dan sonra aylık katman koşar. Girdi: K8 ölçütlerinin aylık skor serisi, Pazartesi tablolarının 4-5 haftalık özeti, deney sonuçları, bütçe kovalarının gerçekleşeni, Mod B'de yeniden skorlanmış teşhis puan kartı, agent ekibinin kendi metrikleri (Bölüm 4.7: faz süresi, kapıda geri dönüş, kapı başına insan süresi, token ve maliyet).

**K9P kuralları**

| Kural | Açıklama |
|---|---|
| Skor serisi | K8 ölçütleri (dal başına) her ay aynı `olcum` tanımıyla yeniden ölçülür ve `F9/portfoy-karari-{date}.md` içinde ay sütunlarıyla yazılır |
| Ölçek | Ardışık iki ay K8 ölçütleri PASS → "ölçek": `ad_spend` tavanı artırma önerisi (always_ask), yeni kanal ya da pazar (Bölüm 3 S9 pazar listesi) önerisi |
| Diğer kararlar | Aşağıdaki karar matrisiyle (Bölüm 7.7'nin aylık uygulaması) |
| Karar | İnsan; K9P paketi `gates/K9P-{date}.md`. Agent öneri sırasını ve kanıtını yazar |
| İlk 12 ay | Gerçek LTV/CAC satırı `NOT_ASSESSED`; 12. aydan itibaren LTV/CAC > 3 satırı eklenir (v1 §12.4) |

**Karar matrisi (aylık; [aud §8], sentez)**

| Durum | Karar | Sonrası |
|---|---|---|
| PMF sinyali yok (en iyi segmentte bile Ellis < %25), iki tam döngü (16 hafta) sonra retention eğrisi düzleşmedi, D60 RPD < CPI ve organik büyüme yok | Öldür ya da pivot | Pivot: yeni hipotez Mod A ile yeni `{artifact_root}/<yeni-slug>/` (F0, sonra F1-A Bölüm 6); eski app için 15.8 ya da bakım. Öldür: 15.8 |
| PMF sinyali var (7.7 dal tanımı; C'de segmentte Sean Ellis ≥ %40 ya da düzleşen retention eğrisi), teknik ya da mağaza boyutunda kırmızı | Kurtar (Mod B yeniden giriş) | 7.8 kuralıyla faz seçimi; 8 haftalık stabilite + ASO döngüsü |
| Gelir 12 ay medyanı civarında (v1 §2.2: ~72 USD/ay) ve trend düz | Bakım | Yeni yatırım yok; F9 yalnız sağlık ve yorum satırlarıyla; `ad_spend` sıfır |
| K8 ölçütleri iki ardışık ay PASS | Ölçek | F8 bütçe ve kanal genişletmesi; F9 devam |

Satırlar yukarıdan aşağıya okunur, ilk eşleşen karar yazılır (7.7 ile aynı kural ve aynı sıra: öldür/pivot, kurtar, bakım, ölçek); karar değerleri `olcek | kurtar | bakim | pivot | oldur`. Eşikler (16 hafta, düzleşmeyen D90, Ellis %25 ve %40) öneridir; yayınlanmış sayısal "öldür" eşiği yoktur, kaynaklar önceden yazılmış kriter önerir ([aud §8]; Ellis eşiği [First Round](https://review.firstround.com/how-superhuman-built-an-engine-to-find-product-market-fit), doğrulanmadı, orta güven, "biraz keyfi"). Eşikler ilk gerçek app kalibrasyonuyla belirlenir ve insan onayıyla kesinleşir. B için retention eğrisi yerine GRR ve NRR serisi, T için haftalık aktif bağlantı serisi kullanılır (sentez).

**Kill switch'ler (red-team).** K9P paketi takvimdeki kill switch'leri de raporlar: gün 30: ilk gerçek app F1-B manuel export ile geçti mi; gün 60 bir C ve bir T örneği ağaçtan tutarlı çıktı verdi mi, kapı ölçütlerinin %80'inde `olcum` dolu mu; gün 90 ilk gerçek app F0-F6'yı geçti mi, kapı başına insan süresi 30 dakikanın altında mı.

### 15.8 Sunset protokolü

"Öldür" ya da "pivot" kararının yürütülmesidir. Protokol bir kontrol listesidir; abonelik iadesi ve tüketici hukuku süreleri (otomatik yenileme bildirimi, AB cayma, TR mesafeli satış) Bölüm 18.6'ya bağlıdır ve birincil kaynakla araştırılmadan karar kuralı yapılmaz (doğrulanmadı, envanter boşluğu 9). Hukuki süreler her sunset'te `slot:legal_review` ve `slot:privacy_compliance` ile ayrıca kontrol edilir; bu bir hukuki görüş değildir.

| # | Adım | C | B | T | Kapı ve uyarı |
|---|---|---|---|---|---|
| S1 | Karar kaydı ve kapsam | K9P kararı, kapsam (tüm ürün ya da bir yüzey), tarih planı | Aynı + etkilenen sözleşmeler listesi | Aynı + etkilenen dizin ve host listesi | K9P onayı |
| S2 | Veri envanteri ve dışa aktarma imkanı | Kullanıcının verisini indirebileceği yol | Taşınabilir veri listesi, export/API; AB müşterisinde EU Data Act switching yükümlülükleri (en fazla 2 ay bildirim, 30 günlük geçiş, taşınabilir veri listesi) | Bağlantı başına veri ve log saklama durumu | Data Act maddeleri ([Latham & Watkins](https://www.lw.com/en/insights/2025/08/EU-Data-Act-Significant-New-Switching-Requirements-Due-to-Take-Effect-for-Data-Processing-Services), doğrulandı); mevcut sözleşmelere ve vendor kaynaklı kapanışa uygulanma biçimi (doğrulanmadı, hukuki teyit) |
| S3 | Kullanıcı duyurusu takvimi | In-app banner, e-posta, sürüm notu, mağaza açıklaması | Müşteriye yazılı bildirim, CS görüşmesi | Listing açıklaması, README, deprecation notu, e-posta | G1 (duyuru metni ve takvim) |
| S4 | Yeni satışın durdurulması | Paywall ve IAP ürünlerinin satıştan çekilmesi | Yeni sözleşme ve yenileme teklifi yok | Yeni plan satışı kapalı | `always_ask` (fiyat ve satış değişikliği) + G2 paketi |
| S5 | Abonelik yenilemesinin kapatılması ve iade | Mağaza aboneliğinde iade mağaza sürecine bağlı; fatura sorunlarında Apple Support yönlendirmesi | Sözleşme hükmüne göre orantılı iade | Son dönem usage faturası, kalan kredi | `UYARI (geri dönüşsüz)` + G2; hukuki çerçeve 18.6 (doğrulanmadı) |
| S6 | Veri silme | Export penceresi bittikten sonra KVKK/GDPR uyumlu silme; yerel dosyalar `trash` ile | Sözleşme ve DPA'ya göre silme ve silme teyidi | Sunucu verisi ve log silme | `UYARI (geri dönüşsüz)` + G2; silmeyi insan yapar |
| S7 | Mağazadan ve dizinlerden kaldırma | App Store ve Play'den kaldırma | Marketplace listelerinden kaldırma | Claude dizini, ChatGPT plugin dizini, MCP registry, IDE marketplace; MCP spec'in resmi deprecation politikasına uygun deprecation notu | `UYARI (geri dönüşsüz)` + G2; gönderimi insan yapar. MCP deprecation politikası ([MCP blog](https://blog.modelcontextprotocol.io/tags/protocol/), doğrulandı) |
| S8 | Alan adı ve hesaplar | Alan adı kapanış duyurusuna yönlendirilir ve elde tutulur (yeniden kayıt ve taklit riski, sentez); bundle ID ve package name kalıcıdır, yeniden kullanılmaz | Aynı; Trust Center sayfası kapanış notu | Claude dizininde slug kalıcıdır ([Claude docs](https://claude.com/docs/connectors/building/submission), doğrulandı) | Hesap kapatma `UYARI (geri dönüşsüz)` + onay paketi |
| S9 | Kapanış ve öğrenme | `state.status = stopped`, `F9/sunset-raporu-{date}.md`; ders adayı `slot:lesson_capture` (G3) | Aynı | Aynı | G3 |

Pivot kararında eski app için S1-S9 ya da bakım ayrı kayıttır; yeni hipotez için yeni `{artifact_root}/<yeni-slug>/` açılır ve Mod A ile F0'dan (Bölüm 5), ardından F1-A'dan (Bölüm 6) girer.

### 15.9 Dal C

- Tablo: v1 §12.2 8 metrik + D1/D7/D30 + RPD + sağlık satırları (crash, ANR) + mağaza markalı arama + yorum.
- Hedefler: v1 §12.4 ve §7.6, "üst yarı hedefi" etiketiyle; karar için App Store Connect peer benchmark'ı.
- Deney: paywall (hard/soft, 7x7), onboarding, hook, PPO/CSL; araçlar `slot:experiment_design`, `store-listing-experiment`, `slot:conversion_cro`.
- Veri: ASC her zaman manuel export; Play yorumları haftalık (7 günlük API penceresi).
- Sunset: mağaza aboneliği iadesi mağaza sürecine bağlıdır; hukuki çerçeve 18.6.

### 15.10 Dal B

- Tablo: B 8 satır + pipeline bloğu (`motion` plg+sales ya da sales-led).
- Hedefler: aktivasyon %35+, NRR ≥ %100, GRR ≥ %80; CAC payback ve burn multiple yalnız izlenir (doğrulanmadı).
- Deney: trial türü (kartlı/kartsız), onboarding, fiyat sayfası, PQL eşiği; reverse trial varsayılan değil.
- Portföy: retention eğrisi yerine GRR ve NRR serisi.
- Sunset: sözleşme, DPA, EU Data Act switching, Trust Center notu.
- Birincil yetenekler: `slot:unit_economics`, `slot:product_analytics`, `slot:b2b_sales`.

### 15.11 Dal T

- Tablo: T 6 satır + GitHub satırı.
- Hedefler: ilk 4 hafta taban, 5. haftada hedef; action başı marj > 0.
- Deney: tool açıklaması ve örnek prompt (prompt-SEO), OAuth akışı, hata mesajı → doküman bağı; `z2o-os:mcp-server-eval` ile gerçek görev başarı oranı (sunucu oturuma bağlı olmalı).
- Portföy: haftalık aktif bağlantı serisi ve marj.
- Sunset: dizinlerden kaldırma, bağlantı kapatma, deprecation notu, slug kalıcı.

### 15.12 Mod B notu

- Giriş: teşhiste puanı ≤ 1 olan boyut yoksa Mod B doğrudan F9'a "bakım/ölçek" olarak girer (7.8). Her yeniden girişte olduğu gibi F2 30 dakikalık hızlı konum kontrolü yapılır.
- `NOT_ASSESSED` kalan kapı ölçütleri F9 döngüsünde tamamlanır; Ek H bağımlılıkları zorunludur (K9 için K6 ölçüm hazırlığı PASS, K8 serisi için K5.event PASS).
- Teşhis puan kartı ayda bir aynı şablonla yeniden skorlanır; K9P bu serinin trendine bakar ve 7.7 matrisini aylık koşar.
- Relaunch sonrası 90 gün edinim ve retention ayrı kohortta izlenir; puan toparlanması büyüme kanıtı sayılmaz (14.12).
- Yorum madenciliği haftalık iştir: Play API penceresi 7 gündür; manuel modda Console export'u haftalık alınır.

### 15.13 Operasyon kartı

<!-- appbuilder:katalog-alintisi faz=F9 kaynak=.appbuilder/workflow-catalog.json sha256=0b5335bf9bfa -->

Bu kart `.appbuilder/workflow-catalog.yaml` kataloğundan üretilmiş alıntıdır; bağlayıcı metin katalog ve kapı dosyasıdır. Adım listesi çalışma anında `python3 "{plugin_root}/scripts/catalog.py" steps --faz F9 --json` ile alınır.

| Alan | Değer |
|---|---|
| Faz | F9, Ölçüm, öğrenme ve portföy kararı (haftalık döngü + aylık portföy) |
| Olgunluk | `taslak` |
| Director | `appb-growth-director` |
| Mod | A, B |
| Amaç | Haftalık ölçüm, tek düşüş ve deney kararıyla öğrenme döngüsünü çevir; ayda bir portföy kararı ver; gerekiyorsa sunset protokolünü kapılı yürüt |
| Ön koşul | {"ek_h": "K9 → K6.ortak.olcum PASS; K9P K8 serisi → K5.event PASS", "mod": {"A": {"kapi": "K8", "not": "netlestir'de F9 tek düşüş döngüsü K8 eksiğine odaklanır", "sonuc": ["gec", "netlestir"]}, "B": {"kapi": "K1B", "not": "reentry_phase F9 ise doğrudan; değilse yeniden giriş fazı sonrası", "sonuc": "gec"}}} |
| Kapı | [K9](../../project-template/.appbuilder/gates/K9.md), [K9P](../../project-template/.appbuilder/gates/K9P.md) |

| Alt workflow | Tür | Giriş kapısı | Adım | İş | Slot | Çıktı |
|---|---|---|---|---|---|---|
| F9-veri | hazirlik |  | F9.1 | Export kontrolü ve MANIFEST (manuel) ya da elle tetiklenen API toplama (bağlantı) | `data_profiling` | F9/raw/{week}/MANIFEST.md |
| F9-analiz | hazirlik |  | F9.2 | Yorum ve destek etiketlemesi (%30 kuralı adayı) | `store_reviews` | F9/yorum-haftalik-{week}.md |
| F9-analiz | hazirlik |  | F9.3 | Pazartesi tablosu (dal şablonu) ve tutarlılık hesabı | `kpi_report` | F9/pazartesi-{week}.md |
| F9-analiz | hazirlik |  | F9.4 | Tek funnel düşüşü seçimi ve deney önerisi | `experiment_design` | F9/deney-secimi-{week}.md |
| F9-analiz | hazirlik |  | F9.5 | Marka satırları: GSC branded, mağaza markalı arama; ayın ilk haftası AI SOV (20 prompt, 4 asistan) | `seo_geo` | F9/marka-olcum-{week}.md |
| F9-kapi | kapi |  | F9.6 | K9 kapı paketi | `gate_package` | gates/K9-{date}.md |
| F9-deney-yurutme | yurutme | K9 | F9.Y1 | İnsan flag ya da kampanya değişikliğini uygular (rollout, kill, yeni deney) | `human_step_record` |  |
| F9-deney-yurutme | yurutme | K9 | F9.7 | Deney durumu güncellemesi (insan kararından sonra) ve sonraki hafta iskeleti | `experiment_design` | F9/deney-kararlari-{week}.md |
| F9-aylik | hazirlik |  | F9.8 | Mod B teşhis puan kartının aylık yeniden skorlanması | `audit_360` | F9/puan-karti-{month}.md |
| F9-aylik | hazirlik |  | F9.9 | Aylık K8 skor serisi, karar matrisi önerisi, kill switch ve agent ekip metrikleri | `stress_test` | F9/portfoy-karari-{month}.md |
| F9-kapi-aylik | kapi |  | F9.10 | K9P kapı paketi | `gate_package` | gates/K9P-{date}.md |
| F9-sunset-hazirlik | hazirlik | K9P | F9.11 | Sunset planı ve onay paketleri (S1-S9) | `sunset_plan` | F9/sunset-plani.md, F9/sunset-duyuru-paketi.md |
| F9-sunset-duyuru | yurutme | K9P | F9.Y2 | İnsan sunset duyurusunu yayınlar (S3) | `human_step_record` |  |
| F9-sunset-yurutme | yurutme | K9P | F9.Y3 | S4 satış durdurma | `human_step_record` |  |
| F9-sunset-yurutme | yurutme | K9P | F9.Y4 | S5 yenileme kapatma ve iade | `human_step_record` |  |
| F9-sunset-yurutme | yurutme | K9P | F9.Y5 | S6 veri silme (KVKK/GDPR) | `human_step_record` |  |
| F9-sunset-yurutme | yurutme | K9P | F9.Y6 | S7 mağaza ve dizinlerden kaldırma | `human_step_record` |  |
| F9-sunset-yurutme | yurutme | K9P | F9.Y7 | S8 alan adı ve hesapların durumu | `human_step_record` |  |
| F9-kapanis | hazirlik |  | F9.12 | Kapanış raporu, state güncellemesi ve ders adayı | `lesson_capture` | F9/sunset-raporu-{date}.md |

<!-- /appbuilder:katalog-alintisi -->
