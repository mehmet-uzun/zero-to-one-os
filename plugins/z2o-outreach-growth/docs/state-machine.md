# z2o-outreach-growth durum makinesi

Bu belge `scripts/sq_core.py` modülünün uyguladığı geçiş tablosunu, değişmezleri, çift yayın ve iptal kurallarını, defter biçimini ve yazma izinlerini anlatır. Kod ile belge çelişirse kod testleri (`tests/test_am_social_core.py`) belirleyicidir; belge güncellenir.

Durum hiçbir dosyada saklanmaz. `sq_core.fold(approvals, ledger, requests, bindings, units, now, verify, strict)` her seferinde `approvals.jsonl`, `ledger.jsonl` ve `requests/*.json` içeriğinden hesaplar. Fold saftır: dosya okumaz, yazmaz, girdisini değiştirmez. Gerçek fold yalnız runtime'da (tick, worker, onay sunucusu) koşar; ajan alt komutları yalnız `public/` kopyalarını okur.

Oynatma sırası (271026): her dosya kendi ekleme sırasıyla (satır sırası, yani `seq`) oynatılır; `approvals.jsonl` ve `ledger.jsonl` akışları `heapq.merge` ile `ts` (onayda `approved_at`) üzerinden birleştirilir, eşitlikte önce `approvals.jsonl` gelir. Bir dosyanın içi asla zamana göre yeniden sıralanmaz. Neden: zaman damgası `ledger.lock` alınmadan önce okunur, bu yüzden aynı dosyada `ts` sırası ekleme sırasından farklı olabilir (bir saniyelik saat geri adımı, kilit beklemesi). Duvar saatine göre sıralama, eklendiği an yasal olan satırları yasa dışı geçiş gibi oynatıyordu; her anomali tick'i ve worker'ı durdurduğu ve her tick yeni neden yazdığı için imzalı `resume` de kuyruğu açamıyordu.

## Durumlar

| Durum | Anlamı | Terminal |
|---|---|---|
| received | Gelen kutusunda, doğrulanmadı | hayır |
| invalid | Şema, spec, politika REFUSE, isolated kök ya da linkedin_personal | evet |
| valid | Doğrulandı | hayır |
| cooldown | ingest + 600 sn dolmadı | hayır |
| awaiting_approval | İnsan imzası bekleniyor | hayır |
| approved | Geçerli WebAuthn ya da sshsig imzası var | hayır |
| superseded | Olaysız onay, aynı birim için yeni onayla değiştirildi | evet |
| staged | Yan etkisiz stage adımı yapıldı (LinkedIn upload, IG container) | hayır |
| preflight_wait, quota_wait, rate_wait | Mutasyon öncesi bekleme; sonraki tick yeniden dener | hayır |
| pending_cap | TikTok bekleyen share sınırı; hesap bloklanmaz | hayır |
| attempting | Mutasyon başladı (inflight ve satır F_FULLFSYNC ile yazıldı) | hayır |
| container_created | IG container oluştu; yayın aynı creation_id ile | hayır |
| published | Platformda yayında | evet |
| scheduled_remote | FB scheduled_publish_time ya da YouTube private + publishAt | hayır |
| held_remote | İmzalı unschedule sonrası uzak zamanlama kaldırıldı, geri alınabilir | hayır |
| needs_remote_delete | İmzalı remote-delete kartı var, silme bekliyor | hayır |
| inbox_delivered | TikTok inbox teslimi; kapanış insan resolve ile | hayır |
| needs_manual | manual executor; insan yayınlar ve resolve eder | hayır |
| unconfirmed | Sonuç belirsiz (timeout, 5xx, bilinmeyen kod, torn tail, kalmış inflight) | hayır |
| possible_match | Yazar, pencere ve medya eşleşti, metin eşleşmedi; insan doğrulaması gerekir | hayır |
| failed | rejected ya da auth sınıfı | evet |
| closed_not_published | İnsan imzasıyla yayınlanmadığı doğrulandı | evet |
| cancelled | İstek ya da insanla iptal | evet |
| missed | now > not_after - timeout_s | evet |
| stale | Snapshot, imza, nonce, bin sha, manifest, trust, hedef, machine_id, state_dir, cli, spec ya da isolation farkı | evet |

Terminal durumdan çıkış yalnız iki yoldan olur: `failed` ve `closed_not_published` için imzalı `retry_verified_not_published` (yeniden `approved`), `published` için durumu değiştirmeyen `post_step_failed`. Aynı iki olay terminal olmayan iki durumda da geçerlidir (271026): mutasyon bütçesi harcanmış `pending_cap` için imzalı `retry_verified_not_published` (yeniden `approved`, bütçe 1 artar) ve `scheduled_remote` için durumu değiştirmeyen `post_step_failed` (ör. uzak zamanlamalı YouTube yüklemesinden sonra `thumbnails.set` 403).

