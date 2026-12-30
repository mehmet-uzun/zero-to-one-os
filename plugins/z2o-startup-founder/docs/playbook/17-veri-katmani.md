## 17. Veri bağlantı katmanı (mimari ve seçenekler; kurulum gerçek kurguda)

Bu bölüm tasarım ve seçenek karşılaştırmasıdır; hiçbir bağlantı bu playbook'la kurulmaz. Kesinleşmiş kararlar (v2 tasarım turu, onaylayan, 14 Ekim 2026):

| Konu | Karar |
|---|---|
| v2.0 varsayılanı | `data_mode: manuel`: insan ASC, Play Console, RevenueCat (ve dalına göre PostHog, Stripe, GSC) export dosyalarını `{artifact_root}/<slug>/F1/raw/` ya da `F9/raw/{date}/` altına koyar; agent yalnız dosya okur |
| ASC anahtarı | `.p8` kuralı aynen (seçenek a): agent Keychain'deki anahtarı okumaz (17.4) |
| API toplama | v2.0'da Pazartesi elle tetiklenen workflow; n8n self-host job'ı sonraki sürüm adayı (G4); gözetimsiz koşu kuralı değişmez (17.7) |
| Bağlantı katmanı | Mimari olarak tanımlanır (17.1-17.6); kurulum ilk gerçek Mod B koşusundan sonra, G0 + G4 ile ayrı alt workflow'da (F1B-connect, bkz. Bölüm 7.1) |

Bu bölümü okuyan fazlar: F1-B (F1B-veri), F6 (K6 "veri bağlantıları salt-okuma doğrulandı ya da manuel export şablonu hazır"), F9 (Pazartesi tablosu, K9 kaynaklar arası fark).

### 17.1 İlke: salt-okuma önce

Ölçüm ve teşhis agent'ları yalnız salt-okuma kimliğiyle ya da insanın verdiği export dosyalarıyla çalışır; yazma kimlikleri ayrı tutulur ve G1/G2 kapılıdır (tasarım kararı 8). Gerekçe: özel veri + güvenilmeyen içerik + dışarı iletişim üçlüsü aynı agent'ta birleşmemelidir ([Simon Willison, lethal trifecta](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/); doğrulandı).

| Grup | Kaynaklar | Kural | Kanıt |
|---|---|---|---|
| Doğuştan salt-okuma | Google Ads resmi MCP ("strictly read-only"), GA4 MCP (`analytics.readonly` kapsamı), PostHog MCP (`x-posthog-read-only: true` header'ı), RevenueCat MCP (read-only API v2 key ile yazma tool'ları gizlenir) | Ölçüm agent'ı doğrudan bağlanabilir | doğrulandı (GA4 MCP README ikincil aynadan, orta güven) |
| Rolle kısıtlanabilir | ASC (Team key + `Sales and Reports`), Apple Ads (API Account Read Only), Play (service account, "View app information and download bulk reports"), Amplitude ("Use MCP (read)") | Bağlantı yalnız salt-okuma rolüyle; rol adı kurulumda ekran görüntüsüyle kanıtlanır | ASC ve Amplitude doğrulandı; Play izin etiketi ikincil (doğrulanmadı, orta güven); Apple Ads Platform API rol adı doğrulanmadı |
| Kısıtlanamaz (varsayılan kabul) | Meta Ads MCP, TikTok for Business MCP, Superwall MCP | MCP'ye ölçüm agent'ı bağlanmaz; token düzeyinde `ads_read` kapsamlı system user token + Insights API ya da kendi GET sarmalayıcısı; ya da 17.3'teki Composio izin listesi yolu | TikTok ve Superwall doğrulandı; Meta için çelişen kanıt var: ikincil kaynak OAuth onayında "read-only" kapsam katmanı olabileceğini yazıyor (doğrulanmadı, kurulumda OAuth ekranında test edilir) |

