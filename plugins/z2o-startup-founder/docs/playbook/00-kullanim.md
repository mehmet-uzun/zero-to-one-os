## 0. Bu playbook nasıl kullanılır

### 0.1 İki katman ve okuma sırası

Playbook iki katmandan oluşur. Strateji katmanı neyin neden yapıldığını, Operasyon katmanı agent'ın bunu hangi adım, araç, kapı ve dosyayla yürüttüğünü tanımlar. İkisini her faz bölümünün (5-15) sonundaki **Operasyon kartı** bağlar: kart, strateji metnindeki kuralın makine okunur karşılığıdır ve `workflow-catalog.yaml` içindeki faz tanımının özetidir.

| Katman | Bölümler | Okuyan | Biçim | Değiştiren |
|---|---|---|---|---|
| Strateji | 0-22 | İnsan (onaylayan, ekip) | Markdown, tablo, kaynak linki | insan onayıyla sürüm artışı |
| Operasyon | Ek A-H | Agent ve validator script'leri | YAML, JSON, kapı dosyaları | Skillset kurulumu ve sürüm notu |
| Bağlantı | Faz bölümlerinin "Operasyon kartı" alt başlığı | İkisi | Katalogdan üretilmiş alıntı tablosu | Katalogla birlikte (bağlayıcı metin katalog ve kapı dosyası) |

Önerilen okuma sırası:

| Okuyucu | Sıra | Atlanabilir |
|---|---|---|
| İlk kez okuyan insan | 0 → 1 → 3 → 4 → kendi modunun giriş fazı (Mod A: 6, Mod B: 7) → kalan fazlar | 2 ve Ek G (benchmark gerektiğinde açılır) |
| Faz yürüten insan (kapı onayı) | İlgili faz bölümü → Operasyon kartı → kapı paketi (`gates/K<n>-{date}.md`) | Diğer dallar |
| Agent | Yalnız 0.7'deki dosyalar | Strateji metninin tamamı |

Dosya yerleri (kesin, {date}):

| Ne | Yer |
|---|---|
| Sistem dosyaları: bu playbook, Operasyon spesifikasyonu (`.appbuilder/`) | Plugin kökü `{plugin_root}/docs/playbook/` ve `{plugin_root}/project-template/.appbuilder/`; app klasörüne `.appbuilder/` olarak kopyalanır |
| App başına artefaktlar (`state.json`, faz klasörleri, kapı paketleri, raporlar) | `{artifact_root}/<slug>/` (profil `appbuilder.artifact_root`) |
| Yayın içerikleri (G1 kuyruğu) | `slot:publish_handoff` bağının onay kuyruğu; bağ yoksa `{artifact_root}/<slug>/gates/` altında onay paketi (bkz. Bölüm 21.3) |

v2.0 işletim sabitleri (insan kararı, {date}):

| Konu | Karar |
|---|---|
| Otomasyon | Yalnız `guided`. Agent fazı hazırlar ve yürütür, her K kapısında insan onaylar; G kapıları ayrıca geçerli. `collaborative` ve `autonomous` v2.1 adayı |
| Mağaza gönderimi | Metadata ve binary için agent G1 onay paketini hazırlar (metin, görsel, sürüm notu, kontrol listesi); gönderimi insan yapar |
| Bütçe | Playbook kuralları ve kovaları tanımlar; tavan rakamları F0'da app başına `state.json`'a yazılır; global harcama defterine kategori eklemek skillset kurulumunda onay paketiyle yapılır |
| Veri | `data_mode: manuel` varsayılan; mağaza API anahtarları agent tarafından okunmaz; API toplama Pazartesi elle tetiklenen workflow; zamanlanmış toplama job'ı sonraki sürüm adayı (G4); bağlantı katmanı mimari olarak tanımlanır, kurulum gerçek kurguda |
| Omurga | F9 ve eski F10 birleşik (haftalık döngü + aylık portföy kararı) |

### 0.2 İki giriş modu

