## 3. Ürün niteliği ve sınıflandırma

Bu bölüm F0'da (bkz. Bölüm 5.2) uygulanan karar ağacını, dal profillerini ve tutarlılık kontrolünü tanımlar. Çıktısı artefakt kökündeki (`{artifact_root}/<slug>/`) `state.json` içindeki `product.*`, `mode`, `data_mode`, `markets` ve `brand.entity` alanları ile `F0/00-sinif.md` dosyasıdır. Sonraki her faz bölümü hangi dal kuralının uygulanacağını bu alanlardan okur; agent yalnız kendi bölüm dosyasının `product.type` dalına ait alt başlıklarını okur (bkz. Bölüm 0.7).

Kapsam: birincil tip C (consumer abonelik app), B (B2B/SaaS), T (tool/agent-native) ve tipten bağımsız H bindirmesi (hibrit, `payer: both`). Kapsam dışı: mobil oyun (z2o-game-3d) ve yalıtılmış kapsam (profil `isolated_dirs` ve `appbuilder.excluded_scopes`; kendi dizininde ayrı oturum).

### 3.1 Sınıflandırma soruları ve karar ağacı

**Uygulama kuralları**

| Kural | Açıklama |
|---|---|
| Sıra sabittir | S1b → S1 → S0 → S10 → (Mod B ise G0 ve `data_mode`) → S4 → S2 → S3 → S5 → S6 → S7 → S8 → S9 → TK. Bu sıra F0 intake sırasıyla (5.1) ve F0 operasyon kartıyla (5.4) aynıdır; S10 erken sorulur çünkü ürün kısa tanımı ve kural paketi yolu aynı adımda yazılır. Çıkış soruları (S1b, S1) hiçbir dosyaya, repoya, hesaba ya da veri kaynağına dokunmadan önce sorulur (RT 6). |
| Sorular kapalı uçludur | Agent tabloda yazılı seçenekleri sunar, kullanıcı seçer. Agent cevabı çıkarım yoluyla kendisi doldurmaz; tek istisna S1b'deki deterministik yol/ad reddidir. |
| Her cevap bir alana yazılır | Cevap anında `state.json`'a, gerekçesi `F0/00-sinif.md`'ye yazılır. Alan adları Ek B şemasıyla birebirdir. |
| Tip, yüzey sorusuyla başlar | S4, S2 ve S3'ten önce sorulur; S4 tipi T yaptıysa S2 yalnız persona bilgisi olarak yazılır ve tipi değiştiremez (RT 7). |
| H tipten bağımsızdır | `hybrid: true` yalnız `payer: both` cevabından türer; T dahil her tipe binebilir. |
| Sonda TK çalışır | Yasak kombinasyon varsa K0 sonucu `netleştir` olur; agent ilgili soruyu yeniden sorar, cevabı kendisi düzeltmez (bkz. 3.6). |
| Model kademesi | Soruları sunma ve öneri: `director`; TK tablosunu uygulama: `specialist` (bkz. Bölüm 4.2). |

**Soru tablosu**

