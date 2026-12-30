## Ek D. Metrik sözlüğü

Bölüm 17.5'in makine okunur halidir: `.appbuilder/metrics.yaml`. Pazartesi tablosunun (15.1) her satırı ve her sayısal kapı ölçütü buradaki bir metrik `id`'sine bağlanır; sözlükte olmayan metrik kapıya giremez. v2 tasarım sürümü (14 Ekim 2026) ve plugin `metrics.yaml`'ı 65 metrik taşır: 8 ortak, 9 agent ekibi (Bölüm 4.7), C bölümünde 27, B bölümünde 13, T bölümünde 8; bazı metrikler birden çok dala açıktır (ör. `play_crash_orani` C ve B, `mrr` B ve T).

### D.1 Dosya ve şema

| Alan | İçerik | Örnek |
|---|---|---|
| `id` | snake_case, tekil; kapı dosyasında `metrik: <id>` | `rpd_d60` |
| `ad`, `tanim` | Okunur ad ve tek cümle tanım | "Revenue per download, D60" |
| `formul` | Hesap; pay ve payda aynı pencere ve kohortta | `kohort geliri (D60) / kohort indirmesi` |
| `birim` | adet, oran, USD, gün, ay, dakika, token | USD |
| `dal` | C, B, T listesi | [C] |
| `kaynak.birincil`, `kaynak.yedek` | `{ad, sorgu, manuel}`; `manuel` export dosya adı şablonu (Bölüm 7.1) | `revenuecat`, yedek `asc` |
| `pencere`, `min_orneklem` | Metriğin varsayılanı; kapı ölçütü kendi pencere ve örneklemini yazdıysa ölçüttekisi geçerlidir | "60 gün kohort", 1000 |
| `sorgu_notu` | Hız sınırı, saat dilimi, gecikme, doğrulama notu | "RevenueCat Charts 25 istek/dk, API key ya da developer başına (düzeltildi)" |
| `tanim_etiketi`, `ref` | `kural`, `sentez` ya da `doğrulanmadı`; tanımın kaynağı | `kural`, "v1 §8.7" |
| `kullanildigi` | Bağlı kapı ölçütleri ve `pazartesi.<dal>` | `[K8.C.d60, K1B.kaynak]` |

Dosya ayrıca `saat_dilimi` (ASC PT, RevenueCat ve Play UTC), `kaynak_onceligi` ve `pazartesi` (Ek D.4) bloklarını taşır.

### D.2 Kurallar

