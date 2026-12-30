## 5. F0 Giriş ve sınıflandırma

F0 her işin ilk fazıdır: yeni app ya da tool (Mod A) ve yayındaki ürün (Mod B) aynı kapıdan girer. Faz üç iş yapar: kapsam dışı işi veriye dokunmadan ayırır (yalıtılmış kapsam, mobil oyun), ürünü Bölüm 3 karar ağacıyla sınıflandırır ve artefakt kökü altında app'in proje iskeletini kurar. Çıktı `{artifact_root}/<slug>/state.json`, `{artifact_root}/<slug>/F0/00-sinif.md` ve K0 kapı paketidir. Otomasyon v2.0'da yalnız `guided`: agent fazı hazırlar ve yürütür, K0'da insan onaylar; G kapıları ayrıca geçerlidir. Kaynak: gd §1.4, §2 madde 4; env §2.2; doğrulama kuralı (G0 ilkesi).

### 5.1 Intake

**Ortak kurallar.**

Intake sırası sabittir ve ilk iki adım hiçbir dosyaya, repoya, hesaba ya da veri kaynağına dokunmadan tamamlanır (RT 6). Soru metinleri ve seçenekleri Bölüm 3.1 soru tablosundadır; burada F0'daki yürütme kuralı yazılır.

| Sıra | Adım | Veri okunur mu | Çıktı | Durdurma koşulu |
|---|---|---|---|---|
| 1 | Deterministik yalıtılmış kapsam reddi: verilen yol yalıtılmış kapsam dizini altında ya da ürün/klasör adı "<yalitilmis-kapsam>" içeriyor | Hayır (yalnız kullanıcının yazdığı yol ve ad dizesi karşılaştırılır) | Yok | Eşleşme → ÇIKIŞ, soru sorulmaz |
| 2 | S1b yalıtılmış kapsam işi mi (kapalı soru) | Hayır | Yok | evet → ÇIKIŞ: "yalıtılmış kapsam işi yalıtılmış kapsam dizininde açılan ayrı oturumda yapılır." |
| 3 | S1 mobil oyun mu | Hayır | Yok | evet → ÇIKIŞ: oyun işi z2o-game-3d plugin'ine yönlendirilir (`/z2o-commands:toggle on z2o-game-3d`) |
| 4 | Klasör açılışı: `{artifact_root}/<slug>/` ve boş `state.json` (yalnız yeni dosya) | Hayır | İskelet çekirdeği (5.3) | `<slug>` mevcutsa yeni klasör açılmaz; mevcut `state.json` okunur ve "kaldığı yerden devam" sorulur |
| 5 | S0 mod sorusu | Hayır (kullanıcı beyanı) | `mode` | |
| 6 | Ürün kısa tanımı: tek paragraf (ne, kim için, hangi an) | Hayır | `F0/00-sinif.md` "Tanım" bölümü | Paragraf yazılamıyorsa K0 `netleştir` |
| 7 | S10 marka sahibi şirket | Hayır | `brand.entity` ve kural paketi yolu | |
| 8 | (yalnız Mod B) G0 hedef kanıtı ve `data_mode` | Salt-okuma | `F0/00-sinif.md` "G0 kanıtı" bölümü | Kanıt yoksa K0 `netleştir` (TK-Y8) |
| 9 | S4 → S2 → S3 → S5-S9 ve TK | Hayır | `product.*`, `markets`, `locales` (5.2) | Yasak kombinasyon → K0 `netleştir` |

Kurallar:
- Sorular kapalı uçludur; agent seçenek sunar, kullanıcı seçer; agent cevabı çıkarımla doldurmaz (gd §1.5 "seçenek sun, onaysız yazma" protokolü). Tek istisna 1. adımdaki dize eşleşmesidir.
- Çıkışta hiçbir artefakt yazılmaz, `state.json` açılmaz; çıkış nedeni yalnız sohbete yazılır.
- Her cevap anında `state.json`'a, gerekçesi `F0/00-sinif.md`'ye yazılır (Bölüm 3.1 kuralıyla aynı). `gates.K0` alanı K0 onayına kadar boş kalır.
- Ürün kısa tanımı bir brief değildir; F1-A'daki problem brifinin (6.1) girdisidir. `slot:intake_brief` çıktısı bağlandığı yeteneğin kendi yerinde kalır; `00-sinif.md`'ye yalnız özet paragraf kopyalanır.

