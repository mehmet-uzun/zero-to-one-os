## 7. F1-B Mevcut app teşhisi (Mod B)

Bu faz, yayında olan ve hesaplarına erişilen bir ürünü (`mode: B`) veriyle teşhis eder: 11 boyutlu puan kartı, yorum madenciliği, funnel ve peer kıyası, rakip kıyası, karar matrisi ve yeniden giriş fazı. Çıktısı dört dosyadır: `{artifact_root}/<slug>/F1/teshis-puan-karti.md`, `F1/yorum-temalari.md`, `F1/karar.md` ve ham verinin dizini `F1/raw/MANIFEST.md`. Kapısı **K1B TEŞHİS**'tir. Faz yeni bir şey üretmez, yayınlamaz, göndermez; yalnız ölçer, puanlar ve sonraki fazı seçer. Mod A karşılığı Bölüm 6'dır.

**Ortak kurallar**

| # | Kural | Gerekçe ve kaynak |
|---|---|---|
| O1 | Giriş koşulu: K0 sonucu `geç`, `mode: B`, F0'da G0 hedef kanıtı yazılı (hangi app, hangi mağaza hesabı, hangi repo). Yalıtılmış kapsam ve oyun çıkış soruları F0'da veriye dokunmadan cevaplanmış olmalı (bkz. Bölüm 5.1). | RT 6; doğrulama kuralı |
| O2 | Faz tamamen salt-okumadır. Agent yalnız `F1/raw/` altındaki export dosyalarını, salt-okuma bağlantılarını ve repoyu okur. Yorum yanıtı, puan sıfırlama, metadata değişikliği, fiyat değişikliği bu fazda yapılmaz; `F1/karar.md` içinde "G1 adayı" olarak listelenir ve yeniden giriş fazının yürütme alt workflow'una devredilir. | Tasarım kararı 8; RT 1 |
| O3 | Her puan satırı kaynaklı ve tarihlidir: dosya yolu (gerekirse satır ya da sütun), ölçüm penceresi, okuma tarihi ({date}), kanıt etiketi. Kaynaksız puan yazılmaz. | K1B.kaynak; Bölüm 0.5 |
| O4 | Doğrulanmamış eşik karar kuralı yapılmaz. Bir boyutun tek eşiği doğrulanmamışsa o boyut peer kıyası ya da kendi trendiyle puanlanır ve satıra "eşik doğrulanmadı" notu düşülür (ör. Apple hang, 7.3). | Bölüm 0.5; v1 §15 ilkesi |
| O5 | Kaynaklar arası tutarsızlık bir ön koşul değildir; "veri altyapısı" boyutunun puanıdır (%10 üstü fark = 0). Tutarsız veriyle teşhis devam eder, karar satırına "ölçüm güveni düşük" yazılır. %10 kuralı kapı olarak yalnız F9'da (K9) uygulanır. | RT 5; [aud §1] |
| O6 | Ölçüm pencereleri sabittir: teknik sağlık son 28 gün (Play'in kullandığı pencere); funnel ve gelir en az 90 gün (önerilen 180 gün); retention eğrisi için en az 3 ardışık aylık kohort. Pencere satırda yazılır. | [Android vitals](https://developer.android.com/topic/performance/vitals); [aud §8] |
| O7 | Peer önceliği: (1) birinci taraf peer verisi (App Store Connect peer benchmark'ları), (2) RevenueCat ve B2B anket medyanları (bölgeye göre), (3) ikincil derlemeler yalnız bağlam, karar eşiği değil. | [aud §3, §5, §6] |
| O8 | Ücretli veri (AppTweak, Appfigures, Similarweb kredisi) `tooling` kovasındandır: önce `budget.py`, sonra çağrı. Veri bir entegrasyon servisine ya da başka bulut aracına çıkarsa `UYARI (dış veri): <ne> → <servis>` satırı. Export dosyaları kullanıcı verisi içerebilir (yorum metni, kullanıcı adı); `F1/raw/` dışına kopyalanmaz. | Bölüm 4.8; global kurallar |
| O9 | Ürün tipi ağırlık setini seçer (7.2). H bindirmesinde (`payer: both`) iki huni ayrı puanlanır: bireysel huni C seti (mobilse), organizasyon hunisi B seti; yeniden giriş adayları iki kartın birleşimidir. | Bölüm 3.5 |
| O10 | Faz insan kararıyla kapanır: K1B paketi `gates/K1B-{date}.md`, karar `geç / netleştir / durdur`. Ölçüt sonuçlarını agent yalnız `passes` ve `evidence` alanlarına yazar. | Tasarım kararları 4 ve 6 |

### 7.1 Gün 0 veri: iki yol

Teşhisin ilk işi veriyi masaya koymaktır. v2.0'da iki yol vardır; `state.json` alanı `data_mode` hangisinin koşacağını belirler.

| | (a) `data_mode: manuel` (v2.0 varsayılanı) | (b) `data_mode: baglanti` |
|---|---|---|
| Kim getirir | İnsan; ASC, Play Console, RevenueCat ve analitik araçlarından export alır, `F1/raw/` altına koyar | Agent, salt-okuma kimliğiyle kaynağa bağlanır |
| Alt workflow | F1B-veri / manuel (F1B.0 export talimatı ve dosya kontrolü), sınır kapısı yok | F1B-connect (F1B.1), sınır kapısı G0 + G4, alt workflow'dan önce |
| ASC | Her zaman manuel. Mağaza API anahtarları agent tarafından okunmaz (açık karar 8) | v2.0'da yok; ASC bu yolda da manuel kalır. `ONE_TIME_SNAPSHOT` + `ONGOING` isteği ve 2 gün tampon ancak kural değişirse (v2.1 adayı) |
| Diğer kaynaklar | Export dosyası | Resmi salt-okuma MCP'ler: RevenueCat MCP read-only v2 key ([RevenueCat MCP](https://www.revenuecat.com/docs/tools/mcp.md)), PostHog MCP `x-posthog-read-only: true` ([PostHog](https://posthog.com/docs/model-context-protocol/faq)); Play için "View app information and download bulk reports" yetkili service account (17.2) |
| Yetenek durumu | `durum: dogrulandi` (insan adımı + deterministik kontrol) | Birincil yetenek `app-data-connect` envanterde yok (`durum: yok`, skillset adayı); kurulum gerçek kurguda, Bölüm 17 mimarisiyle |
| Doğrulama | MANIFEST kontrolü (aşağıda) | Her kaynak: `whoami/list` döner; yazma denemesi 403 verir ya da tool listede yok ([dat §8]) |

Pratikte v2.0'da `baglanti` "karma" demektir: ASC manuel, RevenueCat ve PostHog bağlantılı. API toplamanın düzenli hali Pazartesi elle tetiklenen workflow'dur (Bölüm 15.5); zamanlanmış otomasyon işi sonraki sürüm adayıdır (G4).

**Minimum veri paketi (dal başına)**

| Dal | Zorunlu | Varsa ekle |
|---|---|---|
| C | ASC Sales and Trends Summary Sales (günlük ya da haftalık), ASC abonelik raporları (Subscription, Subscription Event), ASC Analytics ekranı (indirme, dönüşüm, retention, crash) + peer benchmark değerleri, RevenueCat Charts CSV (mrr, trial_conversion_rate, churn, revenue, refund_rate, cohort_explorer), son 90 günün 1-2 yıldızlı yorumları | Play bulk raporları (installs, ratings, crashes, reviews, store_performance, subscriptions), Android vitals ekranı (28 gün), Xcode Organizer crash ve hang değerleri, analitik (PostHog/Firebase) funnel ve kohort, reklam harcaması (Apple Ads, Meta) |
| B | Ödeme sistemi (Stripe) MRR, churn, expansion; ürün analitiği aktivasyon ve kohort; destek bilet etiketleri; CRM pipeline özeti | GSC performans (branded filtre), review siteleri (G2, Capterra) puanları, marketplace kurulumları, Core Web Vitals (CrUX ya da Search Console) |
| T | Dizin ya da kanal kullanım ekranı (Claude plugin Usage sekmesi: kurulum, sürüm, çalıştırma, hata oranı; connector sağlık ve kullanım metrikleri, [Claude docs](https://claude.com/docs/plugins/submit)), kendi sunucu logu ya da LLM iz aracı (ör. Langfuse) tool çağrısı ve hata export'u, harici checkout (Stripe) | GitHub issue ve yıldız trendi, Chrome Web Store/VS Code Marketplace istatistikleri, MCP registry kayıtları |

**Export kaynakları ve birincil doküman notları**

| Kaynak | Nasıl alınır | Format ve tuzak | Kanıt |
|---|---|---|---|
| ASC Sales and Trends | Trends → Sales and Trends Reports → rapor, vendor ve tarih → Download | GZIP içinde sekmeyle ayrılmış `.txt`; gün Pasifik saatine göre (00:00-23:59 PT). Orijinal adlar: `S_D_<vendor_id>_<date>`, `S_W_...`, `S_M_...`, `Subscription_<vendor_id>_<date>`, `Subscription_Event_<vendor_id>_<date>`, `Subscriber_<vendor_id>_<date>` | doğrulandı: [Download and view reports](https://developer.apple.com/help/app-store-connect/view-sales-and-trends/download-and-view-reports), [Report file names](https://developer.apple.com/help/app-store-connect/reference/reporting/report-file-names) |
| ASC Analytics (peer dahil) | Analytics ekranından metrik ve peer benchmark değerleri | Dışa aktarma biçimi bu çalışmada birincil dokümandan okunamadı (doğrulanmadı); okunamazsa değerler `asc__peer-benchmarks__...md` tablosuna elle yazılır ve ekran görüntüsü eklenir. Sales and Trends'in 2027'de kapanacağı tek ikincil kaynakta (doğrulanmadı) | Peer metrikleri doğrulandı: [App Store Connect Analytics](https://developer.apple.com/app-store-connect/analytics) |
| ASC yorumlar | Ratings and Reviews ekranı | Toplu indirme yolu bu çalışmada doğrulanmadı; yoksa son 90 günün 1-2 yıldızlı yorumları `asc__reviews__...csv`'ye (tarih, ülke, sürüm, yıldız, başlık, metin) aktarılır | |
| Play bulk raporları | Download reports sayfasında "Copy Cloud Storage URI" → tarayıcıda bucket ya da `gsutil cp` | `gs://pubsite_prod_rev_.../reviews/reviews_[package]_YYYYMM.csv`, `stats/installs/installs_[package]_yyyyMM_[dimension].csv`, `stats/ratings/...`, `stats/crashes/...`, `stats/store_performance/...`, `financial-stats/subscriptions/...`; finansal raporlar ZIP. Dosyalar UTF-16 olabilir, okumadan önce UTF-8'e çevrilir; veri 3-7 gün gecikmeli. Gerekli izin: "View app information" (Global), finansal için "View financial data" | doğrulandı: [Play Console Help](https://support.google.com/googleplay/android-developer/answer/6135870?hl=en) |
| Play vitals | Android vitals ekranı (28 gün) | Bulk raporda ayrıntılı crash/ANR yok; user-perceived crash ve ANR oranı ekrandan tabloya yazılır | doğrulandı: [Android vitals](https://developer.android.com/topic/performance/vitals) |
| RevenueCat | Her chart'ta "Export CSV" | CSV sütunları ve çözünürlüğün export'a yansıyıp yansımadığı dokümanda yok; export öncesi çözünürlük (gün/hafta/ay) ve tarih aralığı ekranda seçilir ve dosya adına yazılır | doğrulandı: [RevenueCat Charts](https://www.revenuecat.com/docs/dashboard-and-metrics/charts) |

Play bulk yorum dosyası aylıktır; Play Developer API'nin yalnız son 7 günün yorumlarını döndürme kısıtı ([Google](https://developers.google.com/android-publisher/reply-to-reviews)) API yolu için geçerlidir. Bu yüzden manuel yolda geçmiş yorum kaybı yoktur; bağlantı yolunda haftalık toplama zorunludur (Bölüm 15.5).

**Manuel export dosya adlandırma şablonu**

```
F1/raw/<kaynak>__<rapor>__<baslangic>_<bitis>__<indirme>.<uzanti>

kaynak    : asc | play | rc | adapty | superwall | posthog | firebase | amp | stripe | gsc | crm
            | destek | claude-usage | langfuse | cws | vsc | applead | meta | diger
rapor     : küçük harf, tire ile (ör. sales-summary-daily, subscription-event, reviews,
            installs-country, crashes-app-version, vitals-28g, mrr, trial-conversion-rate,
            cohort-explorer, peer-benchmarks, activation-funnel, tool-calls)
baslangic : {date} (raporun ilk günü)
bitis     : {date} (raporun son günü)
indirme   : {date} (export alındığı gün)
uzanti    : orijinal uzantı korunur (.txt.gz, .csv, .zip, .png, .md)
```

Örnekler (`{bas}`, `{bit}` ve `{date}` profil `appbuilder.file_date_format` biçimindeki tarihlerdir): `asc__sales-summary-daily__{bas}_{bit}__{date}.txt.gz`, `play__reviews__{bas}_{bit}__{date}.csv`, `rc__trial-conversion-rate-weekly__{bas}_{bit}__{date}.csv`, `asc__peer-benchmarks__{bas}_{bit}__{date}.md`.

Kurallar: (1) Ham dosya değiştirilmez; dönüştürülmüş kopya (UTF-8, açılmış GZIP) `F1/raw/_norm/` altına aynı adla yazılır. (2) Saat dilimi farkı (ASC PT, RevenueCat ve Play UTC) MANIFEST'te yazılır; kaynaklar arası kıyas aynı gün sınırıyla yapılır. (3) Tarih aralığı en az 90 gün; retention eğrisi için 180 gün önerilir. (4) Orijinal dosya adı MANIFEST'te tutulur.

`F1/raw/MANIFEST.md` şablonu (`templates/raw-manifest.md`):

| Dosya | Orijinal ad | Kaynak | Rapor | Aralık | Saat dilimi | Satır | sha256 | İndiren | Not |
|---|---|---|---|---|---|---|---|---|---|
| `asc__sales-summary-daily__{bas}_{bit}__{date}.txt.gz` | `S_D_<vendor>_...` | asc | sales-summary-daily | {bas}-{bit} | PT | | | kullanıcı | |

F1B.0 deterministik kontrolü: zorunlu paket (dal tablosu) eksiksiz; her dosyanın aralığı ≥ 90 gün; başlık satırı şablondaki sütunları içeriyor; sha256 MANIFEST ile eşleşiyor. Eksik dosya varsa agent talimatı tekrar yazar ve alt workflow `netleştir` ile durur; tahminle doldurmaz.

### 7.2 11 boyutlu puan kartı

Her boyut 0-3 puanlanır. Genel ölçek: **0** kırmızı eşik aşıldı, **1** eşikte ya da tek kırmızı sinyal, **2** medyan civarı, **3** üst çeyrek. Boyutlar ve ilk eşikler [aud §1] kaynaklıdır; 0-3 bantlarının ara değerleri ve ağırlıklar sentezdir, insan onayı ve ilk gerçek app kalibrasyonu ister (açık karar 6).

| # | Boyut | 0 | 1 | 2 | 3 | Eşik kaynağı ve etiket | Veri kaynağı | Ağırlık C / B / T |
|---|---|---|---|---|---|---|---|---|
| 1 | Ürün değeri (PMF) | En iyi segmentte Ellis "çok hayal kırıklığı" < %25 **ve** retention eğrisi sıfıra gidiyor | İkisinden biri | Ellis %25-39 ve eğri düzleşiyor | En iyi segmentte Ellis ≥ %40 (n ≥ 40) ve eğri düzleşiyor | Ellis %40 eşiği sezgisel ("biraz keyfi"), segmentleme kuralı [First Round](https://review.firstround.com/how-superhuman-built-an-engine-to-find-product-market-fit); bantlar sentez. Anket yoksa en çok 2 | Uygulama içi anket; PostHog/Amplitude kohort; T: haftalık aktif bağlantı eğrisi | 6 / 5 / 20 |
| 2 | UX ve erişilebilirlik | AB'ye B2C satıyor ve kritik akışta (kayıt, ödeme, iptal, hesap silme) engelleyici erişilebilirlik hatası | Kritik akışta engelleyici olmayan hata | Kritik akış temiz, ikincil ekranlarda hata | WCAG 2.2 AA test matrisi temiz (10.8) | EAA 28 Haziran 2025'ten beri; yasal referans EN 301 549 V3.2.1, V4.1.1'in OJEU atfı 16 Aralık 2026 "beklenen" ([NDA](https://nda.ie/news/en301549-published), [Direktif](https://eur-lex.europa.eu/eli/dir/2019/882/oj)); bantlar sentez | axe, Accessibility Inspector, z2o-os WCAG erişilebilirlik denetim yöntemi, manuel test | 6 / 5 / 5 |
| 3 | Onboarding / aktivasyon | C: first_action < %35; B: aktivasyon < %25; T: kurulum → ilk başarılı tool çağrısı < %25 | C: %35-49; B: %25-29; T: %25-39 | C: %50-69; B: %30-49; T: %40-59 | C: ≥ %70; B: ≥ %50; T: ≥ %60 | C %70 v1 §7.6 kaynak doküman hedefi, bağımsız benchmark yok (yönlendirici). B: B2B/SaaS ortalama %36, medyan %30; tüm ürünler ortalama %34, medyan %25 (düzeltildi, [Lenny](https://www.lennysnewsletter.com/p/what-is-a-good-activation-rate)); AI/ML araçları %54,8 ([Userpilot](https://userpilot.com/saas-product-metrics/), vendor). T bantları sentez | Event şeması (`first_meaningful_action`, `activated`, `tool_call`) | 6 / 20 / 5 |
| 4 | Retention | C: peer P25 altı; B: NRR < %80 ya da GRR < %76; T: W4 aktif bağlantı kendi önceki 3 kohortunun altında ve düşüyor | C: P25-medyan; B: NRR %80-99 ya da GRR %76-83 | C: medyan-P75; B: NRR %100-107 ve GRR ≥ %84 | C: P75 üstü; B: NRR ≥ %108 ve GRR ≥ %91 | C peer kuralı [aud §1]; B CY2025 NRR medyan %102, üst çeyrek %108, GRR medyan %84, üst çeyrek %91, alt çeyrek %76 ([Aleph x Benchmarkit](https://www.getaleph.com/answers/gross-revenue-retention-saas-2026)); AI-native üründe fiyat kovasına göre oku ([ChartMogul](https://chartmogul.com/reports/saas-retention-the-ai-churn-wave/)). T bantları sentez | ASC peer benchmark, Play Console, kohort; Stripe/CRM; kanal kullanım ekranı | 20 / 20 / 5 |
| 5 | Monetizasyon | C: download-to-paid ya da proceeds per download peer medyanının yarısının altında; B: free/trial → ödeme ChartMogul medyanının (%8) yarısının altında ya da AI brüt marjı negatif; T: action başı marj negatif | C: peer medyanının %50-99'u; B: medyanın %50-99'u; T: marj yaklaşık sıfır | C: medyan-P75; B: medyan civarı; T: marj pozitif | C: P75 üstü; B: medyanın 2 katı; T: marj pozitif ve harici checkout dönüşümü ölçülüyor | C peer kuralı [aud §1], peer metrikleri doğrulandı ([Apple](https://developer.apple.com/app-store-connect/analytics)); peer yoksa RevenueCat medyanları (D35 %2,0, RPD D60 0,34 USD, Batı Avrupa trial → ödeme %29,7; [RevenueCat](https://www.revenuecat.com/state-of-subscription-apps)). B %8 katılımcı tahmini, denetlenmiş ürün verisi değil ([ChartMogul](https://chartmogul.com/reports/saas-conversion-report/)). Bantlar sentez | ASC Analytics, RevenueCat; Stripe; Langfuse maliyet + gelir | 15 / 5 / 5 |
| 6 | Mağaza / listeleme | C: puan < 3,5; B: review sitesi puanı < 3,5 ya da listeleme yok; T: dizin başvurusu reddedildi ya da listeleme yok | C: puan 3,5-3,9 (4,0 altı en fazla 1) | Puan ≥ 4,0 ve ürün sayfası dönüşümü peer medyanı civarı | Puan ≥ 4,5 ve dönüşüm peer P75 üstü; T: Verified incelemeden geçti | 4,0 eşiği kaynaklarda tutarlı, dönüşüm etkisi rakamları düşük güven ([aud §3]); Play store listing peer yüzdeliklerinin ücretsiz olduğu doğrulanmadı, Play tarafı kendi trendiyle okunur; Claude dizininde otomatik olan Verified etiketi değil, Verified incelemesine yükseltmedir (düzeltildi, [Claude docs](https://claude.com/docs/connectors/verification)). 3,5 ve 4,5 sentez | ASC, Play ratings ve store_performance; G2/Capterra; dizin sayfası | 15 / 5 / 5 |
| 7 | Edinim | Paid durunca kurulum sıfıra iniyor ya da D60 RPD < CPI | CPI ≈ RPD ya da organik pay düşüyor | CPI < RPD, organik pay sabit | Organik ve marka araması büyüyor, CPI < RPD | "Paid durunca sıfır = 0" [aud §1]; CPI < RPD v1 §8.7. B'de CAC payback medyanı (16 ay) doğrulanmadı, puana girmez, yalnız yazılır; B bantları organik pay ve kanal başına CAC trendiyle | ASC kaynak raporu, Play acquisition, reklam export'u; B: CRM kaynak alanı, GSC; T: kurulum kaynağı | 6 / 5 / 15 |
| 8 | Marka ve iletişim | Yorumlarda güven, aldatma ya da "başka ürünle karıştırma" teması baskın | App Store AI yorum özetinde olumsuz tema baskın | Nötr ton, marka araması sabit | Olumlu tema baskın, marka araması büyüyor | AI özet kuralı [aud §1]; özetler iOS 18.4 ile geldi ([TechCrunch](https://techcrunch.com/2025/03/05/apple-adds-ai-powered-app-review-summaries-with-ios-18-4/)); GSC branded filtresi verisi Mart 2025'ten başlar, en çok 16 ay, sub-property ve düşük gösterimli sitelerde yok (düzeltildi, [Google](https://support.google.com/webmasters/answer/17011259?hl=en)) | Yorum temaları (7.4), ürün sayfası özeti, GSC | 5 / 5 / 5 |
| 9 | Teknik sağlık | Bir Play core vital eşiği aşıldı, crash-free oturum < %99,77, Web'de CWV P75 "kötü" ya da bir platform zorunluluğu güncelleme çıkarmayı engelliyor | Emerging issue, eşiğe yakınlık ya da yakın tarihli zorunluluk riski (16 KB, bellek/DEX) | Crash-free %99,77-99,95, CWV "iyi" | Crash-free ≥ %99,99, uyarı yok | Ayrıntı 7.3 | Android vitals, Xcode Organizer, Crashlytics, CrUX; T: Langfuse, sunucu logu | 10 / 10 / 15 |
| 10 | Güvenlik ve regülasyon | Mağaza reddi ya da hukuki risk doğuran tek bulgu (ör. hesap silme yok, privacy manifest eksik) | MASTG L1'de açık orta bulgu | L1 temiz, belge ya da beyan eksik | L1 temiz (sağlık, finans, çocuk verisinde L2), belgeler tam | [aud §7]; ayrıntı 7.3 | `z2o-os:security-scan`, `slot:security_review`, `slot:privacy_compliance`, mağaza politika kontrolü | 5 / 15 / 15 |
| 11 | Veri altyapısı | Kaynaklar arası fark > %10 ya da çekirdek event akmıyor | Fark %5-10 ya da bir çekirdek event eksik | Fark ≤ %5, çekirdek event'ler var, gelir event'i kopuk | Fark ≤ %5, tüm event'ler ve gelir event'i, metrik sözlüğüne (17.5) bağlı | "%10 üstü = 0", "%5 içinde tutarlı" [aud §1] (eşik öneri, orta güven) | Event şeması (11.8), raw dosyalar arası kıyas | 6 / 5 / 5 |
| | **Toplam** | | | | | | | **100 / 100 / 100** |

Ağırlık setleri [aud §1] önerisinin sayısallaştırılmasıdır (sentez): C'de retention 20, monetizasyon 15, mağaza 15, teknik 10, kalan 40 puan yedi boyuta; B'de aktivasyon 20, retention/NRR 20, güvenlik 15, teknik 10, kalan 35 yediye; T'de ürün değeri 20, teknik 15, güvenlik 15, edinim 15, kalan 35 yediye bölündü.

**Hesaplama ve yazım kuralları**

1. Ağırlıklı skor = Σ (puan / 3 × ağırlık), 0-100. Skor yalnız trend ve portföy kıyası içindir; karar matrisi (7.7) ve yeniden giriş (7.8) boyut puanlarıyla çalışır, toplam skorla değil.
2. Kaynaklar arası fark: aynı pencere ve aynı gün sınırı (PT/UTC hizalı) üzerinden |a - b| / max(a, b). Zorunlu çiftler: C'de ASC satın alma ve trial sayısı ↔ RevenueCat; ASC indirme ↔ analitik `app_installed`; ASC proceeds ↔ RevenueCat proceeds. B'de Stripe MRR ↔ analitik/CRM; T'de kanal kullanım ekranı ↔ kendi log ya da Langfuse. En büyük fark boyut 11'e yazılır.
3. Ölçülemeyen boyut: birincil verisi hiç yoksa boyut `NOT_ASSESSED` yazılır, gerekçe eklenir ve ağırlıklı skordan çıkarılır. En çok 2 boyut `NOT_ASSESSED` olabilir; o durumda boyut 11 en çok 1 olur. 3 ve üstü `NOT_ASSESSED` → K1B `netleştir` (veri paketi tamamlanır). (sentez)
4. Satır biçimi (`templates/teshis-puan-karti.md`): `| boyut | puan | ölçülen değer | eşik/peer | kaynak dosya | pencere | okuma tarihi | etiket | not |`.
5. Dal C'de iOS ve Android ayrı sütunla puanlanır; boyut puanı ağırlıklı kullanıcı payına göre değil, düşük olan platformun puanıdır (kırmızı sinyal gizlenmez). (sentez)

### 7.3 Teknik sağlık ve platform zorunlulukları

| Kontrol | Eşik ya da durum ({date}) | Karar etkisi | Kaynak ve etiket |
|---|---|---|---|
| Play user-perceived crash rate | Genel %1,09, telefon modeli başına %8; son 28 gün | Aşıldıysa boyut 9 = 0; yeni özellik dondurulur, stabilite sprinti (11.12) | doğrulandı: [Android vitals](https://developer.android.com/topic/performance/vitals) |
| Play user-perceived ANR rate | Genel %0,47, model başına %8 | Aynı | doğrulandı: aynı kaynak |
| Yaptırım mekaniği | Eşik aşımında Play görünürlüğü azaltabilir ve uyarı gösterebilir; 7 günü geçen sorun "emerging", 21 gün düzeltme süresi | Emerging issue = boyut 9 en çok 1, P0 iş | doğrulandı: aynı kaynak |
| Aşırı partial wake lock | Oturumların %5'inden fazlası, 24 saatte en az 2 saat, 28 gün ortalaması; 1 Mart 2026'dan beri öneri yüzeylerinden çıkarılabilir | Arka plan işi (sync, AI işlem) olan app'te zorunlu satır | doğrulandı: [Android Developers Blog](https://developer.android.com/blog/posts/optimize-your-app-battery-using-android-vitals-wake-lock-metric) |
| Bellek ve DEX | Şubat 2027'den itibaren eşik aşanlarda görünürlük etkisi (ör. 4 GB cihazda ön planda 2,00 GB); DEX optimizasyon oranı %25'in üstünde olmalı | "Gelecek risk" satırı, boyut 9 en çok 1 | doğrulandı: [Android vitals](https://developer.android.com/topic/performance/vitals) |
| Target API | 31 Ağustos 2026'dan beri yeni app ve güncellemeler API 36; uzatma 1 Kasım 2026'da biter; API 35 altı app'ler yeni cihazlarda yeni kullanıcıya görünmez (Wear OS ve Automotive 35, TV ve XR 34) | Karşılanmıyorsa güncelleme bloke: boyut 9 = 0 ve 7.8 bloklayıcı istisnası | doğrulandı: [Target SDK](https://developer.android.com/google/play/requirements/target-sdk) |
| 16 KB page size | 1 Şubat 2027'den itibaren 16 KB desteklemeyen güncellemeler yayınlanamaz | NDK/native SDK kullanan app'te rebuild; tarihten önce boyut 9 en çok 1 | doğrulandı: [Page sizes](https://developer.android.com/guide/practices/page-sizes); ilk duyuru tarihi yalnız ikincil (doğrulanmadı) |
| iOS 26 SDK | 28 Nisan 2026'dan beri yüklenen build'ler Xcode 26 + iOS 26 SDK ile | Son build eski SDK ise güncelleme çıkamaz: boyut 9 = 0 ve bloklayıcı istisna | doğrulandı: [Apple](https://developer.apple.com/news/upcoming-requirements/) |
| Apple crash ve retention peer | ASC peer benchmark'ları crash rate dahil; peer grubu kategori, iş modeli, indirme hacmi | iOS teknik puanı Apple peer medyanına göre | doğrulandı: [App Store Connect Analytics](https://developer.apple.com/app-store-connect/analytics) |
| Apple hang rate | Saatte yanıtsız geçen saniye, 250 ms üstü takılmalar; Apple'ın resmi eşik yayınlamadığı olumsuz bir iddia (doğrulanmadı) | Mutlak eşik kullanılmaz; yalnız Organizer trendi ve peer | [Apple](https://developer.apple.com/documentation/xcode/analyzing-responsiveness-issues-in-your-shipping-app) |
| Crash-free oturum | Medyan %99,95, P25 %99,77, P75 %99,99 (2024 verisi, yalnız Instabug müşterisi app'ler) | Boyut 9 bantları; vendor örneklemi, Apple peer varsa o önce gelir | doğrulandı (vendor, tek kaynak): [Luciq](https://www.luciq.ai/mobile-app-stability-outlook-2025) |
| App boyutu | 100 MB altında her 6 MB artış kurulum dönüşümünü yaklaşık %1 düşürür (Kasım 2017, korelasyon) | Puana girmez; peer üstündeyse 7.4/F6 notu | 2017 verisi, güncelliği doğrulanmadı: [Google Play Dev](https://medium.com/googleplaydev/shrinking-apks-growing-installs-5d3fcba23ce2) |
| iOS hücresel indirme limiti | 200 MB (2019; iOS 13'ten beri kullanıcı aşabilir) | Yalnız uyarı satırı | güncelliği doğrulanmadı |
| Core Web Vitals (B, T web, C web checkout) | LCP ≤ 2,5 s, INP ≤ 200 ms, CLS ≤ 0,1; 75. yüzdelik, mobil ve masaüstü ayrı | B ve T web'de boyut 9'un ana ölçütü | doğrulandı: [web.dev](https://web.dev/articles/vitals) |
| T: latency ve tool hata oranı | Yayınlanmış benchmark yok | Kendi 4 haftalık trendi; `z2o-os:mcp-server-eval` doğruluk oranı ek kanıt; eşikler ilk kalibrasyonda yazılır (sentez) | [tool §1] |
| MASVS / MASTG | MASVS v2.1 (8 kategori, 24 kontrol, MASVS-PRIVACY); MASTG L1 profili, sağlık, finans ve çocuk verisinde L2 | Boyut 10 bantları | [OWASP MAS](https://mas.owasp.org/checklists/MASVS-CODE) (doğrulanmadı, orta güven) |
| Hesap silme 5.1.1(v) | Hesap açılan her app'te uygulama içinden silme başlatılabilmeli; yalnız devre dışı bırakma ya da destek akışı yetmez | Eksikse boyut 10 = 0 (mağaza reddi) ve bloklayıcı istisna | doğrulandı: [App Review](https://developer.apple.com/help/app-review/guideline-reference/5-1-1-account-deletion) |
| Privacy manifest | Required Reason API'ler için `PrivacyInfo.xcprivacy` gerekçesi | Eksikse yükleme reddi riski, boyut 10 = 0 | doğrulanmadı (orta güven; Apple sayfası doğrudan okunmadı) |
| Yaş derecelendirme | 4+, 9+, 13+, 16+, 18+; yeni soru seti 31 Ocak 2026'ya kadar; AI chatbot işlevi değerlendirmeye girer | Yanıtsızsa güncelleme engellenebilir | orta: [9to5Mac](https://9to5mac.com/2025/07/24/apple-notifies-developers-of-new-app-store-age-rating-system/) |
| ABD eyalet yaş yasaları | Texas SB 2420'nin Mayıs 2026 sonrası durumu (doğrulanmadı) | Yalnız ABD pazarında; her denetimde yeniden kontrol, karar kuralı değil | [ZwillGen](https://alerts.zwillgen.com/alerts/injunction-temporarily-lifted-for-texas-app-store-accountability-law) |
| Play AI veri kuralı ve geliştirici doğrulaması | User Data kurallarının üçüncü taraf AI entegrasyonlarına uygulanması (Temmuz 2026) ve geliştirici doğrulaması (Eylül 2026); birincil Google metni okunmadı (doğrulanmadı) | Harici model çağıran Android app'te Data safety ve rıza akışı "kontrol et" satırı; puanı tek başına 0 yapmaz | ikincil |

Ayrıntılı regülasyon kuralları Bölüm 18'dedir; bu tablo yalnız teşhiste puanı etkileyen satırları taşır. Repo erişimi varsa `z2o-os:security-scan` maliyeti önce onaylanır (onlarca ajan koşabilir).

### 7.4 Mağaza sağlığı ve yorum madenciliği

**Mağaza sağlığı (boyut 6 ve 8 girdisi)**

| Konu | Kural | Kaynak |
|---|---|---|
| Puan eşiği | 4,0 altı = boyut 6 en fazla 1; önce yorum kök nedeni, sonra istem akışı (13.6) | [aud §3] |
| AI yorum özeti | Ürün sayfasının ilk marka mesajıdır; "özet tonu" ayrı satır (boyut 8); hatalı özet ASC'den bildirilebilir | [AppleInsider](https://appleinsider.com/articles/25/04/24/apple-explains-how-app-store-reviews-are-summarized-with-ai) |
| Play puanı | Son puanlara ağırlıklı; yeni sürümle sıfırlanmaz | [Play Console Help](https://support.google.com/googleplay/android-developer/answer/138230) |
| iOS overview rating sıfırlama | Global, geri alınamaz, yazılı yorumlar kalır | doğrulandı (düzeltildi: terim "overview rating"): [Apple](https://developer.apple.com/help/app-store-connect/monitor-ratings-and-reviews/reset-an-app-overview-rating/) |

Sıfırlama kararı bu fazda verilmez; koşulları sağlanıyorsa `F1/karar.md`'ye G1 adayı olarak yazılır (koşullar 7.9 ve 9.6).

**Yorum madenciliği: 6 adım** (yöntem sentez, API kısıtları kaynaklı; [aud §4])

| Adım | İş | Doğrulama |
|---|---|---|
| 1. Toplama | Manuel: `F1/raw/` yorum dosyaları (ASC ekranı, Play bulk `reviews_*.csv`). Bağlantı: ASC API yorum okuma, Play Developer API (yalnız son 7 gün, yalnız production, yalnız yorumlu değerlendirmeler; doğrulandı, [Google](https://developers.google.com/android-publisher/reply-to-reviews)). Rakip yorumları resmi API dışıdır | Kaynak başına satır sayısı MANIFEST'te |
| 2. Normalizasyon | Dil, sürüm, ülke, yıldız, tarih; sürüm bazında gruplama | Boş sürüm alanı oranı yazılır |
| 3. Etiketleme | Sabit taksonomi: hata/çökme, performans, fiyat/paywall, onboarding, eksik özellik, içerik kalitesi, destek, gizlilik/güven, marka/duygu. LLM etiketler | 1-2 yıldızlı yorumların en az %70'i etiketli (deterministik); %10 örneklem ayrı bağlamda appb-gate-reviewer kontrolü |
| 4. Ölçüm | Etiket başına 1-2 yıldız payı, sürümden sürüme değişim, en sık 10 ifade; teknik etiketler vitals ve Organizer ile çapraz kontrol | Teknik etiket ↔ crash/ANR trendi tutarlılığı not edilir |
| 5. Karar | Tek etiket 1-2 yıldızlı yorumların %30'undan fazlasını açıklıyorsa "tek funnel düşüşü" adayıdır (15.2'ye bağlanır) | Etiket payı tablosu |
| 6. Kapanış | Yanıt taslakları G1 adayı olarak yazılır, gönderilmez. Apple'da yanıt 24 saate kadar beklemede, yorum başına tek yanıt; yetki Account Holder, Admin ya da Customer Support | doğrulandı: [Apple](https://developer.apple.com/help/app-store-connect/monitor-ratings-and-reviews/respond-to-reviews) |

Çıktı `F1/yorum-temalari.md`: etiket tablosu, sürüm trendi, örnek alıntılar (kişisel veri ayıklanmış), tek düşüş adayı, G1 aday listesi.

**Dal farkı.** B: review siteleri (G2, Capterra) yorumları ve destek bilet etiketleri aynı taksonomiyle (+ "entegrasyon", "yetki/rol"). T: GitHub issue'ları, dizin yorumları ve hata mesajı logları (+ "kurulum/OAuth", "tool açıklaması").

### 7.5 Funnel ve peer kıyası

Amaç: puan kartının 3, 4, 5 ve 7. boyutlarını kanıtlamak ve tek funnel düşüşü adayını bulmak. Çıktı `F1/funnel-peer.md`.

| Dal | Funnel adımları (sabit sıra) | Peer ve hedef referansı | Not |
|---|---|---|---|
| C | v1 §12.2 sırası (araya v1 §12.3'teki `first_meaningful_action` adımı eklenir): impressions → reach → clicks/marka araması → installs → registrations (`onboarding_complete`) → `first_meaningful_action` → trials → purchases → revenue; yanında D1/D7/D30 ve RPD | (1) ASC peer: retention, download-to-paid, proceeds per download, crash ([Apple](https://developer.apple.com/app-store-connect/analytics)); (2) RevenueCat bölge medyanları (Bölüm 2.2, Ek G); (3) v1 §12.4 hedefleri D1 %30 / D7 %15 / D30 %5 "üst yarı hedefi" etiketiyle | Sektörler arası retention derlemeleri (D1 %25-26, D7 %11-13, D30 %5-7) ve kategori verisi yalnız bağlamdır (düşük güven, doğrulanmadı), karar eşiği değil ([Phiture](https://phiture.com/mobilegrowthstack/managing-retention-rate-benchmarks-and-expectations/)). TR için Batı Avrupa medyanlarının altı varsayılır |
| B | visitor → signup → aktivasyon → PQL → paid → expansion; NRR, GRR | Aktivasyon (düzeltilmiş Lenny değerleri, 7.2); TTV üst çeyrek ilk değer < 5 dk ([Userpilot](https://userpilot.com/saas-product-metrics/), vendor); NRR/GRR Aleph CY2025; AI-native ise ChartMogul fiyat kovası | CAC payback medyanı 16 ay ve burn multiple medyanları doğrulanmadı: hesaplanır ve yazılır, eşik olarak kullanılmaz |
| T | kurulum/bağlantı → ilk başarılı tool çağrısı → haftalık aktif bağlantı → kullanıcı başı çağrı → hata oranı → harici checkout | Yayınlanmış benchmark yok; kendi 3 kohortunun trendi (sentez) | Claude plugin Usage ve connector sağlık metrikleri birincil kaynak ([Claude docs](https://claude.com/docs/plugins/submit)) |

Kural: haftada tek düşüş (v1 §12.3). Teşhiste birden fazla kırmızı adım çıkarsa hepsi tabloya yazılır ama "tek funnel düşüşü adayı" olarak yalnız biri işaretlenir: en üstteki (huninin en başındaki) kırmızı adım; yorum madenciliğinin %30 kuralıyla çakışıyorsa o adım. Bu seçim yeniden giriş fazını değiştirmez (7.8 boyut puanıyla çalışır), yalnız o fazın ilk işini belirler.

### 7.6 Rakip kıyası

Önce ücretsiz birinci taraf veri, sonra ücretli araç. 3-5 rakip, aynı metrik seti. Çıktı `F1/rakip-kiyasi.md`. Rigor `full` ister; `minimal` ve `standard`'da yalnız peer verisi (7.5) kullanılır.

| Katman | Araç | Ne verir | Maliyet ve kural |
|---|---|---|---|
| 1. Birinci taraf | ASC peer benchmark'ları | Kendi peer grubuna göre konum | Ücretsiz; her zaman ilk katman ([aud §6]) |
| 2. Ücretsiz açık veri | iTunes Search API (`slot:aso_audit` yaklaşımı), `slot:competitive_research` (web araması (`slot:web_research`) + self-host sayfa okuma aracı (`slot:web_research`)), `slot:competitive_research` | Anahtar kelime sırası, puan, yorum sayısı, fiyat ve konum | Ücretsiz; iTunes Search yaklaşık 20 çağrı/dk, hacim vermez ([Apple](https://performance-partners.apple.com/search-api)) |
| 3. Ücretli | AppTweak Essential (79 EUR/ay, gösterilen aylık fiyat yıllık faturalama karşılığı; düzeltildi, [AppTweak](https://www.apptweak.com/en/pricing)), Appfigures (fiyatlar kaynaklar arası tutarsız, doğrulanmadı), Similarweb MCP (kredi) | Tahmini indirme ve gelir, çok pazar keyword | `tooling` kovası, önce `budget.py`; 7 günlük deneme ile tek seferlik kıyas tercih edilir |
| Varsayılan değil | Sensor Tower (kurumsal; Vendr medyanı yaklaşık 74 bin USD/yıl, düşük güven) | | Yalnız yayınlanmış raporları |

Kural: üçüncü taraf indirme ve gelir rakamları tahmindir; karar eşiği olarak kullanılmaz, yalnız sıralama için ([aud §6]). B'de rakip seti "AI cevaplarında geçen vendor'lar" ve review sitesi kategori listesinden; T'de "dizinde aynı işi yapan sunucular"dan çıkarılır (Bölüm 6.2 sinyalleri).

### 7.7 Karar matrisi

Kriterler teşhisten önce yazılıdır (bu tablo) ve teşhis sonucu ona göre okunur; agent kriteri sonuçtan sonra değiştiremez. Eşikler önerilir: yayınlanmış sayısal bir "öldür" eşiği yoktur, kaynaklar önceden belirlenmiş kriter önerir ([aud §8]). "16 hafta" ve "düzleşmeyen D90" insan onayı ister (açık karar 6).

**PMF sinyali** (matrisin anahtarı, sentez): C: boyut 1 ≥ 2 ya da retention eğrisi düzleşiyor. B: GRR ≥ %80 ve en az bir segmentte genişleme (NRR ≥ %100) ([b2b §5]). T: haftalık aktif bağlantı eğrisi düzleşiyor ve kullanıcı başı çağrı artıyor.

Değerlendirme sırası yukarıdan aşağıya; ilk eşleşen karar yazılır.

| Sıra | Durum (puan kartı dilinde) | Karar (`karar`) | Sonraki adım |
|---|---|---|---|
| 1 | PMF sinyali yok; en iyi segmentte bile Ellis < %25; 2 tam döngü (16 hafta) sonra retention eğrisi düzleşmedi; C'de D60 RPD < CPI ve organik büyüme yok | `oldur_pivot` | K1B paketinde iki seçenek: öldür → 15.8 sunset protokolü; pivot → yeni hipotez Mod A (Bölüm 6) ile, eski app sunset ya da bakım. Geçmiş veri 16 haftayı kapsamıyorsa bu satır uygulanmaz: karar `kurtar` yazılır ve bu satırın kriterleri F9 K9P'ye "önceden yazılmış öldür kriteri" olarak taşınır |
| 2 | PMF sinyali var; kod tabanı platform zorunluluklarını karşılayamıyor (7.3 bloklayıcılar) ya da kodu bilen kimse yok | `yeniden_kur` | Küçükse (2-8 haftada yeniden yazılabilir) rewrite, büyükse strangler fig; eski app yayında kalır, yeni navigasyon opt-in beta (10.10, 11.12). Rewrite'ta ekip %50 eski özellik, %50 yeni ([Gojek](https://blog.gojek.io/the-story-of-our-big-android-app-rewrite)); varsayılan rewrite değil ([Fowler](https://www.martinfowler.com/articles/strangler-fig-mobile-apps.html), [Spolsky özeti](https://bssw.io/items/things-you-should-never-do-part-i)) |
| 3 | PMF sinyali var; teknik, mağaza, onboarding, monetizasyon ya da veri boyutlarından en az birinde puan ≤ 1 | `kurtar` | 8 haftalık stabilite + ASO döngüsü, özellik dondurma (19.4); yeniden giriş fazı 7.8 ile |
| 4 | Hiçbir boyut ≤ 1 değil; C'de gelir medyan civarında (launch'tan 12 ay sonra yaklaşık 72 USD/ay, v1 §2.2) ve trend düz | `bakim` | Yeni yatırım yok; F9'a bakım modunda girilir, aylık K9P ile izlenir |
| 5 | Hiçbir boyut ≤ 1 değil ve trend yukarı | `bakim` (ölçek etiketiyle) | F9'a ölçek modunda girilir; F8 büyüme işleri F9 deney backlog'undan açılır |

Notlar: (1) Satır 2 ile 7.8 bloklayıcı istisnası aynı sinyale bakar; çakışmada karar `yeniden_kur`, yeniden giriş fazı F5'tir. (2) Puan sıfırlama, relaunch ve rebrand bu tablonun kararı değildir; 7.9 seçenekleridir. (3) Karar, aylık olarak F9 içinde aynı tabloyla yeniden koşar (15.7, K9P).

### 7.8 Yeniden giriş kuralı ve haritası

**Harita: boyut → yeniden giriş fazı**

| # | Boyut | Yeniden giriş fazı | Bölüm | Omurga sırası (eşitlik için) |
|---|---|---|---|---|
| 1 | Ürün değeri (PMF) | F1-A, sonra F2 (segment ve değer önerisi yeniden) | 6, 8 | 1 |
| 5 | Monetizasyon | F2 (monetizasyon hipotezi revizyonu); uygulama F5 (11.7), fiyat testi F9 | 8.4, 16 | 2 |
| 8 | Marka ve iletişim | F3 | 9 (rebrand 9.6) | 3 |
| 2 | UX ve erişilebilirlik | F4 | 10.8, 10.10 | 4 |
| 3 | Onboarding / aktivasyon | F4 | 10.3-10.5 | 4 |
| 4 | Retention | F4 (mekanik), lifecycle işi F8'de devam | 10.9, 14.4 | 4 |
| 9 | Teknik sağlık | F5 | 11.12 | 5 |
| 10 | Güvenlik ve regülasyon | F5 | 11.9, 18 | 5 |
| 11 | Veri altyapısı | F5 (event şeması), bağlantı katmanı | 11.8, 17 | 5 |
| 6 | Mağaza / listeleme | F6 | 12.1, 12.3 | 6 |
| 7 | Edinim | F7 (organik ve listeleme kaynaklı) ya da F8 (paid ve lifecycle kaynaklı) | 13, 14 | 7 |

**Kural** (RT 13)

1. Adaylar: puanı ≤ 1 olan boyutlar (`NOT_ASSESSED` aday değildir).
2. Seçim: adaylar arasında dal ağırlık setinde (7.2) ağırlığı en yüksek olan.
3. Eşitlik: omurgada en erken faz (tablodaki sıra sütunu). Aynı fazda eşitlikse ikisi aynı fazın kapsamına yazılır.
4. Aday yoksa: Mod B "bakım/ölçek" olarak F9'a girer (7.7 satır 4-5).
5. Bloklayıcı istisna (sentez, 11.12 "platform zorunlulukları ilk iş" kuralından): bir platform zorunluluğu güncelleme çıkarmayı engelliyorsa (iOS 26 SDK, süresi geçmiş target API, 16 KB tarihinden sonra) ya da mağaza reddi doğuran bulgu varsa (hesap silme yok), yeniden giriş fazı ağırlıktan bağımsız F5'tir; çünkü diğer tüm fazların yürütmesi bir sürüm çıkarmayı gerektirir. Kural 2'nin seçtiği faz `state.reentry_queue[0]` olarak bekler.
6. F2 hızlı konum kontrolü: seçilen faz F2 değilse, faza girmeden önce 30 dakikalık kontrol yapılır: (a) değer önerisi cümlesi (8.1) hâlâ yorum temalarıyla uyumlu mu, (b) persona ve ICP yorumlardaki kullanıcıyla aynı mı, (c) marka ya da mağaza sorunu konumlandırmadan mı geliyor (ör. yanlış kitleye yanlış vaat), (d) monetizasyon hipotezi teşhisle çelişiyor mu. Bir "evet" (c ya da d) çıkarsa yeniden giriş fazı F2 olur ve seçilen faz kuyruğa alınır.
7. Atlanan fazlar: "mevcut durum belgelendi" işaretiyle geçilir; kapı ölçütleri `NOT_ASSESSED` kalır ve F9 döngüsünde tamamlanır.
8. Ek H ön koşulları zorunludur: yeniden giriş fazının kapısı, bağımlı olduğu ölçütler PASS olmadan değerlendirilmez (ör. K8 ve K7.C için K5.event; K9 için K6.ortak.olcum). Bu, seçilen fazı değiştirmez; ön koşul ölçütleri o fazın hazırlık alt workflow'una "ön iş" olarak eklenir.

**Örnek** (sayılar örnek, gerçek veri değil): C ürünü; puanlar retention 1, mağaza 1, veri 0, teknik 2, diğerleri ≥ 2. Adaylar retention (20), mağaza (15), veri (6). Seçilen: retention → F4. F2 hızlı kontrolü temiz. Ek H: F4'ün kapısı K4 aktivasyon ve retention event'lerinin görünürlüğüne dayanıyorsa veri boyutu 0 olduğu için K5.event ön iş olarak F4 hazırlığına eklenir. Atlanan F2, F3 `NOT_ASSESSED`.

`F1/karar.md` şablonu (`templates/teshis-karar.md`) alanları: karar (`kurtar | yeniden_kur | oldur_pivot | bakim`), PMF sinyali ve kanıtı, aday boyutlar tablosu, seçilen faz ve kural adımı, bloklayıcı istisna (var/yok), F2 hızlı kontrol sonucu, Ek H ön işleri, atlanan fazlar, tek funnel düşüşü adayı, G1 aday listesi (yorum yanıtları, puan sıfırlama, metadata), önceden yazılmış öldür kriteri (F9'a taşınan). `state.json`'a yazılan alanlar: `reentry_phase`, `reentry_queue[]`, `diagnosis.date`, `diagnosis.weighted_score`.

### 7.9 Relaunch, rebrand ve yeni arayüz seçenekleri

Bu üç seçenek karar matrisinin değil, yeniden giriş fazının içinde seçilen yürütme biçimleridir. Teşhis yalnız uygunluğunu yazar; yürütme ilgili bölümde ve kendi kapılarıyla olur.

| Seçenek | Ne zaman aday | Ne zaman aday değil | Yürütme yeri |
|---|---|---|---|
| Relaunch (aynı ad, yeni sürüm, yeniden duyuru) | Karar `kurtar` ya da `yeniden_kur`, kök neden çözülmüş bir sürüm hazır, boyut 6 ≤ 1 | Kök neden çözülmeden; puan toparlanması büyüme demek değildir, relaunch sonrası 90 gün edinim ve retention izlenir ([Foursquare, VentureBeat](https://venturebeat.com/business/as-relaunch-hype-subsides-will-foursquare-survive)) | F6, F7 (19.4) |
| Rebrand | Boyut 8 ≤ 1 ve neden isim ya da konum (F2 hızlı kontrolü c = evet), ya da isim kapısı (9.1) kırmızı | Marka araması toplam kurulumun büyük kısmıysa ertelenir; addaki keyword'lerin trafik payı ölçülmeden yapılmaz | F3, 9.6 protokolü |
| Yeni arayüz / redesign | Boyut 2 ya da 3 ≤ 1 ve sorun navigasyon ya da bilgi mimarisinde | Özellik paritesi yoksa zorunlu geçiş yapılmaz | F4, 10.10 (opt-in beta, staged rollout) |
| iOS overview rating sıfırlama (relaunch'a eşlik) | Tek kural 9.6'dadır: eski puan 4,0 altında ve yeni sürüm şikayet nedenini kesin çözdü, istem akışı hazır ([brd §2]); [aud §3] daha sıkı bir öneri (< 3,5) verir, ikisi de öneridir (sentez) | Rebrand tek başına sıfırlama nedeni değildir | G1 onay paketi `UYARI (geri dönüşsüz)` satırıyla; sıfırlamayı insan yapar |

Dersler (vaka etiketleriyle): Sonos 2024'te zorla geçilen yeniden yazılmış app krize döndü, 2026 navigasyonu opt-in beta ile geldi: eski sürümü bir gecede kapatma (doğrulanmadı, orta güven, [Customer Experience Dive](https://www.customerexperiencedive.com/news/sonos-software-updates-restore-trust/747597/)). Essent (2,2 → 3,7) ve CallRail (1,5 → 4,5) vakaları "önce stabilite, sonra navigasyon" sırasını destekler ama şirket ya da vendor beyanıdır (düşük). Kalıcı tanımlayıcılar: iOS bundle ID build yüklendikten sonra değişmez (doğrulandı); Android package name'in değişmezliği genel kabul gören kural, Google sayfası okunmadı (doğrulanmadı); rebrand'de ikisi de korunur (9.2).

### 7.10 Dal C

- Zorunlu veri: ASC (Sales and Trends, abonelik raporları, Analytics + peer) ve RevenueCat (ya da Adapty/Superwall analitiği); Android varsa Play bulk + vitals.
- Ağırlık seti C (7.2): retention, monetizasyon ve mağaza önde. Yeniden girişte en sık adaylar F4 (retention, onboarding), F6 (mağaza), F2 (monetizasyon).
- Dal özel kontroller: AI app ise RevenueCat'in AI bulgusu (ödeyen başına %41 fazla gelir, churn %30 hızlı; v1 §2.2) monetizasyon ve retention satırlarına not olarak düşer; aylık 50 USD altı AI üründe "trial gibi churn" uyarısı (Bölüm 3.4).
- Birincil yetenekler: `slot:aso_metadata`, `slot:store_reviews`, `slot:conversion_cro`, `slot:retention_mechanics`. Bu fazda mağazaya hiçbir şey gönderilmez; sonraki fazlarda metadata ve binary için agent G1 onay paketini hazırlar (metin, görsel, sürüm notu, kontrol listesi), gönderimi insan yapar.

### 7.11 Dal B

- Zorunlu veri: Stripe (MRR, churn, expansion), ürün analitiği (aktivasyon, kohort), destek etiketleri, CRM. Mağaza boyutu (6) review siteleri ve marketplace listelemesiyle okunur; mobil app varsa ayrıca mağaza satırı.
- Ağırlık seti B: aktivasyon ve NRR/GRR önde, güvenlik 15 (B2B satışta güvenlik anketi ve SOC 2 talebi).
- Dal özel kontroller: Core Web Vitals (boyut 9), DPA, SOC 2 durumu ve EU Data Act switching yükümlülükleri (boyut 10, Bölüm 18.5); `motion` sales-led ise pipeline kaynak dağılımı edinim satırına girer.
- Birincil yetenekler: `slot:unit_economics`, `slot:product_analytics`, `z2o-os:seo-site-audit` (web), `slot:privacy_compliance`.

### 7.12 Dal T

- Zorunlu veri: dizin ve kanal kullanım ekranları (kurulum, aktif bağlantı, çalıştırma, hata oranı), kendi log ya da Langfuse çağrı ve hata export'u, harici checkout. Mağaza boyutu (6) dizin listeleme durumudur (Community, Verified incelemesi).
- Ağırlık seti T: ürün değeri, teknik (latency, hata oranı), güvenlik (veri, AI veri kuralları, dizin politikası) ve edinim (dizinler, organik) önde.
- Dal özel kontroller: `z2o-os:mcp-server-eval` ile gerçek görevlerde başarı oranı (sunucu bu oturuma bağlı olmalı); LLM uygulama güvenliği (prompt injection, veri sızdırma; 18.8); dizinlerde dijital satış yasağıyla uyum (18.7).
- T için yayınlanmış teşhis benchmark'ı yoktur; 3, 4 ve 9. boyut bantları ilk T ürününde kalibre edilir (sentez).

### 7.13 Mod B notu

Bu bölümün tamamı Mod B'dir. Üç bağlantı noktası: (1) `oldur_pivot` kararında pivot seçilirse yeni hipotez Mod A ile Bölüm 6'dan girer, eski app için 15.8 sunset ya da bakım ayrı kayıttır. (2) Teşhis puan kartı F9'da ayda bir aynı şablonla yeniden skorlanır; K9P bu serinin trendine bakar ve 7.7 matrisini aylık koşar. (3) Kill switch (gün 30): ilk gerçek app bu fazı manuel export ile geçemezse Mod B v2.1'e ertelenir; ilk koşu aynı zamanda ağırlık ve öldür eşiklerinin kalibrasyonudur (açık karar 6).

### 7.14 Operasyon kartı

<!-- appbuilder:katalog-alintisi faz=F1-B kaynak=.appbuilder/workflow-catalog.json sha256=0b5335bf9bfa -->

Bu kart `.appbuilder/workflow-catalog.yaml` kataloğundan üretilmiş alıntıdır; bağlayıcı metin katalog ve kapı dosyasıdır. Adım listesi çalışma anında `python3 "{plugin_root}/scripts/catalog.py" steps --faz F1-B --json` ile alınır.

| Alan | Değer |
|---|---|
| Faz | F1-B, Mevcut app teşhisi |
| Olgunluk | `dogrulanmis` |
| Director | `appb-product-director` |
| Mod | B |
| Amaç | Mevcut app'i salt-okuma veriyle 11 boyutta puanla, karar matrisini uygula, yeniden giriş fazını 7.8 kuralıyla seç |
| Ön koşul | {"g0_kaniti": "F0/00-sinif.md", "kapi": "K0", "mod": "B", "sonuc": "gec"} |
| Kapı | [K1B](../../project-template/.appbuilder/gates/K1B.md) |

| Alt workflow | Tür | Giriş kapısı | Adım | İş | Slot | Çıktı |
|---|---|---|---|---|---|---|
| F1B-veri-manuel | hazirlik |  | F1B.0 | Export talimatı, dosya kontrolü ve MANIFEST | `data_profiling` | F1/raw/MANIFEST.md |
| F1B-veri-connect | yurutme | G0 | F1B.1 | Salt-okuma bağlantı kurulumu ve doğrulama (F1B-connect) | `data_connection` | F1/veri-baglantilari.md |
| F1B-teshis | hazirlik |  | F1B.3 | Yorum madenciliği (6 adım) | `aso_audit` | F1/yorum-temalari.md |
| F1B-teshis | hazirlik |  | F1B.4 | Teknik sağlık, güvenlik ve platform zorunlulukları kontrol listesi (7.3) | `security_review` | F1/teknik-kontrol.md |
| F1B-teshis | hazirlik |  | F1B.5 | Funnel ve peer kıyası, tek funnel düşüşü adayı (7.5) | `product_analytics` | F1/funnel-peer.md |
| F1B-teshis | hazirlik |  | F1B.6 | Rakip kıyası (7.6) | `competitive_research` | F1/rakip-kiyasi.md |
| F1B-teshis | hazirlik |  | F1B.2 | 11 boyutlu puan kartı (7.2) | `audit_360` | F1/teshis-puan-karti.md |
| F1B-kapi | kapi |  | F1B.7 | Karar matrisi ve yeniden giriş (7.7, 7.8) | `stress_test` | F1/karar.md, gates/K1B-{date}.md |
| F1B-devir | yurutme | K1B | F1B.D1 | state.reentry_phase ve reentry_queue yaz (yalnız K1B onayından sonra) | `reentry_planning` | F1/yeniden-giris-plani.md |
| F1B-devir | yurutme | K1B | F1B.D2 | F2 30 dk hızlı konum kontrolünü seçilen fazın hazırlığına ekle (7.8 kural 6) | `reentry_planning` | F1/yeniden-giris-plani.md |
| F1B-devir | yurutme | K1B | F1B.D3 | Ek H ön işlerini seçilen fazın hazırlık alt workflow'una ekle | `reentry_planning` | F1/yeniden-giris-plani.md |
| F1B-devir | yurutme | K1B | F1B.D4 | G1 aday listesini seçilen fazın yürütme alt workflow'una devret | `reentry_planning` | F1/yeniden-giris-plani.md |

<!-- /appbuilder:katalog-alintisi -->
