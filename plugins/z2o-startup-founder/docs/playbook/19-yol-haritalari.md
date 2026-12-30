## 19. Yol haritaları

Bu bölüm faz omurgasını (Bölüm 5-15) takvime yerleştirir. Dört plan vardır: C dalı 90 gün (v1 §13 aynen, K kapılarına eşli), B dalı 90 gün, T dalı 90 gün ve Mod B 8 haftalık kurtarma ve relaunch planı. Hibrit (H) üründe C ve B planları iki huni olarak paralel yürür; ortak fazlar (F0-F5) bir kez yapılır.

| Kural | Uygulama | Kanıt etiketi |
|---|---|---|
| Takvim kapıya bağlıdır, tarihe değil | Kapı `geç` olmadan sonraki faz açılmaz; `netleştir` aynı fazda kalır, `durdur` portföy kararına gider (bkz. Bölüm 4.1) | v1 §13 ilkesi |
| Omurga dışı kulvarlar `start_after` ile açılır | B'de tasarım ortağı (F1), satış hattı ve SOC 2 kararı (F2), entegrasyon başvuruları (F5 başı); T'de dizin başvuruları (F5 başı); paid edinim C'de K7, B ve T'de F6 sonrası | sentez (RT 8) |
| Hafta numarası göreli | "Hafta 0" F0'ın başladığı haftadır; gerçek başlangıç tarihi F0'da `state.json`'a yazılır | |
| Harcayan her satır bir kovaya bağlı | `tooling` (`budget.py`, global aylık tavana dahil), `legal_registration` (onay paketi), `ad_spend` (`always_ask`); kovalar Bölüm 4.8'de | |
| B, T ve Mod B planları sentezdir | İlk gerçek üründe kalibre edilir; eşikleri karar kuralı değil, başlangıç varsayımıdır | sentez |
| Kill switch'ler takvime alınır | Gün 30: ilk gerçek app F1-B'den manuel export'la geçti mi (geçmezse Mod B v2.1'e). Gün 60: bir C ve bir T örneği ağaçtan tutarlı çıktı verdi mi, kapı ölçütlerinin %80'inde `olcum` dolu mu. Gün 90: ilk gerçek app F0-F6'yı geçti mi, kapı başına insan süresi < 30 dk mı | red-team (RT 16) |

### 19.1 C dalı 90 gün (v1 §13 aynen)

v1 metni ve tabloları aşağıda değiştirilmeden yer alır. v1'deki gömülü diyagram yerine Mermaid Gantt çizildi; v2'nin eklediği fazlar (F0, F3, F6) ve K kapıları diyagramda ve tablonun altındaki eşleme tablosunda gösterilir.

v1 §13 giriş metni:

Sıra kesin: GTM ve ürün temeli (Ay 0-1) hazır olmadan organiğe (Ay 2), organikte tutan kreatif bulunmadan paid'e (Ay 3) geçilmez. Her fazın tek bir geçiş kapısı vardır; kapı geçilmeden sonraki faz açılmaz.

Her kapı bir ölçümdür: sendability testi, first\_action oranı, ilk 1.000 indirme ile RPD ve LTV/CAC; kapı geçilmezse bir önceki faza dönülür, sonraki fazdaki bütçe harcanmaz.

v2 notu (v1 metni değil): eksen tarihleri temsilidir (Hafta 0 = 4 Ocak 2027 pazartesi seçildi); kapı gecikirse sonraki bloklar kayar.

```mermaid
gantt
    title C dalı 90 gün (v1 §13 + v2 fazları ve K kapıları)
    dateFormat YYYY-MM-DD
    axisFormat %d.%m
    section Ay 0 Strateji (Hafta 0)
    F0 Giriş ve sınıflandırma            :c0, 2027-01-04, 1d
    K0                                   :milestone, k0, after c0, 0d
    F1-A His ve sendability              :c1, after c0, 3d
    K1A                                  :milestone, k1a, after c1, 0d
    F2 Hexagon ve değer önerisi          :c2, after c1, 2d
    K2                                   :milestone, k2, after c2, 0d
    F3 Marka ve isim kapısı (v2 eki)     :c3, 2027-01-08, 7d
    K3                                   :milestone, k3, after c3, 0d
    section Ay 1 Ürün temeli (Hafta 1-4)
    F4 PRD onboarding aha                :c4, 2027-01-11, 14d
    K4                                   :milestone, k4, after c4, 0d
    F5 Build event ve güvenlik           :c5, 2027-01-11, 28d
    K5                                   :milestone, k5, after c5, 0d
    section Ay 2 Organik (Hafta 5-8)
    F6 Lansman hazırlığı (v2 eki)        :c6, 2027-02-08, 7d
    K6                                   :milestone, k6, after c6, 0d
    F7 Organik ve ilk 1.000 indirme      :c7, after c6, 21d
    K7                                   :milestone, k7, after c7, 0d
    section Ay 3 Paid ve ölçek (Hafta 9-12)
    F8 Paid referral winback             :c8, 2027-03-08, 28d
    K8                                   :milestone, k8, after c8, 0d
    F9 Pazartesi döngüsü                 :c9, 2027-03-29, 7d
    K9                                   :milestone, k9, after c9, 0d
```