## Geçiş tablosu

`PRE` = approved, staged, preflight_wait, quota_wait, rate_wait, pending_cap (yan etkisiz durumlar).

| Kaynak | Olay | Hedef | Koşul |
|---|---|---|---|
| received | invalid | invalid | ingest doğrulaması |
| received | valid | valid | ingest doğrulaması |
| valid | cooldown | cooldown | approvable_after = ingested_at + 600 |
| cooldown | cooldown_elapsed | awaiting_approval | now >= approvable_after |
| awaiting_approval | approve | approved | geçerli imza ve onay önkoşulları |
| awaiting_approval | reject | cancelled | imzalı reject |
| approved | supersede | superseded | onayın hiç ledger olayı yok |
| PRE | cancelled, revoke | cancelled | istek ya da imzalı revoke |
| PRE | stale | stale | binding ya da runtime farkı |
| PRE | missed | missed | now > not_after - timeout_s |
| PRE | preflight_fail | preflight_wait | attempting yazılmaz |
| PRE | quota_wait, rate_wait, pending_cap | aynı ad | attempting yazılmaz |
| PRE | staged | staged | yan etkisiz, tekrar edilebilir |
| PRE | attempting | attempting | koruma: idem_key mutasyonu ve bütçe |
| PRE | needs_manual | needs_manual | manual executor |
| attempting | published | published | ana mutasyon ok + ref |
| attempting | scheduled_remote | scheduled_remote | FB ya da YouTube uzak zamanlama |
| attempting | inbox_delivered | inbox_delivered | TikTok inbox |
| attempting | container_created | container_created | IG |
| attempting | failed | failed | hata tablosunda rejected ya da auth |
| attempting | unconfirmed | unconfirmed | belirsiz sonuç |
| attempting | rate_wait, quota_wait | unconfirmed | mutasyon başladıktan sonra gelen rate ya da quota belirsizdir |
| attempting | pending_cap | pending_cap | TikTok init açık `spam_risk_too_many_pending_share` koduyla reddetti, publish_id yok; mutasyon bütçesi harcandı, yalnız imzalı `retry --verified-not-published` yeniden açar, yoksa pencere bitince `missed` |
| container_created | attempting | attempting | yayın adımı, aynı creation_id; yeni mutasyon sayılmaz |
| container_created | cancelled, revoke, missed, stale, failed, unconfirmed | ilgili | container yayın değildir |
| unconfirmed | readback_match, published | published | normalize eşleşme ya da TikTok PUBLISH_COMPLETE |
| unconfirmed | possible_match | possible_match | metin eşleşmedi |
| unconfirmed | failed | failed | platform kanıtı (TikTok FAILED) |
| unconfirmed | inbox_delivered | inbox_delivered | belirsiz yüklemeden sonra TikTok status/fetch SEND_TO_USER_INBOX |
| unconfirmed, possible_match, inbox_delivered, needs_manual | resolve_published | published | insan imzası |
| unconfirmed, possible_match, inbox_delivered, needs_manual | resolve_not_published | closed_not_published | insan imzası |
| inbox_delivered | published | published | status fetch |
| needs_manual | cancelled, revoke | cancelled | insan vazgeçti |
| scheduled_remote | published, readback_match | published | zamanında readback |
| scheduled_remote | unschedule | scheduled_remote | imzalı kart; yalnız yetki işaretler |
| scheduled_remote | unscheduled, held_remote | held_remote | koruma: imzalı unschedule var |
| held_remote | remote_delete | held_remote | imzalı kart; geri dönüşsüz silmeye yetki |
| held_remote | needs_remote_delete | needs_remote_delete | koruma: imzalı remote_delete var |
| needs_remote_delete | cancelled | cancelled | silme yapıldı |
| published | post_step_failed | published | thumbnail gibi adım; yeni mutasyon yok |
| scheduled_remote | post_step_failed | scheduled_remote | uzak zamanlamalı yüklemeden sonraki adım (YouTube `thumbnails.set`); yeni mutasyon yok |
| failed, closed_not_published, pending_cap | retry_verified_not_published | approved | imzalı retry; mutasyon bütçesi 1 artar. `pending_cap` kaynağı 271026'da eklendi: TikTok init açık red verdiğinde hiçbir şey oluşmaz |

