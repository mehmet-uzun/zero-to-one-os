## Ek A. `workflow-catalog.yaml` şeması ve validator kuralları

Bu ek, Operasyon katmanının makine okunur kataloğunu tanımlar: hangi fazın hangi alt workflow'larla, hangi adımlarla, hangi yetenek ve alanda, hangi kapıdan geçerek yürüdüğü. Strateji gerekçesi Bölüm 4'te (özellikle 4.1, 4.4, 4.5), faz içerikleri Bölüm 5-15'in operasyon kartlarındadır. Katalog bu kartların normalize edilmiş birleşimidir; kart ile katalog arasında alan adı farkı varsa katalog, içerik farkı varsa kart bağlayıcıdır (farklar A.13'te).

**Plugin notu.** Bu ek playbook v2'nin tasarım şemasını (`schema_version: "2.0"`) ve gerekçesini anlatır. Plugin'in kanonik kataloğu `.appbuilder/workflow-catalog.yaml` şema `3.0`'dır, JSON ikiziyle birlikte gelir ve `catalog.py validate` (C01-C21) ile denetlenir; faz kartları playbook'ta katalogdan üretilmiş alıntıdır, bağlayıcı metin katalog ve kapı dosyasıdır. Şema farkları A.14'tedir: yetenek satırı yerine `slot` ve `destek_slotlar`, `alan` ve `durum` yok, yan etki bayrağı yerine `insan_kapisi`, ön koşul kapısı `giris_kapisi`'nda, ölçütler yalnız `gates/<K>.yaml`'da, her fazda `olgunluk` ve `director`.

### A.1 Dosyalar ve yer

Operasyon dosyalarının kökü `.appbuilder/`'tur. Playbook metni bu klasörü app-builder köküne göre `.appbuilder/` önekiyle anar (eski taslaklardaki `playbook-ops/` öneki aynı klasördür). App verisi burada tutulmaz; app başına artefaktlar app klasörü `{artifact_root}/<slug>/` altındadır (Bölüm 0.1, 4.3). Plugin'de `.appbuilder/` init ile app klasörüne kopyalanır; script'ler JSON ikizlerini okur.