**Ay 0: Strateji (Hafta 0)** (v1 §13.1)

| İş | Çıktı | Kapı |
| --- | --- | --- |
| His ve mekanik seçimi (Bölüm 3.1, 3.4) | Tek cümle değer önerisi | Sendability testi 3/3 |
| GTM Hexagon | 6 soru yazılı | "Herkes" yok |
| Aha ekranı ve activation milestone tanımı | Ekran ve event adı | 60 saniye TTV hedefi |
| Stack ve mimari kararı (Bölüm 4) | On-device / bulut yönlendirme, backend, event şeması | Güvenlik denetim listesi hazır |
| İlk 10 beta (5 Reddit + 5 directory) | 10 geri bildirim |  |

**Ay 1: Ürün temeli (Hafta 1-4)** (v1 §13.2)

| Hafta | İş | Kapı |
| --- | --- | --- |
| 1 | 5 event + Meta SDK + revenue; Jakob 5 tab; 1 hook 1 etkileşim kuralı; 3 adımlı onboarding iskeleti; kişiselleştirilmiş başlık | Event'ler test panelinde görünüyor |
| 2 | Onboarding 15 kural + kelime reframe; aha ekranı onboarding sonunda; hard vs soft paywall A/B kurulumu; BEST VALUE + günlük framing + decoy | TestFlight'ta 5 kullanıcı 60 saniyede aha diyor |
| 3 | Duolingo 4 hile + sosyal baskı mekaniği + karakter; mid-flow rating; activation milestone'a göre onboarding | Streak ve push çalışıyor |
| 4 | İlk seans %70 testleri (günde 1); absurd simple testi; güvenlik ve regülasyon denetimi (RLS, secret, AI Act Madde 50, Apple 5.1.2, yaş derecelendirme) | first\_action %70+, denetim yeşil |

**Ay 2: Organik (Hafta 5-8)** (v1 §13.3)

| Hafta | İş | Kapı |
| --- | --- | --- |
| 5 | Hesap ısınma 2-3 gün; 50 hook bankası; tek format kararı; Where/How beachhead'e göre; her videoda aha ekranı | Hook bankası 50/50 |
| 6 | Günde 1-2 post (sabah slideshow, akşam founder); Hook + CTA yapısı; SEARCH ON APP STORE; AI agent pipeline (Volume, zamanlayıcı, Make) kurulumu, %70 AI + %30 ham | Haftada 6-10 post çıkıyor |
| 7 | Tutan 3 içeriği belirle; hook testi; hook değiştirerek tekrar at; paylaşım ekranı tasarımı; feature-heavy kontrolü | 1 içerik 50 bin+ izlenme veya kaydetme %5+ |
| 8 | Programmatic SEO 20 sayfa (üçlü keyword); duygusal kanca kopyası; doctor-not-accuser ve sharp pain testleri; 10 micro creator görüntüleme başı | İlk 1.000 indirme; RPD ölçüldü |

**Ay 3: Paid ve ölçek (Hafta 9-12)** (v1 §13.4)

| Hafta | İş | Kapı |
| --- | --- | --- |
| 9 | Tutan 3 videoyu 5 USD × 8 ad set ile teste al; 7x7 A/B; 50 event yoksa install / qualified install'a optimize et; revenue Meta'ya gidiyor | CPI < RPD olan en az 1 ad set |
| 10 | Kazanan 2 kreatifi kademeli büyüt; kaybedenleri kapat; sosyal kanıtlı paywall; Apple Ads marka keyword | Learning phase'den çıkış (50 event/hafta) |
| 11 | İki taraflı referral first\_action sonrası; sharp pain vs big promise testi; winback push | Referral payı ölçülüyor |
| 12 | 8 metrik Pazartesi tablosu; en büyük funnel düşüşü; LTV/CAC hesabı; beachhead genişletme kararı | LTV/CAC > 3 ise ölçek, değilse Bölüm 6-8'e dön |

**Geçiş kapıları özeti** (v1 §13.5)