| No | Soru | Cevap seçenekleri | Yazılan alan | Sonuç ve dal etkisi |
|---|---|---|---|---|
| S1b | Ürün yalıtılmış kapsam işi mi? | evet / hayır | yok (çıkışta hiçbir dosya oluşturulmaz) | evet → ÇIKIŞ: "yalıtılmış kapsam işi kendi dizininde açılan ayrı oturumda yapılır." Bu oturumda veri okunmaz, `{artifact_root}/<slug>/` açılmaz. **Deterministik ret:** kullanıcının verdiği repo ya da klasör yolu profil `isolated_dirs` altındaysa ya da ürün veya klasör adı `appbuilder.excluded_scopes` girdileriyle eşleşiyorsa (büyük/küçük harf duyarsız) soru sorulmadan ÇIKIŞ (`state.py exit-check`). Agent anlamsal çıkarım yapmaz, yalnız yol/ad eşleşmesi uygular. |
| S1 | Ürün bir mobil oyun mu? | evet / hayır (oyunlaştırma içeren app oyun değildir: streak, rozet, karakter C dalında kalır) | yok | evet → ÇIKIŞ: z2o-game-3d'e yönlendirme (`/z2o-commands:toggle on z2o-game-3d`). `state.json` oluşturulmaz. |
| S0 | Yayında bir ürün var mı ve hesaplarına erişimin var mı? | a) yayında ürün yok / b) yayında, mağaza ya da gelir hesabına erişim var / c) yayında ama erişim yok (devralınacak ya da rakip) | `mode` | a → `mode: A` (F1-A). b → `mode: B` (F1-B). c → `mode: A`; mevcut ürün F1-A konsantrasyon testinde (6.2) rakip olarak işlenir; erişim sonradan gelirse F0 yeniden çalışır. |
| G0 + veri yolu | (yalnız `mode: B`) Hangi app, hangi mağaza hesabı, hangi repo? Veri nasıl gelecek? | `data_mode`: `manuel` (varsayılan: insan ASC, Play, RevenueCat export'larını `F1/raw/` altına koyar) / `baglanti` (salt-okuma bağlantı, ayrı alt workflow F1B-connect, G4) | `mode`, `data_mode`, G0 kanıtı `F0/00-sinif.md` | G0: hedef salt-okuma sorguyla kanıtlanır, çıkarım yapılmaz (`state.py target-proof`). Mağaza API anahtarları agent tarafından okunmaz. G0 bir alt workflow sınırıdır (bkz. Bölüm 5.3, 7.1). |
| S4 | Değer nerede teslim ediliyor? (tipi belirleyen ilk soru) | a) kendi app ya da web yüzeyimizde / b) başka bir host içinde: Claude, ChatGPT, IDE, tarayıcı, Raycast / c) iş host'u içinde (Slack, HubSpot, M365, Notion) ve kullanıcı bir organizasyon | `product.type` (aday), `product.surfaces`, `product.tool_hosts` | a → tip S2 ile belirlenir. b → `type: T`, `surfaces: [tool]`, `tool_hosts: [<host listesi>]`. c → `type: B`, `surfaces += tool`, `tool_hosts += <host>`. |
| S2 | Birincil kullanıcı kim? | a) kendi adına kullanan birey / b) bir organizasyonun içindeki çalışan ya da ekip / c) geliştirici ya da power user (kendi yüzeyimizde) | `product.type` (S4=a ise), `product.persona` | a → `C`. b → `B`. c → aday `T` ya da `B`: agent S5 ve S6 cevaplarından sonra öneri sunar, kullanıcı seçer (S5'e kadar `type` boş kalır, TK boş tipi yasaklar). S4 tipi T ya da B yaptıysa cevap yalnız `persona` alanına yazılır. |
| S3 | Parayı kim öder? | `self` (kullanıcının kendisi) / `org` (organizasyon, ekonomik alıcı ayrı) / `both` (bireysel plan ve organizasyon planı birlikte) | `product.payer`, `product.hybrid` | `both` → `hybrid: true` (H). T için yalnız `payer` yazılır; `payer: self` olan T, H değildir. H'nin etkisi ödeme hunisidir (bkz. 3.5). |
| S5 | Fiyat noktası ya da yıllık sözleşme değeri (ACV) bandı nedir? | a) < 1-2 bin USD/yıl / b) 2-25 bin USD/yıl / c) 25 bin+ USD/yıl / d) C için aylık fiyat: < 50 USD, 50-249 USD, 250+ USD | `product.acv_band`, `product.motion` | B ve T: a → `motion: self-serve`; b → `plg+sales` (PQL'e insan); c → `sales-led` (ürün demo ve POC aracı; satış kulvarı `start_after: F2`). C: `motion: self-serve` sabit. C ya da AI ürünü ve aylık < 50 USD → uyarı yazılır: "trial gibi churn" riski, yıllık plan, ekip katmanı ya da upmarket değerlendirilir. Eşikler ve uyarı gerekçesi 3.4'te. Bu cevap K2'de kesinleşen bir **aday harekettir**. |
| S6 | Yüzey: "ne zaman mobil yapılmaz" 5 sorusundan kaçı evet? (a) kullanım masaüstü ya da iş akışında mı, (b) değer başka host içinde mi, (c) günlük alışkanlık ve push gereksiz mi, (d) ödeme web'de ve dijital mi, (e) birincil kullanıcı bir agent mı | her biri evet / hayır; mobil isteniyorsa gerekçe metni | `product.surfaces`, `product.surface_rationale` | Dal başına varsayılan (3.3): C, 0-1 evet → `[ios]`, Android ikinci aşama; C, 2+ evet → `[web]` ve mobil companion değerlendirmesi. B → `[web]`; mobil yalnız `surface_rationale` doluysa. T → `[tool]` + `tool_hosts` (+ `web` doküman ve ödeme için); mobil yalnız `surface_rationale` doluysa. |
| S7 | Ödeme kanalı | `iap-sub`, `hybrid-credit` (abonelik + credit/consumable), `web-sub`, `seat+usage`, `usage`, `outcome-addon` (birden çok seçilebilir) | `product.monetization` | C ya da H bireysel plan, mobil, dijital içerik → `iap-sub` (+ `hybrid-credit`). C yalnız web → `web-sub`. B, yalnız organizasyonlara satış → `seat+usage` (web ya da sözleşme); mobil app 3.1.3(c) ile IAP'siz erişim istemcisi. T → `usage` ya da `seat+usage`; dizin içi dijital satış yok. `outcome-addon` yalnız sonuç ölçülebilir ve atfedilebilirse (bkz. Bölüm 16). |
| S8 | Kullanım ritmi | a) günlük/haftalık alışkanlık / b) iş akışına bağlı / c) olay bazlı, seyrek | `product.retention` | a → `habit` (v1 §7 mekanikleri; içerik ağırlıklıysa 10.11). b → `workflow` (entegrasyon derinliği, workspace genişlemesi). c → `event` (lifecycle ve hatırlatma ağırlıklı). |
| S9 | Pazar ve dil | TR, EU, US, diğer (çoklu seçim) + dil listesi | `markets`, `locales` | Bölüm 18 regülasyon paketleri, 12.8 yerelleştirme ve locale haritası, Ek G benchmark bölgesi. |
| S10 | Marka sahibi şirket | profil `brands[].id` listesindeki kimliklerden biri / `new` | `brand.entity` | Ses kaynağı, rakam kaynağı ve bölme kuralı paketi çağrılır (Bölüm 21.6). Marka kaydında ses kartı yolu yoksa ya da cevap `new` ise `slot:brand_voice_card` kullanılmaz; kural paketi rakam kaynağını kısıtlıyorsa (ör. yalnız karar kaydı) rakamlar yalnız o kaynaktan alınır. |
| TK | Tutarlılık kontrolü | otomatik (3.6) | `F0/00-sinif.md` TK bölümü | Yasak → K0 `netleştir`; uyarı → K0 paketinde gerekçe satırı. |