1. **Tek tanım.** Bir metrik yalnız bu dosyada tanımlanır; faz bölümleri ve kapı dosyaları formül tekrar yazmaz, `id` verir.
2. **Kaynak sayısı.** Her metrik bir birincil ve en çok bir yedek kaynak taşır. İkisi arasındaki fark `kaynak_farki` ile hesaplanır: F1-B'de veri boyutunun puanı (K1B.veri), F9'da iş açma tetiği (K9.tutarlilik). Eşik %10 öneridir (aud §1, orta güven).
3. **Kaynak önceliği.** C'de haftalık gelirin tek birincil kaynağı RevenueCat'tir, mağaza verisi yedek ve mutabakat içindir ([RevenueCat](https://www.revenuecat.com/docs/api-v2/charts-and-metrics.md); dat §3). B'de Stripe, T'de sunucu logu ya da LLM iz aracı (ör. Langfuse) birincildir; dizin ekranları (Claude plugin Usage sekmesi) yedektir.
4. **Gün sınırı.** ASC Pasifik saatiyle, RevenueCat ve Play UTC ile gün keser; kıyas aynı gün sınırıyla yapılır ve fark MANIFEST'e yazılır (Bölüm 7.1).
5. **Pencere ve örneklem önceliği.** Kapı ölçütündeki `pencere` ve `min_orneklem` metriğin varsayılanını geçersiz kılar, çünkü ölçüt hash'lidir.
6. **Değişiklik.** Formül ya da pencere değişikliği `schema_version`'ı artırır ve `kullanildigi` listesindeki kapı dosyalarının `surum`'u artırılır (Ek C.2); açık kapı paketleri `netleştir` olur.
7. **Manuel mod.** v2.0 varsayılanı `data_mode: manuel`'dir (kesinleşmiş karar; `state.json` alan adı `data_mode`). `manuel` alanı haftalık export'un `F9/raw/{date}/` altındaki adını verir; dosya yoksa tabloya "veri yok + neden" yazılır, tahmin yazılmaz. API toplama Pazartesi elle tetiklenen workflow'dur; n8n job'ı sonraki sürüm adayıdır (G4). ASC .p8 anahtarı agent tarafından okunmaz kuralı aynen geçerlidir (açık karar 8, seçenek a).
8. **Etiket.** `tanim_etiketi: doğrulanmadı` olan metrik (v2 sürümünde yalnız `ai_sov_aylik`: basit SOV formülü doğrulanmadı, brd §7) karar ölçütüne bağlanamaz; yalnız trend satırıdır.
9. **Ücretli ve dış kaynak.** Ücretli veri çağrısından önce `budget.py` (yalnız `tooling` kovası global aylık tavana, profil `budget.cap_usd`, sayılır); veri Composio gibi bir bulut aracına çıkarsa `UYARI (dış veri): <ne> → <servis>` satırı yazılır.
10. **Kişisel veri.** Yorum metni ve kullanıcı adı içeren export'lar `F1/raw/` ya da `F9/raw/` dışına kopyalanmaz; metrik yalnız sayı ve etiket taşır.

### D.3 Metrik listesi

Sorgu notları, yedek kaynak sorguları ve manuel dosya adları `metrics.yaml`'dadır.

| id | Ad | Formül | Birincil kaynak | Dal | Tanım etiketi |
|---|---|---|---|---|---|
| `kaynak_farki` | Kaynaklar arası fark | abs(a - b) / max(a, b) | hesap | C, B, T | sentez |
| `kanit_tazeligi_gun` | Kaynak tazeliği | olcum_tarihi - son_veri_tarihi | manifest | C, B, T | kural |
| `magaza_puani` | Mağaza ya da listeleme puanı | platformun gösterdiği puan (Play: yakın tarihli puanlara ağırlıklı) | asc (yedek: play) | C, B, T | kural |
| `yorum_tema_payi` | Yorum teması payı | etiketli 1-2 yıldız yorum / tüm 1-2 yıldız yorum | yorum_arsivi | C, B, T | sentez |
| `gsc_branded_tiklama` | GSC branded tıklama | sum(clicks) where query_type = branded | gsc | C, B, T | kural |
| `ai_sov_aylik` | Aylık AI share of voice | kendi marka anılması / (kendi + ilk 3 rakip anılması) | prompt_seti | C, B, T | doğrulanmadı |
| `destek_ilk_yanit_suresi` | Destek ilk yanıt süresi | medyan(ilk_yanit_zamani - acilis_zamani) | destek_araci | C, B, T | kural |
| `puan_karti_skoru` | Teşhis puan kartı ağırlıklı skoru | sum(puan / 3 x agirlik), NOT_ASSESSED boyutlar hariç ve ağırlık yeniden normalize | puan_karti | C, B, T | sentez |
| `faz_suresi_gun` | Faz süresi | gates.<K>.date - phases.<F>.start | state | C, B, T | sentez |
| `kapi_geri_donus` | Kapıda geri dönüş | count(gates.<K>.history where result = netlestir) | state | C, B, T | sentez |
| `ilk_deneme_gecis_orani` | İlk denemede ölçüt geçiş oranı | PASS ölçüt sayısı / türetilen ölçüt sayısı (ilk paket) | state | C, B, T | sentez |
| `kapi_insan_suresi_dk` | Kapı başına insan süresi | gates.<K>.human_minutes | onay_paketi | C, B, T | sentez |
| `faz_okuma_token` | Faz başına agent okuma token'ı | oturum kullanım özetinden okuma token toplamı | oturum_ozeti | C, B, T | sentez |
| `faz_maliyet_usd` | Faz token ve araç maliyeti | token maliyeti + global harcama defterinde '<slug>: ' önekli kalemler | budget_json | C, B, T | kural |
| `sessiz_fallback` | Sessiz fallback | count(olay) | state | C, B, T | kural |
| `onaysiz_geri_donussuz` | Onaysız geri dönüşsüz eylem | count(olay) | ops_report | C, B, T | kural |
| `olcum_doluluk_orani` | olcum doluluk oranı | olcum dolu ölçüt / toplam ölçüt (gates/K*.md) | gates | C, B, T | sentez |
| `impressions` | Impressions | sum(impressions) tüm içerik | tiktok_ig | C | kural |
| `reach` | Reach | sum(reach) tüm içerik | tiktok_ig | C | kural |
| `magaza_tiklama` | Clicks ya da marka araması | ASC arama kaynağı ürün sayfası görüntülemesi (marka terimi) | asc | C | kural |
| `indirme` | Installs (ilk kez indirme) | asc first-time downloads + play installs (aynı pencere) | asc (yedek: analitik) | C | kural |
| `kayit` | Registrations (onboarding_complete) | count(distinct user) onboarding_complete | analitik | C | kural |
| `trial` | Trials | count(trial_started) | revenuecat (yedek: asc) | C | kural |
| `satin_alma` | Purchases | count(purchase, ilk ödeme) | revenuecat (yedek: asc) | C | kural |
| `gelir` | Revenue | sum(proceeds) | revenuecat (yedek: asc) | C | kural |
| `first_action_orani` | first_action oranı | users(first_meaningful_action) / users(onboarding_complete), aynı kohort | analitik | C | kural |
| `retention_d1` | Day 1 retention | users(day_n_return n=1) / kohort | analitik (yedek: asc) | C | kural |
| `retention_d7` | Day 7 retention | users(day_n_return n=7) / kohort | analitik | C | kural |
| `retention_d30` | Day 30 retention | users(day_n_return n=30) / kohort | analitik | C | kural |
| `indirme_odeme_d35` | İndirme → ödeme (D35) | kohortta 35 gün içinde ödeyen / kohort indirme | revenuecat (yedek: asc) | C | kural |
| `trial_odeme` | Trial → ödeme | ödemeye dönen trial / biten trial | revenuecat | C | kural |
| `rpd` | Revenue per download | gelir / indirme, aynı pencere ve aynı ülke seti | revenuecat | C | kural |
| `rpd_d60` | Revenue per download, D60 | kohort geliri (D60) / kohort indirmesi | revenuecat (yedek: asc) | C | kural |
| `cpi` | Cost per install | kanal harcaması / kanal atıflı indirme | reklam_export | C | kural |
| `optimizasyon_event_haftalik` | Optimize edilen event (7 gün, ad set başına) | count(optimizasyon event'i) ad set, 7 gün | meta | C | kural |
| `ltv_tahmini` | Tahmini LTV | yöntem F8/birim-ekonomi-{date}.md'de (ör. ARPPU x ödeme oranı x beklenen ömür); varsayımlar ve tarih zorunlu | revenuecat | C | kural |
| `ltv_cac` | LTV / CAC (gerçek) | kohort 12 ay geliri / kohort edinim maliyeti | revenuecat (yedek: reklam_export) | C | kural |
| `icerik_izlenme_max` | En yüksek içerik izlenmesi | max(views) içerik başına | tiktok_ig | C | kural |
| `icerik_kaydetme_orani` | İçerik kaydetme oranı | max(saves / views) içerik başına | tiktok_ig | C | kural |
| `paylasim_orani` | Paylaşım ekranı gönderimi / aktif kullanıcı | users(share_screen_sent) / aktif kullanıcı | analitik | C | kural |
| `play_crash_orani` | Play user-perceived crash rate | Android vitals tanımı | play | C, B | kural |
| `play_anr_orani` | Play user-perceived ANR rate | Android vitals tanımı | play | C, B | kural |
| `crash_free_oturum` | Crash-free oturum oranı | çökmesiz oturum / toplam oturum | crashlytics | C, B | kural |
| `referral_payi` | Referral ile gelen indirme payı | referral atıflı indirme / indirme | analitik | C | kural |
| `ziyaretci_kayit` | Visitor → signup | signup / tekil ziyaretçi | ga4 | B | kural |
| `aktivasyon_orani` | Aktivasyon oranı | workspace(activated) / workspace(signup), aynı kohort | analitik | B | kural |
| `pql_sayisi` | PQL sayısı | count(distinct workspace) pql | analitik | B | sentez |
| `free_to_paid_6ay` | 6 ay free-to-paid | kohortta 6 ay içinde ödeyen / kohort | stripe | B | kural |
| `mrr` | MRR | sum(aktif aboneliklerin aylık normalize tutarı) | stripe | B, T | kural |
| `nrr` | Net revenue retention | (başlangıç MRR + genişleme - daralma - churn) / başlangıç MRR, 12 ay | stripe | B | kural |
| `grr` | Gross revenue retention | (başlangıç MRR - daralma - churn) / başlangıç MRR, 12 ay, en çok 1 | stripe | B | kural |
| `genisleme_hareketi` | Expansion hareketi | count(seat_added, credit_consumed artışı, upgrade) ödeyen müşterilerde | stripe (yedek: analitik) | B | sentez |
| `odeyen_musteri` | Ödeyen müşteri | count(distinct müşteri) imzalı ve faturalanmış | stripe (yedek: crm) | B | kural |
| `cac_payback_ay` | CAC payback | CAC / (yeni müşteri başı aylık MRR x brüt marj) | muhasebe | B | kural |
| `burn_multiple` | Burn multiple | net burn / net new ARR, çeyrek | muhasebe | B | kural |
| `ai_brut_marj` | AI brüt marjı | (AI geliri - LLM ve altyapı maliyeti) / AI geliri | faturalama (yedek: langfuse) | B, T | kural |
| `cwv_p75` | Core Web Vitals P75 | p75(LCP), p75(INP), p75(CLS) | crux | B, T | kural |
| `kurulum` | Kurulum | count(connection_added) | sunucu_log (yedek: claude_plugin_usage) | T | kural |
| `haftalik_aktif_baglanti` | Haftalık aktif bağlantı | count(distinct connection) where tool_call basari = true, 7 gün | sunucu_log (yedek: claude_plugin_usage) | T | sentez |
| `kullanici_basi_cagri` | Kullanıcı başı tool çağrısı | count(tool_call basari = true) / haftalik_aktif_baglanti | sunucu_log | T | kural |
| `tool_hata_orani` | Tool hata oranı | count(tool_error) / count(tool_call), tool başına | sunucu_log (yedek: claude_plugin_usage) | T | kural |
| `ilk_konusma_basarili_cagri` | İlk konuşmada başarılı tool çağrısı oranı | oturum(ilk konuşmada basari = true) / test oturumu | langfuse | T | kural |
| `harici_checkout_donusumu` | Harici checkout dönüşümü | purchase / checkout_view, web | web_analitik (yedek: stripe) | T | kural |
| `action_marji` | Action başı marj | (usage geliri - LLM ve altyapı maliyeti) / faturalanan çağrı | stripe (yedek: langfuse) | T | kural |
| `dizin_basvuru` | Dizin başvurusu | count(kanal) where basvuru_tarihi dolu | listeleme_paketi | T, B | kural |

### D.4 Pazartesi tablosu satır bağlama

Sabit sıra, dal başına (v1 §12.2 sırası C'de korunur). Satır = metrik `id`. H bindirmesinde iki blok yazılır: bireysel huni C listesi (mobilse), organizasyon hunisi B listesi.

| Blok | Satırlar (sırayla) |
|---|---|
| C | `impressions`, `reach`, `magaza_tiklama`, `indirme`, `kayit`, `trial`, `satin_alma`, `gelir`, `retention_d1`, `retention_d7`, `retention_d30`, `rpd`, `first_action_orani`, `paylasim_orani` |
| B | `ziyaretci_kayit`, `aktivasyon_orani`, `pql_sayisi`, `free_to_paid_6ay`, `mrr`, `nrr`, `grr`, `cac_payback_ay`, `burn_multiple` |
| T | `kurulum`, `haftalik_aktif_baglanti`, `kullanici_basi_cagri`, `tool_hata_orani`, `harici_checkout_donusumu` |
| Ortak haftalık | `gsc_branded_tiklama`, `yorum_tema_payi`, `kaynak_farki` (mutabakat bölümü) |
| Ortak aylık (K9P paketi) | `ai_sov_aylik`, `puan_karti_skoru` |

K9.tablo ölçütü bu listeyi okur: listedeki her satırda değer ya da "veri yok + neden" olmalıdır. `cac_payback_ay` ve `burn_multiple` satırları yalnız trend gösterir (eşikleri doğrulanmadı, Ek C.3 kural 3).