| Faz | Kapı | Kapı geçilmezse |
| --- | --- | --- |
| Ay 0 → Ay 1 | Sendability 3/3, GTM Hexagon dolu | Fikri değiştir, mekaniği değil |
| Ay 1 → Ay 2 | first\_action %70+, güvenlik denetimi yeşil | Organik erteleme; Bölüm 6 |
| Ay 2 → Ay 3 | 1 tutan içerik, 1.000 indirme, RPD ölçüldü | Hook ve format testi; paid yok |
| Ay 3 → ölçek | CPI < RPD, 50 event/hafta, LTV/CAC > 3 | Paid durur; retention ve paywall |

**v1 → v2 kapı eşlemesi.** v1 tabloları yukarıda aynen kalır; v2'de kapının ölçüt seti aşağıdaki farklarla uygulanır. v1'in bölüm atıfları v2 numaralarına çevrildi (v1 Bölüm 6 → v2 Bölüm 10, v1 Bölüm 7 → 10.9 ve 14.4, v1 Bölüm 8 → 16).

| v1 kapısı (§13.5) | v2 faz ve kapı | v2'deki fark | Gerekçe |
|---|---|---|---|
| (yok) | F0 → K0 | Yalıtılmış kapsam ve oyun çıkış soruları, sınıflandırma, tutarlılık kontrolü, üç bütçe kovasının tavanı | v2 eki (Bölüm 5) |
| Ay 0 → Ay 1: sendability 3/3 | F1-A → K1A | Sendability 3/3 ve konsantrasyon testi; kill kriterleri önceden yazılı | v1 §3.3 korunur |
| Ay 0 → Ay 1: GTM Hexagon dolu, "herkes" yok | F2 → K2 | Hexagon 6/6; persona özgüllüğü ayrı bağlamda (`slot:independent_review`, appb-gate-reviewer) değerlendirilir; ürün anayasası onaylı | Agent kendi çıtasını yazamaz (RT 11) |
| (yok) | F3 → K3 | İsim kapısı 5/5, ses kartı `brand.entity` kural paketine uygun, bundle ID nötr | v2 eki (Bölüm 9) |
| Ay 1 → Ay 2: TestFlight'ta 5 kullanıcı 60 sn'de aha (Hafta 2 kapısı) | F4 → K4 | Aynen; ek olarak PRD kabul ölçütleri EARS ve WCAG 2.2 AA test matrisi | v1 §13.2 Hafta 2 |
| Ay 1 → Ay 2: first\_action %70+, güvenlik denetimi yeşil | F5 → K5 | Kapı ölçütü: aktivasyon event'i test panelinde uçtan uca görülüyor; güvenlik taraması ve yeni bağımlılık kapısı yeşil. %70 hedefi yalnız TestFlight kohortu ≥ 20 kişiyse ölçülür ve yönlendiricidir, kapı ölçütü değildir | Faz anında küçük kohortta oran ölçülemez (RT 10) |
| (yok) | F6 → K6 | Uyum checklist'i kanıtlı yeşil, metadata limit kontrolü, yerelleştirme, destek kanalı, mağaza gönderimi G1 paketiyle (gönderimi insan yapar) | v2 eki (Bölüm 12) |
| Ay 2 → Ay 3: 1 tutan içerik, 1.000 indirme, RPD ölçüldü | F7 → K7 | Aynen | v1 §13.5 |
| Ay 3 → ölçek: CPI < RPD, 50 event/hafta | F8 → K8 | CPI < RPD ve 50 event/hafta aynen; ön koşul K5.event PASS (Ek H) | Meta 50 conversion/hafta doğrulandı (v1 §15.1) |
| Ay 3 → ölçek: LTV/CAC > 3 | F8 → K8, F9 → K9P | K8'de "D60 RPD > CPI ve tahmini LTV yöntemi yazılı"; gerçek LTV/CAC > 3 yalnız 12 ay verisiyle F9'da aylık portföy kapısında (K9P) aranır | 90. günde gerçek LTV yoktur (RT 10) |
| Hafta 12: 8 metrik Pazartesi tablosu | F9 → K9 | Tablo dolu, kaynaklar arası fark ≤ %10, tek düşüş seçildi, deney kararı insan onaylı | Bölüm 15 |

**C dalında v2'nin yürütme kuralları (v1 satırlarına eklenir, onları değiştirmez):**