Ek kurallar:
- Her yazma tool'u ayrı key, ayrı kasa ve G1 (yayın, yorum yanıtı) ya da G2 (deploy) onay paketi ister. Yorum okuma salt-okuma işidir; yorum yanıtı yazma işidir ve G1'e tabidir.
- Dış içerik (yorum metni, reklam yorumları, rakip sayfaları) memory'ye, kural dosyasına ya da `state.json`'ın karar alanlarına yazılmaz; yalnız `F*/raw/` ve analiz artefaktına girer (OWASP Agentic ASI06, 18.8).
- yalıtılmış kapsam verisi bu katmana hiçbir zaman girmez (kapsam dışı; Bölüm 0.3).

### 17.2 Kaynak envanteri

Her satır bir kaynağın kimliğini, salt-okuma yolunu, hız sınırını, resmi MCP durumunu ve v2.0 manuel karşılığını verir. Hız sınırları sabit kodlanmaz; yanıt header'ı okunur.

| Kaynak | Kimlik | Salt-okuma yolu | Hız sınırı ve kota | Resmi MCP | v2.0 manuel karşılığı | Kanıt ve kaynak |
|---|---|---|---|---|---|---|
| App Store Connect | ES256 JWT, `.p8` yalnız bir kez indirilir, Apple kopyasını tutmaz. Team key gerekir: Individual key Sales and Finance'e erişemez | Analytics Reports: Admin `ONGOING` ve `ONE_TIME_SNAPSHOT` isteğini bir kez kurar; `Sales and Reports` rolü yalnız listeler ve indirir; Apple üçüncü tarafa verilecek key için bu rolü öneriyor | Anahtar başına saatlik kayan pencere, `X-Rate-Limit` header'ı; sabit sayı yok | Yok; ASC MCP ve CLI'lar topluluk yapımı, `.p8` verilmez | Konsoldan rapor export'u `F1/raw/asc/` | [Creating API keys](https://developer.apple.com/documentation/appstoreconnectapi/creating-api-keys-for-app-store-connect-api.md), [Downloading Analytics Reports](https://developer.apple.com/documentation/appstoreconnectapi/downloading-analytics-reports.md), [Rate limits](https://developer.apple.com/documentation/appstoreconnectapi/identifying-rate-limits.md); doğrulandı. Yorum okumak için hangi rolün yettiği doğrulanmadı |
| Google Play (Developer + Reporting API) | Cloud service account (JSON key), Play Console'dan e-postayla davet | Tek service account, en az yetki; finansal yetki yalnız gerekiyorsa | Reporting 10 QPS; Developer API kova başına 3.000/dk. Reviews: yalnız son 1 haftada yazılan ya da düzenlenen yorumlu değerlendirmeler, yalnız production | Yok (doğrulanmadı) | Console istatistik ve yorum export'u `F1/raw/play/` | [Reporting limits](https://developers.google.com/play/developer/reporting/limits), [Quotas](https://developers.google.com/android-publisher/quotas), [Reply to Reviews](https://developers.google.com/android-publisher/reply-to-reviews) (7 gün kısıtı bu sayfada; doğrulandı). Reviews kotası (200 GET/saat mı, 3.000/dk mı) doğrulanmadı |
| RevenueCat | API v2 secret key (read-only ya da write) veya OAuth | Read-only key; kapsamlar `charts_metrics:charts:read`, `charts_metrics:overview:read`; 41 chart, chart verisi API'den 5 Şubat 2026'dan beri | Charts & Metrics 25/dk, API key başına (app-level key) ya da developer başına; Customer Information 480/dk; 429'da `Retry-After` | Var: `https://mcp.revenuecat.ai/mcp`; read-only key ile yazma tool'ları gizlenir | Charts export `F1/raw/revenuecat/` | [Charts and metrics](https://www.revenuecat.com/docs/api-v2/charts-and-metrics.md), [API v2](https://www.revenuecat.com/docs/api-v2.md), [MCP](https://www.revenuecat.com/docs/tools/mcp.md); limit kapsamı düzeltildi (proje başına değil) |
| Adapty | `Api-Key` header'ı, app başına ayrı key | Export Analytics API (analytics, cohort, funnel, LTV, retention); OpenAPI spec yayımlı | 2 istek/sn/key | Bulunamadı (doğrulanmadı) | Dashboard export | [Adapty export analytics](https://adapty.io/docs/export-analytics-with-ai); orta |
| Superwall | `pk_` public key (SDK); kapsamlı organization API key | Analitik için RevenueCat ya da kapsamlı org key ile REST | Yayımlanmamış | Var, OAuth; yazma tool'ları içerir, read-only modu dokümanda yok | Dashboard export | [Superwall MCP](https://superwall.com/docs/dashboard/guides/superwall-mcp.md); orta |
| GA4 / Firebase Analytics | ADC ya da service account | `analytics.readonly` | Standart mülk 200.000 core token/gün, 40.000/saat, proje+mülk başına 14.000/saat, 10 eşzamanlı; gün Pasifik gece yarısı sıfırlanır | `googleanalytics/google-analytics-mcp` (deneysel, yerel) | Explorations export | [GA4 Data API quotas](https://developers.google.com/analytics/devguides/reporting/data/v1/quotas); doğrulandı |
| GA4 BigQuery export | Cloud projesi | BigQuery salt-okuma rolü | Standart mülkte günlük export 1 milyon event/gün; streaming hacim sınırsız, 0,05 USD/GB + BigQuery ücreti | Yok (Composio `googlebigquery` var) | Gerekmez | [GA4 BigQuery export](https://support.google.com/analytics/answer/9358801?hl=en); doğrulandı. Streaming ücretli kalem: `tooling` kovası, `budget.py` |
| PostHog | Project secret API key (tek proje, kapsamlı) ya da OAuth | MCP'de `x-posthog-read-only: true`; `features` filtresi | Takım geneli: analytics 240/dk ve 1.200/saat, `query` 2.400/saat, CRUD 480/dk | Var: `https://mcp.posthog.com/mcp` | Insight export | [PostHog API](https://posthog.com/docs/api.md), [MCP FAQ](https://posthog.com/docs/model-context-protocol/faq); doğrulandı |
| Amplitude | OAuth 2.0 | Proje RBAC "Use MCP (read)"; varsayılan rollerde yazma açık (Viewer hariç) | Sayısal limit yayımlanmamış | Var: `mcp.amplitude.com/mcp`, AB için `mcp.eu.amplitude.com/mcp` | Chart export | [Amplitude MCP](https://amplitude.com/docs/amplitude-ai/amplitude-mcp); doğrulandı. Connector OAuth'u kurulumda kullanıcı tamamlar |
| Meta Ads | Facebook Login for Business ya da system user token | `ads_read` kapsamlı system user token + Insights API | Platform limitleri (bu çalışmada okunmadı) | Var: `https://mcp.facebook.com/ads`; izinlerde `ads_read` ile birlikte `ads_management` | Ads Manager rapor export'u | [Meta Ads MCP get started](https://developers.facebook.com/documentation/ads-commerce/ads-ai-connectors/ads-mcp-server/ads-mcp-server-get-started); URL ve izin listesi doğrulandı. Açık beta tarihi (29 Nisan 2026) ve hesap bazında gating doğrulanmadı |
| TikTok Ads | OAuth, advertiser ID'ye bağlı token | REST async rapor; MCP okuma ve yazmayı birlikte açar | Yaklaşık 11 saat veri gecikmesi; HTTP 200 ile hata dönebilir (`code` alanı kontrol edilir) | Var: `tt-ads-mcp-flat` (~400 tool) ve `tt-ads-mcp-layer` (~40 çekirdek) | Rapor export'u | [TikTok Help: MCP](https://ads.tiktok.com/resources/help/article/about-tiktok-for-business-mcp-server) (doğrulandı), [Airbyte TikTok](https://docs.airbyte.com/integrations/sources/tiktok-marketing) (gecikme; doğrulanmadı, orta güven). OAuth'un 30 günde yenilenmesi doğrulanmadı |
| Apple Ads | OAuth client credentials, ES256 JWT | Rol "API Account Read Only" (v5); yeni entegrasyon Apple Ads Platform API 1.0 (`api.ads.apple.com/v1`, `X-AP-Context`) | IETF `RateLimit-*` header'ları, 429'da `Retry-After` | Yok | Kampanya rapor export'u | [Platform API rate limits](https://developer.apple.com/documentation/apple-ads-platform-api/rate-limits.md) (doğrulandı). v5'in 26 Ocak 2027'de kapanması yalnız tek ikincil kaynakta ([PPC Land](https://ppc.land/apple-ads-platform-api-debuts-as-old-api-faces-2027-shutdown/); doğrulanmadı); yeni iş yine de doğrudan Platform API'ye yazılır |
| Google Ads | Cloud projesi; developer token 9 Eylül 2026'da emekliye ayrıldı, gönderilirse yok sayılıyor | Resmi MCP doğuştan salt-okuma (`list_accessible_customers`, `search` GAQL, `get_resource_metadata`) | Cloud projesi erişim seviyesine bağlı | Var: `googleads/google-ads-mcp` | Rapor export'u | [Google Ads MCP](https://developers.google.com/google-ads/api/docs/developer-toolkit/mcp-server); doğrulandı |
| T dalı: Claude plugin ve connector | Anthropic developer portal | Plugin Usage sekmesi (kurulum, sürüm, çalıştırma, hata oranı); connector sağlık ve kullanım metrikleri | | Yok | Portal ekran görüntüsü ya da export | [Submit a plugin](https://claude.com/docs/plugins/submit); doğrulandı |
| T dalı: kendi sunucu izi | LLM iz aracı (ör. Langfuse) ya da sunucu log'u | İz aracının salt-okuma API'si | Yerel | Yok | Gerekmez | Yardımcı servis (bkz. Bölüm 21.5) |
| B dalı: Stripe, GSC | Stripe restricted key; GSC OAuth | Bu çalışmada araştırılmadı | | Stripe `mcp.stripe.com` var ([Stripe Agents](https://docs.stripe.com/agents)); salt-okuma modu doğrulanmadı | Dashboard export | Kurulumda 17.6 doğrulama adımıyla kanıtlanır |

Kurulumda gün 0 kuralı (Mod B, `baglanti` yolu): ASC `ONE_TIME_SNAPSHOT` ve `ONGOING` istekleri aynı gün açılır; ilk rapor 1-2 gün sürdüğü için F1-B takvimine 2 gün tampon eklenir (doğrulandı).

### 17.3 Bağlanma seçenekleri karşılaştırması

| Seçenek | Kapsadığı | Kapsamadığı | Salt-okuma | Dış veri | Maliyet | Rolü |
|---|---|---|---|---|---|---|
| Manuel export | Her kaynak | Gerçek zamanlı veri, otomatik zamanlama | Doğuştan (agent yalnız dosya okur) | Yerel | İnsan süresi (kalibre edilecek) | v2.0 varsayılanı |
| Resmi MCP (salt-okuma modunda) | RevenueCat, PostHog, Amplitude, GA4, Google Ads | ASC, Play, Adapty, Apple Ads | Key, header ya da rol ile | Veri sağlayıcıda kalır; MCP çağrısı yerel istemciden | Ücretsiz | v2.1 adayı, ilk katman |
| Kendi yerel `app-data` MCP (stdio) | ASC (Sales and Reports + Analytics Reports), Play (Developer + Reporting API), Adapty, Apple Ads Platform API | Reklam platformlarının çoğu | Yalnız GET tool'u yazılır | Yerel | Geliştirme eforu (`slot:mcp_build` ile) | v2.1 adayı, resmi MCP olmayan kaynaklar. ASC için 17.4 seçeneği kapanmadan kurulmaz |
| Composio | GA4, BigQuery, Google Ads (GAQL), Meta Ads (insights, campaigns), TikTok Ads (report task), PostHog, Amplitude, Stripe | RevenueCat, Adapty, Superwall, ASC, Play, Apple Ads (14 Ekim 2026 canlı aramada bulunamadı; arama tam katalog değil, doğrulanmadı) | Tool izin listesiyle | Buluta çıkar: her koşuda `UYARI (dış veri)` | Plan | Yalnız Meta Ads ve TikTok Ads okuma raporları |
| Pipedream Connect | 3.000+ app, 10.000+ tool; app başına `mcp.pipedream.com/app/<app>` | | Tool seçimine bağlı | Buluta çıkar; kimlik bilgisi Pipedream'de şifreli | Kişisel kullanım ücretsiz | Composio'nun eksik bıraktığı tek app için yedek |
| ELT + warehouse (Airbyte/Fivetran + BigQuery) | Çok kaynak, tarihsel; Airbyte Apple Search Ads, TikTok, PostHog; Fivetran RevenueCat Lite (özel önizleme), App Store, Google Play | Gerçek zamanlı | Kaynak kimliğine bağlı | Buluta çıkar | Ücretli kalem | Yalnız portföy 3+ app ve warehouse istenirse |

Kaynaklar: [Pipedream Connect MCP](https://pipedream.com/docs/connect/mcp.md) (doğrulandı), [Airbyte Apple Search Ads](https://docs.airbyte.com/integrations/sources/apple-search-ads), [Fivetran RevenueCat](https://fivetran.com/docs/connectors/applications/revenuecat/setup-guide) (doğrulanmadı, orta güven), Composio kapsamı 14 Ekim 2026 `COMPOSIO_SEARCH_TOOLS` canlı sorgusu (salt keşif, veri gönderilmedi; orta güven).

**Composio ve Pipedream'in rolü (net kural):**

| Soru | Composio | Pipedream |
|---|---|---|
| Ne için kullanılır | Yalnız resmi MCP'si yazmayı kısıtlayamayan reklam kaynaklarının okuma raporları: Meta Ads ve TikTok Ads | Composio'da olmayan, resmi MCP'si de olmayan tek bir kaynak gerektiğinde yedek |
| Ne için kullanılmaz | Mağaza (ASC, Play) ve abonelik (RevenueCat, Adapty, Superwall) katmanı (kapsamıyor); resmi salt-okuma MCP'si olan kaynaklar (RevenueCat, PostHog, Amplitude, GA4, Google Ads); yalıtılmış kapsam | İkinci bir bulut kimlik kasası açmak istenmiyorsa hiç; birden çok kaynağı toplu bağlamak |
| İzin | Yalnız `*_GET_INSIGHTS` ve `*_REPORT_*` türü okuma tool'larına izin listesi | Yalnız okuma tool'u seçilir |
| Kapı | Bağlantı kurulumu G4; her koşuda `UYARI (dış veri): <kaynak> raporu → Composio` satırı; müşteri verisi içeriyorsa aynı satır | Aynı |
| Neden | Entegrasyon kuralı: resmi connector'ı olmayan uygulamada entegrasyon platformu; veri buluta çıkar | Kişisel kullanım ücretsiz ama kimlik bilgisi üçüncü tarafta |

**Öneri ve geçiş sırası:**

| Sürüm | Dizilim | Tetik |
|---|---|---|
| v2.0 (bugün) | Manuel export; Pazartesi elle tetiklenen workflow yerel dosyalardan tabloyu doldurur | Varsayılan |
| v2.1 adayı | 1) Resmi MCP'ler salt-okuma modunda (RevenueCat read-only key, PostHog read-only header, Amplitude read, GA4, Google Ads); 2) kendi yerel `app-data` MCP (ASC, Play, Adapty, Apple Ads Platform API, yalnız GET); 3) Composio yalnız Meta ve TikTok okuma raporları | İlk Mod B koşusu manuel yolla geçtikten sonra (red-team kill switch gün 30) ve Pazartesi manuel toplama süresi 30 dk'yı aşarsa (gün 90 kill switch ile aynı eşik, kalibre edilecek); insan kararı |
| Sonraki | n8n self-host toplama job'ı (G4); ELT + BigQuery | Portföy 3+ app ya da tarihsel analiz ihtiyacı |

### 17.4 Secret yönetimi

| Kapsam | Araç | Kural | Kanıt |
|---|---|---|---|
| Kişisel, tek makine | macOS Keychain (`security add-generic-password` / `find-generic-password -w`) | Varsayılan; secret içeriği script çalışırken env'e alınır, `$TMPDIR`'e ya da diske düz yazılmaz | `man security` (yerel); doğrulandı |
| Zamanlanmış ya da ekip işi | 1Password service account (`op read`, `op inject`, `op run`) | Agent kasasına özel service account, yalnız o kasaya okuma; vault ve item adı yerine ID verilir. Saatlik okuma: Business 10.000, Teams ve Individual 1.000; günlük: Business 50.000, Teams 5.000, Individual 1.000 | [1Password rate limits](https://www.1password.dev/service-accounts/rate-limits); doğrulandı. Hangi plan kullanılacağı açık |
| Adlandırma | Her kaynak için ayrı key | Salt-okuma key adı `ro-` önekiyle başlar; yazma key'leri ayrı kasada; key adı ve rolü `state.data_connections[]`'a yazılır, değeri yazılmaz | sentez (dat §8) |
| Selfhost | `.env` dosyaları | Agent `.env` okumaz (self-host kuralı) | Kullanıcının yerel servis kuralı |

**ASC `.p8` kuralı (seçenek a, onaylayan 14 Ekim 2026):** `.p8` anahtarı Keychain'dedir ve agent tarafından okunmaz; Mod B ve F9'da ASC verisi manuel export'la gelir. Bu kural ayrıca oturum düzeyinde zorlanabilir: sandbox yapılandırması `**/*.p8` ve Keychain okumasını reddedecek biçimde kurulur (tasarım turunda bir sandbox yapılandırmasında gözlendi; her kurulumda kullanıcı kendi yapılandırmasında doğrular). Kuralı değiştirecek seçenekler v2.0'da uygulanmaz, ilk Mod B koşusundan sonra açık karar olarak yeniden değerlendirilir:

| Seçenek | Ne | Artı | Eksi | Durum |
|---|---|---|---|---|
| (a) Kural aynen | Agent anahtarı okumaz; manuel export | Sıfır anahtar riski; bugün çalışır | Haftalık insan süresi | v2.0 kararı |
| (b) `ro-` önekli ikinci key | Yalnız `Sales and Reports` rolünde ayrı Team key; agent bu key'le bağlanır | Otomatik toplama | Yeni bir key'in agent bağlamına girmesi; kural değişikliği (G4) | v2.1 adayı |
| (c) Yardımcı script | Key'i okuyup yalnız rapor dosyası yazan yerel script; agent key'i görmez, dosyayı okur | Anahtar agent bağlamına girmez | Script bakımı; script'in kendisi G4 ile kurulur | v2.1 adayı (yapı taslağı önerisi) |

Destek: `library:guvenlik/secrets-management` (`slot:ci_cd` varsayılan bağı); secret taraması `slot:security_review` ile.

### 17.5 Metrik sözlüğü

Tek tanım dosyası `.appbuilder/metrics.yaml`'dır (Ek D makine okunur hali). Kurallar:
- Pazartesi tablosunun (15.1) her satırı ve her kapı ölçütünün `olcum.kaynak` alanı bu sözlükteki bir metrik `id`'sine bağlanır; sözlükte olmayan metrik kapıya giremez.
- Her metrik bir birincil ve en fazla bir yedek kaynak taşır; ikisi arasındaki fark K9'da hesaplanır, fark > %10 ise ölçüm düzeltme işi açılır (bkz. Bölüm 15).
- C dalında haftalık gelir kartının tek birincil kaynağı RevenueCat'tir; mağaza ham verisi yedek ve mutabakat içindir (dat §3).
- Formül ve pencere değiştirmek kapı ölçütünü değiştirir: değişiklik `gates/K*.md` hash'ini değiştirir ve kapı paketi `netleştir` olur (Ek B, Ek C).

```yaml
# .appbuilder/metrics.yaml (alıntı, taslak)
schema_version: "0.1"
metrikler:
  - id: rpd_d60
    ad: "Revenue per download, D60"
    dal: [C]
    formul: "kohort geliri (D60) / kohort indirmesi"
    birim: USD
    kaynak:
      birincil: {ad: revenuecat, sorgu: "charts: revenue (kohort D60)", manuel: "F9/raw/{date}/revenuecat-revenue.csv"}
      yedek:    {ad: asc, sorgu: "Sales and Trends, proceeds", manuel: "F9/raw/{date}/asc-sales.csv"}
    pencere: "60 gün kohort"
    min_orneklem: 1000          # indirme; v1 §13.5 kapısı
    kullanildigi: [K7.C, K8.C, pazartesi.C]
  - id: nrr
    ad: "Net revenue retention"
    dal: [B]
    formul: "(başlangıç MRR + genişleme - daralma - churn) / başlangıç MRR, 12 ay"
    birim: oran
    kaynak:
      birincil: {ad: billing, sorgu: "Stripe MRR hareketleri", manuel: "F9/raw/{date}/stripe-mrr.csv"}
    pencere: "12 ay"
    min_orneklem: null          # kalibre edilecek
    kullanildigi: [K8.B, K9P, pazartesi.B]
  - id: haftalik_aktif_baglanti
    ad: "Haftalık aktif bağlantı"
    dal: [T]
    formul: "son 7 günde en az 1 başarılı tool çağrısı yapan benzersiz bağlantı"
    birim: adet
    kaynak:
      birincil: {ad: sunucu_log, sorgu: "Langfuse ya da sunucu log'u, tool_call event'i", manuel: "F9/raw/{date}/tool-calls.csv"}
      yedek:    {ad: claude_plugin_usage, sorgu: "Usage sekmesi", manuel: "ekran görüntüsü"}
    pencere: "7 gün"
    min_orneklem: null
    kullanildigi: [K7.T, pazartesi.T]
```

Not: `nrr` ve `haftalik_aktif_baglanti` tanımları sentezdir; eşik ve `min_orneklem` ilk üründe kalibre edilir.

### 17.6 Toplama sıklığı ve doğrulama adımı

**Sıklık kuralları:**

| Kaynak | Kural | Neden | Kanıt |
|---|---|---|---|
| Play yorumları | En az haftada bir, tercihen günlük çekilir ve yerelde biriktirilir; manuel modda Pazartesi export'u 7 günü kapsamalı | API yalnız son 1 haftanın yorumlarını döndürür | doğrulandı ([Reply to Reviews](https://developers.google.com/android-publisher/reply-to-reviews)) |
| ASC Analytics `ONGOING` | En az haftada bir çekilir | Uzun süre çekilmeyen istek `stoppedDueToInactivity` olur | doğrulandı |
| ASC ilk kurulum | 2 gün tampon | İlk rapor 1-2 günde üretilir | doğrulandı |
| RevenueCat Charts | Haftalık koşu tek seferde 25'ten az chart çeker, sonuç önbelleğe alınır | 25/dk limit | doğrulandı |
| GA4 | Haftalık rapor tek `batchRunReports` | Kota mülke yapılan tüm isteklerle paylaşılır | doğrulandı |
| TikTok | Rapor en erken 12 saat sonra okunur | ~11 saat veri gecikmesi | doğrulanmadı (orta güven; ikincil) |
| Manuel mod | F1B.0: beklenen dosyalar var, tarih aralığı ≥ 90 gün, başlık satırları şablona uyuyor; F9: haftalık dosya seti tam | Deterministik giriş kontrolü (Bölüm 7.1) | sentez |

**Doğrulama adımı (her bağlantı için, kurulum alt workflow'unun son adımı):**

```
1. bağla              → doğrula: whoami / list çağrısı döner (hesap ve app kimliği G0 kanıtıyla eşleşir)
2. yazma tool'u dene  → doğrula: 403 döner ya da tool listede yok
3. rol kanıtı         → doğrula: konsoldaki rol ya da kapsam ekranı F1/veri-baglantilari.md'ye eklendi
4. kayıt              → state.data_connections[] satırı: {kaynak, yol (mcp|app-data|composio|manuel), key_adi (ro-...), rol, dogrulama_tarihi, dis_veri: true|false}
```

Meta için ek adım: OAuth onay ekranında salt-okuma kapsam katmanı çıkıyorsa seçilir ve ekran görüntüsü kanıta eklenir; çıkmıyorsa MCP yerine `ads_read` token yolu kullanılır (17.1).

### 17.7 Kurulum yeri ve kapısı

| İş | Nerede koşar | Kapı | v2.0 durumu |
|---|---|---|---|
| Manuel export | İnsan; dosyalar `{artifact_root}/<slug>/F1/raw/` ya da `F9/raw/{date}/` | Yok (insan işi) | Varsayılan |
| Pazartesi toplama ve tablo | Elle tetiklenen workflow, app klasörü (`{artifact_root}/<slug>/`) | Yok (salt-okuma); ücretli veri çağrısı varsa `budget.py` | v2.0 yolu |
| Gözetimsiz koşu | Yalnız iTunes Search API GET ve yerel dosya işleri (ör. aylık `slot:aso_audit`, kapı paketi yaşlanma kontrolü) | G4 | ASC, Play, RevenueCat API çağrısı gözetimsiz koşuda yasak; kural değişmez |
| Resmi MCP bağlantısı | Kurulum alt workflow'u F1B-connect | G0 (hangi hesap, hangi app) + G4 (kalıcı yapılandırma), alt workflow sınırında | v2.1 adayı |
| Yerel `app-data` MCP | Kod reposu ya da plugin geliştirme reposu altında, stdio | G4; secret 17.4 kurallarıyla | `slot:mcp_build` ile üretilir; hazır yöntem yok |
| Composio bağlantısı | Overlay bağı (Bölüm 21.1) | G4 + `UYARI (dış veri)` | v2.1 adayı, yalnız Meta/TikTok |
| n8n toplama job'ı | Self-host n8n (overlay bağı) | G4 (n8n aktifleştirme kalıcı yapılandırmadır) | Sonraki sürüm adayı |

Gerekçe: gözetimsiz koşu gözetimsiz çalışır; web yok, dışarı yazma yok, ücretli model yok kuralları ASC, Play ve RevenueCat çağrılarını dışarıda bırakır (red-team bulgu 4; gözetimsiz koşu kuralları).

**Bölüm 17 slot eşlemesi** (Bölüm 21.1):

| İş | Slot | Destek slot'ları | Not |
|---|---|---|---|
| Bağlantı kurulumu ve doğrulama kontrol listesi | `slot:data_connection` | `slot:data_profiling` | `phase:data-connect` (`dogrulanmis`); v1'de `data_mode: manuel` yolu zorunlu, bağlantı yolu G0 + G4 |
| Yerel salt-okuma MCP üretimi | `slot:mcp_build` | `slot:ci_cd` | Varsayılan bağ `library:mcp-entegrasyon/mcp-server-builder` |
| MCP kalite ölçümü | `slot:mcp_eval` | | `workflow:z2o-os:mcp-server-eval` |
| Bağlantı arızası teşhisi | `slot:data_connection` | | Kişisel tanı aracı overlay ile bağlanır; yoksa 17.6 doğrulama adımları elle |
| Entegrasyon platformu (Composio vb.) | `slot:data_connection` | | Yalnız overlay bağı; her koşuda `UYARI (dış veri)` |
| Secret | `slot:ci_cd` | `slot:security_review` | `library:guvenlik/secrets-management` |
| n8n toplama job'ı (sonraki sürüm) | (slot yok) | | Kalıcı yapılandırma (G4); overlay bağı |
| Mobil ölçüm ve atıf kurulumu (MMP, SKAN, ATT) | `slot:mobile_attribution` | `slot:analytics_instrumentation` | `phase:mobile-attribution` (`taslak`; mobil ölçüm boşluğu) |
| Birleşik app KPI raporu | `slot:kpi_report` | `slot:product_analytics` | `phase:kpi-report` (`taslak`) + `script:metrics.py compute` |

