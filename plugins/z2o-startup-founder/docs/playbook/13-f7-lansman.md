## 13. F7 Lansman ve ilk dağıtım

F7, K6 onaylı paketlerin yayına çıktığı ve ilk kullanıcı dalgasının geldiği fazdır. Dal başına "lansman" farklıdır: C'de içerik sistemi ve ilk 1.000 indirme, B'de tasarım ortaklarından ilk ödeyen müşterilere geçiş ve bir duyuru dalgası (sales-led üründe tek lansman anı yoktur), T'de dizinlerde ilk aktif bağlantılar. Kapı K7 TRAKSİYON'dur (bkz. 13.8).

**Ortak kurallar**

| Kural | Açıklama | Kaynak |
|---|---|---|
| Üretim agent, yükleme insan ya da onaylı araç | Her yayın `slot:content_pipeline` → onay paketi (`slot:approval_package`, G1) → `slot:publish_handoff` (gönderi zamanlayıcıya taslak) zincirinden geçer; final üretim ve yayın yalnız onaylı paketten | Bölüm 21.3; G1 tanımı |
| Agent Reddit'e otomatik post atmaz | Reddit, HN ve topluluk platformlarında agent yalnız taslak ve izleme yapar; gönderimi kurucu hesabı yapar | brd §3 |
| Yorum yanıtı otomatik değil | Agent taslak yazar, insan onaylar ve gönderir (v2.0'da mağaza API anahtarları agent tarafından okunmadığı için yanıtı insan girer); Google otomatik yanıtı önermez | brd §6; [Google Play reply-to-reviews](https://developers.google.com/android-publisher/reply-to-reviews) |
| AI etiket ve yasak iddia | 12.6 etiket sütunu ve U8 her yayında yeniden uygulanır | 12.4, 12.6 |
| Ölçüm lansman günü başlar | Pazartesi tablosu (Bölüm 15.1) ilk haftadan dolar; K7 ölçütleri yalnız tabloda olan satırlardan okunur | 12.7 |
| Ücretli dağıtım kovası | Micro creator ödemesi ve reklam `ad_spend` kovasıdır, `always_ask`; video ve görsel üretimi (`slot:video_production`, `slot:image_generation`) `tooling` | Bölüm 4.8 |

**Dal özeti**

| Alt bölüm | Dal C | Dal B | Dal T |
|---|---|---|---|
| 13.1 Organik içerik | Slideshow + founder video sistemi (v1 §9) | Kanıt içeriği: vaka, teknik doküman, webinar | Geliştirici içeriği, örnek prompt, changelog |
| 13.2 Lansman kanalları | PH opsiyonel; Reddit katılım önce | PH zorunlu, niş topluluk, basın son değil | Show HN + GitHub + PH zorunlu |
| 13.3 İlk dağıtım | İlk 1.000 indirme | Tasarım ortağı → ilk ödeyen → marketplace | Dizin bağlantıları → Verified sinyali |
| 13.4 Founder-led | TikTok/Reels founder video | LinkedIn kurucu içeriği, TLA | Geliştirici içeriği, demo |
| 13.5 Topluluk | WhatsApp/Telegram duyuru, gerekirse Discord | Slack/Discord müşteri kanalı | Discord + GitHub Discussions |
| 13.6 Yorum | App Store ve Play, AI özetleri | G2/Capterra | GitHub issue, HN yorumları |

### 13.1 Organik içerik sistemi (C)

**Dal C (v1 §9 giriş ve §9.1, §9.2, §9.5, §9.6, aynen).**

**v1 §9 Organik büyüme ve içerik sistemi**

Organik dağıtım opsiyonel değil: reklam yalnız tutan organiği büyütür. Sistem dört parçadan oluşur: ısınmış bir TikTok/Instagram hesabı, tek bir format (6 slaytlık slideshow veya 15-30 saniyelik founder videosu), 50 hook'luk bir banka ve tutan içeriğin 6-8 hafta boyunca tekrar atılması. Bu bölüm Bölüm 3 ve 6 hazır olmadan başlamaz; aksi halde gelen kullanıcı tutmaz.

**v1 §9.1 Kaynak dokümandaki iddiaların doğrulama durumu**

| İddia | Durum | Dayanak |
| --- | --- | --- |
| TikTok 2 gün / 7 gün ısınma (shadowban önleme) | Resmi dayanak yok; folklor | TikTok'un resmi açıklaması: takipçi sayısı ve önceki performans "doğrudan faktör değil" ([TikTok Newsroom](https://newsroom.tiktok.com/en-us/how-tiktok-recommends-videos-for-you/)). Zararsız, 2-3 gün yap ama sonuç bekleme |
| Link in bio reach'i öldürür | Instagram için yanlış; TikTok için kanıt yok | Mosseri: "reach'i bir şekilde etkilemez" ([Social Media Today](https://www.socialmediatoday.com/news/instagram-doesnt-penalize-posts-that-include-link-in-bio/753899/)). SEARCH ON APP STORE CTA'sı yine de doğru: marka araması App Store sıralamasını ve ücretsiz kurulumu artırır |
| "200-view jail" | Resmi terim değil; mekanik kısmen doğru | Instagram resmi: düşük çözünürlüklü, filigranlı, çoğunlukla metin ve daha önce paylaşılmış reel'ler daha az gösterilir ([Instagram](https://about.instagram.com/blog/announcements/instagram-ranking-explained)) |
| Günde 5 post | Aşırı | 11 milyon post analizi: haftada 2-5 post, post başına +%20 izlenme; 6-10 post +%36; 11+ post +%44 ([Hypebot](https://www.hypebot.com/hypebot/2025/10/how-often-should-you-post-on-tiktok.html), üçüncü taraf) |
| Aynı videoyu 6-8 hafta tekrar at | TikTok'ta çalışabilir, Instagram'da cezalı | Instagram "daha önce paylaşılmış" içeriği düşürüyor; TikTok topluluk kuralları "yeni veya yaratıcı düzenleme olmadan yeniden üretilmiş" içeriği FYF dışı sayıyor ([TikTok](https://www.tiktok.com/community-guidelines/en/integrity-authenticity)). Hook'u ve ilk slaytı değiştirerek tekrar at |
| TikTok carousel (slideshow) performansı | Doğru yönde | \~700 bin post: carousel +%3 reach, +%81 etkileşim oranı, \~%33 daha az paylaşım ([Fanpage Karma](https://www.fanpagekarma.com/insights/?p=12873)) |

**v1 §9.2 Format: slideshow + hook + sabit CTA**

| Slayt | İçerik |
| --- | --- |
| 1 | Kanca başlığı: sharp pain veya doctor-not-accuser ("Sabahları belin tutuluyor mu?") |
| 2-5 | Değer: 4 taktik / 4 hata / 4 gerçek, her slayt tek cümle |
| 6 | Aha ekranı görseli + büyük harfle SEARCH '\[APP ADI\]' ON THE APP STORE; 6 hafta değiştirme |

Kısa video versiyonu: ilk 2 saniye hook, orta değer + aha ekranı, son 2 saniye app adı + neden indirsin + search CTA.

**v1 §9.5 Kadans ve platform kuralları (2026)**

| Platform | Kadans | Sıralama sinyali | Kaynak |
| --- | --- | --- | --- |
| TikTok | Büyüme fazında günde 1-2, haftada 6-10; tutanı Spark Ads ile büyüt | Resmi: caption, ses, hashtag; transkript indeksleme üçüncü taraf iddiası | [Hypebot](https://www.hypebot.com/hypebot/2025/10/how-often-should-you-post-on-tiktok.html), [Spark Ads](https://ads.tiktok.com/help/article/spark-ads) |
| Instagram Reels | Haftada 3-9 (Buffer, 2,1 milyon post: 6-9 post reach +%18) | Mosseri: izlenme süresi, beğeni, gönderim (sends); takipçi dışı için sends; trial reels ile takipçi dışına test | [Social Media Today](https://www.socialmediatoday.com/news/instagram-shares-algorithm-insights-2025/738034/), [Buffer](https://buffer.com/resources/how-often-to-post-on-instagram/) |
| Her ikisi | %70 AI destekli üretim + %30 ham founder | Toplu veya yetkisiz otomasyonla işletilen hesaplar yasak; gerçekçi sentetik medya açıkça işaretlenmeli | [TikTok kuralları](https://www.tiktok.com/community-guidelines/en/integrity-authenticity) |

Türkiye bağlamı: TikTok 18+ reklam erişimi 44,9 milyon (yetişkinlerin %68,6'sı, +%14,8), Instagram 62,3 milyon (%92,1) ([DataReportal 2026](https://datareportal.com/reports/digital-2026-turkey)); Türkiye'de Instagram Reels en az TikTok kadar önemli.

**v1 §9.6 AI agent ile içerik otomasyonu**

İş akışı: hook bankası (Google Sheet, 50 hook) → agent prompt'u ("her hook için 6 slayt: 1 kanca, 2-5 değer, 6 SEARCH ON APP STORE + aha ekranı") → hesapları bağla → haftada 6-10 post zamanla, aynı saat.

| Araç | Ne yapıyor | Fiyat | Not |
| --- | --- | --- | --- |
| [Volume](https://tryvolume.app/) | Slideshow editörü, Claude/ChatGPT/Codex entegrasyonu, zamanlanmış kampanya, TikTok + IG | Core 29,99 USD/ay (60 post), Pro 69,99 USD/ay (300) | Scratch AI kurucularının ürünü; "720 bin izlenme" iddiası bağımsız doğrulanmadı |
| Açık kaynak gönderi zamanlayıcı (`slot:publish_handoff`) | Agent → slayt → TikTok taslak kutusu; 28+ kanal | Açık kaynak / ücretli plan | "Yeni hesapta doğrudan yayın = shadowban" iddiası kaynaksız |
| Make.com + LLM + Canva API | Kendi pipeline'ın | Kullanıma göre | En esnek, en çok bakım |

Kural: Otomasyon yalnız dağıtımı çözer; save/share almayan içerik 200-300 kişide durur. Üretim AI ile, hook seçimi ve founder videosu insanla.

**v2 eşlemesi ve işletme kuralları (C).**

| v1 öğesi | v2 karşılığı |
|---|---|
| "Bölüm 3 ve 6 hazır olmadan başlamaz" | F2 (K2) ve F4-F5 (K5) geçilmeden F7 açılmaz; K7.C, Ek H gereği K5.event PASS ister |
| Hook bankası (§9.3) | `F6/kreatif-bankasi.md` (bkz. 12.6) |
| Agent prompt'u ve zamanlama (§9.6) | `slot:content_pipeline` her hook için slideshow ve kısa video taslağı üretir, G1'de durur; onaylı paket `slot:publish_handoff` ile gönderi zamanlayıcıya taslak olarak verilir (self-host zamanlayıcı `tooling` dışı). Volume ücretli alternatiftir (`tooling`, `budget.py`) |
| "Hesapları bağla" | Gönderi zamanlayıcının kanal bağlantısı kalıcı yapılandırmadır: ilk kurulum G4 |
| %70 AI + %30 ham founder | AI üretimi 12.6 etiket kontrolünden geçer; founder videosu insan çeker, agent yalnız altyazı ve kesim yapar |
| Tutanı tekrar at | Tekrarda hook ve ilk slayt değişir (Instagram ve TikTok kuralı); tekrar sayısı ve tarih `F7/icerik-takvimi.md`'de |
| Platform politikası | Yayın öncesi `sosyal-medya/social-platform-policy-gate` |

Founder video aynı kreatifle YouTube Shorts'a da yüklenebilir (ek maliyet yok); YouTube anılmasının AI görünürlüğüyle güçlü korelasyonu tek vendor aktarımıdır (doğrulanmadı), karar kuralı değildir.

**Dal B.** Organik sistem hacim değil kanıt varlığı üretir: vaka çalışması, teknik doküman, webinar, karşılaştırma içeriği (12.2 GEO sayfalarıyla aynı kaynak). B2B'de içerik başarısı formel stratejiden çok temel pazarlama kaslarına bağlı bulundu (CMI 2025, ikincil özet; doğrulanmadı, orta güven). Kadans önerisi (sentez): haftada 1 uzun içerik + 2-3 LinkedIn kurucu gönderisi (13.4).

**Dal T.** Geliştirici içeriği: "nasıl yaptım" yazısı, örnek prompt ve tarif sayfaları, changelog, kısa demo; GitHub README dağıtımın parçasıdır. Raycast, Notion, Gemini CLI gibi ücretsiz yüzeyler ek kanal olarak açılır (12.3).

### 13.2 Lansman kanalları kural tablosu

| Kanal | Resmi kural (2026) | Dal C | Dal B | Dal T | Agent'ın işi | Kanıt | Kaynak |
|---|---|---|---|---|---|---|---|
| Product Hunt | Doğrudan upvote istemek yasak ("ziyaret et ve yorum yap" denebilir); şirket hesabı yasak, kişisel hesap şart; maker kendi ürününü hunt'layabilir; önerilen saat 12:01 am PT; önemli yeni iterasyonla tekrar launch serbest | Opsiyonel; yalnız geri bildirim + backlink | Zorunlu | Zorunlu | Listing metni, ilk yorum, görsel, takvim taslağı; mesajlarda "upvote" kelimesi geçmez | doğrulandı | [Product Hunt Launch Guide](https://www.producthunt.com/launch) |
| Product Hunt 2026 öne çıkarma | "Featured" çıtasının yükseldiği, hunter bildiriminin kalktığı ve yorum derinliğinin ağırlığının arttığı yalnız ikincil kaynakta | | | | Hedef metrik upvote değil yorum sayısı ve trial; featured beklentisi plan girdisi değil | doğrulanmadı | [Causo rehberi](https://hub.causo.ai/guides/product-hunt-launch-2026-realistic-playbook) |
| Show HN | Uygun: kullanıcının hemen deneyebileceği, kendi yaptığın ürün. Konu dışı: blog, kayıt sayfası, bülten, liste, landing page, fundraiser. Arkadaştan oy veya yorum istemek yasak (voting ring) | Uygulanmaz | Yalnız geliştirici kitlesi olan SaaS | Zorunlu | Başlık "Show HN:" ile; ilk yorum "nasıl ve neden yaptım" taslağı. Kapı: kayıtsız demo ya da açık kaynak repo yoksa Show HN yapılmaz | doğrulandı | [Show HN kuralları](https://news.ycombinator.com/showhn.html) |
| Reddit | Site geneli: içerik manipülasyonu ve sahte etkileşim yasak; ayrıntı subreddit moderatöründe, çoğu kendi tanıtımını yasaklar. "%10 kuralı" resmi metinde bulunamadı | Katılım önce | Niş subreddit, katılım önce | Katılım önce | Yalnız taslak ve izleme; kurucu hesabı 30 gün yorumla katkı, bağlılık açık yazılır, çoklu hesap ve DM yok (sentez kural). Ölçek gerekiyorsa Reddit Ads (`ad_spend`) | doğrulanmadı (orta güven, kural); doğrulanmadı (%10) | [Redship](https://redship.io/blog/reddit-self-promotion-rules-2026) |
| Reddit ve AI görünürlüğü | Semrush (Tem-Eki 2025): Reddit ChatGPT'nin en çok atıf verdiği alan adı kaldı ama Eylül 2025 ortasında payı sert düştü; 2026 ilk yarı payı (%28,9) yalnız ikincil aktarım | | | | Reddit katılımı geri bildirim + GEO içindir; tek atıf kaynağına bağımlı plan yapılmaz | doğrulanmadı (orta güven, 2025); doğrulanmadı (2026 rakamı) | [Semrush AI Visibility Index](https://www.semrush.com/news/433086-3-months-of-ai-visibility-index-data-heres-what-weve-learned-about-ai-search/) |
| Basın | 2026'ya özgü birincil veri yok | Son sırada (önce kanıtlanmış organik) | Niş yayın + kurucu hikayesi | Geliştirici bülteni ve podcast | Basın bülteni ve medya listesi taslağı; gönderim G1 (envanter boşluğu 16: PR yürütme) | doğrulanmadı | brd §3 |
| Dizinler (Claude, ChatGPT, registry) | 12.3 | Opsiyonel | Entegrasyon varsa | Zorunlu | Listing güncellemesi, sürüm notu | 12.3 | 12.3 |

Kural: lansman günü takvimi (`F7/lansman-plani.md`) kanal başına saat, sorumlu (insan), onaylı paket kimliği ve geri dönüş planını taşır; `slot:gtm_launch_plan` ile hazırlanır, momentum planı aynı slotla eklenir.

### 13.3 İlk dağıtım sırası

**Dal C (v1 §9.8, aynen).**

**v1 §9.8 İlk 1.000 indirme sırası**

1. Hesap ısınma 2-3 gün + 50 hook bankası (0 USD).
2. Founder video + slideshow, günde 1-2, SEARCH CTA: ilk 100 (0 USD).
3. 5 Reddit + 5 directory'ye tek post (ilk 10 geri bildirim; ölçek için değil).
4. Micro creator: 10 creator × 10 bin izlenme, görüntüleme başı ödeme (Bölüm 10.4): ilk 1.000.
5. CAC < LTV ise Meta / TikTok paid (Bölüm 10).

v2 notları: "Bölüm 10.4" ve "Bölüm 10" v2'de Bölüm 14.1'dir. Adım 3'teki Reddit postu 13.2 Reddit satırına tabidir (kurucu hesabı, katılım önce, agent post atmaz). Adım 4 `ad_spend` kovasından, `always_ask` ile; creator CPM aralığı (v1 §10.4) doğrulanmadı. Adım 5, C dalında paid'in `start_after: K7` kuralıdır (organik tutma kanıtı); ölçüt v2'de "CPI < RPD" ile okunur (K8, Bölüm 14). Product Hunt C dalında opsiyoneldir (13.2).

**Dal B.** Sales-led ve PLG+sales üründe tek "lansman" anı yoktur; F7 bir duyuru dalgasıdır ve tasarım ortağı kulvarı F1'den beri açıktır (`start_after: K1A`).

| Sıra | Adım | Ölçüm | Kaynak |
|---|---|---|---|
| 1 | İlk 10 tasarım ortağının aktivasyon durumu ve ödeme niyeti | Ortak başına aktivasyon tarihi (`activated` event'i) | Bölüm 6.5, 10.5 |
| 2 | Ortaklardan ilk ödeyen müşterilere geçiş: teklif, sözleşme, fatura | İmzalı sözleşme sayısı, ilk fatura tarihi | `slot:b2b_sales` |
| 3 | Duyuru dalgası: PH, niş topluluk, LinkedIn kurucu içeriği (13.4), vaka çalışması | Visitor → signup, PQL | 13.2 |
| 4 | Marketplace eşikleri: HubSpot 3 aktif kurulum, Slack 10 aktif workspace (inceleme boyunca korunur) | Kurulum sayısı | [HubSpot](https://developers.hubspot.com/docs/apps/developer-platform/list-apps/listing-your-app/app-marketplace-listing-requirements), [Slack changelog](https://docs.slack.dev/changelog/2026/09/01/slack-marketplace-install-requirement) |
| 5 | Eşik dolunca başvuru (12.3 paketiyle, G1) | Başvuru tarihi | 12.3 |
| 6 | Enterprise ICP varsa AWS/Microsoft private offer hazırlığı (F8 kulvarı) | | Bölüm 14.6 |

**Dal T.** Başvurular F5 başında açıldı; F7'de amaç ilk aktif bağlantılardır.

| Sıra | Adım | Ölçüm | Kaynak |
|---|---|---|---|
| 1 | Listelenen her dizinde kurulum ve ilk başarılı tool çağrısı | Haftalık aktif bağlantı, kullanıcı başı çağrı | 12.7 M6 |
| 2 | Show HN + GitHub + PH duyurusu | Kurulum kaynağı | 13.2 |
| 3 | İlk 30 gün tool hata oranı ve kullanım izlenir; hatalar doküman ve tool açıklamasına bağlanır | Hata oranı | [Claude verification](https://claude.com/docs/connectors/verification) |
| 4 | Verified incelemeye otomatik yükselme sinyalleri: kullanım ve kalite (başvuru yok); `z2o-os:mcp-server-eval` ile kalite ölçümü tekrarlanır | Eval başarı oranı | [Claude verification](https://claude.com/docs/connectors/verification) |
| 5 | Ek ücretsiz yüzeyler: Gemini CLI uzantı galerisi, Raycast, Open VSX | Kanal başına kurulum | 12.3 |

"İlk 50 aktif bağlantı" döngüsü T dalı için sentezdir, kalibre edilecektir (bkz. Bölüm 6.5).

### 13.4 Founder-led içerik

**Dal C (v1 §9.4, aynen).**

**v1 §9.4 Founder-led content**

Günde 1, 15-30 saniye, ham, altyazılı: "bugün şunu denedim, battı / tuttu". İnsanlar app değil hikaye takip eder. Veri sınırlı: sağlık-teknoloji kurucuları 18 ayda marka hesabının 4 katı nitelikli inbound aldı (5WPR, 50 kurucu, [eMarketer](https://www.emarketer.com/content/linkedin-engagement-strongly-favors-posts-health-tech-founders-over-brands)); LinkedIn verisi, TikTok'a doğrudan taşınmaz.

**Dal B.** LinkedIn kurucu profili şirket sayfasından önce gelir. Thought Leader Ads (founder/uzman profilinden reklam) şirket sayfası reklamından önce denenir; tek ajans verisi: medyan CTR %2,68, CPC 2,29 USD, single image CTR %0,42, CPC 13,23 USD (doğrulanmadı, tek kaynak) ([ZenABM](https://zenabm.com/blog/linkedin-ads-benchmarks)). Aynı veri yüksek CTR'nin pipeline'ı öngörmediğini söyler; ölçüt pipeline'dır. TLA harcaması `ad_spend` ve F8 kulvarıdır (`start_after: F6`). Üretim `slot:social_content`; z2o-outreach-growth etkinliği doğrulanmadı.

**Dal T.** Geliştirici içeriği: kurucu GitHub ve X hesabından yapım notları, demo, sürüm notu; X için `slot:social_content`. Kadans sentezdir: her sürümde 1 changelog + 1 kısa demo.

### 13.5 Topluluk kanalları

| Kanal | 2026 verisi | Ne zaman | Açılış eşiği | Kanıt | Kaynak |
|---|---|---|---|---|---|
| Discord | 200 milyon+ aylık aktif kullanıcı (şirket beyanı) | T ve geliştirici ürünlerinde destek + roadmap; güçlü hobi kimliği olan C | 100 aktif kullanıcı olmadan sunucu açılmaz (boş sunucu negatif sinyal) | doğrulanmadı (orta güven, veri); sentez (eşik) | [Bloomberg](https://www.bloomberg.com/news/articles/2026-01-12/discord-s-ipo-will-test-whether-its-freewheeling-culture-can-survive-wall-street) |
| WhatsApp Kanalları | WhatsApp geneli 3 milyar+ MAU; Kanallar için 500 milyon MAU rakamının tarihi çelişkili | C, TR ve gelişen pazarda tek yönlü duyuru; push'un yedeği | Lansmanda açılabilir (tek yönlü) | doğrulanmadı (orta güven, genel); doğrulanmadı (Kanallar tarihi) | [Gulf News](https://gulfnews.com/technology/media/whatsapp-channels-crosses-500-million-monthly-active-users-1.1700070713316) |
| Telegram | 2025-2026 birincil veri yok | TR ve Doğu Avrupa'da WhatsApp ile aynı kural | Aynı | doğrulanmadı | brd §4 |
| GitHub Discussions | | T: issue dışı soru, fikir, gösteri | Repo public olduğunda | sentez | brd §8 |
| Slack/Discord müşteri kanalı | | B: müşteri başına paylaşılan kanal ya da topluluk | İlk ödeyen müşteriyle | sentez | brd §8 |

Topluluk yönetimi `sosyal-medya/creator-community-marketing`; kanal açılışı ve moderasyon kuralları `F7/topluluk.md`. Kanaldan gelen tema ve şikayetler 13.6 yorum döngüsüne ve F9 tablosuna akar.

### 13.6 Yorum ve itibar operasyonu

**Ortak döngü.** Günlük çekim (insanın verdiği export ya da panel), tema etiketi, 1-3 yıldız ve hata bildirenlere önce yanıt taslağı, onay, gönderim; düzeltme sürüme girince aynı kullanıcılara tekrar yanıt ve sürüm notuna yazım. Yorum toplama otomasyonu envanterde yok (boşluk 15): `review-collector` skillset adayı; v2.0'da `aso-mobil/app-ratings-reviews` export dosyasıyla çalışır.

| Konu | Kural | Karar kuralı | Kanıt | Kaynak |
|---|---|---|---|---|
| iOS istem planı | 365 günde en çok 3 istem; sistem karar verir | Üç an F4'te seçilir: (1) ilk aha ya da aktivasyon, (2) ilk seri/başarı ya da ilk ödemeden sonraki 7. gün, (3) büyük sürüm ya da ilk yenileme. Hangi üçlünün seçildiği ürün kararıdır (sentez) | doğrulandı (kota) | [Apple Ratings and reviews](https://developer.apple.com/app-store/ratings-and-reviews/) |
| Android istem | Ön filtre sorusu yasak; kota gizli | Ayrı kural seti (12.1) | doğrulandı | [Android In-App Review](https://developer.android.com/guide/playcore/in-app-review) |
| App Store yanıtları | Her yoruma tarihinden bağımsız yanıt; kullanıcı bildirim alır ve yorumunu güncelleyebilir; yanıtın son hali görünür; yanıt 24 saate kadar beklemede kalabilir; yetki Account Holder, Admin, Customer Support; spam ve hakaret için "Report a Concern" (kullanıcı bildirim almaz); fatura ve indirme sorunu Apple Support'a yönlendirilir | 1-3 yıldız ve teknik sorun önce; düzeltme sonrası tekrar yanıt | doğrulandı | [Apple Ratings and reviews](https://developer.apple.com/app-store/ratings-and-reviews/), [ASC respond to reviews](https://developer.apple.com/help/app-store-connect/monitor-ratings-and-reviews/respond-to-reviews) |
| Play API sınırları | Yalnız son bir hafta içinde oluşturulan ya da düzenlenen yorumlar çekilebilir; yanıt en çok 350 karakter düz metin; GET 200/saat, POST 2.000/gün; Google otomatik yanıtı önermez | Play yanıt şablonu 350 karakter; eski yorumlar için haftalık CSV export | doğrulandı | [Google Play reply-to-reviews](https://developers.google.com/android-publisher/reply-to-reviews) |
| ASC API | Yanıt oluşturma ve silme endpoint'i (customerReviewResponses); API ile yorum okuma ayrıntısı bu doğrulamada okunmadı | v2.0'da kullanılmaz: mağaza API anahtarları agent tarafından okunmaz; yorum yanıtı ASC arayüzünden insanla | doğrulanmadı (orta güven) | [ASC API](https://developer.apple.com/documentation/appstoreconnectapi/customer-review-responses) |
| AI yorum özetleri | Apple (ABD + 8 storefront, İngilizce) ve Play özetleri tekrar eden şikayeti ürün sayfasının üstüne taşır | Tekrar eden tek şikayet = P1 ürün hatası; özet haftalık izlenir | doğrulandı (Apple); doğrulanmadı, orta güven (Play) | 12.1 |
| Kriz tetikleyicisi | 2026'ya özgü birincil kaynak yok | Tetik: 24 saatte 1-2 yıldız oranı 2 katına çıkarsa ya da tek temada 10+ yorum. Adımlar: phased release durdurma (insan), tek cümle durum notu (in-app + sosyal, G1), etkilenen yorumlara aynı gün yanıt, düzeltme sürümünde sürüm notu. Eşikler sentezdir, ilk lansmanda kalibre edilir | sentez | brd §6 |
| B: review siteleri | AI cevaplarında review sitesi alıntısı güvenilen sinyal | G2/Capterra'da ilk 10 review aktif toplanır; G2/Capterra yorum yönetimi kuralları araştırılmadı (brd açık soru 6) | doğrulanmadı (orta güven) | [G2 2025](https://research.g2.com/cmos-2025-buyer-behavior-report-research-g2) |
| T: GitHub ve HN | Issue ve HN yorumları itibar yüzeyidir | Issue'lara SLA (12.5 destek), HN yorumlarına kurucu yanıtı | sentez | brd §8 |

Ölçüm: yanıt süresi medyanı, 1-3 yıldız yanıt oranı, tema başına yorum sayısı haftalık F9 tablosuna; "%30 kuralı" bağlantısı Bölüm 15.2'dedir.

### 13.7 Mod B notu

| Durum | Kural | Kanıt | Kaynak |
|---|---|---|---|
| Relaunch iletişimi | Eski sürüm bir gecede kapatılmaz; özellik paritesi olmadan zorunlu geçiş yok; yeni arayüz opt-in beta ve staged rollout ile (Sonos 2024 krizi ve sonraki opt-in beta örneği) | doğrulanmadı (orta güven) | [Customer Experience Dive](https://www.customerexperiencedive.com/news/sonos-software-updates-restore-trust/747597/) |
| Kullanıcı duyuru sırası | In-app duyuru → e-posta/push → sürüm notu → sosyal; her metin G1. Rebrand'de takvim Bölüm 9.6'dan; sıra için birincil kaynak yok | sentez | brd §2 |
| Product Hunt relaunch | Önemli yeni iterasyonla tekrar launch serbest | doğrulandı | [Product Hunt Launch Guide](https://www.producthunt.com/launch) |
| Yorum yanıt kampanyası | Teşhiste çıkan 1-2 yıldız temalarına düzeltme sürümünden sonra toplu yanıt; Apple'da kullanıcı bildirim alır ve puanını güncelleyebilir | doğrulandı | [Apple Ratings and reviews](https://developer.apple.com/app-store/ratings-and-reviews/) |
| Puan stratejisi | iOS overview rating sıfırlaması global ve geri alınamaz, yazılı yorumlar kalır; karar G1 paketinde `UYARI (geri dönüşsüz)` ile. Play'de sıfırlama yok; yakın tarihli puan ağırlığı nedeniyle istem planı (13.6) relaunch sonrası ilk iki hafta yeniden etkinleştirilir (sentez) | doğrulandı (kural) | [Apple reset](https://developer.apple.com/help/app-store-connect/monitor-ratings-and-reviews/reset-an-app-overview-rating/), [Play ratings](https://support.google.com/googleplay/android-developer/answer/138230) |
| Relaunch sonrası izleme | Puan toparlanması büyüme demek değildir; relaunch sonrası 90 gün edinim ve retention izlenir (Foursquare 2014 örneği, eski) | doğrulanmadı (orta güven) | [VentureBeat](https://venturebeat.com/business/as-relaunch-hype-subsides-will-foursquare-survive) |
| K7 yorumu | Mod B'de K7.C "1.000 indirme" yerine relaunch kohortunda teşhis puan kartının edinim boyutu hedefiyle okunur; eşik F1'de `F1/karar.md`'ye yazılmış olmalıdır | sentez | Bölüm 7.8 |

### 13.8 Kapı K7 TRAKSİYON

| Ölçüt | Dal | Değerlendirme | Ek H bağımlılığı |
|---|---|---|---|
| K7.C.indirme: 1.000 indirme | C | deterministik | K5.event |
| K7.C.rpd: RPD ölçüldü (gelir / indirme, aynı pencere) | C | deterministik | K5.event, K6.ortak.olcum |
| K7.C.icerik: 1 tutan içerik (50 bin+ izlenme ya da kaydetme %5+, v1 §13.3 Hafta 7) | C | deterministik | |
| K7.B.odeyen: ilk 10 tasarım ortağından en az 1 ödeyen müşteri | B | deterministik | |
| K7.B.aktivasyon: aktivasyon oranı Bölüm 10.5 tanımıyla ölçülüyor ve 15.3 hedefine göre raporlanıyor | B | deterministik | K5.event |
| K7.T.basvuru: en az bir dizine başvuru yapıldı | T | deterministik | K6.T.listeleme |
| K7.T.baglanti: en az bir kanalda haftalık aktif bağlantı ölçülüyor | T | deterministik | K5.event |
| K7.ortak.rapor: lansman raporu ve içerik takvimi yazılı; yorum döngüsü en az 1 hafta koştu | Tümü | deterministik + appb-gate-reviewer | |

Listeleme onayı T için kapı ölçütü değildir (üçüncü taraf süresine bağlı). B'de "en az 1 ödeyen" eşiği sentezdir; B2B aktivasyon kıyası: ortalama %36, medyan %30; tüm ürünlerde ortalama %34, medyan %25 ([Lenny](https://www.lennysnewsletter.com/p/what-is-a-good-activation-rate), düzeltildi). Sonuç: `geç` → F8; `netleştir` → C'de hook ve format testi, paid yok (v1 §13.5 Ay 2 → Ay 3 satırı); `durdur` → F9 portföy kararı.

### 13.9 Operasyon kartı

<!-- appbuilder:katalog-alintisi faz=F7 kaynak=.appbuilder/workflow-catalog.json sha256=0b5335bf9bfa -->

Bu kart `.appbuilder/workflow-catalog.yaml` kataloğundan üretilmiş alıntıdır; bağlayıcı metin katalog ve kapı dosyasıdır. Adım listesi çalışma anında `python3 "{plugin_root}/scripts/catalog.py" steps --faz F7 --json` ile alınır.

| Alan | Değer |
|---|---|
| Faz | F7, Lansman ve ilk dağıtım |
| Olgunluk | `taslak` |
| Director | `appb-growth-director` |
| Mod | A, B |
| Amaç | K6 onaylı paketleri G1 üzerinden yayına almak, dal başına ilk dağıtım sırasını yürütmek, yorum ve topluluk döngüsünü başlatmak ve K7 traksiyon ölçütlerini Pazartesi tablosundan kanıtlamak. |
| Ön koşul | {"kapi": "K6", "sonuc": "gec"} |
| Kapı | [K7](../../project-template/.appbuilder/gates/K7.md) |

| Alt workflow | Tür | Giriş kapısı | Adım | İş | Slot | Çıktı |
|---|---|---|---|---|---|---|
| F7-hazirlik | hazirlik |  | F7.1 | Lansman planı: kanal kural tablosu (13.2), dal başına ilk dağıtım sırası (13.3), gün takvimi | `gtm_launch_plan` | F7/lansman-plani.md |
| F7-hazirlik | hazirlik |  | F7.2 | Organik içerik taslakları: C slideshow + kısa video, B vaka/teknik içerik, T geliştirici içeriği; G1 paketlerine kadar | `content_pipeline` | F7/icerik-paketi-{date}.md |
| F7-hazirlik | hazirlik |  | F7.3 | İçerik takvimi ve kadans (v1 §9.5); tekrar planı (hook ve ilk slayt değişir) | `social_content` | F7/icerik-takvimi.md |
| F7-hazirlik | hazirlik |  | F7.4 | Lansman kanalı taslakları: PH listing ve ilk yorum, Show HN başlık ve ilk yorum, Reddit katılım planı, basın bülteni | `gtm_launch_plan` | F7/kanal-taslaklari.md |
| F7-hazirlik | hazirlik |  | F7.5 | İlk dağıtım yürütme planı (dal başına) | `gtm_launch_plan` | F7/ilk-dagitim.md |
| F7-hazirlik | hazirlik |  | F7.6 | Topluluk kanalı açılış kontrolü (eşik) ve moderasyon kuralları | `community_creators` | F7/topluluk.md |
| F7-hazirlik | hazirlik |  | F7.7a | Herkese açık yorum taraması: tema etiketi ve kriz tetikleyici kontrolü | `store_reviews` | F7/yorum-taramasi-{date}.md |
| F7-hazirlik | hazirlik |  | F7.7b | Yorum döngüsü (export): tema etiketi, yanıt taslakları (Play 350 karakter), kriz tetikleyici kontrolü; F7.7a çıktısını kullanır | `store_reviews` | F7/yorum-dongusu-{date}.md |
| F7-yurutme-yayin | yurutme |  | F7.9 | Onaylı paketin yayını: slot:publish_handoff (onaylı paketten zamanlayıcı taslağı) (yalnız onaylı paketten) | `publish_handoff` | F7/yayin-kaydi-{packet}.md |
| F7-yurutme-yayin | yurutme |  | F7.10 | Onaylı yorum yanıtlarını insan girer (ASC, Play Console); agent gönderilen yanıtı salt-okuma doğrular | `human_step_record` |  |
| F7-yurutme-yayin | yurutme |  | F7.11 | Yayın sonrası salt-okuma izleme: gönderi canlı mı, platform etiketi doğru mu, ilk 72 saat metrikleri | `channel_analytics` | F7/yayin-izleme-{packet}.md |
| F7-yurutme-harcama | yurutme |  | F7.12 | ad_spend kalemleri: micro creator ödemesi (C), Reddit Ads (gerekirse); always_ask, haftalık limit | `human_step_record` |  |
| F7-kapi | kapi |  | F7.8 | Lansman raporu ve K7 kapı paketi | `report_writing` | F7/lansman-raporu-{date}.md, gates/K7-{date}.md |

<!-- /appbuilder:katalog-alintisi -->