| | Mod A: yeni app/tool | Mod B: mevcut app |
|---|---|---|
| Ne zaman | Yayında ürün yok ya da kullanıcı/gelir verisi okunamıyor | Yayında ürün var ve kullanıcı ya da gelir verisi okunabiliyor (S0, bkz. Bölüm 3) |
| Kapsam | 0→1: keşif, doğrulama, kurulum, lansman, büyüme | Teşhis, iyileştirme, rebrand, yeni arayüz, relaunch, portföy kararı |
| Giriş fazı | F0 → F1-A (Bölüm 6) | F0 (G0 hedef kanıtı ve `data_mode` dahil) → F1-B (Bölüm 7) |
| İlk kapı | K1A değer kapısı | K1B teşhis kapısı |
| Sonraki faz | F2, sonra omurga sırasıyla | 7.8 yeniden giriş kuralıyla seçilen faz; her yeniden girişte önce F2'de 30 dakikalık hızlı konum kontrolü |
| Atlanan fazlar | Yok | "Mevcut durum belgelendi" işaretiyle geçilir, kapı ölçütleri `NOT_ASSESSED` kalır ve F9 döngüsünde tamamlanır; Ek H bağımlılıkları yine zorunludur |
| Veri | Görüşme notları, açık web, ücretsiz birinci taraf veri | `F1/raw/` altındaki insan export'ları (varsayılan) ya da salt-okuma bağlantı (G0 + G4, ayrı alt workflow) |

İki mod F2'de birleşir: Mod A sırayla gelir, Mod B yeniden giriş fazından önce F2 hızlı kontrolünden geçer. F9 iki mod için aynıdır; Mod B'de teşhis puan kartı ayda bir yeniden skorlanır. Hiçbir boyut puanı 1 ve altında değilse Mod B doğrudan F9'a "bakım/ölçek" olarak girer (bkz. Bölüm 7.8).

### 0.3 Ürün tipleri ve etiketler

Tip ve bindirmeler F0'da karar ağacıyla belirlenir ve `state.json`'a yazılır (ayrıntı Bölüm 3; uygulanışı Bölüm 5).

| Etiket | Ne | Örnek | Ayırt edici kural |
|---|---|---|---|
| C | Consumer abonelik app: kullanıcı = alıcı, değer kendi app/web yüzeyimizde | acme-sleep | v1 kuralları bu dalda aynen geçerli; mobil varsayılanı yalnız C'de (`surfaces: [ios]` ile başla) |
| B | B2B/SaaS: kullanıcı bir organizasyonun içinde, ekonomik alıcı ayrı | Bir B2B web app | GTM hareketi ACV'ye göre (`motion`); satış hattı F2'den sonra kulvar olarak açılır |
| T | Tool/agent-native: değer başka bir host içinde teslim edilir (Claude, ChatGPT, IDE, tarayıcı, Raycast) | Bir MCP aracı | Dizinlerde dijital satış yok, gelir dizin dışında; dizin başvurusu F5 başında |
| H (bindirme) | Bireysel plan + organizasyon planı birlikte (`payer: both`), tipten bağımsız | Prosumer not uygulaması | Bireysel huni self-serve kurallarıyla (mobilse C paywall), organizasyon hunisi B kurallarıyla; Pazartesi tablosu iki bloklu |

Diğer bindirmeler (`surfaces`, `motion`, `monetization`, `retention`, `markets`, `brand.entity`) her faz bölümünde dal kuralını inceltir; değer listesi Bölüm 3'te. T dalında `payer: self` olan bir araç H değildir: self-serve usage hunisi uygulanır, C paywall kuralları uygulanmaz.

Kapsam dışı ve yönlendirme:

| Durum | Ne olur | Ne zaman tespit edilir |
|---|---|---|
| Ürün yalıtılmış kapsam işi | Çıkış: yalıtılmış kapsamın kendi dizininde ayrı oturum; bu hatta hiçbir veri okunmaz, içerik taşınmaz | F0'ın ilk sorusu (S1b), veriye dokunmadan. Verilen yol profil `isolated_dirs` altındaysa ya da yol veya ad `appbuilder.excluded_scopes` ile eşleşiyorsa soru sorulmadan çıkış |
| Ürün mobil oyun | Çıkış: z2o-game-3d (`/z2o-commands:toggle on z2o-game-3d`) | F0'ın ikinci sorusu (S1), veriye dokunmadan |