`brand.entity` kural paketi (ayrıntı Bölüm 21.6; kaynak env §2.2, RT 14):

`brand.entity` değeri profil `brands[]` listesindeki bir marka ya da `new` değeridir; her marka kaydı kendi ses kartını ve kural paketini taşır. Kural paketi türleri:

| `brand.entity` türü | Ses kaynağı | Rakam kaynağı | Ek kural |
|---|---|---|---|
| Profildeki marka (`brands[]`) | Markanın ses kartı (`slot:brand_voice_card`); `slot:brand_voice_check` eşik 8 | Ürünün kaynak artefaktı | Çekirdek ses üstüne ürün ve kitle katmanı |
| Karar kaydı tutan marka | Aynı ses kartları | Yalnız markanın karar kaydı dosyası, kanıt merdiveni D0-S | Kamu metninde quarantine rakamı yok |
| Ayrı kural paketli şirket | Diğer markaların ses kartları kullanılmaz | Şirketin kendi kaynağı | Bölme kuralları ayrı dosyada; diğer markalarla ilişkilendirilmez |
| `new` | `slot:brand_voice_card` ile ses kartı taslağı; insan onayı F3'te (K3) | Ürünün kendi kaynağı | `brand.voice_card_approved: false` F3'e kadar |

**Dal C, Dal B, Dal T: ortak kurallar yeterli.** Intake sırasında dal henüz belirlenmemiştir; dal farkları 5.2'de başlar.

**Mod B notu.** G0 sırası yalıtılmış kapsam ve oyun çıkışından sonradır (RT 6). Kanıt üç hedefi kapsar ve her biri salt-okuma sorguyla, çıkarımsız yazılır:

| Hedef | Salt-okuma sorgu | Kanıt satırı (`00-sinif.md` "G0 kanıtı") | Agent'ın yapamadığı |
|---|---|---|---|
| App (iOS) | `https://itunes.apple.com/lookup?id=<app id>` anonim GET | `trackName`, `bundleId`, `sellerName`, sorgu tarihi | ASC'ye giriş; mağaza API anahtarları agent tarafından okunmaz |
| App (Android) | `https://play.google.com/store/apps/details?id=<package>` anonim GET | Sayfa başlığı, geliştirici adı, HTTP durumu | Play Console'a giriş |
| Mağaza hesabı | Yok (agent erişimi yok) | İnsan beyanı: ASC team adı, Play geliştirici hesabı adı; ekran görüntüsü yolu | Hesap verisi okuma |
| Repo | `git -C <yol> rev-parse --show-toplevel`, `git remote -v`, son commit kimliği | Üç komut çıktısı | Yazma, branch açma |

Bölüm 3.1'deki S0 seçeneği "erişim var" v2.0'da "insan mağaza ve gelir export'unu alabiliyor" anlamına gelir; agent'ın doğrudan erişimi şart değildir (karar 11, `data_mode: manuel`). G0 bir alt workflow sınırıdır: kanıt yazıldıktan sonra hazırlık durur, onaylayan hedefi onaylar, sonra sınıflandırma ve kapı paketi devam eder (5.4 kartı).

### 5.2 Sınıflandırma

**Ortak kurallar.**

Sınıflandırma Bölüm 3.1 karar ağacının (S4 → S2 → S3 → S5 → S6 → S7 → S8 → S9) ve 3.6 tutarlılık kontrolünün (TK) F0'daki uygulamasıdır; soru, seçenek ve yasak kombinasyon tabloları orada tutulur, burada tekrarlanmaz. F0'ya özgü yürütme kuralları:

| Kural | Uygulama |
|---|---|
| Kademe | Soruları sunma ve öneri `director`; TK tablosunu uygulama `specialist` (Bölüm 4.2) |
| TK zamanı | Son soru (S9) cevaplandıktan sonra, K0 paketinden önce; girdi yalnız `state.json` alanları |
| TK aracı | `tk_check` script'i envanterde yok (durum: yok, skillset adayı); gelene kadar `specialist` 3.6 tablosunu satır satır uygular ve sonucu `00-sinif.md` "TK" bölümüne yazar |
| Yasak satır | K0 sonucu `netleştir`; ilgili soru yeniden sorulur; agent cevabı kendisi düzeltmez |
| Uyarı satırı | K0 paketine gerekçe sorusuyla girer; ölçüt değerlendirmesi `CONCERNS`; karar insanda |
| Tip değişikliği | K0 sonrası `product.type` ya da `payer` değişirse F0 yeniden koşar; `criteria[]` yeniden türetilir (`criteria_source.sha256`) |
| `00-sinif.md` bölümleri | Tanım, cevaplar tablosu (soru, cevap, alan, gerekçe), TK sonucu, açılacak kulvarlar (`start_after`), G0 kanıtı (Mod B), bütçe kova tavanları (5.3) |

**Dal C.** S6'da 0-1 "evet" varsayılanı `surfaces: [ios]`, Android ikinci aşama (v1 §8.6 "iOS öder"). S7 mobil ve dijital içerikte `iap-sub` (+ `hybrid-credit`). Ürün AI özellikliyse ve aylık fiyat 50 USD altındaysa TK-U3 uyarısı K0 paketine girer: ChartMogul verisinde aylık 50 USD altı AI-native ürünlerde medyan GRR %23, NRR %32 (doğrulandı, kova başına yaklaşık 50 şirket, yön verisi; [ChartMogul AI churn wave](https://chartmogul.com/reports/saas-retention-the-ai-churn-wave/)). Uyarının karşılığı F2'de yıllık plan, ekip katmanı ya da upmarket değerlendirmesidir. Kalibrasyon örneği acme-sleep (C, `ios`, `iap-sub`, `habit`) Bölüm 3.6 tablosundadır.