Bilgi olayları durumu değiştirmez: tick, probe, request_applied, request_too_late, unledgered_post, enroll_rejected, worker_stuck, ids_noted. `ids_noted` executor'ün verdiği kimliği (publish_id, creation_id, upload_url_sha, media_urns) verildiği an deftere yazar; ayrı bir yan dosya yoktur. `resume` ve `resolve_external` onay satırları birim durumuna dokunmaz; fold bunları sayar.

Tabloda olmayan her (durum, olay) çifti ve her (durum, durum) çifti `IllegalTransition` verir. Testte zorunlu örnekler: received -> published, superseded -> attempting, held_remote -> published, staged -> approved, cooldown -> approved.

### Korumalar

- `attempting` (container_created dışından): aynı idem_key'e sahip başka bir onay CONSUMED durumdaysa (attempting, container_created, unconfirmed, possible_match, inbox_delivered, scheduled_remote, held_remote, needs_remote_delete, published, needs_manual) red. Onayın mutasyon sayısı `1 + retries` değerine ulaştıysa red.
- `unscheduled` ya da `held_remote`: onayda imzalı `unschedule` satırı yoksa red.
- `needs_remote_delete`: imzalı `remote_delete` satırı yoksa red.
- Ledger satırının unit_id ya da idem_key alanı onayınkiyle uyuşmazsa red.
- Onayı olmayan ya da imzası doğrulanmayan approval_id için bilgi dışı her olay red; mutasyon olayıysa `publishes_without_valid_approval` sayacına girer.

`strict=True` (varsayılan) her ihlalde exception verir; tick bunu yakalayıp PAUSED'a geçer. `strict=False` ihlali `anomalies` listesine yazar ve satırı atlar (status raporu için).

## Değişmezler

1. idem_key (`<platform>|<target identity>|<item_id>`) başına en fazla bir mutasyon; ikincisi yalnız imzalı `retry_verified_not_published` ile.
2. Geçerli imza olmadan attempting yok. İmza doğrulaması `fold(verify=...)` ile enjekte edilir; varsayılan yalnız yapısal denetimdir (method webauthn ya da sshsig, assertion dolu, approve'da binding_sha256 dolu). İmzasız satır yok sayılır ve `ignored_rows` altında alarm konusu olur.
3. Superseded approval_id attempting'e geçemez.
4. Onay ve ledger satırları global `ledger.lock` altında yazılır (`append_chained(lock_path=...)`).
5. İstek dizini okunamazsa yürütme 0 ve PAUSED (tick sorumluluğu).
6. Torn tail yalnız newline'sız son satırdır.
7. `AM_SOCIAL_RUNNER=launchd` iken `MASTER_SOCIAL_DIR` override okunmaz; durum kökü `HOME/.claude/social` olur (`sq_core.social_dir`).
8. Doğrulayıcı kod ve çapa yalnız root sahipli yoldan okunur (runtime sorumluluğu).
9. Hesap başına aynı anda tek worker (`account_lock`).
10. TikTok'ta init sonrası ikinci init yalnız platform kanıtı (status FAILED ya da init'in açık `spam_risk_too_many_pending_share` reddi, yani `pending_cap`) ve imzalı retry ile.
11. İzinsiz geçiş yazılmaz: `append_event` satırı yazmadan önce fold durumuna karşı tablo ve korumaları denetler.

## Onay önkoşulları (`can_approve`)

Core'un denetledikleri; dönüş `{ok, reasons, supersedes}`:

| Neden | Kural |
|---|---|
| account_disabled | hesap enabled değil |
| cooldown | now < approvable_after |
| past, horizon | scheduled_at gelecekte ve en çok 21 gün sonra |
| window_short | not_after - scheduled_at >= timeout_s + 300 değil |
| idem_open | aynı idem_key ya da unit_id için olaylı açık onay var (attempting, unconfirmed, needs_manual dahil) |
| idem_published | aynı idem_key yayınlandı |
| duplicate_content | aynı hesapta son 30 günde aynı content_sha256 (published ya da açık onay); allow_duplicate ile geçer |
| duplicate_text | metin en az 40 karakter, text_sha256 aynı ve aday medyasızsa ya da medya aynıysa; allow_duplicate ile geçer |
| prior_cancel_ack | birim ya da idem_key için önceki iptal ya da bekleyen cancel isteği varsa ack_prior_cancel gerekir |
| possible_duplicate_ack | önceki onay failed, closed_not_published ya da unconfirmed/possible_match'ten geçtiyse ack_possible_duplicate gerekir |
| spacing | aynı hesabın açık onaylarıyla min_spacing_min uyumu |

Olaysız `approved` onay engel değildir; `supersedes` listesine girer ve yeni onay yazıldığında fold onu `superseded` yapar. Spec hatası, politika REFUSE, şema pin tazeliği ve guard durumu çağıranın (sq_approve) denetimidir.

