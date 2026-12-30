## Ek B. `state.json` şeması

`{artifact_root}/<slug>/state.json` app başına tek doğruluk kaynağıdır (Bölüm 4.3). Şema `.appbuilder/state.schema.json` (JSON Schema draft 2020-12); ilk dosyayı init yazar. Plugin şeması v2 tasarımına göre `spec` (katalog hash'i, plugin sürümü), `approvals[]`, `human_steps[]` ve faz başına `rework[]` ile `maturity` alanlarını ekler; çalışma alanı devri alanı yoktur. Desen Anthropic'in uzun süreli agent harness'ından gelir: JSON durum dosyası, agent'ın yalnız `passes` alanını değiştirmesi, oturum başında durum kontrolü ([Anthropic Engineering](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents); doğrulandı).

### B.1 Dosya, sürüm ve biçim kuralları

| Kural | Değer |
|---|---|
| Yer | `{artifact_root}/<slug>/state.json`; `<slug>` deseni `^[a-z0-9][a-z0-9-]{1,40}$` |
| Sürüm | v2 tasarımında `schema_version: "2.0"`, plugin şemasında `"3.0"`; şema değişince artar (B.8) |
| Tarih | State'teki tarih alanları ISO `YYYY-MM-DD` (şemada desenle zorunlu); dosya adındaki tarih `{date}` (profil `appbuilder.file_date_format`) |
| Yollar | Kapı paketi `gates/K<id>-{date}.md`; artefakt yolları `{artifact_root}/<slug>/` köküne göre göreli; G1 ve diğer onay paketleri `approvals[]` kaydında yol ve sha256 ile |
| Secret | Hiçbir alan secret değeri taşımaz; bağlantı kimliği yalnız referanstır (`keychain:ro-...`, `1password:ro-...`) |
| Ek alan | `additionalProperties: false`; şemada olmayan alan dosyayı geçersiz kılar |

### B.2 Alan grupları

| Grup | Alanlar | Değerler | Kim yazar, ne zaman kilitlenir |
|---|---|---|---|
| Kimlik | `schema_version`, `app`, `name`, `created`, `updated`, `status` | `status`: `active`, `paused`, `maintenance`, `stopped`, `sunset` | F0; `status` K kararlarından sonra insan onayıyla |
| Çıkış | `exits` | `isolated_scope: false`, `mobile_game: false`, `answered_before_data: true`, `date` | F0.1; çıkış sorularından biri evet ise dosya hiç yazılmaz, bu yüzden değerler sabittir |
| Sınıf | `mode`, `product` (`type`, `persona`, `payer`, `hybrid`, `surfaces`, `surface_rationale`, `tool_hosts`, `acv_band`, `motion`, `monetization` (liste), `retention`, `content_heavy`), `markets`, `locales`, `brand` (`entity`, `rule_pack`, `voice_card`, `voice_card_approved`) | Bölüm 3 karar ağacı değerleri; `brand.entity` profil `brands[].id` ya da `new` | F0 agent önerir, insan seçer; K0 `gec` ile kilitlenir; değişiklik F0'ın yeniden koşması demektir |
| Hedef | `target` (`app_store_id`, `package_name`, `repo`, `store_account`, `g0_date`, `g0_packet`) | Mod A'da `null` | F0.4 G0 kanıtı; Mod B'de zorunlu |
| İşletim | `data_mode`, `rigor`, `automation` | `manuel` / `baglanti`; `minimal`, `standard`, `full`; `automation` sabit `guided` | F0 |
| İlerleme | `phase`, `reentry_phase`, `reentry_queue`, `phases.<F>` (`status`, `started`, `finished`, `alt_workflow`, `note`) | `status`: `not_started`, `in_progress`, `done`, `skipped_documented`, `stopped` | Agent; `reentry_*` yalnız K1B onayından sonra (Bölüm 7.8) |
| Kapı | `gates.<K>` (`result`, `date`, `by`, `packet`, `criteria_hash`, `approval_quote`, `human_minutes`, `artifacts[]`, `history[]`) | `by` serbest metin, varsayılan profil `approval_gates.approver` | Agent yazar, yalnız insanın açık onayından sonra ve onay cümlesini `approval_quote`'a birebir alıntılayarak |
| Ölçüt | `criteria_source.<K>` (`file`, `sha256`, `derived_by`, `date`), `criteria[]` | B.5 | `gate.py derive`; agent yalnız `passes` ve `evidence` |
| Bütçe | `budget` (`tooling`, `legal_registration`, `ad_spend`, `caps_approved`, `events[]`) | B.6 | Tavanlar F0'da insan; olaylar agent |
| Veri | `data_connections[]` | B.3 | v2.0'da boş; bağlantı yolu G0 + G4 ile (Bölüm 17) |
| Onay ve insan adımı | `approvals[]`, `human_steps[]` (plugin) | Onay alıntısı, paket yolu ve sha256; insan adımının salt-okuma doğrulaması | `state.py record-approval`, `record-human-step`, `record-verification`; v2'deki çalışma alanı devir kaydı plugin'de yok |
| Deney | `experiments_file` | sabit `experiments.json` | Deney backlog'u ayrı dosyada (Bölüm 15.4) |
| Metrik | `agent_metrics` (`silent_fallbacks`, `unapproved_irreversible_actions`, `read_tokens_by_phase`) | tam sayı | Aylık rapor (Bölüm 4.7) |

### B.3 Tutarlılık kuralları (şemada zorunlu)

Bölüm 3.6 tutarlılık kontrolünün deterministik kısmı ve kapı kuralları şemaya `if/then` olarak yazıldı; ihlal eden dosya şemadan geçmez.

| Kural | Şemadaki karşılığı |
|---|---|
| `hybrid: true` ancak ve ancak `payer: both` | `product.allOf[0]` |
| `monetization` `iap-sub` içeriyorsa `surfaces` iOS ya da Android içerir | `product.allOf[1]` |
| `type: B` ∧ `payer: org` ∧ `monetization` içinde `iap-sub` yasak | `product.allOf[2]` |
| `type: C` ∧ `motion: sales-led` yasak | `product.allOf[3]` |
| `surfaces` `tool` içeriyorsa `tool_hosts` en az bir host | `product.allOf[4]` |
| Başka markalarla ilişkilendirilmemesi gereken markanın ses kartı başka markanın kartını göstermez | v2'de `brand.allOf[0]`; plugin'de şemada marka enum'u yok, `state.py validate` profil `brands[]` ile kontrol eder (Bölüm 21.6) |
| Mod A: `target: null`, `reentry_phase: null`, `phase ≠ F1-B` | kök `allOf[0]` |
| Mod B: `target` nesne, `phase ≠ F1-A` | kök `allOf[1]` |
| `data_mode: baglanti` ve faz F0, F1-B dışında ise en az bir `read_only_verified: true` bağlantı | kök `allOf[2]` |
| K0 `gec` ise `budget.caps_approved` dolu; o zaman üç kova tavanı sayı | kök `allOf[3]`, `budget.allOf[0]` |
| `passes: true` ise `evidence.assessment: PASS` | `criterion.allOf[0]` |
| `automation` yalnız `guided` | `const` |

Şemaya yazılmayan kontroller TK script'inde kalır: TK-Y2 ve TK-Y7 (mobil yüzey var ve `product.surface_rationale` boş), `type: T` ∧ `payer: self` ∧ `motion ≠ self-serve` uyarısı ve `F0/00-sinif.md` beyanına dayanan TK-U3 (`scripts/tk_check.py`).

### B.4 Yazma yetkisi

| Alan | Agent | Script | İnsan |
|---|---|---|---|
| Sınıf, hedef, işletim | Öneri ve taslak (F0) | TK kontrolü | Seçim ve K0 onayı |
| `phases`, `phase`, `agent_metrics` | Yazar | | |
| `approvals[]`, `human_steps[]` | Yalnız açık onaydan sonra, onay alıntısıyla | `state.py record-approval`, `record-human-step` | Onay ve insan adımı |
| `reentry_phase`, `reentry_queue` | K1B onayından sonra yazar | | K1B kararı |
| `gates.<K>` | Yalnız onaydan sonra, `approval_quote` ile | | Karar |
| `criteria_source`, `criteria[].{id, gate, dal, text, tip, olcum, on_kosul}` | Yazamaz, silemez, ekleyemez | `gate.py derive` | `gates/K*.yaml` değişikliği (sürüm notuyla) |
| `criteria[].passes`, `criteria[].evidence` | Yazar | | Kapıda kontrol eder |
| `budget.*` tavanları, `caps_approved` | Yazamaz | | F0'da girer |
| `budget.events[]` | Yazar (onay paketi yoluyla) | | Ödemeyi yapar |
| `data_connections[]` | G0 + G4 sonrası yazar | Doğrulama (`whoami`, yazma denemesi) | G0, G4 |

v2 tasarımında hook ile zorunlu kılma önerisi vardı: `state.json`'a yazan araç çağrısında PreToolUse hook'u `criteria[]` içinde `passes` ve `evidence` dışındaki farkları ve `gates.<K>` eklemesini (`approval_quote` yoksa) reddedecekti (sentez; Bölüm 4.4). Plugin hook taşımaz: koruma `state.py` geçiş kurallarıyla (onay alıntısı olmadan `gec` reddi, kapı paketi hash kontrolü) sağlanır; onay alıntısının gerçekten kullanıcıdan geldiği kalan risktir.

### B.5 Ölçüt bütünlüğü akışı

1. `gate.py derive`, fazın kapı dosyasını (`.appbuilder/gates/K<n>.yaml`) okur, ölçütleri `criteria[]`'ye `passes: null`, `evidence: null` ile ekler ve dosyanın sha256'sını `criteria_source.K<n>`'e yazar. Yalnız app'in dalına (`product.type`) ve moduna uygulanan ölçütler türetilir: v2 gruplarıyla `ortak` + dal grubu, Mod B'de ek olarak `mod_B`, `kosullu` ölçüt koşulu sağlanırsa (plugin'de ölçütün `dal`, `mod` ve `kosul` alanları) (örnekte C ve Mod A için K2'nin 9 ölçütünden 6'sı). → doğrula: `criteria[]`'de o kapının kimlik kümesi, kapı dosyasının dal ve moda göre süzülmüş kümesine eşit.
2. Agent adım çıktısı üretince ilgili ölçüte `passes` ve `evidence: {assessment, ref, date, note?}` yazar. `assessment` dört değerlidir (`PASS`, `CONCERNS`, `NOT_ASSESSED`, `FAIL`); `passes` yalnız `PASS`'ta `true`. → doğrula: şema `passes: true` ∧ `assessment ≠ PASS` durumunu reddeder.
3. Kapı paketi hazırlanırken kapı dosyasının güncel hash'i `criteria_source.K<n>.sha256` ile karşılaştırılır; uyuşmazlıkta kapı sonucu `netleştir` olur (RT 11). Onaylı artefaktlar `gates.<K>.artifacts[]`'e yol ve sha256 ile yazılır; sonraki fazın hazırlığı bunları yeniden hesaplar (Bölüm 4.1). → doğrula: paketteki hash satırı.
4. Kapı kararı `gates.<K>`'ya yazılınca o kapının ölçütleri arşivlenir (paket dosyasında kalır) ve sonraki kapının ölçütleri türetilir. Önceki kararlar `history[]`'de tutulur.