**Dal B.** S5 bandı aday GTM hareketini verir; eşikler sezgiseldir (sentez: Janz çerçevesi, [özet](https://bmannconsulting.com/build-100m-business/), [Growth Unhinged](https://www.growthunhinged.com/p/startups-become-what-they-hunt)) ve K2'de kesinleşir. Harekete göre medyan GRR CY2025'te sales-led %88, hybrid %80, PLG %79 (doğrulandı, GRR n=226; [Aleph x Benchmarkit](https://www.getaleph.com/answers/gross-revenue-retention-saas-2026)); F0'da bu yalnız bilgi satırıdır. F0 sonunda `00-sinif.md` "Açılacak kulvarlar" bölümüne B'ye özgü omurga dışı işler yazılır (değerler katalogdan okunur, `state.json`'a yazılmaz):

| İş | Koşul | `start_after` |
|---|---|---|
| Tasarım ortağı ve outbound | Her B | F1 (K1A `geç`) |
| Satış hattı, güvenlik anketi kütüphanesi | `motion` plg+sales ya da sales-led | F2 |
| SOC 2 Type I kararı | Her B | F2 |
| Paid edinim | Her B | F6 |

Mobil yüzey yalnız `surface_rationale` doluysa; organizasyona satışta mobil app App Store 3.1.3(c) ile IAP'siz erişim istemcisidir (doğrulandı; [App Store Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)).

**Dal T.** S3'te yalnız `payer` yazılır; `payer: self` olan T, H değildir: self-serve usage hunisi uygulanır, C paywall kuralları uygulanmaz. Varsayılan yüzey `[tool]` (host listesi `tool_hosts`) + doküman ve ödeme için `web`. ChatGPT dizininde dijital ürün, abonelik ve upgrade tanıtımı yasaktır (doğrulandı; [OpenAI submission guidelines](https://developers.openai.com/apps-sdk/app-submission-guidelines)); Claude dizininde satış mekanizması yoktur, gelir dizin dışındadır (doğrulanmadı, araştırma güveni orta; [Partnership FAQ](https://claude.com/docs/connectors/building/partnership-faq)). Bu yüzden S7'de gelir yolu `usage` ya da `seat+usage`, ödeme web'dedir. Omurga dışı işler: dizin ve marketplace başvuruları `start_after: F5 başı`, paid edinim `start_after: F6`, Hafta 0 hesap doğrulamaları F1 yürütmesinde (6.5).

**Mod B notu.** Sınıflandırma ürünün bugünkü halini yazar. Hedeflenen değişiklik (ör. C'den H'ye geçiş, yeni yüzey) F0'da yazılmaz; F1-B karar matrisinde (7.7) ve F2'de ele alınır, kabul edilirse F0 yeniden koşar. `data_mode` boşsa ya da G0 kanıtı yoksa TK-Y8 yasak satırı K0'ı `netleştir` yapar.

### 5.3 Proje iskeleti

**Ortak kurallar.**

Artefakt kökü `{artifact_root}/<slug>/`'dir (profil `appbuilder.artifact_root`). Sistem dosyaları (playbook ve operasyon spesifikasyonu) plugin içindedir: playbook `{plugin_root}/docs/playbook/`, şablon `{plugin_root}/project-template/.appbuilder/`. App klasörüne kopyalanan `.appbuilder/...` yolları app köküne göredir; `slot:intake_brief`, `slot:report_writing` ve G1 onay paketleri aynı app klasörüne bağlanır.

```
{artifact_root}/<slug>/
  state.json              # tek doğruluk kaynağı (Ek B)
  progress.md             # oturum sonu ilerleme notu ve devir notu
  F0/00-sinif.md          # tanım, cevaplar, TK, kulvarlar, G0 kanıtı, bütçe tavanları
  F1/ ... F9/             # faz artefaktları; Mod B export'ları F1/raw/
  gates/K0-{date}.md      # kapı paketi ve kararı (ölçüt hash'i ile)
  experiments.json        # deney backlog'u (F9'da dolar)
  reports/                # haftalık ve aylık raporlar
```

| Kural | Ayrıntı | Kaynak |
|---|---|---|
| Slug | Küçük harf, rakam ve tire; app'in kalıcı anahtarı. Marka adı değişse de değişmez (bundle ID ve package name kuralıyla aynı mantık, bkz. 9.2) | RT 3, brd §2 |
| Yazma biçimi | Kuru çalıştırma (oluşacak dosya listesi) → K0 paketinde liste → yalnız yeni dosya yazılır, mevcut dosyanın üzerine yazılmaz. Geri alma: `trash {artifact_root}/<slug>` | gd §1.4 |
| `state.json` | Ek B şeması; F0'da `mode`, `data_mode`, `product.*`, `markets`, `locales`, `brand`, `rigor`, `automation`, `budget` dolar | Karar 6 |
| Kabul ölçütleri | `criteria[]` yalnız `derive_criteria.py` ile `.appbuilder/gates/K0.md`'den türetilir; `criteria_source.sha256` yazılır. Agent öğe ekleyemez, silemez, `text` değiştiremez; yalnız `passes` ve `evidence` yazar. Script envanterde yok (durum: yok, skillset adayı); gelene kadar ölçüt listesi `gates/K0.md`'den birebir kopyalanır ve hash elle (`shasum -a 256`) alınır | Karar 6, RT 11, [Anthropic harness](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) (doğrulandı) |
| Kapı kararı | `gates.K0` alanını yalnız onaylayanın onayı yazar; agent yalnız paketi hazırlar | Karar 4 |
| `progress.md` | Her oturum sonunda tek paragraf; oturum devri `state.json` devir kaydına | Karar 10 |
| Otomasyon | `automation: guided` sabit (v2.0) | Karar 7 |

Rigor tek düğmedir; varsayılan `minimal` (gd §1.6). F0 rigor'dan etkilenmez; F1 ve sonrası için açılım:

| Rigor | Faz adım seti | Belge yoğunluğu | Ayrı bağlam incelemesi (appb-gate-reviewer) | Paralel fan-out |
|---|---|---|---|---|
| `minimal` | Kapı ölçütünü besleyen asgari adımlar (kartlardaki `rigor.minimal`) | Kısa, şablon alanları | Yalnız anlamsal kapı ölçütlerinde | Yok |
| `standard` | + planlama ve doğrulama adımları | Dengeli | Anlamsal ölçütler + her kapı paketi | Geniş ve bağımsız işte (rakip, keşif) |
| `full` | Tüm adımlar | Ayrıntılı | Her artefakt | Geniş ve bağımsız işte |

Bütçe kovaları (karar 12; kesinleşmiş karar): playbook kural ve kovaları tanımlar, tavan rakamlarını F0'da onaylayan app başına girer ve `state.json` `budget` bloğuna yazılır.

| Kova | Kapsam | Tavan nerede | `budget.py` ilişkisi | Onay biçimi |
|---|---|---|---|---|
| `tooling` | API ve kredi: video ve görsel üretimi (`slot:video_production`, `slot:image_generation`), SEO verisi (`slot:seo_geo`), LLM API'leri, trafik verisi kredisi, domain | Global aylık tavanın (profil `budget.cap_usd`) içinde; app payı `budget.tooling.monthly_usd` | `budget.py` yalnız bu kovayı global aylık tavana sayar; %80 `UYARI (bütçe)`, %100 yeni ücretli çağrı durur | Ücretli çağrıdan önce `budget.py` |
| `legal_registration` | Tek seferlik: trademark, geliştirici hesapları, tescil | `budget.legal_registration.one_time_usd` | Tavana sayılmaz; `budget.events[]`'e kaydedilir | Onay paketi (ne, nereye, tutar, geri alma) |
| `ad_spend` | Reklam harcaması | `budget.ad_spend.monthly_cap_usd` ve `weekly_limit_usd` | Tavana sayılmaz; `budget.events[]`'e kaydedilir | `always_ask`, her harcama artışı ayrı onay |

Global harcama defterine (`budget.py`) `legal_registration` ve `ad_spend` kategorisi eklemek kalıcı yapılandırma değişikliğidir; kurulumda onay paketiyle yapılır (G4). O zamana kadar bu iki kova yalnız `state.json` `budget.events[]`'de izlenir. Tavanı girilmemiş kova "harcama yok" sayılır: o kovadan ilk harcama isteği K0'ın yeniden açılmasını gerektirmez, ama tavan girilmeden harcama yapılmaz.

**Dal C.** Tipik kova kalemleri: `legal_registration` Apple Developer Program ve Google Play geliştirici kaydı (v1'deki 99 USD/yıl ve 25 USD tutarları resmi sayfadan bu oturumda okunmadı, doğrulanmadı; tutar F5'te resmi sayfadan yazılır), `ad_spend` F8 reklam testleri (v1 §13.4). `surfaces` mobil içeriyorsa F6 ASO adımları `slot:aso_metadata` ve `slot:aso_audit` bağlarıyla koşar.

**Dal B.** `legal_registration` SOC 2 ve sözleşme şablonları için ayrı satır açılabilir (karar F2'de, kulvar `start_after: F2`). `tooling` kalemi çoğunlukla SEO verisi (`slot:seo_geo`) ve rakip verisi; ücretli veri `budget.py` sonrası.

**Dal T.** Dizin listelemeleri ücretsizdir (Claude "not pay-to-play"; doğrulanmadı, araştırma güveni orta; [Partnership FAQ](https://claude.com/docs/connectors/building/partnership-faq)); Chrome Web Store kayıt ücreti tutarı doğrulanmadı ve F5'te resmi sayfadan okunur. `ad_spend` çoğunlukla sıfırdır; geliştirici içerik sponsorluğu F6 sonrası.

**Mod B notu.** Veri modu (`data_mode`) F0'da seçilir ve `state.json`'a yazılır:

| `data_mode` | Ne olur | Kapı | v2.0 durumu |
|---|---|---|---|
| `manuel` (varsayılan) | İnsan ASC, Play Console ve RevenueCat export'larını `F1/raw/` altına koyar; agent yalnız dosya okur (dosya şablonları 7.1) | Yok (insan adımı) | Çalışır |
| `baglanti` | Salt-okuma bağlantı ayrı alt workflow F1B-connect ile kurulur | G0 + G4, alt workflow sınırında | Mimari olarak tanımlı (Bölüm 17); birincil yetenek `app-data-connect` envanterde yok (durum: yok, skillset adayı), kurulum gerçek kurguda. Seçilirse F1-B manuel yolla başlar |

Mağaza API anahtarları agent tarafından okunmaz. API ile toplama v2.0'da Pazartesi elle tetiklenen workflow'dur; zamanlanmış otomasyon işi sonraki sürüm adayıdır (G4).

### 5.4 Operasyon kartı

<!-- appbuilder:katalog-alintisi faz=F0 kaynak=.appbuilder/workflow-catalog.json sha256=0b5335bf9bfa -->

Bu kart `.appbuilder/workflow-catalog.yaml` kataloğundan üretilmiş alıntıdır; bağlayıcı metin katalog ve kapı dosyasıdır. Adım listesi çalışma anında `python3 "{plugin_root}/scripts/catalog.py" steps --faz F0 --json` ile alınır.

| Alan | Değer |
|---|---|
| Faz | F0, Giriş ve sınıflandırma |
| Olgunluk | `dogrulanmis` |
| Director | `appb-product-director` |
| Mod | A, B |
| Amaç | Kapsam dışı işi veriye dokunmadan ayırmak; ürünü sınıflandırmak; app iskeletini ve state.json'u kurmak; K0 kapı paketini hazırlamak |
| Ön koşul | yok |
| Kapı | [K0](../../project-template/.appbuilder/gates/K0.md) |

| Alt workflow | Tür | Giriş kapısı | Adım | İş | Slot | Çıktı |
|---|---|---|---|---|---|---|
| F0-cikis | hazirlik |  | F0.1 | Deterministik yalıtılmış kapsam reddi (yol/ad dizesi), S1b ve S1 çıkış soruları | `scope_exit` |  |
| F0-intake | hazirlik |  | F0.2 | Klasör açılışı (yalnız yeni dosya), S0 mod, ürün kısa tanımı, S10 brand.entity ve kural paketi | `intake_brief` | F0/urun-kisa-tanim.md |
| F0-intake | hazirlik |  | F0.3 | data_mode seçimi (yalnız Mod B; varsayılan manuel) | `state_update` |  |
| F0-hedef | hazirlik |  | F0.4 | G0 hedef kanıtı: iTunes lookup, anonim Play listing GET, git rev-parse / remote / son commit; mağaza hesabı insan beyanı | `target_proof` | F0/g0-hedef-kaniti.md |
| F0-siniflandirma | hazirlik | G0 (mode = B) | F0.5 | Sınıflandırma S4, S2, S3, S5-S9 (Bölüm 3.1); öneri sunar, kullanıcı seçer | `classification` | F0/00-sinif.md |
| F0-siniflandirma | hazirlik | G0 (mode = B) | F0.6 | TK tutarlılık kontrolü (Bölüm 3.6) ve 00-sinif.md TK bölümü | `consistency_check` |  |
| F0-kapi | kapi |  | F0.7 | K0 kapı paketi: kuru çalıştırma dosya listesi, ölçüt türetme ve hash, bütçe kova tavanları (onaylayan girer), TK uyarı gerekçeleri | `gate_package` | gates/K0-{date}.md |
| F0-iskelet | yurutme | K0 | F0.8 | Yürütme: gates.K0 kararını ve tarihini state.json'a yaz (yalnız onaylı), faz klasörlerini aç, progress.md ilk paragraf | `state_update` |  |
| F0-iskelet | yurutme | K0 | F0.9 | Sonraki faza yönlendirme: mode A → F1-A (Bölüm 6), mode B → F1-B (Bölüm 7) | `state_update` |  |

<!-- /appbuilder:katalog-alintisi -->

Kart notu: `yetenek: elle` adımında skill çağrılmaz, `director` ya da `specialist` playbook kuralını uygular. Envanterde (00-envanter.md) bu işi yapan yetenek olmadığı için `durum: yok` yazılır ve adım `skillset_adayi` satırıyla işaretlenir. Validator'ın "birincil yetenek `durum: yok` olamaz" kuralı adlandırılmış yetenekler içindir; `elle` bir yetenek adı değil, "agent playbook tablosunu elle uygular" işaretidir.