Toplu onay (`check_batch`): tek item_id, en fazla 5 birim, her hesabın en az bir tekli (list_sha256 olmayan) onayı mutasyona ulaşmış ya da `published` olmuş olmalı (`batch_account_unproven`); mutasyona hiç ulaşmamış tekli onay (yalnız imzalı, yürütülmeden iptal edilmiş ya da bayatlamış) ve reject kartı kanıt sayılmaz (271026). Ayrıca her birim `can_approve`'dan geçer.

## Mutasyon kapısı (`can_attempt`)

Durum ATTEMPTABLE (PRE ya da container_created), PAUSED değil, `scheduled_at - max(60, lead_s) <= now <= not_after - timeout_s`, idem_key korumaları geçiyor. `lead_s` binding'den gelir (aşağıda formül); yerel yayında 0'dır. Hesap kilidi, daily_cap, spacing, inflight ve istek tekrar kontrolü worker'ındır.

## Pencere ve öne alma formülleri

Binding v2 onay anında `lead_s` taşır (`sq_snapshot.lead_s`):

| Durum | lead_s |
|---|---|
| `schedule_mode` local, ya da platformun yerel zamanlaması yok (IG, TikTok, LinkedIn) | 0 |
| YouTube remote (private + publishAt) | `timeout_s + max(min_ahead_s + 300, 1800)`: yükleme tahmini artı 30 dk |
| Facebook remote (scheduled_publish_time) | `timeout_s + max(min_ahead_s + 300, 0)`: en az 600 sn + bir tick + timeout |

`min_ahead_s` spec `schedule.min_ahead_s` (kind ayarı önce), yoksa 600. Worker penceresi (`sq_work.window`):

- start = `scheduled_at - max(60, lead_s)`
- end = `min(not_after - timeout_s, scheduled_at + max_late)`; `max_late` hesap `max_late_min`, yoksa 60 dk (linkedin_org 120 dk).
- remote ise ayrıca end = `min(end, scheduled_at - min_ahead_s - timeout_s)` (uzak zamanlamanın hâlâ kurulabildiği son başlangıç). Bunu geçen birim `missed` olur; onay anında geçmişse onay `remote_too_late` ile reddedilir.
- Stage adımı olan kind'larda stage_at = `scheduled_at - ((timeout_s - base_s) + pay)`; pay LinkedIn ve diğerleri 900 sn, Instagram 600 sn (en çok 23 saat).
- Mutasyon bütçesi bitmiş bir PRE onay (`attempting -> pending_cap` sonrası) vadeli sayılmaz; imzalı `retry --verified-not-published` bütçeyi 1 artırıp onayı yeniden vadeli yapar, retry gelmezse pencere bitince `missed` olur.
- daily_cap = `min(hesap daily_cap, 3)`, son 24 saatte attempting ya da needs_manual satırı olan ayrı onaylar (unconfirmed sayılır); worker min_spacing_min'i de denetler. Tek koşuda en çok 3 birim, sel korumasında 1.
- Readback (unconfirmed ve vakti gelmiş scheduled_remote): 300, 900, 3600, 21600 sn aralıklarla; 48 saat sonra `readback_expired` alarmı ve durur. Executor'e `{event: <durum>, ref, ids}` verilir; ids defterden (ids_noted ve sonuç satırları) gelir.

## İptal semantiği (`plan_requests`)

- İstek türleri yalnız cancel, revoke ve pause. Başka tür ya da geçersiz unit_id yok sayılır.
- Cancel birimin tüm açık onaylarını kapsar: CANCELLABLE durumdakiler için `cancelled` olayı ve birim başına bir `request_applied`.
- Mutasyon başladıysa (attempting, unconfirmed, possible_match, inbox_delivered) `request_too_late`; yerel iptal yayını durdurduğunu iddia etmez.
- scheduled_remote için yalnız imzalı unschedule kartı üretilir (`unschedule_cards`); yerel iptal yazılmaz.
- Bir çağrıda en fazla 3 iptal uygulanır; fazlası `deferred` olur ve `alarm_many_cancels` doğrudur.
- Sonraki approve, önceki iptal için ack_prior_cancel ister.

Olaylar `ts` olmadan döner; tick ekler ve `ledger.lock` altında yazar.

## Onay satırı, nonce ve snapshot

