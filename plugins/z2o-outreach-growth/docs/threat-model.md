# z2o-outreach-growth tehdit modeli (v1)

Bu belge v1'in neyi garanti ettiğini, neyi yalnız tespit ettiğini ve neyi açık bıraktığını yazar. Ölçüm tablosu `faz0-olcum.md`, geçiş kuralları `state-machine.md`, executor sözleşmesi `executor-contract.md` dosyasındadır. Kod ile belge çelişirse testler belirleyicidir; belge güncellenir.

## Varlıklar ve saldırgan

- Varlıklar: hesap sahibinin sosyal hesaplarında yayın yetkisi (Keychain'deki token ve anahtarlar), onay imzası (telefon passkey'i ve `~/.ssh/z2o-outreach-growth-approve`), güven çapası (`/usr/local/etc/z2o-outreach-growth/trust`), runtime kodu (`/usr/local/libexec/z2o-outreach-growth`).
- Saldırgan: aynı kullanıcı kimliğiyle (uid) çalışan ajan ya da ajanın okuduğu güvenilmez içerik (web sayfası, item metni, araç çıktısı). Root yetkisi ve hesap sahibinin cihazlarının ele geçirilmesi kapsam dışıdır.

## v1 garantileri

1. Onay sahtelenemez. Her yayın, binding v2 üzerine WebAuthn (Face ID, `userVerification: required`) ya da `ssh-keygen -Y sign` imzası ister. Doğrulayıcı kod ve çapa root sahiplidir; aynı uid bunları sudo olmadan değiştiremez. Worker yürütmeden önce imzayı, zinciri, snapshot hash'ini ve medya sha'larını yeniden doğrular.
2. Runtime kendi kodunu doğrular. `social_queue.py` import'tan önce kendi dizininin `/usr/local/libexec/z2o-outreach-growth` olduğunu, bu dizinden köke kadar her dizinin ve her kurulu `.py` dosyasının root sahibi olduğunu ve grup ya da dünya tarafından yazılamadığını, kurulu her `.py` dosyasının manifestteki sha256 ile eşit olduğunu kontrol eder; aksi halde exit 3. launchd ortamında (`AM_SOCIAL_RUNNER`) kurulum dizini dışındaki bir kopya hiç çalışmaz.
3. Repo ya da plugin önbelleğindeki kopya onay veremez. Kurulum dizini dışındaki kopya yalnız ajan fiillerini (`ingest`, `check`, `status`, `cancel`, `pause`, `doctor --readonly`, `tick --dry-run`), `install-runtime` ve `connect` komutlarını çalıştırır. Guard bunlardan `cancel`, `pause` ve `status --sync` fiillerini yalnız attended oturumda geçirir; `--sync` içerik öğesi geçişleri, takvim durumu ve outbox taşıması yazdığı için unattended oturumda (bypassPermissions, dontAsk) deny edilir (271026).
4. Ajan fiilleri yayını yalnız azaltır. Ajan `inbox/` ve `requests/` dışına yazamaz (z2o-guards); istek kanalı yalnız `cancel` ve `pause` taşır. `queue/`, `nonces.jsonl`, `schemas/`, `trust/`, `enroll/` (passkey kayıt penceresi) ve `oauth/` (OAuth state dosyaları) okunmaz da; `enroll/` ve `oauth/` 271026'da eklendi.
5. Kurulum yalnız temiz commit'ten yapılır. `install-runtime --sudo` dosyaları `git show HEAD:<yol>` ile alır, kurulumdan sonra her dosyayı geri okuyup manifestle karşılaştırır ve launchctl'i hiç çağırmaz.
6. LinkedIn kişisel profil ingest, onay, OAuth ve executor katmanlarında ayrı ayrı reddedilir; hesap sahibi açıkça onaylayana kadar bu böyle kalır.

## Yalnız tespit edilenler

