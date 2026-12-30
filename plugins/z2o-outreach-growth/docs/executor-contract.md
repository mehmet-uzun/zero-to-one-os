# z2o-outreach-growth executor sözleşmesi

Bu belge `scripts/sq_exec.py` ortak sözleşmesini ve altı executor'ü (`composio_rest`, `youtube_direct`, `linkedin_direct`, `tiktok_direct`, `manual`, `fake`) anlatır. Kod ile belge çelişirse testler (`tests/test_am_social_exec.py`, `tests/test_am_social_exec_platforms.py`) belirleyicidir; belge güncellenir. Durum geçişleri `docs/state-machine.md` içindedir.

## Sorumluluk sınırı

- Defteri (ledger) yalnız worker yazar. Executor olay döndürür (`outcome`), defter satırı yazmaz.
- Platformun verdiği kimlikler (TikTok `publish_id`, Instagram `creation_id`, YouTube `upload_url_sha`, LinkedIn `media_urns`) verildiği an `ctx.note({...})` ile worker'a iletilir; worker bunu hemen deftere `ids_noted` bilgi satırı olarak yazar (zincirli, F_FULLFSYNC, `ledger.lock` altında). Sonraki tick'lerde `snap.ids` yalnız defterden (ids_noted ve sonuç satırlarındaki kimlikler) kurulur; yan dosya yoktur.
- Ağ yalnız `sq_http.py` üzerinden çıkar (urllib, executor başına host izin listesi; Composio Files API'nin presigned yükleme adresi için ayrı, executor kapsamlı bir yükleme host kümesi). `urllib` yalnız `sq_http.py` içinde import edilir; diğer modüller `sq_http.quote` ve `sq_http.urlencode` kullanır.
- Kimlikler `sq_secrets.py` ile Keychain'den okunur: servis adı `z2o-outreach-growth.<platform>` (`composio`, `youtube`, `linkedin`, `tiktok`, `mediahost`), hesap adı birim takma adıdır. İstisna `composio`: hesap adı Composio proje adıdır (varsayılan `z2o-outreach-growth`), alan `api_key`.

## Arayüz

| Yöntem | Kural |
|---|---|
| `render(unit)` | Saf ve deterministiktir. `{sent_fields, fields_sent, payload}` döner, birimi değiştirmez. Gönderilmeyen bir seçenek `RenderError(option_not_sent)` verir. |
| `steps(unit)` | Spec'teki `[{name, kind}]`; `kind` stage, mutation ya da post_mutation. |
| `preflight(snap)` | Salt okumadır. `ok`, `preflight_fail`, `rate_wait`, `quota_wait`, `pending_cap` ya da `stale` döner. |
| `begin(snap)` | Mutasyon sınırından önceki yan etkisiz iş (YouTube resumable oturumu, TikTok foto için medya host). |
| `stage(snap)` | Tekrar edilebilir, gönderi yaratmaz (Instagram container + poll, LinkedIn initializeUpload + PUT). `staged` döner. |
| `execute(snap, prep)` | Tam bir mutasyon. Otomatik tekrar yoktur. `published`, `scheduled_remote`, `inbox_delivered`, `container_created`, `failed`, `pending_cap` ya da `unconfirmed` döner. |
| `readback(snap, res)` | Salt okumadır; spec normalize ile eşleştirir. `readback_match`, `possible_match` ya da kanıtlı `published` / `failed` / `inbox_delivered` döner. `res` sonraki tick'lerde `{event: unconfirmed ya da scheduled_remote, ref, ids}` biçimindedir. |
| `recent_posts(account, alias, since_epoch)` | İsteğe bağlı, salt okuma. Kayıtsız gönderi taraması için `[{ref, url, at}]` döner; liste yoksa `None`. queue/ altına yazmaz, mutasyon saymaz. |
| `post_mutation(snap, res)` | Durumu değiştirmez; hata `post_step_failed` olur, ikinci mutasyon tetiklemez. |
| `classify(resp, phase, step)` | Önce spec errors tablosu, sonra HTTP yedeği (`sq_specs.classify_error`). |

## Yayın sırası (`publish_unit`)

1. `preflight` (salt okuma). `ok` değilse dur; `attempting` yazılmaz.
2. `begin` (yan etkisiz). Kota ya da hız sınırı burada `quota_wait` / `rate_wait` olur, `attempting` yazılmaz.
3. `on_attempting(snap, ids)`: worker `attempting` ve `inflight` kaydını F_FULLFSYNC ile yazar. Hata verirse hiçbir şey gönderilmez.
4. `execute`: tek mutasyon. Bir istisna `unconfirmed` olur.
5. `unconfirmed` ise `readback`.
6. `published`, `scheduled_remote` ya da `readback_match` ise `post_mutation` adımları.
7. Sonuç belliyse (`published`, `scheduled_remote`, `inbox_delivered`, `failed`, `readback_match`) medya host kopyaları silinir.

`manual` executor bu sıranın 3-7 adımlarını atlar: `approved -> needs_manual`, `attempting` yoktur. `stage_unit` ayrı tick'te koşar ve hiçbir zaman `attempting` yazmaz. `readback_unit` sonraki tick'lerde salt okuma uzlaştırmasıdır.

## Sınıflandırma

1. Spec errors tablosunda en özel eşleşme kazanır; mutasyon sonrasında `post_class` uygulanır.
2. Eşleşme yoksa: 401 auth, mutasyon öncesi 429 rate_wait, gerisi unknown.
3. Mutasyon öncesi: rate veya kota `rate_wait` / `quota_wait` (reason ya da kod 'quota' içeriyorsa quota), pending_cap `pending_cap`, diğer her sorun `preflight_fail` (auth ise `class: auth`, worker hesabı bloklar).
4. Mutasyon sonrası: olay `attempting` durumundan yasal değilse `unconfirmed` olur. `duplicate_suspect` önce `unconfirmed` olur, readback karar verir. TikTok init'inin açık `spam_risk_too_many_pending_share` reddi `pending_cap` olur (çekirdek `attempting -> pending_cap` geçişi; hesap bloklanmaz). Mutasyon bütçesi harcandığı için birim kendiliğinden yeniden denenmez: kişi hiçbir şeyin oluşmadığını doğrulayıp imzalı `retry --verified-not-published` verirse bütçe 1 artar ve birim `approved` olur (271026), vermezse pencere bitince `missed` olur.

`err` alanı en çok 120 ASCII karakterdir; token benzeri dizgiler maskelenir. Outcome gövde (metin, caption) taşımaz.

## Readback eşleşmesi

`match_readback` gönderilen ana alanı (spec `text.primary`) ve platformdan okunan metni aynı spec normalize kurallarıyla sadeleştirir. Yazar, 48 saatlik pencere ve medya eşleşip metin eşleşirse `readback_match`, metin eşleşmezse `possible_match` (retry engeli) döner. Kanıt yoksa sonuç yoktur ve birim `unconfirmed` kalır. TikTok inbox modunda metin readback'i yoktur.

## Snapshot okuma

`load_snapshot(state_dir, approval_id, accounts)` ve worker aynı okuyucuyu kullanır: `sq_snapshot.load` (payload.json `{v: 2, unit, exec_unit, choice, binding_sha256}` + binding.json) ve `sq_snapshot.problems`. `snap.unit` her zaman `exec_unit`'tir; medya yolu `queue/<approval_id>/media/<sha>.<ext>` (uzantı gelen kutusu yolundan, yoksa `ext`, yoksa `format`). Bozuk ya da eski biçim `ExecError` (`payload_invalid`, `payload_unreadable`, `binding_unreadable`), binding ile tutarsız snapshot `SnapshotChanged` (`snapshot_changed`, problems listesiyle) verir; `render` alt komutu ikisinde de çıkış 2 ile hata yazar.

## Kayıtsız gönderi taraması (`recent_posts`)

| Executor | Kaynak | Not |
|---|---|---|
| composio_rest | pinli `readback.list` aracı (yoksa `None`) | önce araç pini denetlenir (her adımın sürümü, 64 hex `tool_pin_sha256`, `schemas/<alias>.json` ile yeniden hesaplama); eksik ya da uyumsuzsa `Refused`, HTTP çağrısı yapılmaz. url: `permalink_url` ya da `permalink` (yalnız https). |
| youtube_direct | channels (mine) + uploads playlistItems (25) + videos | kanal kimliği hesapla uyuşmazsa `Refused`. url `https://www.youtube.com/watch?v=<id>`. |
| linkedin_direct | `posts?author=<org>&q=author&count=20` | kişisel profil yazarı ağdan önce `Refused`; çağrı CallBudget'a sayılır, bütçe bittiyse `None`. url `https://www.linkedin.com/feed/update/<urn>/`. |
| tiktok_direct | `video/list/?fields=id,create_time,share_url` | `video.list` kapsamı gerekir (sq_scan denetler); hata kodu `ExecError(scan_failed)`. |
| fake | senaryo `recent` | testler için. |

`since_epoch`'tan eski gönderiler listeye girmez. Tarama yalnız okur; bulunan kayıtsız gönderi bir `unledgered_post` defter satırı ve alarm olur, imzalı `resolve --external <ref>` kapatır.

## composio_rest (facebook_page, instagram_business)

- Composio REST v3.1: `https://backend.composio.dev/api/v3.1`, yalnız `sq_http` üzerinden. Proje anahtarı `x-api-key` başlığındadır; hiçbir gövdeye, outcome'a ya da log'a girmez. Composio CLI kullanılmaz (CLI 0.4.5 `COMPOSIO_API_KEY`'i yok sayıyor, 291026 ölçümü, `docs/faz0-olcum.md`). Eski `composio_cli` adı kayıtlı değildir; o adı taşıyan satır `unknown_executor` ile reddedilir.
- Yürütme: `POST /tools/execute/{SLUG}`, gövde tam olarak `{connected_account_id, version, arguments}` (hesapta `user_id` varsa o da). `version` hesabın `tool_versions[adım]` pinidir, `latest` kabul edilmez. Otomatik tekrar yoktur; mutasyon POST'tan hemen önce işaretlenir. Yanıt en çok 1 MiB okunur.
- Hesap satırı düz alanlar taşır: `connected_account_id`, `project`, `toolkit`, `tools`, `tool_versions`, `tool_pin_sha256`, `timeout_s` (varsayılan 120), `poll_max_s`, isteğe bağlı `user_id`. İç içe `composio` bölümü okunmaz, varsa `composio_section_unsupported`; `toolkit` platformun toolkit'i olmalı (`facebook`, `instagram`), değilse `toolkit_unpinned`. `tool_pin_sha256 = sha256(kanonik {api: "v3.1", tools: {adım: {slug, version, input_sha256}}})`; `input_sha256` pinli `input_parameters` şemasının kanonik sha256'sıdır.
- Pin denetimi (HTTP'den önce): pinli her adımın sürümü olmalı (yoksa `tool_version_unpinned`), `tool_pin_sha256` 64 hex olmalı, satırdaki `tools` ve `tool_versions` ile pin dosyasının `input_sha256`'sından yeniden hesaplanan değere, pin dosyasındaki değere ve (probe ve tarama dışında) imzalı binding'deki değere eşit olmalı; pin dosyasının `connected_account_id`, `project` ve `toolkit` alanları satırla aynı olmalı; değilse ya da pin dosyası yoksa `stale` (`tool_pin_missing` ya da `tool_pin_mismatch`), sıfır çağrı.
- Preflight: `GET /connected_accounts/{ca}`; `id == ca`, `status == ACTIVE`, `is_disabled == false`, `toolkit.slug == toolkit` beklenir. 401/403 auth (gövde JSON olmasa da), 429 `rate_wait` (`Retry-After`), diğerleri `preflight_fail`.
- Sonuç: yalnız 2xx, `successful: true` ve `error: null` başarıdır. `successful: false` gövdesinden Graph kodu çıkarılırsa spec tablosuyla sınıflanır, çıkarılamazsa mutasyon sonrasında `unconfirmed`. 2xx dışı Composio hata nesnesindeki `error.code` Composio'nun kendi kodudur, sınıflandırmaya verilmez: mutasyon öncesi `preflight_fail` (429 `rate_wait`), sonrası `unconfirmed` ve readback karar verir. Zaman aşımı, ağ hatası ya da kesik gövde aynı kurala uyar.
- Slug'lar hesap ayarındaki `tools` eşlemesinden gelir; eksik slug `tool_unpinned` ile preflight'ta durur. Pinleme kişinin pin yardımcısıyla yapılır (`GET /tools/{slug}`, `?version=` ile teyit, deprecated araç ancak açık izinle) ve `schemas/<alias>.json` (v2) yazılır; approve bu dosyanın `pinned_at` değeri 7 günden eskiyse onayı reddeder (`schema_pin_stale`).
- Instagram medyası Composio Files API ile executor içinde yüklenir: `POST /files/upload/request` `{toolkit_slug, tool_slug, filename, mimetype, md5}`, dönen presigned adrese tek `PUT` (anahtar başlığı yok, yönlendirme izlenmez, Azure'da `x-ms-blob-type: BlockBlob`), sonra argüman `image_file` ya da `video_file` = `{name, mimetype, s3key}`. Yalnız pin dosyasının `file_fields[adım]` listesindeki alan kullanılır; yoksa `file_upload_unproven`. Spec `fields_sent` bu alanları (`image_file`, `video_file`) listeler. Presigned host `sq_http.UPLOAD_HOSTS` kümesinde olmalıdır (`storage.composio.dev`, tek etiketli `*.s3.amazonaws.com`, `*.s3.<bölge>.amazonaws.com`, `*.blob.core.windows.net`); değilse `upload_host_not_allowed`, PUT yok. Boyut spec `max_bytes` ile sınırlıdır (`upload_too_large`). Dosya adı medya sha'sından üretilir; yerel yol hiçbir istek gövdesine girmez. Medya host (R2) Instagram için kullanılmaz.
- Facebook: metin ve link gönderisi desteklenir. Foto, reel ve video ölçülene kadar `file_upload_unproven` ile preflight'ta durur, çağrı yapılmaz.
- Instagram: container stage'de yaratılır ve `FINISHED` olana kadar poll edilir; `creation_id` hemen `ctx.note` ile iletilir. Yayın yalnız bu `creation_id` ile yapılır; container yoksa `attempting` yazılmaz. Belirsiz yayından sonra yeni container yalnız eski container'ın `PUBLISHED` olmadığı GET ile kanıtlanınca açılır. `is_ai_generated` ve diğer açıklama alanları carousel'de yalnız ana container payload'ındadır.
- Facebook uzak zamanlama: `published: false` ve `scheduled_publish_time`; sonuç `scheduled_remote`. Attempt penceresi `lead_s = timeout_s + min_ahead_s (600) + 300` kadar önce açılır; `scheduled_at - 600 - timeout_s` geçilirse birim `missed` olur.

## youtube_direct

- `privacyStatus`, `selfDeclaredMadeForKids` ve `containsSyntheticMedia` her zaman açıkça verilir (ingest bunları öğenin `platform_options.youtube` kararlarından yalnız geçerli değerlerle `unit.options`'a koyar; eksik karar birimi geçersiz yapar); yoksa `RenderError(privacy_required | decision_missing)`. `publishAt` yalnız `private` ile ve yalnız uzak zamanlamada gönderilir.
- Resumable oturum POST'u `begin` içindedir; deftere yalnız oturum URL'sinin sha256'sı (`upload_url_sha`) girer.
- PUT parçaları aynı oturumda sürer. Zaman aşımı, ağ hatası ya da 5xx sonrası `Content-Range: bytes */<boyut>` ile durum sorulur ve onaylanan konumdan devam edilir (en çok 3 kez). Durum belirsiz kalırsa `unconfirmed` döner ve readback kanalın son yüklemelerine (başlık, kanal, 48 saat) bakar. Yeni insert yalnız imzalı retry ile olur.
- `403 quotaExceeded` mutasyon öncesi `quota_wait` (class rate_wait), sonrası `unconfirmed`. `invalid_grant` token yenilemede auth olur.
- `thumbnails.set` post_mutation adımıdır; 403 `post_step_failed` olur, birim `published` (uzak zamanlamada `scheduled_remote`) kalır.
- Uzak zamanlamalı videonun readback'i (`res.event == scheduled_remote`, `res.ref` dolu) yalnız `privacyStatus` public olunca `published` döner; video baştan var olduğu için başlık eşleşmesi kanıt sayılmaz.
- Uzak zamanlamada attempt penceresi `lead_s = timeout_s + 1800` kadar önce açılır (binding'de).

## linkedin_direct

- Yazar yalnız `urn:li:organization:N`. `urn:li:person` yazar, hedef ya da mention ağ çağrısından önce reddedilir. `linkedin_personal` için hiçbir executor yoktur.
- Başlıklar: `Linkedin-Version` spec'ten (202610), `X-Restli-Protocol-Version: 2.0.0`.
- Preflight: `organizationAcls?q=roleAssignee&state=APPROVED`, rol filtresi yok; rol kümesi istemci tarafında süzülür. Sayfa tekil organization GET ile doğrulanır. Hedef org ya da uygun rol yoksa `stale`.
- Yalnız tekil GET ve finder: `ids=List(` içeren istek `sq_http` tarafından engellenir.
- Her çağrı hesabın günlük çağrı bütçesine (`CallBudget`) sayılır; yetmezse mutasyondan önce `rate_wait`.
- `429 Retry-After` raporlanır (`retry_after_s`); mutasyon tekrar edilmez. Gönderi kimliği `x-restli-id` başlığıdır.
- Commentary render sırası: NFC ve kontrol karakteri reddi, hashtag ve mention ayrıştırma, düz metin kaçışı (`\|{}@[]()<>#*_~`), sonra `{hashtag|\#|değer}` ve `@[kaçırılmış ad](urn:li:organization:N)`. Hashtag değerinde rezerve karakter reddedilir. `render.sent_fields.commentary` varsa son hali kabul edilir; yoksa `render.text` (ve `render.mentions`, `render.hashtags`) ile `render_commentary` üretir.

## tiktok_direct

- Mutasyon sınırı init'ten öncedir: `attempting` ve `inflight` init'ten önce yazılır, `publish_id` init yanıtında hemen `ctx.note` ile iletilir.
- Inbox modu yalnız `source_info` gönderir, `post_info` yoktur; caption, hashtag ve açıklama kararları `queue/<approval_id>/handoff.md` dosyasına yazılır.
- Direct modda `privacy_level` varsayılansızdır; audit öncesi yalnız `SELF_ONLY` (`private_only_until_audit`).
- Parça sayısı `floor(boyut / parça)`, son parça kalanı alır.
- Belirsizlikte yeniden init yapılmaz; `status/fetch` sorulur: `PUBLISH_COMPLETE` `published`, `FAILED` kanıtlı `failed`, `SEND_TO_USER_INBOX` `inbox_delivered` (çekirdek `unconfirmed -> inbox_delivered`). Kayıtlı `publish_id` varken yeni init yalnız imzalı retry ile (`retry_verified`).
- Inbox modunda `unit.options` boş kalır; açıklama kararları yalnız handoff metnindedir.
- Bekleyen share sayısı sınırdaysa (24 saatte 5) init yapılmaz, `pending_cap` döner. Filigran ya da promosyon metni eklenmez.

## manual

- `queue/<approval_id>/handoff.md` (0600, Bölge B) yazılır, içerik köküne (Bölge A) yazılmaz, ağ yoktur. Sonuç `needs_manual`; kapanış imzalı `resolve --published <url>` ile yapılır.

## fake

- Testler ve `tick --dry-run` için senaryolu executor. Senaryo `account.fake` ya da `ctx.fake`: `{preflight|begin|stage|execute|readback|post: cevap ya da liste, recent: [{ref, url, at}]}`. Ağ ve dosya yoktur.

## Medya host (`sq_mediahost.py`)

- `none`: reddeder (`media_host_none`); çekilen URL gereken birim preflight'ta durur.
- `composio_upload`: URL host olarak kanıtlanmadı (Files API herkese açık URL değil `s3key` döndürür); uploader enjekte edilmeden ve `proven: true` olmadan reddeder. Instagram medyası bunun yerine composio_rest içindeki Files akışıyla gider.
- `s3_presigned`: S3 uyumlu kova (önce Cloudflare R2), stdlib SigV4 sorgu imzası, TTL 1 saat (daha uzunu reddedilir), sonuç belli olunca nesne silinir. Kova ücretlidir: önce bütçe kontrolü.

## Alt komutlar (`social_queue.py` bağlar)

| Fonksiyon | İş |
|---|---|
| `cmd_render(args, ctx)` | Snapshot'tan saf render: `fields_sent`, `sent_fields`, adımlar. Ağ yok. |
| `cmd_probe(args, ctx)` | Etkin hesaplar için salt okuma preflight; mutasyon sayısı 0 değilse çıkış 3. |
| `cmd_refresh(args, ctx)` | Doğrudan executor'ler için token yenileme; gönderi yapmaz. |

`ctx` (`sq_exec.Ctx`): `state_dir`, `clock`, `secrets`, `transport`, `runner`, `media_host`, `registry`, `note`, `budgets`. `ctx.http(executor, extra_hosts, timeout_s, max_body)` istemciyi kurar.

## Doğrulanmayanlar

- Composio REST canlı ölçülmedi: `ak_` proje anahtarının `x-api-key` olarak kabulü, başka projenin `ca_` kimliğine verilen yanıt (404 ya da 403), araç hatasının biçimi (200 `successful: false` ya da 4xx/5xx) ve Graph kodunun yeri, sürüm biçimi, `user_id` gerekliliği, presigned yükleme hostu, `s3key` ömrü ve MD5 tekilleştirme yanıtı (doğrulanmadı).
- Facebook foto `source` ve video `file` alanlarının `file_uploadable` olup olmadığı ve `container.poll` için deprecated olmayan bir Instagram slug'ı (doğrulanmadı).
- Instagram ve Facebook readback alanları (`message`, `caption`, `created_time`, `timestamp`) ve Meta'nın boşluk sadeleştirmesi pilot fixture'ıyla doğrulanacak.
- LinkedIn video yükleme ve `DUPLICATE_POST` kodu canlı doğrulanmadı.
- TikTok foto (`PULL_FROM_URL`) ve medya host yolu canlı doğrulanmadı.
- YouTube `publishAt` kaldırma (unschedule) bu modülde yok; unschedule kartının sahibi uygular.