`approvals.jsonl` satırı (sq_approve.commit, `ledger.lock` altında): `v` (2), `type` (approve, reject, revoke, resume, resolve_published, resolve_not_published, resolve_external, retry_verified_not_published, unschedule, remote_delete), `approval_id`, `unit_id`, `idem_key`, `account`, `binding_sha256`, `binding_shas` (imzalanan listenin tamamı), `nonce_id`, `nonce` (b64url), `method` (webauthn ya da sshsig), `assertion` (ham WebAuthn assertion ya da zırhlı sshsig), `key_fingerprint`, `approved_at`; toplu onayda `list_sha256`, ref isteyen kartta `ref`. Worker ve tick her satırı `sq_approve.verify_row(row, anchor, binding)` ile yeniden doğrular: challenge = `sha256(canonical(binding_shas) || nonce)`, nonce_id bundan türer, imza kök sahipli çapaya karşı denetlenir.

`nonces.jsonl` iki satır türü taşır: `issued` (nonce_id, nonce, nonce_sha256, binding_shas, purpose, channel, approval_ids, issued_at, expires_at, session_cookie_sha256, tailscale_login) ve commit sonrası `consumed` (nonce_id, consumed_by, consumed_at). Bir approvals satırında görünen nonce_id de tüketilmiş sayılır. Challenge ile assertion arasındaki hazırlanmış binding'ler `queue/.pending/<nonce_id>.json` (0600) içindedir ve commit sonrası silinir.

Snapshot `queue/<approval_id>/`: `payload.json` = `{v: 2, unit, exec_unit, choice, binding_sha256}` (unit gelen kutusundaki birim, exec_unit insanın onayladığı yürütme birimi), `binding.json`, `media/<sha>.<ext>`, gerekiyorsa `handoff.md` ve `assertion.json`. Tek okuyucu `sq_snapshot.load` ve `sq_snapshot.problems`: payload binding sha'sı, `ingest_sha256` (unit), medya listesi ve exec_unit'ten yeniden hesaplanan `content_sha256`, exec_unit'in unit_id, account, platform, kind, target, scheduled_at, not_after, timeout_s alanları binding ile karşılaştırılır. Herhangi bir fark worker'da `stale` (çağrı 0), `render` alt komutunda `snapshot_changed` hatasıdır. Eski biçim (payload.json doğrudan birim) `payload_invalid` ile reddedilir.

## Defter biçimi

- Kanonik JSON: sıralı anahtarlar, boşluksuz ayırıcılar, UTF-8, tüm dizgeler (anahtarlar dahil) NFC, NaN ve sonsuz yok. NFC girdide content_item `payload_hash` biçimiyle bayt eşittir.
- `approvals.jsonl` ve `ledger.jsonl` yalnız eklenir. Her satır kanonik JSON + `\n`; `seq` 1'den başlar, `prev` önceki satırın baytlarının (newline hariç) sha256'sıdır, ilk satırda 64 sıfır.
- Ekleme: `O_APPEND | O_CREAT | O_NOFOLLOW`, 0600, dosya fd'sinde flock, tek yazım, `F_FULLFSYNC` (yoksa ya da reddedilirse `fsync`), dosya yeni oluştuysa üst dizin fsync. Symlink ya da birden çok bağlantılı dosyaya ekleme reddedilir.
- Zincir doğrulama (`read_chain`): tam satırda bozuk JSON, kanonik olmayan bayt, seq ya da prev uyuşmazlığı `broken` verir; tick PAUSED'a geçer. seq ya da prev kırığında hem kırılan satır hem öncekisi şüphelidir, kullanılabilir satırlar ondan öncekilerdir. Son satırın içeriğini değiştirmek zincirle tespit edilemez (sonraki satır yoktur); ledger HMAC v1.5 işidir.
- Torn tail: newline'sız son satır satır sayılmaz, diğer satırlar kullanılabilir. İçindeki tam `"approval_id":"..."` unconfirmed adayı olarak raporlanır. `recover_torn_tail` parçayı `<dosya>.torn` dosyasına ekler (newline ile) ve dosyayı son newline'a kırpar. Torn tail varken `append_chained` `TornTail` verir, hiçbir şey yazmaz. Worker yalnız torn tail sorunu görürse (başka bir worker ekleme ortasında çöktü) PAUSED yazmaz, o koşuyu durdurur ve exit 0 ile çıkar; onarımı sonraki tick yapar.
- `inflight/<approval_id>`: `O_CREAT | O_EXCL | O_NOFOLLOW`, 0600, F_FULLFSYNC; zaten varsa FileExistsError.

## Kilitler

| Kilit | Yol | Kip | Meta |
|---|---|---|---|
| Hesap | `lock/<account>` | bloklamayan; meşgulse LockBusy, tick o hesap için worker başlatmaz | pid, start, expected_end, name |
| Defter | `ledger.lock` | bloklayan, zaman aşımlı (varsayılan 10 sn) | pid, start, expected_end, name |