- Kayıtsız gönderi taraması: tick, platformdaki son gönderileri ledger'daki ref'lerle karşılaştırır. Onaysız bir gönderi `unledgered_posts` ve `publishes_without_valid_approval` sayaçlarına ve alarma düşer; `doctor --readonly` bunu FAIL olarak gösterir.
- Bölge B bozulması: `accounts.json`, `approvals.jsonl`, `ledger.jsonl` ve `queue/` aynı uid'dedir. İmza ve zincir fail-closed olduğundan sahte ya da değiştirilmiş bir onay yürütülmez; bozulma çoğunlukla kuyruğu PAUSED durumuna alır (DoS). Defterden son satırları silmek (geri alma) zincir doğrulamasını geçer; tick bunu `audit.jsonl` içindeki `heads` kayıtlarıyla yakalar (`sq_tick_heads`, `rollback` nedeni ve PAUSED).
- Kalan risk (geri alma): aynı uid'deki bir süreç `ledger.jsonl` ile `audit.jsonl` dosyalarını birlikte geri alırsa baş kontrolü (`sq_tick_heads`) bunu göremez ve yayınlanmış bir onay yeniden silahlanabilir. İkinci savunma hattı, ilk mutasyondan önce worker'ın yaptığı salt okuma tekrar kontrolüdür (`sq_work`, `duplicate_before_attempt` alarmı ve `stale`); platform aynı metni göstermezse ya da readback eksikse ikinci yayın olabilir. Bunu v1.5'teki `_amsocial`'a özel anahtarla HMAC ve ayrı `_amsocial` kullanıcısı kapatır.
- Port 8787 gaspı: sunucu kapalıyken başka bir süreç portu tutup sahte bir onay sayfası gösterebilir. Passkey imzası sahte sayfada da yalnız gerçek binding'i imzalar, ama gösterim aldatılabilir. `doctor --readonly` lsof ile portun sahibini ve komutunu kontrol eder.

## Kabul edilen risk (karar 8)

`run_in_terminal`, `open_terminal_tab` ve `osascript` araç adıyla deny edilmez (hesap sahibinin kararı). Bunların yerine guard, bu araçların girdisini kabuk komutu gibi okur ve `social_queue.py approve|reject|resume|resolve|retry|enroll|install-runtime` ya da z2o-outreach-growth Keychain kayıt adları geçen girdiyi deny eder. İçerik kuralı fiili argv'den okur; betik yolu bir kabuk değişkeninden geliyorsa (`S=.../social_queue.py; python3 $S approve`) fiil okunamaz, bu yüzden komut `social_queue` adını taşıdığında guard fail-closed deny eder (271026). Kural metne dayanır: okunamayan bir yazım (kodlanmış ya da çalışma anında kurulan ad) bu kabul edilen riskin parçasıdır.

Kalan risk, sahtecilik değil onay atlamadır: sandbox dışı kod yürütebilen bir yol (bu araçlardan biri, yeni bir araç ya da içerik kuralını aşan bir yazım) aynı uid'in Keychain'indeki yayın kimliğini okuyup kuyruğu hiç kullanmadan doğrudan yayın yapabilir. v1 bunu önlemez. Tespit kayıtsız gönderi taramasıyla olur; önleme v1.5'tedir. Bu risk v1.5 bitene kadar açıktır.

## 271026 çekirdek değişiklikleri