### B.6 Bütçe bloğu

| Alan | Değer | Kural |
|---|---|---|
| `tooling.counts_to_global_cap` | sabit `true` | Global aylık tavana (profil `budget.cap_usd`) sayılır; kayıt yeri global harcama defteri (`appbuilder.budget.record_command` ya da `budget.commands.record`), `item` alanı `tooling.item_prefix` (`<slug>: `) ile başlar; çift sayım olmaması için tooling olayı `events[]`'e yazılmaz |
| `tooling.monthly_usd` | sayı ya da `null` | App payı; F0'da insan girer |
| `legal_registration` | `counts_to_global_cap: false`, `one_time_usd`, `approval: "onay paketi"` | Trademark, geliştirici hesapları; her ödeme onay paketi ve `UYARI (geri dönüşsüz)` |
| `ad_spend` | `counts_to_global_cap: false`, `monthly_cap_usd`, `weekly_limit_usd`, `always_ask: true` | Agent bütçe değiştirmez; platform export'u F9'da mutabakat |
| `caps_approved` | `{by: onaylayan, date, packet}` ya da `null` | K0 `gec` için zorunlu (B.3) |
| `events[]` | `{date, bucket, amount_usd, item, approval, source, by}` | `bucket` yalnız `legal_registration` ya da `ad_spend`; `source`: `estimate`, `invoice`, `platform_export` |