flock açık dosya tanımı başınadır; aynı süreçteki iki ayrı açılış da çakışır. `lock_status`: `held` (başkası tutuyor), `stuck` (tutuluyor ve now > expected_end, worker_stuck alarmı), `leftover` (tutulmuyor ama meta kalmış, sahibi öldü; yeniden alınabilir), `pid_alive`. Bırakırken meta silinir. Kilit yolu symlink ise açılış reddedilir.

## Saat

`Clock` (time.time, time.monotonic, sleep) enjekte edilir; testlerde `FakeClock`. `sleep_skew(clock, mark)`: duvar saati farkı ile monotonik fark arasındaki fark 30 sn'yi aşarsa değeri döner (macOS uykusunda monotonik saat ilerlemez), aksi halde 0. Sonuç ledger'a `sleep_skew_s` olarak yazılır ve alarm üretir. Zamanlar offset'li ISO 8601 saklanır, karşılaştırma UTC epoch ile yapılır; offset'siz değer reddedilir.

## Güvenli dosya sistemi (`SafeRoot`)

Ajanın yazabildiği bölgeler (inbox, requests) ve runtime'ın yazdığı public/ için:

- Kök mutlak yol ve gerçek dizin olmalı (symlink kök reddedilir).
- Göreli yol: boş bileşen, `.`, `..`, mutlak yol ve NUL reddedilir.
- Her ara bileşen dir fd üzerinden lstat edilir ve `O_NOFOLLOW | O_DIRECTORY` ile açılır.
- Dosya `O_NOFOLLOW | O_NONBLOCK` ile açılır; düzenli dosya değilse, `st_nlink > 1` ise ya da 64 KB'ı aşıyorsa red. realpath kökün altında kalmalı.
- Yazım: yeni dosya `O_CREAT | O_EXCL`, değiştirme tmp + `os.replace` (aynı dir fd), F_FULLFSYNC ve dizin fsync. Hata olursa tmp silinir, eski dosya kalır. Hedef symlink ise izlenmez, symlink'in yerine dosya konur.

## public/ yazıcı

`write_public_all` üç dosyayı önce doğrular, sonra atomik yazar (0644): `status.json`, `accounts.public.json`, `units.json`.

`units.json` satırı: unit_id, item_id, approval_id, state, approvable_after, account, platform, scheduled_at ve `status --sync` için kanıt anahtarları `binding_sha256`, `item_payload_hash`, `ref`. item_id, platform ve item_payload_hash fold'un `units` girdisinden (gelen kutusu), yoksa binding'den gelir. `ref` yalnız https URL'dir (son published, readback_match ya da scheduled_remote satırının url ya da ref alanı); LinkedIn urn'ü ya da TikTok publish_id public'e girmez. Çekirdek doğrulayıcının reddettiği tek bir değer satırdan düşürülür, tüm yazım durmaz. Tick, worker başlattığı turda public/ yazmadan önce durumu yeniden fold eder; böylece worker'ın yazdığı daha yeni durumun üzerine eski fold yazılmaz.

TikTok onay kartında düzenlenen caption public/ dosyalarına yazılmaz: serbest metin yalnız `untrusted` altında ve en çok 200 karakter olabilir, `units.json` şeması ek anahtar kabul etmez ve düzenlenmiş metnin yetkili kopyası zaten imzalı binding'dir (`edited`, `sent_text_sha256`). `status --sync` bu yüzden `platform_override.tiktok.title` yazmaz; öğe orijinal başlığı korur, yayın kanıtı `ref` ile kaydedilir.

- İzinli anahtarlar `PUBLIC_STATUS_KEYS`, `PUBLIC_ACCOUNT_KEYS`, `PUBLIC_UNIT_KEYS` ile sabittir.
- token, secret, nonce, assertion, signature, password, cookie, credential, key_ref, binding, fingerprint, machine_id, state_dir, target, connected_account, open_id, org_urn, channel_id, tailscale içeren anahtar her derinlikte reddedilir (istisna: `signatures_ok`, `token_expiry`, `binding_sha256`).
- 32+ hex ya da 40+ base64 benzeri değer reddedilir; istisna değer kuralı olan anahtarlardır: `binding_sha256` ve `item_payload_hash` (hex), `ref` (urn ya da https). `item_payload_hash` 32 ya da 64 küçük hex kabul eder (content_item `payload_hash` sha256'nın ilk 32 hex'idir; 271026), `binding_sha256` tam 64 hex ister.
- Serbest metin yalnız `untrusted` altında (en çok 200 karakter); başka yerde dizgeler kimlik, enum ya da zaman biçiminde olmalı.