- Defter oynatma sırası: fold her dosyayı kendi ekleme sırasıyla oynatır, iki akışı `ts` üzerinden birleştirir (`state-machine.md`). Önceden duvar saatine göre sıralama, bir saat geri adımında ya da kilit beklemesinde yasal satırları anomali sayıp kuyruğu kalıcı PAUSED bırakabiliyordu; bu bir yayın değil DoS yoluydu ve imzalı `resume` ile açılamıyordu.
- Toplu onay kanıtı: toplu onay için her hesabın, mutasyona ulaşmış ya da `published` olmuş tekli bir onayı olmalıdır. Yalnız imzalanmış ama hiç yürütülmemiş tekli onay artık kanıt değildir; bu, sosyal mühendislikle ilk toplu onayın ucuzlamasını önler.
- `pending_cap` sonrası retry: TikTok init açık red verdiğinde hiçbir şey oluşmaz; birim yalnız imzalı `retry --verified-not-published` ile yeniden açılır. Ajan bu yolu kullanamaz (`retry` insan fiilidir), değişmez 1 (idem_key başına en çok bir mutasyon, ikincisi yalnız imzalı retry ile) korunur.
- `scheduled_remote -> post_step_failed`: uzak zamanlamalı yüklemeden sonraki yan adım hatası durumu değiştirmez ve ikinci mutasyon tetiklemez.

## v1.5 telafi kısıtları (pilot süresince)

- Hesap başına `daily_cap` en çok 3; `allowUnsandboxedCommands: false`; excludedCommands argv deny'ları; Bölge B deny kuralları.
- Onay sayfası yalnız tailnet içinde (Tailscale Serve, Funnel yok).
- Kayıtsız gönderi taraması açık; haftalık `doctor --readonly` ve system-audit.
- Runtime, çapa ya da guard yapılandırması değişince kuyruk PAUSED.
- Araç adıyla terminal deny'ı tasarımda bu listedeydi; karar 8 ile çıkarıldı ve yukarıdaki kabul edilen risk olarak kaldı.

## v1.5 planı (pilot kapanınca, zorunlu)

1. Ayrı kullanıcı `_amsocial` ve `/Library/LaunchDaemons` altında daemon'lar.
2. Yayın kimliklerinin `_amsocial`'a taşınması; hesap sahibinin login Keychain'inde `z2o-outreach-growth.*` kaydı kalmaz. Kabul edilen riski kapatan madde budur.
3. Bölge B state'inin `/var/z2o-outreach-growth` altına taşınması; ajan yalnız grup okunur `public/` ve grup yazılır `inbox/`, `requests/` görür.
4. Onay sunucusu soketinin `_amsocial`'a ait olması (port gaspı kapanır).
5. İmzalı kurulum zinciri: manifest `ssh-keygen -Y sign -n z2o-outreach-growth-install` ile imzalanır, daemon her başlangıçta doğrular.
6. Ledger ve approvals için `_amsocial`'a özel anahtarla HMAC.
7. İsteğe bağlı donanım anahtarı (security key, ed25519-sk).

## Açık sınırlar

- Son satırın içeriği zincirle korunamaz (arkasında satır yoktur); HMAC v1.5'tedir.
- iCloud passkey'leri `signCount` 0 döndürebilir; kayıt töreninin altı kelimelik özeti hesap sahibinin dikkatine dayanır.
- Sosyal mühendislik: ajan hesap sahibini zararlı bir birimi onaylamaya ikna etmeye çalışabilir. Soğuma süresi, kartta ingest ve oturum bilgisi, toplu onay kısıtları ve son özet ekranı bunu azaltır, sıfırlamaz.
- Mac uykudayken yayın olmaz; pencere geçerse birim `missed` olur.
- Instagram ve TikTok fotoğrafları için medya, presigned URL ile en çok bir saat herkese açık bir adreste durur. UYARI (dış veri): medya -> bucket sağlayıcısı.
- Canlı doğrulanmayanlar: gerçek iPhone passkey'i, Tailscale-User-Login başlığı, launchd altında Keychain okuma ve AbandonProcessGroup, platform API'leriyle gerçek yayın ve readback. Ayrıntı `faz0-olcum.md`.

## Kaynak izi

Kuyruk, takvim ve onay akışı fikri açık kaynak sosyal medya zamanlayıcısı Postiz incelenerek tasarlandı; kod, varlık ya da metin alınmadı. Postiz bu yapıda kaldırılır (kaldırma notları kişisel kurulum paketlerindedir).