### 0.4 Kapı sözlüğü

Playbook üç tür kontrol kullanır: faz kapıları (K), insan kapıları (G) ve uyarı satırları. K kapısı bir fazın bitip bitmediğine, G kapısı bir yan etkinin olup olmayacağına karar verir. İkisi de insanda biter.

**Faz kapıları (K).** Her fazın sonunda tek kapı vardır (F9'da iki). Kapı sonucu üç değerlidir: `geç` (sonraki faz), `netleştir` (aynı fazda eksik ölçüt adımına dönüş), `durdur` (proje durur; gerekirse 15.8 sunset). Ölçüt başına değerlendirme dört değerlidir: `PASS / CONCERNS / NOT_ASSESSED / FAIL`. Kill kararı geçerli bir çıktıdır.

| Kapı | Faz | Ad | Neye bakar (özet; tam ölçüt faz bölümünde ve Ek C'de) |
|---|---|---|---|
| K0 | F0 (Bölüm 5) | Sınıf | Yalıtılmış kapsam ve oyun çıkışı veriye dokunmadan cevaplandı; tip, payer, mod, rigor, pazar, `brand.entity` yazılı; tutarlılık kontrolünde yasak kombinasyon yok; bütçe kova tavanları yazılı; Mod B'de hedef salt-okuma ile kanıtlı |
| K1A | F1-A (Bölüm 6) | Değer | C sendability 3/3 + konsantrasyon testi; B aynı acıyı söyleyen ICP görüşmeleri; T host ve birincil çağıran doğrulandı; kill kriterleri önceden yazılı |
| K1B | F1-B (Bölüm 7) | Teşhis | 11 boyutun her biri kaynaklı ve tarihli; kaynak uyumsuzluğu veri boyutunun puanı olarak yazıldı (ön koşul değil); karar matrisi sonucu ve yeniden giriş fazı yazılı |
| K2 | F2 (Bölüm 8) | Konum | Dal başına konumlandırma seti tam; ürün anayasası onaylı |
| K3 | F3 (Bölüm 9) | Marka | İsim kapısı 5/5; ses kartı `brand.entity` kural paketine uygun; kalıcı tanımlayıcılar nötr |
| K4 | F4 (Bölüm 10) | Spec | PRD kabul ölçütleri EARS; dal başına aha testi; erişilebilirlik test matrisi yazılı |
| K5 | F5 (Bölüm 11) | Build | Aktivasyon event'i test panelinde uçtan uca görülüyor; güvenlik taraması ve yeni bağımlılık kapısı yeşil |
| K6 | F6 (Bölüm 12) | Hazır | Uyum checklist'i kanıtlı yeşil; yerelleştirme, destek kanalı, ölçüm hazırlığı tamam; mağaza/dizin paketi G1 onayında |
| K7 | F7 (Bölüm 13) | Traksiyon | Dal başına ilk dağıtım eşiği ölçüldü |
| K8 | F8 (Bölüm 14) | Birim ekonomi | Dal başına birim ekonomi ölçütleri; ön koşul K5 aktivasyon event'i PASS |
| K9 | F9 (Bölüm 15) | Haftalık | Pazartesi tablosu dolu; kaynaklar arası fark ≤ %10 (aşarsa ölçüm düzeltme işi açılır); tek düşüş seçildi; deney kararı insan onaylı |
| K9P | F9 (Bölüm 15.7) | Aylık portföy | K8 ölçütlerinin aylık skor serisi; ölçek / kurtar / bakım / pivot / öldür |

Kapı kuralları:

| Kural | Ayrıntı |
|---|---|
| Ölçüt kaynağı sabit | Ölçütler `.appbuilder/gates/K*.md` dosyalarından script ile (`gate.py derive`) `state.json` `criteria[]` alanına türetilir; `state.json` kaynak dosyanın hash'ini tutar, kapı paketi hash eşleşmesini doğrular, uyuşmazlıkta kapı `netleştir` olur. Agent ölçüt ekleyemez, silemez, metin değiştiremez; yalnız `passes` ve `evidence` yazar ([Anthropic Engineering](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) desenine dayanır) |
| Ölçüm zorunlu | Her ölçüt `olcum: {kaynak, sorgu, min_orneklem, pencere}` taşır; `olcum` boş ölçüt kapıya giremez (Ek C) |
| Değerlendirme | Deterministik kontrol script ile; anlamsal ölçüt (ör. persona özgüllüğü) ayrı bağlamda inceleme (appb-gate-reviewer) ile; karar insanda |
| Bağımlılık | Bir kapının bazı ölçütleri önceki kapı ölçütlerinin PASS olmasını ister (ör. K8 → K5 aktivasyon event'i); tablo Ek H'de. Mod B yeniden girişinde de geçerli |
| Kapı yeri | Her faz `hazırlık → [kapı] → yürütme` alt workflow'larına bölünür; insan kapısı yalnız alt workflow sınırında olur, adım içinde yasaktır (workflow run ortasında kullanıcı girdisi almaz: [Claude Code workflows](https://code.claude.com/docs/en/workflows)). Yan etkili adım kapıdan sonraki alt workflow'un ilk adımıdır |
| Onay kaydı | Kapı paketi `{artifact_root}/<slug>/gates/K<n>-{date}.md`; karar yalnız insan onayıyla `state.json` `gates` alanına yazılır |

**İnsan kapıları (G).** Tek bir tanım dosyası yoktur; aşağıdaki tablo kullanıcının mevcut onay kurallarından derlenir ve kural metnini değiştirmez (kaynaklar: profil `approval_gates`, `appbuilder.gates` eylem eşlemesi, kullanıcının doğrulama ve yayın kuralları).

| Kapı | Ne | Bu playbook'ta nerede tetiklenir |
|---|---|---|
| G0 | Hedef kanıtı: yazmadan önce hedefi salt-okuma sorguyla kanıtla | F0 Mod B (hangi app, hangi mağaza hesabı, hangi repo); F1-B her yeni veri kaynağı; F5 repo ve ortam |
| G1 | Yayın ve gönderim onayı: paket `approval.md`'de durur, yalnız insan onaylar | Marka metinlerinin yayını (F3), dizin başvuruları (T, F5), mağaza metadata ve binary paketi, CPP, dizin gönderimleri (F6), her içerik yayını ve yorum yanıtı (F7), reklam kreatifi ve destek makroları (F8), sunset duyurusu (F9). Mağaza ve dizin gönderimini insan yapar |
| G2 | Deploy/push onay paketi: diff, deploy planı, dosya ve DB rollback komutu; agent deploy ve push yapmaz | F5 deploy/push, F6 landing/site deploy, F9 sunset kaldırma ve iade adımları |
| G3 | Ders terfisi: aday `slot:lesson_capture` ile kuyruğa girer; kalıcı kurala terfiyi yalnız onaylayan yapar, agent kural yazmaz | F9 öğrenme döngüsü |
| G4 | Kalıcı yapılandırma: hook, izin, plugin, scheduled task, otomasyon job'ı aktifleştirme, kalıcı veri bağlantısı | F1-B bağlantı yolu (`data_mode: baglanti`), F5 hook/CI, F6 kalıcı veri bağlantısı, skillset kurulumunda global harcama defteri kategori ekleme |

`always_ask` kategorileri otomasyon modundan bağımsız olarak her seferinde sorulur ve G kapılarına eşlenir: yayın (G1), mağaza gönderimi (G1, insan gönderir), deploy/push (G2), reklam harcaması (`ad_spend` kovası), fiyat değişikliği, kullanıcı verisinin dışarı çıkması (`UYARI (dış veri)`), kalıcı yapılandırma (G4), geri dönüşsüz adım (`UYARI (geri dönüşsüz)` + G1/G2). Kapılar prompt metnine değil hook'a yazılır: PreToolUse `ask` ve engelleyen politika hook'unda exit 2 ([Claude Code hooks](https://code.claude.com/docs/en/hooks)).

**Uyarı satırları ve bütçe.**

| Satır | Ne zaman | Biçim |
|---|---|---|
| `budget.py` | Her ücretli çağrıdan önce (yalnız `tooling` kovası) | %80'de `UYARI (bütçe)`, %100'de yeni ücretli çağrı durur ve onaylayana sorulur |
| `UYARI (dış veri)` | Müşteri ya da kullanıcı verisi üçüncü taraf servise giderken (ör. bir entegrasyon servisiyle veri çekme) | `UYARI (dış veri): <ne> → <servis>`; engel değil, bilgi |
| `UYARI (geri dönüşsüz)` | Geri dönüşsüz dış işlemden hemen önce (sunset, kaldırma, iade, puan sıfırlama) | `UYARI (geri dönüşsüz): <işlem>`; onay paketi kuralı ayrıca geçerli |

| Bütçe kovası | Kapsar | Tavan | Kayıt ve onay |
|---|---|---|---|
| `tooling` | Üçüncü taraf API ve kredi: görsel/video üretimi, ücretli SEO/ASO verisi, LLM API, domain | Global aylık tavana dahil (profil `budget.cap_usd`; kapsam dışı abonelikler kullanıcının bütçe kuralına göre) | global harcama defteri, `budget.py` |
| `legal_registration` | Trademark başvurusu, geliştirici hesapları, şirket tescil işleri | Tek seferlik; tavan F0'da `state.json`'a yazılır; global aylık tavanı dışında ama kayıtlı | Onay paketi; `state.json` `budget.events` |
| `ad_spend` | Reklam bütçesi | Ayrı aylık tavan ve haftalık limit; F0'da `state.json`'a yazılır | `always_ask`; her bütçe değişikliği ayrı onay |

Skillset kurulumuna kadar `legal_registration` ve `ad_spend` harcamaları yalnız `state.json`'a kaydedilir; global harcama defterine yeni kategori eklemek kurulumda onay paketiyle (G4) yapılır. Kovaların faz bazlı kullanımı Bölüm 4.8'de.

**Onay paketi formatı.** Her G kapısı ve K kapısı aynı iskeleti kullanır:

| Alan | İçerik |
|---|---|
| Ne | Yapılacak işlem ya da kapı kararı, tek cümle |
| Nereye | Hedef sistem, hesap, mağaza, dizin ya da dosya yolu (G0 kanıtıyla) |
| Diff / içerik | Metin, görsel, sürüm notu, değişen dosyalar; mağaza paketinde kontrol listesi |
| Ölçütler | K kapısında ölçüt listesi, değerlendirme, kanıt linki ve `criteria_source` hash'i |
| Maliyet | Kova ve tahmini tutar |
| Geri alma | Geri alma komutu ya da "geri alınamaz" notu (`UYARI (geri dönüşsüz)`) |
| Karar | `geç / netleştir / durdur` ya da onay/ret; tarih ({date}) ve karar veren |

### 0.5 Kanıt etiketleri

v1'in "doğrulanamayan iddia karar kuralı yapılmaz" ilkesi (v1 §15) v2'de beş etiketle uygulanır. Etiket iddianın hemen arkasına parantez içinde yazılır: "(doğrulanmadı)". Etiketsiz sayısal iddia yalnız yanında birincil kaynak linki varsa kabul edilir.

| Etiket | Anlam | Karar kuralı yapılabilir mi |
|---|---|---|
| doğrulandı | Birincil kaynakta (resmi doküman, şirket raporu, regülasyon) bu sürümde açılıp okundu | Evet |
| düzeltildi | İddia kaynakta farklı çıktı; metinde düzeltilmiş hali yazılır, eski hali Bölüm 22.2'de | Evet, yalnız düzeltilmiş haliyle |
| doğrulanmadı | Birincil kaynakta görülemedi, sayfa açılamadı ya da yalnız ikincil kaynak var | Hayır; yalnız bağlam bilgisi |
| folklor | Yaygın tekrar edilen ama resmi dayanağı olmayan kural (ör. "Meta %20 bütçe kuralı") | Hayır; metinde "uygulanmaz" notuyla kalır |
| sentez | Birden çok kaynaktan ya da akıl yürütmeden türetilmiş kural veya eşik | Evet, ama "öneri, kalibre edilecek" notuyla; ilk kendi kohort verisinde güncellenir |

Etiket güvenden ayrıdır: "doğrulandı" bir iddia düşük güvenli olabilir (vendor verisi, katılımcı tahmini, küçük örneklem). Bu durumda metinde güven notu yazılır (ör. "katılımcı tahmini", "tek ajans verisi") ve eşik kapı ölçütü olarak kullanılmaz.

v1 durum ifadelerinin v2 karşılığı:

| v1 (§15.1) | v2 etiketi |
|---|---|
| Doğrulandı, Uyumlu | doğrulandı |
| Düzeltildi, Yanlış (doğrusu yazılarak) | düzeltildi |
| Doğrulanamadı, Doğrulanmadı, Hafıza | doğrulanmadı |
| Kısmen, Yön doğru rakam eski | doğrulanmayan kısım için doğrulanmadı |
| Folklor | folklor |

Araştırma dosyalarının "Doğrulama notları" tablosu bağlayıcıdır: "teyit" → doğrulandı, "düzeltildi" → düzeltilmiş hal, "doğrulanamadı" → doğrulanmadı. Birleşik açık doğrulama listesi Bölüm 22.4'te.

### 0.6 Çalışma yeri ve devir

Bir yeteneğin hangi çalışma yerinde (cwd) koştuğu playbook metninde ya da katalogda yazılmaz; bu bilgi slot bağlamasının işidir. Her adım bir slot taşır (`slot:<id>`); slot kullanıcının ortamında bir yeteneğe repo dışı overlay ile bağlanır (`{master_local_dir}/appbuilder/tool-map.local.json`), bağ yoksa plugin varsayılanı ya da fallback talimatı çalışır (Bölüm 21). Orkestratör adımdan önce slot'u çözer ve bağın bulunulan yerde koşulabilir olup olmadığını kontrol eder.

| Çalışma yeri türü | Yol | Bu playbook'ta tipik iş | Örnek slot'lar |
|---|---|---|---|
| Artefakt kökü | `{artifact_root}/<slug>/` (profil `appbuilder.artifact_root`) | F0 iskeleti, brif, kapı paketleri, raporlar, devir | `slot:intake_brief`, `slot:report_writing`, `slot:lesson_capture`, `z2o-os:session-handoff` |
| İçerik ve yayın | Kullanıcının yayın hattı (profil `publishing.scheduler`) | İçerik üretimi ve yayın kuyruğu (F3 yayın metinleri, F7, F8) | `slot:content_pipeline`, `slot:publish_handoff` |
| Mağaza | Mağaza metadata ve export dosyalarının bulunduğu yer | Mağaza metadata, keyword, rakip sırası (F1-A, F1-B, F6) | `slot:aso_metadata`, `slot:aso_audit` |
| Kod reposu | Ürünün kendi reposu | Mimari, geliştirme, güvenlik taraması, koddan PRD (F1-B, F4, F5) | `z2o-os:session-handoff`, repo-yerel yetenekler (ör. `slot:usability_review` yalnız web sitesi reposunda) |
| Her yer | Herhangi bir cwd | Genel yöntemler ve workflow'lar | `slot:competitive_research`, z2o-os |

Ek kısıtlar:

| Kısıt | Kural |
|---|---|
| Gözetimsiz koşu | Profil `approval_gates.unattended: deny` ise gözetimsiz koşuda her yan etkili eylem `deny` olur: web yok (yalnız salt-okuma kamu mağaza araması), dışarı yazma yok, ücretli model çağrısı yok. Bu playbook'ta yalnız aylık `slot:aso_audit`, yerel dosyalardan Pazartesi tablosu iskeleti ve kapı paketi yaşlanma kontrolü gözetimsiz koşuya verilir |
| API toplama | ASC, Play, RevenueCat, PostHog toplama gözetimsiz koşuda değil, Pazartesi elle tetiklenen workflow'dadır; zamanlanmış toplama job'ı sonraki sürüm adayıdır (G4) |
| Mağaza API anahtarları | Mağaza API anahtarları agent tarafından okunmaz; Mod B verisi insanın koyduğu export dosyalarından gelir |
| Yalıtılmış kapsam | Bu hatta hiçbir çalışma yerinde yalıtılmış kapsam işi yapılmaz, içerik taşınmaz |

Çalışma yeri uyuşmazlığında devir protokolü:

1. Orkestratör adımın slot bağının gerektirdiği çalışma yeri ile mevcut cwd'yi karşılaştırır; uyuşmazlıkta adımı çalıştırmaz ve uyuşmazlığı bildirir. Sessizce z2o-os eşdeğerine düşmek yasaktır. → doğrula: `progress.md`'de uyuşmazlık satırı var.
2. `progress.md`'ye devir paragrafı yazılır (adım kimliği, hedef çalışma yeri, tarih). → doğrula: paragraf hedefi ve adım kimliğini içeriyor.
3. Oturum kapanışı: `z2o-os:session-handoff` ile devir belgesi. → doğrula: devir dosyası yazıldı.
4. Kullanıcı hedef çalışma yerinde yeni oturum açar; yeni oturum önce `state.json` ve `progress.md`'yi okur, kayıttaki adımdan devam eder. → doğrula: adım tamamlanınca `progress.md` devir paragrafı kapandı olarak işaretli.

Artefakt kökü tek ağaçtır çünkü `slot:intake_brief`, kapı paketleri ve G1 onay paketleri aynı ağaçtadır; bu sayede F1-A, F6 ve F7'nin birincil yetenekleri devirsiz ya da tek devirle çağrılır.

### 0.7 Agent okuma kuralı

Strateji metninin tamamı insan içindir. Agent yalnız kendi dalının süzülmüş görünümünü ve kendi fazının kartını okur; bağlam maliyeti bu kuralla düşürülür.

| Sıra | Dosya | Neden |
|---|---|---|
| 1 | `{artifact_root}/<slug>/state.json` | Tip, mod, faz, kapı sonuçları, türetilmiş ölçütler, bütçe kovaları |
| 2 | `{artifact_root}/<slug>/progress.md` (son girdi) | Kaldığı adım ve açık devir |
| 3 | `{plugin_root}/docs/playbook/<bölüm dosyası>` içinde faz yönteminin verdiği alt başlıklar | `paths.<dal>` ile süzülmüş tek dal okuması: ortak kurallar + yalnız kendi dalı + Mod B notu (gerekiyorsa) |
| 4 | `.appbuilder/workflow-catalog.yaml` içindeki kendi fazı (Operasyon kartının kaynağı) | Adım, slot, çıktı yolu, kapı |
| 5 | Adımın `girdi` alanındaki onaylı artefaktlar | Sonraki faz yalnız onaylı artefaktı okur |

Kurallar:

| Kural | Ayrıntı |
|---|---|
| Okumaz | Diğer dalların bölümleri, `research/` dosyaları, Ek G'nin tamamı (yalnız adımın atıf yaptığı satır), başka app'lerin klasörleri |
| Kapı dosyası | `gates/K*.md` agent tarafından yorumlanmaz; ölçütler `state.json` `criteria[]` üzerinden okunur |
| H bindirmesi | `hybrid: true` ise iki görünüm okunur (bireysel huni ve organizasyon hunisi), başka dal okunmaz |
| Dış içerik | Web tarayan araştırma agent'ı ile kullanıcı verisine erişen ya da dışa gönderen agent ayrıdır; araştırma çıktısı yalnız dosya olarak aktarılır (lethal trifecta ayrımı, bkz. Bölüm 4.6) |
| Bütçe | Hedef: faz başına agent okuma bütçesi 20k token altı (sentez, ölçülecek). Ölçüm Bölüm 4.7 metrikleriyle yapılır; Gün 60 ve Gün 90 kontrollerinde aşılıyorsa görünümler küçültülür |