## Yazma izni tablosu

| Dosya | Bölge | Yazan | Ajan | Yöntem |
|---|---|---|---|---|
| `<içerik kökü>/items/<id>/item.json` | A | ajan (content_item) | yazar | content_item komutları; runtime yazmaz |
| `inbox/<unit_id>/unit.json`, `media/*` | A | ajan (`social_queue.py ingest`) | yazar | runtime yalnız SafeRoot ile okur |
| `requests/*.json` | A | ajan (cancel, revoke, pause) | yazar | runtime SafeRoot ile okur, en çok 64 KB |
| `public/{status.json, accounts.public.json, units.json}` | P | runtime (tick, onay sunucusu) | yalnız okur | `write_public_all`, tmp + rename |
| `accounts.json` | B-user | insan | Edit/Write deny | elle |
| `approvals.jsonl` | B-user | onay sunucusu ve TTY akışı | Edit/Write deny | `append_chained` + `ledger.lock` |
| `ledger.jsonl` | B-user | tick ve worker | Edit/Write deny | `append_event` + `ledger.lock` |
| `nonces.jsonl` | B-user | onay sunucusu | okuma ve yazma deny | sq_approve |
| `queue/<approval_id>/*` | B-user | onay sunucusu ve TTY akışı | okuma ve yazma deny | SafeRoot `write_new`, 0600 |
| `inflight/<approval_id>` | B-user | worker | Edit/Write deny | `create_inflight` (O_EXCL) |
| `lock/<account>`, `ledger.lock` | B-user | worker, tick, onay sunucusu | Edit/Write deny | flock |
| `PAUSED`, `tick.log`, `schemas/` | B-user | tick | Edit/Write deny (schemas okuma da deny) | tick |
| `audit.jsonl` (alarm ve `heads` satırları) | B-user | tick, worker, onay akışı | Edit/Write deny | `append_chained` |
| `guard-audit.jsonl`, `guard-audit.jsonl.1`, `state.json` | B-user | social-publish-guard hook'u | Edit/Write deny | düz JSONL, zincirsiz, 5 MB'de döner; `audit.jsonl` zincirine karışmaz |
| `readback/<approval_id>.json`, `scan/<alias>.json`, `budget/<alias>.json` | B-user | worker, tick | Edit/Write deny | SafeRoot `write_atomic`, 0600 |
| `queue/.pending/<nonce_id>.json`, `enroll/` | B-user | onay ve kayıt akışı | okuma ve yazma deny | SafeRoot, 0600 |
| `oauth/<sha256(state)>.json` | B-user | `oauth-begin` ve onay sunucusu (OAuth geri çağrısı) | okuma ve yazma deny | 0600, 600 sn geçerli (`STATE_TTL_S`) |
| `<dosya>.torn` | B-user | tick | Edit/Write deny | `recover_torn_tail` |
| `/usr/local/libexec/z2o-outreach-growth`, `/usr/local/etc/z2o-outreach-growth` | B-root | `install-runtime` (sudo, insan) | yazamaz | `sudo install` |
| Keychain `z2o-outreach-growth.*` | C | insan ya da TTY auth akışı | araçlarda yok | security |

Bu dosyalar aynı uid'de olduğu için düşmanca bir süreç onları bozabilir; tick imzası doğrulanmayan ya da zinciri kırık satırı reddeder (fail-closed). Sahte ya da değiştirilmiş onay yürütülmez; bozma çoğunlukla DoS üretir. Geri almanın kalan riski (`ledger.jsonl` ile `audit.jsonl` birlikte) `threat-model.md` içindedir.

## Tick ve worker çalışma durumu

PAUSED (`<state>/PAUSED`, 0600): `{v, since, last_cause_at, reasons}`. Nedenler: runtime ya da çapa sorunu, okunamayan veya geçersiz accounts.json, guard kapalı, okunamayan istek dizini ya da dosyası, kırık ya da torn zincir, fold anomalisi, defter geri alması (`rollback`) ve pause isteği (`request_pause`; bir kez uygulanır, `request_applied` step pause + req_sha256). Kaldırma kuralı: yalnız `last_cause_at`'ten yeni ve doğrulanmış bir `resume` onay satırı varsa ve o tick'te yeni bir neden görülmediyse tick dosyayı siler (`resumed` alarmı). PAUSED varken tick worker başlatmaz, worker yürütmez, `begin_attempt` kilit altında yeniden bakar. `begin_attempt` pencere sonunu da kilit altında yeniden kontrol eder (stage ve preflight dakikalar sürebilir): geç başlangıç `window_late` ile iptal edilir, çağrı yapılmaz ve sonraki settle birimi `missed` yazar.