| v1 satırı | v2 kuralı | Bölüm |
|---|---|---|
| Ay 0 "İlk 10 beta (5 Reddit + 5 directory)" | Reddit ve dizin gönderilerini insan yapar; agent taslak hazırlar, Reddit'e otomatik post atmaz | 13.2 |
| Hafta 1 "5 event + Meta SDK + revenue" | Event şeması `F5/event-semasi.md`; mobil atıf (MMP, SKAN/AdAttributionKit, ATT) `phase:mobile-attribution` ile yürür (`taslak`, 21.8) | 11.8 |
| Hafta 2 "hard vs soft paywall A/B kurulumu" | Fiyat değişikliği `always_ask`; test kurulumu F5 build içinde | 16.2 |
| Hafta 5-8 içerik üretimi | `slot:content_pipeline` → onay paketi (G1) → `slot:publish_handoff` (profil `publishing.scheduler`); görsel ve video `tooling` kovasından, `budget.py` önce | 21.3 |
| Hafta 6 "AI agent pipeline (Volume, zamanlayıcı, Make)" | v2'de varsayılan hat `slot:content_pipeline` ve `slot:publish_handoff` (profil `publishing.scheduler`); Volume'un 720 bin izlenme iddiası doğrulanmadı (v1 §15.1), karar kuralı değildir | 13.1, 22.1 |
| Hafta 9 "5 USD × 8 ad set" | `ad_spend` kovası; kampanya açma ve bütçe değişikliği `always_ask`; paid C'de `start_after: K7` | 4.8, 14.1 |
| Hafta 10 "Apple Ads marka keyword" | `ad_spend`; Apple Ads Campaign Management API v5'in 26 Ocak 2027 kapanışı tek kaynaklı (doğrulanmadı), entegrasyon planı Platform API üzerinden | 17.2 |
| Hafta 12 "beachhead genişletme kararı" | F9 aylık portföy kararı (K9P) ile birleşir | 15.7 |

### 19.2 B dalı 90 gün (sentez)