Global harcama defterine reklam ve hukuki kategori eklemek kalıcı yapılandırmadır ve onay paketiyle (G4) yapılır; o zamana kadar bu iki kova yalnız `state.json`'da tutulur (Bölüm 4.8).

### B.7 Örnek: `ornek-app`

v2 tasarım örneği hayali bir C app'idir (plugin testleri aynı rolde kurgusal `acme-sleep` fixture'ını kullanır): Mod A, `surfaces: [ios]`, `monetization: [iap-sub]`, `acv_band: aylik-lt50`, `habit`, `markets: [TR, EU]`, `locales: [tr, en]`, `brand.entity: yeni` (ses kartı henüz onaysız), rigor `minimal`. F0 ve F1-A bitti (K0, K1A `gec`; K1A bir kez `netlestir` görmüş), F2 hazırlıkta; K2'nin altı ölçütü türetilmiş, biri PASS, biri CONCERNS, dördü değerlendirilmemiş. Kova tavanları (40 / 600 / 300 ve 75 USD) ve tüm sha256 değerleri hayalidir, öneri değildir.

### B.8 Sürüm geçişi

| Değişiklik | Sürüm | Geçiş |
|---|---|---|
| Yeni opsiyonel alan | `2.x` küçük artış | Eski dosyalar geçerli kalır |
| Zorunlu alan, enum değeri silme, anlam değişikliği | `3.0` | Geçiş script'i önce kuru çalışır (yeni ve değişen alan sayısı), onay paketiyle uygulanır; eski dosya `trash` değil sürüm etiketiyle saklanır |
| Kapı dosyası (`gates/K*.yaml`) değişikliği | Şema sürümü değişmez | Açık kapılarda hash uyuşmazlığı `netleştir` üretir; ölçütler yeniden türetilir |

