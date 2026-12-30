## 11. F5 Mimari ve geliştirme

2026'nın app mimarisi "tek LLM çağrısı + bulut" değil, AI-native hibrit: değer başı maliyete göre on-device, ucuz bulut modeli ve pahalı model arasında yönlendirme; cihazda tutulan local-first state; işletim sistemi ajanlarına (Siri, Gemini) ve ChatGPT, Claude gibi asistanlara açılan agentic yüzeyler; kullanıcı verisinin hendek olarak biriktirilmesi. Mimari kararların her biri aynı anda maliyet, gecikme ve gizlilik kararıdır; üçü de ürün deneyiminin parçasıdır (v1 §4 girişi). Geliştirme hedefi "tam ürün" değil, 8 haftada pazara çıkan tek etkileşimli bir ürün ve ondan sonra günde bir test (v1 §5 girişi).

F5'in çıktısı çalışan build, ölçülen aktivasyon event'i ve yeşil güvenlik raporudur. Faz kapısı K5 BUILD'dir (11.13). Girdi F4'ün onaylı PRD'si (EARS kabul ölçütleri), onboarding akışı, `tokens.json` ve erişilebilirlik matrisidir (bkz. Bölüm 10).

**Faz ortak kuralları**

| # | Kural | Kaynak |
|---|---|---|
| 1 | Core action UI'dan bağımsız bir domain servisi olarak yazılır; App Intent, AppFunction ve MCP tool bu servisin ince adaptörleridir (11.1) | tool §9 (sentez), v1 §4.4 ile tutarlı |
| 2 | Aktivasyon event'i ve dal event seti ilk commit'te kurulur; K5 bu event'in test panelinde uçtan uca görünmesini ister (11.8) | v1 §4.8, §12.1 |
| 3 | Agent geliştirme kuralları (11.6) her dalda geçerli: EARS kabul ölçütü, `features.json`, oturum başına tek feature, yeni bağımlılık kapısı, güvenlik taraması kapısı | ops §2, §6 |
| 4 | Build işi sıkı bağımlıdır: tek agent ve sıralı görev; paralel fan-out yalnız bağımsız işte (rakip SDK taraması, dizin listeleme metni varyantları) | [Anthropic Engineering](https://www.anthropic.com/engineering/multi-agent-research-system) |
| 5 | Repo ve ortam kanıtı (hangi repo, hangi branch, hangi mağaza hesabı, hangi bundle ID) G0'dır; hook, izin ve CI yapılandırması G4'tür; deploy ve push G2 onay paketiyle insan tarafından yapılır; mağaza binary'si ve T dizin başvuruları G1 paketiyle insan tarafından gönderilir | 4.4, insan kararı {date} |
| 6 | Kod adımları app'in kod reposunda koşar, artefaktlar `{artifact_root}/<slug>/F5/` altına yazılır; repo ile artefakt klasörü arasında oturum değişirse devir kaydı yazılır (bkz. 0.6) | RT 3 |
| 7 | Bütçe: LLM API, altyapı aboneliği ve ücretli araç `tooling` kovasıdır ve `budget.py` ile global aylık tavana sayılır; geliştirici hesapları `legal_registration` kovasıdır (bkz. 4.8) | Karar 12 |

**Dal özeti**

| Konu | Dal C | Dal B | Dal T |
|---|---|---|---|
| Birincil yüzey | iOS native (Android ikinci aşama) | Web app; mobil yalnız açık gerekçeyle | Remote MCP sunucusu + host başına ince eklenti |
| Aktivasyon event'i | `first_meaningful_action` | `activated` | `tool_call` (başarılı) |
| Ödeme | IAP abonelik (StoreKit 2, Play Billing) + abonelik aracı | Stripe abonelik + usage, sözleşme faturası | Stripe meter (usage), gerekirse abonelik tabanı |
| AI maliyet kalemi | Kullanıcı başı LLM maliyeti (11.3) | AI brüt marjı rapor kalemi | Action başı marj (K8 T) |
| F5'e özgü kulvar | Yok | Yok (satış kulvarı F2'den, bkz. 14.5) | Dizin başvuruları F5 başında (`start_after: F5 başı`, bkz. 12.3) |

### 11.1 Referans mimari

**Ortak.** v1 §4.1'deki gömülü diyagram ("4 katman, 12 bileşen") metinde yoktur; aşağıdaki diyagram v1 §4.1 açıklama cümlesinden ve core action + 3 adaptör sentezinden (tool §9, sentez) yeniden çizildi. Bileşen adları sentezdir; dal görünümleri altta.

```mermaid
flowchart TB
  subgraph H["Dış çağıranlar"]
    SIRI["Siri / Spotlight"]
    GEM["Gemini"]
    ASIST["Claude, ChatGPT, IDE"]
  end
  subgraph L1["Katman 1: Yüzey"]
    UI["1. Native UI / web UI"]
    ODM["2. On-device model<br/>Foundation Models, Gemini Nano"]
    LFS["3. Local-first state<br/>SQLite + sync"]
  end
  subgraph L2["Katman 2: Core action ve adaptörler"]
    CORE["4. Core action domain servisi<br/>UI'dan bağımsız"]
    AIN["5. App Intent (iOS)"]
    AFN["6. AppFunction (Android)"]
    MCPT["7. MCP tool (remote, stateless)"]
  end
  subgraph L3["Katman 3: Zeka ve backend"]
    ROUTER["8. Model yönlendirici<br/>değer etiketi, prompt cache, kota"]
    LLM["9. Bulut LLM<br/>ucuz / orta / üst"]
    BE["10. Backend<br/>auth, Postgres, RLS, sync"]
  end
  subgraph L4["Katman 4: Büyüme altyapısı"]
    EVT["11. Event ve analitik<br/>Firebase / PostHog, Meta SDK, MMP"]
    PAY["12. Abonelik ve ödeme<br/>RevenueCat / Superwall, Stripe meter"]
  end
  SIRI --> AIN
  GEM --> AFN
  ASIST --> MCPT
  UI --> CORE
  AIN --> CORE
  AFN --> CORE
  MCPT --> CORE
  CORE --> ODM
  CORE --> ROUTER
  ROUTER --> LLM
  CORE <--> LFS
  LFS <--> BE
  CORE --> EVT
  PAY --> EVT
  PAY --> ROUTER
  EVT --> MON["Pazartesi tablosu (15.1)"]
```

Ücretsiz kullanıcı cihazda ve ucuz modelde kalır, ödeme anı ve kritik çıktı üst modele gider; her katman event ve gelir sinyalini büyüme altyapısına besler, app'in core action'ı Siri, Gemini ve ChatGPT'den de çağrılabilir (v1 §4.1). Ödeme bileşeninden yönlendiriciye giden ok, "ödeyen kullanıcı orta model" kuralının (11.3) mimarideki karşılığıdır.