**Akış şeması**

```mermaid
flowchart TD
    START(["F0 başlangıcı"]) --> DET{"Yol isolated_dirs altında ya da ad excluded_scopes ile eşleşiyor mu?"}
    DET -- evet --> X1["ÇIKIŞ: yalıtılmış kapsam kendi dizininde ayrı oturum, veri okunmaz"]
    DET -- hayır --> S1b{"S1b: yalıtılmış kapsam işi mi?"}
    S1b -- evet --> X1
    S1b -- hayır --> S1{"S1: Mobil oyun mu?"}
    S1 -- evet --> X2["ÇIKIŞ: z2o-game-3d"]
    S1 -- hayır --> S0{"S0: Yayında ürün ve hesap erişimi var mı?"}
    S0 -- "yok ya da erişim yok" --> MA["mode: A"]
    S0 -- "var, erişim var" --> MB["mode: B"]
    MA --> S10{"S10: brand.entity ve kural paketi"}
    MB --> S10
    S10 -- "mode: A" --> S4
    S10 -- "mode: B" --> G0["G0 hedef kanıtı (salt-okuma) + data_mode: manuel / baglanti"]
    G0 --> S4{"S4: Değer nerede teslim ediliyor?"}
    S4 -- "başka host: Claude, ChatGPT, IDE, tarayıcı" --> T["type: T, surfaces: tool"]
    S4 -- "iş host'u, kullanıcı organizasyon" --> B1["type: B, surfaces += tool"]
    S4 -- "kendi yüzeyimiz" --> S2{"S2: Birincil kullanıcı?"}
    S2 -- birey --> C["type: C"]
    S2 -- "organizasyon çalışanı" --> B2["type: B"]
    S2 -- "geliştirici / power user" --> TB["aday T ya da B: S5 ve S6 sonrası öneri"]
    T --> S3
    B1 --> S3
    C --> S3
    B2 --> S3
    TB --> S3
    S3{"S3: Kim öder?"} -- both --> H["hybrid: true (H bindirmesi)"]
    S3 -- "self / org" --> S5
    H --> S5{"S5: ACV ya da aylık fiyat bandı"}
    S5 --> S6{"S6: Mobil yapılmaz 5 soru + dal varsayılanı"}
    S6 --> S7{"S7: Ödeme kanalı"}
    S7 --> S8{"S8: Kullanım ritmi"}
    S8 --> S9{"S9: Pazar ve dil"}
    S9 --> TK{"TK: Yasak kombinasyon var mı?"}
    TK -- evet --> NET["K0: netleştir, ilgili soru yeniden sorulur"]
    NET --> S4
    TK -- "hayır (uyarılar gerekçeli)" --> K0["K0 paketi, insan kararı"]
```

**Çıktı alanları**

| Alan | Değerler | Etkisi |
|---|---|---|
| `mode` | A / B | F1-A (Bölüm 6) ya da F1-B (Bölüm 7) |
| `data_mode` | manuel / baglanti | Mod B veri yolu (7.1); metinde `data_mode` olarak da geçer; v2.0 varsayılanı `manuel`; `baglanti` ayrı alt workflow F1B-connect (G0 + G4) |
| `product.type` | C / B / T | Faz bölümlerinde uygulanan dal kuralı; bölüm dosyasında okunacak dal alt başlıkları; Pazartesi tablosu şablonu (15.1); kapı ölçüt seti (Ek C) |
| `product.persona` | serbest kısa metin | F1 problem ve F2 konumlandırma girdisi; tipi değiştirmez |
| `product.payer` | self / org / both | Ödeme hunisi; `both` ise `hybrid: true` |
| `product.hybrid` | true / false | true ise iki huni: bireysel huni self-serve kurallarıyla (mobilse C paywall), organizasyon hunisi B kurallarıyla (3.5) |
| `product.acv_band` | `yillik-lt2k`, `yillik-2k-25k`, `yillik-25k-plus` (B, T; S5 a-c), `aylik-lt50`, `aylik-50-249`, `aylik-250-plus` (C; S5 d) | Aday GTM hareketi; C'de fiyat bandı uyarısı |
| `product.motion` | self-serve / plg+sales / sales-led | F8 satış hattı (14.5) açılır mı; Pazartesi tablosunda PQL satırı; `start_after` kulvarları |
| `product.surfaces`, `product.tool_hosts` | ios, android, web, tool; `tool` varsa host listesi (claude, chatgpt, vscode, jetbrains, chrome, edge, raycast, slack, hubspot, m365, notion, figma, gemini-cli, diger) | ASO (12.1) yalnız mobil varsa; tool listeleme (12.3) yalnız tool varsa |
| `product.surface_rationale` | null / metin | B ve T'de mobil yüzeyin gerekçesi; TK bu alanı okur |
| `product.monetization` | liste (çoklu seçim): iap-sub, hybrid-credit, web-sub, seat+usage, usage, outcome-addon | Bölüm 16 alt bölümü; F5 ödeme uygulaması (11.7) |
| `product.retention` | habit / workflow / event | Bölüm 10.9 mekanik seti; 10.11 ürün içi içerik |
| `markets`, `locales` | TR, EU, US, ... | Bölüm 18 paketleri, 12.8 yerelleştirme, Ek G benchmark bölgesi |
| `brand.entity` | profil `brands[].id` değerlerinden biri / yeni | Ses, rakam ve bölme kuralı paketi (21.6) |

