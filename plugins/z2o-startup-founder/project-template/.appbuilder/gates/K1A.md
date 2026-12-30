# K1A DEĞER: keşif ve doğrulama kapısı (Mod A)

<!-- Generated from .appbuilder/gates/K1A.yaml by tools/convert_ops.py; edit the YAML, not this file. -->

| alan | değer |
|---|---|
| kapı | K1A (DEĞER) |
| faz | F1-A |
| playbook bölümü | 6 |
| mod | A |
| karar veren | insan |
| onay paketi | `gates/K1A-{date}.md` |
| sıklık | - |
| portföy kararları | - |
| ön koşul ölçütleri (Ek H) | - |

## Amaç

Yeni ürün fikrinin yatırım yapılmaya değer bir acıya, dar bir personaya ve dalına uygun bir dağıtım varsayımına dayandığını, kill kriterleri önceden yazılmış olarak göstermek. Kill kararı geçerli bir çıktıdır. Ayrıntı: Bölüm 6.

## Ölçütler

| id | ölçüt | dal | mod | koşul | ön koşul | kaynak | sorgu | min_orneklem | pencere | tip | karar veren | kontrol | eşik |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| K1A.ortak.kill | Kill kriterleri faz başında yazılı ve tarihli | C, B, T | A | - | - | F1/firsat-degerlendirme.md kill bölümü | kill bölümü tarihi F1/problem.md ilk sürüm tarihine eşit ya da önce; en az 2 kriter | 2 kriter | faz başı | ayri_baglam (appb-gate-reviewer) | ajan | - | kural (ops §3) |
| K1A.ortak.konsantrasyon | Konsantrasyon testinin 4 sinyali ve dal sinyalleri kaynaklı ve tarihli (v1 §3.4) | C, B, T | A | - | - | F1/rakip-matrisi.md | 4 ortak sinyal satırı ve dal satırları; her satırda değer, kaynak linki, tarih | 4 sinyal | faz | ayri_baglam (appb-gate-reviewer) | ajan | - | kural (v1 §3.4) |
| K1A.ortak.persona | Persona tek ve somut; "herkes" ve eşanlamlı genellemeler yok | C, B, T | A | - | - | F1/problem.md, appb-gate-reviewer raporu | appb-gate-reviewer: persona tek, ölçülebilir nitelikli; genelleme bulgusu 0 | - | faz | ayri_baglam (appb-gate-reviewer) | ajan | - | kural (v1 §3.2) |
| K1A.ortak.plan | Dalına uygun doğrulama döngüsü planı yazılı (6.5) | C, B, T | A | rigor!=minimal | - | F1/dogrulama-plani.md | hafta, iş, faz, kanıt metriği sütunları dolu | - | faz | deterministik | script | no_placeholder (yol: F1/dogrulama-plani.md) | kural |
| K1A.C.his | His haritasının beş alanı dolu (boşluk, tetik anı, mekanik, ödeme anı, ödeme biçimi) | C | A | - | - | F1/problem.md | beş alan boş değil | - | faz | ayri_baglam (appb-gate-reviewer) | ajan | - | kural (v1 §3.1) |
| K1A.C.sendability | Sendability 3/3 (v1 §3.3) | C | A | - | K1A.ortak.persona | F1/test-sonucu.md, appb-gate-reviewer raporu | 3 soru evet; 2. ve 3. soru hedef persona tepkisiyle kanıtlı | 5 kişi | faz | ayri_baglam (appb-gate-reviewer) | ajan | - | kural (v1 §3.3) |
| K1A.B.icp | Aynı acıyı söyleyen ICP görüşmeleri | B | A | - | - | F1/gorusmeler/*.md | görüşme dosyası sayısı ve "acı" alanında aynı tema etiketini taşıyanların sayısı | 5 görüşme | faz | ayri_baglam (appb-gate-reviewer) | ajan | - | sentez (kalibre edilecek) |
| K1A.B.alici | Ekonomik alıcı ve engelleyici rol adlı | B | A | - | - | F1/problem.md | ekonomik alıcı ve engelleyici satırları dolu | - | faz | ayri_baglam (appb-gate-reviewer) | ajan | - | kural (b2b §1) |
| K1A.B.dayone | Day One testi 3/3 | B | A | - | K1A.B.alici | F1/test-sonucu.md, appb-gate-reviewer raporu | 3 soru evet ve her cevapta plan ya da kanıt linki | - | faz | ayri_baglam (appb-gate-reviewer) | ajan | - | sentez |
| K1A.T.host | Host ve birincil çağıran (insan ya da agent) doğrulandı | T | A | - | - | F1/problem.md | en az 1 host; çağıran insan, agent ya da karışık; host dokümanı linki | 1 host | faz | ayri_baglam (appb-gate-reviewer) | ajan | - | kural (tool §10) |
| K1A.T.toolfirst | Tool-first 3 koşulu cevaplı ya da 3.3 yüzey testi sonucu yazılı | T | A | - | K1A.T.host | F1/test-sonucu.md, appb-gate-reviewer raporu | 3 koşul cevaplı; 3/3 değilse yüzey testi sonucu ve F0 yeniden koşma kararı | - | faz | ayri_baglam (appb-gate-reviewer) | ajan | - | sentez (tool §10) |

## Değerlendirme kuralları

| id | PASS | CONCERNS | FAIL | NOT_ASSESSED |
|---|---|---|---|---|
| K1A.ortak.kill | ≥ 2 kriter, tarih sırası doğru | - | Kriter < 2 ya da kill bölümü problem dosyasından sonra yazılmış | Kullanılmaz |
| K1A.ortak.konsantrasyon | Tüm satırlar kaynaklı ve tarihli; v1 §3.4 kararı yazılı | Bir dal sinyali kaynaksız (tahmin olarak işaretli) | Ortak sinyallerden biri eksik | veri_yok: kategori verisi bulunamadı, gerekçeli |
| K1A.ortak.persona | appb-gate-reviewer PASS | appb-gate-reviewer WARN | appb-gate-reviewer FAIL | Kullanılmaz |
| K1A.ortak.plan | Dört sütun dolu | Kanıt metriği metrics.yaml'da yok (eklenmesi gerekir) | Plan yok | uygulanmaz (rigor = minimal) |
| K1A.C.his | Beş alan dolu | - | Bir alan boş | Kullanılmaz |
| K1A.C.sendability | 3/3 ve 5 kişinin tepkisi kayıtlı | 3/3, tepki kaydı 3-4 kişi | 3/3 değil | orneklem: 3 kişiden az tepki |
| K1A.B.icp | Yalnız kalibrasyon onayından sonra: ≥ 5 görüşmede aynı tema | Kalibrasyon öncesi ≥ 5 görüşmede aynı tema; ya da aynı tema 3-4 görüşmede | Aynı temayı taşıyan görüşme < 3 ve faz süresi bitti | orneklem: görüşme < 3 ve süre bitmedi |
| K1A.B.alici | İki satır dolu | - | Biri boş | Kullanılmaz |
| K1A.B.dayone | appb-gate-reviewer PASS | appb-gate-reviewer WARN | appb-gate-reviewer FAIL | on_kosul |
| K1A.T.host | Koşullar tam | Host dokümanı linki yok | Host ya da çağıran yok | Kullanılmaz |
| K1A.T.toolfirst | appb-gate-reviewer PASS ve 3/3 | 3/3 değil, yüzey testi yazılı ve F0 yeniden koşma kararı alındı | Cevap ya da yüzey testi yok | on_kosul |

## Kapı sonucu

Genel eşleme Ek C.3. K1A'ya özgü: önceden yazılmış bir kill kriteri tetiklendiyse öneri `durdur` (onaylayan seçer: durdur ya da hissi değiştir, mekaniği değil; v1 §3.6). Sonrası: `geç` → F2; B'de tasarım ortağı kulvarı `start_after: F1` ile açılır; T'de hesap kontrol listesi.

- `gec`: C: F2, B: F2 + tasarım ortağı kulvarı (F1A.6), T: F2 + hesap kontrol listesi (F1A.7)
- `netlestir`: eksik ölçütün adımına dön (aynı faz)
- `durdur`: state.status = stopped; F9/portfoy-karari-{month}.md; sunset gerekmez

## Bağımlılıklar

- Ön koşul kapı: K0 `geç`.
- Kapı içi: K1A.C.sendability → K1A.ortak.persona; K1A.B.dayone → K1A.B.alici; K1A.T.toolfirst → K1A.T.host.
- Bu kapıya bağlı: K2.ortak.persona → K1A.ortak.persona (Mod A).