| Dosya (v2 tasarımı) | Ne | Plugin karşılığı | Ek |
|---|---|---|---|
| `workflow-catalog.yaml` | F0-F9 fazları, alt workflow'lar, adımlar, dal yolları, kulvarlar, kapılar | `.appbuilder/workflow-catalog.yaml` + `.json` ikizi, şema 3.0; 11 faz, 56 alt workflow, 153 adım | A |
| `state.schema.json` | `state.json` için JSON Schema (draft 2020-12) | `.appbuilder/state.schema.json` (şema 3.0) | B |
| `state.example.json` | Hayali `ornek-app` (C, Mod A, F2'de) | İlk `state.json`'u init yazar; testler kurgusal fixture kullanır | B |
| `validate_catalog.py` | A.11 kurallarının uygulaması | `scripts/catalog.py validate` (C01-C21) | A |
| `derive_criteria.py` | Kapı dosyası → `state.criteria[]` + sha256 | `scripts/gate.py derive` | B, C |
| `gates/K0.md` ... `K9P.md` | Kapı tanımları, ölçütlerin kanonik metni | `.appbuilder/gates/K*.yaml` kanonik, `.json` ikizi ve `.md` görünümü üretilir (12 kapı) | C |
| `views/<C,B,T>/*.md` | `paths.<dal>` ile süzülmüş tek dal görünümü (Bölüm 0.7) | Üretilmez; faz yöntemi agent'a playbook dosyasını ve dal alt başlığını verir, adım listesi `catalog.py steps --faz F --dal X --rigor R --json` | A |
| `tiers.md` | Ek E'nin agent'ın okuduğu kısa hali | Agent tanımları ve `docs/agent-roster.md` | E |
| `metrics.yaml` | Metrik sözlüğü | `.appbuilder/metrics.yaml` + `.json` ikizi (Ek D) | D |
| `templates/*.md` | Artefakt şablonları | `project-template/templates/`; init app klasörüne kopyalar | Bölüm 20 |
| (yok) | Slot tanımları | `.appbuilder/tool-map.yaml` + `.json` ikizi (Bölüm 21.1) | 21 |

### A.2 Üst düzey yapı

| Anahtar | Tip | Zorunlu | İçerik |
|---|---|---|---|
| `schema_version` | string | evet | `"2.0"`; şema değişikliğinde artar |
| `katalog` | nesne | evet | Ad, tarih, kaynak, `ops_kok`, `artefakt_kok`, `.appbuilder/` kök notu |
| `enum` | nesne | evet | Tüm kapalı değer listeleri (A.3-A.7 tablolarındaki değerlerin tek kaynağı) |
| `defaults` | nesne | evet | `rigor: minimal`, `automation: guided`, `data_mode: manuel`, `always_ask` kategorileri, `start_after` dilbilgisi |
| `validator` | liste | evet | V01-V20 kural metinleri (A.11); script bu listeyi okur |
| `kulvarlar` | liste | evet | Omurga dışı işlerin dal başına `start_after` değeri (A.9) |
| `skillset_adaylari` | liste | evet | Katalogda `durum: yok` geçen her yetenek ve kullanıldığı adımlar (v2; plugin'de bileşenlere dönüştü, Bölüm 21.8) |
| `fazlar` | liste | evet | 11 faz nesnesi, `enum.faz` sırasıyla (A.3) |

Kapalı değer listeleri:

| `enum` alanı | Değerler |
|---|---|
| `faz` | `F0`, `F1-A`, `F1-B`, `F2`, `F3`, `F4`, `F5`, `F6`, `F7`, `F8`, `F9` |
| `kapi` | `K0`, `K1A`, `K1B`, `K2`, `K3`, `K4`, `K5`, `K6`, `K7`, `K8`, `K9`, `K9P` |
| `faz_kapi` | Her faz için kapı listesi; F9 iki kapı taşır (`K9` haftalık, `K9P` aylık) |
| `sinir_kapisi` | Kapı kimlikleri + `G0`-`G4` + `OP` (onay paketi: ödeme ya da tescil, `legal_registration`) + `AA` (always_ask: reklam harcaması, fiyat değişikliği) |
| `alt_workflow_tur` | `hazirlik`, `kapi`, `yurutme` |
| `alan` | v2'de kullanıcının çalışma alanı adları ve `kod_reposu`; yetenek satırında ek olarak `her_yer`. Plugin'de yok: çalışma yeri slot çözümlemesinin işidir (Bölüm 21.1) |
| `durum` | `dogrulandi`, `alan_bazli`, `yok` (v2; plugin'de yok, erişim `toolmap.py resolve` ile çalışma anında belirlenir) |
| `model_kademesi` | `director`, `lead`, `specialist` (Ek E) |
| `olcut_tip` | `deterministik`, `ayri_baglam` |
| `olcut_grup` | `ortak`, `C`, `B`, `T`, `mod_B`, `kosullu` |
| `kapi_sonuc` / `olcut_degerlendirme` | `gec`, `netlestir`, `durdur` / `PASS`, `CONCERNS`, `NOT_ASSESSED`, `FAIL` |
| `kova` | `tooling`, `legal_registration`, `ad_spend` |

### A.3 Faz nesnesi

| Alan | Tip | Zorunlu | Açıklama |
|---|---|---|---|
| `faz`, `ad`, `playbook_bolum` | string, string, sayı | evet | Kimlik `enum.faz`; bölüm numarası 5-15 |
| `mod` | liste | evet | `["A"]` (F1-A), `["B"]` (F1-B), diğerleri `["A","B"]` |
| `amac` | string | evet | Fazın tek cümlelik çıktısı |
| `on_kosul` | nesne ya da null | evet | Önceki kapı ve sonucu; Mod B'de `reentry_phase` koşulu |
| `start_after` | `{C, B, T}` | evet | Dal başına omurga başlangıcı (A.9 dilbilgisi) |
| `kulvarlar` | liste | hayır | Bu fazda tanımlı, omurgadan önce açılabilen işler (A.9) |
| `girdi` | liste ya da `{ortak, A, B, ...}` | evet | `{artifact_root}/<slug>/...` yolları; sonraki faz yalnız onaylı artefaktı okur |
| `paths` | `{C, B, T}` | evet | Dal başına adım kimlikleri, yürütme sırasıyla (A.8) |
| `rigor` | `{minimal, standard, full}` | evet | Adım listeleri (A.10) |
| `alt_workflowlar` | liste | evet | Yürütme sırasıyla alt workflow nesneleri (A.4) |
| `cikti_artefakti` | liste | evet | `{yol, sablon, dal?, kosul?}` |
| `kapi` | nesne (F9'da liste) | evet | A.7 |
| `insan_kapisi` | liste | evet | Fazda geçen G kapıları ve K onayı, hangi sınırda |
| `butce_kovasi` | `{tooling, legal_registration, ad_spend}` | evet | Kova başına fazdaki harcama türü ya da null |
| `veri_kaynagi` | `{ortak, C, B, T, mod_B}` | evet | Okunan kaynaklar; salt-okuma ya da export |
| `durum_guncelleme` | liste | evet | Faz sonunda `state.json`'da değişen alanlar |
| `skillset_adaylari` | liste | hayır | Fazdaki `durum: yok` yetenekler (v2) |
| `portfoy_dallari` | nesne | yalnız F9 | K9P kararının dalları: `olcek`, `kurtar`, `bakim`, `pivot`, `oldur` |

### A.4 Alt workflow nesnesi ve kapı sınırı

Bir saved workflow run'ı ortasında kullanıcı girdisi almaz; aşamalar arası onay için her aşama ayrı workflow olmalıdır ([Claude Code workflows](https://code.claude.com/docs/en/workflows); doğrulandı). Bu yüzden her faz, aralarında insan kararı olan alt workflow'lara bölünür ve kapı yalnız iki alt workflow arasında durur (Bölüm 4.4, RT 2).

| Alan | Tip | Zorunlu | Açıklama |
|---|---|---|---|
| `id` | string | evet | Katalogda benzersiz, `F<n>-<ad>` biçiminde |
| `tur` | enum | evet | `hazirlik` (yan etkisiz üretim ve analiz), `kapi` (kapı paketi; yazar ve durur), `yurutme` (onaydan sonra; yan etkili adım burada) |
| `sinir_kapisi` | liste | evet | Bu alt workflow başlamadan önce onaylı olması gereken kapılar (K, G, `OP`, `AA`); boş liste = önceki alt workflow bitince başlar |
| `sinir_kosulu` | string | hayır | Sınırın moda bağlı olduğu durum (ör. F0'da G0 yalnız Mod B) |
| `uretir` | kapı kimliği | `kapi` turunda evet | Paketi hazırlanan kapı (`K0` ... `K9P`) |
| `mod`, `dal`, `kosul` | string, liste, string | hayır | Alt workflow'u moda, dala ya da `state` koşuluna bağlar (ör. `state.data_mode == baglanti`) |
| `tekrar` | string | hayır | Döngüsel alt workflow'un ritmi (F8 haftalık, F9 haftalık ve aylık) |
| `adimlar` | liste | evet | Gömülü adım nesneleri (A.5), yürütme sırasıyla |

Akış kuralları:

| Kural | Uygulama |
|---|---|
| Kapı adımın içinde olmaz | Adım nesnesinde `insan_kapisi` ya da `sinir_kapisi` anahtarı yasaktır (V05); katalogdaki adım içi kapı sayısı 0 (A.12) |
| Yan etkili adım sınırdan hemen sonra gelir | `yan_etki: true` adımlar yalnız `yurutme` turunda, alt workflow'un başında ardışık durur ve o alt workflow'un `sinir_kapisi`'si boş olamaz (V09) |
| `kapi` turu yazar ve durur | Kapı paketi `{artifact_root}/<slug>/gates/<K>-{date}.md`'ye yazılır; sonraki alt workflow ancak insan kararı `state.gates.<K>`'ya yazıldıktan sonra çağrılır |
| Faz kapısı yürütmeden önce ya da sonra olabilir | F4'te K4 yürütmeden önce, F5 ve F7'de yürütmeden sonra gelir; sıra katalogdaki liste sırasıdır |
| Onaylı K hiçbir G'yi onaylamaz | K6 `gec` iken mağaza gönderimi yine G1 ister (Bölüm 4.4) |

### A.5 Adım nesnesi

| Alan | Tip | Zorunlu | Açıklama |
|---|---|---|---|
| `id` | string | evet | Katalogda benzersiz; desen `F<n>[A-Z0-9]*.<no>`; kart dışı sentetik adımlar `.D<n>` (devir) ve `.Y<n>` (insan yürütmesi) |
| `is` | string | evet | Adımın işi; bölüm numarasına atıf |
| `dal` | liste | evet | `C`, `B`, `T` alt kümesi |
| `mod`, `kosul` | string | hayır | `B` ise yalnız Mod B; `kosul` `state` alanına bağlı çalışma |
| `alan` | enum | evet | Adımın koştuğu çalışma alanı; `her_yer` adım düzeyinde yasak (V06). Plugin'de yok |
| `model_kademesi` | enum | evet | Ek E |
| `yetenek` | nesne | evet | `birincil` (liste, zorunlu), `destek`, `dal_ozel`, `mod_b` ve benzeri gruplar; her satır A.6. Plugin'de `slot` (zorunlu) + `destek_slotlar` |
| `elle` | string | koşullu | `birincil` boşsa ve adım insan adımı değilse zorunlu (V08) |
| `insan_adimi` | bool | hayır | İşlemi insan yapar (gönderim, ödeme, deploy); `true` ise `yan_etki` de `true` |
| `yan_etki` | bool | evet | Dış dünyada iz bırakan işlem: yayın, gönderim, harcama, kalıcı bağlantı ya da yapılandırma |
| `skillset_adayi` | liste | hayır | `{ad, durum: yok, not}`; birincilden taşınan adaylar dahil |
| `paralel`, `sablon`, `veri_kaynagi`, `cikti`, `dogrulama`, `maliyet`, `uyari`, `not` | çeşitli | hayır | `cikti: {yol, sablon}`; `dogrulama: [{tip, kontrol, ajan?}]`; `maliyet: {kova, ...}` |

### A.6 Yetenek satırı: ad, alan, durum

v2 tasarımında her yetenek satırı `{ad, alan, durum}` üçlüsüydü (`not`, `kosul`, `dal` eklenebilirdi); ad, yetenek envanterindeki tam addı: kullanıcının kendi skill'i ya da saved workflow'u, z2o-os skill'i (`z2o-os:acceptance-gates`), z2o-os yöntem kütüphanesi (`aso-mobil/app-ratings-reviews`), MCP ya da agent (yalnız `dogrulama.ajan` alanında). Şablonlar yetenek değildir, `sablon` alanında durur (RT 15).

Plugin'de bu üçlü slot'a dönüştü: adım `slot` ve `destek_slotlar` taşır; slot'un evrensel bağları `tool-map.yaml`'da (z2o-os ve plugin bileşenleri), kişisel bağları kullanıcının overlay'indedir; erişim çalışma anında çözülür (Bölüm 21.1).

| `durum` (v2) | Anlam | Birincil olabilir miydi | Plugin karşılığı |
|---|---|---|---|
| `dogrulandi` | Envanterde var ve adımın alanında çağrılabilir | Evet | Aday `erisim: ok` |
| `alan_bazli` | Envanterde var ama yalnız belirli çalışma alanında listeleniyor ya da etkinliği doğrulanmamış | Evet; adımdan önce alan kontrolü ve gerekirse devir | Çalışma alanı kavramı yok; aday ana oturumda erişilemiyorsa `erisim: missing` ya da `elendi`, sıradaki aday denenir |
| `yok` | Envanterde yok; skillset adayı | Hayır (V07); adım `elle` ya da destek zinciriyle yürür | Slot her zaman tanımlıdır; erişilebilir bağ yoksa görünür fallback ve progress satırı |

v2'de alan uyuşmazlığında orkestratör adımı çalıştırmaz, devri kaydederdi ve sessizce z2o-os eşdeğerine düşmek yasaktı (Bölüm 0.6, RT 3). Plugin'de devir yoktur; aynı ilke "fallback görünür" kuralı olarak sürer (Bölüm 21.1).

### A.7 Kapı ve ölçüt nesnesi

Kapı ölçütlerinin kanonik metni kapı dosyalarındadır (Ek C); v2 katalogunda `kapi.olcut` bu dosyaların dizinidir ve kimlik kümesi onlarla eşit olmak zorundadır (V13). Plugin'de ölçütler katalogda tekrar edilmez, yalnız `.appbuilder/gates/<K>.yaml`'da durur (V13 gereksizleşir). `state.criteria[]` yalnız `gate.py derive` ile türetilir (Ek B.5).

| Alan | Tip | Zorunlu | Açıklama |
|---|---|---|---|
| `id`, `ad`, `tanim` | string | evet (`ad` hariç) | `tanim` = `.appbuilder/gates/<K>.md` |
| `karar_veren`, `sonuc` | sabit | evet | `insan`; `[gec, netlestir, durdur]` |
| `olcut` | `{ortak, C, B, T, mod_B, kosullu}` | evet | Grup başına ölçüt listesi |
| `on_kosul_olcut` | liste | Ek H'de geçen kapılarda evet | K7 ve K8 → `K5.event`; K9 → `K6.ortak.olcum`; K9P → `K5.event` (V20) |
| `yonlendirici` | liste | hayır | Kapı ölçütü olmayan yön gösterici metrik (ör. K5'te C kohort oranı) |
| `onay_paketi`, `hash_kontrolu`, `sonrasi` | string, string, nesne | hayır | Paket yolu; `criteria_source.sha256` kontrolü; `gec` / `netlestir` / `durdur` sonrası hedef |

Ölçüt nesnesi: `{id, text, tip, olcum: {kaynak, sorgu, min_orneklem, pencere}, kosul?, rigor?}`. `id` kapı kimliğiyle başlar (`K1A.C.sendability`). `olcum`'un dört anahtarı da bulunur; `kaynak`, `sorgu`, `pencere` boş olamaz; `min_orneklem` sayı, metin ya da `null` olabilir ve `null` "örneklem kavramı uygulanmaz, tek belge kontrolü" demektir (V12, RT 10). Anlamsal ölçüt (persona özgüllüğü, iddia doğruluğu) `tip: ayri_baglam` taşır ve appb-gate-reviewer'a gider; agent kendi çıktısını onaylamaz (RT 11).

### A.8 Dal yolları ve süzülmüş görünüm

`paths.<dal>`, adımın `dal` alanında o dal geçen ve alt workflow'un `dal` kısıtına takılmayan adım kimliklerinin yürütme sırasıyla listesidir; elle yazılmaz, katalogdan türetilir ve validator yeniden hesaplayıp karşılaştırır (V15). Görünüm üretimi: `views/<dal>/<bölüm>.md` = bölümün ortak kuralları + yalnız o dalın alt başlığı + (Mod B ise) Mod B notu + `paths.<dal>`'daki adımların kart satırları. `product.hybrid: true` ise iki görünüm üretilir (bireysel huni ve organizasyon hunisi; Bölüm 0.7). Agent'ın faz başına okuma hedefi 20k token altıdır (sentez, ölçülecek; Bölüm 4.7).

### A.9 `start_after` dilbilgisi ve kulvarlar

| Değer | Anlam | Örnek |
|---|---|---|
| `null` | Omurganın ilk fazı | F0 |
| `K<id>` | O kapının sonucu `gec` | F4 `K3` |
| `<faz>:basi` | O faz başladı (`phases.<faz>.status` `in_progress` ya da `done`) | T dizin başvuruları `F5:basi` |
| `esik:<metin>` | İnsanın tanımladığı eşik; validator yalnız biçimi kontrol eder, karar insanda | B marketplace başvurusu |
| Liste | Herhangi biri sağlanırsa | F2 `[K1A, K1B]`, F9 `[K8, K1B]` |

Kulvar, omurga sırasından önce açılabilen iştir (RT 8). Katalogdaki 15 kulvar satırının özeti:

| İş | Dal | `start_after` | Tanımlandığı faz |
|---|---|---|---|
| Tasarım ortağı ve outbound | B | `K1A` | F1-A, F8 |
| Satış hattı, güvenlik anketi kütüphanesi | B | `K2` | F8 |
| SOC 2 Type I kararı | B | `K2` | F8 |
| Dizin ve marketplace başvuruları | T | `F5:basi` (alt workflow `F5-dizin`) | F5, F8 |
| Paid edinim | C | `K7` | F8 |
| Referral | C | `K7` | F8 |
| Paid edinim ve sponsorluk | B, T | `K6` | F8 |
| Lifecycle (altyapı F6, akış F8) | C, B, T | `K6` | F8 |
| Destek | C | `K6` | F8 |
| B marketplace başvurusu | B | `esik:ilk müşteri eşiği (Slack/HubSpot: 10 workspace / 3 kurulum)` | F8 |

### A.10 Rigor açılımı

`rigor.minimal`, `rigor.standard` adım kimliği listeleridir; `full: all`. Liste dal başına sözlük olabilir (F5, F8) ya da haftalık ve aylık ayrımı taşıyabilir (F9). `A|B` biçimindeki öğe alternatiftir: `data_mode`'a göre biri koşar (F1-B `F1B.0|F1B.1`). Kapı paketi adımı her rigor seviyesindedir. Deterministik kontroller, G kapıları, `always_ask` ve bütçe kuralları rigor'dan bağımsızdır (Bölüm 4.5).

### A.11 Validator kuralları

Hata düzeyindeki kural ihlali kataloğu geçersiz kılar; uyarı satırı raporlanır, katalog yüklenir.

| Kural | Kontrol | Düzey | Dayanak |
|---|---|---|---|
| V01 | YAML ayrıştırılır; üst anahtarlar tam | hata | A.2 |
| V02 | Faz kimlikleri `enum.faz` ile birebir, sıralı, tekil | hata | A.3 |
| V03 | Faz zorunlu alanları dolu; `start_after` ve `paths` üç dalı taşır | hata | A.3 |
| V04 | Alt workflow `id` tekil, `tur` ve `sinir_kapisi` değerleri enum içinde, `adimlar` boş değil | hata | A.4 |
| V05 | Adım içinde `insan_kapisi` ya da `sinir_kapisi` yok; adım kimlikleri tekil | hata | RT 2 |
| V06 | Adım zorunlu alanları; `alan` adım düzeyinde `her_yer` olamaz | hata | A.5, RT 3 |
| V07 | Her yetenek satırında `ad`, `alan`, `durum`; `birincil` içinde `durum: yok` yok | hata | RT 1, RT 15 |
| V08 | `birincil` boşsa `elle`, `insan_adimi` ya da `skillset_adayi` dolu | hata | A.5 |
| V09 | Yan etkili adım yalnız `yurutme` alt workflow'unda, başta ardışık; o alt workflow'un sınırı boş değil; `insan_adimi` ⇒ `yan_etki` | hata | RT 2, Bölüm 4.4 |
| V10 | Her fazda en az bir `kapi` alt workflow'u; `uretir` `enum.faz_kapi` ile eşleşir; paket adımının `cikti` yolu `gates/<K>-{date}.md` | hata | Bölüm 4.1 |
| V11 | Kapı kimliği fazın kapısı; ölçüt kimliği kapı önekiyle başlar | hata | Kesin kapı kimlikleri |
| V12 | Ölçütte `text`, `tip`, `olcum` dört anahtar; `kaynak`, `sorgu`, `pencere` dolu | hata | RT 10 |
| V13 | Ölçüt kimlikleri tekil; `ops/gates/K*.md` varsa kimlik kümeleri eşit | hata | RT 11, Ek C |
| V14 | `start_after` değerleri A.9 dilbilgisine uyar (faz, kulvar) | hata | RT 8 |
| V15 | `paths.<dal>` türetilmiş listeyle aynı; boş dal yolu yok | hata | A.8, RT 16 |
| V16 | `rigor` listelerindeki her kimlik fazda var; `full: all` | hata (`full != all` uyarı) | A.10 |
| V17 | Sınırdaki her G kapısı fazın `insan_kapisi` listesinde anılır | uyarı | Bölüm 4.4 |
| V18 | `butce_kovasi` üç kovayı taşır; `maliyet.kova` enum içinde | hata | Bölüm 4.8, RT 9 |
| V19 | Başka istemciden senkronlanan ya da etkinliği doğrulanmamış kişisel yetenek satırları `dogrulandi` olamaz | uyarı | env §0, §1.6 |
| V20 | Ek H bağımlılıkları kapıda `on_kosul_olcut` olarak var ve hedef ölçüt katalogda tanımlı | hata | RT 13, Ek H |

Plugin karşılığı (yaklaşık eşleme): V01-V04 → C01-C04; V05 ve V09 → C07, C08; V06, V07, V08 ve V19 → yok (`alan` ve `durum` kalktı; yerine C06 slot tanımlılığı); V10 → C09; V11, V12, V13 → C13; V14 → C12; V15 → C10; V16 → C11; V17 → C08; V18 → C15; V20 → C14; yeni kurallar C05 (tek izin profili), C16 (dash, ev yolu, `{date}`), C17 (metrik referansları), C18 (`giris_kapisi`), C19 (olgunluk ve director), C20 (`tekrar` dönemi), C21 (şablon varlığı).

### A.12 Doğrulama kanıtı (v2 tasarım turu, 14 Ekim 2026)

Tasarım turunda ortamda Python YAML modülü yoktu; ayrıştırma bağımsız bir YAML ayrıştırıcısıyla yapıldı ve kurallar geçici bir Python prototipiyle uygulandı. Plugin'de bu iş `catalog.py validate`'tir: stdlib, YAML ayrıştırmaz, JSON ikizini okur ve ikizin güncelliğini C01 ile kontrol eder.

| Kontrol | Sonuç |
|---|---|
| `ruby -ryaml` ile ayrıştırma; YAML → yapı, üretim JSON'uyla birebir karşılaştırma | Eşit |
| Sayımlar | 11 faz, 56 alt workflow, 151 adım (27'si yan etkili), 101 kapı ölçütü, 15 kulvar, 22 skillset adayı (20 boşluk adayı + 2 envanter eksiği; v2 bütünlük düzenlemesi) |
| Plugin kataloğu (şema 3.0) | 11 faz, 56 alt workflow, 153 adım (iki profilli iki adım bölündü: F6.1a/b, F7.7a/b); skillset adayları bileşen oldu (Bölüm 21.8) |
| Adım içi `insan_kapisi` sayısı (RT 2 doğrulaması) | 0 |
| V01-V20 | Hata 0; uyarı 1 (V16: F1-B `full` açık liste, `all` değil) |
| V13: katalog ölçüt kimlikleri ile `ops/gates/K*.md` tabloları | 12/12 kapıda kimlik kümesi eşit (senkrondan önce K8, K9, K9P farklıydı) |
| Negatif test: katalog bozularak 9 ihlal üretildi (adım içi kapı, birincilde `yok`, `olcum.pencere` eksik, hazırlıkta yan etki, sınırsız yürütme, eski `K1` kimliği, serbest metin `start_after`, Ek H silme, adım düzeyinde `her_yer`) | 9/9 yakalandı (V05, V07, V12, V09, V09, V11, V14, V20, V06) |
| U+2014 ve U+2013 karakteri (katalog, şema, örnek) | 0 |

### A.13 Kartlardan normalizasyon notları

Bölüm 5-15 kartları paralel yazıldığı için alan adları ve kapı gösterimi farklıdır. Katalog bunları tek biçime getirdi. v2 bütünlük düzenlemesinde kimlik ve yol satırları kartlara da uygulandı: kartlar artık `K1A`, `K6.ortak.olcum` ve `.appbuilder/` kullanır; 12 kapının kart blokları kapı dosyalarından birebir üretildi (K8, K9 ve K9P dahil); aday adları katalog adlarına çekildi; AML yöntemleri `<küme>/<ad>` biçimine getirildi. Kalan satırlar yalnız alan adı ve yapı (şema) farkıdır; içerik aynıdır.

| Kartta | Katalogda | Etkilenen |
|---|---|---|
| Kapı `K1`, ölçüt `K1.*`, paket `gates/K1-{date}.md` | `K1A`, `K1A.*`, `gates/K1A-{date}.md` (kesin kapı kimliği) | Bölüm 6 kartı, Bölüm 8 `on_kosul` |
| `playbook-ops/` | `.appbuilder/` | Tüm kartlar |
| `once_kapi`, `on_kosul: "K<n> = gec"`, kapı alt workflow'unda `sinir_kapisi: K<n>` (üretilen kapı anlamında) | Tek alan `sinir_kapisi` (başlamadan önce onaylı kapılar) + `uretir` | Bölüm 5, 6, 8, 9, 12, 13 |
| `alt_workflowlar` sözlüğü ya da adım kimliği listesi + ayrı `adimlar` | Tek liste, adımlar gömülü | Bölüm 5, 6, 7, 8, 9, 14, 15 |
| `yetenek: "<ad>"` + adım düzeyi `alan`, `durum`, `destek` | `yetenek.birincil[]` + `destek[]`; `yetenek: elle` → `birincil: []` + `elle`; `yetenek: insan` ya da boş → `insan_adimi: true` | Bölüm 5, 6, 8, 9, 12, 13, 14, 15 |
| Adım düzeyinde `alan: her_yer` | v2: artefakt kökü; yetenek satırında `her_yer` korunur. Plugin: `alan` yok | Bölüm 8, 9 |
| Birincilde `durum: yok` (ör. `app-data-connect`, `retention-mechanics-design`, `cms-content-publish`) | `skillset_adayi` (V07) | Bölüm 7, 10 |
| Başka istemciden senkronlanan kişisel yetenek satırları `dogrulandi` | `alan_bazli` (15 satır, v2); plugin'de overlay bağı | Bölüm 5, 7, 8, 9, 12, 13, 14, 15 |
| Metin adımları (F1-B devir, F8 yayın, F9 sunset) | Sentetik kimlikler `F1B.D1-D4`, `F8.Y1-Y4`, `F9.Y1-Y7` | Bölüm 7, 14, 15 |
| `sinir_kapisi: always_ask`; trademark, domain ve T hesap adımlarında sınır yok | `AA`; `F3-yurutme` ve `F1A-hesap-T` sınırına `OP` eklendi | Bölüm 6, 9, 13 |
| Serbest metin `start_after` (`"K1 = gec"`, `"F5 başı"`, F8 sözlüğü) | A.9 dilbilgisi; F2 `[K1A, K1B]`, F9 `[K8, K1B]`; F8 sözlüğü → `kulvarlar` | Bölüm 6, 7, 8, 9, 11, 14, 15 |
| Aynı boşluk için farklı aday adları | `mobile-attribution` → `app-mobile-attribution`; `tool-listing-kit`, `tool-listing-pack` → `agent-native-distribution`; `review-sync` → `review-collector` (eski ad `eski_ad` alanında) | Bölüm 6, 12, 13, 14 |
| Kapı paketi adımında `cikti` yok; F8 ve F9'da `ad` yok | `cikti` ve `ad` eklendi | Bölüm 5, 6, 14, 15 |
| F9'da iki kapı | `kapi` liste (`K9`, `K9P`); portföy dalları `portfoy_dallari` | Bölüm 15 |
| Kart ölçütleri kapı dosyasından farklı: K8 (`K8.B.payback`, `K8.T.aktif`, `K8.ortak.event` kartta; `K8.B.genisleme`, `K8.B.marj`, `K8.T.checkout` Ek C'de), K9 (`K9.onkosul` / `K9.tazelik`), K9P (`K9P.ekip`, `K9P.onkosul` / `K9P.puan_karti`, `K9P.oldur_kriteri`, `K9P.ajan_metrik`, `K9P.C.ltv_cac`) | 12 kapının `olcut` dizini `ops/gates/K*.md`'den alındı (kanonik kaynak, karar 6); Ek H bağımlılıkları ölçüt satırlarında `on_kosul` olarak durur | Bölüm 14, 15 kartları |

### A.14 Plugin şemasına eşleme

Kaynak tasarım (v2) ile plugin kataloğu (şema 3.0) arasındaki farklar; dönüşümü geliştirme aracı yapar, plugin yalnız sonucu taşır.

| v2 tasarımı | Plugin (şema 3.0) | Kural |
|---|---|---|
| `katalog.{playbook, durum_dosyasi, ops_kok, artefakt_kok, alias}` | `katalog.{ad, surum, playbook_surum}` | Yollar düşer; kök profil `appbuilder.artifact_root`'tan gelir |
| `enum.alan`, `enum.durum` | yok | Çalışma yeri ve erişim slot çözümlemesinin işidir (Bölüm 21.1) |
| `enum.olcut_grup` (ortak, C, B, T, mod_B, kosullu) | Ölçütte `dal[]`, `mod[]`, `kosul` | ortak → `dal: [C, B, T]`; mod_B → `mod: [B]`; kosullu → `kosul` metni |
| `defaults.{rigor, automation, data_mode, always_ask}` | Profil `appbuilder.*` (`default_rigor`, `automation`, `data_mode_default`, `gates.*`) | Katalogdan çıkar |
| `validator[]` (V01-V20) | `catalog.py` içinde kod (C01-C21) | A.11 sonundaki eşleme |
| `skillset_adaylari[]` | yok | Plugin bileşenleri (Bölüm 21.8) |
| Adım `yetenek.{birincil, destek, ...}`, `elle`, `skillset_adayi` | `slot`, `destek_slotlar[]`, `not` | Birincil yeteneğin slot'u `slot` olur, diğerleri `destek_slotlar`'a; düşen ad `not`'a yazılır |
| Adım `alan` | yok (gerekirse adım `profil`) | Profil slot'tan gelir; iki profilli adım iki adıma bölünür (F6.1a/b, F7.7a/b) |
| Adım `yan_etki: true` | Adım `insan_kapisi: [...]` | Dolu `insan_kapisi` yan etkili adımdır; alt workflow `sinir_kapisi` bunların birleşimidir (C08) |
| Yan etkisiz alt workflow'da `sinir_kapisi` (ör. Mod B'de G0) | Alt workflow `giris_kapisi: [{kapi, kosul}]` | Ön koşul kapısı yan etki değildir; `state.py check-entry` kontrol eder |
| Adım `cikti: {yol: "<kök>/F7/x-<tarih>.md"}` | `cikti: ["F7/x-{date}.md"]` | App klasörüne göre göreli; dönem yer tutucuları `{week}`, `{month}`, `{packet}` |
| Faz `kapi` (ölçütlerle) | Alt workflow `uretir: <K>` + `gates/<K>.yaml` | Ölçütler katalogda tekrar edilmez |
| (yok) | Faz `olgunluk` (`dogrulanmis`: F0, F1-A, F1-B, F2; diğerleri `taslak`) ve `director` | `taslak` faz reddedilmez; uyarı ve progress satırı üretir |

