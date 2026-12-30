## 20. Artefakt şablonları

v1 §14'teki "kendi uygulamana uygulama şablonu" v2'de tek bir tablo değil, faz artefaktlarına dağılmış dosyalardır. İlke aynen korunur: **boş alan, o alanın bağlı olduğu kapının geçilmediği anlamına gelir.** Her alan bir artefakt dosyasına ve bir kapı ölçütüne bağlanır (gd §2 madde 14, ops Etki 10).

### 20.1 Şablon listesi ve dosya yolları

| Konu | Kural |
|---|---|
| Şablon kaynağı | `templates/<ad>.md` (plugin `project-template/templates/`; init app klasörüne kopyalar). Bağlayıcı şablon adı adımın katalogdaki `sablon` alanıdır; bu tablo playbook tasarım listesidir |
| Artefakt kökü | `{artifact_root}/<slug>/` (app klasörü; init kurar); faz klasörleri `F0/` ... `F9/` |
| Adlandırma | Faz artefaktı sabit ad (`F2/gtm.md`); tekrarlayan artefakt tarihli (`F9/pazartesi-{date}.md`); kapı paketi `gates/K<n>-{date}.md` |
| Çakışma | Dosya adı ve şablonun kesin listesi faz bölümlerinin operasyon kartındadır (`cikti_artefakti`); bu tablo ile kart çakışırsa kart geçerlidir |
| Sahip | Her artefaktı üreten adımın model kademesi (`director`, `lead`, `specialist`; Bölüm 4.2); kapı kararını yalnız insan verir |
| Bütünlük | Kapı paketi fazın artefaktlarını yol ve SHA-256 ile listeler; onaydan sonra değişen artefakt kapıyı yeniden açar (Bölüm 4.1) |

**Ortak şablon iskeleti** (her `templates/*.md` bu başlıkla başlar):

```markdown
---
slug: <slug>
faz: F<n>
dal: C | B | T          # H ürünlerde iki blok
mod: A | B
kapi: K<n>
sablon: <ad>@<sürüm>
tarih: {date}
durum: taslak | onay_bekliyor | onayli
---
<Artefakt adı>

| Alan | Cevap | Kanıt (link, dosya, ölçüm) | Etiket |
|---|---|---|---|
| <alan> |  |  | doğrulandı / düzeltildi / doğrulanmadı / folklor / sentez |

**Açık noktalar**

**Bağlı kapı ölçütleri**
- K<n>.<id>: <ölçüt metni gates/K<n>.md'den, değiştirilmez>
```

**Faz artefaktları:**