### B.9 Doğrulama kanıtı (v2 tasarım turu, 14 Ekim 2026)

Tasarım turunda ortamda `jsonschema` Python modülü yoktu. Şemanın kullandığı anahtar kelimeleri (`type`, `properties`, `required`, `additionalProperties`, `enum`, `const`, `pattern`, `$ref`, `allOf`, `anyOf`, `oneOf`, `not`, `if/then/else`, `contains`, `propertyNames`, `minItems`, `uniqueItems`, `minimum`) uygulayan geçici bir doğrulayıcı yazıldı; tam draft 2020-12 doğrulayıcısıyla kontrol yapılmadı (doğrulanmadı).

| Kontrol | Sonuç |
|---|---|
| `json.load` ile iki dosyanın ayrıştırılması | Geçti |
| `state.example.json` şemaya karşı | Geçerli, hata 0 |
| v2 bütünlük düzenlemesi: şemaya `product.persona`, `product.surface_rationale`, `product.acv_band`, kök `locales` eklendi; `monetization` liste oldu, `web-sub` eklendi; `allOf[1]` ve `allOf[2]` `contains` ile yeniden yazıldı. Örnek bu alanlarla güncellendi | Yalnız anahtar ve enum düzeyinde script ile kontrol edildi; tam doğrulayıcı ve 22 negatif test yeniden koşturulmadı (doğrulanmadı) |
| Negatif test (düzenleme öncesi): örnek 22 biçimde bozuldu (payer/hybrid uyuşmazlığı iki yönde, web'de iap-sub, C + sales-led, B + org + iap-sub, host'suz tool yüzeyi, `autonomous`, `yalitilmis_kapsam: true`, Mod A'da yeniden giriş, Mod B'de hedef yok, K0 geçtiği halde tavan onayı yok, onaylı tavanda `null`, `events[]`'te tooling, CONCERNS iken `passes: true`, `olcum.pencere` eksik, kapı kararını agent yazmış, onay alıntısı yok, bağlantıda secret değeri, ISO tarih (v2 deseni; plugin şemasında tarih ISO'dur), eski `K1` kapısı, ilişkilendirilmemesi gereken markada başka markanın ses kartı, bağlantısız `baglanti` modu) | 22/22 reddedildi |

Plugin şemasının testleri `tests/test_appbuilder_state.py` içindedir (geçiş kuralları, onay alıntısı, rework, `taslak` faz uyarısı); bu tablo v2 tasarım turunun kanıtıdır.