Not: `product.persona`, `product.acv_band`, `product.surface_rationale`, `product.tool_hosts`, `locales` ve liste tipindeki `monetization` (`web-sub` dahil) Ek B `state.json` şemasında bu adlarla tanımlıdır (v2 bütünlük düzenlemesi). TK'nin deterministik çalışması `surface_rationale` alanına bağlıdır ("gerekçesiz" ancak bu alan boşsa ölçülebilir). Ürünün AI özellikli olduğunu gösteren ayrı bir alan yoktur; TK-U3 bu yüzden `F0/00-sinif.md` beyanını okur.

### 3.2 Dal profilleri

Profil tablosu her dalın varsayılanlarını verir; faz bölümleri ayrıntıyı taşır. Rakamlar karar eşiği değil yön bilgisidir; karar eşikleri ilgili kapıda (Ek C) ve Ek G'de tutulur. Kaynak çerçevesi: b2b §12, tool §10, v1 §1 ve §6-§8.

| Boyut | C consumer abonelik | B B2B/SaaS | T tool/agent-native |
|---|---|---|---|
| Ana tez (Bölüm 1.1) | Özellik değil sistem: tek his, 60 sn değer, günlük geri getiren mekanik, gün 1 paywall (v1 §1) | Day One listesine girmek + genişleme motoru | Değer başka host'ta teslim edilir, dağıtım dizinlerden gelir |
| Alıcı | Kullanıcı = alıcı | Kullanıcı, champion, ekonomik alıcı; güvenlik ve procurement ayrı | Geliştirici ya da power user; kurumsalda admin onayı |
| Keşif | ASO, TikTok/Reels, creator | GEO, review siteleri, LinkedIn kurucu içeriği, marketplace. B2B alıcıların %51'i araştırmaya AI chatbot ile başlıyor ([G2, Nisan 2026](https://company.g2.com/news/g2-research-the-answer-economy); doğrulandı); %69'u "ilk planladığından farklı vendor seçti" (düzeltildi: "vendor değiştirdi" değil) | Claude ve ChatGPT dizinleri, GitHub, doküman, MCP registry |
| Giriş | Trial, onboarding sonunda paywall (v1 §8.2) | Varsayılan 14 gün trial; trial ürünlerinin %62'si 14 gün ([ChartMogul, Şubat 2026](https://chartmogul.com/reports/saas-conversion-report/); doğrulandı, katılımcı tahmini); freemium yalnız ekip genişlemesi varsa; demo talebi | Ücretsiz katman + credit, API anahtarı, OAuth connector |
| Fiyat birimi | Aylık/yıllık abonelik, consumable | Platform ücreti + seat/credit/usage karışımı; hybrid payı 12 ayda %27 → %41 ([Growth Unhinged](https://kylepoyar.substack.com/p/2025-state-of-b2b-monetization); doğrulandı) | Action, task ya da outcome; referans: Agentforce 1 action = 0,10 USD ([Salesforce](https://www.salesforce.com/news/press-releases/2025/05/15/agentforce-flexible-pricing-news/); doğrulandı), Intercom Fin 0,99 USD/outcome ([Intercom](https://www.intercom.com/learning-center/intercom-pricing); doğrulandı) |
| Ödeme | IAP; web checkout kararı v1 §8.5 | Stripe/fatura, sözleşme; marketplace ücreti AWS'de %1,5-3 ([AWS](https://docs.aws.amazon.com/marketplace/latest/userguide/listing-fees.html); doğrulandı) | Kullanım faturası (Stripe meter), marketplace, bulut taahhüdü; ChatGPT dizininde dijital satış yok ([OpenAI](https://developers.openai.com/apps-sdk/app-submission-guidelines); doğrulandı) |
| Aha / TTV | 60 sn (v1 §6.4) | İlk oturumda ≤ 5 dk ilk çıktı (üst çeyrek, [Userpilot](https://userpilot.com/saas-product-metrics/); doğrulanmadı, vendor verisi), ekip değeri 1-7 gün | İlk konuşmada ilk başarılı tool çağrısı (sentez) |
| Kuzey metriği | Trial → ödeme, D30, RPD (v1 §8.7) | NRR (medyan %102), GRR (medyan %84) ([Aleph x Benchmarkit](https://www.getaleph.com/answers/gross-revenue-retention-saas-2026); doğrulandı), CAC payback (medyan 16 ay, doğrulanmadı) | Haftalık aktif bağlantı ya da workspace, action başına marj (sentez) |
| Retention kaldıracı | Streak, karakter, push (v1 §7) | Ekip/workspace genişlemesi, entegrasyon derinliği, yıllık sözleşme | İş akışına gömülme, birden çok host'tan çağrılma |
| Satış | Yok | PQL → AE, demo, POC/FDE, güvenlik anketi, SOC 2; satın alma döngüsü 10,1 ay ([6sense](https://6sense.com/report/buyer-experience/); doğrulandı); kulvar `start_after: K1A` (tasarım ortağı) ve F2 (satış hattı) | Self-serve; kurumsalda admin RBAC ve action düzeyi kontrol |
| Mobil | Ana ürün (`[ios]` ile başla) | İkincil istemci; 3.1.3(c) ile IAP dışı (bkz. 3.5) | Çoğu zaman yok; yalnız `surface_rationale` ile |
| Regülasyon (Bölüm 18) | Çocuk verisi, abonelik iptal kuralları, mağaza politikaları | EU Data Act switching (12 Eylül 2025), DPA, SOC 2 / ISO 27001, AI Act deployer yükümlülükleri | Dizin politikaları, prompt injection, veri kullanmama taahhüdü |
| Paid kanal (Bölüm 14) | Meta, Apple Ads; `start_after: K7` (organik tutma kanıtı) | LinkedIn TLA, yüksek niyetli arama, retargeting; `start_after: F6` | Neredeyse yok; geliştirici içeriği ve entegrasyon ortaklığı; `start_after: F6` |
| Destek (14.8) | Self-servis yardım, iptal ve iade yanıtları | Onboarding hizmeti, SLA, güvenlik soruları | Doküman, issue takibi, topluluk |
| Müşteri başarısı (14.8) | Yok (lifecycle e-posta ve push ile) | Sağlık skoru, QBR, expansion (NRR motoru) | Kurumsal hesaplarda kullanım raporu; diğerlerinde yok |
| Yerelleştirme (12.8) | Mağaza locale + uygulama içi metin | Uygulama + yasal metin + satış materyali | Tool açıklaması + doküman |
| Ürün içi içerik (10.11) | Varsa (habit, içerik ağırlıklı) | Şablon ve örnek veri | Örnek prompt ve tarifler |
| Sunset (15.8) | Mağazadan kaldırma, iade, veri silme | Sözleşme feshi, veri taşınabilirliği (EU Data Act), müşteri bildirimi | Dizinden kaldırma, bağlantı kapatma, deprecation notu |
| Varsayılan `surfaces` | `[ios]` | `[web]` | `[tool]` + `web`; `tool_hosts` dolu |
| Varsayılan `monetization` | `iap-sub` (+ `hybrid-credit`) | `seat+usage` | `usage` |
| Varsayılan `motion` | `self-serve` (sabit) | S5'e göre | S5'e göre; çoğunlukla `self-serve` |

**H bindirmesi ve kapsam dışı**

| Durum | Kural |
|---|---|
| H (`payer: both`) | Tip profili geçerli kalır; ödeme ve huni satırları ikiye bölünür: bireysel huni self-serve, organizasyon hunisi B kurallarıyla (ayrıntı 3.5) |
| Mobil oyun | Profil yok; S1 çıkışı, z2o-game-3d |
| Yalıtılmış kapsam | Profil yok; S1b çıkışı, kendi dizininde ayrı oturum |

### 3.3 Yüzey kararı: mobil, web, tool

**"Ne zaman mobil yapılmaz" testi (sentez, tool §10).** Test S6'da uygulanır; 5 sorunun her biri evet/hayır:

| # | Soru | Evet ise anlamı |
|---|---|---|
| a | Kullanım masaüstünde ya da bir iş akışının içinde mi? | B2B SaaS ve geliştirici aracı deseni |
| b | Değer başka bir host içinde mi teslim ediliyor (tarayıcı, IDE, Slack, Claude, ChatGPT)? | T deseni |
| c | Günlük alışkanlık ve push gereksiz mi? | Mobilin tutundurma avantajı kullanılmıyor |
| d | Ödeme web'de ve dijital mi? | Mağaza komisyonu ve IAP zorunluluğu gereksiz yük |
| e | Birincil kullanıcı bir agent mı (API/MCP)? | Arayüz ikincil |

| Dal | Varsayılan | Mobil koşulu |
|---|---|---|
| C | 0-1 evet → `[ios]`, Android ikinci aşama ("iOS öder", v1 §8.6; Türkiye'ye özgü abonelik dönüşüm verisi yok, v1'de "doğrulanmalı" notu korunur). 2+ evet → `[web]` + mobil companion değerlendirmesi | Varsayılan mobil |
| B | `[web]` | Yalnız `surface_rationale` doluysa (saha kullanımı, onay akışı, bildirim, aktivasyon olayının mobilde olması) |
| T | `[tool]` + `web` (doküman, hesap, ödeme); host listesi `tool_hosts` | Yalnız `surface_rationale` doluysa |

Testin "2+ evet" eşiği sentezdir, kalibrasyon örnekleriyle (3.6) kontrol edilir; karar insan onayındadır.

**Ne zaman mobil yapılır (sentez):** günlük alışkanlık + push, sensör/kamera/konum, on-device AI ile çevrimdışı kullanım, consumer abonelik. **Ne zaman tool-first (sentez):** ürün bir aksiyon ya da veri kaynağıdır, kullanıcı zaten başka bir yüzeyde çalışır, ICP geliştirici ya da bilgi çalışanıdır. Sıra: önce remote MCP + CLI/API, sonra host başına ince eklenti (Claude plugin, ChatGPT plugin, VS Code/Open VSX, Raycast, Slack).

**App Store 4.2 (web sarmalayıcı).** Apple metni: app "repackaged website" ötesine geçmeli; "not particularly useful, unique, or 'app-like'" ise "doesn't belong on the App Store" ([App Store Review Guidelines](https://developer.apple.com/app-store/review/guidelines/); düzeltildi: metin "reddedilir" değil "doesn't belong" diyor). Kural: native değer (bildirim, widget, App Intent, on-device AI) yoksa mobil app yapılmaz, web kalınır.

**PWA sınırları.** iOS'ta Web Push 16.4'ten beri yalnız ana ekrana eklenen web app'te çalışır; iOS 26'da ana ekrana eklenen sitenin varsayılan olarak web app açılması ve AB'deki push durumu ikincil kaynaklıdır ([Apfeltalk](https://www.apfeltalk.de/magazin/news/safari-aenderungen-bei-ios-26-gehen-ueber-die-adressleiste-hinaus/), [MacTrast](https://www.mactrast.com/2024/03/apple-decides-not-to-disable-home-screen-web-apps-in-the-eu/amp/); doğrulanmadı). Kural bu belirsizliğe dayanmaz: doğrulama aşaması ve B için PWA yeterli olabilir; tutundurma push'a dayanıyorsa native seçilir.

### 3.4 GTM hareketi

**ACV'ye göre aday hareket (S5).** Eşikler Christoph Janz çerçevesinden türetilmiş sezgisel değerlerdir ([Janz özeti](https://bmannconsulting.com/build-100m-business/), [Growth Unhinged](https://www.growthunhinged.com/p/startups-become-what-they-hunt); sentez, kendi CAC ile doğrulanır). Bu yüzden S5 cevabı `motion` alanına **aday** olarak yazılır; kesin hareket K2'de (Bölüm 8) insan onayıyla seçilir.

| ACV bandı | Aday `motion` | Ürünün rolü | Açılan kulvar |
|---|---|---|---|
| < 1-2 bin USD/yıl | `self-serve` | Tek başına satar; düşük CAC şart | Yok |
| 2-25 bin USD/yıl | `plg+sales` | Ürün kazanır, PQL'e insan dokunur | Satış hattı `start_after: F2` (14.5) |
| 25 bin+ USD/yıl | `sales-led` | Ürün demo ve POC aracıdır | Satış hattı ve güvenlik anketi kütüphanesi `start_after: F2`, SOC 2 Type I kararı F2 (18.5) |
| C (her fiyat) | `self-serve` | Kullanıcı = alıcı | Yok; `sales-led` C ile yasak (TK) |

**Harekete göre retention farkı.** CY2025 B2B SaaS medyan GRR: sales-led %88, hybrid %80, PLG %79; tüm örneklemde medyan GRR %84, NRR %102 (n=342, GRR satırları n=226; [Aleph x Benchmarkit 2026](https://www.getaleph.com/answers/gross-revenue-retention-saas-2026); doğrulandı). ACV kırılımı (50-100 bin USD'de %91, 5 bin altında %80) aynı kaynakta geçer ama bağımsız turda ayrıca teyit edilmedi (doğrulanmadı). Kural: saf PLG düşük ACV'de churn öder; PLG seçildiyse yıllık plan ve workspace genişlemesi planlanır.

**AI ürünlerinde fiyat noktası uyarısı.** AI-native ürünlerde fiyata göre medyan GRR: aylık 250 USD üstü %70, 50-249 USD %45, 50 USD altı %23 ([ChartMogul "The AI churn wave", Aralık 2025](https://chartmogul.com/reports/saas-retention-the-ai-churn-wave/); doğrulandı, kova başına yaklaşık 50 şirket, yönsel). Kural: AI özellikli ürün aylık 50 USD altındaysa (C dahil) S5 uyarısı yazılır; F2 monetizasyon hipotezi yıllık plan, ekip katmanı ya da upmarket seçeneğini değerlendirir. Uyarı tipi değiştirmez.

**Diğer hareket verileri.**

| Bulgu | Kullanım | Etiket |
|---|---|---|
| AI şirketlerinin yarısı forward-deployed engineering'i (FDE) kalıcı GTM hareketi olarak büyütmeyi planlıyor; %38'i FDE'yi öncelikle gelir rolü olarak kullanıyor ([ICONIQ State of AI 2026](https://www.iconiq.com/growth/reports/state-of-ai-2026)) | `sales-led` AI üründe POC'yi FDE yürütür; maliyeti platform ücretine girer | doğrulandı |
| Şirketlerin %23'ünde free-to-paid dönüşümünü sales sahipleniyor; upsell'lerin %58'i sales + CS ([ProductLed, 2022 verisi](https://productled.com/blog/product-led-growth-benchmarks)) | Yalnız yön: `plg+sales`'te PQL'ler AE/CS'e gider; eşik olarak kullanılmaz | doğrulanmadı (eski veri) |
| Kazanan vendor'un %95'i alıcının Day One listesinde; ilk vendor teması yolculuğun %61'inde ([6sense](https://6sense.com/report/buyer-experience/)) | B'de keşif ve GEO yatırımının gerekçesi (6.3 Day One testi) | doğrulandı |

### 3.5 Hibrit ve prosumer kuralları

H, bireysel plan ile organizasyon planının aynı üründe birlikte satılmasıdır (`payer: both`). Prosumer ayrı bir dal değildir; iki ödeme hunisini birleştiren bayraktır.

**Apple kuralları (3.1.3).** Kaynak: [App Store Review Guidelines, son güncelleme 8 Haziran 2026](https://developer.apple.com/app-store/review/guidelines/) (doğrulandı).

| Kural | Metin özeti | Playbook kararı |
|---|---|---|
| 3.1.3(c) Enterprise | App yalnız organizasyonlara ya da gruplara, çalışanları veya öğrencileri için doğrudan satılıyorsa, önceden satın alınmış abonelik ya da içeriğe IAP'siz erişim verilebilir; consumer, tek kullanıcı ya da aile satışı IAP kullanır | B (`payer: org`): satış web/sözleşme ile, mobil app yalnız erişim istemcisi; C paywall bölümleri devre dışı |
| 3.1.3(b) Multiplatform | Web'de alınan abonelik app'te kullanılabilir, ancak aynı öğeler app içinde IAP olarak da sunulmalı | H mobilde: bireysel plan IAP ile de sunulur; takım planı web'den |
| Custom Apps | App Store Connect'te özel dağıtım, Apple Business/School Manager organizasyon ID'sine; Apple incelemesi yine var ([Apple Developer](https://developer.apple.com/custom-apps/)) | Tek müşteriye özel ya da beyaz etiket mobil app için ASO yapılmaz; Custom App yolu seçenek olarak değerlendirilir (bağımsız turda açılmadı, doğrulanmadı) |

**H huni kuralları**

| Huni | Kurallar | Uygulandığı bölümler |
|---|---|---|
| Bireysel | Self-serve. Yüzey mobilse C paywall ve ASO kuralları, `iap-sub`; yüzey web ise web checkout | 10.3-10.5, 12.1, 16.2-16.4 |
| Organizasyon | B kuralları: workspace daveti, aktivasyon, PQL, seat/credit fiyatı, web ya da sözleşme ödemesi | 10.5, 14.5, 16.3, 16.7 |
| Ölçüm | Pazartesi tablosu iki bloklu (bireysel ve organizasyon); kuzey metrikleri bloklar arasında toplanmaz | 15.1 |

**Tip başına H yorumu**

| Durum | Sonuç |
|---|---|
| C + `payer: both` | Bireysel huni C kurallarıyla; takım planı web'den B hunisiyle (ör. aile dışı ekip paylaşımı olan üretkenlik app'i) |
| B + `payer: both` | Organizasyon hunisi ana huni; bireysel self-serve plan giriş kapısı (PLG). Bireysel plan mobilde satılıyorsa 3.1.3(b) gereği IAP |
| T + `payer: both` | Bireysel huni self-serve `usage`; organizasyon hunisi B kuralları (admin RBAC, sözleşme). C paywall kuralları uygulanmaz (mobil yüzey yoksa) |
| T + `payer: self` | H değildir; tek self-serve usage hunisi. C paywall ve B PQL kuralları uygulanmaz (RT 7) |

**Dizin içi ödeme.** ChatGPT plugin'lerinde dijital ürün, abonelik, token/kredi satışı ve upgrade tanıtımı yasaktır; ticaret yalnız fiziksel ürün içindir ([OpenAI submission guidelines](https://developers.openai.com/apps-sdk/app-submission-guidelines); doğrulandı). Claude connector'ında harici abonelik kapısının politika durumu açık değildir (tool açık soru 1; doğrulanmadı). Kural: T ve H'nin tool yüzeyinde ödeme her zaman harici web checkout ile alınır; dizin içinde satış ve upgrade tanıtımı tasarlanmaz.

### 3.6 Tutarlılık kontrolü

TK, F0 sonunda (son soru S9'dan sonra, K0 paketinden önce) `state.json` üzerinde deterministik çalışır. Girdi yalnız `product.*`, `mode`, `data_mode`, `markets` ve `brand.entity` alanlarıdır; agent yorum eklemez. Yasak satır K0 sonucunu `netleştir` yapar ve ilgili soru yeniden sorulur; uyarı satırı K0 paketine gerekçe alanıyla girer, karar insandadır. Tabloyu `tk_check.py` (`slot:consistency_check`) uygular; script çalışmazsa `specialist` kademesi tabloyu satır satır uygular ve her satırın sonucunu (PASS / FAIL / uyarı) `F0/00-sinif.md`'ye yazar.

**Yasak kombinasyonlar**

| Kimlik | Koşul | Neden | Yeniden sorulacak soru |
|---|---|---|---|
| TK-Y1 | `type` boş | S2=c sonrası öneri seçilmedi | S2 (öneriyle) |
| TK-Y2 | `type=T` ∧ `surfaces` içinde `ios` ya da `android` var ∧ `surface_rationale` boş | T'de mobil varsayılan değil (3.3) | S6 |
| TK-Y3 | `type=B` ∧ `payer=org` ∧ `monetization` içinde `iap-sub` | 3.1.3(c): organizasyona satışta IAP gerekmez; web/sözleşme | S7 |
| TK-Y4 | `hybrid=true` ∧ `payer≠both` ya da `payer=both` ∧ `hybrid=false` | H yalnız `payer: both`'tan türer | S3 |
| TK-Y5 | `monetization` içinde `iap-sub` ∧ `surfaces` mobil içermiyor | IAP yalnız mağaza app'inde var | S6 ya da S7 |
| TK-Y6 | `motion=sales-led` ∧ `type=C` | Consumer'da satış hattı yok | S5 ya da S2 |
| TK-Y7 | `type=B` ∧ `surfaces` içinde mobil var ∧ `surface_rationale` boş | B'de mobil ikincil istemci, gerekçe zorunlu | S6 |
| TK-Y8 | `mode=B` ∧ (`data_mode` boş ya da G0 kanıtı `F0/00-sinif.md`'de yok) | Mod B salt-okuma kanıtı olmadan F1-B'ye girmez | G0 |
| TK-Y9 | `type=T` ∧ `surfaces` içinde `tool` yok ya da `tool_hosts` boş | T'nin tanımı başka host'ta teslimdir | S4 |
| TK-Y10 | `brand.entity` boş | Kural paketi çağrılamaz (21.6) | S10 |

**Uyarı kombinasyonları**

| Kimlik | Koşul | K0 paketine yazılan gerekçe sorusu |
|---|---|---|
| TK-U1 | `type=C` ∧ `surfaces=[web]` | Abonelik hunisi varsayımları (paywall, trial, ASO) yeniden kontrol edildi mi? `web-sub` seçildi mi? |
| TK-U2 | `type=T` ∧ `payer=self` ∧ `motion≠self-serve` | Kendi cebinden ödeyen kullanıcıya satış hattı neden gerekli? |
| TK-U3 | `acv_band` aylık < 50 USD bandında ∧ ürün AI özellikli (`F0/00-sinif.md` S5 gerekçesinde beyan edilir) | "Trial gibi churn" riski (3.4); yıllık plan, ekip katmanı ya da upmarket F2'de değerlendirilecek mi? |
| TK-U4 | `type=C` ∧ `retention=habit` ∧ `surfaces` mobil içermiyor | Alışkanlık push'a dayanıyorsa web yüzeyi yeterli mi (3.3 PWA sınırları)? |
| TK-U5 | `monetization` içinde `outcome-addon` | Sonuç ölçülebilir, atfedilebilir ve sözleşmede tanımlı mı (Bölüm 16)? |
| TK-U6 | `type=B` ∧ `motion=self-serve` ∧ `acv_band` 25 bin+ | Yüksek ACV'de satış temassız kapanabilir mi? |
| TK-U7 | `surfaces` içinde `tool:chatgpt` var | ChatGPT dizininde dijital satış ve upgrade tanıtımı yok; ödeme harici web checkout olarak tasarlandı mı (3.5)? |

**Kalibrasyon örnekleri (elle kontrol edilecek; RT 7 doğrulaması ve Gün 60 kill switch'i: bir C ve bir T örneği ağaçtan tutarlı çıktı vermeli).**

| Örnek | Yol | Beklenen çıktı | Beklenen TK |
|---|---|---|---|
| acme-sleep (yayında) | S1b hayır, S1 hayır, S0 b → G0 + `data_mode: manuel`; S4 a, S2 a, S3 self, S5 C bandı, S6 0-1 evet, S7 `iap-sub`, S8 a | `mode: B`, `type: C`, `surfaces: [ios]`, `monetization: [iap-sub]`, `retention: habit`, `motion: self-serve`, `hybrid: false` | Yasak yok; AI özellikliyse ve aylık < 50 USD ise TK-U3 |
| Bir MCP aracı | S0 a; S4 b, S2 persona "geliştirici", S3 self, S5 a, S6 b ve e evet, S7 `usage` | `mode: A`, `type: T`, `payer: self`, `hybrid: false`, `surfaces: [tool:claude, tool:chatgpt, web]`, `motion: self-serve` | Yasak yok; `tool:chatgpt` varsa TK-U7 kontrolü (ödeme web) |
| Bir B2B web app | S0 a; S4 a, S2 b, S3 org, S5 b, S6 a ve d evet, S7 `seat+usage`, S8 b | `type: B`, `surfaces: [web]`, `motion: plg+sales`, `retention: workflow` | Yasak yok |
| Prosumer üretkenlik app'i | S4 a, S2 a, S3 both, S6 0-1 evet, S7 `iap-sub` + `seat+usage` | `type: C`, `hybrid: true`, `surfaces: [ios, web]` | Yasak yok; Pazartesi tablosu iki blok (3.5) |
| Hatalı giriş örneği | S4 b (T), S6'da mobil seçildi, gerekçe yok | `type: T`, `surfaces: [ios]` | TK-Y2 ve TK-Y9 → K0 `netleştir`, S4 ve S6 yeniden sorulur |

Kalibrasyon sonuçları ve S6 "2+ evet" eşiği ilk gerçek koşulardan sonra güncellenir; güncelleme `gates/K0.md` değişikliği olduğu için `criteria_source.sha256` yeniden türetilir (bkz. Bölüm 4.3).
