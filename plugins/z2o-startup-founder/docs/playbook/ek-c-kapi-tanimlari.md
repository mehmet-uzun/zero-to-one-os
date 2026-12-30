## Ek C. Kapı tanımları

Bu ek, faz kapılarının (K0-K9, K1A, K1B, K9P) makine okunur tanımını ve değerlendirme kurallarını verir. Kanonik kaynak 12 kapı dosyasıdır (`.appbuilder/gates/K*.yaml`; insan okunur `.md` bunlardan `gate.py render` ile üretilir); faz bölümlerinin (5-15) sonundaki operasyon kartlarında görülen kapı blokları bu dosyaların özetidir. Kart ile dosya arasında fark çıkarsa dosya geçerlidir, çünkü `state.json` içindeki `criteria[]` yalnız dosyadan türetilir ve kapı paketi dosyanın hash'ini doğrular (tasarım kararı 6, RT 11). Strateji okuyucusu için kapıların ne işe yaradığı Bölüm 0.4'te, agentic işletimdeki yeri Bölüm 4.1 ve 4.4'tedir.

### C.1 Dosya düzeni ve kanonik kaynak

| Öğe | Yol | Not |
|---|---|---|
| Kapı tanımları | `.appbuilder/gates/K0.yaml`, `K1A.yaml`, `K1B.yaml`, `K2.yaml` ... `K9.yaml`, `K9P.yaml` (12 dosya; `.json` ikizi ve `.md` görünümü) | Kanonik. Playbook metni bu klasörü `.appbuilder/gates/` olarak anar; `criteria_source.<K>.file` app klasörüne göre göreli yoldur |
| Metrik sözlüğü | `.appbuilder/metrics.yaml` | Ek D; sayısal ölçütlerin `sorgu` hücresi `metrik: <id>` ile buraya bağlanır |
| Durum şeması | `.appbuilder/state.schema.json` | Ek B; `criteria[]`, `criteria_source`, `gates` alanları |
| Türetme script'i | `scripts/gate.py derive` | Plugin script'i (v2'de `derive_criteria.py` adayıydı); `check` yalnız `kontrol` taşıyan deterministik ölçütleri değerlendirir |
| Kapı paketi | `{artifact_root}/<slug>/gates/K<n>-{date}.md` | Şablon `templates/kapi-paketi.md` (Bölüm 4.4), taslağı `gate.py package` üretir; "Ölçütler (K paketi)" tablosu bu ekin değerlendirme değerlerini taşır |

Kapsam sayıları (v2 tasarım turu, 14 Ekim 2026): 12 kapı, 101 karar ölçütü (90 deterministik, 11 ayrı bağlam incelemesi), 3 yönlendirici ölçüm (kapı kararına girmez). Dal dağılımı: ortak 53, C 14, B 15, T 12, Mod B 6, koşullu 1. Ölçütlerin tamamında `olcum` dolu; gün 60 kill switch'indeki "%80 `olcum` dolu" ölçütü bu sürümde %100'dür (Bölüm 4.7).

Plugin kapı dosyalarında deterministik ölçüt yalnız makine kontrolü (`kontrol`) taşıyorsa öyle kalır; `gate.py` `sorgu` metnini hiçbir zaman yorumlamaz. Kontrolü olmayan deterministik ölçüt dönüşümde `tip: ayri_baglam`, `karar_veren: ajan` (appb-gate-reviewer) olur. Sonuç: 101 ölçütün 7'si script kontrollü deterministik, 94'ü ayrı bağlam incelemesi. Paketteki "deterministik" etiketi yalnız script sonucunu gösterir.

### C.2 Kapı dosyası şeması ve ölçüt türetme

**Frontmatter alanları**

| Alan | Değer | Not |
|---|---|---|
| `id` | K0, K1A, K1B, K2-K9, K9P | `state.schema.json` `gate_id` ile aynı küme |
| `ad`, `faz`, `bolum`, `mod` | Ör. HAZIR, F6, 12, [A, B] | Faz kimlikleri yapı taslağıyla birebir |
| `surum`, `tarih` | v2: "2.0.0" ve tarih; plugin: "3.0.0" | Dosyada herhangi bir değişiklik `surum`'u artırır; hash değişir |
| `karar_veren` | `insan` | Kapı kararı her zaman insanda; kişi adı state'te `by` alanında (profil `approval_gates.approver`) |
| `sonuc_degerleri` / `olcut_degerleri` | `gec, netlestir, durdur` / `PASS, CONCERNS, NOT_ASSESSED, FAIL` | Tasarım kararı 4 |
| `kok`, `onay_paketi` | v2: `{artifact_root}/<slug>/`; plugin'de `kok` düşer, `onay_paketi` `gates/K<n>-{date}.md` | Ölçütlerdeki göreli yollar app klasörüne göredir |
| `siklik` (K9, K9P), `takma_ad` (K1A, K6), `portfoy_kararlari` (K9P) | | Yalnız ilgili dosyada |

**"## Ölçütler" tablosu (12 sütun, her satır bir ölçüt).** Plugin'de ölçüt YAML alanlarıdır: `id, olcut, dal, mod, kosul, on_kosul, olcum, tip, karar_veren, ajan, kontrol, esik, degerlendirme`; tablo biçimi `.md` görünümünde korunur.

| Sütun | İçerik | `criteria[]` alanı |
|---|---|---|
| id | `K<kapı>.<dal ya da ortak>.<ad>`; kapı önekiyle başlar, tekildir | `id`, `gate` |
| ölçüt | Ölçüt metni; agent değiştiremez | `text` (birebir) |
| dal | `ortak`, `C`, `B`, `T`, `mod_B`, `kosullu` | `dal` |
| koşul | `-` ya da koşul ifadesi (aşağıda) | `kosul` |
| on_kosul | `-`, ölçüt id'leri (PASS bağımlılığı) ya da `kayit:<id ya da önek.*>` (kayıt bağımlılığı) | `on_kosul` (yalnız PASS türü) |
| kaynak, sorgu, min_orneklem, pencere | Ölçümün dört alanı; `min_orneklem` yoksa `-` | `olcum` |
| tip | `deterministik` ya da `ayri_baglam` | `tip` |
| karar_veren | `script`, `ajan` (appb-gate-reviewer ya da ses denetimi), `insan` | (pakette görünür) |
| eşik | Eşik türü ve etiketi (Ek C.3 kural 1-5) | (pakette görünür) |

"## Değerlendirme kuralları" tablosu her ölçüt için PASS, CONCERNS, FAIL ve NOT_ASSESSED koşulunu yazar; "## Yönlendirici ölçümler" tablosu (varsa) kapı kararına girmeyen ölçümleri; "## Kapı sonucu" ve "## Bağımlılıklar" bölümleri kapıya özgü eşlemeyi ve Ek H satırlarını tekrarlar. Hücre içinde `|` kullanılmaz (ayrıştırıcı sütun ayırıcı sayar).

**Dal uygulama kuralı.** `ortak` her app'te türetilir. `C` satırları `product.type = C` ise ya da `product.hybrid = true` ve `surfaces` mobil içeriyorsa (bireysel huni); `B` satırları `type = B` ise ya da `hybrid = true` ise (organizasyon hunisi); `T` satırları `type = T` ise; `mod_B` satırları `mode = B` ise türetilir. H bindirmesi tipten bağımsızdır (Bölüm 3.5); H'de iki huninin ölçütleri birlikte türetilir.

**Koşul dili.** İki tür ifade vardır, ` ve ` ile birleşir, ` veya ` ile ayrılır:

| İfade | Anlamı | Ne zaman değerlendirilir |
|---|---|---|
| `alan=değer`, `alan!=değer` | `state.json` yolu (ör. `mode=B`, `rigor!=minimal`, `product.retention=habit`) | Türetme anında; yanlışsa ölçüt türetilmez |
| `alan~değer` | Liste içerir (ör. `product.surfaces~android`) | Türetme anında |
| `<dosya>#<anahtar>=<değer>` | Artefakt dosyasında `anahtar: değer` satırı (ör. `F1/karar.md#rebrand=evet`) | Değerlendirme anında; yanlışsa sonuç `NOT_ASSESSED (uygulanmaz)` |

**Türetme adımları** (`gate.py derive`; Ek B kurallarıyla aynı):

```
1. Kapı dosyasını oku: frontmatter + "## Ölçütler" tablosu   → doğrula: 12 sütun, id öneki = kapı, id tekil
2. Satırları süz: dal kuralı + koşulun state kısmı             → doğrula: türetilen ve dışarıda kalan satır sayısı pakete yazıldı
3. criteria[] öğesi yaz: id, gate, dal, text (birebir), tip,
   kosul, olcum{kaynak, sorgu, min_orneklem, pencere},
   on_kosul (yalnız PASS türü), passes=null, evidence=null       → doğrula: state.schema.json geçerli
4. criteria_source.<K> = {file, sha256, derived_by, date}      → doğrula: sha256 dosyanın güncel hash'i
5. Kapı paketi hazırlanırken hash yeniden alınır               → doğrula: eşleşme; değilse kapı sonucu netleştir
```

Agent `criteria[]` öğesi ekleyemez, silemez, `text`'i değiştiremez; yalnız `passes` ve `evidence` (`assessment`, `ref`, `date`, `note`) yazar. Kayıt türü bağımlılıklar (`kayit:`) şema gereği `on_kosul`'a yazılmaz; script bunları kapı paketinin ön kontrolüne ekler. `metrics.yaml`'da bir kapıya bağlı metriğin formülü ya da penceresi değişirse, metriğin `kullanildigi` listesindeki kapı dosyalarının `surum` alanı artırılır; böylece hash değişir ve açık kapı paketleri `netleştir` olur (Ek D.2 kural 6).

### C.3 Değerlendirme ve kapı sonucu kuralları

**Ölçüt değerleri**

| Değer | Ne zaman | `passes` |
|---|---|---|
| PASS | `olcum` eksiksiz uygulandı, eşik karşılandı, kanıt yolu `evidence.ref`'te | true |
| CONCERNS | Eşik karşılandı ama kanıt zayıf (tek kaynak, kısa pencere, yedek kaynak), ölçütün CONCERNS bandında ya da eşik `sentez` ve kalibre edilmedi (kural 4) | false |
| FAIL | `min_orneklem` sağlandı ve eşik karşılanmadı; ya da yapısal koşul (dosya, onay, alan) yok | false |
| NOT_ASSESSED | Ölçülemedi; gerekçe kodu `evidence.note`'ta zorunlu: `NOT_ASSESSED(<kod>): <gerekçe>` | false |

**NOT_ASSESSED gerekçe kodları**

| Kod | Anlamı | Kapıyı engeller mi | Takip |
|---|---|---|---|
| `uygulanmaz` | Dosya koşulu sağlanmadı (ör. rebrand yok) | Hayır | Yok |
| `atlandi` | Mod B'de faz atlandı ("mevcut durum belgelendi", Bölüm 7.8 kural 7) | Kapı değerlendirilmez | F9 döngüsünde tamamlanır; Ek H ön koşuluysa Ek H.3'e göre karşılanır |
| `pencere` | Ölçüm penceresi henüz dolmadı (ör. D60, NRR 12 ay) | Hayır | K9P serisinde zorunlu takip satırı |
| `orneklem` | `min_orneklem` karşılanmadı | Evet (`netleştir` önerisi); onaylayan "veri toplanırken geç" diyebilir, kabul satırı zorunlu | Sonraki kapı paketinde yeniden denenir |
| `veri_yok` | Kaynak yok ya da okunamadı | Evet | Veri işi açılır |
| `on_kosul` | Ek H ön koşulu PASS değil | Evet | Ön koşul, fazın hazırlık alt workflow'una ön iş olarak eklenir |

**Eşik türü ve kanıt etiketi kuralları** (Bölüm 0.5'teki "doğrulanmamış iddia karar kuralı yapılmaz" ilkesinin kapıya uygulanışı)

1. `kural`: playbook kararıdır (v1 kuralı, yapı taslağı kararı, mevcut G kapısı kuralı). Kanıt iddiası değildir; tam ölçek uygulanır (ör. sendability 3/3, Hexagon 6/6, 1.000 indirme).
2. Benchmark `doğrulandı` ya da `düzeltildi`: tam ölçek; `düzeltildi` ise yalnız düzeltilmiş değer kullanılır (ör. B2B/SaaS aktivasyon medyanı %30, tüm ürünlerde %25; [Lenny](https://www.lennysnewsletter.com/p/what-is-a-good-activation-rate)).
3. Benchmark `doğrulanmadı` ya da `folklor`: kapı ölçütü olamaz. Yalnız "Yönlendirici ölçümler" tablosunda trend olarak durur (ör. K8.B.payback: CAC payback 16 ay medyanı doğrulanmadı; K8.B.burn: burn multiple medyanı doğrulanmadı). Validator bunu denetler (Ek C.5).
4. `sentez` eşik: PASS yalnız onaylayanın kalibrasyon onayından sonra verilir (açık karar 6, ilk gerçek app ve ilk B/T ürünü); öncesinde eşiği karşılayan sonuç CONCERNS yazılır. FAIL yalnız ölçütte ayrıca yazılmış "açık başarısızlık bandı" ile verilir (ör. K1A.B.icp, K4.B.ttv, K8.B.grr). İstisna: eşik yalnız bir süreç adımını tetikliyorsa (K1B.veri puanlama, K9.tutarlilik iş açma) kural uygulanmaz, çünkü FAIL eşikten değil süreç ihlalinden doğar.
5. `min_orneklem` yanında "sentez" notu varsa değer kalibrasyona kadar geçerlidir; eşiğin etiketini değiştirmez.

**Ayrı bağlam incelemesi eşlemesi.** `slot:independent_review` varsayılan bağı `appb-gate-reviewer` PASS, CONCERNS ya da FAIL döner ve aynen yazılır; WARN dönen bir bağ (overlay) CONCERNS sayılır. `slot:brand_voice_check` 0-10 puanı ölçütün eşiğiyle (8) değerlendirilir. İnceleme, ölçütü üreten adımın bağlamında değil, ayrı bir subagent bağlamında koşar; inceleyen ölçüt metnini ve kanıtı görür, üreticinin gerekçesini görmez.

**Kapı sonucu önerisi.** Agent yalnız öneri yazar; karar ve `state.json` `gates` kaydı onaylayanın açık onayıyla yapılır (onay cümlesi `approval_quote` alanına birebir).

| Durum (yukarıdan aşağı ilk eşleşen) | Öneri |
|---|---|
| `criteria_source.sha256` dosyanın güncel hash'iyle uyuşmuyor | `netleştir` (yeniden türet) |
| Önceden yazılmış kill ya da öldür kriteri tetiklendi (K1A.ortak.kill; K1B.karar = `oldur_pivot`; K9P.karar = `oldur`) | `durdur` seçeneği öne çıkar; pivot ve sunset yolları pakette |
| En az bir FAIL | `netleştir` (eksik ölçütün adımına dönüş) |
| En az bir NOT_ASSESSED `orneklem`, `veri_yok` ya da `on_kosul` | `netleştir`; `on_kosul` ise ön iş eklenir |
| CONCERNS var, FAIL yok | `geç` ya da `netleştir`; her CONCERNS için pakette kabul satırı, kabul edilmeyen CONCERNS `netleştir` sayılır |
| Kalan tüm karar ölçütleri PASS ya da NOT_ASSESSED `uygulanmaz` / `pencere` | `geç` |
| Aynı kapıda üçüncü ardışık `netleştir` | Pakette "durdur ya da kapsam küçült" seçeneği ayrıca gösterilir (sentez; Bölüm 4.7 "kapıda geri dönüş" metriği) |

Yönlendirici ölçümler (K5.C.oran, K8.B.payback, K8.B.burn) pakette görünür, öneriye girmez. K9P'de kapı sonucu ile portföy kararı (`olcek`, `kurtar`, `bakim`, `pivot`, `oldur`) ayrı alanlardır; eşleme K9P dosyasındadır.

### C.4 Kapı kataloğu

Her satırın tam ölçüm alanları, değerlendirme bantları ve bağımlılıkları ilgili dosyadadır.

| Kapı | Faz | Ad | Bölüm | Ölçüt id'leri (dal sırasıyla) | Sayı | Ayrı bağlam | Yönlendirici |
|---|---|---|---|---|---|---|---|
| K0 | F0 | SINIF | 5 | `K0.cikis`, `K0.alanlar`, `K0.tk`, `K0.butce`, `K0.marka`, `K0.hedef`, `K0.veri_modu` | 7 | 0 | - |
| K1A | F1-A | DEĞER | 6 | `K1A.ortak.kill`, `K1A.ortak.konsantrasyon`, `K1A.ortak.persona`, `K1A.ortak.plan`, `K1A.C.his`, `K1A.C.sendability`, `K1A.B.icp`, `K1A.B.alici`, `K1A.B.dayone`, `K1A.T.host`, `K1A.T.toolfirst` | 11 | 4 | - |
| K1B | F1-B | TEŞHİS | 7 | `K1B.veri_paketi`, `K1B.kaynak`, `K1B.veri`, `K1B.karar`, `K1B.reentry` | 5 | 1 | - |
| K2 | F2 | KONUM | 8 | `K2.ortak.deger`, `K2.ortak.persona`, `K2.ortak.anayasa`, `K2.ortak.monetizasyon`, `K2.ortak.kanal`, `K2.C.hexagon`, `K2.B.icp`, `K2.T.host`, `K2.B_mod.hizli` | 9 | 1 | - |
| K3 | F3 | MARKA | 9 | `K3.ortak.isim`, `K3.ortak.tanimlayici`, `K3.ortak.ses`, `K3.ortak.guardian`, `K3.ortak.legal`, `K3.ortak.iletisim`, `K3.C.magaza`, `K3.B.kategori`, `K3.T.dizin`, `K3.B_mod.rebrand` | 10 | 1 | - |
| K4 | F4 | SPEC | 10 | `K4.ortak.ears`, `K4.ortak.sablon`, `K4.ortak.a11y`, `K4.ortak.tokens`, `K4.ortak.anayasa`, `K4.C.aha`, `K4.B.ttv`, `K4.B.pql`, `K4.T.ilk_cagri`, `K4.T.annotation`, `K4.icerik`, `K4.modB.parite` | 12 | 1 | - |
| K5 | F5 | BUILD | 11 | `K5.event`, `K5.guvenlik`, `K5.bagimlilik`, `K5.B.aktivasyon`, `K5.T.hata`, `K5.B_mod.vitals` | 6 | 1 | K5.C.oran |
| K6 | F6 | HAZIR | 12 | `K6.ortak.uyum`, `K6.ortak.metadata`, `K6.ortak.locale`, `K6.ortak.destek`, `K6.ortak.eposta`, `K6.ortak.olcum`, `K6.ortak.gonderim`, `K6.C.aso`, `K6.B.geo`, `K6.T.listeleme` | 10 | 0 | - |
| K7 | F7 | TRAKSİYON | 13 | `K7.C.indirme`, `K7.C.rpd`, `K7.C.icerik`, `K7.B.odeyen`, `K7.B.aktivasyon`, `K7.T.basvuru`, `K7.T.baglanti`, `K7.ortak.rapor` | 8 | 0 | - |
| K8 | F8 | BİRİM EKONOMİ | 14 | `K8.C.cpi`, `K8.C.event`, `K8.C.d60`, `K8.C.ltv`, `K8.B.nrr`, `K8.B.grr`, `K8.B.genisleme`, `K8.B.marj`, `K8.T.marj`, `K8.T.checkout`, `K8.ortak.butce` | 11 | 1 | K8.B.payback, K8.B.burn |
| K9 | F9 | HAFTALIK | 15 | `K9.tablo`, `K9.tazelik`, `K9.tutarlilik`, `K9.dusus`, `K9.deney` | 5 | 0 | - |
| K9P | F9 aylık | AYLIK PORTFÖY | 15.7 | `K9P.seri`, `K9P.puan_karti`, `K9P.oldur_kriteri`, `K9P.karar`, `K9P.sunset`, `K9P.ajan_metrik`, `K9P.C.ltv_cac` | 7 | 1 | - |

Kapıya özgü notlar:

| Kapı | Not |
|---|---|
| K0 | NOT_ASSESSED yalnız `uygulanmaz`; yalıtılmış kapsam ya da oyun çıkışı kapı sonucu değil, çıkıştır. K0.butce, F0 kartından sıkıdır: dört tavan alanı null olmamalı ve `budget.caps_approved` dolu olmalı (kesinleşmiş karar: tavanlar F0'da app başına yazılır) |
| K1A, K1B | Mod A ve Mod B'nin F1 kapılarıdır, aynı anda türetilmez. K1B'de kaynak uyumsuzluğu ön koşul değil, veri boyutunun puanıdır (RT 5) |
| K2-K4 | Mod B'de yeniden giriş fazı değilse `atlandi`; yalnız K2.B_mod.hizli her yeniden girişte koşar |
| K5 | K5.event çoğu sonraki ölçütün ön koşuludur; C'de first_meaningful_action oranı yönlendiricidir (kohort < 20 ise ölçülmez) |
| K6 | Gönderim paketi hazırlanır, gönderimi insan yapar (G1); onaysız gönderim kaydı FAIL ve Bölüm 4.7 sayacına 1 |
| K7 | T'de listeleme onayı ölçüt değildir; B'de "en az 1 ödeyen" alt sınırdır, "ilk 10 ortaktan kaçı" hedefi `sentez` olduğu için yalnız eşik hücresinde not olarak durur, karara girmez |
| K8 | D60 ve NRR/GRR 12 ay olgunlaşmadıysa `pencere`; geçişi engellemez, K9P'de takip edilir. Gerçek LTV/CAC yalnız K9P'de (12 ay) |
| K9 | %10 kaynak farkı eşiği tek başına FAIL üretmez; FAIL iş açılmamasıdır |
| K9P | Ölçek önerisi yalnız iki ardışık ay dala uyan tüm K8 karar ölçütleri PASS ise; öldür ya da pivot kararında 15.8 sunset planı ve her geri dönüşsüz adım için G1 ya da G2 paketi zorunlu |

### C.5 Validator kuralları (kapı dosyaları)

v2 tasarımında `validate_catalog.py` (Ek A) kapı dosyalarını şu kurallarla denetliyordu; ilk sürüm bu ekin yazımında bir doğrulama script'iyle 12 dosya üzerinde koşturuldu ve hata vermedi (14 Ekim 2026). Plugin'de karşılığı `catalog.py validate` C13, C14, C17 ve `gate.py render --check`'tir:

1. Her dosyada frontmatter, "## Ölçütler" (12 sütun) ve "## Değerlendirme kuralları" (5 sütun) var; her ölçüt id'sinin bir değerlendirme satırı var.
2. id öneki kapıyla aynı, tüm kapılarda tekil; `dal` ve `tip` izinli değerlerden.
3. `olcum` alanları: `kaynak`, `sorgu`, `pencere` boş ya da `-` olamaz; `min_orneklem` `-` olabilir.
4. `eşik` hücresi dolu ve tür ya da etiket içeriyor; etiketi `doğrulanmadı` ya da `folklor` olan eşik "## Ölçütler" tablosunda olamaz, yalnız "## Yönlendirici ölçümler"de.
5. `on_kosul` id'leri var olan ölçütleri gösterir; bağımlılık yalnız aynı ya da omurgada önceki kapıya yönelir; döngü yoktur (Ek H.4).
6. `sorgu`'daki `metrik: <id>` referansları `metrics.yaml`'da tanımlı (v2 turu: 27 farklı metrik referansı, tamamı tanımlı).
7. Hücre içinde `|` yok; göreli yollar `kok`'a göre geçerli bir artefakt yoluna işaret ediyor (F0-F9, gates, reports); G1 paketi onay paketi kaydını (`approvals[]`) gösterir (K6.ortak.gonderim).

### C.6 Faz kartlarıyla kimlik uyumu

Faz bölümleri paralel yazıldığı için bazı taslaklarda eski ya da küme adları vardı. v2 bütünlük düzenlemesinde ilk ve son satırdaki eşleme kart ve metinlere uygulandı; küme adları (K7.C, K8.C, K8.B) metinde kısaltma olarak kalabilir ve aşağıdaki gibi okunur. Dosyadaki ad kanoniktir.

| Kartta ya da metinde | Kanonik | Not |
|---|---|---|
| `K1`, `K1.ortak.*`, `K1.C.*`, `K1.B.*`, `K1.T.*`, `playbook-ops/gates/K1.md` | `K1A`, `K1A.*`, `.appbuilder/gates/K1A.yaml` | Bölüm 6 kartı |
| `K6.olcum` | `K6.ortak.olcum` | Yapı taslağı; Ek H "Not" sütunundaki yapı taslağı alıntıları |
| `K7.C` (küme) | `K7.C.indirme`, `K7.C.rpd`, `K7.C.icerik` | Ek H'de "K7.C → K5.event" bu üç ölçüttür |
| `K8.C`, `K8.B` (küme) | İlgili dalın K8 ölçütleri (K8.ortak.butce hariç K5.event bağımlı) | |
| `playbook-ops/` | `.appbuilder/` | Plugin: `.appbuilder/` init ile app klasörüne kopyalanır |