| Faz | Artefakt (`{artifact_root}/<slug>/...`) | Şablon (`templates/`) | Sahip kademe | Kapı | Dal |
|---|---|---|---|---|---|
| F0 | `state.json` | Ek B şeması | specialist | K0 | C B T |
| F0 | `F0/00-sinif.md` | `sinif-karti.md` | director | K0 | C B T |
| F0 | `progress.md` | `progress.md` | specialist | (yok) | C B T |
| F1-A | `F1/problem.md` | `problem-his.md` (C), `problem-jtbd.md` (B), `problem-host.md` (T) | director | K1A | C B T |
| F1-A | `F1/rakip-matrisi.md` | `konsantrasyon-testi.md` | lead | K1A | C B T |
| F1-A | `F1/test-sonucu.md` | `sendability-dayone-toolfirst.md` | director | K1A | C B T |
| F1-A | `F1/firsat-degerlendirme.md` | `firsat-degerlendirme.md` | director | K1A | C B T |
| F1-B | `F1/raw/MANIFEST.md` | `raw-manifest.md` | specialist | K1B | C B T |
| F1-B | `F1/teshis-puan-karti.md` | `teshis-puan-karti.md` | director | K1B | C B T |
| F1-B | `F1/yorum-temalari.md` | `yorum-temalari.md` | lead | K1B | C (mobil) |
| F1-B | `F1/karar.md` | `teshis-karar.md` | director | K1B | C B T |
| F2 | `F2/deger-onerisi.md` | `deger-onerisi.md` | director | K2 | C B T |
| F2 | `F2/gtm.md` | `gtm-C.md`, `gtm-B.md`, `gtm-T.md` (katalogda tek kalıp: `gtm-<dal>.md`) | director | K2 | dala göre |
| F2 | `F2/anayasa.md` | `anayasa.md` | director | K2 | C B T |
| F2 | `F2/monetizasyon-hipotezi.md` | `monetizasyon-hipotezi.md` | lead | K2 | C B T |
| F3 | `F3/isim-kapisi.md` | `isim-kapisi.md` | lead | K3 | C B T |
| F3 | `F3/marka-platformu.md` | `marka-platformu.md` | director | K3 | C B T |
| F3 | Ses kartı (yolu `state.brand.voice_card`) | `brand.entity` kural paketine göre (21.6) | lead | K3 | C B T |
| F4 | `F4/prd.md` | `prd-ears.md` | lead | K4 | C B T |
| F4 | `F4/navigasyon.md` | `navigasyon.md` | lead | K4 | C B T |
| F4 | `F4/onboarding.md` | `onboarding.md` | lead | K4 | C B T |
| F4 | `F4/aha-ttv.md` | `aha-ttv.md` | lead | K4 | C B T |
| F4 | `F4/aktivasyon.md` | `aktivasyon.md` | lead | K4 | C B T |
| F4 | `F4/tokens.json` | DTCG 2025.10 | lead | K4 | C B T |
| F4 | `F4/tasarim-sistemi.md` | `tasarim-sistemi.md` | lead | K4 | C B T |
| F4 | `F4/a11y-matrisi.md` | `a11y-matrisi.md` | lead | K4 | C B T |
| F4 | `F4/retention-mekanikleri.md` | `retention-mekanikleri.md` | lead | K4 | C B T |
| F4 | `F4/prototip-testi.md` | `prototip-testi.md` | lead | K4 | C B T |
| F4 | `F4/icerik-plani.md` | `icerik-plani.md` | lead | K4 | koşullu (`retention: habit`, içerik ağırlıklı) |
| F4 | `F4/redesign-plani.md` | `redesign-plani.md` | lead | K4 | koşullu (Mod B) |
| F5 | `F5/mimari.md` | `mimari.md` | director | K5 | C B T |
| F5 | `F5/event-semasi.md` | `event-semasi.md` | lead | K5 | C B T |
| F5 | `F5/guvenlik-raporu-{date}.md` | `guvenlik-raporu.md` | lead | K5 | C B T |
| F5 | `features.json` | `features.md` (JSON alan tanımı) | specialist | K5 | C B T |
| F6 | `F6/aso-paketi.md` | `aso-paketi.md` | lead | K6 | koşullu (`surfaces` mobil) |
| F6 | `F6/listeleme-paketi.md` | `listeleme-paketi.md` | lead | K6 | koşullu (`surfaces` tool; B'de entegrasyon) |
| F6 | `F6/uyum-checklist.md` | `uyum-checklist.md` | lead | K6 | C B T |
| F6 | `F6/kreatif-bankasi.md` | `kreatif-bankasi.md` | lead | K6 | C B T |
| F6 | `F6/yerellestirme.md` | `yerellestirme.md` | lead | K6 | C B T |
| F6 | `F6/lifecycle.md` | `lifecycle-destek.md` | lead | K6 | C B T |
| F6 | G1 onay paketi (kimlik `{packet}`) | `onay-paketi.md` (Bölüm 4.4) | lead | K6 (G1) | C B T |
| F7 | `F7/lansman-raporu-{date}.md` | `lansman-raporu.md` | lead | K7 | C B T |
| F7 | `F7/icerik-takvimi.md` | `icerik-takvimi.md` | lead | K7 | C B T |
| F8 | `F8/kanal-plani.md` | `kanal-plani.md` | lead | K8 | C B T |
| F8 | `F8/kreatif-matrisi.md` | `kreatif-matrisi.md` | lead | K8 | C B T |
| F8 | `F8/satis-hatti.md` | `satis-hatti.md` | lead | K8 | koşullu (B, `motion` plg+sales ya da sales-led) |
| F8 | `F8/destek-cs.md` | `destek-cs.md` | lead | K8 | C B T |
| F9 | `F9/pazartesi-{date}.md` | `pazartesi-C.md`, `pazartesi-B.md`, `pazartesi-T.md` (katalogda `pazartesi-<tip>.md`) | specialist | K9 | dala göre (H iki blok) |
| F9 | `experiments.json` | `deney-backlog.md` (JSON alan tanımı) | specialist | K9 | C B T |
| F9 | `F9/portfoy-karari-{date}.md` | `portfoy-karari.md` | director | K9P | C B T |
| F9 | `F9/sunset-plani.md` | `sunset-plani.md` | director | K9P (G1, G2) | koşullu (öldür ya da pivot) |
| Her faz | `gates/K<n>-{date}.md` | `kapi-paketi.md` + ölçütler `.appbuilder/gates/K<n>.yaml`'dan (Ek C, hash) | director | K<n> | C B T |

Onay paketi şablonu `templates/onay-paketi.md`, kapı paketi şablonu `templates/kapi-paketi.md`'dir (Bölüm 4.4); burada tekrarlanmaz.

**v1 §14 alanlarının dağıtımı.** v1 §14'ün 48 alanı aşağıdaki dosya ve kapılara taşındı. v1 alanları C dalıdır; B ve T karşılıkları 20.2'dedir.

| v1 bölümü | v1 alanı | v2 artefaktı | Kapı | Not |
|---|---|---|---|---|
| 14.1 | Doldurulan duygu boşluğu (Bölüm 3.1) | `F1/problem.md` | K1A | v1 §3.1 his haritası (6.1) |
| 14.1 | Tek mekanik (1 etkileşim) | `F1/problem.md` | K1A | |
| 14.1 | Karakter / ritüel / günlük sıfırlanan problem | `F4/retention-mekanikleri.md` | K4 | 10.9 |
| 14.1 | Paywall anı (hissin zirvesi) | `F2/monetizasyon-hipotezi.md` | K2 | Ekran yeri `F4/prd.md` |
| 14.1 | Ödeme biçimi (abonelik / coin / dakika / hybrid) | `F2/monetizasyon-hipotezi.md` | K2 | 16.1-16.4 |
| 14.1 | Tek cümle değer önerisi (Bölüm 3.5 şablonu) | `F2/deger-onerisi.md` | K2 | 8.1 |
| 14.1 | Sendability 3 sorusu (evet/hayır × 3) | `F1/test-sonucu.md` | K1A | |
| 14.1 | Konsantrasyon testi sonucu (erken / geç / açık alan) | `F1/rakip-matrisi.md`, `F1/firsat-degerlendirme.md` | K1A | 6.2 |
| 14.2 | Who (en yanıcı köşe) | `F2/gtm.md` | K2 | Persona özgüllüğü ayrı bağlamda |
| 14.2 | What (tek cümle sonuç) | `F2/gtm.md` | K2 | |
| 14.2 | Why (keskin acı) | `F2/gtm.md` | K2 | |
| 14.2 | Where (tek kanal) | `F2/gtm.md` | K2 | Beachhead (8.5) |
| 14.2 | How (tek format, tek hook, tek CTA) | `F2/gtm.md` | K2 | Uygulama `F7/icerik-takvimi.md` |
| 14.2 | When (tetik anı) | `F2/gtm.md` | K2 | |
| 14.3 | 5 tab | `F4/navigasyon.md` | K4 | 10.2 |
| 14.3 | Onboarding 3 adımı ve her adımın kişiselleştirdiği şey | `F4/onboarding.md` | K4 | 10.3 |
| 14.3 | Aha ekranı (metin ve görsel) | `F4/aha-ttv.md` | K4 | 10.4 |
| 14.3 | Activation milestone (event adı) | `F4/aktivasyon.md`, `F5/event-semasi.md` | K4, K5 | K5.event bu adı arar |
| 14.3 | Silinen "yazma" adımı | `F4/prd.md` | K4 | 10.6 |
| 14.3 | Kelime reframe listesi (en az 5 buton) | `F4/onboarding.md` | K4 | 10.3 |
| 14.4 | On-device'a alınan işler | `F5/mimari.md` | K5 | 11.2 |
| 14.4 | Bulut modeli katmanları (ucuz / orta / üst) ve yönlendirme kuralı | `F5/mimari.md` | K5 | 11.3 |
| 14.4 | Backend ve sync (Supabase / Firebase / PowerSync) | `F5/mimari.md` | K5 | 11.5 |
| 14.4 | Stack (SwiftUI / Expo / Flutter) ve ilk platform | `F5/mimari.md` | K5 | 11.6 |
| 14.4 | App Intent / AppFunction / MCP olarak sunulan core action | `F5/mimari.md` | K5 | 11.1, 11.4 |
| 14.4 | Güvenlik denetim listesi sahibi | `F5/guvenlik-raporu-{date}.md` | K5 | 11.9 |
| 14.4 | Regülasyon: AI Act Madde 50 disclosure, Apple 5.1.2(i), yaş derecesi | `F6/uyum-checklist.md` | K6 | Bölüm 18, 12.4 |
| 14.5 | Kimlik cümlesi (seri metni) | `F4/retention-mekanikleri.md` | K4 | |
| 14.5 | Kaybetme korkusu objesi ve streak freeze kuralı | `F4/retention-mekanikleri.md` | K4 | Streak freeze +%15 iddiası doğrulanmadı (v1) |
| 14.5 | Karakter sesi (3 örnek push) | `F4/retention-mekanikleri.md` | K4 | Ses `F3` ses kartına bağlı |
| 14.5 | Sosyal baskı mekaniği | `F4/retention-mekanikleri.md` | K4 | |
| 14.5 | Paywall modeli (hard / soft / zirve / dakika) | `F2/monetizasyon-hipotezi.md` | K2 | Test F9 deney backlog'unda |
| 14.5 | 3 plan + decoy fiyatları ve günlük framing | `F2/monetizasyon-hipotezi.md` | K2 | Fiyat değişikliği `always_ask` |
| 14.5 | Hybrid katman (consumable / lifetime) | `F2/monetizasyon-hipotezi.md` | K2 | 16.3 |
| 14.5 | Referral ödülü ve tetik event'i | `F8/kanal-plani.md` | K8 | 14.3 |
| 14.6 | Hesaplar ve ısınma tarihi | `F7/icerik-takvimi.md` | K7 | |
| 14.6 | Tek format | `F7/icerik-takvimi.md` | K7 | |
| 14.6 | 50 hook bankası konumu (Sheet linki) | `F6/kreatif-bankasi.md` | K6 | v1 Hafta 5 kapısı 50/50 |
| 14.6 | Sabit CTA metni | `F6/kreatif-bankasi.md` | K6 | |
| 14.6 | AI içerik pipeline'ı (araç, kadans, %70/%30 karışımı) | `F7/icerik-takvimi.md` | K7 | Hat 21.3 |
| 14.6 | Üçlü keyword seti (web / TikTok / App Store) | `F6/aso-paketi.md` | K6 | Ek locale keyword alanı eklenir (aso Etki 3) |
| 14.6 | İlk 10 micro creator listesi | `F7/icerik-takvimi.md` | K7 | Creator ödemesi `ad_spend` |
| 14.6 | Meta yapısı ve optimizasyon basamağı | `F8/kanal-plani.md` | K8 | |
| 14.7 | 5 event kurulum tarihi | `F5/event-semasi.md` | K5 | |
| 14.7 | Pazartesi tablosu linki | `F9/pazartesi-{date}.md` | K9 | Boş hali F6'da çalışır (12.7) |
| 14.7 | İlk RPD ve hedef CPI | `F7/lansman-raporu-{date}.md` (RPD), `F8/kanal-plani.md` (CPI) | K7, K8 | |
| 14.7 | Bu haftanın tek funnel düşüşü | `F9/pazartesi-{date}.md` | K9 | 15.2 |
| 14.7 | LTV/CAC (12. hafta) | `F8/kanal-plani.md` (tahmini LTV yöntemi), `F9/portfoy-karari-{date}.md` (gerçek LTV/CAC) | K8, K9P | 19.1 eşlemesi |

### 20.2 Dal başına zorunlu ve opsiyonel alanlar

Gösterim: **Z** zorunlu (boşsa kapı geçilmez), **O** opsiyonel, **K** koşullu (koşul sağlanınca zorunlu), boş hücre o dalda alan yoktur. Hibrit (H) üründe bireysel huni C sütununa, organizasyon hunisi B sütununa göre doldurulur; Pazartesi tablosu iki blokludur.

| Artefakt | Alan | C | B | T | Not |
|---|---|---|---|---|---|
| `F1/problem.md` | His ya da acı, tek mekanik | Z | | | C: v1 §3.1 |
| `F1/problem.md` | JTBD, ICP acısı, ekonomik alıcı | | Z | | |
| `F1/problem.md` | Host, iş akışı, birincil çağıran (insan/agent) | | | Z | |
| `F1/test-sonucu.md` | Sendability 3/3 | Z | | | |
| `F1/test-sonucu.md` | Day One listesine girme testi | | Z | | |
| `F1/test-sonucu.md` | Tool-first 3 koşulu | | | Z | sentez |
| `F1/firsat-degerlendirme.md` | Kill kriterleri (önceden yazılı), konsantrasyon sonucu | Z | Z | Z | |
| `F1/teshis-puan-karti.md` | 11 boyut, kaynak ve tarih, dal ağırlık seti | Z | Z | Z | Mod B; ağırlıklar kalibre edilecek |
| `F1/yorum-temalari.md` | 1-2 yıldızlı yorumların %70'i etiketli | K | O | | K: `surfaces` mobil |
| `F2/deger-onerisi.md` | Tek cümle değer önerisi | Z | Z | Z | Şablon varyantı dala göre |
| `F2/gtm.md` | Hexagon 6 soru | Z | | | |
| `F2/gtm.md` | ICP, April Dunford konumlandırma, GTM hareketi | | Z | | |
| `F2/gtm.md` | Host listesi, persona, ilk host | | | Z | |
| `F2/anayasa.md` | Ses, gizlilik, fiyat ilkeleri; yasak iddialar | Z | Z | Z | Tüm agent'lar okur |
| `F2/monetizasyon-hipotezi.md` | Paywall anı, plan + decoy, hybrid katman | Z | | | |
| `F2/monetizasyon-hipotezi.md` | Giriş modeli (trial/freemium/reverse trial), fiyat modeli, AI brüt marjı | | Z | | Marj < %50 ise usage katmanı |
| `F2/monetizasyon-hipotezi.md` | Fiyat birimi (koltuk/usage/abonelik + usage), harici checkout | | | Z | Dizinde dijital satış yok |
| `F3/isim-kapisi.md` | 5 adım (mağaza, trademark sınıf 9 ve 42, domain, handle, 30 karakter) | Z | Z | Z | T'de kalıcı slug |
| `F3/marka-platformu.md` | Konumlandırma, 3 ses sıfatı + 3 yasak ifade, kitle katmanı | Z | Z | Z | |
| `F4/prd.md` | EARS kabul ölçütleri, kapsam (aktivasyona kadar yol) | Z | Z | Z | |
| `F4/prd.md` | Paywall yeri, silinen yazma adımı | Z | | | |
| `F4/prd.md` | Roller ve izin matrisi, workspace, entegrasyon listesi | | Z | | |
| `F4/prd.md` | Tool listesi, annotation, hata semantiği, kimlik doğrulama | | | Z | |
| `F4/navigasyon.md` | 5 tab | Z | | | B: uygulama kabuğu (O); T: komut adları (Z, `F4/prd.md` içinde) |
| `F4/onboarding.md` | 3 adım, kelime reframe ≥ 5 | Z | | | |
| `F4/onboarding.md` | Ekip daveti, entegrasyon kurulumu | | Z | | |
| `F4/onboarding.md` | OAuth bağlantı akışı | | | Z | |
| `F4/aha-ttv.md` | Aha 60 sn | Z | | | |
| `F4/aha-ttv.md` | İlk çıktı ≤ 5 dk, ekip değeri 1-7 gün | | Z | | |
| `F4/aha-ttv.md` | İlk konuşmada ilk başarılı tool çağrısı | | | Z | |
| `F4/aktivasyon.md` | Activation milestone event adı | Z | | | |
| `F4/aktivasyon.md` | Aktivasyon tanımı ve PQL | | Z | | |
| `F4/aktivasyon.md` | Aktif bağlantı tanımı | | | Z | |
| `F4/a11y-matrisi.md` | WCAG 2.2 AA test matrisi | Z | Z | K | T: UI'lı yüzey (MCP App, uzantı) varsa |
| `F4/retention-mekanikleri.md` | Kimlik cümlesi, kaybetme korkusu, karakter sesi, sosyal baskı | K | | | K: `retention: habit` |
| `F4/retention-mekanikleri.md` | Workspace genişlemesi, entegrasyon derinliği, yıllık plan | | Z | | |
| `F4/retention-mekanikleri.md` | İş akışına gömülme, çoklu yüzeyden çağrılma | | | Z | |
| `F4/icerik-plani.md` | İçerik takvimi, üretim hattı, iddia kontrolü | K | | | K: `retention: habit` ve içerik ağırlıklı |
| `F5/mimari.md` | Stack, AI yönlendirme, backend | Z | Z | Z | |
| `F5/mimari.md` | App Intent / AppFunction / MCP adaptörü | O | O | Z | |
| `F5/event-semasi.md` | 5 çekirdek event | Z | | | v1 §12.1 |
| `F5/event-semasi.md` | `activated`, `pql`, `workspace_invite`, `seat_added`, `credit_consumed` | | Z | | |
| `F5/event-semasi.md` | `connection_added`, `tool_call`, `tool_error` | | | Z | |
| `F5/guvenlik-raporu-{date}.md` | Secret, bağımlılık, RLS/kural taraması | Z | Z | Z | |
| `F5/guvenlik-raporu-{date}.md` | MASVS/MASTG profili | K | K | | K: mobil yüzey |
| `F5/guvenlik-raporu-{date}.md` | LLM uygulama güvenliği (prompt injection, veri sızdırma) | K | K | Z | K: AI özelliği varsa |
| `F6/aso-paketi.md` | Metadata limit kontrolü, keyword haritası, ek locale, CPP/CSL | K | K | | K: `surfaces` mobil |
| `F6/listeleme-paketi.md` | Dizin başına checklist, örnek prompt, ekran görüntüsü | | K | Z | B: entegrasyon varsa |
| `F6/uyum-checklist.md` | Her satır yeşil/kırmızı + kanıt linki | Z | Z | Z | Satır seti `markets` ve dala göre (Bölüm 18) |
| `F6/uyum-checklist.md` | DPA, EU Data Act switching | | K | O | K: AB müşterisi |
| `F6/yerellestirme.md` | S9 locale haritası, yasal metinler yerel dilde | Z | Z | Z | Tek pazar tek dil ise tek satır |
| `F6/kreatif-bankasi.md` | 50 hook bankası, sabit CTA | Z | O | O | |
| `F7/lansman-raporu-{date}.md` | 1.000 indirme, RPD, 1 tutan içerik | Z | | | |
| `F7/lansman-raporu-{date}.md` | İlk ödeyen tasarım ortakları, aktivasyon | | Z | | |
| `F7/lansman-raporu-{date}.md` | Dizin başvurusu, haftalık aktif bağlantı | | | Z | |
| `F8/kanal-plani.md` | Meta merdiveni, CPI hedefi, tahmini LTV yöntemi, referral | Z | | | |
| `F8/kanal-plani.md` | LinkedIn TLA, yüksek niyetli arama, marketplace | | Z | | |
| `F8/kanal-plani.md` | Geliştirici içeriği, entegrasyon ortaklığı | | | Z | |
| `F8/satis-hatti.md` | PQL → AE, demo, POC, güvenlik anketi kütüphanesi, SOC 2 kararı | | K | | K: `motion` plg+sales ya da sales-led |
| `F8/destek-cs.md` | Yardım merkezi, yanıt SLA'sı, destek etiketleri | Z | Z | Z | |
| `F8/destek-cs.md` | Sağlık skoru, QBR, expansion playbook | | Z | | |
| `F9/pazartesi-{date}.md` | v1 §12.2 8 metrik | Z | | | |
| `F9/pazartesi-{date}.md` | visitor→signup, aktivasyon, PQL, 6 ay free-to-paid, NRR, GRR, CAC payback, burn multiple | | Z | | |
| `F9/pazartesi-{date}.md` | Kurulum, aktif bağlantı, kullanıcı başı çağrı, hata oranı, harici checkout | | | Z | |
| `F9/pazartesi-{date}.md` | Marka satırları (GSC branded, aylık AI share of voice) | O | O | O | |
| `F9/portfoy-karari-{date}.md` | Ölçek / bakım / pivot / öldür, K8 aylık skor serisi | Z | Z | Z | |

**Mod B kuralı:** Yeniden giriş kuralıyla atlanan fazların artefaktları boş bırakılmaz; dosya "mevcut durum belgelendi" işaretiyle ve mevcut değerlerle doldurulur, ilgili kapı ölçütleri `NOT_ASSESSED` kalır ve F9 döngüsünde tamamlanır (bkz. Bölüm 7.8). Ek H ön koşulu olan alanlar (ör. K5.event için `F5/event-semasi.md`) yeniden giriş fazının kapısından önce Z sayılır.

