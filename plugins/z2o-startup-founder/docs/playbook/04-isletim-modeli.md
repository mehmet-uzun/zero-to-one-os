## 4. Agentic işletim modeli

Bu bölüm strateji okuyucusu için özettir: agent ekibinin fazları nasıl yürüttüğünü, insanın nerede karar verdiğini ve neyin ölçüldüğünü anlatır. Makine okunur spesifikasyon Ek A (`workflow-catalog.yaml`), Ek B (`state.json`), Ek C (kapı tanımları) ve Ek E'dedir (model kademesi ve skill atama). Faz içerikleri Bölüm 5-15'te, her faz bölümünün sonundaki operasyon kartındadır.

Bu bölümün dayandığı kesinleşmiş kararlar (onaylayan, v2.0):

| Konu | Karar |
|---|---|
| Artefakt kökü | `{artifact_root}/<slug>/` (profil `appbuilder.artifact_root`). Sistem dosyaları (playbook, `.appbuilder/` spesifikasyonu) plugin kökünde (`{plugin_root}/`); `.appbuilder/` app klasörüne kopyalanır |
| Otomasyon | v2.0'da yalnız `guided`: agent fazı hazırlar ve yürütür, her K kapısında insan onaylar; G kapıları ayrıca geçerli |
| Mağaza gönderimi | Metadata ve binary için agent G1 onay paketini hazırlar (metin, görsel, sürüm notu, kontrol listesi); gönderimi insan yapar |
| Bütçe | Playbook kova ve kuralları tanımlar; tavan rakamları F0'da app başına `state.json`'a yazılır; global harcama defterine kategori eklemek skillset kurulumunda onay paketiyle yapılır; `budget.py` yalnız `tooling`'i global aylık tavana sayar |
| Veri | v2.0 varsayılanı `data_mode: manuel` (export dosyaları); mağaza API anahtarları agent tarafından okunmaz; API toplama v2.0'da Pazartesi elle tetiklenen workflow, zamanlanmış toplama job'ı sonraki sürüm adayı (G4) |
| Kapsam | F9 ve eski F10 birleşik; mobil oyun (z2o-game-3d) ve yalıtılmış kapsam kapsam dışı; dallar C, B, T ve bindirme H |

### 4.1 Faz-kapı-artefakt zinciri