B dalında tek bir "lansman anı" yoktur; satış döngüsü ürünle paralel yürür. Plan b2b araştırmasının yol haritası önerisine dayanır: ilk 10 tasarım ortağı → entegrasyon kurulum eşikleri → marketplace başvurusu → SOC 2 Type I kararı (b2b Etki 12; sentez, ilk üründe kalibre edilir). Ortalama B2B satın alma döngüsü 10,1 aydır ([6sense](https://6sense.com/report/buyer-experience/); doğrulandı); bu yüzden `sales-led` harekette 90 gün içinde kapanış beklenmez, 90 günün çıktısı tasarım ortaklarından ilk ödeyenler ve ölçülen aktivasyondur.

```mermaid
gantt
    title B dalı 90 gün (omurga + start_after kulvarları)
    dateFormat YYYY-MM-DD
    axisFormat %d.%m
    section Omurga
    F0 ve F1-A ICP ve JTBD               :b0, 2027-01-04, 7d
    K1A                                  :milestone, bk1, after b0, 0d
    F2 ICP konumlandırma GTM             :b2, after b0, 7d
    K2                                   :milestone, bk2, after b2, 0d
    F3 Marka                             :b3, after b2, 7d
    F4 PRD roller workspace PQL          :b4, after b2, 21d
    K4                                   :milestone, bk4, after b4, 0d
    F5 Build ve activated event          :b5, after b4, 35d
    K5                                   :milestone, bk5, after b5, 0d
    F6 GEO uyum destek                   :b6, after b5, 7d
    K6                                   :milestone, bk6, after b6, 0d
    F7 İlk ödeyenler ve duyuru           :b7, after b6, 14d
    K7                                   :milestone, bk7, after b7, 0d
    section Satış kulvarı
    Tasarım ortağı outbound (F1)         :s1, 2027-01-08, 84d
    Satış hattı ve güvenlik anketi (F2)  :s2, 2027-01-18, 74d
    SOC 2 Type I kararı (F2)             :s3, 2027-01-18, 7d
    section Entegrasyon ve marketplace
    Başvuru hazırlığı (F5 başı)          :m1, 2027-02-08, 56d
    section Paid
    LinkedIn TLA ve arama (F6)           :p1, after b6, 14d
```

| Hafta | Faz ve kapı | İş | Kulvar (`start_after`) | Ölçüt ve kanıt |
|---|---|---|---|---|
| 0 | F0 → K0; F1-A başlar | Sınıflandırma (`type: B`, `motion` S5'ten aday); ICP hipotezi, JTBD, ekonomik alıcı; ICP görüşmeleri | Tasarım ortağı ve outbound kulvarı F1 açılınca başlar | K1A.B: aynı acıyı söyleyen 5 ICP görüşmesi (sentez, kalibre edilecek) |
| 1 | F1-A → K1A; F2 → K2 | ICP, April Dunford konumlandırma, GTM hareketi kesinleşir; ürün anayasası | `motion` plg+sales ya da sales-led ise satış hattı ve güvenlik anketi kütüphanesi kulvarı açılır (F2); SOC 2 Type I kararı (F2) | K2.B: ICP + hareket + konumlandırma yazılı |
| 2 | F3 → K3 | İsim kapısı, ses kartı, B2B kitle katmanı (Investor/B2B) | | K3 |
| 2-4 | F4 → K4 | PRD: roller ve izin matrisi, workspace modeli, entegrasyon listesi, aktivasyon ve PQL tanımı; prototip testi | | K4.B: ilk çıktı ≤ 5 dk ([Userpilot](https://userpilot.com/saas-product-metrics/); üst çeyrek değeri, orta güven, vendor verisi; eşik sentezdir, kalibre edilecek) |
| 4-8 | F5 → K5 | Build; `activated`, `pql`, `workspace_invite`, `seat_added`, `credit_consumed` event'leri; Stripe ve sözleşme faturası; güvenlik taraması | Entegrasyon ve marketplace başvuru hazırlığı F5 başında açılır | K5.B: `activated` uçtan uca görülüyor, aktivasyon tanımı yazılı |
| 4-12 | Kulvar | Tasarım ortaklarını üretim kurulumuna taşıma | HubSpot: en az 3 aktif, bağımsız production kurulum (son 30 gün), yalnız OAuth, ilk inceleme 10 iş günü ([HubSpot](https://developers.hubspot.com/docs/apps/developer-platform/list-apps/listing-your-app/app-marketplace-listing-requirements); doğrulandı). Slack: en az 10 aktif workspace kurulumu, inceleme boyunca korunur ([Slack changelog](https://docs.slack.dev/changelog/2026/09/01/slack-marketplace-install-requirement); doğrulandı) | Eşik dolunca başvuru (G1 paketi, gönderimi insan yapar). Slack incelemesinin 2-3 ay sürdüğü vendor beyanıdır (doğrulanmadı), takvim tamponu olarak tutulur, karar kuralı değildir |
| 8-9 | F6 → K6 | GEO sayfaları (karşılaştırma, alternatif, entegrasyon, fiyat, güvenlik), review sitesi varlığı, uyum checklist'i (DPA, EU Data Act switching), destek kanalı, lifecycle altyapısı | Paid B (LinkedIn Thought Leader Ads, yüksek niyetli arama) F6 sonrası açılır, `ad_spend` kovası | K6 |
| 10-12 | F7 → K7; F9 başlar | Tasarım ortaklarından ilk ödeyenlere geçiş; duyuru dalgası; Pazartesi tablosunun B şablonu | Satış hattı sürer | K7.B: ilk 10 tasarım ortağından ilk ödeyenler; aktivasyon hedefi (10.5, 15.3) |
| 13+ | F8 → K8 (F9 serisinde) | Satış hattı, marketplace, destek ve müşteri başarısı | | K8.B: NRR ≥ %100 ([Aleph x Benchmarkit](https://www.getaleph.com/answers/gross-revenue-retention-saas-2026); doğrulandı), GRR ≥ %80 (b2b §5). Bu oranlar 90 günde ölçülemez; K8.B aylık seri olarak K9P'de değerlendirilir |

**B dalı referans değerleri (karar kuralı olarak yalnız doğrulananlar):**

| Değer | Rakam | Kanıt |
|---|---|---|
| B2B/SaaS aktivasyon | Ortalama %36, medyan %30; tüm ürünlerde ortalama %34, medyan %25 ([Lenny](https://www.lennysnewsletter.com/p/what-is-a-good-activation-rate)) | düzeltildi |
| Trial süresi | Trial kullanan ürünlerin %62'sinde 14 gün ([ChartMogul](https://chartmogul.com/reports/saas-conversion-report/)) | doğrulandı (katılımcı tahmini) |
| GRR ve NRR medyanı (CY2025) | GRR %84, NRR %102; sales-led GRR %88, hybrid %80, PLG %79 ([Aleph](https://www.getaleph.com/answers/gross-revenue-retention-saas-2026)) | doğrulandı |
| SOC 2 Type I süresi ve Type II ilk yıl maliyeti | Type I 4-8 hafta, Type II ilk yıl yaklaşık 40-125 bin USD (vendor tahmini) | doğrulanmadı (vendor) |
| CAC payback medyanı | 16 ay | doğrulanmadı |

### 19.3 T dalı 90 gün (sentez)

T dalında değer başka bir host'ta teslim edilir ve dağıtım dizinlerden gelir; dizin incelemeleri üçüncü taraf süresine bağlı olduğu için başvurular F5 başında açılır (`start_after: F5 başı`). Hesap doğrulamaları insan işidir ve Hafta 0'da başlar.

```mermaid
gantt
    title T dalı 90 gün (hesaplar, omurga, dizinler)
    dateFormat YYYY-MM-DD
    axisFormat %d.%m
    section Hafta 0 hesaplar (insan)
    OpenAI org doğrulaması               :h1, 2027-01-04, 14d
    Claude geliştirici portalı           :h2, 2027-01-04, 3d
    Chrome ve Open VSX yayıncı kaydı     :h3, 2027-01-04, 7d
    section Omurga
    F0 ve F1-A host ve çağıran           :t0, 2027-01-04, 7d
    K1A                                  :milestone, tk1, after t0, 0d
    F2 host persona fiyat birimi         :t2, after t0, 4d
    F3 isim ve kalıcı slug               :t3, after t2, 5d
    F4 tool listesi ve hata semantiği    :t4, after t2, 14d
    K4                                   :milestone, tk4, after t4, 0d
    F5 remote MCP ve tool_call event     :t5, after t4, 35d
    K5                                   :milestone, tk5, after t5, 0d
    F6 listeleme paketi                  :t6, after t5, 7d
    F7 ilk aktif bağlantılar             :t7, after t6, 21d
    K7                                   :milestone, tk7, after t7, 0d
    section Dizinler (F5 başı)
    Claude connector ve plugin başvurusu :d1, after t4, 7d
    ChatGPT plugin başvurusu             :d2, after t4, 7d
    Registry VS Code Open VSX Chrome     :d3, after t4, 14d
    Verified sinyali izleme              :d4, after d1, 60d
```

**Hafta 0 hesap doğrulamaları (insan yapar, agent kontrol listesi hazırlar):**

| Hesap | Şart | Kanıt | Kova |
|---|---|---|---|
| OpenAI (ChatGPT plugin) | Gönderim yalnız doğrulanmış birey ya da organizasyondan; dolu demo hesabı; yeni kayıt ya da erişilemez 2FA isteyen hesap reddedilir ([OpenAI](https://developers.openai.com/apps-sdk/app-submission-guidelines)) | doğrulandı | |
| Claude geliştirici portalı | `claude.ai/directory/manage`; herhangi bir ücretli Claude planı yeter ([Claude docs](https://claude.com/docs/connectors/building/submission)) | doğrulandı | Plan ücretinin global tavana sayılıp sayılmadığı profil bütçe kuralına bağlıdır (`budget.cap_usd`) |
| Chrome Web Store | Tek seferlik kayıt ücreti; tutar resmi sayfada görünmüyor; geliştirici e-postası değiştirilemez, kurumsal e-postayla açılır ([Chrome docs](https://developer.chrome.com/docs/webstore/register)) | tutar doğrulanmadı | `legal_registration` |
| Open VSX | 2026'daki kötü amaçlı uzantı kampanyası sonrası yayıncı doğrulaması sıkılaştı; Cursor ve diğer fork'lar Open VSX kullanır ([OpenSourceForU](https://www.opensourceforu.com/2026/06/eclipse-pushes-open-vsx-1-0-as-vendor-neutral-marketplace-alternative/)) | doğrulanmadı (ikincil kaynak) | |

| Hafta | Faz ve kapı | İş | Ölçüt ve kanıt |
|---|---|---|---|
| 0 | F0 → K0; F1-A | Host ve iş akışı, birincil çağıran (insan ya da agent), tool-first 3 koşulu (tool §10, sentez) | K1A.T: host ve çağıran doğrulandı |
| 1 | F2 → K2 | Host listesi, persona, fiyat birimi: insan kullanıcı → koltuk/abonelik, agent kullanıcı → usage, karışık → abonelik + usage (sentez); dizinlerde dijital satış yoktur | K2.T: host listesi + fiyat birimi |
| 1-2 | F3 → K3 | İsim kapısı; Claude dizini slug'ı yayından sonra kalıcıdır ([Claude docs](https://claude.com/docs/connectors/building/submission); doğrulandı) | K3 |
| 1-3 | F4 → K4 | Tool listesi (ad, tek cümle amaç, girdi şeması, `readOnlyHint` / `destructiveHint`), hata semantiği, kimlik doğrulama, örnek prompt seti | K4.T: ilk konuşmada ilk başarılı tool çağrısı (prototipte) |
| 4 | F5 başı: dizin başvuruları | Remote MCP sunucusu (2026-07-28 spesifikasyonu: stateless core, MCP Apps, Tasks; [MCP blog](https://blog.modelcontextprotocol.io/tags/protocol/); doğrulandı); kimlik doğrulamalı serviste OAuth 2.0, her tool'da `title` + annotation, dolu test hesabı, gizlilik politikası; MCP App için 3-5 PNG, en az 1000 px | Başvuru G1 paketiyle; gönderimi insan yapar |
| 4-9 | F5 → K5 | Build; `connection_added`, `tool_call`, `tool_error` event'leri; Stripe meter event; Langfuse izleri; `z2o-os:mcp-server-eval` | K5.T: tool hata oranı ölçülüyor |
| 9-10 | F6 → K6 | Listeleme paketi (12.3), prompt-SEO, doküman, llms.txt | K6; paid T (geliştirici içerik sponsorluğu) F6 sonrası, `ad_spend` |
| 10-12 | F7 → K7 | Community listelemede ilk aktif bağlantılar; ilk 30 gün tool hata oranı ve kullanım izlenir | K7.T: dizin başvurusu yapıldı + en az 1 kanalda haftalık aktif bağlantı ölçülüyor (listeleme onayı kapı ölçütü değildir). "İlk 50 aktif bağlantı" döngüsü sentezdir, kalibre edilecek |

**Dizin başvuru matrisi (F5 başı):**

| Kanal | Başvuru şartı | İnceleme | Gelir yolu | Kanıt |
|---|---|---|---|---|
| Claude connector | Remote MCP (HTTPS) ya da MCP App; yerel MCPB paketleri artık kabul edilmez; varsayılan "Community" listeleme | Yüksek faydalı listelemeler otomatik olarak Verified incelemeye alınır (başvuru yok); Verified etiketi reviewer'ın her tool'u test etmesinden sonra verilir ([Claude docs](https://claude.com/docs/connectors/verification)) | Dizinde satış yok; kendi hesabınla OAuth ve kendi faturalaman | düzeltildi |
| Claude plugin | GitHub reposundan; organizasyon başına 24 saatte en çok 10 gönderim (taslak ve geri çekilenler dahil); varsayılan olarak her sürümü Anthropic reviewer yayınlar ([Claude docs](https://claude.com/docs/plugins/submit)) | Sürüm başına inceleme | Dizin dışında | doğrulandı |
| ChatGPT plugin | Doğrulanmış geliştirici; dijital ürün, abonelik, token/kredi satışı ve upgrade tanıtımı yasak ([OpenAI](https://developers.openai.com/apps-sdk/app-submission-guidelines)). Dizinin 9 Temmuz 2026'da Plugin Directory'ye taşındığı tarih doğrulanmadı | Otomatik + manuel | Mevcut hesaba giriş; plan sayfasına yalnız bilgi linki | doğrulandı (tarih hariç) |
| MCP registry | Ücretsiz kayıt, keşif metadata'sı; GA duyurusu bulunamadı (doğrulanmadı) | Yok (preview) | Trafik kanalı sayılmaz | doğrulanmadı (GA yok) |
| VS Code Marketplace ve Open VSX | İkisine de yayın; Cursor için Open VSX zorunlu | Yayıncı doğrulama | Harici lisans | doğrulanmadı (ikincil kaynak) |
| Chrome ve Edge | MV3 paketi iki mağazaya; monetizasyon listing'de açık beyan; affiliate kuralı 10 Haziran 2025'ten beri uygulamada ([Chrome blog](https://developer.chrome.com/blog/cws-policy-update-affiliate-ads-2025)) | Otomatik + manuel; kaldırma riski | Üçüncü taraf ödeme | doğrulandı (affiliate) |
| Gemini CLI uzantı galerisi | Public GitHub + `gemini-cli-extension` topic ile otomatik indeks ([Gemini CLI docs](https://geminicli.com/docs/extensions/releasing/)) | Yok | Dizin dışında | doğrulanmadı (birincil kaynak, bağımsız doğrulama turunda kontrol edilmedi) |

### 19.4 Mod B 8 haftalık kurtarma ve relaunch planı (sentez)

Mod B planı F1-B karar matrisinin sonucuna göre seçilir (bkz. Bölüm 7.7). Matris ve eşikler öneridir (aud §8, sentez); "öldür" eşikleri (16 hafta, düzleşmeyen D90) insan onayı ve ilk gerçek app kalibrasyonu ister.

| K1B karar matrisi sonucu | Plan | Kaynak |
|---|---|---|
| Kurtar (PMF sinyali var, teknik ya da mağaza boyutunda kırmızı var) | Bu 8 haftalık plan: stabilite + ASO döngüsü, özellik dondurma | aud §8 (sentez) |
| Yeniden kur (PMF sinyali var, kod tabanı platform zorunluluklarını karşılayamıyor) | Küçükse rewrite, büyükse strangler; eski app yayında kalır, yeni navigasyon opt-in beta; rewrite seçilirse ekip %50/%50 bölünür ([Fowler](https://www.martinfowler.com/articles/strangler-fig-mobile-apps.html), [Gojek](https://blog.gojek.io/the-story-of-our-big-android-app-rewrite); doğrulanmadı, ikincil vaka kaynağı) | aud §8 |
| Öldür ya da pivot | Plan yok; F9 portföy kararı ve 15.8 sunset protokolü | aud §8 |
| Bakım (gelir medyanda, trend düz) | Plan yok; F9 döngüsüne girilir, yeni yatırım yok | aud §8 |

| Hafta | Faz ve kapı | İş | Ölçüt ve kanıt |
|---|---|---|---|
| 0 | F0 → K0, G0 | Hedef kanıtı (hangi app, hangi mağaza hesabı, hangi repo; salt-okuma sorguyla); `data_mode: manuel`; export talimatı: ASC Sales and Trends ve Analytics, Play Console istatistik ve yorum, RevenueCat Charts; tarih aralığı ≥ 90 gün. Play yorum API'si yalnız son bir haftada yazılan ya da düzenlenen yorumları döndürür ([Google](https://developers.google.com/android-publisher/reply-to-reviews); doğrulandı), yorum export'u ilk gün alınır | `F1/raw/MANIFEST.md` deterministik kontrolü |
| 1 | F1-B → K1B | 11 boyutlu puan kartı, yorum madenciliği, rakip kıyası, karar matrisi; 7.8 kuralıyla yeniden giriş fazı; F2 30 dakikalık hızlı konum kontrolü | K1B: her puan kaynaklı ve tarihli; kaynak uyumsuzluğu veri boyutunda 0 |
| 2-3 | Yeniden giriş fazı (çoğunlukla F5): stabilite sprinti | Özellik dondurma; platform zorunlulukları önce: target API 36 (31 Ağustos 2026, uzatma 1 Kasım 2026; [Target SDK](https://developer.android.com/google/play/requirements/target-sdk); doğrulandı), 16 KB sayfa boyutu (güncellemeler için 1 Şubat 2027; [Page sizes](https://developer.android.com/guide/practices/page-sizes); doğrulandı), Xcode 26 + iOS 26 SDK (28 Nisan 2026'dan beri; [Apple](https://developer.apple.com/news/upcoming-requirements/); doğrulandı) | Play core vitals eşik altı: crash %1,09, ANR %0,47, 28 gün ([Android vitals](https://developer.android.com/topic/performance/vitals); doğrulandı) |
| 2-8 | F6 kulvarı: ASO döngüsü | Haftalık metadata ve keyword döngüsü, CPP keyword eşlemesi, PPO (aynı anda 1 test, en çok 3 treatment, en çok 90 gün; [Apple](https://developer.apple.com/app-store/product-page-optimization/); doğrulandı); her mağaza metni G1 | `F6/aso-paketi.md`; gönderimi insan yapar |
| 4-6 | F4 hedefli spec'ler | Teşhiste ≤ 1 puan alan boyut için EARS spec'i; her spec bir yorum temasına bağlı; yorum yanıt kampanyası (agent taslak, insan onay, G1) | Spec → teşhis bulgusu izlenebilirliği |
| 6-8 | Relaunch paketi | Staged rollout; yeni navigasyon opt-in beta; özellik paritesi olmadan zorunlu geçiş yok (Sonos örneği; [Customer Experience Dive](https://www.customerexperiencedive.com/news/sonos-software-updates-restore-trust/747597/); doğrulanmadı, ikincil vaka kaynağı). iOS puan sıfırlama kararı: sıfırlama geri alınamaz ve global etkiler, yazılı yorumlar kalır ([Apple](https://developer.apple.com/help/app-store-connect/monitor-ratings-and-reviews/reset-an-app-overview-rating/); doğrulandı); onay paketi ve `UYARI (geri dönüşsüz)` | Relaunch G1 paketi |
| 8 | Yeniden giriş fazının kapısı; F9 başlar | Ek H ön koşulları PASS olmadan kapı değerlendirilmez (ör. K8 için K5.event) | Kapı paketi |
| 9-21 | F9: relaunch sonrası 90 gün izleme | Edinim ve retention izlenir; puan toparlanması büyüme demek değildir (Foursquare 2014; [VentureBeat](https://venturebeat.com/business/as-relaunch-hype-subsides-will-foursquare-survive); doğrulanmadı, ikincil ve eski) | K9 haftalık; K9P aylık skor serisi |

Bağlantı yolu (`data_mode: baglanti`) v2.0'da kullanılmaz; açıldığında ilk ASC raporu 1-2 gün sürdüğü için takvime 2 gün tampon eklenir ([Apple](https://developer.apple.com/documentation/appstoreconnectapi/downloading-analytics-reports.md); doğrulandı).