**Dal C.** Katmanların hepsi kullanılır. Bileşen 2 ve 3 alışkanlık ürününde offline deneyimin gerekçesidir (11.5). Bileşen 5 ilk sürümde, 6 Android aşamasında, 7 opsiyoneldir (consumer app için de Claude connector mümkündür, [Claude docs](https://claude.com/docs/connectors/building/submission)).

**Dal B.** Katman 1 web UI'dır; bileşen 2 genellikle yoktur. Backend'e organizasyon (tenant) sınırı, rol bazlı erişim ve denetim kaydı eklenir (sentez; ayrıntı 11.9 ve 18.5). Bileşen 7, iş host'larındaki (Slack, M365, HubSpot) entegrasyonun ortak çekirdeğidir.

**Dal T.** Katman 1 ürünün kendisi değil, host'tur (Claude, ChatGPT, IDE, tarayıcı). Ürün katman 2 ve 3'tür: remote MCP sunucusu birincil yüzeydir, web yalnız doküman, hesap ve ödeme içindir. Bileşen 12, her tool çağrısında meter event yazar (11.7).

### 11.2 On-device AI

**Ortak.** v1 §4.2 tablosu aynen korunur.

| Platform | Model ve limit | Yetenek | Maliyet | Kaynak |
| --- | --- | --- | --- | --- |
| iOS 26 (Foundation Models framework) | \~3B parametre, 4.096 token oturum bağlamı; 15 dil | Guided generation (@Generable), tool calling, adapter | Sıfır çıkarım maliyeti | [Apple ML](https://machinelearning.apple.com/research/apple-foundation-models-2025-updates), [Apple Docs](https://developer.apple.com/documentation/foundationmodels/managing-the-context-window.md) |
| iOS 27 (WWDC 2026) | AFM 3 Core 3B; AFM 3 Core Advanced 20B sparse (üst seviye cihaz); görsel girdi; LanguageModel protokolü ile aynı Swift API'den sunucu modeli | Private Cloud Compute 32K bağlam; DynamicProfile ile agentic akış; ToolCallingMode | PCC, 2 milyon ilk indirme altındaki geliştiriciye bulut API maliyetsiz (entitlement ve günlük kullanıcı limiti var) | [WWDC26 241](https://developer.apple.com/videos/play/wwdc2026/241), [Apple ML](https://machinelearning.apple.com/research/introducing-third-generation-of-apple-foundation-models) |
| Android (ML Kit GenAI, Gemini Nano) | nano-v3 Pixel 9/10 ve Galaxy S26, nano-v4 Pixel 11; yalnız ön planda, uygulama başına kota | Prompt, özetleme, yeniden yazma, görsel betimleme; Firebase AI Logic Hybrid ile bulut Gemini'ye otomatik fallback | API çağrısı başına sunucu maliyeti yok | [ML Kit GenAI](https://developers.google.com/ml-kit/genai), [AICore](https://developer.android.com/ai/aicore) |

Kural: Onboarding kişiselleştirme, kısa özet, duygu durumu sınıflandırma, günlük mesaj üretimi gibi düşük karmaşıklıklı işleri on-device'a al; bulut, uzun bağlam ve çok adımlı akıl yürütme için. iOS 27 bağlam boyutu cihaza göre değişebilir (doğrulanmadı).

**Dal C.** Kural aynen uygulanır; ücretsiz katmanın maliyeti on-device ile sıfıra yaklaşır.

**Dal B.** On-device yalnız mobil companion varsa ve veri cihazdan çıkmaması gereken işlerde (saha notu özeti, sınıflandırma) değerlendirilir; web ürününde bu katman yoktur (sentez).

**Dal T.** On-device katmanı ürünün değil host'un konusudur; akıl yürütmeyi host modeli yapar, tool deterministik veri ve aksiyon döner. Tool içinde LLM çağrısı varsa 11.3 kuralları geçerli.

### 11.3 Bulut LLM fiyatları ve yönlendirme

**Ortak.** v1 §4.3 tablosu ve hesap aynen korunur.

| Katman | Model | Girdi | Çıktı | Cache okuma | Not |
| --- | --- | --- | --- | --- | --- |
| Ucuz (varsayılan) | Claude Haiku 5.5 | 0,10 | 0,50 | 0,01 | 100K üstü prompt'ta 0,50 / 2,50 |
| Ucuz (varsayılan) | gpt-6-luna | 0,10 | 0,50 | 0,01 | OpenAI'nin en ucuz metin modeli |
| Ucuz (varsayılan) | Gemini 3.5 Flash-Lite | 0,30 | 2,50 | 0,03 | Flash ailesinde ücretsiz katman var |
| Orta | Claude Sonnet 5.5 | 2,00 | 10,00 | 0,10 |  |
| Orta | gpt-6.1-sol | 2,00 | 10,00 | 0,10 |  |
| Orta | Gemini 3.8 Flash | 0,75 | 3,75 | 0,075 | 1 Ocak 2027'den itibaren 1,50 / 7,50 |
| Üst | Claude Opus 5.5 | 4,00 | 20,00 | 0,20 |  |
| Üst | Gemini 4 Argon | 2,00 | 10,00 | 0,10 | 1 Aralık 2026'dan itibaren 4,00 / 20,00 |
| Üst | gpt-6-astra | 10,00 | 50,00 | 1,00 |  |

Birim: USD / 1 milyon token, Ekim 2026, resmi fiyat sayfaları. Kaynaklar: [Anthropic](https://platform.claude.com/docs/en/about-claude/pricing), [OpenAI](https://developers.openai.com/api/docs/pricing), [Google](https://ai.google.dev/gemini-api/docs/pricing). Üç sağlayıcıda da batch %50 indirimli; Anthropic'te cache okuma girdi fiyatının %5-10'u.

Kullanıcı başı maliyet örneği (örnek hesap): ayda 30 oturum, oturum başına 500 girdi + 200 çıktı token. Haiku 5.5 veya gpt-6-luna ile 30 × (500 × 0,10 + 200 × 0,50) / 1.000.000 ≈ 0,005 USD/kullanıcı/ay; Sonnet 5.5 ile aynı hesap ≈ 0,09 USD. Aylık 10 USD abonelikte maliyet %1'in altında kalır; sorun model fiyatı değil, uzun bağlam ve sınırsız kullanım. Yönlendirme kuralı: her isteğe değer etiketi ver (ücretsiz kullanıcı → on-device veya ucuz; ödeyen → orta; ödeme anı ve kritik çıktı → üst), prompt cache zorunlu, en çok kullanan %5'e kota (a16z: gelir kaybı küçük, maliyet düşüşü büyük, [kaynak](https://a16z.com/questioning-margins-is-a-boring-cliche)). Google'ın açıkladığı zamlara göre bütçeyi yüksek rakamla yap.

Fiyatlar hızlı değişir: F5'te `F5/ai-yonlendirme.md` yazılırken üç sayfa yeniden okunur ve tarih yazılır; tablo Ek G'de güncellenir.

**Dal C.** Kural aynen. Kota ve değer etiketi paywall kurgusuyla birlikte tasarlanır (bkz. 16.2).

**Dal B.** AI brüt marjı rapor kalemidir: AI ürün brüt marjı 2025'te %45, 2026 projeksiyonu %53 ([ICONIQ](https://www.iconiq.com/growth/reports/state-of-ai-2026), doğrulandı); AI-native şirketlerin brüt marjı B2B SaaS'tan yaklaşık 5 puan düşük ([Growth Unhinged](https://www.growthunhinged.com/p/2025-saas-benchmarks-report), doğrulandı). Karar kuralı (sentez, eşik ilk B ürününde kalibre edilir): hesaplanan brüt marj %50'nin altındaysa fiyat modeline credit ya da usage katmanı eklenir (bkz. 16.5). Model yönlendirme maliyeti müşteri ya da workspace başına ölçülür; hesap `F5/ai-yonlendirme.md`'de, rapor satırı F9 tablosunda.

**Dal T.** Çoğu tool akıl yürütmeyi host'a bırakır ve LLM maliyeti taşımaz. Tool içinde LLM çağrısı varsa maliyet tool çağrısı başına hesaplanır ve meter event'iyle aynı kayda yazılır; K8 T ölçütü "action başı marj pozitif" bu hesaba dayanır.

### 11.4 Agentic yüzeyler

**Ortak.** v1 §4.4 tablosu korunur, {date} doğrulamasına göre güncellenir; değişen hücreler Kanıt sütununda işaretli.

| Yüzey | Durum (Ekim 2026) | Ne yapmalı | Kaynak | Kanıt |
| --- | --- | --- | --- | --- |
| Apple Siri / App Intents | SiriKit WWDC26'da kullanımdan kaldırıldı; App Intents üçüncü taraf app'ler için tek yol; Spotlight semantic index, ekran içi aksiyonlar | Core action'ı App Intent olarak tanımla; Siri'den "nefes seansı başlat" çalışsın | [MacRumors](https://www.macrumors.com/2026/06/09/apple-outlines-major-ai-and-developer-tool-updates/) | v1, korunur |
| Apple ve MCP | iOS 27'de üçüncü taraf app'ler için sistem düzeyi MCP iddiası tek ikincil kaynakta (doğrulanmadı); Xcode tarafında MCP entegrasyonu var | App Intents ana yol kalır; sistem MCP'si plana alınmaz | [MacG](https://www.macg.co/intelligence-artificielle/2025/09/intelligences-artificielles-apple-pourrait-ajouter-le-protocole-mcp-au-framework-maison-app-intents-303893) | yeni, düşük güven |
| Android AppFunctions / Gemini | Jetpack `appfunctions` 1.0.0-alpha13 (7 Ekim 2026), stabil, RC ya da beta yok; Gemini entegrasyonu Mayıs 2026 itibarıyla güvenilir test kullanıcılarıyla private preview; Android 17 yayında | AppFunction şemasını hazırla; trafik bekleme | [Android releases](https://developer.android.com/jetpack/androidx/releases/appfunctions), [AppFunctions](https://developer.android.com/ai/appfunctions) | düzeltildi (v1: "beta ABD ve Kore") |
| ChatGPT plugin (Apps SDK, MCP tabanlı) | Dizin ChatGPT ve Codex'te ortak ("universal directory"); app dizininin Plugin Directory'ye taşınma tarihi 9 Temmuz 2026 (doğrulanmadı); ticaret yalnız fiziksel ürün; dijital ürün, abonelik, token ve kredi satışı, plan göstermek, abonelik başlatmak ve upgrade tanıtmak yasak; yalnız doğrulanmış birey ya da organizasyon gönderebilir, dolu demo hesabı şart | Ücretli kullanıcı için "mevcut hesabını bağla" yüzeyi; edinim hunisi değil, kullanım ve tutundurma kanalı; gelir bekleme | [OpenAI guidelines](https://developers.openai.com/apps-sdk/app-submission-guidelines), [OpenAI monetization](https://developers.openai.com/plugins/build/monetization) | düzeltildi (v1: "ChatGPT Apps", ~300 entegrasyon satırı kaldırıldı) |
| Claude connector / plugin | Tek portal (claude.ai/directory/manage), herhangi bir ücretli Claude planı; remote MCP ya da MCP App; yerel MCPB paketi kabul edilmiyor; skill yalnız plugin içinde; her tool'da `title` + `readOnlyHint`/`destructiveHint`; kimlik doğrulamalı serviste OAuth 2.0; varsayılan listeleme Community; yüksek faydalı listelemeler otomatik olarak Verified incelemeye alınır (başvuru yok), Verified etiketi reviewer her tool'u test ettikten sonra verilir; dizinde satış yok | Aynı MCP sunucusunu connector olarak, iş akışını plugin olarak listele; gelir dizin dışında (OAuth + kendi faturalaman) | [Claude submission](https://claude.com/docs/connectors/building/submission), [Verification](https://claude.com/docs/connectors/verification), [Plugin submit](https://claude.com/docs/plugins/submit) | yeni satır, doğrulandı (Verified nüansı düzeltildi) |
| MCP standardı | Aralık 2025'te Linux Foundation altındaki Agentic AI Foundation'a devredildi; 2026-07-28 spesifikasyonu: stateless core, uzantılar (MCP Apps, Tasks), OAuth/OIDC ile hizalı yetkilendirme, resmi deprecation politikası; Tier 1 SDK'lar ayda yaklaşık yarım milyar indirme; MCP Apps (SEP-1865) Final, 26 Ocak 2026'dan beri Claude ve VS Code Insiders, ChatGPT aynı hafta; resmi registry preview, GA (doğrulanmadı) | Core action'ı MCP tool olarak da sun; yeni sunucu 2026-07-28 hedefli ve stateless; uzun iş Tasks uzantısıyla; registry'ye kaydol ama trafik kanalı sayma | [MCP blog](https://blog.modelcontextprotocol.io/tags/protocol/), [MCP Apps](https://blog.modelcontextprotocol.io/posts/2026-01-26-mcp-apps/), [AAIF](https://blog.modelcontextprotocol.io/posts/2025-12-09-mcp-joins-agentic-ai-foundation/), [Registry preview](https://blog.modelcontextprotocol.io/posts/2025-09-08-mcp-registry-preview/) | düzeltildi (v1: "97 milyon+ aylık SDK indirmesi") |

Kural: tek MCP sunucusu Claude, ChatGPT ve IDE'lere hizmet eder; host'lar arası özellik farkları (ör. MCP Apps UI'dan tool çağrısı) test matrisine yazılır. "MCP sunucusu var" farklılaşma değildir (bkz. 2.5); farklılaşma veri ve aksiyon sahipliğidir.

**Dal C.** Sıra: App Intent (iOS ilk sürüm) → AppFunction şeması (Android aşaması) → MCP connector (opsiyonel, kullanım ve tutundurma kanalı). v1 §5.2 Hafta 5 çıktısı.

**Dal B.** İş host'larındaki entegrasyon (Slack, M365 Agent Store, HubSpot, Notion) aynı MCP ya da API çekirdeği üzerine ince eklentidir; listeleme şartları ve inceleme süreleri 12.3 ve 14.6'dadır. Slack ve HubSpot başvurusu aktif kurulum eşiği ister; bu yüzden B'de entegrasyon kodu F5'te, başvuru F6-F8'de yürür.

**Dal T.** Remote MCP sunucusu ürünün kendisidir. Hafta 0 hesap işleri (OpenAI organizasyon doğrulaması, Claude portal hesabı, Chrome geliştirici kaydı, Open VSX yayıncı doğrulaması) F5 başında açılır ve dizin başvuruları `start_after: F5 başı` kulvarında yürür; gönderimi G1 paketiyle insan yapar (12.3). Build checklist'i ilk sprintte: tool `title` ve annotation'ları, OAuth 2.0, dolu test hesabı, gizlilik politikası, destek kontağı.

### 11.5 Backend ve local-first

**Ortak.** v1 §4.5 tablosu ve kuralı aynen korunur.

| Seçenek | Ücretsiz katman | Ücretli giriş | 2-7 kişilik ekip için uygunluk |
| --- | --- | --- | --- |
| [Supabase](https://supabase.com/pricing) | 50 bin MAU, 500 MB DB, 1 hafta boşta kalınca durur | Pro 25 USD/ay (100 bin MAU) | Varsayılan backend: Postgres + auth + RLS |
| [PowerSync](https://powersync.com/pricing) | 2 GB sync/ay, 50 eşzamanlı istemci | Pro 49 USD/ay | Supabase üstüne offline-first SQLite sync; on-device AI'ın offline çalışması için gerekli |
| [Firebase](https://firebase.google.com/pricing) | Firestore 1 GiB, 50 bin okuma/gün, Auth 50 bin MAU | Blaze kullandıkça öde | Dahili offline cache, Firebase AI Logic hibrit Nano/bulut; Meta SDK ile event akışı kolay |
| [Convex](https://www.convex.dev/pricing) | Starter 1-6 geliştirici ücretsiz | Professional 25 USD/geliştirici/ay | Reaktif backend, offline sync motoru yok |
| ElectricSQL | Açık kaynak kalıyor | Electric Cloud kapanıyor (ekip Ağustos 2026'da Databricks'e katıldı) | Küçük ekip için risk; yalnız self-host |

Kural: Offline-first'ün gerekçesi gizlilik değil, deneyim: on-device model offline çalışıyorsa state de cihazda olmalı. En büyük operasyonel risk motor seçimi değil, yanlış yapılandırılmış RLS/Firebase kuralları (AI ile üretilen app'lerin başlıca açığı, bkz. 11.6 ve 11.9).

**Dal C.** Tablo ve kural aynen. `retention=habit` ürünlerde offline-first varsayılan.

**Dal B.** Varsayılan Postgres + RLS; RLS politikası organizasyon sınırını taşır ve her tablo için test edilir (sentez). Offline sync yalnız saha kullanımı gerekçesi varsa.

**Dal T.** 2026-07-28 spesifikasyonunun stateless core'u sıradan HTTP altyapısında ölçeklenir ([MCP blog](https://blog.modelcontextprotocol.io/tags/protocol/)); oturum durumu sunucuda değil backend'de tutulur. Uzun süren iş Tasks uzantısıyla. Offline-first gereksizdir.

### 11.6 Stack ve AI destekli geliştirme kuralları

**Ortak.** v1 §4.6 tablosu aynen korunur.

Web yüzeyi arama trafiği hedefliyorsa stack seçilmeden önce `z2o-os:new-site-seo` yöntemindeki 8 stack kısıtı kontrol edilir.

| Konu | Veri | Karar |
| --- | --- | --- |
| Cross-platform payı | React Native + Flutter, yeni mağaza yayınlarının %7'sinden (2020) %15'ine (2024); 2024'te net gelirin %9'u ([Appfigures](https://appfigures.com/resources/insights/20250307)) | Tek platformla başla (iOS öder); cross-platform ikinci platformu açarken |
| Expo | EAS ücretsiz: ayda 15 iOS + 15 Android build, 1.000 update MAU; Starter 19 USD/ay; Expo UI ile JS'ten SwiftUI/Compose; Expo MCP sunucusu ücretsiz ([Expo](https://expo.dev/pricing), [Expo blog](https://expo.dev/blog/expo-highlights-new-products-and-plans-for-the-future.md)) | RN seçilirse Expo + EAS varsayılan |
| Flutter | Q2 2026 anketi (3.500+ yanıt): memnuniyet %93; Claude Code %32, Cursor %18 ([Flutter](https://flutter.dev/blog/flutter-q2-2026-survey)) | Tasarım ağırlıklı, Android öncelikli ürünlerde |
| AI coding kullanımı | Stack Overflow 2026 (30.903 yanıt): geliştiricilerin %73'ü her gün coding agent kullanıyor; Claude Code %66, Copilot %59; %48 yalnız doğrulayabildiğinde güveniyor ([Stack Overflow](https://survey.stackoverflow.co/2026/ai)) | 2-7 kişilik ekipte AI agent standart; kod inceleme ve test yazılı kural |
| AI üretimi kod riski | Veracode 2025: AI örneklerinin %45'i OWASP Top 10'dan kalıyor; 198 iOS AI app'inin 196'sında yanlış yapılandırma; 38.630 Android AI app'inin %72'sinde hardcoded secret; Lovable CVE-2025-48757 ile 170 app verisi açık ([CSA](https://labs.cloudsecurityalliance.org/research/csa-research-note-ai-codegen-vulnerability-debt-2026)) | Launch öncesi zorunlu: RLS/kural denetimi, secret taraması, bağımlılık doğrulama (önerilen paketlerin %19,7'si yok) |

Düzeltme notu: %19,7 rakamı USENIX Security 2025 makalesinin özetinde değil gövdesindedir (Bölüm 5.1: yaklaşık 2,23 milyon paketin 440.445'i); özette 16 model, 576 bin örnek, 205.474 benzersiz uydurma ad ve uydurma oranı ticari modellerde en az %5,2, açık modellerde %21,7 ([arXiv](https://arxiv.org/abs/2406.10279), [gövde](https://arxiv.org/html/2406.10279v3); düzeltildi). Veracode rakamı birincil bültenle teyitli: 80 görev, 100+ LLM, vakaların %45'inde açık ([Veracode](https://www.veracode.com/press-release/ai-generated-code-poses-major-security-risks-in-nearly-half-of-all-development-tasks-veracode-research-reveals/)).

AI destekli geliştirme kuralları. 1-5 v1 §5.3'ten aynen; 6-12 v2 eki.

1. Coding agent (Claude Code, Cursor vb.) varsayılan araç; her PR insan incelemesinden geçer, çünkü geliştiricilerin %48'i AI çıktısına ancak doğrulayabildiğinde güveniyor (Stack Overflow 2026).
2. Agent'a verilen her görev kabul ölçütü ile başlar: test, lint, tip kontrolü yazılı.
3. Üç zorunlu tarama her build'de: secret taraması (hardcoded anahtar), bağımlılık doğrulama (var olmayan paket halüsinasyonu), backend kural denetimi (Supabase RLS / Firestore rules).
4. "Vibe coding" prototip için; üretim koduna geçiş ancak 3'üncü madde geçildikten sonra.
5. Kod tabanında AGENTS.md / CLAUDE.md benzeri bir talimat dosyası tutulur: stack, event şeması, güvenlik kuralları, kelime reframe listesi (Bölüm 10.3).
6. **EARS kabul ölçütü.** F4 PRD'sindeki her gereksinim EARS kalıbıyla yazılır ve requirements, design, tasks ayrı dosyadır (bkz. 10.1). Format seçimi sentezdir; Kiro'ya atfedilen ayrıntılar yalnız ikincil kaynaktan (doğrulanmadı, [SD Times](https://sdtimes.com/ai/amazon-launches-spec-driven-ai-ide-kiro/)).
7. **`features.json` ve tek feature.** Kapsamdaki her feature JSON listede başta `passes: false` olarak durur; agent yalnız `passes` ve kanıt alanını değiştirir, öğe ekleyemez, silemez. Oturum başına tek feature, commit, `progress.md` notu; oturum başında uçtan uca kontrol; "bitti" uçtan uca testle (tarayıcı otomasyonu, simülatör) kanıtlanır, unit test ya da curl tek başına yetmez ([Anthropic Engineering](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents), doğrulandı). Liste F4 EARS ölçütlerinden script ile türetilir (Karar 6 ile aynı ilke).
8. **Yeni bağımlılık kapısı.** Agent'ın eklediği her paket lockfile diff'inde listelenir; kayıt defterinde var mı, yaşı, indirme sayısı kontrol edilir; yeni bağımlılık insan onayıyla girer (slopsquatting; USENIX 2025).
9. **Güvenlik taraması kapısı.** AI kodu "çalışıyor" diye güvenli sayılmaz (Veracode 2025); tarama sonucu K5 ölçütüdür (11.9).
10. **Planlama derinliği.** Küçük değişiklik doğrudan build; çok dosyalı ya da mimari iş önce spec ve plan (BMAD izlerinin karşılığı, [BMAD](https://github.com/bmad-code-org/BMAD-METHOD); sentez).
11. **Fan-out sınırı.** Çoklu agent sohbete göre yaklaşık 15 kat token harcar ve sıkı bağımlı kodlama işinde zayıftır ([Anthropic Engineering](https://www.anthropic.com/engineering/multi-agent-research-system), doğrulandı); build tek agent, sıralı.
12. **Bağımsız inceleme.** Aynı modelin farklı prompt'la incelemesi gerçek bağımsızlık değildir; kritik kapıda en az bir deterministik kontrol (test, lint, tarama) + ayrı bağlamda inceleme (appb-gate-reviewer ya da `slot:independent_review`). Kod üçüncü taraf bir model sağlayıcısına giderken tek satır `UYARI (dış veri): <repo> → <servis>`.

**Dal C.** Tek platformla başla (iOS öder). 28 Nisan 2026'dan beri App Store Connect'e yüklenen build'ler Xcode 26 ve iOS 26 SDK ile derlenmeli ([Apple](https://developer.apple.com/news/upcoming-requirements/), doğrulandı). Android aşamasında hedef API 36 (11.12). RN seçilirse Expo + EAS; Android native, EAS ve Flutter build hattı envanter boşluğu 13'tür (skillset adayı `app-native-build`).

**Dal B.** Web app varsayılanı; Next.js + auth + Stripe iskeleti için `slot:implementation`. Teknik kalite ölçütü Core Web Vitals: LCP ≤ 2,5 s, INP ≤ 200 ms, CLS ≤ 0,1, 75. yüzdelik, mobil ve masaüstü ayrı ([web.dev](https://web.dev/articles/vitals), doğrulandı).

**Dal T.** TypeScript ya da Python MCP SDK; sunucu 2026-07-28 hedefli ve stateless. Kalite ölçümü `z2o-os:mcp-server-eval` ile (gerçek görevlerde başarı oranı ve tool açıklaması önerileri). Tool açıklaması aynı zamanda listeleme metnidir (prompt-SEO, bkz. 12.3); ada "MCP" ya da "plugin" eklemek ve metadata ile modeli yönlendirmek ChatGPT dizininde yasak ([OpenAI](https://developers.openai.com/apps-sdk/app-submission-guidelines)).

### 11.7 Ödeme ve faturalama uygulaması

**Ortak.** Ödeme kodu her dalda sunucu tarafında doğrulanır: istemci "ödendi" demez, sunucu bildirimi ya da webhook entitlement'ı açar (sentez). Fiyat ve plan kimlikleri koda gömülmez, yapılandırmadan okunur; fiyat değişikliği `always_ask` kategorisidir (4.5). v1 §4.8 varsayılan altyapı tablosu burada aynen korunur (ölçüm satırları 11.8'de kullanılır):

| İş | Araç | Ücretsiz eşik | Sonra |
| --- | --- | --- | --- |
| Abonelik + paywall A/B | [RevenueCat](https://www.revenuecat.com/pricing/) | 2.500 USD aylık işlem hacmi | Gelirin %1'i |
| Paywall A/B (alternatif) | [Superwall](https://superwall.com/pricing) | Paywall kaynaklı 10.000 USD/ay gelir | %1 |
| Ürün analitiği + flag + deney | [PostHog](https://posthog.com/pricing) | 1 milyon event/ay | Kullanıma göre |
| Attribution + Meta/TikTok event | Firebase Analytics + Meta SDK (+ MMP gerekince) | Ücretsiz |  |

Toplam: LLM harcaması hariç ayda 0-100 USD altyapı. 5 zorunlu event (11.8) ilk commit'te kurulur; revenue değeri purchase event'ine ilk günden eklenir (v1 §4.8).

**Dal C.** StoreKit 2 ve Google Play Billing, üstünde RevenueCat, Superwall ya da Adapty SDK; App Store Server Notifications ve Play tarafının sunucu bildirimleri entitlement'ı günceller; makbuz doğrulama sunucuda. Paywall yeri ve fiyat tasarımı 16.2'de. Bu iş envanter boşluğu 4'tür: mevcut `payments-integration` ve `slot:iap_billing` Stripe ve web odaklıdır, `slot:conversion_cro` strateji düzeyindedir; skillset adayı `app-iap-billing` (durum: yok) yazılana kadar resmi dokümandan elle uygulanır.

**Dal B.** Stripe Billing: abonelik tabanı + usage ya da credit katmanı, trial, iade, SCA (`slot:iap_billing`); kurumsal müşteride sözleşme faturası. Fiyat modeli sık değişir: AI şirketlerinin %37'si 12 ay içinde AI fiyat modelini değiştirmeyi planlıyor ([SaaStr özeti, ICONIQ](https://www.saastr.com/the-execution-era-of-ai-5-key-takeaways-from-iconiqs-state-of-ai-report), orta güven); bu yüzden billing ilk günden "fiyat sürümü" alanı taşır. Mobil companion yalnız organizasyonlara satılıyorsa App Store 3.1.3(c) ile IAP'siz erişim verebilir ([Apple Guidelines](https://developer.apple.com/app-store/review/guidelines/), doğrulandı); bireysel plan varsa (H) bireysel huni IAP'tir (bkz. 16.7).

**Dal T.** Varsayılan: abonelik tabanı + usage aşımı; her tool çağrısında Stripe meter event'i ([Stripe Agents](https://docs.stripe.com/agents), [Token billing](https://docs.stripe.com/billing/token-billing.md)). Claude ve ChatGPT dizinlerinde dijital satış yoktur; ödeme kendi web hesabında, tool OAuth ile bu hesaba bağlanır. Claude connector'ında harici abonelik gerektiren tool'un politika durumu açık metinle teyit edilmedi (doğrulanmadı); başvuru paketinde listeleme beyanıyla açıkça yazılır. x402 ve Stripe MPP yalnız deney; hacim rakamları kaynaklar arasında çelişkili (doğrulanmadı). Türkiye'den ödeme alan tool için faturalama altyapısı karşılaştırması (Stripe TR desteği, Paddle, Lemon Squeezy) araştırılmadı (doğrulanmadı); ilk T ürününde F2 monetizasyon hipotezinde ayrı araştırma işi açılır.

### 11.8 Event şeması ve enstrümantasyon

**Ortak.** v1 §12.1 tablosu aynen korunur (Firebase + Meta SDK + RevenueCat, ilk commit'te):

| Event | Parametre | Meta'ya gönder | Kullanım |
| --- | --- | --- | --- |
| app\_installed | kaynak, kampanya | Evet (install) | Düşük bütçede optimizasyon |
| onboarding\_complete | cevaplar (persona, hedef) | Evet (custom conversion = qualified install) | Orta bütçede optimizasyon basamağı |
| first\_meaningful\_action | aksiyon tipi, süre | Hayır (iç metrik) | Activation milestone; referral tetiği |
| trial\_started | plan, fiyat | Evet (StartTrial) | Paywall A/B |
| purchase | revenue, currency, plan | Evet (Purchase + value) | Purchase / value optimization; LTV |

Ek iç event'ler: paywall\_view, share\_screen\_sent, streak\_freeze\_used, push\_opened, day\_n\_return.

Ortak kurallar: event adları ve parametreleri `F5/event-semasi.md`'de tek tanımdır ve metrik sözlüğüne (17.5, Ek D) bağlanır; her event için bir test senaryosu yazılır ve test panelinde (Firebase DebugView, PostHog canlı event, Langfuse izi) görülmeden "kuruldu" sayılmaz. K5 faz tablosundaki `first_action`, C dalında `first_meaningful_action` event'idir.

**Dal C.** Tablo aynen. Mobil atıf (MMP: AppsFlyer, Adjust; SKAdNetwork / AdAttributionKit postback modeli; ATT izin akışı; Apple Ads atfı) envanter boşluğu 5'tir: mevcut `slot:analytics_instrumentation`, `marketing-measurement` ve `slot:mobile_attribution` web (GA4, GTM, CAPI) odaklıdır. Skillset adayı `app-mobile-attribution` (durum: yok). F5'te en az Firebase + Meta SDK kurulur; MMP kararı paid edinim başlamadan (F8, K7 sonrası) verilir. Ham event analizi gerekiyorsa GA4 günlük BigQuery export'u (standart mülkte 1 milyon event/gün sınırı, sandbox ile 0 USD; [GA4](https://support.google.com/analytics/answer/9358801?hl=en), doğrulandı).

**Dal B.** Ek event seti:

| Event | Parametre (sentez) | Kullanım |
| --- | --- | --- |
| `activated` | workspace_id, aktivasyon tanımı sürümü, süre | Aktivasyon oranı ve time-to-value (10.4, 10.5) |
| `pql` | workspace_id, tetik (aktivasyon, davet, fiyat sayfası) | Satışa devir (14.5) |
| `workspace_invite` | workspace_id, davet sayısı | Ekip değeri, viralite |
| `seat_added` | workspace_id, koltuk sayısı, plan | Expansion, NRR |
| `credit_consumed` | workspace_id, birim, miktar, maliyet | Usage faturası ve AI marjı (11.3) |

PQL tanımı ilk sürümde: aktivasyon olayı + ekip daveti + fiyat sayfası ziyareti ([ProductLed](https://productled.com/blog/product-led-growth-benchmarks), düşük güven, 2022 verisi; kalibre edilecek). Aktivasyon tanımı F4 10.5'ten gelir ve K5'te yazılı olmak zorundadır. PostHog kullanılıyorsa API limitleri takım geneli (analytics 240/dk); agent erişimi project secret key ya da resmi MCP + `x-posthog-read-only: true` header'ı ile ([PostHog MCP](https://posthog.com/docs/model-context-protocol/faq), doğrulandı).

**Dal T.** Ek event seti:

| Event | Parametre (sentez) | Kullanım |
| --- | --- | --- |
| `connection_added` | host (claude, chatgpt, vscode, ...), auth türü | Kurulum ve aktif bağlantı |
| `tool_call` | tool adı, host, süre, başarı, meter birimi | Aktivasyon, kullanıcı başı çağrı, faturalama |
| `tool_error` | tool adı, hata sınıfı, host | Tool hata oranı (K5 T), Verified sinyali |

Kaynaklar: kendi sunucu logları ve Langfuse (`devops-altyapi/telemetry-instrumentation` ile OpenTelemetry GenAI span'leri); Claude plugin Usage sekmesi (kurulum, sürüm, çalıştırma, hata oranı) ve connector sunucu sağlık ve kullanım metrikleri ([Plugin submit](https://claude.com/docs/plugins/submit), doğrulandı). Harici checkout dönüşümü web tarafında `purchase` event'iyle ölçülür.

### 11.9 Güvenlik denetimi

**Ortak.** Launch öncesi zorunlu üçlü: RLS/kural denetimi, secret taraması, bağımlılık doğrulama (v1 §4.6, §5.3 madde 3). Araç sırası: `/security-review` ve `slot:security_review` her PR ve build'de; repo çapında `z2o-os:security-scan` maliyet onayıyla (çok agent harcar); hedefli yöntemler `guvenlik/secrets-management`, `guvenlik/supply-chain-audit`, `guvenlik/llm-app-security`. Çıktı `F5/guvenlik-raporu-{date}.md`; açık high ya da critical bulgu varken K5 geçmez. Agentic risk eşlemesi (OWASP Agentic Top 10, lethal trifecta) ve regülasyon ayrıntısı Bölüm 18'dedir; bu bölüm yalnız F5'te uygulanan kontrol listesidir.

| Kontrol | Kural | Dal | Kaynak ve kanıt |
|---|---|---|---|
| Backend kuralları | Her tablo ve koleksiyon için RLS/Firestore kuralı ve negatif test (başka kullanıcının, başka organizasyonun verisi okunamaz) | C B T | v1 §4.5-4.6 |
| Secret | Kaynakta ve build çıktısında hardcoded anahtar yok; istemci paketinde yalnız public anahtar | C B T | v1 §4.6 (CSA) |
| Bağımlılık | Yeni paket kapısı (11.6 kural 8) | C B T | USENIX 2025, düzeltildi |
| Mobil uygulama güvenliği | OWASP MASVS v2.1 / MASTG profili L1; sağlık, finans ve çocuk verisinde L2 | C (B mobil) | [MASTG](https://github.com/OWASP/mastg/releases), [MASVS](https://github.com/OWASP/owasp-masvs/releases), orta güven |
| Hesap silme | Hesap açılan her app'te silme uygulama içinden başlatılabilir; yalnız devre dışı bırakma ya da destek akışı yetmez; eksikse P0 | C (B mobil) | [Apple 5.1.1(v)](https://developer.apple.com/help/app-review/guideline-reference/5-1-1-account-deletion), doğrulandı |
| Privacy manifest | Her SDK'nın `PrivacyInfo.xcprivacy` gerekçesi kontrol edilir | C | [Airship](https://docs.airship.com/reference/data-collection/apple-privacy-manifest), orta güven (Apple sayfası doğrudan okunmadı) |
| Üçüncü taraf AI'a veri | Kişisel veriyi üçüncü taraf AI'a göndermeden önce açık izin (Apple 5.1.2(i)); Android'de Data safety ve rıza akışı yeniden denetlenir (Play AI veri kuralının birincil metni okunmadı, doğrulanmadı) | C | v1 §4.7, bkz. 18.2 |
| LLM uygulama güvenliği | Prompt injection testi, veri sızdırma önleme, adversarial test; B'de üçü güvenlik sayfasında açıklanır (AI builder'larda oranlar %44, %38, %21) | B T (C'de AI özelliği varsa) | [ICONIQ](https://www.iconiq.com/growth/reports/state-of-ai-2026), doğrulandı |
| Tool yetkisi | Her tool `readOnlyHint` ya da `destructiveHint` taşır; yazan tool'lar ayrı ve dar OAuth kapsamıyla; tool çıktısındaki güvenilmeyen içerik ile dışarı iletişim aynı akışta birleşmez (lethal trifecta) | T (B entegrasyon) | [Claude submission](https://claude.com/docs/connectors/building/submission), [Simon Willison](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/) |

**Dal C.** Tablodaki C satırları; yaş derecelendirme ve AI Act Madde 50 açıklaması F6 uyum checklist'inde (12.4) kanıtlanır, F5'te yalnız UI ve kod tarafı hazırlanır.

**Dal B.** Tenant izolasyonu testi, denetim kaydı ve SSO hazırlığı; SOC 2 Type I kararı F2 kulvarındadır (18.5), F5 bu kararın teknik kontrollerini (erişim kaydı, yedek, şifreleme) uygular.

**Dal T.** Tool yetkisi satırı birincil; Verified incelemede reviewer her tool'u test eder, bu yüzden test hesabı gerçek veriyle doludur ama üretim verisine yazmaz.

### 11.10 Ekip, roller ve build döngüsü

**Ortak.** v1 §5 girişindeki kanıt: Finch 2 kurucu ve 0 yatırım, Cal AI 7 kişi, Pengu tek mekanik; 100 bin USD/ay bandını geçen uygulamaların çoğunun 10 kişiden küçük ekiplerin işi olduğu iddiası kaynak dokümandaki Sensor Tower / Appfigures tahminidir (doğrulanmadı, karar kuralı değil). v1 §5.1 tablosu korunur, "Agent rolü" sütunu eklenir; agent rolü bir kişi değil, model kademesi (4.2) ve o işi yapan yetenektir.

| Rol | Kişi | Haftalık odak | AI ile kaldıraç | Agent rolü (kademe, yetenek) |
| --- | --- | --- | --- | --- |
| Founder / growth | 1 | GTM, founder video, hook bankası, Pazartesi 8 metrik | Hook üretimi, slideshow, Make/zamanlayıcı (slot:publish_handoff) ile zamanlama | director: kapı paketleri, `z2o-os:acceptance-gates`; karar insanda |
| Ürün + tasarım | 1 (founder ile aynı kişi olabilir) | Onboarding, aha ekranı, paywall A/B | Figma + AI mockup; Superwall/RevenueCat paywall editörü | lead: `slot:ux_design`, `slot:conversion_cro` |
| Mobil geliştirici | 1-2 | Tek etkileşim, event şeması, on-device AI | Claude Code / Cursor; Expo MCP; test üretimi | lead: `z2o-os:plan-execution`, `z2o-os:test-driven-development`, `mobile-build-distribution` |
| Backend + AI | 1 | Sync, LLM yönlendirme, cache, güvenlik | Agent SDK, prompt cache, model routing | lead: `slot:implementation`, `slot:llm_integration`, `llm-uygulama/llm-cost-routing`; specialist: `/security-review` |
| İçerik / karakter | 0-1 (part-time) | Karakter sesi, push kopyası, slayt metinleri | LLM ile üretim, insan ile final | lead: `slot:brand_voice_card`, `slot:narrative_messaging` |

Kural: 5'inci kişi gelmeden 10.000 USD MRR görülmeli. Ücretli pazarlama ekibi yok; founder-led content founder'ın işi (v1 §5.1).

**Dal C.** v1 §5.2 8 haftalık build döngüsü aynen korunur; v2'de kapı karşılığı sütunu eklendi.

| Hafta | Çıktı | Kabul ölçütü | v2 kapı karşılığı |
| --- | --- | --- | --- |
| 1 | His + mekanik + persona kararı; GTM Hexagon; event şeması; stack kararı | 6 soru yazılı; sendability testi geçti | K1A, K2 (F1-F2'de), F5 hazırlık |
| 2 | Onboarding akışı (3 adım) ve aha ekranı prototipi (Figma) | 5 kişiyle test: 60 saniyede "aa bu işe yarıyor" | K4 |
| 3-4 | Tek etkileşim + karakter/ritüel + 5 event + RevenueCat hard paywall | TestFlight'ta ilk seans tamamlama %70 | K5.event; %70 yönlendirici, yalnız ≥ 20 kişilik kohortta ölçülür |
| 5 | Push, streak, paylaşım ekranı; App Intent / AppFunction şeması | Share screen tek ekran görüntüsünde anlaşılıyor | F5 build |
| 6 | Güvenlik denetimi (RLS, secret, bağımlılık), AI Act / Apple 5.1.2 disclosure, yaş derecelendirme | Denetim listesi tamamen yeşil | K5.guvenlik, K6 uyum |
| 7 | Mağaza listesi (ASO), TikTok hesabı ısınma, 50 hook bankası | Keyword seti ve CTA sabit | K6 |
| 8 | Launch: ilk 1.000 indirme, 7x7 paywall A/B açık | RPD ölçüldü, Pazartesi tablosu çalışıyor | K7 |

Mobil gözlemlenebilirlik (crash, ANR, crash-free oran) envanter boşluğu 12'dir; skillset adayı `app-mobile-observability` (durum: yok), arada `slot:mobile_observability` ve `devops-altyapi/telemetry-instrumentation` ile Crashlytics ya da Sentry elle kurulur. Referans: crash-free oturum medyanı %99,95, 25. yüzdelik %99,77 (2024 verisi, [Luciq](https://www.luciq.ai/mobile-app-stability-outlook-2025), vendor örneklemi, orta güven).

**Dal B.** 8 haftalık varyant (sentez, ilk B ürününde kalibre edilecek):

| Hafta | Çıktı | Kabul ölçütü |
| --- | --- | --- |
| 1 | ICP ve aktivasyon tanımı, event şeması (`activated`, `pql`), stack kararı, RLS modeli | Aktivasyon tanımı yazılı |
| 2 | İlk çıktı akışı prototipi | Tasarım ortağıyla test: ilk çıktı ≤ 5 dk ([Userpilot](https://userpilot.com/saas-product-metrics/), üst çeyrek) |
| 3-4 | Çekirdek iş akışı, Stripe trial, tenant izolasyonu | `activated` test panelinde; RLS negatif testleri geçti |
| 5 | Ekip daveti, ilk entegrasyon (MCP/API çekirdeği üstünde) | `workspace_invite` ölçülüyor |
| 6 | Güvenlik denetimi, güvenlik sayfası taslağı, SSO hazırlığı | Denetim listesi yeşil |
| 7 | Web, SEO ve GEO sayfaları (12.2) | Karşılaştırma ve fiyat sayfası yayına hazır (G2 paketi) |
| 8 | Tasarım ortaklarına açılış, PQL akışı | İlk PQL kaydı |

**Dal T.** 8 haftalık varyant (sentez, ilk T ürününde kalibre edilecek):

| Hafta | Çıktı | Kabul ölçütü |
| --- | --- | --- |
| 0 | Hesap doğrulamaları (OpenAI org, Claude portal, Chrome geliştirici kaydı, Open VSX yayıncı) | Hesaplar açık, `legal_registration` kaydı |
| 1 | Core action + tool şeması (`title`, annotation'lar), OAuth tasarımı | Şema yazılı |
| 2 | Remote MCP (stateless) + test hesabı | İlk konuşmada ilk başarılı `tool_call` |
| 3 | `z2o-os:mcp-server-eval` ile kalite turu, tool açıklaması düzeltmesi | Eval raporu |
| 4 | Dizin başvuru paketleri (Claude connector/plugin, ChatGPT plugin, MCP registry) | G1 paketi hazır, gönderim insanda |
| 5 | Stripe meter, harici checkout | `tool_call` başına meter event |
| 6 | Güvenlik denetimi, tool yetkisi | Denetim listesi yeşil |
| 7-8 | Host başına ince eklentiler (VS Code/Open VSX, Raycast, Gemini CLI) ve doküman | `tool_error` oranı ölçülüyor |

### 11.11 Maliyet yapısı

**Ortak.** v1 §5.5 tablosu (10.000 USD MRR öncesi, aylık) aynen korunur, bütçe kovası sütunu eklendi.

| Kalem | Tahmin | Not | Kova (4.8) |
| --- | --- | --- | --- |
| Altyapı (Supabase/Firebase, PostHog, RevenueCat) | 0-100 USD | Ücretsiz katmanlar yeterli (Bölüm 11.7) | `tooling` |
| LLM | Kullanıcı başına 0,005-0,09 USD | Ucuz model + cache; Bölüm 11.3 hesabı | `tooling` |
| Expo EAS veya CI | 0-19 USD |  | `tooling` |
| Apple Developer + Google Play | 99 USD/yıl + 25 USD tek seferlik | Resmi program ücretleri (doğrulanmadı, değişebilir) | `legal_registration` |
| Mağaza komisyonu | Gelirin %10-15'i | Small Business Program / Google %10 (Bölüm 2.6) | kova dışı, gelirden düşülür |
| İçerik üretim aracı | 0-70 USD | Volume Core 29,99 USD, gönderi zamanlayıcı (slot:publish_handoff) vb. | `tooling` |

Sonuç: 10.000 USD MRR'da brüt marj %80 üstü mümkün; marjı yiyen tek şey kontrolsüz LLM kullanımı ve reklam (v1 §5.5).

v2 satırları:

| Kalem | Tahmin | Not ve kanıt | Kova |
| --- | --- | --- | --- |
| Claude Code (geliştirme agent'ı) | Kurumsal ortalama aktif gün başı yaklaşık 13 USD, geliştirici başı ayda 150-250 USD; kullanıcıların %90'ı aktif günde 30 USD altında | [Costs](https://code.claude.com/docs/en/costs), doğrulandı. Sabit model aboneliği profil kuralına göre aylık tavanın dışında tutulabilir; API kullanımı ise `tooling`'dir. Çoklu agent yaklaşık 15 kat token: workflow uyarı eşiği 25 agent ya da 1,5 milyon token ([Workflows](https://code.claude.com/docs/en/workflows)) | abonelik kova dışı; API `tooling` |
| AI kreatif üretim (mağaza görseli, reklam varyantı) | Nano Banana 2 görsel başı yaklaşık 0,067 USD (1K), daha ucuz Nano Banana 2.1 ve 2 Lite yaklaşık 0,0336 USD (1K), batch yaklaşık yarı fiyat; Veo 3.1 Fast ile 20 varyant x 8 sn 1080p yaklaşık 19 USD (örnek hesap) | [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing), doğrulandı (2.1 ve 2 Lite satırı düzeltildi). Video üretim aracı (slot:video_production) plan fiyatları yalnız ikincil kaynakta (doğrulanmadı); seçilen aracın resmi fiyat sayfası F5'te okunur | `tooling` (`budget.py` önce) |
| Lifecycle araçları | OneSignal Free: mobil push 1.000 MAU, Growth 19 USD/ay + 0,012 USD/MAU; Loops Free 1.000 abone, Growth 49 USD/ay (5.000 abone); Customer.io Essentials 100 USD/ay (5.000 profil), 10 milyon USD altı yatırım alan şirkete 1 yıl ücretsiz | [OneSignal](https://onesignal.com/pricing), [Loops](https://loops.so/pricing), [Customer.io](https://customer.io/pricing), doğrulandı; OneSignal 1.000 MAU sınırının 1 Ekim 2026 yürürlük tarihi (doğrulanmadı). Araç seçimi 12.5'te | `tooling` |
| Tool kanal hesapları (T) | Chrome Web Store tek seferlik kayıt ücreti; tutar resmi sayfada gösterilmiyor (doğrulanmadı) | [Chrome docs](https://developer.chrome.com/docs/webstore/register) | `legal_registration` |
| Güvenlik taraması (repo çapı) | `z2o-os:security-scan` standart taramada onlarca ile yüzlerce agent | Maliyet onayıyla; Claude aboneliği içinde token tüketimi | kova dışı (token), onay paketi |

Kural: F5 başında `F5/maliyet-modeli.md` kullanıcı başı LLM maliyetini (11.3) ve aylık sabit kalemleri yazar; toplam, F0'da `state.json`'a yazılan app `tooling` tavanıyla karşılaştırılır. `budget.py` yalnız `tooling`'i global aylık tavana sayar; %80'de `UYARI (bütçe)`, %100'de yeni ücretli çağrı durur.

**Dal C.** Tablo aynen; mağaza komisyonu ve on-device payı marj hesabına girer.

**Dal B.** Stripe işlem ücreti ve (varsa) marketplace ücreti gelirden düşülür (bkz. 2.6); AI marjı 11.3'teki rapor kalemidir.

**Dal T.** Altyapı kalemi remote MCP barındırmasıdır; LLM satırı yalnız tool içinde model çağrısı varsa. Dizin listelemeleri ücretsizdir (Claude "not pay-to-play"); gelir ve ödeme ücreti dizin dışındadır.

### 11.12 Mod B notu

Mod B, F1-B teşhisinde teknik boyut ≤ 1 puan aldığında ve 7.8 kuralıyla seçildiğinde F5'e yeniden girer. Sıra: önce stabilite ve platform zorunlulukları, sonra özellik.

| Konu | Eşik ve tarih | Karar kuralı | Kaynak |
|---|---|---|---|
| Stabilite sprinti | Play core vitals kötü davranış eşiği: user-perceived crash %1,09 (telefon modeli başına %8), ANR %0,47 (model başına %8); son 28 gün; aşımda görünürlük azalabilir ve mağazada uyarı çıkabilir; 7 günü aşan yeni sorun "emerging" olur, 21 gün düzeltme süresi | Genel eşik aşılırsa yeni özellik dondurulur; emerging issue P0 | [Android vitals](https://developer.android.com/topic/performance/vitals), doğrulandı |
| Hedef API | 31 Ağustos 2026'dan beri yeni app ve güncellemeler API 36; talep üzerine uzatma 1 Kasım 2026'da biter ({date} itibarıyla 18 gün); API 35 altındaki mevcut app'ler yeni cihazlarda yeni kullanıcıya görünmez | Hedef API eskiyse kurtarma planının ilk işi | [Target SDK](https://developer.android.com/google/play/requirements/target-sdk), doğrulandı |
| 16 KB sayfa boyutu | 1 Şubat 2027'den itibaren 16 KB desteklemeyen güncellemeler yayınlanamaz | NDK veya native SDK kullanan app'te rebuild planı | [Page sizes](https://developer.android.com/guide/practices/page-sizes), doğrulandı |
| iOS SDK | 28 Nisan 2026'dan beri build'ler Xcode 26 + iOS 26 SDK ile | Son build SDK sürümü ilk kontrol; eski SDK'lı app güncelleme çıkaramaz | [Apple](https://developer.apple.com/news/upcoming-requirements/), doğrulandı |
| Aşırı wake lock | Oturumların %5'inden fazlasında 24 saatte en az 2 saat; 1 Mart 2026'dan itibaren öneri yüzeylerinden çıkarılma ve pil uyarısı olabilir | Arka plan işi (sync, AI işlem) olan app'te zorunlu kontrol | [Android Developers Blog](https://developer.android.com/blog/posts/optimize-your-app-battery-using-android-vitals-wake-lock-metric), doğrulandı |
| Bellek ve DEX | Şubat 2027'den itibaren eşik aşan app'ler görünürlük kaybedebilir | 2026 planında "gelecek risk" satırı | [Android vitals](https://developer.android.com/topic/performance/vitals), doğrulandı |
| Apple hang | Hang rate: saatte yanıtsız geçen saniye, 250 ms üstü takılmalar; Apple resmi eşik yayınlamıyor (olumsuz iddia, doğrulanmadı); önerilen hedef < 1 s/saat (doğrulanmadı, karar kuralı değil) | iOS teknik puanı Apple peer benchmark'ına göre verilir | [Apple](https://developer.apple.com/documentation/xcode/analyzing-responsiveness-issues-in-your-shipping-app) |

Yeniden kur mu: varsayılan "kurtar" ya da strangler fig ile kademeli değiştirme; tam rewrite yalnız app 2-8 haftada yeniden yazılabilecek kadar küçükse ya da platform zorunluluğu (16 KB, API 36) tüm kod tabanına dokunuyorsa ([Fowler](https://www.martinfowler.com/articles/strangler-fig-mobile-apps.html), [Spolsky özeti](https://bssw.io/items/things-you-should-never-do-part-i); orta güven, sentez). Rewrite seçilirse ekip kaynağı %50/%50 bölünür (eski özelliklerin yeniden yazımı / yeni özellik), sürüm akışı durmaz ([Gojek](https://blog.gojek.io/the-story-of-our-big-android-app-rewrite), orta güven). Yeni navigasyon ya da arayüz opt-in beta ve staged rollout ile (10.10).

Mod B'de mevcut kod tabanı önce okunur: `slot:requirements_spec` ile mevcut davranış PRD'si çıkarılır, `features.json` bu PRD'den türetilir ve mevcut testler değişiklikten önce ve sonra yeşil kalır. Hesap silme (5.1.1(v)) eksikse stabilite sprintiyle aynı öncelikte P0'dır. K5'te Mod B'ye özgü ölçüt Play core vitals eşik altıdır; atlanan F2-F4 kapıları `NOT_ASSESSED` kalabilir, ancak K5.event PASS olmadan K7 C ve K8 değerlendirilmez (Ek H).

### 11.13 Operasyon kartı

<!-- appbuilder:katalog-alintisi faz=F5 kaynak=.appbuilder/workflow-catalog.json sha256=0b5335bf9bfa -->

Bu kart `.appbuilder/workflow-catalog.yaml` kataloğundan üretilmiş alıntıdır; bağlayıcı metin katalog ve kapı dosyasıdır. Adım listesi çalışma anında `python3 "{plugin_root}/scripts/catalog.py" steps --faz F5 --json` ile alınır.

| Alan | Değer |
|---|---|
| Faz | F5, Mimari ve geliştirme |
| Olgunluk | `taslak` |
| Director | `appb-tech-director` |
| Mod | A, B |
| Amaç | Core action servisi ve dal yüzeyleriyle çalışan build; aktivasyon event'i test panelinde uçtan uca görünür; güvenlik ve bağımlılık kapıları yeşil; T'de dizin başvuru kulvarı açık. |
| Ön koşul | {"kapi": "K4", "sonuc": "gec"} |
| Kapı | [K5](../../project-template/.appbuilder/gates/K5.md) |

| Alt workflow | Tür | Giriş kapısı | Adım | İş | Slot | Çıktı |
|---|---|---|---|---|---|---|
| F5-hazirlik | hazirlik |  | F5.0 | Repo ve ortam kanıtı (salt-okuma): repo, branch, bundle ID / package name, mağaza ve dizin hesabı, ortamlar | `architecture` | F5/hedef-kaniti.md |
| F5-hazirlik | hazirlik |  | F5.1 | Mimari kararı ve ADR: yüzey, stack, backend, local-first, agentic adaptörler (11.1, 11.4, 11.5, 11.6) | `architecture` | F5/mimari.md |
| F5-hazirlik | hazirlik |  | F5.2 | AI yönlendirme ve maliyet modeli: değer etiketi, cache, kota; kullanıcı başı ve (B) workspace başı maliyet (11.3, 11.11) | `llm_integration` | F5/ai-yonlendirme.md, F5/maliyet-modeli.md |
| F5-hazirlik | hazirlik |  | F5.3 | Event şeması: ortak 5 event + dal seti, her event için test senaryosu (11.8) | `analytics_instrumentation` | F5/event-semasi.md |
| F5-hazirlik | hazirlik |  | F5.4 | EARS ölçütlerinden features.json türetme ve uygulama planı (11.6 kural 6-7) | `implementation_plan` | F5/features.json |
| F5-hazirlik | hazirlik |  | F5.5 | T dizin başvuru paketi taslağı: listeleme metni, örnek prompt, tool annotation checklist, test hesabı, gizlilik politikası, ikon ve görseller | `mcp_build` | F5/dizin-basvuru-paketi.md |
| F5-dizin | yurutme |  | F5.D1 | İnsan başvuruyu gönderir (Claude portal, OpenAI Platform, MCP registry); agent yalnız gönderim kaydını state.json'a ve takvime yazar | `verification` | F5/dizin-basvuru-kaydi.md |
| F5-build | yurutme | G0 | F5.6 | CI, hook ve tarama yapılandırması (secret, bağımlılık, RLS testi her build'de) | `ci_cd` | F5/ci-yapilandirma.md |
| F5-build | yurutme | G0 | F5.7 | Feature döngüsü: oturum başına tek feature, TDD, uçtan uca test, commit, progress.md | `implementation` | F5/features.json |
| F5-build | yurutme | G0 | F5.8 | Ödeme ve faturalama: C IAP + abonelik SDK + sunucu bildirimi; B Stripe abonelik/usage; T Stripe meter (11.7) | `iap_billing` | F5/odeme-uygulamasi.md |
| F5-build | yurutme | G0 | F5.9 | Enstrümantasyon: event'lerin kodu ve test senaryoları; T'de Langfuse izi | `analytics_instrumentation` | F5/olcum-uygulamasi.md |
| F5-build | yurutme | G0 | F5.10 | Agentic adaptörler: App Intent (C), AppFunction şeması (C Android), MCP tool (T birincil, B entegrasyon) | `mobile_release` | F5/agentic-yuzeyler.md |
| F5-build | yurutme | G0 | F5.11 | Güvenlik denetimi (11.9 kontrol listesi) | `security_review` | F5/guvenlik-raporu-{date}.md |
| F5-build | yurutme | G0 | F5.12 | Kod incelemesi (ayrı bağlam) | `code_review` | F5/inceleme-{date}.md |
| F5-build | yurutme | G0 | F5.13 | Build ve dağıtım paketi: G2 deploy/push paketi (diff, deploy planı, rollback komutu) ve G1 beta binary paketi (TestFlight, Play internal test); gönderilmez | `mobile_release` | F5/beta-paketi-{date}.md, F5/deploy-paketi-{date}.md |
| F5-dagitim | yurutme |  | F5.14 | İnsan deploy/push ve beta binary yüklemesini yapar; agent teslim edilen yanıtı anonim ölçer (curl -D-, test paneli) | `verification` | F5/canli-dogrulama-{date}.md |
| F5-dagitim | yurutme |  | F5.15 | Aktivasyon event'i uçtan uca doğrulama ve dal ölçümleri (C kohort oranı yönlendirici, T hata oranı) | `product_analytics` | F5/aktivasyon-olcumu-{date}.md |
| F5-dagitim | yurutme |  | F5.16 | Mobil gözlemlenebilirlik: crash, ANR, crash-free oran; Mod B'de Play core vitals export'u | `mobile_observability` | F5/stabilite-{date}.md |
| F5-kapi | kapi |  | F5.17 | K5 kapı paketi: türetilmiş ölçütler, kanıt linkleri, hash eşleşmesi | `gate_package` | gates/K5-{date}.md |

<!-- /appbuilder:katalog-alintisi -->