Zincir başları (`sq_tick_heads`): her tick `approvals.jsonl` ve `ledger.jsonl` başlarını (son satırın seq ve sha256'sı) dosyaların dışına kaydeder; approvals başı ledger `tick` satırına, iki baş birlikte `audit.jsonl` içindeki `heads` satırlarına yazılır. Kayıtlı seq dosyanın sonunu aşarsa ya da kayıtlı seq'teki satır farklıysa bu geri almadır: tick ve worker `rollback` nedeniyle PAUSED'a geçer. `ledger.jsonl` ile `audit.jsonl` birlikte geri alınırsa bu kontrol görmez; ikinci hat worker'ın ilk mutasyondan önceki salt okuma tekrar kontrolüdür (`duplicate_before_attempt` alarmı, birim `stale`). Kalan risk `threat-model.md` içindedir.

Hesap bloku: auth sınıfı `preflight_fail` ya da `failed` satırı hesabı bloklar (`auth_blocked` alarmı); ondan yeni doğrulanmış bir `resume` satırı bloku kaldırır.

Diğer runtime dosyaları: `readback/<approval_id>.json` `{n, last}` (readback sayacı), `scan/<alias>.json` `{last}` (son kayıtsız gönderi taraması), `budget/<alias>.json` `{day, used}` (LinkedIn günlük 100 çağrı; readback ve tarama dahil), `inflight/<approval_id>`, `lock/<account>`.

Alarm adları (`audit.jsonl`, zincirli; seri verilirse ad ve seri başına bir kez): accounts, approve_env_refused, approve_panel_refused, approve_runtime_refused, approve_signature_refused, auth_blocked, chain, daily_cap, duplicate_before_attempt, enroll_rejected, executor_refused, failed, fold_anomaly, guard, guard_config, heartbeat_gap, ids_note_failed, illegal_event, inflight_orphan, linkedin_personal, many_cancels, missed, passkey_enrolled, pause_request, pending_cap, possible_match, post_step_failed, preflight_fail, public_write, quota_wait, rate_wait, readback_expired, request_dir, request_ignored, resumed, rollback, runtime, scan_budget, scan_failed, signature, sleep_skew, snapshot_changed, spawn_failed, ssh_enroll_rejected, ssh_enrolled, stale, token_refresh, torn_tail, unconfirmed, unledgered_post, unschedule_card, watchdog, worker_stuck.

Çıkış kodları: `tick` 0 tamam, 2 `--now` yalnız `--dry-run` ile, 3 bu tick'te fail-closed neden bulundu. `work` 0 tamam, meşgul, duraklatılmış ya da kapalı hesap ya da onarımı tick'e bırakılan torn tail; 1 bekçi (watchdog) süresi doldu (sürmekte olan birim unconfirmed); 2 geçersiz hesap adı; 3 runtime, guard, istek dizini ya da zincir reddi.

Kayıtsız gönderi taraması (`sq_scan`): enjekte lister yoksa executor'ün salt okuma `recent_posts(account, alias, since_epoch) -> [{ref, url, at}]` yöntemi kullanılır (composio FB/IG `readback.list` aracı pinliyse, youtube, linkedin_org, tiktok `video.list` kapsamıyla). Aralık FB, IG, YouTube 1 sa; LinkedIn ve TikTok 6 sa. LinkedIn'de çağrı ortak CallBudget'a sayılır. Son 48 saatte defterde ya da imzalı resolve satırında olmayan her gönderi bir `unledgered_post` satırı ve alarm üretir; status.json bunu `publishes_without_valid_approval` içine ekler.

## Ölçüm tablosu (core ile ilgili)

| Kalem | Sonuç |
|---|---|
| `fcntl.F_FULLFSYNC` /usr/bin/python3 3.9 ve 3.12'de var | doğrulandı (değer 51) |
| `os.O_DIRECTORY` var | doğrulandı |
| Aynı süreçte iki ayrı açılışta flock çakışması | doğrulandı (test_hesap_kilidi_meta_ve_ikinci_alim_reddi) |
| 5 süreçten eşzamanlı zincirli ekleme bozulmaz | doğrulandı (test_cok_surecli_eszamanli_ekleme) |
| Ölen sürecin flock'u çekirdek tarafından bırakılır | doğrulandı (test_olu_surecin_kilidi_bayat_kalinti_sayilir) |
| F_FULLFSYNC'in disk önbelleğini gerçekten boşalttığı | doğrulanmadı (güç kesintisi testi yok) |
| launchd altında AbandonProcessGroup ile worker'ın yaşaması | doğrulanmadı (Faz 0, sq_tick) |