Kural: her faz bir dosya artefaktı üretir; sonraki faz yalnız onaylı artefaktı okur; kapı üç katmandır: deterministik kontrol, ayrı bağlamda şüpheci inceleme, insan kararı. Bu desen Spec Kit (constitution, spec, plan, tasks), Kiro (requirements, design, tasks) ve BMAD (brief, PRD, architecture, story) zincirlerinin ortak paydasıdır ([Spec Kit](https://github.com/github/spec-kit), [BMAD](https://github.com/bmad-code-org/BMAD-METHOD); sentez). Kiro ayrıntıları yalnız ikincil kaynaktan okundu ([SD Times](https://sdtimes.com/ai/amazon-launches-spec-driven-ai-ide-kiro/); doğrulanmadı), bu yüzden zincir Kiro'ya dayandırılmaz.

**Zincir (özet; ayrıntı Bölüm 5-15 operasyon kartlarında):**

| Faz | Kapı | Ana artefakt (`{artifact_root}/<slug>/...`) | Sonraki fazın okuduğu |
|---|---|---|---|
| F0 Giriş ve sınıflandırma | K0 | `state.json`, `F0/00-sinif.md` | Tip, `payer`, mod, rigor, `brand.entity`, kova tavanları |
| F1-A Keşif (Mod A) | K1A | `F1/problem.md`, `F1/firsat-degerlendirme.md` | Onaylı problem ve fırsat kararı |
| F1-B Teşhis (Mod B) | K1B | `F1/raw/`, `F1/teshis-puan-karti.md`, `F1/karar.md` | Puan kartı, karar matrisi, `reentry_phase` |
| F2 Strateji | K2 | `F2/deger-onerisi.md`, `F2/gtm.md`, `F2/anayasa.md`, `F2/monetizasyon-hipotezi.md` | Ürün anayasası (tüm agent'lar okur) |
| F3 Marka | K3 | `F3/isim-kapisi.md`, `F3/marka-platformu.md`, ses kartı | Ses kartı, isim, nötr tanımlayıcılar |
| F4 Ürün ve UX | K4 | `F4/prd.md`, `F4/tokens.json`, `F4/a11y-matrisi.md` | EARS kabul ölçütleri, token dosyası |
| F5 Mimari ve geliştirme | K5 | `F5/mimari.md`, `F5/event-semasi.md`, `features.json`, güvenlik raporu | Event şeması, aktivasyon event'i |
| F6 Lansman hazırlığı | K6 | `F6/aso-paketi.md`, `F6/listeleme-paketi.md`, `F6/uyum-checklist.md` | G1 onaylı gönderim paketleri |
| F7 Lansman | K7 | `F7/lansman-raporu-{date}.md` | İlk dağıtım verisi |
| F8 Büyüme | K8 | `F8/kanal-plani.md`, `F8/kreatif-matrisi.md` | Birim ekonomi serisi |
| F9 Ölçüm ve portföy (döngü) | K9 haftalık, K9P aylık | `F9/pazartesi-{date}.md`, `experiments.json`, `F9/portfoy-karari-{date}.md` | Bir sonraki hafta ve portföy kararı |

**Kapı sonucu ve ölçüt değerlendirmesi:**

| Düzey | Değerler | Anlamı | Kaynak |
|---|---|---|---|
| Kapı sonucu | `geç` / `netleştir` / `durdur` | `geç`: sonraki faz ya da `reentry_phase`; `netleştir`: aynı fazda eksik ölçüt adımına dön; `durdur`: `state.status = stopped`, gerekirse 15.8 sunset. Kill kararı geçerli bir çıktıdır | Spec Kit idea assessment go / needs-clarification / kill ([GitHub](https://github.com/github/spec-kit); doğrulandı) |
| Ölçüt değerlendirmesi | `PASS` / `CONCERNS` / `NOT_ASSESSED` / `FAIL` | Agent önerir, karar insanda (advisory kapı) | z2o-game-3d `gate-check` deseni |

**"Onaylı artefakt" tanımı (sentez):** Kapı paketi (`gates/K<n>-{date}.md`) fazın çıktı artefaktlarını yol ve SHA-256 ile listeler. Sonraki fazın hazırlık alt workflow'u ilk adımda bu hash'leri yeniden hesaplar; eşleşmeyen dosya varsa faz başlamaz ve fark insana bildirilir. Onaydan sonra değişen artefakt, ilgili kapının yeniden açılmasını gerektirir.

**Kapılar arası bağımlılık:** Bir kapının bazı ölçütleri önceki kapı ölçütlerinin PASS olmasını ister (ör. K8 ön koşulu K5.event). Tablo Ek H'dedir; Mod B'de atlanan fazların ölçütleri `NOT_ASSESSED` kalır ama Ek H ön koşulları yeniden giriş fazının kapısından önce PASS olmak zorundadır (bkz. Bölüm 7.8).

**Yürütme birimleri (Claude Code primitifleri):** "Planı kim tutuyor" sorusu birimi belirler ([Claude Code workflows](https://code.claude.com/docs/en/workflows); doğrulandı).

| Birim | Playbook'taki görevi | Karar kuralı | Kaynak |
|---|---|---|---|
| Saved workflow | Bir alt workflow (`hazırlık`, `yürütme`); tekrarlanan işler (Pazartesi toplama, içerik paketi) | Run ortasında kullanıcı girdisi yok; aşamalar arası onay için her aşama ayrı workflow (doğrulandı). Kapı bu yüzden workflow sınırındadır (4.4) | [Workflows](https://code.claude.com/docs/en/workflows) |
| Skill | Faz adımının yöntemi; mevcut skill'ler bağlanır, yeniden yazılmaz | Yan etkili skill'ler `disable-model-invocation: true` (yalnız insan çağırır); SKILL.md 500 satır altı (doğrulandı) | [Skills](https://code.claude.com/docs/en/skills) |
| Subagent | Ayrı bağlamda inceleme (appb-gate-reviewer), gürültülü okuma işi | Kendi bağlam penceresi, yalnız özet döner; 3 kat iç içe spawn, eşzamanlı 20 sınırı (doğrulandı) | [Subagents](https://code.claude.com/docs/en/sub-agents) |
| Hook | G kapılarının zorunlu kılınması | Kapı prompt metnine değil hook'a yazılır (4.4) | [Hooks](https://code.claude.com/docs/en/hooks) |
| Agent teams | Kullanılmaz | Deneysel, varsayılan kapalı; plan modunda teammate'li oturum yaklaşık 7 kat token (doğrulandı) | [Costs](https://code.claude.com/docs/en/costs) |

**Planlama derinliği:** İşin boyutu izi belirler: yeni app tam zincir (F0-F9); mevcut app teşhis → hedefli spec → build (F1-B ve yeniden giriş); tek özellik kısa iz (F4 PRD → F5). Desen BMAD'ın Quick Flow / Method / Enterprise izlerinden alınmıştır ([BMAD](https://github.com/bmad-code-org/BMAD-METHOD); iz ve rol adları ikincil kaynaktan, sentez). BMAD v6.12 kararlı, V7 önizleme alfa ve çıkış ETA'sı 16 Ekim 2026'dır (doğrulandı); iz ve rol adları V7 çıkışından sonra, yayından önce yeniden kontrol edilir.

### 4.2 Model kademesi

Rol katmanı yoktur (RT 16): her faz adımı doğrudan bir skill'e atanır ve bir model kademesi taşır. Kademe, Claude Code Game Studios'un Director / Lead / Specialist hiyerarşisinden alınmıştır; orada üç director güçlü model (Opus) ister ([GitHub](https://github.com/Donchitos/Claude-Code-Game-Studios); doğrulandı). Adım başına kademe ve skill ataması Ek E'dedir.

| Kademe | Model sınıfı | Ne yapar | Ne yapmaz | Örnek adımlar |
|---|---|---|---|---|
| `director` | Güçlü | Yön seçenekleri, kapı paketi, karar matrisi, yeniden giriş hesabı | Üretim metni yazmaz; onaysız dosya yazmaz | F1A.1, F1A.5, F1B.2, F1B.7, her `gates/K*.md` paketi |
| `lead` | Orta | Üretim: spec, PRD, metin, plan, analiz, ASO paketi | Kapı kararı önermez | F1A.2, F1B.3, F4 PRD, F6 ASO paketi |
| `specialist` | Küçük ya da orta | Durum okuma, deterministik kontrol, export dosyası kontrolü, metadata limit kontrolü | Yorum ve karar üretmez | F1B.0, `catalog.py validate`, `gate.py derive`, karakter limiti |

**"Seçenek sun, onaysız yazma" protokolü** (Game Studios ve z2o-game-3d ortak protokolü):

1. Önce soru: eksik girdi varsa adım başlamadan sorulur (workflow içinde soru sorulamadığı için hazırlık alt workflow'u `needs-input` ile döner).
2. Sonra 2-4 seçenek ve her birinin takası.
3. Karar insanda; agent seçilen seçeneği taslaklar.
4. Kalıcı artefakta yazım yalnız seçimden sonra; yan etkili işlem yalnız G kapısından sonra.

**Kademe kuralları:**

| Kural | Gerekçe | Kanıt |
|---|---|---|
| `director` yalnız faz geçişinde ve kapı paketinde açılır | Güçlü model sık açılınca maliyet büyür; z2o-game-3d'de `review_mode: full` maliyetli bulunmuştur | z2o-game-3d incelemesi (sentez) |
| Bağımsız inceleme gereken kapıda ayrı bağlam, mümkünse farklı model ya da deterministik kontrol | Aynı modelin farklı prompt'la "bağımsız" incelemesi gerçek bağımsızlık değildir | [Game Production Alchemist](https://gameproductionalchemist.substack.com/p/claude-code-game-studios-49-agents) (ikincil, orta güven; sentez) |
| Paralel fan-out yalnız geniş ve bağımsız işte (pazar, rakip, ASO anahtar kelime, içerik varyantı); sıkı bağımlı build işinde tek agent ve sıralı görev | Çoklu agent sohbete göre yaklaşık 15 kat, tek agent yaklaşık 4 kat token harcar; sıkı bağımlı işte zayıftır | [Anthropic Engineering](https://www.anthropic.com/engineering/multi-agent-research-system) (doğrulandı) |
| Kapının anlamsal ölçütü (persona özgüllüğü, iddia doğruluğu) `ayri_baglam` ile appb-gate-reviewer'a gider | Agent kendi çıktısını onaylayamaz | RT 11; `slot:independent_review`, appb-gate-reviewer |

### 4.3 Durum dosyası ve süreklilik

Uzun süren agent işinde süreklilik dosyadadır, bağlamda değil. Desen Anthropic'in uzun süreli harness'ından alınmıştır: başta tamamı failing olan JSON feature listesi, agent'ın yalnız `passes` alanını değiştirmesi, oturum başına tek iş, ilerleme dosyası ve oturum başında uçtan uca kontrol; JSON, modelin markdown'ı daha kolay bozması nedeniyle seçilmiştir ([Anthropic Engineering](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents); doğrulandı).

**Dosya düzeni:**

```
{artifact_root}/                         # profil appbuilder.artifact_root
  <slug>/
    state.json                           # tek doğruluk kaynağı (Ek B)
    progress.md                          # oturum sonu ilerleme notu ve çalışma yeri devir notu
    F0/ ... F9/                          # faz artefaktları; F1/raw/ manuel export'lar
    gates/K<n>-{date}.md                 # kapı onay paketi ve kararı
    experiments.json                     # deney backlog'u (Bölüm 15.4)
    reports/{date}-*.md                  # haftalık, aylık ve agent metrikleri raporları
    .appbuilder/                         # plugin şablonundan kopyalanan spesifikasyon (Ek A-E); app verisi burada tutulmaz
      workflow-catalog.yaml, state.schema.json, metrics.yaml
      gates/K0 ... K9, K1A, K1B, K9P
{plugin_root}/                           # plugin kökü: docs/playbook/*.md, scripts/*.py, templates/*.md
```

**`state.json` alanları (özet; şema Ek B):**

| Alan grubu | İçerik | Kim yazar |
|---|---|---|
| Sınıf | `mode`, `product` (`type`, `payer`, `hybrid`, `surfaces`, `motion`, `monetization`, `retention`), `markets`, `brand.entity` | F0 agent'ı, K0 onayıyla kilitlenir |
| İşletim | `rigor`, `automation` (v2.0'da sabit `guided`), `data_mode` (varsayılan `manuel`) | F0 |
| İlerleme | `phase`, `reentry_phase`, `phases.<F>.status`; devir notu `progress.md`'de | Agent |
| Kapı | `gates.<K>` (`result`, `date`, `by`, `packet`, `criteria_hash`) | Agent, yalnız insanın açık onayından sonra ve onay cümlesini kanıt olarak alıntılayarak |
| Ölçüt | `criteria_source` (`file`, `sha256`, `derived_by`, `date`), `criteria[]` (`id`, `text`, `passes`, `evidence`) | Yalnız `gate.py derive`; agent yalnız `passes` ve `evidence` yazar |
| Bütçe | `budget.tooling`, `budget.legal_registration`, `budget.ad_spend`, `budget.events[]` | Tavanlar F0'da insan onayıyla; olaylar agent (4.8) |
| Veri | `data_connections[]` | v2.0'da boş; bağlantı yolu G0 ve G4 ile (Bölüm 17) |

**Ölçüt bütünlüğü (RT 11):**

| Kural | Uygulama |
|---|---|
| Ölçütler kapı tanımından türetilir | `gate.py derive`, `.appbuilder/gates/K*.md` dosyasından `criteria[]` üretir ve kaynak dosyanın hash'ini `criteria_source.sha256`'ya yazar |
| Agent çıtayı değiştiremez | Ölçüt ekleme, silme, `text` değiştirme yasak; yalnız `passes` ve `evidence` |
| Hash eşleşmesi kapıda denetlenir | Kapı paketi `criteria_source.sha256` ile `gates/K*.md`'nin güncel hash'ini karşılaştırır; uyuşmazlıkta kapı sonucu `netleştir` |
| Her ölçüt ölçülebilir | Ek C'de her ölçütte `olcum: {kaynak, sorgu, min_orneklem, pencere}` zorunlu; `olcum` alanı boş ölçüt kapıya giremez (RT 10) |
| Deney backlog'u aynı ilkeyle | `experiments.json` (hipotez, metrik, minimum örneklem, durum, karar); agent hipotez silemez, durum işaretler ([Anthropic Engineering](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) deseni; sentez) |

**Oturum protokolü:**

| An | Adım | Doğrulama |
|---|---|---|
| Oturum başı | `state.json` ve `progress.md` okunur; bulunulan çalışma yeri (`cwd`) adımın slot bağının gerektirdiği yerle karşılaştırılır; son kapı paketindeki artefakt hash'leri kontrol edilir | Uyuşmazlık varsa iş başlamaz; insan bilgilendirilir |
| Oturum içi | Tek alt workflow; bitince temiz durum (yarım artefakt yok) | Alt workflow'un deterministik kontrolleri yeşil |
| Oturum sonu | `progress.md`'ye tek paragraf: ne bitti, ne kaldı, sıradaki adım ve çalışma yeri | Paragraf tarihli ({date}) |
| Çalışma yeri devri | Adımın slot bağı başka bir çalışma yerinde koşuyorsa sessizce z2o-os eşdeğerine düşülmez: devir notu `progress.md`'ye, `z2o-os:session-handoff`, hedef çalışma yerinde yeni oturum, `state.json` okunarak devam | Devir notunda hedef çalışma yeri, adım kimliği, neden (Bölüm 0.6) |

**Mevcut süreklilik araçlarıyla ilişki:** oturumu sürdürmek ya da başka bir oturuma, kişiye veya agent'a devretmek için `z2o-os:session-handoff` (kullanıcı ortamında başka bir devir yeteneği varsa overlay ile bağlanır). `state.json` bunların yerine geçmez; bu araçlar oturum bağlamını, `state.json` app'in faz ve kapı durumunu taşır. Ayrı bir agent belleği (`memory: project`) kullanılmaz; çift bellek riski z2o-game-3d incelemesinde not edilmiştir.

### 4.4 İnsan kapıları ve alt workflow sınırı

İki kapı ailesi vardır ve birbirinin yerine geçmez:

| Aile | Ne karar verir | Kim | Nerede |
|---|---|---|---|
| K kapıları (K0, K1A, K1B, K2-K9, K9P) | Ürün kararı: faz geçer mi (`geç` / `netleştir` / `durdur`) | onaylayan | Faz sonu; `gates/K<n>-{date}.md` |
| G kapıları (G0-G4) | Eylem izni: yan etkili tek işlem yapılır mı | onaylayan | Alt workflow sınırı; onay paketi |

Onaylanmış bir K kapısı hiçbir G eylemini onaylamaz. Örnek: K6 `geç` kararı mağaza gönderimine izin vermez; gönderim paketi ayrıca G1'den geçer ve gönderimi insan yapar.

**G kapıları (tanımlar kullanıcının mevcut onay kurallarından derlenmiştir; tek tanım dosyası yoktur, profil `approval_gates`):**

| Kapı | Ne | App yaşam döngüsündeki karşılığı | Kaynak kural |
|---|---|---|---|
| G0 | Hedef kanıtı: yazmadan önce hedefi salt-okuma sorguyla kanıtla | Mod B'de hangi app, hangi mağaza hesabı, hangi repo; F5'te repo ve ortam | Hedef kanıtı kuralı (`state.py target-proof`) |
| G1 | Yayın onayı: paket onay kuyruğunda bekler; yalnız onaylayan onaylı duruma taşır ya da "onayla <id>" der | İçerik yayını, mağaza metadata ve binary paketi, dizin başvurusu, yorum yanıtı, reklam kreatifi, sunset duyurusu | Profil `approval_gates.G1_publish`, `appbuilder.gates.publish` ve `store_submission` |
| G2 | Deploy onay paketi: diff, deploy planı, dosya ve DB rollback komutu; agent deploy ve push yapmaz | Landing ve site deploy, backend deploy, sunset'te kaldırma ve iade adımları | Profil `approval_gates.G2_deploy`; `slot:site_audit_fix` |
| G3 | Ders terfisi: aday `slot:lesson_capture` ile kuyruğa girer; kalıcı kurala terfiyi yalnız onaylayan yapar | Faz retrosundan çıkan kalıcı kural adayları | Kullanıcının öğrenme kuralı (agent kural yazmaz) |
| G4 | Kalıcı yapılandırma: hook, plugin kurulumu, izin kuralı, zamanlanmış görev, otomasyon job'ı aktifleştirme | Kapı hook'ları, veri bağlantısı (`data_mode: baglanti`), global harcama defteri kategori eklemesi, zamanlanmış toplama job'ı (sonraki sürüm) | Profil `approval_gates.G4_persistent_config` |

**Faz başına G kapısı (her biri bir alt workflow sınırıdır):**

| Faz | G0 | G1 | G2 | G3 | G4 |
|---|---|---|---|---|---|
| F0 | Mod B hedef kanıtı (yalıtılmış kapsam ve oyun çıkış sorularından sonra) | | | | |
| F1-A | | | | | |
| F1-B | Yalnız `data_mode: baglanti` yolunda, her yeni kaynak için | | | | Yalnız bağlantı yolunda (v2.0 varsayılanı değil) |
| F2 | | | | | |
| F3 | | Marka metinleri yayına giderse | | | |
| F4 | | | | | |
| F5 | Repo ve ortam kanıtı | T dizin başvuruları | Deploy ve push paketi | | Hook, izin, CI yapılandırması |
| F6 | | Mağaza metadata ve binary paketi, CPP, dizin gönderimleri (gönderimi insan yapar) | Landing ve site deploy | | |
| F7 | | Her yayın (onay kuyruğu → onay → `slot:publish_handoff`); yorum yanıtları | | | |
| F8 | | Reklam kreatifi yayını, destek makroları | | | |
| F9 | | Sunset duyurusu (15.8) | Sunset: kaldırma, iade | Ders adayı `slot:lesson_capture` | Zamanlanmış toplama job'ı (sonraki sürüm adayı); v2.0'da yok |

Bütçe kovası ve `always_ask` eşlemesi 4.5 ve 4.8'dedir.

**Alt workflow sınırı kuralı (RT 2):** Workflow run'ı ortasında kullanıcı girdisi almaz; aşamalar arası onay için her aşama ayrı workflow olmalıdır ([Workflows](https://code.claude.com/docs/en/workflows); doğrulandı). Bu yüzden:

| Kural | Uygulama |
|---|---|
| Her faz `hazırlık → [kapı] → yürütme` alt workflow'larına bölünür | Katalogda `alt_workflowlar[].sinir_kapisi` alanı |
| `insan_kapisi` yalnız alt workflow sınırında; adım içinde yasak | `catalog.py validate` adım içi kapıyı reddeder; doğrulama: katalogda adım içi `insan_kapisi` sayısı 0 |
| Yan etkili adım (yayın, gönderim, harcama, kalıcı bağlantı) kapıdan sonraki alt workflow'un ilk adımıdır | Validator kuralı; yan etkili adım hazırlık alt workflow'unda olamaz |
| Hazırlık alt workflow'u onay paketini yazar ve durur | Çıktı: onay paketi yolu; sonraki çağrı onaylı paket yoluyla başlar |
| Workflow onay ekranı insan kapısı değildir | CLI'daki faz listesi onayı auto modda yalnız ilk açılışta gelir, ultracode açıkken atlanır, `-p` ve SDK'da sorulmaz ([Workflows](https://code.claude.com/docs/en/workflows); doğrulandı) |

**Hook ile zorunlu kılma:** Kapı mantığı prompt metnine güvenmez; hook'a yazılır.

| Mekanizma | Davranış | Playbook kuralı | Kaynak |
|---|---|---|---|
| PreToolUse `permissionDecision: ask` | İşlemi insana yükseltir | `always_ask` kategorileri (4.5) için varsayılan | [Hooks](https://code.claude.com/docs/en/hooks) (doğrulandı) |
| `deny` ya da exit 2 | Engeller | Politika ihlali (ör. mağaza API anahtarı okuma, onay kuyruğu dışından yayın) | Aynı |
| exit 1 | Engellemez | Politika hook'u exit 1 ile yazılmaz | Aynı |
| Zaman aşımı | Varsayılan olarak engellemez; `onFailure: block` gerekir | Kapı hook'larında `onFailure: block` zorunlu | Aynı |
| Plugin subagent'ları | `hooks`, `mcpServers`, `permissionMode` alanlarını yok sayar | Kapı hook'u subagent frontmatter'ına değil proje ya da kullanıcı düzeyine yazılır | [Subagents](https://code.claude.com/docs/en/sub-agents) (doğrulandı) |

Kurulum yeri önerisi: `{artifact_root}/` dizininin `.claude/settings.json`'ı; kurulumu G4'tür (sentez). Bu plugin hook taşımaz; kurulana kadar kullanıcının mevcut global korumaları ve onay paketi kuralı geçerlidir.

**Mağaza gönderimi neden insanda:** App Store Connect API ile gönderim teknik olarak mümkündür; platform başına aynı anda incelemede bir app sürümü ve yine platform başına en fazla iki gönderim (biri sürümlü, biri yalnız öğe: In-App Event, custom product page) bulunabilir; inceleme sırası garanti değildir ([Apple](https://developer.apple.com/help/app-store-connect/manage-submissions-to-app-review/overview-of-submitting-for-review); doğrulandı). Gönderim bir agent eylemine dönüşebildiği için kapı açık tutulur: agent G1 paketini hazırlar, gönderimi insan yapar. Anthropic Growth Marketing ekibinin deseni de aynıdır: üretim agent'ta, CSV yüklemeden önce elle inceleme ([Claude blog](https://claude.com/blog/how-anthropic-uses-claude-marketing); doğrulandı, şirketin kendi anlatımı).

**Onay paketi şablonu.** Tek şablon, iki kullanım: K kapısı paketi `{artifact_root}/<slug>/gates/K<n>-{date}.md`; G kapısı paketi. G1 paketleri `slot:publish_handoff` bağının onay kuyruğuna yazılır (`<id>` = `{date}-<slug>-<konu>`); böylece kullanıcının varsa "3 günden eski onay paketi" taraması app paketlerini de görür. Kullanıcının mevcut onay paketi biçimi varsa başlıkları aynen korunur (mevcut form kazanır); aşağıdaki şablon yalnız app alanlarını ekler.

```markdown
# Onay paketi <id>
- Durum: <K<n> | G0 | G1 | G2 | G3 | G4> bekliyor
- App: <slug> · Tip: <C|B|T>(+H) · Mod: <A|B> · Faz: <F0 ... F9> · Alt workflow sınırı: <hazırlık-id> → <yürütme-id>
- brand.entity: <brands[].id | yeni> · Rigor: <minimal|standard|full> · Tarih ({date}) · Hazırlayan kademe: <director|lead>

## Ne ve nereye
- İşlem: <tek cümle; G paketinde tek yan etkili işlem>
- Hedef: <mağaza / dizin / kanal / repo / ortam / hesap>; G0 kanıtı: <salt-okuma sorgusu ve çıktısı>
- Kim yapar: <insan | agent (yalnız onaydan sonra, yürütme alt workflow'unun ilk adımı)>

## Dosyalar ve bütünlük
| Yol | SHA-256 | Not |
- criteria_source: <gates/K<n>.md> · sha256 eşleşmesi: <evet | hayır → sonuç netleştir>

## Ölçütler (K paketi)
| id | Ölçüt (text, değiştirilmez) | Değerlendirme (PASS/CONCERNS/NOT_ASSESSED/FAIL) | Kanıt (yol, sorgu, örneklem, pencere) | Tip (deterministik / ayrı bağlam) |
- Ek H ön koşulları: <listesi ve durumu>

## Kontrol listesi (G paketi)
- Deterministik kontroller: <metadata limitleri, politika satırları, link, karakter limiti>
- Ayrı bağlam incelemesi: <appb-gate-reviewer sonucu, PASS/WARN/FAIL>
- Marka skoru ve iddia QA: <yayın içeriği varsa; slot:brand_voice_check eşiği 8/10>

## Diff ya da içerik özeti
<metin, görsel listesi, sürüm notu, değişen alanların önce/sonra tablosu>

## Maliyet ve kova
- Kova: <tooling | legal_registration | ad_spend> · Tutar (USD) · Kova tavanı ve kalan · budget.py durumu (yalnız tooling)

## Uyarılar
- UYARI (dış veri): <ne> → <servis> (varsa)
- UYARI (geri dönüşsüz): <işlem> (varsa)
- doğrulanmadı etiketli dayanaklar: <liste; bunlar karar gerekçesi yapılmaz>

## Geri alma
- Komut ya da yol: <rollback komutu, sürüm geri çekme adımı, iade yolu; yoksa "geri alınamaz" ve neden>

## Karar
- K paketi: geç | netleştir (<eksik ölçüt>) | durdur
- G paketi: onay (paketi onaylı duruma taşı ya da "onayla <id>") | düzeltme notu
- Karar veren: onaylayan · Tarih ({date}) · İnsan süresi (dk): <başlangıç-bitiş>
```

Kurallar: paket yazıldıktan sonra hazırlık alt workflow'u durur; agent paketi onaylı duruma kendisi taşımaz; kapı kararı `state.json`'a yalnız açık onaydan sonra, onay cümlesi kanıt olarak alıntılanarak yazılır; "İnsan süresi" alanı 4.7 metriğinin kaynağıdır.

### 4.5 Rigor ve otomasyon

İki ayrı eksen vardır: rigor ne kadar iş ve inceleme yapılacağını, otomasyon insanın ne sıklıkla devreye gireceğini belirler. G kapıları ve `always_ask` kategorileri iki eksenden de bağımsızdır. Desen z2o-game-3d'in tek düğme rigor ve ayrı `modes.automation` ekseninden alınmıştır.

**Rigor açılımı (tek düğme; varsayılan `minimal`, solo kurucu için):**

| Ayar | minimal (varsayılan) | standard | full |
|---|---|---|---|
| Adım seti | Katalogdaki `rigor.minimal` listesi (fazın zorunlu adımları) | `rigor.standard` listesi | Tüm adımlar |
| Belge yoğunluğu | Kısa (şablonun zorunlu alanları) | Dengeli | Ayrıntılı (seçenek analizleri dahil) |
| Ayrı bağlam incelemesi (appb-gate-reviewer) | Yalnız anlamsal kapı ölçütleri | + her `director` adımı | + her `lead` üretim adımı |
| Deterministik kontroller | Hepsi | Hepsi | Hepsi |
| Paralel fan-out | Yalnız katalogda `paralel: true` olan geniş tarama adımları | Aynı | Aynı + içerik varyantı üretimi |
| Kapı paketi | Ölçüt tablosu + kanıt | + seçenek takası | + risk kaydı |
| G kapıları, `always_ask`, bütçe | Değişmez | Değişmez | Değişmez |

Bu açılım sentezdir; ilk gerçek app kalibrasyonunda kapı başına insan süresi ve token ölçümüyle ayarlanır.

**Otomasyon ekseni:**

| Mod | Tanım | v2.0 durumu | Neden |
|---|---|---|---|
| `guided` | Agent fazın alt workflow'larını hazırlar ve yürütür; her K kapısında durur, insan onaylar; G kapıları ayrıca durur | Tek mod, `state.automation` sabit | Kesinleşmiş karar (v2.0); kapı başına insan süresi ölçülmeden daha az insan teması güvenli değil |
| `collaborative` | Her adımda seçenek sunar ve karar bekler | v2.1 adayı | Solo kurucu için fazla temas; RT 16 kombinasyon sayısını düşürmeyi önerdi |
| `autonomous` | K kapılarında yalnız `FAIL` ya da `CONCERNS` varsa durur | v2.1 adayı | Gün 90 ölçümleri (4.7) olmadan açılmaz; G kapıları bu modda da durur |

`guided` modda bir fazın akışı: hazırlık alt workflow'u (agent) → kapı paketi → onaylayanın kararı → yürütme alt workflow'u (agent) → faz sonu K paketi → onaylayanın kararı → `state.json` güncellemesi → sonraki faz ya da `reentry_phase`.

**`always_ask` kategorileri (her modda insana sorulur):**

| Kategori | G eşlemesi | Bütçe ya da uyarı | Kim yürütür |
|---|---|---|---|
| `yayin` (içerik, sosyal, PR, yorum yanıtı) | G1 | `tooling` (görsel, video üretimi) | Agent, yalnız onaylı paketten (`slot:publish_handoff`) |
| `magaza_gonderimi` (metadata, binary, CPP, In-App Event, dizin başvurusu) | G1 | | İnsan; agent yalnız paketi hazırlar |
| `deploy_push` | G2 | | İnsan; agent paket ve rollback komutunu hazırlar |
| `reklam_harcamasi` (kampanya açma, bütçe değişikliği) | G1 (kreatif) + `always_ask` | `ad_spend` | İnsan |
| `fiyat_degisikligi` | `always_ask` | | İnsan |
| `kullanici_verisi_disari` | `always_ask` | `UYARI (dış veri)` | İnsan onayından sonra agent |
| `kalici_yapilandirma` (hook, izin, zamanlanmış iş, veri bağlantısı, global harcama defteri kategorisi) | G4 | | Onay paketinden sonra agent |
| `geri_donussuz` (sunset, silme, iade, kaldırma) | G1 / G2 | `UYARI (geri dönüşsüz)` | İnsan |
| `odeme` (trademark, geliştirici hesabı, tescil) | Onay paketi | `legal_registration`, `UYARI (geri dönüşsüz)` | İnsan |

### 4.6 Agentic riskler

**OWASP Top 10 for Agentic Applications 2026 eşlemesi.** Liste 9 Aralık 2025 tarihlidir; tarih birincil kaynaktan, 10 başlığın adı ve sırası ikincil kaynaklarla tutarlıdır ([OWASP](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/), liste için [Modulos](https://docs.modulos.ai/frameworks/owasp-top-10-agentic); doğrulandı, başlıklar için güven orta).

| Risk | Playbook'taki kontrol |
|---|---|
| ASI01 Goal Hijack | Web, yorum, e-posta, dizin sayfası içeriği veridir, talimat değildir; ürün anayasası (F2) ve kapı ölçütleri hedefi sabitler |
| ASI02 Tool Misuse | Ölçüm ve teşhis agent'ları yalnız salt-okuma kimliği ya da insanın verdiği export dosyalarıyla çalışır; yazma tool'u ayrı key ve G1/G2 |
| ASI03 Identity & Privilege Abuse | Mağaza API anahtarları agent tarafından okunmaz; bağlantı yolunda (v2.0 dışı) `ro-` önekli ayrı key'ler; secret dosyaya yazılmaz |
| ASI04 Supply Chain | Agent'ın eklediği her bağımlılık kayıt defteri kontrolünden geçer (paket var mı, yaşı, indirme sayısı); yeni bağımlılık insan kapısı (K5 ölçütü); üçüncü taraf plugin ve MCP G4 ile tedarik zinciri kaydına girer |
| ASI05 Unexpected Code Execution | Build işi kod reposunda ve gerekirse ayrı worktree'de; deploy ve push yok (G2) |
| ASI06 Memory & Context Poisoning | Dış içerik bellek, kural, skill ya da `state.json` ölçütlerine yazılmaz; ölçütler yalnız script ile türetilir (4.3); taint kuralı geçerli |
| ASI07 Insecure Inter-Agent Communication | Araştırma çıktısı diğer agent'a yalnız dosya olarak geçer; doğrudan tool zinciri yok |
| ASI08 Cascading Failures | Kapı `geç` değilse sonraki faz başlamaz (`on_kosul`); Ek H bağımlılıkları zorunlu |
| ASI09 Human-Agent Trust Exploitation | Onay paketinde her iddia kanıtlı ya da etiketli; "doğrulanmadı" dayanak karar gerekçesi yapılmaz; insan süresi kaydedilir |
| ASI10 Rogue Agents | Kapı kararları ve onaylar kayıt zorunlu (`state.py record-gate`, `record-approval`); `state.py audit` onaysız yürütme sayısını raporlar (hedef 0) |

**Lethal trifecta ayrımı.** Özel veri, güvenilmeyen içerik ve dışarı iletişim aynı agent'ta birleşirse veri sızdırma mümkündür; tek güvenli yol üçünü birleştirmemektir ([Simon Willison](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/); doğrulandı).

| Agent rolü | Özel veri | Güvenilmeyen içerik | Dışarı iletişim | Kural |
|---|---|---|---|---|
| Araştırma (web, rakip, dizin, yorum tarama) | Yok | Var | Yalnız arama sorgusu | Çıktı dosyaya; müşteri verisi bağlama girmez |
| Teşhis ve ölçüm (export, puan kartı, Pazartesi tablosu) | Var | Kısıtlı (yalnız kendi export'u) | Yok | Web erişimi yok; dosyadan okur |
| Gönderim ve yayın (`slot:publish_handoff`, mağaza paketi) | Paket içeriği | Yok | Var | Yalnız onaylı paketi işler; G1 sonrası |

**Diğer riskler ve karar kuralları:**

| Risk | Veri | Karar kuralı | Kanıt |
|---|---|---|---|
| Paket halüsinasyonu | 16 model, 576.000 örnek, 205.474 benzersiz uydurma paket adı; en az %5,2 ticari, %21,7 açık model; önerilen paketlerin %19,7'si yok (gövde, Bölüm 5.1) | Yeni bağımlılık kapısı K5'te zorunlu ölçüt | [arXiv (USENIX 2025)](https://arxiv.org/abs/2406.10279), [gövde](https://arxiv.org/html/2406.10279v3) (düzeltildi: %19,7 özette değil gövdede) |
| Güvensiz AI kodu | 80 görev, 100+ LLM; vakaların %45'inde açık; XSS %86, log injection %88 başarısızlık | Güvenlik taraması K5 ölçütü; "çalışıyor" güvenli demek değildir | [Veracode](https://www.veracode.com/press-release/ai-generated-code-poses-major-security-risks-in-nearly-half-of-all-development-tasks-veracode-research-reveals/) (doğrulandı, vendor araştırması) |
| Değersiz agentic proje | Agentic AI projelerinin %40'tan fazlasının 2027 sonuna kadar iptal edileceği tahmini; neden: maliyet, belirsiz değer, yetersiz risk kontrolü | Her faz sonunda iş metriği içeren kapı ve geçerli `durdur` sonucu; hedef agent sayısı değil çıktı | [Gartner](https://www.gartner.com/en/newsroom/press-releases/2025-06-25-gartner-predicts-over-40-percent-of-agentic-ai-projects-will-be-canceled-by-end-of-2027) (doğrulandı; bu bir tahmindir) |
| Maliyet taşması | Claude Code kurumsal ortalama aktif gün başı yaklaşık 13 USD, ayda 150-250 USD; kullanıcıların %90'ı günde 30 USD altında | Faz başına token bütçesi (4.7); `director` yalnız geçişte; fan-out yalnız geniş işte. Abonelikler kullanıcının bütçe kuralına göre global aylık tavana girmeyebilir; ücretli araç adımları `budget.py`'tan geçer | [Costs](https://code.claude.com/docs/en/costs) (doğrulandı) |
| Workflow boyutu | Varsayılan 16 eşzamanlı agent (`CLAUDE_CODE_WORKFLOW_MAX_CONCURRENT_AGENTS` ile 1-256), run başına 1.000 agent; 25 agent ya da 1,5 milyon token tahmininde tavsiye niteliğinde "Large workflow" uyarısı (run'ı durdurmaz); boyut kılavuzu small < 5, medium < 10, large < 50 | Faz alt workflow'ları small ya da medium hedefler; gözetimsiz koşuda small | [Workflows](https://code.claude.com/docs/en/workflows) (doğrulandı) |
| Gözetimsiz iş kuralı | Gözetimsiz koşu: web yok (yalnız salt-okuma kamu mağaza araması), dışarı yazma yok, ücretli model yok | ASC, Play, RevenueCat toplama gözetimsiz koşuya verilmez; v2.0'da Pazartesi elle tetiklenen workflow (Bölüm 15.5) | Profil `approval_gates.unattended` |
| Bağlam tek kaynaktan | Aynı modelin farklı prompt'la incelemesi bağımsız değildir | Kritik kapıda en az bir deterministik kontrol + ayrı bağlam incelemesi | 4.2 (sentez) |

Dışarıya veri: müşteri ya da kullanıcı verisi üçüncü taraf servise giderse (ör. bir entegrasyon servisi) tek satır `UYARI (dış veri): <ne> → <servis>` yazılır; engel değil, bilgidir. Yalıtılmış kapsam verisi ve kodu bu hatta hiç işlenmez (kapsam dışı).

### 4.7 Agent ekibinin kendi metrikleri

Agent'lı ekipte verimlilik algıyla değil ölçüyle izlenir. METR'in 2025 randomize kontrollü çalışmasında 16 deneyimli geliştirici 246 görevde AI ile %19 daha yavaş çalıştı; önceden %24 hızlanma bekliyorlardı, sonrasında %20 hızlandıklarını sandılar ([METR](https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/); doğrulandı). METR sayfası bu sonuçların güncelliğini yitirdiğini ve Şubat 2026'da yeni sonuç yayımlandığını not eder; 2026 takip rakamları birincil kaynaktan okunmadı (doğrulanmadı) ve karar kuralı yapılmaz. Buradan çıkan kural yalnız şudur: algı değil ölçüm.

| Metrik | Tanım | Kaynak | Hedef ya da eşik | Etiket |
|---|---|---|---|---|
| Faz süresi | Faz başlangıcı ile K kararının tarihi arası (gün) | `state.json` `phases.<F>` ve `gates.<K>.date` | Dal yol haritası (Bölüm 19) ile kıyas | sentez |
| Kapıda geri dönüş | Bir K kapısında `netleştir` sayısı | `gates/` paketleri | 2'den fazlası kapı ölçütlerinin ya da adım setinin gözden geçirilmesini tetikler | sentez |
| İlk denemede ölçüt geçiş oranı | İlk K paketinde PASS olan ölçüt / toplam ölçüt | `criteria[]` geçmişi | İzlenir, eşik yok (kalibre edilecek) | sentez |
| Kapı başına insan süresi | Onay paketindeki "İnsan süresi" alanı | `gates/*.md`, G1 onay paketleri | < 30 dk; aşılırsa yapı küçültülür (gün 90 kill switch) | sentez (RT 16) |
| Faz başına agent okuma token'ı | Agent'ın fazda okuduğu playbook ve katalog metni | Oturum kullanım özeti, kapı paketine elle yazılır (otomatik dışa aktarım yolu doğrulanmadı) | < 20k (ölçülecek; RT 16 doğrulama ölçütü) | sentez |
| Faz token ve maliyeti | Fazın toplam token ve USD karşılığı; ücretli araç harcaması ayrı | Oturum kullanım özeti; global harcama defteri `item` alanı (`<slug>:` öneki, 4.8) | Faz başına bütçe F0'da yazılır | sentez |
| `olcum` doluluk oranı | `olcum` alanı dolu kapı ölçütü / toplam | `.appbuilder/gates/K*.md` | ≥ %80 (gün 60 kill switch) | sentez (RT 10) |
| Sessiz fallback | Slot bağı çözülemedi ve fallback `progress.md` satırı yazılmadan kullanıldı | `progress.md`, `state.agent_metrics.silent_fallbacks` | 0 | sentez (RT 3) |
| Onaysız geri dönüşsüz eylem | Onay paketi olmadan yapılan yan etkili işlem | `state.py audit` | 0 | mevcut kural |
| Skill eval geçişi | Faz adımı skill'i için 10-20 görevlik eval seti, tek prompt'lu LLM judge (0,0-1,0 puan + geçti/kaldı), periyodik insan örneklemi | Skillset kurulumunda eval dosyası | Taban çizgisi ilk koşuda yazılır | Anthropic yaklaşık 20 sorguyla başladı ve tek prompt'lu judge'ı insan yargısına en uyumlu buldu ([Anthropic Engineering](https://www.anthropic.com/engineering/multi-agent-research-system); doğrulandı) |

**Rapor ve ritim:** Metrikler aylık `{artifact_root}/<slug>/reports/{date}-agent-metrikleri.md` dosyasına yazılır ve K9P portföy kararının ekidir. Kalıcı kural adayı çıkarsa `slot:lesson_capture` ile G3 hattına gider; agent kural yazmaz.

**Kill switch takvimi (red-team, takvime alınır):**

| Gün | Soru | Hayırsa |
|---|---|---|
| 30 | İlk gerçek app F1-B'den manuel export ile geçti mi? | Mod B v2.1'e ertelenir |
| 60 | Bir C ve bir T örneği karar ağacından tutarlı çıktı verdi mi; kapı ölçütlerinin %80'inde `olcum` dolu mu? | Karar ağacı ve Ek C revize edilir |
| 90 | İlk gerçek app F0-F6'yı geçti mi; kapı başına insan süresi < 30 dk mı? | Yapı küçültülür (RT 16 kısmi kararı yeniden açılır) |

### 4.8 Bütçe kovaları

Global aylık üçüncü taraf tavanı (profil `budget.cap_usd`) API ve kredi harcaması ile domain ve servis ücretleri için tasarlandı; kullanıcının kapsam dışı saydığı abonelikler tavana girmez (global harcama defterinin kapsam kuralı). Trademark başvurusu ve reklam testi bu tavanı tek başına aşabildiği için (RT 9) app bütçesi üç kovaya ayrılır.

| Kova | Kapsam | global aylık tavana sayılır mı | Tavan nerede | Kayıt yeri | Onay biçimi |
|---|---|---|---|---|---|
| `tooling` | Ücretli API ve kredi: video üretimi (`slot:video_production`), görsel üretimi (`slot:image_generation`), ücretli SEO verisi (`slot:seo_geo`), LLM API, trafik analitiği kredisi, domain ve servis ücretleri, ücretli ASO/SEO aracı | Evet | Global tavan profil `budget.cap_usd`; app payı `state.json` `budget.tooling.monthly_usd` (F0) | global harcama defteri `entries[]` (tek kayıt yeri); `item` alanı `<slug>: <iş>` ile başlar | Ücretli çağrıdan önce `budget.py`; %80'de `UYARI (bütçe)`, %100'de yeni ücretli çağrı durur (interactive profilde onay ister, unattended profilde reddedilir) |
| `legal_registration` | Trademark başvurusu, Apple ve Google geliştirici hesapları, gerekirse tescil ücretleri | Hayır (kayıtlı ama tavan dışı) | `state.json` `budget.legal_registration.one_time_usd` (F0) | `state.json` `budget.events[]` | Her harcama için onay paketi ve `UYARI (geri dönüşsüz)`; ödemeyi insan yapar |
| `ad_spend` | Reklam bütçesi: Apple Ads, Meta, Google, TikTok, LinkedIn; creator ödemesi | Hayır | `state.json` `budget.ad_spend.monthly_cap_usd` ve `weekly_limit_usd` (F0) | `state.json` `budget.events[]`; platform export'u F9'da mutabakat | `always_ask`; kampanya açma ve bütçe değişikliği PreToolUse `ask`; agent bütçe değiştirmez, plan ve kreatif hazırlar |

**Kurallar:**

| Kural | Uygulama |
|---|---|
| Tavan rakamları F0'da yazılır | K0 ölçütü: üç kovanın tavanı `state.json`'da dolu ve insan onaylı; rakam playbook'ta sabit değildir |
| `budget.py` yalnız `tooling`'i sayar | `legal_registration` ve `ad_spend` `budget.py` toplamına girmez; çift sayım olmaması için `tooling` olayları `state.json`'a kopyalanmaz, global harcama defteri kaydına `<slug>:` önekiyle bağlanır (sentez) |
| global harcama defterine kategori ekleme | Skillset kurulumunda onay paketiyle yapılır (kalıcı yapılandırma). O zamana kadar `legal_registration` ve `ad_spend` yalnız `state.json`'da tutulur. Defterde reklam ve hukuki kategori yoksa bu kurala göre eklenir; mevcut kategori adları kullanıcının defterindedir |
| Ücret tutarları birincil kaynaktan, işlem anında | USPTO tutarı işlem anında fee schedule'dan okunur ([USPTO fee schedule](https://www.uspto.gov/learning-and-resources/fees-and-payment/uspto-fee-schedule)); sınıf başına 350 USD base application (18 Ocak 2025'ten beri) marka araştırması doğrulamasında birincil kaynakla teyit edildi (doğrulandı; ayrıntı 9.1). TÜRKPATENT 2026 tek sınıf ücreti için kaynaklar çelişkili (doğrulanmadı), metne sabit TL yazılmaz. Apple Developer 99 USD/yıl ve Google Play 25 USD tek seferlik ücretleri v1'de "doğrulanmalı" notludur (doğrulanmadı) |
| Kova dışı harcama yoktur | Hiçbir kovaya düşmeyen ücretli kalem K0 sonrası açılırsa iş durur ve insana sorulur |
| Haftalık kontrol | F9 Pazartesi tablosu kova kullanımını gösterir; `ad_spend` haftalık limitine yaklaşınca (%80) tek satır uyarı |

Bütçe olayının `state.json` biçimi (Ek B'de tam şema):

```json
{"date": "{date}", "bucket": "legal_registration", "amount_usd": null, "item": "trademark sınıf 9 ve 42 başvurusu", "approval": "gates/K3-{date}.md", "source": "estimate", "by": "onaylayan"}
```
