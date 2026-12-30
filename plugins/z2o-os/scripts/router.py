#!/usr/bin/env python3
"""Master yönlendirici: UserPromptSubmit hook'u ve paylaşılan CLI.

Hook modu (stdin'de hook JSON'u): iki aşamalı seçim.
  1. Tüm indeks (router/index.json + yerel overlay) üzerinde BM25 sıralaması ve "yöntem gerekli mi" kapısı.
     Kapı kapalıysa (saf açıklama sorusu, eşik altı skor, düşük kapsama) sessiz kalır.
  2. Eşiği geçen adayların SKILL.md açılışı ve "When to use" / "When not to use" bölümleri okunur,
     aday yeniden puanlanır; hepsi reddedilebilir. Aday sayısını skor belirler (mod "skor"): üst skorun rel
     oranını geçen her aday (yeniden puanlama havuzu "havuz"), topk_max (5) sınırına kadar. Uyumu 0 olan aday ilk 3'e girmez.
     mod "sabit" eski davranıştır (ilk topk aday).
  Aşama ve arketip: flowmap.classify istemden stage, growth, archetype ve bindirmeleri çıkarır; adayın "etiketler" alanı
  bunlarla eşleşirse skor (1 + etiket_carpan x eşleşme) ile çarpılır. flowmap slot birincilleri eşiği geçiyorsa adaylara
  eklenir; bindirme slotu (çocuk: privacy-compliance) her zaman eklenir ve ilk 2'ye (blokta görünür) alınır. Yeni ürün ya da
  servis niyeti (aşama fikir ve ürün arketipi) tasarım girişini (giris_birincili: brainstorm-to-design) havuza ve ilk 2'ye (blokta görünür) alır.
  Bağlama basılan blok: başlık, "Birincil: <ad> | <tek cümle neden> | <açma>", en çok 1 "Alternatif: <ad> | <açma>",
  varsa "Connector:" ve komut satırı; iki ya da daha çok yol varsa ortak kök başlıkta bir kez yazılır ($KOK).
Karar nesnesi am-route/1 (router/am-route.schema.json): her kararda bir satır <AM_ROUTER_EVENTS_DIR ya da
~/.claude/master-local/router>/route-events.jsonl (0600, O_NOFOLLOW; istem metni yok, yalnız prompt_hash). Profil
router.query_denylist terimlerinden biri istemde geçerse öneri basılmaz, olay status "denylist" ile yazılır (terim yazılmaz).
Harness istemleri (<agent-message alt ajan dönüşü, <task-notification, soru yanıtı vb.) öneri ve olay satırı almaz; <scheduled-task,
<heartbeat ve Codex stop-gate <task> istemi öneri almaz, Jev'e gitmez, olay status "zamanlanmis" ile yazılır. <cross-session-message
isteminde yalnız açılış ve kapanış etiketi sıyrılır, gövde yönlendirilir. transcript_path boşsa (kalıcı olmayan tek seferlik oturum)
öneri ve olay satırı yok. istemci alanı (claude, codex, null) betiğin kurulum yolundandır.
companies[].query_terms_file terimleri denylist'e eklenir; dosya okunamazsa fail-closed (her istem denylist sayılır).
Jev (tek giriş noktası sec_motor; tek yazıcı router.py): flags "jev-router" on, mode inject, istem true, JEV_ROUTER kill-switch
kapalı, z2o-router kurulu (session-rules UYARI satırıyla aynı koşul), girdi gerçek oturumdan (transcript_path dolu) ve istem
yeni hedefse (yerel süzgeçten geçen ya da yedek kapıda eylemli istem; takip, onay, sohbet, slash, denylist değil) jev_engine.py route
alt süreci 2 sn duvar saatiyle çağrılır. Yalıtım yapılandırılmamışsa status "skip", yalıtılmış cwd'de (izole_ok true değilse)
"isolated"; ikisinde de çağrı yok. Yük atma: Jev çağrısından önce T0'dan beri router.json jev_yuk_esik_s (varsayılan 1,0 sn) geçtiyse
çağrı yok, kol inject kalır, status "skip", jev_neden "yuk" (latency_ms null: Jev hata oranına girmez). Kontrol kolu: int(prompt_hash[:8], 16) % 100 < kontrol_orani x 100 ise kol "kontrol", Jev yok.
Birleştirme: Jev birincili (router'ın gönderdiği havuzda) p >= esik_sira (yalnız sıralama eşiği; yoksa esik_birincil) ise Birincil
olur, ardından p >= 0,10 olan Jev ikincisi ve yerel kalanlar gelir (ilk 3); altındaysa ilk alternatif olur ve Birincil yerel kalır;
needs_method_p < esik_gerekli ise blok basılmaz (status "sessiz"). Hata, zaman aşımı, anahtar yokluğu ya da
tavanda yerel blok basılır, status Jev'in durumudur. shadow modunda yerel blok basılır; ayrık çocuk (router.py --jev-golge) motoru
koşar ve aynı decision_id ile kol "shadow" ikinci satırı yazar. İstem metni motora yalnız stdin ile gider. Motor girdisi decision_id
ve route_prompt_hash (ham istemin prompt_hash'i) taşır; engine.jsonl satırı route-events satırına bunlarla bağlanır.
Jev akış alanları (aynı istekte stage, cluster, connector, complexity): Jev ok ve istem sessiz değilse yerel boş bıraktığı alanı
doldurur, yerel değer her zaman kazanır; stage, connector ve küme için eşik esik_birincil. stage cevabı yaşam döngüsü aşamasıysa
stage, büyüme aşamasıysa growth alanına (ikisi de boşken); connector yalnız gönderilen ve ücretli işaretli olmayan connector
(Connector: satırı); küme yalnız seçim boşken (geniş yönlendirme satırı, "diger" hariç); complexity effort'a (1-2 low, 3 medium,
4-5 high; tüketicisi yok, yalnız olay satırında, uygulanan sayılmaz, bloğa basılmaz). Jev'in doğrulanmış cevabı ve uyguladığı alanlar jev_akis nesnesinde.
Oturum hafızası: aynı yöntem ikinci kez yalnız adıyla anılır. SessionStart (clear, compact) olayına
kaydedilirse hafızayı sıfırlar. Alt ajan girdilerinde sessiz kalır. Her hatada ve zaman aşımında öneri vermeden çıkar (fail-open).
Ağ yok, LLM çağrısı yok, yalnız standart kütüphane.

CLI modu (which-skill ve değerlendirme kullanır):
  router.py --query "metin" [--top N] [--json] [--rerank]   sıralı yöntem listesi (önerilemeyenler dahil, bayrakla)
  router.py --eval fixtures.jsonl [--top 3]                  routing-eval biçimi {"intent", "expected", "accept"} ("none": öneri çıkmamalı)
                                                             ya da {"prompt", "beklenen"}; // ve # satırları atlanır; ilk N doğru oranı
  router.py --reset                                          (stdin'deki session_id için) öneri hafızasını sıfırlar
  router.py --plan "<hedef>" [--arketip auto|<ad>] [--asamalar auto|a,b] [--out <klasör>] [--json]
                                                             plan anı (sözleşme J, router/am-toolchain.schema.json): tüm havuz
                                                             (repo + native + overlay + connector), aşama başına 3-5 satır; --out
                                                             <klasör>/toolchain.json yazar (varsa gecmis'e ekler, row_id korunur);
                                                             --json nesneyi, yoksa tabloyu basar; kullanım hatası exit 2;
                                                             alarm hedefi ("alarm <kimlik>: ...", flowmap.py alarm) alarm_asama
                                                             birincilini aşamanın ilk satırına sabitler
  router.py --plan-karar <row_id> EVET|HAYIR --neden "<metin>" --out <klasör>
                                                             taahhüt kararının tek yazıcısı: satırın karar ve nedeni, gecmis'e
                                                             olay karar; dosya ya da satır yoksa exit 1, kullanım hatası exit 2

Ortam / yapılandırma (hepsi isteğe bağlı):
  MASTER_ROUTER_OFF=1, MASTER_ROUTER_DEBUG=1 (stderr'e skor), MASTER_ROUTER_LOG=<dosya> (karar günlüğü, jsonl),
  MASTER_ROUTER_REL (skor modunda üst skora oran, varsayılan 0.5), MASTER_ROUTER_TOPK_MAX (aday sınırı, varsayılan 5),
  MASTER_ROUTER_TOPK (sabit modda öneri sayısı, varsayılan 3, en çok topk_max), MASTER_ROUTER_GATE (0.3), MASTER_ROUTER_FITS (0.3),
  MASTER_ROUTER_ALWAYS ve MASTER_ROUTER_NEVER (virgüllü ad listeleri), MASTER_LOCAL_DIR (yerel overlay dizini),
  MASTER_ROUTER_CONFIG (JSON: mod, rel, topk_max, havuz, detay, always_listed, never_suggested, topk, shortlist, gate, fits, excerpt,
  budget_ms, etiket_carpan, flowmap, jev_yuk_esik_s), AM_ROUTER_EVENTS_DIR (route-events.jsonl dizini),
  MASTER_SETUP_STATE (/setup-doctor durum dosyası; eksik bağımlılığı olan yöntemin önerisine uyarı eklenir),
  MASTER_ROUTER_PLAN_TIMEOUT_S (plan anı Jev duvar saati sn, varsayılan ve en çok 15).
Yerel overlay: <MASTER_LOCAL_DIR ya da ~/.claude/master-local>/index.local.json (local_index.py üretir);
aynı adlı yöntem kütüphanedekini ezer.
Native katman (tek kaynak profile.router_native: profil router.native kanonik, yoksa router.json "native", varsayılan açık):
aynı dizindeki index.native.json (local_index.py --native). Connector girdileri (tur connector) yöntem adayı olmaz; istem
anında yalnız "Connector:" satırına girer (istem sunucu adını ya da esanlam terimini anıyorsa ya da seçilen yöntemin flowmap slotu
connector bağlıyorsa); yöntem önerisi yoksa satır tek başına basılır, claude.ai connector'ında ToolSearch anahtar kelimesiyle.
local_index.py --native yanına index.native.tf.marshal yazar (native girdilerin belge_tf sonucu); router onu yalnız okur ve
Python sürümü, index.native.json ve router.py sha256'sı eşleşirse kullanır, yoksa girdileri kendisi tokenize eder (çıktı aynı).
Repo ve yerel girdilerin tf'si MASTER_LOCAL_DIR/index.repo.tf.marshal'da (anahtar: Python sürümü, index.json ve index.local.json
sha256, router.py sha256, birleşik ad sırası); local_index.py (yerel indeks ve --native, --eskiyse dahil) yazar, router yalnız okur.
Zaman bütçesi (T0'dan beri): native katman native_budget_ms (yoksa budget_ms/2), ikinci aşama budget_ms aşılınca atlanır;
olay satırında native_atlandi ve rerank_atlandi.
Kimlik anahtarı tam addır (native: kendi tam adı; repo: z2o-os:<ad>, komut z2o-commands:<ad>); kaynağa göre bonus ya da ceza yok.
native_kota (2): sahiplik grubunda olmayan native girdi en çok bu kadar satır alır, tetik metni yazılmaz. Kapsamı project olan
native girdi yalnız cwd proje_yolu altındaysa aday olur. _meta istem_kapsami ({terimler, dosyalar}) taşıyan girdi yalnız istemde
terimlerden biri ya da cwd'de işaret dosyası varken aday olur (yerel seçim ve Jev havuzu).
uzunluk_taban (false): BM25 uzunluk normalizasyonunda ortalamadan kısa belge ortalama uzunlukta sayılır (kısa belgeye ek puan yok).
katman_istatistik (true): BM25 df ve belge sayısı yalnız repo katmanından (index.json), uzunluk ortalaması her belgenin kendi
katmanından (repo, yerel, native) gelir; overlay eklemek repo girdilerinin skorunu değiştirmez ve üstteki overlay girdisi kapıdan
geçemezse kapı repo üstüyle de denenir (overlay bir istemi tek başına sessize almaz). Kısa ve kalıbı
farklı overlay belgeleri (native yalnız tetik taşır) ortalamayı düşürüp uzun repo belgelerini cezalandırıyordu. Repo katmanı
boşsa tüm belgeler kullanılır; false eski karışık istatistiktir.
Sahiplik (router.json "sahiplik": <dosya>, MASTER_LOCAL_DIR altında; şema docs/reference/ownership.schema.json): grup üyeleri
skoru en yüksek üyenin yerinde "(alternatif: X)" olarak birleşir, sıra değişmez; dislanan üye satırı adlandırmaz. Yalnız taze tur "eval" kanıtlı "kanitli" kural
sırayı değiştirir ve yalnız "onay": true iken dislanan üyeyi gizler.
"""
import datetime, glob, hashlib, itertools, json, math, os, re, sys, tempfile, time
from pathlib import Path

T0 = time.monotonic()
KOK = Path(os.environ.get("CLAUDE_PLUGIN_ROOT") or Path(__file__).resolve().parent.parent)
INDEKS = KOK / "router" / "index.json"
YEREL_DIZIN = Path(os.environ.get("MASTER_LOCAL_DIR") or Path.home() / ".claude" / "master-local")
SADELESTIR = str.maketrans("çğıöşüâîûÇĞİÖŞÜ", "cgiosuaiucgiosu")
DURAK = set("""a an and are as at be by can do for from how i in is it me my of on or please the this to we what with you your
bir bu da de ile icin için ve veya ne nasil nasıl mi mı mu mü ben bana beni sen şu su o ki gibi daha en cok çok yap yapar misin
misin lutfen lütfen bunu sunu şunu olan olarak var yok
thanks thank good great nice cool fine okay ok yes sure hello hi hey there today looks look continue proceed next works
that these those then now just also
am was were been has have had does did will would should could nothing anything something everything
tamam tesekkurler teşekkürler evet hayir hayır merhaba selam guzel güzel harika peki devam""".split())
ALANLAR = {"ad": 3.0, "tetik": 2.0, "anahtar": 2.0, "ornek": 2.5, "etiket": 1.5, "amac": 1.0, "kume": 1.0}
K1, B = 1.4, 0.7
# gate ve fits varsayılan 0: Faz 4 ölçümünde (evals/routing) kapsama kapısı yöntemsiz istekleri hiç süzmedi ama gerçek isteklerdeki
# bağlam terimleri (dosya, ürün, alan adları) yüzünden doğru öneriyi kesti; ikinci aşamanın düşük uyum reddi de isabeti düşürdü.
# mod "skor" ve rel 0.5: 081026 ölçümünde (evals/routing, kapılı hook yolu) sabit top3'e göre beklenen yöntemin öneri kümesinde
# bulunma oranı dev .962->.979, held-out-2 .701->.816, held-out-3 .832->.897, persona .943->.990; ortalama 4-8 öneri; none sızıntısı aynı.
# topk_max 5 ve havuz 12 (311026): karar nesnesi 5 adayı taşır; bağlama en çok 2 yöntem basılır (ALTERNATIF_EN_COK);
# yeniden puanlama havuzu eski genişlikte (12) kalır, ilk 3 sırası değişmez. etiket_carpan 0.05: dev*.jsonl taramasında
# (0, 0.05, 0.1, 0.2, 0.3) strict top1 .855/.858/.856/.856/.852, top3 .967/.968/.968/.967/.963; en iyisi 0.05.
VARSAYILAN = {"mod": "skor", "rel": 0.5, "topk_max": 5, "havuz": 12, "detay": 3,
              "topk": 3, "shortlist": 3, "gate": 0.0, "fits": 0.0, "min_match": 3, "min_match_score": 25.0, "excerpt": 700, "budget_ms": 300,
              "always_listed": [], "never_suggested": [],
              "native": True, "native_kota": 2, "native_budget_ms": None, "sahiplik": None,
              "uzunluk_taban": False, "katman_istatistik": True, "etiket_carpan": 0.05, "sifir_uyum_oran": 0.7, "flowmap": True,
              "query_denylist": [], "jev_yuk_esik_s": 1.0}
# JEV-07 hit ölçümü: açılan önerilerin hepsi Birincil, alternatif açılışı 0; blok en çok 1 Alternatif satırı taşır.
ALTERNATIF_EN_COK = 1
GORUNUR = 1 + ALTERNATIF_EN_COK
# Saf açıklama sorusu: eylem fiili yoksa yöntem gerekmez.
ACIKLAMA = re.compile(r"^\s*(?:(?:can|could|would) you |please |lütfen |lutfen |bana )?(what is|what's|what are|what does|why|explain|define|how does|how do .{0,40} work|who is|who was|who are|when was|"
                      r"nedir|ne demek|neden|niçin|nicin|açıkla|acikla|anlat)\b", re.I)
# Türkçe kavram sorusu kalıbı cümle sonunda gelir: "Kubernetes'te pod nedir?"
SON_SORU = re.compile(r"\b(nedir|ne demek\w*|ne anlama gelir|ne işe yarar|ne ise yarar|karşılık gelir|karsilik gelir|farkı ne\w*|farki ne\w*)\s*[?.!]*\s*$", re.I)
# Kısa karşılaştırma ya da görüş sorusu: "test" gibi isim olarak geçen eylem kelimesine rağmen yöntem gerekmez.
KARSILASTIRMA = re.compile(r"\b(difference between|aras[ıi]ndaki (?:\w+ )?fark|which is better|is it better|daha iyi|sence|"
                           r"aynı şey mi|ayni sey mi|(?:the )?same thing|hangisi daha)\b", re.I)
# Soru eki ile biten kısa soru ("gerçek mi yoksa uydurma mı"), "kaç" sorusu ve yanıt dilini değiştirme isteği.
SORU_SONU = re.compile(r"\bm[ıiuü](?:yım|yim|sın|sin|dır|dir|ydı|ydi)?\s*[.!]*\s*$", re.I)
KAC = re.compile(r"\b(kaç|kac)\w*\b", re.I)
DIL_ISTEGI = re.compile(r"\b(türkçe|turkce|ingilizce|english|turkish)\s+(yaz|cevapla|cevap ver|anlat|söyle|soyle)\b|"
                        r"\b(answer|reply|respond|write) in (english|turkish)\b", re.I)
# Cümle içinde kavram sorusu: "idempotent ne demek, PUT ile POST için örnekle söyle" (kısa ve emir yoksa).
KAVRAM = re.compile(r"\b(ne demek|nedir)\b", re.I)
# Sohbet ve önemsiz tek satırlık düzenleme: yöntem gerekmez (eylem fiili olsa da).
SOHBET = re.compile(r"\b(naber|nasılsın|nasilsin|günaydın|gunaydin|iyi akşamlar|how are you|good morning|hava (çok|cok|nasıl|nasil)|"
                    r"kahve mi|çay mı|cay mi|ne yesem|sadece sohbet|sadece merak|just curious|small talk|"
                    r"(?:film|kitap|dizi|roman) öneri\w*|(?:film|kitap|dizi|roman) oneri\w*|"
                    r"recommend (?:me )?(?:a |an )?(?:good )?(?:[\w-]+ )?(?:novel|movie|book|film|show|series)|joke|şaka|saka|fıkra\w*|fikra\w*)\b", re.I)
# Konuşmanın kendisine dönük kısa mesaj (düzeltme, tekrar, biçim isteği) ve tek komutluk iş: yöntem gerekmez.
META = re.compile(r"^\s*(tamam|ok|okay|hayır|hayir|no|yes|evet|peki|great|thanks|teşekkür\w*|tesekkur\w*)\b[ ,.!]"
                  r"|\b(your last (answer|message|step)|previous (answer|message)|what did you just|bir önceki|bir onceki|az önce|az once|son cevab\w*)\b", re.I)
TEK_KOMUT = re.compile(r"^\s*(run|show|print|open|list|display|göster|goster|çalıştır|calistir|aç|ac|listele|yazdır|yazdir)\b"
                       r"|\b(göster|goster|çalıştır|calistir|listele|yazdır|yazdir)\s*[.!]?\s*$"
                       r"|\.\w{1,5}\b\S*\s+(?:\w+\s+)?(?:aç|ac)\s*[.!]?\s*$"
                       r"|^\s*(?:git\s+)?(?:switch|checkout)\s+(?:to\s+)?(?:the\s+)?[\w./-]+(?:\s+branch)?\s*[.!]?\s*$", re.I)
ONEMSIZ = re.compile(r"\b(typo|yazım hata\w*|yazim hata\w*|yazımını|yazimini|rename (?:the )?variable|değişken\w* adını|degisken\w* adini|adını .{1,40}değiştir|adini .{1,40}degistir|adını .{1,40}yap|adini .{1,40}yap|yeniden adlandır\w*|yeniden adlandir\w*|(?:kelimesini|ifadesini) .{1,40}(?:yap|değiştir|degistir)|"
                     r"indentation|girinti\w*|semicolon|noktalı virgül|line \d+|\d+\. ?satır\w*|\d+\. ?satir\w*|satır \d+|satir \d+)\b", re.I)
# Tek değerlik değişiklik: "version'ı 1.4.2 yap", "change the title to X". Kod ya da değer izi şart (dosya uzantısı, tırnak, sayı).
DEGER_DEGISTIR = re.compile(r"(\byap|\bçevir|\bcevir|olarak değiştir|olarak degistir)\s*[.!]?\s*$|\b(change|rename|set|replace)\b.{1,60}\bto\b", re.I)
# Kesme işareti yalnız tırnak olarak sayılır: harfler arasındaki ("Tailwind'e", "mockup'ı") Türkçe ektir.
DEGER_IZI = re.compile(r"\.\w{1,5}\b|[\"`]|(?<!\w)'|'(?!\w)|\d")
EYLEM = re.compile(r"\b(create|build|write|fix|implement|add|make|generate|refactor|review|audit|deploy|install|set up|migrate|"
                   r"design|plan|debug|test|draft|analy[sz]e|optimi[sz]e|convert|extract|scrape|commit|push|revert|rollback|check|find|investigate|"
                   r"geri al|bul|kontrol|araştır|arastir|"
                   r"yaz|oluştur|olustur|düzelt|duzelt|kur|ekle|yap|incele|tasarla|planla|çevir|cevir|hazırla|hazirla|çıkar|cikar)", re.I)
# Yeni iş kurma niyeti; yakalanan grup fiilin nesnesidir ve ürün ya da işletme olmalıdır (giris_yedegi): "open a new Shopify store",
# "dükkan açmak istiyorum". Mevcut üründe iş ("start using ruff", "brainstorm names for my SaaS") nesne vermez.
YENI_IS = re.compile(r"\b(?:open|start|launch|build|creat|mak|want|need|develop)(?:e|ing)?\s+(?:up\s+)?(?:an?|another)\s+"
                     r"((?:(?!(?:for|in|on|to|with|that|which|from|and)\b)[\w-]+\s*){1,5})"
                     r"|((?:(?!için\b|icin\b)[\w-]+\s+){1,4})(?:aç(?:mak|alım|acağı[mz]|ıyoru[mz])|kur(?:mak|alım|acağı[mz]|uyoru[mz])|"
                     r"yap(?:mak|alım|acağı[mz]|ıyoru[mz])|geliştir(?:mek|elim|eceği[mz]|iyoru[mz])|başlat(?:mak|alım|acağı[mz]|ıyoru[mz]))\b", re.I)
# Bilgi sorusu: soru biçimi (?, soru eki, soru kelimesi) ve açık eylem emri yok. EYLEM kök eşleşir ("ekle" "eklenen"i de tutar);
# bu kurallar için tam kelime emir ve rica kipi gerekir, yoksa "kriterler hangileri, sadece liste" gibi sorular susmaz.
EMIR = re.compile(r"\b(yaz|yazın|oluştur|olustur|düzelt|duzelt|kur|ekle|yap|incele|tasarla|planla|çevir|cevir|hazırla|hazirla|çıkar|cikar|"
                  r"tara|ölç|olc|kıyasla|kiyasla|karşılaştır|karsilastir|göster|goster|aç|kapat|başlat|baslat|durdur|raporla|denetle|"
                  r"değerlendir|degerlendir|geliştir|gelistir|iyileştir|iyilestir|kodla|uygula|dök|dok|bul|araştır|arastir|"
                  r"kontrol et|test et|analiz et|\w+(?:alım|elim|alim)|\w+[aeıiuü]r m[ıiuü]s[ıiuü]n|"
                  r"write|create|build|fix|implement|add|make|generate|refactor|review|audit|deploy|install|set up|migrate|design|plan|"
                  r"debug|draft|analy[sz]e|optimi[sz]e|convert|extract|scrape|compare|measure|scan|run|check|find|test|rewrite|update)\b", re.I)
SORU_IZI = re.compile(r"\?|\bm[ıiuü](?:yım|yim|sın|sin|dır|dir|ydı|ydi)?\b|\b(hangi\w*|neyi|nedir|ne zaman|ne kadar|kaç\w*|kac\w*|kim\w*|nere\w*|niye|neden|"
                      r"ne olur|ne demek|what|which|when|who|where|why|how many|how much)\b", re.I)
# Sonda kısa cevap işareti: "sadece liste", "tek cümle", "kısa yorum", "hızlıca", "one line".
KISA_CEVAP = re.compile(r"\b(sadece liste|yalnız liste|yalniz liste|liste yeter|tek cümle\w*|tek cumle\w*|tek satır\w*|tek satir\w*|kısa yorum|kisa yorum|"
                        r"kısa fikir|kisa fikir|kısa cevap|kisa cevap|kısaca|kisaca|hızlıca|hizlica|in one (?:sentence|line)|one line|one sentence|"
                        r"briefly|quick answer|short answer|just (?:a |the )?list|list only)"
                        r"(?:\s+(?:yeter|yeterli|olsun|lütfen|lutfen|anlat|açıkla|acikla|söyle|soyle|please|is enough|is fine|explain))?\s*[?.!]*\s*$", re.I)
# Son cümleciği soru kelimesiyle ? ile biten kısa soru: "'0 2 * * *' ne zaman çalışır?", "eşik kaç milisaniye?", "karşılığı ne olur?"
# Tek cümleciktir (önünde bağlam cümlesi yok): "disk doldu, 3 GB kaldı, neyi silebilirim?" durum anlatır, yöntem isteyebilir.
SON_SORU_KELIME = re.compile(r"^(?:[^,;!?.]|\.(?!\s))*\b(ne zaman|kaç\w*|kac\w*|hangi\w*|neyi|ne olur|ne kadar|nere\w*)\b(?:[^,;!?.]|\.(?!\s))*\?\s*$", re.I)
# Kişinin kendi durumu için karar ya da tavsiye isteği ("hangi motoru kullanmalıyım", "neyi izlemeliyiz"): bilgi sorusu sayılmaz.
SAHSI = re.compile(r"\b\w+(?:malı|meli|mali)(?:yım|yim|yız|yiz|sın|sin)?\b|\b\w+(?:abilir|ebilir)(?:im|iz)\b|\b\w+(?:ayım|eyim|ayim)\b|"
                   r"\b(should (?:i|we)|can (?:i|we)|do (?:i|we))\b", re.I)
# Kısa takip istemi: önceki işe dönük tekrar, sıra ya da geri alma ("testleri tekrar koş", "sıradakine geç", "son değişikliği geri al").
TAKIP = re.compile(r"\b(tekrar|yeniden|bir daha|şimdi|simdi|sıradaki\w*|siradaki\w*|sonraki\w*|geri al\w*|geri dön\w*|geri don\w*|"
                   r"son değişikli\w*|son degisikli\w*|again|next (?:one|step)|undo|that last|once more)\b", re.I)
# Takip sözcüğü dışında yalnız bunlar kalırsa istem takiptir; iş nesnesi ya da fiil kalırsa ("login sayfasını tasarla") değil.
# Onay + zamirli tek fiil ("yes, go ahead and commit it"): onaydan ve "go ahead and"den sonra en çok iki sözcük, sonuncusu zamir.
ONAY_ZAMIR = re.compile(r"^\s*(?:(?:yes|yep|ok|okay|sure|evet|tamam|looks good|lgtm|great)\b[\s,.!]*)+(?:go ahead(?: and)?\s+)?"
                        r"(?:\w+\s+)?(?:it|that|this|them|bunu|onu|şunu|sunu)\s*[.!]*\s*$", re.I)
# Onay + nesnesiz genel fiil ("Evet, hazırla", "olur, başla", "devam et"): araya yalnız zamir ya da zarf girer, iş nesnesi
# girerse ("evet teklif hazırla") istem gerçek istektir.
ONAY_FIIL = re.compile(r"^\s*(?:(?:evet|tamam|ok|okay|olur|peki|yes|sure|hadi|haydi)\b[\s,.!]*)*"
                       r"(?:(?:bunu|onu|şunu|sunu|şimdi|simdi|hemen|lütfen|lutfen|go ahead and)\s+)?"
                       r"(?:hazırla(?:yalım|yabilirsin|yın)?|hazirla(?:yalim|yabilirsin|yin)?|yap(?:alım|alim|abilirsin)?|"
                       r"uygula(?:yalım|yalim|yabilirsin)?|başla(?:yalım|yabilirsin|yın)?|basla(?:yalim|yabilirsin|yin)?|"
                       r"yaz(?:alım|alim|abilirsin)?|ekle(?:yelim|yebilirsin)?|düzelt(?:elim|ebilirsin)?|duzelt(?:elim|ebilirsin)?|"
                       r"devam et|devam edelim|devam|go ahead|do it)"
                       r"(?:[\s,]+(?:lütfen|lutfen|hemen|o zaman|bunu|şunu|sunu|onu|please))?\s*[.!]*\s*$", re.I)
TAKIP_DOLGU = frozenset("harika tamam ok okay peki evet hadi perfect great nice please lütfen lutfen bir bu şu su "
                        "test testi testleri testler et koş kos çalıştır calistir geç gec dön don al öncekine oncekine "
                        "try do run it this that the last change step one".split())
HAFIZA_OMRU_ISTEK, HAFIZA_OMRU_SN = 30, 3 * 3600
PROFIL_ONBELLEK = {}  # süreç içi çözülmüş profil (profile.py load); testler temizler


def profil_yukle():
    """Çözülmüş profil ya da None (okuyucu yüklenemedi ya da hata: fail-open, varsayılanlar geçerli)."""
    if "prof" not in PROFIL_ONBELLEK:
        P = profil_okuyucu()
        try:
            PROFIL_ONBELLEK["prof"] = P.load() if P else None
        except Exception:
            PROFIL_ONBELLEK["prof"] = None
    return PROFIL_ONBELLEK["prof"]


def ayar():
    a = dict(VARSAYILAN)
    yol = os.environ.get("MASTER_ROUTER_CONFIG") or (YEREL_DIZIN / "router.json")
    rj = None
    try:
        rj = json.loads(Path(yol).read_text(encoding="utf-8"))
        a.update(rj)
    except Exception:
        pass
    prof, P = profil_yukle(), profil_okuyucu()
    if prof is not None and P is not None:
        try:
            a["native"] = bool(P.router_native(prof, rj if isinstance(rj, dict) else None))  # tek kaynak: profil kanonik
        except Exception:
            pass
        dl = (prof.get("router") or {}).get("query_denylist")
        a["query_denylist"] = [str(x) for x in dl if str(x).strip()] if isinstance(dl, list) else []
        terimler, a["_denylist_okunamadi"] = sirket_terimleri(prof)
        a["query_denylist"] += [x for x in terimler if x not in a["query_denylist"]]
    for env, anahtar, tip in (("MASTER_ROUTER_TOPK", "topk", int), ("MASTER_ROUTER_GATE", "gate", float),
                              ("MASTER_ROUTER_FITS", "fits", float), ("MASTER_ROUTER_REL", "rel", float),
                              ("MASTER_ROUTER_TOPK_MAX", "topk_max", int)):
        try:
            if os.environ.get(env):
                a[anahtar] = tip(os.environ[env])
        except ValueError:
            pass
    for env, anahtar in (("MASTER_ROUTER_ALWAYS", "always_listed"), ("MASTER_ROUTER_NEVER", "never_suggested")):
        if os.environ.get(env):
            a[anahtar] = [x.strip() for x in os.environ[env].split(",") if x.strip()]
    a["topk_max"] = max(1, int(a["topk_max"]))
    a["topk"] = max(1, min(int(a["topk"]), a["topk_max"]))
    a["_kurallar"] = sahiplik_oku(a.get("sahiplik"))
    return a


def sirket_terimleri(prof):
    """companies[].query_terms_file terimleri (satır başına bir, # yorum, boş satır atlanır) ve okunamayan dosya var mı.
    Okunamayan dosya fail-closed: terimler bilinmediği için denylist_eslesir her metni eşleşmiş sayar."""
    terimler, hata = [], False
    for c in prof.get("companies") or []:
        f = c.get("query_terms_file") if isinstance(c, dict) else None
        if not isinstance(f, str) or not f.strip():
            continue
        try:
            metin = Path(os.path.expanduser(f)).read_text(encoding="utf-8")
        except (OSError, ValueError):
            hata = True
            continue
        terimler += [x.strip() for x in metin.splitlines() if x.strip() and not x.strip().startswith("#")]
    return terimler, hata


def sahiplik_oku(dosya):
    """ownership.json kuralları; dosya verilmemişse, okunamazsa ya da bozuksa boş liste (fail-open)."""
    if not dosya or not isinstance(dosya, str):
        return []
    yol = Path(os.path.expanduser(dosya))
    try:
        veri = json.loads((yol if yol.is_absolute() else YEREL_DIZIN / yol).read_text(encoding="utf-8"))
        return [k for k in veri.get("kurallar", []) if isinstance(k, dict) and isinstance(k.get("grup"), list)]
    except Exception:
        return []


def anahtar(b):
    """Kimlik anahtarı: tam ad. Native girdi tam adını taşır; repo girdisi plugin önekini alır."""
    if b.get("tam"):
        return b["tam"]
    if b.get("kaynak") == "native":
        return b["ad"]
    on = "z2o-commands" if b.get("tur") == "command" else (b.get("plugin") or "z2o-os")
    return f"{on}:{b['ad']}"


def kimlikler(b):
    """Girdiyle eşleşen adlar: tam ad; repo girdisinde eski çıplak ad da (geri uyum)."""
    k = {anahtar(b)}
    if b.get("kaynak") != "native":
        k.add(b["ad"])
    return k


def gecen_ms():
    return (time.monotonic() - T0) * 1000


def tokenlar(metin):
    metin = metin.lower().translate(SADELESTIR)
    cikti = []
    for t in re.findall(r"[a-z0-9]+", metin):
        if len(t) < 2 or t in DURAK:
            continue
        if len(t) > 3 and t.endswith("s") and not t.endswith("ss"):
            t = t[:-1]  # İngilizce çoğul: "invoices" ile "invoice" aynı terim
        cikti.append(t)
        if len(t) >= 5:
            cikti.append(t[:5] + "*")  # kaba kök: Türkçe ekleri ve İngilizce çekimleri eşler
    return cikti


def belge_tf(b):
    """Belgenin ağırlıklı terim frekansları (BM25 tf). local_index.py --native önbelleği de bunu çağırır."""
    terimler = {}
    for alan, agirlik in ALANLAR.items():
        deger = b["ad"].split(":")[-1] if alan == "ad" else b.get(alan, "")  # ad: ns öneki olmadan, her kaynakta aynı biçim
        if isinstance(deger, list):
            deger = " ".join(deger)
        for t in tokenlar(deger):
            terimler[t] = terimler.get(t, 0.0) + agirlik
    return terimler


NATIVE_TF = "index.native.tf.marshal"  # local_index.py --native yazar; router yalnız okur
REPO_TF = "index.repo.tf.marshal"  # repo ve yerel indeks belgelerinin tf'si; local_index.py yazar, router yalnız okur
ONBELLEK = {"durum": None, "repo": None, "native_atlandi": False}  # son yukle: native ve repo tf önbelleği durumu, native bütçe atlaması
_ROUTER_SHA = []
CONNECTORLAR = []  # son native_oku'nun connector girdileri: yöntem adayı değil, yalnız "Connector:" satırı


def router_sha256():
    if not _ROUTER_SHA:
        _ROUTER_SHA.append(hashlib.sha256(Path(__file__).resolve().read_bytes()).hexdigest())
    return _ROUTER_SHA[0]


def onbellek_anahtari(veri):
    """Native tf önbelleğinin geçerlilik anahtarı: Python sürümü, index.native.json ve router.py sha256 (tokenizasyon kodu değişirse eski)."""
    return {"surum": 1, "python": sys.version, "native_sha256": hashlib.sha256(veri).hexdigest(), "router_sha256": router_sha256()}


def repo_tf_anahtari(repo_veri, yerel_veri, adlar):
    """Repo ve yerel tf önbelleğinin anahtarı: Python sürümü, index.json ve index.local.json sha256, router.py sha256 ve
    birleşik listenin ad sırası (yerel girdi aynı adlı repo girdisini ezer)."""
    return {"surum": 1, "python": sys.version, "repo_sha256": hashlib.sha256(repo_veri).hexdigest(),
            "yerel_sha256": None if yerel_veri is None else hashlib.sha256(yerel_veri).hexdigest(),
            "router_sha256": router_sha256(), "adlar": adlar}


def repo_belgeleri(dizin):
    """index.json ve <dizin>/index.local.json birleşimi (yerel girdi aynı adlı repo girdisini ezer) ve iki dosyanın ham baytları
    (yerel okunamazsa None). Router ve local_index.py aynı birleşimi kullanır."""
    repo_veri = Path(INDEKS).read_bytes()
    belgeler = json.loads(repo_veri.decode("utf-8")).get("belgeler", [])
    try:
        veri = (Path(dizin) / "index.local.json").read_bytes()
        ek = json.loads(veri.decode("utf-8")).get("belgeler", [])
        adlar = {b["ad"] for b in ek}
        return [b for b in belgeler if b["ad"] not in adlar] + ek, repo_veri, veri
    except Exception:
        return belgeler, repo_veri, None


def repo_tf_oku(anahtar_, dizin=None):
    """Önbellekteki tf listesi (birleşik repo ve yerel listesiyle aynı sırada) ya da None; ONBELLEK["repo"] nedeni taşır.
    Hiçbir dosya yazmaz; None durumunda belgeler eski yoldan tokenize edilir."""
    try:
        import marshal
        # security-ok: kullanıcının kendi MASTER_LOCAL_DIR dosyası (local_index.py yazar); marshal kod çalıştırmaz, yüklenen nesne
        # yalnız dict ve tf listesi olarak kullanılır; her hatada belgeler yeniden tokenize edilir (fail-open).
        ob = marshal.loads((Path(dizin or YEREL_DIZIN) / REPO_TF).read_bytes())
    except FileNotFoundError:
        ONBELLEK["repo"] = "yok"
        return None
    except Exception:
        ONBELLEK["repo"] = "bozuk"
        return None
    if not isinstance(ob, dict) or any(ob.get(k) != v for k, v in anahtar_.items()):
        ONBELLEK["repo"] = "anahtar uyuşmuyor"
        return None
    tf = ob.get("tf")
    if not isinstance(tf, list) or len(tf) != len(anahtar_["adlar"]) or not all(isinstance(x, dict) for x in tf):
        ONBELLEK["repo"] = "tf biçimi uyuşmuyor"
        return None
    ONBELLEK["repo"] = "kullanildi"
    return tf


def tf_onbellek_oku(veri, adet):
    """Önbellekteki tf listesi (ham native girdileriyle aynı sırada) ya da None: dosya yok, bozuk ya da anahtar eşleşmiyor.
    Hiçbir dosya yazmaz; None durumunda native girdiler eski yoldan tokenize edilir."""
    try:
        import marshal
        # security-ok: kullanıcının kendi MASTER_LOCAL_DIR dosyası (local_index.py yazar); marshal kod çalıştırmaz, yüklenen
        # nesne yalnız dict ve tf listesi olarak kullanılır, kod nesnesi çağrılmaz; her hatada eski yol (fail-open).
        ob = marshal.loads((YEREL_DIZIN / NATIVE_TF).read_bytes())
    except FileNotFoundError:
        ONBELLEK["durum"] = "yok"
        return None
    except Exception:
        ONBELLEK["durum"] = "bozuk"
        return None
    try:
        beklenen = onbellek_anahtari(veri)
    except Exception:
        ONBELLEK["durum"] = "anahtar hesaplanamadı"
        return None
    if not isinstance(ob, dict) or any(ob.get(k) != v for k, v in beklenen.items()):
        ONBELLEK["durum"] = "anahtar uyuşmuyor"
        return None
    tf = ob.get("tf")
    if not isinstance(tf, list) or len(tf) != adet or not all(x is None or isinstance(x, dict) for x in tf):
        ONBELLEK["durum"] = "tf biçimi uyuşmuyor"
        return None
    ONBELLEK["durum"] = "kullanildi"
    return tf


def native_oku(a):
    """Native katman. Zaman bütçesi yüklemeden önce ve sonra (skorlamadan önce) ölçülür; aşımda katman atlanır,
    repo ve yerel girdiler kalır. Native girdi plugin anahtarı taşımaz (toggle metni çıkmaz).
    Geçerli tf önbelleği varsa girdinin terimleri oradan gelir (_tf_ob; çıktı önbelleksiz yolla aynı)."""
    ONBELLEK["durum"] = None
    sinir = float(a.get("native_budget_ms") or float(a["budget_ms"]) / 2)
    if gecen_ms() > sinir:
        ONBELLEK["native_atlandi"] = True
        return []
    try:
        veri = (YEREL_DIZIN / "index.native.json").read_bytes()
        ham = json.loads(veri.decode("utf-8")).get("belgeler", [])
    except Exception:
        return []
    tf = tf_onbellek_oku(veri, len(ham))
    if gecen_ms() > sinir:
        ONBELLEK["native_atlandi"] = True
        return []
    CONNECTORLAR[:] = [b for b in ham if isinstance(b, dict) and b.get("tur") == "connector" and b.get("ad")]
    cikti = []
    for i, b in enumerate(ham):
        if isinstance(b, dict) and b.get("ad") and b.get("tetik") and b.get("tur") in ("skill", "workflow"):
            b = {k: v for k, v in b.items() if k not in ("plugin", "kayitli", "yerel", "tam")}
            b["kaynak"] = "native"
            if tf is not None and isinstance(tf[i], dict):
                b["_tf_ob"] = tf[i]
            cikti.append(b)
    return cikti


def yukle(a=None):
    """Repo ve yerel girdilerin tf'si MASTER_LOCAL_DIR/index.repo.tf.marshal'dan gelir (repo_tf_anahtari eşleşirse), yoksa
    tokenize edilir; hiçbir dosya yazılmaz. Native girdiler kendi önbelleğini native_oku'da alır."""
    a = a if a is not None else ayar()
    CONNECTORLAR[:] = []
    ONBELLEK["repo"], ONBELLEK["native_atlandi"] = None, False
    belgeler, repo_veri, yerel_veri = repo_belgeleri(YEREL_DIZIN)
    repo_n = len(belgeler)
    if a.get("native") is True:
        belgeler = belgeler + native_oku(a)  # native bütçesi önbellek okumasından önce ölçülür
    try:
        ob_tf = repo_tf_oku(repo_tf_anahtari(repo_veri, yerel_veri, [b.get("ad") for b in belgeler[:repo_n]]))
    except Exception:
        ob_tf = None
    if ob_tf is not None:
        for b, t in zip(belgeler, ob_tf):
            b["_tf_ob"] = t
    for b in belgeler:
        ob = b.pop("_tf_ob", None)
        b["_tf"] = ob if ob is not None else belge_tf(b)
    df, uzunluk, ort = istatistik(belgeler, a.get("katman_istatistik", True) is not False)
    if a.get("uzunluk_taban") is True:
        # Uzunluk tabanı: ortalamadan kısa belge BM25'te ek puan almaz. Uzunluk burada alan zenginliğini ölçer (native girdi
        # ornek, anahtar, amac taşımadığı için kısa), ayrıntı ya da odak değil; taban her belgeye aynı uygulanır.
        uzunluk = [max(x, ort) for x in uzunluk]
    return belgeler, df, uzunluk, ort


class Istatistik(dict):
    """df sözlüğü; n idf'nin belge sayısıdır (katman istatistiğinde repo katmanı, yoksa None: len(belgeler))."""
    n = None


def katman(b):
    return "native" if b.get("kaynak") == "native" else ("yerel" if b.get("yerel") else "repo")


def istatistik(belgeler, katmanli=True):
    """(df, uzunluk, ort). katmanli: df, n ve ort repo katmanından; repo dışı belgenin uzunluğu kendi katman ortalamasına göre
    ölçeklenir (uzunluk / ort belgenin kendi katmanındaki oranı). Repo belgelerinin girdisi overlaysiz koşuyla bit düzeyinde aynı."""
    uzunluk = [sum(b["_tf"].values()) for b in belgeler]
    ort = sum(uzunluk) / max(len(uzunluk), 1)
    katmanlar = [katman(b) if katmanli else "repo" for b in belgeler]
    if "repo" not in katmanlar:
        katmanlar = ["repo"] * len(belgeler)
    df = Istatistik()
    toplam = {}
    for b, k, u in zip(belgeler, katmanlar, uzunluk):
        s, c = toplam.get(k, (0, 0))
        toplam[k] = (s + u, c + 1)
        if k == "repo":
            for t in b["_tf"]:
                df[t] = df.get(t, 0) + 1
    if len(toplam) > 1:
        df.n = toplam["repo"][1]
        katman_ort = {k: s / c for k, (s, c) in toplam.items()}
        ort = katman_ort["repo"]
        uzunluk = [u if k == "repo" or not katman_ort[k] else u * ort / katman_ort[k] for k, u in zip(katmanlar, uzunluk)]
    return df, uzunluk, ort


def belge_sayisi(df, belgeler):
    return getattr(df, "n", None) or len(belgeler)


def idf(t, df, n):
    d = df.get(t, 0)
    return math.log(1 + (n - d + 0.5) / (d + 0.5))


EV_KOKU = r'(?:~|/(?:Users|home)/[^\s()|;,"/]+|/root|/private/tmp|/tmp/claude[^\s()|;,"/]*)'
TIRNAKLI_YOL = re.compile(r'@?"' + EV_KOKU + r'/[^"\n]*"')
MUTLAK_YOL = re.compile(r'(?<![\w$.~/])' + EV_KOKU + r'/[^\s()|;,"]+')
BAGLAM_DOSYALARI = {"claude.md", "claude.local.md", "agents.md"}


def _yol_yerine(m):
    ad = m.group(0).rstrip('"').rsplit("/", 1)[-1]
    return f" {ad} " if ad.lower() in BAGLAM_DOSYALARI else " "


def sorgu_metni(prompt):
    """BM25 sorgu metni: ev dizini yolları (~/, /Users/<ad>/, /home/<ad>/, /root/, /private/tmp/, /tmp/claude*;
    çıplak, tırnaklı ya da @mention) atılır, bilinen bağlam dosyasının adı (CLAUDE.md, AGENTS.md) kalır. Sistem ve API
    yolları (/var/log, /etc/..., /api/auth/login, /users/{id}) ile göreli @mention görev sinyali taşıdığı için kalır.
    Denylist, sahiplik ve Jev ham metni görür: yol parçaları (users, claude, md) yöntem seçmesin ama NDA terimi
    süzgeçten kaçmasın."""
    return MUTLAK_YOL.sub(_yol_yerine, TIRNAKLI_YOL.sub(_yol_yerine, prompt))


def ara(prompt, belgeler, df, uzunluk, ort):
    sorgu = set(tokenlar(sorgu_metni(prompt)))
    n = belge_sayisi(df, belgeler)
    # Terimler sabit sırada: küme sırası PYTHONHASHSEED'e bağlı, toplama sırası değişince eşit skorlu adayların sırası
    # süreçten sürece değişiyordu (aynı kod ve indeksle repo eval'de 20'den fazla fixture farklı çıkıyordu).
    agirlikli = [(t, idf(t, df, n)) for t in sorted(sorgu)]
    skorlar = []
    for i, b in enumerate(belgeler):
        s = 0.0
        for t, w in agirlikli:
            tf = b["_tf"].get(t)
            if not tf:
                continue
            s += w * tf * (K1 + 1) / (tf + K1 * (1 - B + B * uzunluk[i] / ort))
        if s > 0:
            skorlar.append((s, b))
    skorlar.sort(key=lambda x: -x[0])
    return skorlar, sorgu


def belirgin(sorgu, df, n, adet=8):
    """Sorgunun en ayırt edici (yüksek idf) terimleri; kapsama ölçümü bunlar üzerinden yapılır."""
    bilinen = [t for t in sorgu if df.get(t)]
    bilinen.sort(key=lambda t: (-idf(t, df, n), t))  # eşit idf'de ad sırası: seçilen terimler süreçten bağımsız
    return bilinen[:adet]


def kapsama(terimler, kume, df, n):
    """Belirgin terimlerin idf ağırlıklı kaçı `kume` içinde bulunuyor (0-1)."""
    toplam = sum(idf(t, df, n) for t in terimler)
    if toplam <= 0:
        return 0.0
    return sum(idf(t, df, n) for t in terimler if t in kume) / toplam


def bolum(metin, baslik_kalibi, sinir=600):
    m = re.search(rf"^##+\s*(?:{baslik_kalibi})\s*$\n(.*?)(?=^##+\s|\Z)", metin, re.S | re.M | re.I)
    return m.group(1).strip()[:sinir] if m else ""


def acilis(metin, uzunluk):
    govde = re.sub(r"^---\s*\n.*?\n---\s*\n", "", metin, count=1, flags=re.S)
    govde = re.sub(r"^\s*#.*\n", "", govde, count=1)
    return govde.strip()[:uzunluk]


def dosya_yolu(b):
    p = Path(b["yol"])
    if b.get("tur") == "command" and not p.is_absolute():
        return Path("/" + b["ad"])  # komutlar z2o-commands plugin'inde: dosya yolu yerine slash çağrısı gösterilir
    if b.get("plugin") and not p.is_absolute():
        return ek_plugin_yolu(b["plugin"], p)
    return p if p.is_absolute() else KOK / p


def ek_plugin_yolu(plugin, p):
    """Ek plugin dosyası. Repo düzeni: <repo>/plugins/<dizin>/... (KOK = <repo>/plugins/core).
    Kurulu önbellek: cache/<pazar>/<plugin-adı>/<sürüm>/... (KOK = cache/<pazar>/z2o-os/<sürüm>); önce çekirdekle aynı sürüm,
    sonra en yeni sürüm dizini. Hiçbiri yoksa repo yolu döner (okunamaz, ikinci aşama atlanır)."""
    repo = KOK.parent.parent / p
    if repo.is_file() or len(p.parts) < 3 or p.parts[0] != "plugins":
        return repo
    ic = Path(*p.parts[2:])
    pdir = KOK.parent.parent / plugin
    aday = pdir / KOK.name / ic
    if aday.is_file():
        return aday
    try:
        surumler = sorted((d for d in pdir.iterdir() if (d / ic).is_file()), key=lambda d: d.stat().st_mtime, reverse=True)
    except OSError:
        surumler = []
    return surumler[0] / ic if surumler else repo


def yeniden_puanla(aday, belirgin_terimler, df, n, a):
    """İkinci aşama: aday dosyasının açılışı ve bölümleriyle uyum. (fit, ret_nedeni)"""
    if aday.get("tur") == "command":
        return None, None  # komut dosyası başka plugin'de: ikinci aşama yok, birinci aşama skoru geçerli
    try:
        metin = dosya_yolu(aday).read_text(encoding="utf-8", errors="replace")
    except Exception:
        return None, None  # dosya okunamadı: ikinci aşama yok, birinci aşama skoru geçerli
    kullan = aday.get("tetik", "") + " " + aday.get("amac", "")[:500] + " " + acilis(metin, int(a["excerpt"])) + " " + bolum(metin, "when to use|use when|when to apply")
    hayir = bolum(metin, "when not to use|do not use|not for|skip when")
    k_kume = set(tokenlar(kullan))
    fit = kapsama(belirgin_terimler, k_kume, df, n)
    if hayir:
        yalniz_hayir = set(tokenlar(hayir)) - k_kume
        ret = kapsama(belirgin_terimler, yalniz_hayir, df, n)
        if ret >= 0.3 and ret > fit * 0.5:
            return fit, f"when-not-to-use eşleşti ({ret:.2f})"
    if fit < float(a["fits"]):
        return fit, f"uyum düşük ({fit:.2f})"
    return fit, None


def sessiz_kapi(prompt, eslesen_sayisi):
    """Yöntem gerektirmeyen istek türü (kapı adı) ya da None. Yöntem önerisi ve komut satırı için ortak."""
    kelime = len(prompt.split())
    if (ACIKLAMA.search(prompt) or (SON_SORU.search(prompt) and kelime <= 15) or (KAVRAM.search(prompt) and kelime <= 12)) \
            and not EYLEM.search(prompt):
        return "saf açıklama sorusu"
    # Kısa cevap istenen ya da soru kelimesiyle biten kısa bilgi sorusu; açık emir ("tara ve raporla", "yaz") varsa susmaz.
    if not EMIR.search(prompt) and not SAHSI.search(prompt) and ((KISA_CEVAP.search(prompt) and SORU_IZI.search(prompt) and kelime <= 20)
                                    or (SON_SORU_KELIME.search(prompt) and kelime <= 15) or (KAC.search(prompt) and kelime <= 7)):
        return "saf açıklama sorusu"
    if (KARSILASTIRMA.search(prompt) and "?" in prompt and kelime <= 25) or SOHBET.search(prompt) \
            or (ONEMSIZ.search(prompt) and kelime <= 20) or (META.search(prompt) and kelime <= 12 and not EYLEM.search(prompt)) \
            or (DEGER_DEGISTIR.search(prompt) and DEGER_IZI.search(prompt) and kelime <= 15) \
            or ("?" in prompt and kelime <= 15 and not EYLEM.search(prompt) and eslesen_sayisi < 4) \
            or (SORU_SONU.search(prompt) and kelime <= 15 and not EYLEM.search(prompt) and not EMIR.search(prompt) and eslesen_sayisi < 4) \
            or (DIL_ISTEGI.search(prompt) and kelime <= 6) \
            or (TEK_KOMUT.search(prompt) and kelime <= 6):
        return "sohbet ya da önemsiz düzenleme"
    if ONAY_ZAMIR.search(prompt) or ONAY_FIIL.search(prompt):
        return "takip istemi"
    if kelime <= 5 and TAKIP.search(prompt) and all(w in TAKIP_DOLGU for w in re.findall(r"\w+", TAKIP.sub(" ", prompt).lower())):
        return "takip istemi"
    return None


# ---- akış haritası (flowmap) -------------------------------------------------
_FLOWMAP = {}


def flowmap_modulu():
    """Aynı dizindeki flowmap.py; yüklenemezse None (aşama, arketip ve slot katkısı yok, seçim aynı kalır)."""
    if "m" not in _FLOWMAP:
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("am_flowmap", str(Path(__file__).resolve().parent / "flowmap.py"))
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            _FLOWMAP["m"] = m
        except Exception:
            _FLOWMAP["m"] = None
    return _FLOWMAP["m"]


def flowmap_yukle():
    """Harita (varsayılan + profil flowmap alanı + YEREL_DIZIN overlay'i), dizin başına bir kez; hata: None."""
    F = flowmap_modulu()
    if F is None:
        return None
    anahtar_ = str(YEREL_DIZIN)
    if _FLOWMAP.get("dizin") != anahtar_:
        try:
            prof = profil_yukle() or {}
            _FLOWMAP["fm"] = F.load(env={**os.environ, "MASTER_LOCAL_DIR": anahtar_}, profil=prof.get("flowmap") or {})
        except Exception:
            _FLOWMAP["fm"] = None
        _FLOWMAP["dizin"] = anahtar_
    return _FLOWMAP["fm"]


def akis_bilgisi(prompt, a):
    """(classify sonucu, slot nesneleri, bindirme birincilleri). flowmap kapalı ya da hatalıysa (None, [], [])."""
    if a.get("flowmap") is False:
        return None, [], []
    F, fm = flowmap_modulu(), flowmap_yukle()
    if F is None or fm is None:
        return None, [], []
    try:
        k = F.classify(prompt, fm)
        sl = F.slots(fm, k["stage"], k["archetype"], k["growth"], detay=True)
        bind = [s.get("birincil") for o in k["overlays"] for s in (fm.get("bindirme_slotlari") or {}).get(o) or [] if s.get("birincil")]
        return k, sl, bind
    except Exception:
        return None, [], []


def giris_birincili(akis):
    """Yeni ürün ya da servis niyeti (aşama fikir, ürün arketipi, büyüme işi ve kurucu hattı değil) tasarım girişine gider: fikir
    aşamasının ilk genel slot birincili (brainstorm-to-design). BM25 birincili akışla uyumsuzsa (etiketi aşama ya da arketiple
    eşleşmiyor; brief'teki build, test, npm kelimeleriyle build-fixer) birincil odur, uyumluysa ve ilk 2'de (blokta görünür) değilse
    ilk alternatif."""
    fm = flowmap_yukle() if akis else None
    if not fm or akis.get("stage") != "fikir" or akis.get("growth") or not akis.get("archetype"):
        return None
    if ((fm.get("arketipler") or {}).get(akis["archetype"]) or {}).get("hat") == "founder":
        return None
    sl = ((fm.get("asamalar") or {}).get("fikir") or {}).get("slotlar") or []
    return sl[0].get("birincil") if sl else None


def giris_yedegi(prompt, akis, belgeler, a, cwd=None):
    """Zayıf eşleşen yeni iş isteği (aşama fikir, ürün ya da kurucu arketipi, nesnesi o arketip olan YENI_IS) için fikir aşamasının slot
    birincilleri, arketip slotu önce. Uyan yoksa boş liste."""
    fm = flowmap_yukle()
    if not fm or akis.get("stage") != "fikir" or akis.get("archetype") in (None, BUYUME_ARKETIPI) or not any(
            flowmap_modulu().classify(m.group(1) or m.group(2), fm)["archetype"] == akis["archetype"] for m in YENI_IS.finditer(prompt)):
        return []
    yasak = set(a.get("never_suggested") or ()) | set(a.get("always_listed") or ())
    e = (fm.get("asamalar") or {}).get("fikir") or {}
    slotlar = ((e.get("arketip_slotlari") or {}).get(akis["archetype"]) or []) + (e.get("slotlar") or [])[:1]
    out = []
    for s in slotlar:
        b = next((b for b in belgeler if s.get("birincil") in kimlikler(b) and not kimlikler(b) & yasak and b.get("oneri", True)
                  and b.get("durum", "indeksli") in ("aktif", "indeksli") and kapsam_uygun(b, cwd)
                  and istem_kapsaminda(b, prompt, cwd)), None)
        if b is not None and not any(b is x for _, x, _ in out):
            out.append((0.0, b, None))
    return out


def etiket_hedefi(akis):
    return {f"{on}:{akis[k]}" for on, k in (("asama", "stage"), ("buyume", "growth"), ("arketip", "archetype")) if akis.get(k)}


def etiket_artisi(skorlar, akis, carpan):
    """Adayın etiketleri aşama, büyüme ya da arketiple eşleşirse skor (1 + carpan x eşleşme) ile çarpılır; sıra kararlı."""
    if not akis or carpan <= 0:
        return skorlar
    hedef = etiket_hedefi(akis)
    if not hedef:
        return skorlar
    yeni = [(s * (1 + carpan * len(hedef & set(b.get("etiketler") or ()))), b) for s, b in skorlar]
    yeni.sort(key=lambda x: -x[0])
    return yeni


def sifir_uyumu_ele(sonuc, oran=0.7):
    """Uyumu 0 olan (yeniden_puanla fit 0) ve skoru birincilin `oran` katından düşük alternatif ilk 3'e girmez: uyumlu adaylar
    öne geçer, o aday 4. sıradan itibaren kalır; yerine geçecek uyumlu aday yoksa sırası korunur. Birincil ve fit None dokunulmaz.
    Neden dar: 311026 dev ölçümünde uyumu 0 olan birincil %83 doğruydu (uyumlunun %86'sı) ve düz kural strict top3'ü .968'den
    .781'e düşürdü; oran 0.7 top3'ü korur (0.8'de .965, 1.0'da .956), dev'deki 936 öneriden 154'ünde sırayı değiştirir."""
    if len(sonuc) < 2 or not oran:
        return sonuc
    ust = sonuc[0][0]
    zayif = lambda x: x[2] is not None and x[2] <= 0 and x[0] < oran * ust
    kalan = sonuc[1:]
    ilk = [x for x in kalan if not zayif(x)][:2]
    return sonuc[:1] + ilk + [x for x in kalan if not any(x is y for y in ilk)]


def sec(prompt, a, belgeler, df, uzunluk, ort, rerank=True, hepsi=False, cwd=None):
    """Seçim hattı. Döner: (secilenler[(skor, belge, fit)], bilgi sözlüğü). `hepsi`: önerilemeyenleri de listele (CLI).
    bilgi["ek"]: {anahtar: {"alternatif": [belge], "not": [metin]}} sahiplik birleştirmesi; cwd: project kapsamı süzgeci.
    Yedek kapıda (eşleşme zayıf) istem bir bindirme (çocuk) ile birlikte aşama ya da arketip taşıyorsa bindirme birincili
    tek başına önerilir: çocuk kitleli ürün işi uyum satırı olmadan ilerlemesin. Fikir, araştırma ve fizibilite aşamasında
    yedek verilmez: ürün işi başlamadan uyum satırı birincil olmaz; yeni iş isteği giriş yöntemini alır (giris_yedegi)."""
    sonuc, bilgi = _sec(prompt, a, belgeler, df, uzunluk, ort, rerank, hepsi, cwd)
    akis = bilgi.get("akis") or {}
    if sonuc or hepsi or bilgi["kapi"] not in YEDEK_KAPILAR or not (akis.get("archetype") or akis.get("stage")) \
            or sessiz_kapi(prompt, 0):
        return sonuc, bilgi
    if akis.get("stage") in ERKEN_ASAMALAR:
        ek = giris_yedegi(prompt, akis, belgeler, a, cwd)
        if ek:
            bilgi["giris_yedegi"], bilgi["kapi"] = bilgi["kapi"], None
        return ek[: int(a.get("topk_max", 5))], bilgi
    bind = set(bilgi.get("bindirme") or ())
    ek = [(0.0, b, None) for b in belgeler if bind and kimlikler(b) & bind and b.get("oneri", True)
          and b.get("durum", "indeksli") in ("aktif", "indeksli") and kapsam_uygun(b, cwd)]
    if ek:
        bilgi["bindirme_yedegi"], bilgi["kapi"] = bilgi["kapi"], None
    return ek[: int(a.get("topk_max", 5))], bilgi


def _sec(prompt, a, belgeler, df, uzunluk, ort, rerank=True, hepsi=False, cwd=None):
    skorlar, sorgu = ara(prompt, belgeler, df, uzunluk, ort)
    bilgi = {"sorgu_terim": len(sorgu), "ust": round(skorlar[0][0], 2) if skorlar else 0.0, "kapi": None, "ret": []}
    akis, slotlar, bindirme = akis_bilgisi(prompt, a)
    bilgi["akis"], bilgi["slotlar"], bilgi["bindirme"] = akis, slotlar, bindirme
    if not skorlar:
        bilgi["kapi"] = "eşleşme yok"
        return [], bilgi
    n = belge_sayisi(df, belgeler)
    yasak = set(a["never_suggested"]) | set(a["always_listed"])
    if not hepsi:
        gorulen, suzulen = set(), []
        for s, b in skorlar:
            if b.get("oneri", True) and b.get("durum", "indeksli") in ("aktif", "indeksli") and not (kimlikler(b) & yasak) \
                    and kapsam_uygun(b, cwd) and istem_kapsaminda(b, prompt, cwd) and anahtar(b) not in gorulen:
                gorulen.add(anahtar(b))  # aynı anahtarlı girdi (ör. user ve project kapsamı) bir kez
                suzulen.append((s, b))
        skorlar = suzulen
        if not skorlar:
            bilgi["kapi"] = "önerilebilir aday yok"
            return [], bilgi
    enust = skorlar[0][0]
    esik = max(2.5 + 0.15 * len(sorgu), 0.4 * enust)
    belirgin_terimler = belirgin(sorgu, df, n)
    if not hepsi:
        kapi = kapi_denetimi(prompt, sorgu, skorlar[0], belirgin_terimler, df, n, a)
        if kapi and getattr(df, "n", None) and katman(skorlar[0][1]) != "repo":
            ust_repo = next((x for x in skorlar if katman(x[1]) == "repo"), None)
            if ust_repo is not None and kapi_denetimi(prompt, sorgu, ust_repo, belirgin_terimler, df, n, a) is None:
                kapi = None  # overlay üstte olsa da repo üstü kapıdan geçiyorsa overlaysız koşunun kararı korunur
        if kapi:
            bilgi["kapi"] = kapi
            return [], bilgi
    try:
        carpan = float(a.get("etiket_carpan") or 0)
    except (TypeError, ValueError):
        carpan = 0.0
    skorlar = etiket_artisi(skorlar, akis, carpan)
    enust = skorlar[0][0]
    skor_modu = a.get("mod", "skor") == "skor"
    aday = [(s, b) for s, b in skorlar if s >= esik] if not hepsi else skorlar
    if not hepsi and skor_modu:
        aday = [(s, b) for s, b in aday if s >= float(a.get("rel", 0.5)) * enust]
    genislik = max(int(a["shortlist"]), int(a.get("topk_max", 5)), int(a.get("havuz", 12))) if skor_modu else int(a["shortlist"])
    kisa = aday[:genislik] if not hepsi else aday[:max(genislik, 12)]
    if not hepsi:
        # flowmap: slot birincili eşiği geçiyorsa havuza girer; bindirme birincili (çocuk: privacy-compliance) her zaman girer
        slot_ids = {s.get("birincil") for s in slotlar if s.get("birincil")}
        var = {anahtar(b) for _, b in kisa}
        for s, b in skorlar:
            if anahtar(b) not in var and kimlikler(b) & slot_ids and s >= esik:
                kisa.append((s, b))
                var.add(anahtar(b))
        giris = giris_birincili(akis)
        if bindirme or giris:
            puan = {anahtar(b): s for s, b in skorlar}
            for b in belgeler:
                if anahtar(b) not in var and kimlikler(b) & (set(bindirme) | ({giris} if giris else set())) and b.get("oneri", True) and kapsam_uygun(b, cwd):
                    kisa.append((max(puan.get(anahtar(b), 0.0), esik), b))
                    var.add(anahtar(b))
    sonuc = []
    if rerank and gecen_ms() > float(a["budget_ms"]):
        # Bütçe aşımı: ikinci aşama (aday dosyalarını okuma) atlanır, birinci aşama sırası kalır. Kapılar birinci aşamada
        # geçildi ve skorlar hesaplandı; eskiden TimeoutError tüm öneriyi düşürüyordu. Native katman bütçesi yüklemede ölçülür.
        rerank = False
        bilgi["butce"] = "aşıldı: ikinci aşama atlandı"
    for s, b in kisa:
        fit, ret = yeniden_puanla(b, belirgin_terimler, df, n, a) if rerank else (None, None)
        if ret:
            bilgi["ret"].append(f"{b['ad']}: {ret}")
            if not hepsi:
                continue
        sonuc.append((s, b, fit))
    if rerank:
        sonuc.sort(key=lambda x: -(0.6 * x[0] / enust + 0.4 * (x[2] if x[2] is not None else x[0] / enust)))
    if not hepsi:
        tum = sonuc
        if rerank:
            try:
                sonuc = sifir_uyumu_ele(sonuc, float(a.get("sifir_uyum_oran", 0.7) or 0))
            except (TypeError, ValueError):
                pass
        for bid in bindirme:  # bindirme birincili blokta görünür (ilk GORUNUR)
            x = next((x for x in tum if bid in kimlikler(x[1])), None)
            if x is None or any(x is y for y in sonuc[:GORUNUR]):
                continue
            sonuc = [y for y in sonuc if y is not x]
            sonuc.insert(min(ALTERNATIF_EN_COK, len(sonuc)), x)
        x = next((x for x in tum if giris and giris in kimlikler(x[1])), None)
        if x is not None and sonuc and not etiket_hedefi(akis) & set(sonuc[0][1].get("etiketler") or ()):
            sonuc = [x] + [y for y in sonuc if y is not x]
        elif x is not None and sonuc and not any(x is y for y in sonuc[:GORUNUR]):
            sonuc = [y for y in sonuc if y is not x]
            sonuc.insert(1, x)
        sonuc = sahiplik_uygula(sonuc, a.get("_kurallar") or [], prompt, a, bilgi)
        sonuc = native_kota(sonuc, a, bilgi)
        sonuc = sonuc[: int(a.get("topk_max", 5)) if skor_modu else a["topk"]]
        if not sonuc:
            bilgi["kapi"] = "ikinci aşama hepsini reddetti"
    return sonuc, bilgi


def kapi_denetimi(prompt, sorgu, ust, belirgin_terimler, df, n, a):
    """Birinci aşama kapısı `ust` (skor, belge) üzerinden: geçerse None, yoksa ret nedeni."""
    if ust[0] < 2.5 + 0.15 * len(sorgu):
        return "skor eşiğin altında"
    ust_terimler = set(ust[1]["_tf"])
    # tam terim ya da kökü (ilk 5 harf) üst belgede geçen içerik terimleri: "invoices" ile "invoice" eşleşir
    eslesen = [t for t in sorgu if not t.endswith("*") and (t in ust_terimler or (len(t) > 5 and t[:5] + "*" in ust_terimler))]
    kapi = sessiz_kapi(prompt, len(eslesen))
    if kapi:
        return kapi
    if len({t for t in sorgu if not t.endswith("*")}) < 2:
        return "tek içerik terimi"
    # Faz 4 ölçümü: gerçek isteklerin %99'u en az 3 terim (ya da 2 terim ve yüksek skor) eşleştirir, yöntemsiz isteklerin çoğu 1-2
    if len(eslesen) < int(a["min_match"]) and not (len(eslesen) >= 2 and ust[0] >= float(a["min_match_score"])):
        return "az terim eşleşmesi"
    if kapsama(belirgin_terimler, ust_terimler, df, n) < float(a["gate"]):
        return "kapsama düşük"
    return None


def _gercek(yol):
    try:
        return os.path.realpath(os.path.expanduser(str(yol)))
    except Exception:
        return ""


def kapsam_uygun(b, cwd):
    """Native girdi: kapsam project ise yalnız cwd proje_yolu altındayken; kapali_projeler altında hiç. Diğerleri her zaman."""
    if b.get("kaynak") != "native":
        return True
    c = _gercek(cwd) if cwd else ""

    def altinda(p):
        p = _gercek(p) if p else ""
        return bool(c and p) and (c == p or c.startswith(p.rstrip(os.sep) + os.sep))
    if b.get("kapsam") == "project" and not altinda(b.get("proje_yolu")):
        return False
    return not any(altinda(p) for p in b.get("kapali_projeler") or [])


def istem_kapsaminda(b, prompt, cwd=None):
    """_meta istem_kapsami {terimler, dosyalar}: terimlerden biri istemde kelime başında (en çok 2 harfli terim tam kelime
    olarak) geçiyorsa ya da cwd'de dosyalar glob'larından biri varsa aday olur. Alan yoksa her istemde aday."""
    k = b.get("istem_kapsami")
    if not k:
        return True
    kelime = lambda t: " ".join(re.findall(r"[a-z0-9]+", str(t).lower().translate(SADELESTIR)))
    metin = " " + kelime(prompt) + " "
    for t in k.get("terimler") or []:
        w = kelime(t)
        if w and (" " + w + (" " if len(w) <= 2 else "")) in metin:
            return True
    c = _gercek(cwd) if cwd else ""
    return bool(c) and any(glob.glob(os.path.join(glob.escape(c), d)) for d in k.get("dosyalar") or [])


def tarih_oku(metin):
    """Kanıt tarihi: GGAAYY (141026) ya da ISO (2026-10-14)."""
    metin = str(metin or "").strip()
    try:
        if re.fullmatch(r"\d{6}", metin):
            return datetime.date(2000 + int(metin[4:]), int(metin[2:4]), int(metin[:2]))
        return datetime.date.fromisoformat(metin[:10])
    except ValueError:
        return None


def kanitli(k, bugun=None):
    """Kural sırayı değiştirebilir mi: durum kanitli, en az bir tur "eval" kanıtı gecerlilik_gun içinde ve kaynağı var olan dosya."""
    if k.get("durum") != "kanitli":
        return False
    bugun = bugun or datetime.date.today()
    try:
        gun = int(k.get("gecerlilik_gun", 90))
    except (TypeError, ValueError):
        return False
    for kn in k.get("kanit") or []:
        if not isinstance(kn, dict) or kn.get("tur") != "eval":
            continue
        t = tarih_oku(kn.get("tarih"))
        if not t or t > bugun + datetime.timedelta(days=1) or (bugun - t).days > gun:
            continue
        kaynak = Path(os.path.expanduser(str(kn.get("kaynak") or "").split("#", 1)[0]))
        if str(kaynak) not in ("", ".") and (kaynak if kaynak.is_absolute() else YEREL_DIZIN / kaynak).is_file():
            return True
    return False


def terim_var(terimler, prompt):
    """Terimlerden biri istemde kelime başında geçiyor mu (büyük küçük harf ve Türkçe karakter duyarsız, ekler serbest)."""
    sade = lambda m: " " + re.sub(r"[^a-z0-9]+", " ", str(m).translate(SADELESTIR).lower().translate(SADELESTIR)).strip()  # "İ" önce: lower() birleşik nokta bırakır
    p = sade(prompt) + " "
    return any(sade(t).strip() and sade(t) in p for t in terimler or [])


def kesme_terim_var(terimler, prompt):
    """terim_var; kesme işaretli terim ("drive'da") ham istemde kesmeyle eşleşir, sadeleşip "drive da" gibi sıradan kelime dizisine dönüşmez."""
    kn = lambda m: re.sub(r"\s+", " ", re.sub(r"[\u2019\u02bc\u00b4`]", "'", str(m).translate(SADELESTIR).lower().translate(SADELESTIR)))
    p = kn(prompt)
    kesmeli = [kn(t).strip() for t in terimler or [] if "'" in kn(t)]
    return terim_var([t for t in terimler or [] if "'" not in kn(t)], prompt) or any(
        t and re.search(r"(?<![a-z0-9])" + re.escape(t), p) for t in kesmeli)


def grup_adlari(k):
    adlar = set(k.get("grup") or []) | set(k.get("dislanan") or []) | {k.get("sahip")}
    adlar |= {x.get("sahip") for x in k.get("alt_isler") or [] if isinstance(x, dict)}
    return {x for x in adlar if isinstance(x, str) and x}


def sahiplik_uygula(sonuc, kurallar, prompt, a, bilgi, bugun=None):
    """Sahiplik kuralları (kesimden önce). Grubun adaylardaki üyeleri, grubun en üst sıradaki üyesinin yerinde tek satırda
    birleşir; diğerleri "(alternatif: X)" olur. Kanıtsız, süresi geçmiş ya da audit-tek kuralda satırı skoru en yüksek dislanan olmayan
    üye adlandırır (sıra değişmez, gizleme yok; dislanan üye alternatif olarak görünür). Kanitli kuralda istem bir alt iş terimiyle eşleşirse o alt işin sahibi geçerlidir; sahip, kendi
    skoru grubun üst skorunun en az rel katıysa grubun yerini alır; dislanan üye yalnız kural "onay": true iken gizlenir."""
    if not kurallar or not sonuc:
        return sonuc
    ek = bilgi.setdefault("ek", {})
    sira = list(sonuc)
    for k in kurallar:
        uyeler = grup_adlari(k)
        if not any(kimlikler(x[1]) & uyeler for x in sira):
            continue
        etkin = kanitli(k, bugun)
        dislanan = set(k.get("dislanan") or [])
        sahip = k.get("sahip")
        if etkin:
            sahip = next((x.get("sahip") for x in k.get("alt_isler") or [] if isinstance(x, dict) and x.get("sahip")
                          and terim_var(x.get("terim"), prompt)), sahip)
            if k.get("onay") is True and dislanan:
                gizle = {anahtar(x[1]) for x in sira if kimlikler(x[1]) & dislanan and sahip not in kimlikler(x[1])}
                if gizle:
                    bilgi.setdefault("gizlenen", []).extend(x[1]["ad"] for x in sira if anahtar(x[1]) in gizle)
                    sira = [x for x in sira if anahtar(x[1]) not in gizle]
        idx = [i for i, x in enumerate(sira) if kimlikler(x[1]) & uyeler]
        if not idx:
            continue
        yer = idx[0]
        # Satırı skoru en yüksek dislanan olmayan üye adlandırır; dislanan üye gizlenmediği her durumda alternatif olarak
        # görünür, satırın başına geçmez (yalnız ad değişir, satırın yeri değişmez).
        bas = next((i for i in idx if not (kimlikler(sira[i][1]) & dislanan)), yer)
        notlar = []
        if etkin:
            sahip_i = next((i for i in idx if sahip in kimlikler(sira[i][1])), None)
            if sahip_i is not None and sira[sahip_i][0] >= float(a.get("rel", 0.5)) * sira[yer][0]:
                bas = sahip_i
            else:
                if sahip_i is not None or terim_var(k.get("terim"), prompt):
                    notlar.append(f"sahiplik: {sahip} tercih edilir")
        if len(idx) == 1 and not notlar:
            continue
        birincil = sira[bas]
        kayit = ek.setdefault(anahtar(birincil[1]), {"alternatif": [], "not": []})
        for i in idx:
            if i == bas:
                continue
            eski = ek.pop(anahtar(sira[i][1]), {"alternatif": [], "not": []})
            for b in [sira[i][1]] + eski["alternatif"]:
                if all(anahtar(b) != anahtar(x) for x in kayit["alternatif"]):
                    kayit["alternatif"].append(b)
            kayit["not"].extend(n for n in eski["not"] if n not in kayit["not"])
        kayit["not"].extend(n for n in notlar if n not in kayit["not"])
        bilgi.setdefault("sahiplik", []).append(k.get("is") or sahip or "")
        yeni = []
        for i, x in enumerate(sira):
            if i == yer:
                yeni.append(birincil)
            elif i not in idx:
                yeni.append(x)
        sira = yeni
    return sira


def native_kota(sonuc, a, bilgi):
    """Sahiplik grubunda olmayan native girdiler en çok native_kota satır alır (yalnız router ile görünen yöntemlerin yerini almasın)."""
    try:
        kota = max(0, int(a.get("native_kota", 2)))
    except (TypeError, ValueError):
        kota = 2
    gruplu = set()
    for k in a.get("_kurallar") or []:
        gruplu |= grup_adlari(k)
    cikti, say = [], 0
    for x in sonuc:
        if x[1].get("kaynak") == "native" and not (kimlikler(x[1]) & gruplu):
            if say >= kota:
                bilgi.setdefault("kota_disi", []).append(x[1]["ad"])
                continue
            say += 1
        cikti.append(x)
    return cikti


# ---- oturum hafızası -------------------------------------------------------
def hafiza_yolu(oturum):
    guvenli = re.sub(r"[^A-Za-z0-9_-]", "", oturum or "")[:64]
    return Path(tempfile.gettempdir()) / f"master-router-{guvenli}.json" if guvenli else None


def hafiza_oku(oturum):
    yol = hafiza_yolu(oturum)
    bos = {"n": 0, "t": time.time(), "onerilen": {}}
    if not yol:
        return bos
    try:
        h = json.loads(yol.read_text(encoding="utf-8"))
        if time.time() - h.get("t", 0) > HAFIZA_OMRU_SN:
            return bos
        h["onerilen"] = {k: v for k, v in h["onerilen"].items() if h["n"] - v < HAFIZA_OMRU_ISTEK}
        return h
    except Exception:
        return bos


def hafiza_yaz(oturum, h):
    yol = hafiza_yolu(oturum)
    if not yol:
        return
    try:
        h["t"] = time.time()
        gecici = yol.with_suffix(".tmp")
        gecici.write_text(json.dumps(h), encoding="utf-8")
        os.replace(gecici, yol)
    except Exception:
        pass


def eksik_bagimlilik():
    """/setup-doctor durum dosyasından {bileşen: [eksik bağımlılıklar]}; dosya yoksa ya da bozuksa boş (fail-open)."""
    yol = os.environ.get("MASTER_SETUP_STATE") or (Path.home() / ".claude" / "zero-to-one-os" / "setup-state.json")
    try:
        veri = json.loads(Path(yol).read_text(encoding="utf-8")).get("eksik", {})
        return veri if isinstance(veri, dict) else {}
    except Exception:
        return {}


def gunluk(kayit, girdi=None):
    yol = os.environ.get("MASTER_ROUTER_LOG")
    if yol:
        try:
            with open(yol, "a", encoding="utf-8") as f:
                f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
        except Exception:
            pass
    if girdi is not None:
        jev_karsilastirma(kayit, girdi, bool(yol))


_PROFIL = []


def profil_okuyucu():
    """Aynı dizindeki profile.py (izole dizin tek okuyucusu); stdlib profile modülüyle çakışmasın diye importlib ile, adı
    am_profile. Yüklenemezse None (çağıran fail-closed davranır)."""
    if not _PROFIL:
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("am_profile", str(Path(__file__).resolve().parent / "profile.py"))
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            _PROFIL.append(m)
        except Exception:
            _PROFIL.append(None)
    return _PROFIL[0]


def jev_yalitik(P, st, b, cwd):
    """Jev dışarı gitmez: cwd yalıtılmışsa (yalnız izole_ok JSON true açar) ya da bir şirketin restricted_paths glob'u
    altındaysa (NDA/IP; izole_ok açmaz). Kontrol cwd tabanlıdır: şirket kökünden yazılan istem yalnız query_terms_file
    denylist'ine kalır."""
    return (b.get("izole_ok") is not True and P.is_isolated(cwd, st)) or P.restricted_path(cwd, prof=profil_yukle()) is not None


def jev_karsilastirma(kayit, girdi, log_acik=False):
    """z2o-router karşılaştırması: jev-router bayrağı açıkken (varsayılan açık) ya da MASTER_ROUTER_LOG varken
    <AM_JEV_ROUTER_DIR ya da ~/.claude/master-local/jev-router>/amcore.jsonl dosyasına öneri satırı (prompt metni yok,
    yalnız hash). Yalıtılmış dizinde (tek okuyucu profile.py isolation_state: AM_ISOLATED_DIRS, isolated-dirs.txt ve
    profil isolated_dirs[]; z2o-router ile aynı birleşim) yalnız bayrak "jev-router".izole_ok true ise yazar (Jev orada da
    çalışıyorsa karşılaştırma anlamlıdır), değilse yazmaz; liste hiç yapılandırılmamışsa, yapılandırma bozuksa ya da
    okuyucu yüklenemezse hiç yazmaz (fail-closed, MASTER_ROUTER_LOG açıkken de).
    Yönlendiricinin çıktısını değiştirmez; her hatada sessiz."""
    try:
        jr = (os.environ.get("JEV_ROUTER") or "").strip().lower()
        if jr and jr not in ("shadow", "inject") and not log_acik:
            return  # z2o-router ile aynı kural: tanınmayan her değer kapatır
        ev = Path.home()
        cwd = girdi.get("cwd") or os.getcwd()
        P = profil_okuyucu()
        st = P.isolation_state() if P else None
        if not st or not st["configured"] or st["error"]:
            return
        try:
            b = json.loads(Path(os.environ.get("AM_FLAGS_FILE") or ev / ".claude" / "master-local" / "flags.json")
                           .read_text(encoding="utf-8")).get("jev-router")
        except Exception:
            b = None
        b = b if isinstance(b, dict) else {}
        if not log_acik and b.get("on", True) is not True:
            return
        if jev_yalitik(P, st, b, cwd):  # z2o-router izole_izinli ile aynı kural: yalnız JSON true açar
            return
        import hashlib
        dz = Path(os.environ.get("AM_JEV_ROUTER_DIR") or ev / ".claude" / "master-local" / "jev-router")
        dz.mkdir(mode=0o700, parents=True, exist_ok=True)
        satir = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "session_id": str(girdi.get("session_id") or ""),
                 "prompt_hash": hashlib.sha256(str(girdi.get("prompt") or "").encode("utf-8", "replace")).hexdigest()[:16],
                 "onerilen": list(kayit.get("secilen") or []), "kapi": kayit.get("kapi"),
                 "elapsed_ms": round((time.monotonic() - T0) * 1000, 1)}
        fd = os.open(dz / "amcore.jsonl", os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW, 0o600)
        try:
            os.write(fd, (json.dumps(satir, ensure_ascii=False) + "\n").encode("utf-8"))
        finally:
            os.close(fd)
    except Exception:
        pass


ERKEN_ASAMALAR = ("fikir", "arastirma", "fizibilite")
YEDEK_KAPILAR = ("az terim eşleşmesi", "skor eşiğin altında", "ikinci aşama hepsini reddetti", "kapsama düşük")


def acma(b):
    """Önerilen yöntemin nasıl açılacağı: plugin bileşenleri z2o-os: önekiyle çağrılır, kütüphane dosyası okunur.
    Native girdi kendi tam adıyla çağrılır; plugin toggle metni çıkmaz; onay true ise "[onay ister]"."""
    if b.get("kaynak") == "native":
        satir = f"Workflow aracı: name {b['ad']}" if b["tur"] == "workflow" else f"Skill aracı: {b['ad']}"
        return satir + (" [onay ister]" if b.get("onay") is True else "")
    if b["tur"] == "workflow":
        return f"Workflow aracı: name z2o-os:{b['ad']} ya da scriptPath {dosya_yolu(b)} (Cowork'te workflow çalışmaz; orada dosyayı okuyup adımları uygula)"
    if b.get("plugin"):
        arac = "Agent aracı, subagent tipi" if b["tur"] == "agent" else "Skill aracı:"
        return f"{arac} {b['plugin']}:{b['ad']} (plugin kapalıysa önce kullanıcıya /z2o-commands:toggle on {b['plugin']} öner)"
    if b.get("kayitli") and b["tur"] == "skill" and not b.get("yerel"):
        return f"Skill aracı: z2o-os:{b['ad']}"
    if b.get("kayitli") and b["tur"] == "agent" and not b.get("yerel"):
        return f"Agent aracı, subagent tipi z2o-os:{b['ad']}"
    return f"Read ile aç: {dosya_yolu(b)}"


def guclu_komut(prompt, belgeler, df, uzunluk, ort, ilk_sira=False):
    """Ham sıralamanın ilk 3'ünde, en üst skorun en az %80'i olan komut (kullanıcı çağırır; model kendisi çalıştırmaz).
    ilk_sira: yöntem önerisi yokken yalnız ham sıralamanın birincisi olan komut kabul edilir."""
    skorlar, sorgu = ara(prompt, belgeler, df, uzunluk, ort)
    if not skorlar:
        return None
    ust_terimler = set(skorlar[0][1]["_tf"])
    eslesen = [t for t in sorgu if not t.endswith("*") and (t in ust_terimler or (len(t) > 5 and t[:5] + "*" in ust_terimler))]
    if sessiz_kapi(prompt, len(eslesen)):
        return None  # bilgi sorusu ya da sohbet: yöntem gibi komut da önerilmez
    ust = skorlar[0][0]
    for s, b in skorlar[:1 if ilk_sira else 3]:
        if b["tur"] == "command" and s >= 0.8 * ust and s >= 2.5 + 0.15 * len(sorgu):
            return b
    return None


def komut_ilk(prompt, komut, belgeler, df, uzunluk, ort):
    """Komut ham sıralamanın birincisiyse (her yöntemden yüksek skor) satırı yöntemlerden önce yazılır: liste skor sırasındadır."""
    if not komut:
        return False
    skorlar, _ = ara(prompt, belgeler, df, uzunluk, ort)
    return bool(skorlar) and anahtar(skorlar[0][1]) == anahtar(komut)


def oneri_satiri(b, detayli, ek=None, eksik=None):
    """Hook satırı. Native girdi tek satır (açıklaması zaten skill listesinde); sahiplik birleştirmesi "(alternatif: X -> açma)"."""
    k = (ek or {}).get(anahtar(b)) or {}
    ekler = ""
    if k.get("alternatif"):
        ekler += " (alternatif: " + "; ".join(f"{x['ad']} -> {acma(x)}" for x in k["alternatif"]) + ")"
    ekler += "".join(f" ({n})" for n in k.get("not") or [])
    eksik = eksik or {}
    not_ = f" [missing dependency: {', '.join(str(x) for x in eksik[b['ad']][:3])}; run /setup-doctor]" if eksik.get(b["ad"]) else ""
    if detayli and b.get("kaynak") != "native":
        return f"- {b['ad']} [{b['tur']}]: {b['tetik'][:220]} -> {acma(b)}{ekler}{not_}"
    return f"- {b['ad']} [{b['tur']}] -> {acma(b)}{ekler}{not_}"


# ---- am-route/1 karar nesnesi ------------------------------------------------
_SAYAC = itertools.count()


def karar_kimligi():
    """Karar kimliği: zaman (ns, hex), süreç ve süreç içi sayaç; deterministik değil, satırlar arasında tekil."""
    return f"{time.time_ns():x}-{os.getpid():x}-{next(_SAYAC)}"


def istem_hash(metin):
    """amcore.jsonl ile aynı hash: ham istemin sha256'sının ilk 16 hex'i."""
    return hashlib.sha256(str(metin or "").encode("utf-8", "replace")).hexdigest()[:16]


def neden(b, sinir=140):
    """Tek cümle neden: tetik (yoksa amaç) metninin ilk cümlesi; '|' ayraç olduğu için '/' olur."""
    t = re.sub(r"\s+", " ", str(b.get("tetik") or b.get("amac") or "")).replace("|", "/").strip()
    t = re.split(r"(?<=[.!?])\s+|\s+TR:\s|\s+-\s+", t, maxsplit=1)[0].strip()
    if len(t) > sinir:
        t = t[:sinir].rsplit(" ", 1)[0].rstrip(",;: ") + "..."
    return t or "-"


def denylist_eslesir(prompt, terimler, okunamadi=False):
    """Profil router.query_denylist (ve companies[].query_terms_file): terimlerden biri istemde kelime başında geçiyor mu (büyük
    küçük harf ve Türkçe karakter duyarsız). okunamadi: bir terim dosyası okunamadı, fail-closed eşleşmiş sayılır."""
    return bool(okunamadi) or (bool(terimler) and terim_var(terimler, prompt))


# ---- Jev motoru (z2o-router jev_engine.py alt süreci) ------------------------
JEV_VARSAYILAN = {"on": True, "mode": "inject", "kontrol_orani": 0.2, "istem": True, "plan": True, "ajan_modeli": "oneri",
                  "gunluk_tavan_usd": 1.0, "model": "jev-1.13.0", "izole_ok": False, "esik_birincil": 0.5, "esik_gerekli": 0.2}
JEV_MODLAR = ("shadow", "inject")
TASARIM_KAPISI = ("Kapı: brainstorm-to-design onayları gelmeden docs/ dışına yazma (src/, package.json, iskelet); "
                  "'brief tamam', 'varsayım seç', 'devam et' soruları atlatır, onay durağını değil.")
JEV_STATUS = ("ok", "timeout", "error", "no_key", "cap", "skip", "held-out")
JEV_ZAMAN_ASIMI_S, JEV_DUVAR_S = 1.3, 2.0  # motorun ağ saati 1,3; süreç açılışı ve anahtar okuması dahil duvar 2 (hook timeout 5)
JEV_HAVUZ, JEV_ACIKLAMA = 25, 300  # sözleşme F: adaylar en çok 25
JEV_IKINCI_TABAN = 0.10  # Jev'in ikinci seçimi bu p'den itibaren yerel sıranın önüne geçer
JEV_EFOR = {1: "low", 2: "low", 3: "medium", 4: "high", 5: "high"}  # complexity -> effort; tüketicisi yok, kayıt amaçlı
JEV_KUME_YOK = "diger"
_KUMELER = []


def _olasilik(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1 else None


def jev_bayrak():
    """flags.json "jev-router" bloğu varsayılanların üstüne (toggle.py tek kaynak); dosya yoksa ya da bozuksa varsayılan."""
    try:
        s = json.loads(Path(os.environ.get("AM_FLAGS_FILE") or Path.home() / ".claude" / "master-local" / "flags.json")
                       .read_text(encoding="utf-8")).get("jev-router")
    except Exception:
        s = None
    return {**JEV_VARSAYILAN, **(s if isinstance(s, dict) else {})}


def jev_motoru():
    """z2o-router kurulu değilse None (UYARI satırı basılmadan istem dışarı gitmez). Kuruluysa jev_engine.py: installPath,
    yoksa repo göreli; bulunamazsa None (yerel)."""
    ch = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    try:
        kurulu = json.loads((ch / "plugins" / "installed_plugins.json").read_text(encoding="utf-8")).get("plugins") or {}
    except Exception:
        return None
    if not isinstance(kurulu, dict):
        return None
    girdiler = next((v for k, v in kurulu.items() if str(k).split("@", 1)[0] == "z2o-router" and v), None)
    if not girdiler:
        return None
    yollar = [Path(g["installPath"]) / "scripts" / "jev_engine.py" for g in (girdiler if isinstance(girdiler, list) else [])
              if isinstance(g, dict) and isinstance(g.get("installPath"), str)]
    yollar.append(Path(__file__).resolve().parent.parent.parent / "jev-router" / "scripts" / "jev_engine.py")
    return next((str(y) for y in yollar if y.is_file()), None)


def kontrol_kolu(ph, oran):
    """Deterministik kontrol kolu: aynı prompt_hash her zaman aynı kola düşer."""
    o = _olasilik(oran)
    o = JEV_VARSAYILAN["kontrol_orani"] if o is None else o
    try:
        return int(str(ph)[:8], 16) % 100 < o * 100
    except ValueError:
        return False


def yeni_hedef(prompt, adaylar, bilgi):
    """Jev'e gidecek istem: yerel süzgeçlerden (takip, onay, sohbet, açıklama sorusu) geçip aday bulan ya da yedek kapıda kalan
    eylemli istem (yerelin geniş yönlendirme satırını basacağı durum)."""
    if adaylar:
        return True
    return bilgi.get("kapi") in YEDEK_KAPILAR and bool(EYLEM.search(prompt)) and len(prompt.split()) >= 6 and not sessiz_kapi(prompt, 0)


def _aciklama(b):
    t = re.sub(r"\s+", " ", str(b.get("tetik") or b.get("amac") or "")).strip()
    return t if len(t) <= JEV_ACIKLAMA else t[:JEV_ACIKLAMA - 1].rstrip() + "…"


def kume_aciklamalari():
    """router/kume-haritasi.txt: [{"ad", "aciklama"}] (render_rules ile aynı biçim)."""
    if not _KUMELER:
        out = []
        try:
            for ln in (KOK / "router" / "kume-haritasi.txt").read_text(encoding="utf-8").splitlines():
                m = re.match(r"^([a-z0-9-]+) \(\d+\): (.*)$", ln.strip())
                if m:
                    out.append({"ad": m.group(1), "aciklama": m.group(2)})
        except (OSError, ValueError):
            pass
        _KUMELER.append(out)
    return _KUMELER[0]


def jev_havuzu(prompt, adaylar, a, durum, cwd):
    """Jev aday havuzu: yerel sıralama önde, sonra BM25 sırasıyla önerilebilir girdiler (en çok JEV_HAVUZ). Döner: [(kimlik, belge)]."""
    belgeler, df, uzunluk, ort = durum
    yasak = set(a.get("never_suggested") or []) | set(a.get("always_listed") or [])
    havuz, gorulen = [], set()
    for b in [x[1] for x in adaylar] + [b for _, b in ara(prompt, belgeler, df, uzunluk, ort)[0]]:
        if len(havuz) >= JEV_HAVUZ:
            break
        k = anahtar(b)
        if k in gorulen or not b.get("oneri", True) or b.get("durum", "indeksli") not in ("aktif", "indeksli") \
                or kimlikler(b) & yasak or not kapsam_uygun(b, cwd) or not istem_kapsaminda(b, prompt, cwd):
            continue
        gorulen.add(k)
        havuz.append((k, b))
    return havuz


def jev_girdisi(prompt, havuz, bilgi, cwd, yerel=()):
    """jev_engine.py route girdisi (sözleşme F): gövde yok, açıklama en çok 300 karakter. Yerel sıralamanın adayları "yerel": true
    taşır (motor menüyü kırparken önce bunları korur)."""
    akis = bilgi.get("akis") or {}
    yerel = set(yerel)
    return {"prompt": prompt, "cwd": cwd,
            "adaylar": [{"id": k, "tur": str(b.get("tur") or ""), "ad": str(b.get("ad") or k).split(":")[-1], "aciklama": _aciklama(b),
                         "kume": str(b.get("kume") or ""), "etiketler": [str(x) for x in b.get("etiketler") or []],
                         **({"yerel": True} if k in yerel else {})} for k, b in havuz],
            "kumeler": kume_aciklamalari(),
            "connectorler": [{"id": c["ad"], "aciklama": _aciklama(c)} for c in CONNECTORLAR if c.get("oneri", True) and kapsam_uygun(c, cwd)],
            "flow": {"stage": akis.get("stage"), "growth": akis.get("growth"), "archetype": akis.get("archetype"),
                     "overlays": list(akis.get("overlays") or [])},
            "zaman_asimi_s": JEV_ZAMAN_ASIMI_S}


def yuk_asildi(a):
    """Hook T0'dan beri router.json jev_yuk_esik_s'den (varsayılan 1,0 sn) uzun sürdüyse Jev çağrılmaz: Jev duvarı (2 sn) eklenince
    hook 5 sn timeout'a yaklaşır, aşarsa Claude Code hook'u öldürür ve satır hiç yazılmaz. Geçersiz değer varsayılana düşer."""
    e = a.get("jev_yuk_esik_s")
    e = float(e) if isinstance(e, (int, float)) and not isinstance(e, bool) and e >= 0 else VARSAYILAN["jev_yuk_esik_s"]
    return time.monotonic() - T0 > e


def jev_cagir(motor, veri, duvar=JEV_DUVAR_S):
    """jev_engine.py route alt süreci (istem yalnız stdin'de). Döner: (motor çıktısı, nesne alanları). Hiçbir hata yükselmez."""
    import subprocess
    t0 = time.monotonic()
    try:
        r = subprocess.run([sys.executable, motor, "route"], input=json.dumps(veri, ensure_ascii=False), capture_output=True,
                           text=True, timeout=duvar)
        cikti = json.loads(r.stdout.strip().splitlines()[-1])
        if not isinstance(cikti, dict) or cikti.get("status") not in JEV_STATUS:
            raise ValueError
    except subprocess.TimeoutExpired:
        cikti = {"status": "timeout"}
    except Exception:
        cikti = {"status": "error"}
    sayi = lambda v: v if isinstance(v, (int, float)) and not isinstance(v, bool) else None
    qh = cikti.get("question_hash")
    alanlar = {"status": cikti["status"], "latency_ms": int((time.monotonic() - t0) * 1000), "usd": sayi(cikti.get("usd")),
               "question_hash": qh if isinstance(qh, str) and re.fullmatch(r"[0-9a-f]{12}", qh) else None,
               "jev_siralama": [x for x in cikti.get("jev_siralama") or [] if isinstance(x, str)][:JEV_HAVUZ],
               "needs_method_p": _olasilik(cikti.get("needs_method_p")), "irreversible_p": _olasilik(cikti.get("irreversible_p")),
               "model_tier": cikti.get("model_tier") if cikti.get("model_tier") in ("fast", "balanced", "deep") else None,
               "model_tier_p": _olasilik(cikti.get("model_tier_p"))}
    return cikti, alanlar


def jev_birlestir(yerel_ids, cikti, havuz, b):
    """Jev çıktısı (status ok) ile yerel sıralama; yalnız router'ın gönderdiği havuzdaki adlar geçerli. Sıralama eşiği esik_sira,
    yoksa ya da geçersizse esik_birincil; stage, küme, connector ve plan esik_birincil'de kalır.
    Döner: {"ids": bloktaki ilk 3 kimlik, "motor", "sessiz", "p": {kimlik: p}}."""
    yerel = list(yerel_ids)
    esik_g, esik_b = _olasilik(b.get("esik_gerekli")), _olasilik(b.get("esik_birincil"))
    esik_g = JEV_VARSAYILAN["esik_gerekli"] if esik_g is None else esik_g
    esik_b = JEV_VARSAYILAN["esik_birincil"] if esik_b is None else esik_b
    esik_s = _olasilik(b.get("esik_sira"))
    esik_s = esik_b if esik_s is None else esik_s
    nm = _olasilik(cikti.get("needs_method_p"))
    if nm is not None and nm < esik_g:
        return {"ids": [], "motor": "jev", "sessiz": True, "p": {}}
    p = {}
    for x in [{"id": cikti.get("primary"), "p": cikti.get("p")}] + [x for x in cikti.get("alternatives") or [] if isinstance(x, dict)]:
        if x.get("id") in havuz and _olasilik(x.get("p")) is not None:
            p.setdefault(x["id"], _olasilik(x["p"]))
    j = cikti.get("primary") if cikti.get("primary") in havuz else None
    if j is not None and p.get(j) is not None and p[j] >= esik_s:
        ikinci = max((k for k in p if k != j and p[k] >= JEV_IKINCI_TABAN), key=p.get, default=None)
        bas = [j] + ([ikinci] if ikinci else [])
        return {"ids": (bas + [i for i in yerel if i not in bas])[:3], "motor": "jev", "sessiz": False, "p": p}
    if j is None or not yerel:
        return {"ids": yerel[:3], "motor": "yerel", "sessiz": False, "p": p}
    ids = ([yerel[0]] + ([j] if j != yerel[0] else []) + [i for i in yerel[1:] if i != j])[:3]
    return {"ids": ids, "motor": "jev" if ids != yerel[:3] else "yerel", "sessiz": False, "p": p}


def sec_motor(prompt, adaylar, a, baglam=None):
    """Motor seçimi: (sıralama, motor, kol). baglam None (CLI, değerlendirme) ya da Jev koşulları tutmuyorsa yerel sıralama döner;
    Jev ayrıntısı (status, gecikme, usd, olasılıklar, shadow yükü) baglam["jev"] ve baglam["golge"] içine yazılır.
    Fail-open: Jev yolundaki her istisnada yerel sıralama, status error."""
    if baglam is None:
        return adaylar, "yerel", "off"
    try:
        return _sec_motor_jev(prompt, adaylar, a, baglam)
    except Exception:
        baglam.pop("golge", None)
        baglam["jev"] = {"status": "error"}
        return adaylar, "yerel", "inject" if jev_bayrak().get("mode") == "inject" else "off"


def _sec_motor_jev(prompt, adaylar, a, baglam):
    girdi, bilgi = baglam.get("girdi") or {}, baglam.get("bilgi") or {}
    b = jev_bayrak()
    kill = (os.environ.get("JEV_ROUTER") or "").strip().lower()
    mod = b.get("mode")
    if b.get("on") is not True or mod not in JEV_MODLAR or b.get("istem") is not True or (kill and kill not in JEV_MODLAR) \
            or baglam.get("kaynak", "istem") != "istem" or not girdi.get("transcript_path") or not yeni_hedef(prompt, adaylar, bilgi):
        return adaylar, "yerel", "off"
    motor = jev_motoru()
    if not motor:
        return adaylar, "yerel", "off"
    cwd = baglam.get("cwd") or os.getcwd()
    P = profil_okuyucu()
    try:
        st = P.isolation_state() if P else None
        if not st or not st.get("configured") or st.get("error"):
            baglam["jev"] = {"status": "skip"}  # hangi dizinin yalıtık olduğu bilinmez: dışarı gitmez
            return adaylar, "yerel", "off"
        if jev_yalitik(P, st, b, cwd):
            baglam["jev"] = {"status": "isolated"}
            return adaylar, "yerel", "off"
    except Exception:
        baglam["jev"] = {"status": "skip"}
        return adaylar, "yerel", "off"
    if mod == "inject" and kontrol_kolu(istem_hash(baglam.get("ham", prompt)), b.get("kontrol_orani")):
        return adaylar, "yerel", "kontrol"
    havuz = jev_havuzu(prompt, adaylar, a, baglam["durum"], cwd)
    yerel_ids = [anahtar(x[1]) for x in adaylar]
    veri = jev_girdisi(prompt, havuz, bilgi, cwd, yerel_ids)
    veri.update(decision_id=baglam.get("decision_id"), route_prompt_hash=istem_hash(baglam.get("ham", prompt)))
    if mod == "shadow":
        baglam["golge"] = {"motor": motor, "veri": veri, "yerel": yerel_ids, "havuz": {k: aday_nesnesi(x) for k, x in havuz},
                           "conbayrak": connector_bayraklari(cwd),
                           "b": {k: b.get(k) for k in ("esik_birincil", "esik_gerekli", "esik_sira")}}
        return adaylar, "yerel", "off"
    if yuk_asildi(a):
        baglam["jev"] = {"status": "skip", "jev_neden": "yuk"}
        return adaylar, "yerel", "inject"
    cikti, j = jev_cagir(motor, veri)
    baglam["jev"] = j
    if j["status"] != "ok":
        return adaylar, "yerel", "inject"
    j["akis"] = jev_akis_ayristir(cikti, veri, flowmap_yukle())
    r = jev_birlestir(yerel_ids, cikti, {k for k, _ in havuz}, b)
    j["p"] = r["p"]
    if r["sessiz"]:
        j["sessiz"], j["status"] = True, "sessiz"
        return [], "jev", "inject"
    if r["ids"] == yerel_ids[:3]:
        return adaylar, r["motor"], "inject"
    harita, belge = {anahtar(x[1]): x for x in adaylar}, dict(havuz)
    ust = [harita.get(k) or (0.0, belge[k], None) for k in r["ids"]]
    return ust + [x for x in adaylar if anahtar(x[1]) not in r["ids"]], r["motor"], "inject"


def jev_nesneye(n, j):
    """Jev alanlarını am-route/1 nesnesine işler; "ok" yerel durumu (ok ya da sessiz) korur."""
    if j.get("status") != "ok":
        n["status"] = j["status"]
    for k in ("latency_ms", "usd", "question_hash", "jev_siralama", "needs_method_p", "irreversible_p", "jev_neden"):
        if k in j:
            n[k] = j[k]
    if j.get("model_tier"):
        n["model_tier"] = j["model_tier"]
        n["model_tier_p"] = j.get("model_tier_p")
    p = j.get("p") or {}
    for x in [n.get("primary")] + list(n.get("alternatives") or []):
        if isinstance(x, dict) and x["id"] in p:
            x["p"] = round(p[x["id"]], 4)
    if j.get("sessiz"):
        n.update(status="sessiz", primary=None, alternatives=[], connector=None)
    return n


def connector_bayraklari(cwd):
    """Jev'e gönderilen connector'ların (jev_girdisi ile aynı süzgeç) Connector: satırı bayrakları: {ad: {yazma, ucretli}}."""
    bool_ya = lambda v: v if isinstance(v, bool) else None
    return {c["ad"]: {"yazma": bool_ya(c.get("yazma")), "ucretli": bool_ya(c.get("ucretli"))}
            for c in CONNECTORLAR if c.get("oneri", True) and kapsam_uygun(c, cwd)}


def jev_akis_ayristir(cikti, veri, fm):
    """Motorun stage, cluster, connector ve complexity cevabı, router'ın gönderdiği menülere göre doğrulanmış; hiç istisna atmaz
    (hata: {}). stage flowmap sözlüğünde (asamalar ya da buyume_asamalari), kümeler gönderilen küme adlarında (en çok 2),
    connector gönderilen kimliklerde olmalı; p'ler [0, 1]; p, ait olduğu değer düştüyse null."""
    try:
        sz = (fm or {}).get("sozluk") or {}
        bilinen = {x for x in list(sz.get("asamalar") or []) + list(sz.get("buyume_asamalari") or []) if isinstance(x, str)}
        st = cikti.get("stage")
        st = st if isinstance(st, str) and st in bilinen else None
        adlar = {k.get("ad") for k in (veri or {}).get("kumeler") or [] if isinstance(k, dict) and isinstance(k.get("ad"), str)}
        ham = cikti.get("clusters") if isinstance(cikti.get("clusters"), list) else []
        kl = []
        for k in ham:
            if isinstance(k, str) and k in adlar and k not in kl:
                kl.append(k)
        kl = kl[:2]
        ilk = bool(ham) and isinstance(ham[0], str) and kl[:1] == [ham[0]]
        idler = {c.get("id") for c in (veri or {}).get("connectorler") or [] if isinstance(c, dict) and isinstance(c.get("id"), str)}
        cn = cikti.get("connector")
        cn = cn if isinstance(cn, str) and cn != "none" and cn in idler else None
        cx = cikti.get("complexity")
        cx = cx if isinstance(cx, int) and not isinstance(cx, bool) and 1 <= cx <= 5 else None
        return {"stage": st, "stage_p": _olasilik(cikti.get("stage_p")) if st else None, "clusters": kl,
                "cluster_p": _olasilik(cikti.get("cluster_p")) if ilk else None, "connector": cn,
                "connector_p": _olasilik(cikti.get("connector_p")) if cn else None,
                "connector_none_p": _olasilik(cikti.get("connector_none_p")), "complexity": cx, "uygulanan": []}
    except Exception:
        return {}


def jev_akis_uygula(n, akis, esik, conbayrak, fm):
    """n'ye uygulanacak güncelleme (n değişmez): yerel değer kazanır, Jev yalnız boş alanı p >= esik ile doldurur. Sıra: stage ya da
    growth, connector, clusters. effort (complexity'den) yalnız kayıttır, uygulanan sayılmaz. Her zaman jev_akis döner."""
    sz = (fm or {}).get("sozluk") or {}
    yeter = lambda v: v is not None and v >= esik
    g, uyg = {}, []
    st = akis.get("stage")
    if st and n.get("stage") is None and n.get("growth") is None and yeter(akis.get("stage_p")):
        alan = "stage" if st in (sz.get("asamalar") or []) else "growth" if st in (sz.get("buyume_asamalari") or []) else None
        if alan:
            g[alan] = st
            uyg.append(alan)
    cn = akis.get("connector")
    if cn and n.get("connector") is None and yeter(akis.get("connector_p")) and cn in conbayrak \
            and conbayrak[cn].get("ucretli") is not True:
        g["connector"] = {"id": cn, "yazma": conbayrak[cn].get("yazma"), "ucretli": conbayrak[cn].get("ucretli")}
        uyg.append("connector")
    kl = list(akis.get("clusters") or [])
    if kl and kl[0] != JEV_KUME_YOK and not n.get("clusters") and yeter(akis.get("cluster_p")):
        g["clusters"] = [k for k in kl if k != JEV_KUME_YOK]
        uyg.append("clusters")
    if akis.get("complexity") in JEV_EFOR and n.get("effort") is None:
        g["effort"] = JEV_EFOR[akis["complexity"]]
    g["jev_akis"] = {**akis, "uygulanan": uyg}
    return g


def jev_akis_guncelle(n, akis, sessiz, conbayrak):
    """Sessiz kararda ya da uygulama hatasında yalnız jev_akis (uygulanan boş) yazılır, alanlar yerel kalır. conbayrak sözlük ya
    da onu kuran fonksiyon (hatası da bu korumanın içinde kalır)."""
    if not akis:
        return {}
    if not sessiz:
        try:
            e = _olasilik(jev_bayrak().get("esik_birincil"))
            cb = conbayrak() if callable(conbayrak) else conbayrak
            return jev_akis_uygula(n, akis, JEV_VARSAYILAN["esik_birincil"] if e is None else e, cb, flowmap_yukle())
        except Exception:
            pass
    return {"jev_akis": {**akis, "uygulanan": []}}


def golge_baslat(golge, nesne):
    """shadow: motoru ayrık çocukta (router.py --jev-golge) koşturur; hook beklemez. Yük (istem dahil) yalnız stdin'den gider."""
    if not golge:
        return
    try:
        import subprocess
        p = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--jev-golge"], stdin=subprocess.PIPE,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True)
        p.stdin.write(json.dumps({**golge, "nesne": nesne}, ensure_ascii=False).encode("utf-8"))
        p.stdin.close()
    except Exception:
        pass


def golge_cocuk():
    """--jev-golge: motoru koşar, aynı decision_id ile kol "shadow", motor "jev" ikinci satırı yazar. Her hatada sessiz."""
    try:
        y = json.load(sys.stdin)
        cikti, j = jev_cagir(y["motor"], y["veri"])
        n = dict(y["nesne"])
        n.update(ts=int(time.time()), motor="jev", kol="shadow", primary=None, alternatives=[])
        if j["status"] == "ok":
            havuz = y.get("havuz") or {}
            r = jev_birlestir(y.get("yerel") or [], cikti, set(havuz), y.get("b") or {})
            j["p"], j["sessiz"] = r["p"], r["sessiz"]
            ids = [k for k in r["ids"] if k in havuz]
            n.update(status="ok" if ids else "sessiz", primary=dict(havuz[ids[0]]) if ids else None,
                     alternatives=[dict(havuz[k]) for k in ids[1:3]])
            n.update(jev_akis_guncelle(n, jev_akis_ayristir(cikti, y["veri"], flowmap_yukle()), r["sessiz"], y.get("conbayrak") or {}))
        rota_yaz(jev_nesneye(n, j))
    except Exception:
        pass


def aday_nesnesi(b):
    return {"id": anahtar(b), "tur": str(b.get("tur") or ""), "acma": acma(b), "neden": neden(b), "p": None}


def connector_sec(prompt, a, bilgi, ids, cwd=None):
    """Connector satırı: seçilen yöntemin flowmap slotu bir connector bağlıyor ve o connector native indekste kuruluysa o (yöntemin kendi
    connector'ı istemdeki genel bir eş anlam eşleşmesinden önce gelir); yoksa istem kurulu bir connector'ın sunucu adını ya da esanlam
    terimini anıyorsa o. {id, yazma, ucretli} ya da None."""
    kurulu = [c for c in CONNECTORLAR if c.get("oneri", True) and kapsam_uygun(c, cwd)]
    if not kurulu:
        return None
    nesne = lambda c, yedek=None: {"id": c["ad"], "yazma": c.get("yazma") if isinstance(c.get("yazma"), bool) else (yedek or {}).get("yazma"),
                                   "ucretli": c.get("ucretli") if isinstance(c.get("ucretli"), bool) else (yedek or {}).get("ucretli")}
    for s in bilgi.get("slotlar") or []:
        con = s.get("connector") if isinstance(s.get("connector"), dict) else None
        if not con or not ({s.get("birincil")} | set(s.get("alternatifler") or [])) & set(ids):
            continue
        for c in kurulu:
            if con.get("id") in (c.get("fm_ad"), c["ad"], c["ad"].split(":")[-1]):
                return nesne(c, con)
    for c in kurulu:
        terimler = [x for x in c.get("esanlam") or [] if isinstance(x, str)] or [str(c.get("fm_ad") or c["ad"].split(":")[-1])]
        terimler = [x for x in terimler if len(x) >= 3]
        if terimler and kesme_terim_var(terimler, prompt):
            return nesne(c)
    return None


def model_kademesi(bilgi, ids):
    for s in bilgi.get("slotlar") or []:
        if s.get("model_kademe") in ("fast", "balanced", "deep") and ({s.get("birincil")} | set(s.get("alternatifler") or [])) & set(ids[:1]):
            return s["model_kademe"]
    return None


def istemci(yol=os.path.abspath(__file__)):
    """Kararı hangi istemcinin hook'u verdi: betiğin plugin kurulum yolundan claude, codex ya da (repo, CLI) None."""
    m = re.search(r"/\.(claude|codex)/plugins/", str(yol))
    return m.group(1) if m else None


def bos_nesne(status, ham, kaynak="istem", kimlik=None):
    return {"schema": "am-route/1", "decision_id": kimlik or karar_kimligi(), "ts": int(time.time()), "kaynak": kaynak, "istemci": istemci(), "motor": "yerel",
            "kol": "off", "status": status, "stage": None, "growth": None, "archetype": None, "overlays": [], "clusters": [],
            "primary": None, "alternatives": [], "connector": None, "model_tier": None, "effort": None, "needs_method_p": None,
            "irreversible_p": None, "yerel_siralama": [], "prompt_hash": istem_hash(ham), "jev_siralama": [], "latency_ms": None,
            "usd": None, "question_hash": None}


def karar(prompt, a, durum, cwd=None, kaynak="istem", ham=None, girdi=None):
    """Seçim ve am-route/1 nesnesi: (nesne, sıralama[(skor, belge, fit)], bilgi). Nesne oturum hafızasından önceki karardır.
    girdi (hook JSON'u) yoksa Jev çağrılmaz. bilgi["golge"]: shadow yükü (hook ilk satırdan sonra çocuğu başlatır)."""
    belgeler, df, uzunluk, ort = durum
    sonuc, bilgi = sec(prompt, a, belgeler, df, uzunluk, ort, cwd=cwd)
    kimlik = karar_kimligi()
    baglam = None if girdi is None else {"girdi": girdi, "bilgi": bilgi, "durum": durum, "cwd": cwd, "kaynak": kaynak,
                                         "ham": prompt if ham is None else ham, "decision_id": kimlik}
    siralama, motor, kol = sec_motor(prompt, sonuc, a, baglam)
    ids = [anahtar(b) for _, b, _ in siralama]
    akis = bilgi.get("akis") or {}
    n = bos_nesne("ok" if siralama else "sessiz", prompt if ham is None else ham, kaynak, kimlik)
    kumeler = []
    for _, b, _ in siralama[:3]:
        if b.get("kume") and b["kume"] not in kumeler:
            kumeler.append(b["kume"])
    n.update({"motor": motor, "kol": kol, "stage": akis.get("stage"), "growth": akis.get("growth"), "archetype": akis.get("archetype"),
              "overlays": list(akis.get("overlays") or []), "clusters": kumeler,
              "primary": aday_nesnesi(siralama[0][1]) if siralama else None,
              "alternatives": [aday_nesnesi(b) for _, b, _ in siralama[1:3]],
              "connector": connector_sec(prompt, a, bilgi, ids[:3], cwd), "model_tier": model_kademesi(bilgi, ids),
              "yerel_siralama": [anahtar(b) for _, b, _ in sonuc],
              "native_atlandi": bool(ONBELLEK.get("native_atlandi")), "rerank_atlandi": bool(bilgi.get("butce"))})
    j = (baglam or {}).get("jev")
    if j:
        jev_nesneye(n, j)
        bilgi["jev_sessiz"] = bool(j.get("sessiz"))
        n.update(jev_akis_guncelle(n, j.get("akis"), j.get("sessiz"), lambda: connector_bayraklari(cwd)))
    if (baglam or {}).get("golge"):
        bilgi["golge"] = baglam["golge"]
    return n, siralama, bilgi


def rota_yaz(nesne):
    """route-events.jsonl'e bir satır (0600, O_NOFOLLOW; dizin 0700). Her hatada sessiz (fail-open)."""
    try:
        dz = Path(os.environ.get("AM_ROUTER_EVENTS_DIR") or Path.home() / ".claude" / "master-local" / "router")
        dz.mkdir(mode=0o700, parents=True, exist_ok=True)
        fd = os.open(dz / "route-events.jsonl", os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW, 0o600)
        try:
            os.write(fd, (json.dumps(nesne, ensure_ascii=False) + "\n").encode("utf-8"))
        finally:
            os.close(fd)
    except Exception:
        pass


def _ekler(b, ek, eksik):
    k = (ek or {}).get(anahtar(b)) or {}
    s = ""
    if k.get("alternatif"):
        s += " (alternatif: " + "; ".join(f"{x['ad']} -> {acma(x)}" for x in k["alternatif"]) + ")"
    s += "".join(f" ({n})" for n in k.get("not") or [])
    if (eksik or {}).get(b["ad"]):
        s += f" [missing dependency: {', '.join(str(x) for x in eksik[b['ad']][:3])}; run /setup-doctor]"
    return s


def birincil_satiri(b, ek=None, eksik=None):
    return f"Birincil: {b['ad']} | {neden(b)} | {acma(b)}{_ekler(b, ek, eksik)}"


def alternatif_satiri(b, ek=None, eksik=None):
    return f"Alternatif: {b['ad']} | {acma(b)}{_ekler(b, ek, eksik)}"


def connector_satiri(c):
    """claude.ai connector'ında (araç öneki UUID, indekste yok) ToolSearch anahtar kelimesi eklenir."""
    e = lambda v: "?" if v is None else ("evet" if v else "hayır")
    k = next((x for x in CONNECTORLAR if x.get("ad") == c["id"] and isinstance(x.get("toolsearch"), str) and x["toolsearch"]), None)
    return f"Connector: {c['id']} (yazma: {e(c.get('yazma'))}, ücretli: {e(c.get('ucretli'))})" + (
        f" | ToolSearch: {k['toolsearch']}" if k else "")


YOL = re.compile(r"(?<![\w$])/[^\s()|;,]+")


def kok_kisalt(satirlar):
    """İki ya da daha çok mutlak yol varsa ortak kökleri $KOK olur: (satırlar, kök ya da None)."""
    yollar = [y for s in satirlar for y in YOL.findall(s) if y.count("/") >= 3]
    if len(yollar) < 2:
        return satirlar, None
    try:
        kok = os.path.commonpath(yollar)
    except ValueError:
        return satirlar, None
    if kok in yollar:
        kok = os.path.dirname(kok)
    if kok.count("/") < 3:
        return satirlar, None
    return [s.replace(kok + "/", "$KOK/") for s in satirlar], kok


# ---- plan anı (sözleşme J, am-toolchain/1) ------------------------------------------------------------------------
# Tüm havuz (repo + native + overlay; connector satırları) taranır, budama yok; aşama başına en az PLAN_EN_AZ, en çok
# max(PLAN_EN_COK, slot sayısı) satır: slot satırı kesilmez.
# Yerel motor: bindirme slotu (çocuk: privacy-compliance; ilk erken olmayan ürün aşamasında, en başta), arketip slotları, genel
# slotlar, sonra hedef + aşama amacıyla BM25 (aşama ve arketip etiketine yumuşak artış, sahiplik birleştirmesi) yalnız
# PLAN_EN_COK'a kadar boş yer varsa; adımı bir slot rolüne denk gelen BM25 satırı "hedefe-ozel" yazılır.
# Jev (bayrak on, mode inject|shadow, plan true, kill-switch kapalı, eklenti kurulu, yalıtım yapılandırılmış ve cwd yalıtık
# değil, hedef denylist'te değil): jev_engine.py plan alt süreci; aşama içinde sıralama p'ye göre değişir, alternatif birincilden
# yüksekse ve p >= esik_birincil ise yer değiştirir; guven = p. Her hata ve zaman aşımında yerel toolchain, status gecmis'e.
PLAN_EN_AZ, PLAN_EN_COK, PLAN_JEV_ADAY = 3, 5, 15
PLAN_ZAMAN_ASIMI_S = 15.0
PLAN_ETIKET_CARPAN = 1.0
PLAN_BUTCE_MS = 60000
PLAN_DERIN = ("fikir", "fizibilite", "tasarim", "strateji")
BUYUME_ARKETIPI = "buyume-isi"
# Kanal teriminden sonra gelebilenler (sade metin): terim cümleciği kapatıyorsa ya da kampanya işiyse hedeftir; bir ismi
# niteliyorsa ("reklam ajansları", "SEO report module", "ASO keyword parser") ürünün konusudur.
KANAL_HEDEF_SONU = (r"\w*(?:['’]\w+)?\s*(?:$|[.,;:!?)]|(?:ve|and|ile|dahil|to|for|then|sonra|kur|yap|planla|hazirla|buyut\w*|tanit\w*|"
                    r"kampanya\w*|campaigns?|strateji\w*|strategy|plan[iı]?|calisma\w*)\b)")
HATA_ISI = re.compile(r"\b(?:bugs?|hata\w*|duzelt\w*|fix\w*|errors?)\b")
PLAN_KANALLARI = ("seo-geo", "aso", "outreach", "reklam")  # ürün hattına eklenen büyüme aşamaları; içerik, ölçüm ve otomasyon ürün özelliği de olabilir
KADEME_SIRA = {"fast": 0, "balanced": 1, "deep": 2}
PLAN_KADEME_INDIRME_P = 0.8  # asimetrik: Jev kademeyi yükseltebilir, düşürmesi için p en az bu


class PlanHatasi(Exception):
    """Kullanım hatası (exit 2)."""


def plan_acma(b):
    if b.get("tur") == "command":
        return f"Slash komutu: /z2o-commands:{b['ad']} (kullanıcı çağırır)"
    return acma(b)


def plan_adayi(b):
    return {"id": anahtar(b), "tur": str(b.get("tur") or ""), "acma": plan_acma(b)}


def plan_havuzu(belgeler):
    """{kimlik: belge}: tam ad ve repo girdisinin çıplak adı; ilk gelen kalır (yükleme sırası: repo yerine geçen yerel, native)."""
    h = {}
    for b in belgeler:
        for k in sorted(kimlikler(b), key=lambda x: (":" not in x, x)):
            h.setdefault(k, b)
    return h


def kanal_hedefi(fm, kanal, hedef):
    """Metindeki kanal terimi pazarlama hedefi mi (ürüne kanal aşaması eklenir), yoksa ürünün konusu ya da hata işi mi."""
    metin = flowmap_modulu().sadele(hedef)
    t = (fm.get("buyume_tetikleri") or {}).get(kanal) or {}
    terimler = "|".join(sorted({re.escape(flowmap_modulu().sadele(x)) for d in ("tr", "en") for x in t.get(d) or []}, key=len, reverse=True))
    return bool(terimler) and not HATA_ISI.search(metin) and re.search(rf"(?<![a-z0-9])(?:{terimler}){KANAL_HEDEF_SONU}", metin) is not None


def plan_asamalari(fm, k, arketip, secim, hedef=""):
    """(aşama listesi, arketip). Kullanım hatasında PlanHatasi. auto: hibrit bindirmesi ürün + büyüme; büyüme arketipi ya da
    yalnız büyüme aşaması tanınan hedef büyüme hattı; diğerleri ürün hattı, hedef metninde pazarlama hedefi olan kanal (PLAN_KANALLARI, kanal_hedefi) sona."""
    soz = fm["sozluk"]
    urun, buyume = list(soz["asamalar"]), list(soz["buyume_asamalari"])
    if arketip in (None, "", "auto"):
        arketip = k.get("archetype")
    elif arketip not in soz["arketipler"]:
        raise PlanHatasi(f"bilinmeyen arketip: {arketip} ({', '.join(soz['arketipler'])})")
    if secim in (None, "", "auto"):
        if "hibrit" in (k.get("overlays") or []):
            return urun + buyume, arketip
        if arketip == BUYUME_ARKETIPI or (arketip is None and k.get("growth") and not k.get("stage")):
            return buyume, arketip
        kanal = k.get("growth")
        return urun + ([kanal] if kanal in PLAN_KANALLARI and kanal_hedefi(fm, kanal, hedef) else []), arketip
    liste = [x.strip() for x in str(secim).split(",") if x.strip()]
    bilinmeyen = [x for x in liste if x not in urun + buyume]
    if not liste or bilinmeyen:
        raise PlanHatasi(f"bilinmeyen aşama: {', '.join(bilinmeyen) or '(boş)'}")
    return list(dict.fromkeys(liste)), arketip


def _connector_nesnesi(c, yedek=None):
    yedek = yedek or {}
    return {"id": c["ad"], "yazma": c.get("yazma") if isinstance(c.get("yazma"), bool) else yedek.get("yazma"),
            "ucretli": c.get("ucretli") if isinstance(c.get("ucretli"), bool) else yedek.get("ucretli")}


def plan_connector(con, cwd):
    """Slot connector'ı: kurulu connector girdisiyle eşleşirse onun tam adı ve bayrakları, yoksa slottaki tanım."""
    if not isinstance(con, dict) or not isinstance(con.get("id"), str) or not con["id"].strip():
        return None
    for c in CONNECTORLAR:
        if c.get("oneri", True) and kapsam_uygun(c, cwd) and con["id"] in (c.get("fm_ad"), c["ad"], c["ad"].split(":")[-1]):
            return _connector_nesnesi(c, con)
    return {"id": con["id"], "yazma": con.get("yazma") if isinstance(con.get("yazma"), bool) else None,
            "ucretli": con.get("ucretli") if isinstance(con.get("ucretli"), bool) else None}


def plan_bm25(hedef, asama, buyume_mu, arketip, amac, a, durum, cwd, haric):
    """Hedef + aşama amacıyla tüm havuzda sıralama; aşama ve arketip etiketine yumuşak artış, sahiplik birleştirmesi.
    Döner: [(belge, [alternatif belgeler])]; haric kimlikleri ve önerilemeyenler düşer."""
    belgeler, df, uzunluk, ort = durum
    skorlar, _ = ara(f"{hedef} {amac}", belgeler, df, uzunluk, ort)
    skorlar = etiket_artisi(skorlar, {"growth" if buyume_mu else "stage": asama, "archetype": arketip}, PLAN_ETIKET_CARPAN)
    yasak = set(a.get("never_suggested") or []) | set(haric)
    aday, gorulen = [], set(haric)
    for s, b in skorlar:
        k = anahtar(b)
        if k in gorulen or kimlikler(b) & yasak or not b.get("oneri", True) \
                or b.get("durum", "indeksli") not in ("aktif", "indeksli") or not kapsam_uygun(b, cwd):
            continue
        gorulen.add(k)
        aday.append((s, b, None))
        if len(aday) >= 12:
            break
    bilgi = {}
    aday = sahiplik_uygula(aday, a.get("_kurallar") or [], hedef, a, bilgi)
    ek = bilgi.get("ek") or {}
    return [(b, [x for x in (ek.get(anahtar(b)) or {}).get("alternatif") or [] if anahtar(x) not in haric]) for _, b, _ in aday]


def plan_satiri(asama, adim, b, alternatifler, connector, model_tier, slot_kademe=False):
    return {"asama": asama, "adim": adim, "birincil": plan_adayi(b), "alternatifler": [plan_adayi(x) for x in alternatifler],
            "connector": connector, "model_tier": model_tier, "guven": None, "karar": None, "neden": None,
            "_kume": b.get("kume"), "_slot_kademe": slot_kademe}


def plan_asama(hedef, asama, buyume_mu, arketip, bindirme, fm, F, a, durum, havuz, cwd, onceki_bm=None):
    """Bir aşamanın yerel satırları (sıralı) ve aşama amacı. onceki_bm: önceki aşamalarda BM25 satırı olan kimlikler; bu aşamada
    sona alınır (aynı hedef terimi her aşamada aynı yöntemi öne çıkarmasın) ve bu aşamanın BM25 satırlarıyla güncellenir."""
    bolum = (fm.get("buyume") if buyume_mu else fm.get("asamalar")) or {}
    amac = str((bolum.get(asama) or {}).get("amac") or asama)
    varsayilan = "deep" if asama in PLAN_DERIN else "balanced"
    slotlar = F.slots(fm, None if buyume_mu else asama, arketip, asama if buyume_mu else None, detay=True)
    satirlar, birincil_ids = [], set()
    roller = {str(s.get("rol") or asama) for s in list(bindirme) + slotlar}
    for s in list(bindirme) + slotlar:
        b = havuz.get(s.get("birincil") or "")
        if b is None or anahtar(b) in birincil_ids:
            continue
        birincil_ids.add(anahtar(b))
        alt = [havuz[x] for x in s.get("alternatifler") or [] if x in havuz]
        acik = s.get("model_kademe") in KADEME_SIRA
        satirlar.append(plan_satiri(asama, str(s.get("rol") or asama), b, alt, plan_connector(s.get("connector"), cwd),
                                    s["model_kademe"] if acik else varsayilan, acik))
    kullanilan = set(birincil_ids) | {x["id"] for r in satirlar for x in r["alternatifler"]}
    bm = plan_bm25(hedef, asama, buyume_mu, arketip, amac, a, durum, cwd, kullanilan)
    onceki_bm = set() if onceki_bm is None else onceki_bm
    bm = [x for x in bm if anahtar(x[0]) not in onceki_bm] + [x for x in bm if anahtar(x[0]) in onceki_bm]
    for r in satirlar:  # alternatif başka satırın birincili olamaz
        r["alternatifler"] = [x for x in r["alternatifler"] if x["id"] not in birincil_ids][:2]
    for b, alt in bm[:max(PLAN_EN_AZ - len(satirlar), 1 if bm else 0)]:
        if len(satirlar) >= PLAN_EN_COK:
            break
        adim = str(b.get("kume") or "hedefe-ozel")
        satirlar.append(plan_satiri(asama, "hedefe-ozel" if adim in roller else adim, b, alt[:2], None, varsayilan))
        onceki_bm.add(anahtar(b))
    return satirlar, amac


def plan_jev_kosulu(hedef, a, cwd):
    """(motor yolu ya da None, atlama durumu ya da None, bayrak). İstem anı Jev koşullarıyla aynı, ek olarak bayrak plan true."""
    b = jev_bayrak()
    kill = (os.environ.get("JEV_ROUTER") or "").strip().lower()
    if b.get("on") is not True or b.get("mode") not in JEV_MODLAR or b.get("plan") is not True or (kill and kill not in JEV_MODLAR):
        return None, "off", b
    if denylist_eslesir(hedef, a.get("query_denylist"), a.get("_denylist_okunamadi")):
        return None, "denylist", b
    motor = jev_motoru()
    if not motor:
        return None, "off", b
    P = profil_okuyucu()
    try:
        st = P.isolation_state() if P else None
        if not st or not st.get("configured") or st.get("error"):
            return None, "skip", b
        if jev_yalitik(P, st, b, cwd):
            return None, "isolated", b
    except Exception:
        return None, "skip", b
    return motor, None, b


def plan_zaman_asimi():
    try:
        v = float(os.environ.get("MASTER_ROUTER_PLAN_TIMEOUT_S") or PLAN_ZAMAN_ASIMI_S)
    except ValueError:
        v = PLAN_ZAMAN_ASIMI_S
    return min(max(v, 0.1), PLAN_ZAMAN_ASIMI_S)


def plan_jev_cagir(motor, veri, duvar):
    """jev_engine.py plan alt süreci (hedef yalnız stdin'de). Hiçbir hata yükselmez; status JEV_STATUS dışındaysa error."""
    import subprocess
    try:
        r = subprocess.run([sys.executable, motor, "plan"], input=json.dumps(veri, ensure_ascii=False), capture_output=True,
                           text=True, timeout=duvar)
        cikti = json.loads(r.stdout.strip().splitlines()[-1])
        if not isinstance(cikti, dict) or cikti.get("status") not in JEV_STATUS:
            raise ValueError
    except subprocess.TimeoutExpired:
        cikti = {"status": "timeout"}
    except Exception:
        cikti = {"status": "error"}
    return cikti


def plan_jev_birlestir(satirlar, j, b, cwd):
    """Bir aşamanın satırları ile Jev çıktısı; menü dışı ad yok sayılır. Döner: yeniden sıralanmış satırlar."""
    ids = {x["id"] for r in satirlar for x in [r["birincil"]] + r["alternatifler"]}
    p = {}
    for x in j.get("siralama") or []:
        if isinstance(x, dict) and x.get("id") in ids and _olasilik(x.get("p")) is not None:
            p.setdefault(x["id"], _olasilik(x["p"]))
    esik = _olasilik(b.get("esik_birincil"))
    esik = JEV_VARSAYILAN["esik_birincil"] if esik is None else esik
    for r in satirlar:
        birincil_ids = {x["birincil"]["id"] for x in satirlar}
        en = max(r["alternatifler"], key=lambda x: p.get(x["id"], -1), default=None)
        pb = p.get(r["birincil"]["id"], -1)
        if not r.get("_sabit") and en is not None and en["id"] not in birincil_ids and p.get(en["id"], -1) >= esik \
                and p.get(en["id"], -1) > pb:
            r["alternatifler"] = [r["birincil"]] + [x for x in r["alternatifler"] if x is not en]
            r["birincil"] = en
        r["guven"] = round(p[r["birincil"]["id"]], 4) if r["birincil"]["id"] in p else None
    kume = j.get("kume")
    sirali = sorted(enumerate(satirlar), key=lambda ix: (0 if ix[1].get("_sabit") else 1,
                                                         -(ix[1]["guven"] if ix[1]["guven"] is not None else -1),
                                                         0 if kume and ix[1].get("_kume") == kume else 1, ix[0]))
    satirlar = [r for _, r in sirali]
    mt, mtp = j.get("model_tier"), _olasilik(j.get("model_tier_p"))
    if mt in KADEME_SIRA:
        for r in satirlar:
            if not r.get("_slot_kademe") and (KADEME_SIRA[mt] >= KADEME_SIRA[r["model_tier"]] or (mtp is not None and mtp >= PLAN_KADEME_INDIRME_P)):
                r["model_tier"] = mt  # slotta açık kademe Jev ile değişmez
    con = j.get("connector")
    if isinstance(con, str) and satirlar and satirlar[0]["connector"] is None:
        c = next((c for c in CONNECTORLAR if c["ad"] == con and c.get("oneri", True) and kapsam_uygun(c, cwd)), None)
        if c is not None:
            satirlar[0]["connector"] = _connector_nesnesi(c)
    return satirlar


def _asama_menusu(satir):
    out, gorulen = [], set()
    for r in satir:
        for x in [r["birincil"]] + r["alternatifler"]:
            if x["id"] not in gorulen:
                gorulen.add(x["id"])
                out.append(x)
    return out


ALARM_HEDEFI = re.compile(r"^alarm ([a-z0-9][a-z0-9-]*):")  # flowmap.py alarm plan_komutu hedef biçimi


def plan_alarm(hedef, fm):
    """Hedef 'alarm <kimlik>: ...' ile başlıyor ve kimlik flowmap alarm_asama'da ise o girdi, değilse None."""
    m = ALARM_HEDEFI.match(hedef or "")
    if not m:
        return None
    return next((x for x in fm.get("alarm_asama") or [] if isinstance(x, dict) and x.get("alarm") == m.group(1)
                 and isinstance(x.get("asama"), str) and isinstance(x.get("birincil"), str)), None)


def plan_alarm_bagla(satirlar, girdi, havuz, asama):
    """Alarm birincili aşamanın ilk satırı (adım 'alarm', sabit: Jev yerinden oynatmaz). Aynı birincilli satır ve
    alternatif düşer; aşama en çok PLAN_EN_COK satır. Birincil havuzda yoksa satırlar aynen döner."""
    b = havuz.get(girdi["birincil"])
    if b is None:
        return satirlar
    k = anahtar(b)
    kalan = [r for r in satirlar if r["birincil"]["id"] != k]
    for r in kalan:
        r["alternatifler"] = [x for x in r["alternatifler"] if x["id"] != k]
    ilk = plan_satiri(asama, "alarm", b, [], None, "deep" if asama in PLAN_DERIN else "balanced")
    ilk["_sabit"] = True
    return [ilk] + kalan[:PLAN_EN_COK - 1]


OLCUM_UYARISI = "eksik ölçüm"


def olcum_kapisi_tanimi(fm):
    """flowmap buyume.olcum.olcum_kapisi: (kanal aşamaları, tracking planı yöntemleri, connector ad desenleri)."""
    k = ((fm.get("buyume") or {}).get("olcum") or {}).get("olcum_kapisi")
    k = k if isinstance(k, dict) else {}
    liste = lambda ad: [x.strip() for x in k.get(ad) if isinstance(x, str) and x.strip()] if isinstance(k.get(ad), list) else []
    return liste("kanal_asamalari"), set(liste("tracking_yontemleri")), [x.lower() for x in liste("connector_desenleri")]


def olcum_connectorleri(desenler, cwd):
    """Kurulu (kurulu false değil), önerilebilir ve kapsamı uygun native connector'lardan adı bir ölçüm desenini içerenler."""
    out = set()
    for c in CONNECTORLAR:
        if c.get("kurulu") is False or not c.get("oneri", True) or not kapsam_uygun(c, cwd):
            continue
        adlar = {str(x).lower().replace("_", "-") for x in (c.get("fm_ad"), c["ad"], c["ad"].split(":")[-1]) if x}
        if any(d in ad for d in desenler for ad in adlar):
            out.add(c["ad"])
    return out


def olcum_kapisi(satirlar, fm, cwd):
    """Ölçüm önce: kanal aşaması satırı varken olcum aşamasında tracking planı yöntemi satırı ya da kurulu ölçüm connector'ı
    yoksa kanal satırlarına uyari yazılır, bağ varsa alan kaldırılır. Döner: uyarı alan kanal aşamaları (plan sırasıyla)."""
    kanallar, yontemler, desenler = olcum_kapisi_tanimi(fm)
    kanal = list(dict.fromkeys(r["asama"] for r in satirlar if r["asama"] in kanallar))
    olcum = [r for r in satirlar if r["asama"] == "olcum"]
    bag = bool(olcum) and (any(r["birincil"]["id"] in yontemler for r in olcum) or bool(olcum_connectorleri(desenler, cwd)))
    eksik = [] if bag else kanal
    for r in satirlar:
        if r["asama"] in eksik:
            r["uyari"] = OLCUM_UYARISI
        else:
            r.pop("uyari", None)
    return eksik


def toolchain_uret(hedef, a, durum, arketip="auto", asamalar="auto", cwd=None):
    """am-toolchain/1 nesnesi (ilk üretim: satır kimlikleri ve tek gecmis olayı). PlanHatasi kullanım hatası; RuntimeError flowmap yok."""
    cwd = cwd or os.getcwd()
    F, fm = flowmap_modulu(), flowmap_yukle()
    if F is None or fm is None:
        raise RuntimeError("flowmap yüklenemedi")
    k = F.classify(hedef, fm)
    liste, arch = plan_asamalari(fm, k, arketip, asamalar, hedef)
    overlays = list(k.get("overlays") or [])
    buyume_set = set(fm["sozluk"]["buyume_asamalari"])
    bindirme_asamasi = next((x for x in liste if x not in ERKEN_ASAMALAR and x not in buyume_set), liste[0])
    bindirme = [s for o in overlays for s in (fm.get("bindirme_slotlari") or {}).get(o) or []]
    havuz = plan_havuzu(durum[0])
    asama_satirlari, amaclar, bos, onceki_bm = {}, {}, [], set()
    for st in liste:
        satir, amac = plan_asama(hedef, st, st in buyume_set, arch, bindirme if st == bindirme_asamasi else [], fm, F, a, durum, havuz, cwd,
                                 onceki_bm)
        if satir:
            asama_satirlari[st], amaclar[st] = satir, amac
        else:
            bos.append(st)
    alarm_girdisi = plan_alarm(hedef, fm)
    if alarm_girdisi and alarm_girdisi["asama"] in liste:
        st = alarm_girdisi["asama"]
        asama_satirlari[st] = plan_alarm_bagla(asama_satirlari.get(st) or [], alarm_girdisi, havuz, st)
        amaclar.setdefault(st, st)
        bos = [x for x in bos if x != st or not asama_satirlari[st]]
    t0 = time.monotonic()
    tc_id = f"tc-{time.time_ns():x}"
    motor_yolu, atla, b = plan_jev_kosulu(hedef, a, cwd)
    ayrinti = {"motor": "yerel", "status": atla or "off", "latency_ms": None, "usd": None}
    if motor_yolu and asama_satirlari:
        bilgi = lambda i: havuz.get(i) or {}
        veri = {"hedef": hedef, "cwd": cwd, "decision_id": tc_id, "route_prompt_hash": istem_hash(hedef), "zaman_asimi_s": plan_zaman_asimi(), "flow": {"archetype": arch, "overlays": overlays},
                "asamalar": [{"asama": st, "amac": amaclar[st],
                              "adaylar": [{"id": x["id"], "tur": x["tur"], "ad": x["id"].split(":")[-1], "aciklama": _aciklama(bilgi(x["id"])),
                                           "kume": str(bilgi(x["id"]).get("kume") or "")} for x in _asama_menusu(satir)][:PLAN_JEV_ADAY]}
                             for st, satir in asama_satirlari.items()],
                "kumeler": kume_aciklamalari(),
                "connectorler": [{"id": c["ad"], "aciklama": _aciklama(c)} for c in CONNECTORLAR if c.get("oneri", True) and kapsam_uygun(c, cwd)]}
        cikti = plan_jev_cagir(motor_yolu, veri, plan_zaman_asimi() + 1.5)
        usd = cikti.get("usd")
        ayrinti.update(status=cikti["status"], latency_ms=int((time.monotonic() - t0) * 1000),
                       usd=usd if isinstance(usd, (int, float)) and not isinstance(usd, bool) else None)
        if cikti["status"] == "ok":
            ayrinti["motor"] = "jev"
            jv = {x.get("asama"): x for x in cikti.get("asamalar") or [] if isinstance(x, dict)}
            for st in list(asama_satirlari):
                if isinstance(jv.get(st), dict):
                    asama_satirlari[st] = plan_jev_birlestir(asama_satirlari[st], jv[st], b, cwd)
    satirlar = []
    for st in liste:
        for r in asama_satirlari.get(st) or []:
            satirlar.append({"row_id": f"{tc_id}-{len(satirlar) + 1}", **{k_: v for k_, v in r.items() if not k_.startswith("_")}})
    ayrinti.update(satir=len(satirlar), arketip_kaynak="auto" if arketip in (None, "", "auto") else "arguman",
                   asama_kaynak="auto" if asamalar in (None, "", "auto") else "arguman")
    eksik_olcum = olcum_kapisi(satirlar, fm, cwd)
    if eksik_olcum:
        ayrinti["uyari"] = {"eksik_olcum": eksik_olcum}
    if bos:
        ayrinti["bos_asama"] = bos
    simdi = int(time.time())
    return {"schema": "am-toolchain/1", "toolchain_id": tc_id, "ts": simdi, "hedef_hash": istem_hash(hedef), "motor": ayrinti["motor"],
            "stage_listesi": [st for st in liste if st in asama_satirlari], "archetype": arch, "overlays": overlays,
            "satirlar": satirlar, "gecmis": [{"ts": simdi, "olay": "olusturuldu", "ayrinti": ayrinti}]}


def toolchain_birlestir(onceki, yeni):
    """İkinci koşu: toolchain_id ve eski gecmis korunur; satır (aşama, birincil) ya da (aşama, adım) eşleşirse row_id korunur
    (birincil ve hedef_hash aynıysa karar ve neden de). Eşleşmeyen yeni satır en büyük numaradan sonra numara alır; düşen satır gecmis'e."""
    tc_id = onceki["toolchain_id"]
    ayni_hedef = onceki.get("hedef_hash") == yeni["hedef_hash"]
    eski = list(onceki["satirlar"])
    n = max([int(r["row_id"].rsplit("-", 1)[1]) for r in eski if re.fullmatch(r"tc-[0-9a-f]+-[1-9][0-9]*", r["row_id"])] or [0])
    kullanilan, eklenen, degisen, korunan, satirlar = set(), [], [], [], []
    for r in yeni["satirlar"]:
        r = dict(r)
        es = next((e for e in eski if e["row_id"] not in kullanilan and e.get("asama") == r["asama"]
                   and (e.get("birincil") or {}).get("id") == r["birincil"]["id"]), None)
        if es is not None:
            if ayni_hedef:
                r["karar"], r["neden"] = es.get("karar"), es.get("neden")
            korunan.append(es["row_id"])
        else:
            es = next((e for e in eski if e["row_id"] not in kullanilan and e.get("asama") == r["asama"] and e.get("adim") == r["adim"]), None)
            if es is not None:
                degisen.append(es["row_id"])
        if es is not None:
            r["row_id"] = es["row_id"]
            kullanilan.add(es["row_id"])
        else:
            n += 1
            r["row_id"] = f"{tc_id}-{n}"
            eklenen.append(r["row_id"])
        satirlar.append(r)
    ayrinti = dict(yeni["gecmis"][-1]["ayrinti"])
    ayrinti.update(korunan=korunan, degisen=degisen, eklenen=eklenen, dusen=[e["row_id"] for e in eski if e["row_id"] not in kullanilan])
    if not ayni_hedef:
        ayrinti["hedef_degisti"] = True
    return {**yeni, "toolchain_id": tc_id, "satirlar": satirlar,
            "gecmis": list(onceki.get("gecmis") or []) + [{"ts": yeni["ts"], "olay": "yeniden_uretildi", "ayrinti": ayrinti}]}


def toolchain_oku(yol):
    """Önceki toolchain.json: yoksa None; okunamaz ya da am-toolchain/1 değilse ValueError (üstüne yazılmaz)."""
    if not yol.exists():
        return None
    veri = json.loads(yol.read_text(encoding="utf-8"))
    if not isinstance(veri, dict) or veri.get("schema") != "am-toolchain/1" or not re.fullmatch(r"tc-[0-9a-f]+", str(veri.get("toolchain_id"))) \
            or not isinstance(veri.get("satirlar"), list) or not isinstance(veri.get("gecmis", []), list) \
            or not all(isinstance(r, dict) and isinstance(r.get("row_id"), str) for r in veri["satirlar"]):
        raise ValueError("am-toolchain/1 değil")
    return veri


def toolchain_yaz(yol, tc):
    """Atomik yazım: aynı dizinde geçici dosya, sonra os.replace."""
    yol.parent.mkdir(parents=True, exist_ok=True)
    fd, gecici = tempfile.mkstemp(prefix=".toolchain-", suffix=".json", dir=str(yol.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps(tc, ensure_ascii=False, indent=1) + "\n")
        os.replace(gecici, yol)
    except Exception:
        try:
            os.unlink(gecici)
        except OSError:
            pass
        raise


def plan_tablosu(tc):
    satir = ["| Aşama | Adım | Birincil | Alternatif | Connector | Model | Güven | Karar |", "|---|---|---|---|---|---|---|---|"]
    for r in tc["satirlar"]:
        c = r["connector"]
        hucre = [r["asama"], r["adim"], f"{r['birincil']['id']} ({r['birincil']['acma']})",
                 ", ".join(x["id"] for x in r["alternatifler"]) or "-", c["id"] if c else "-", r["model_tier"],
                 "-" if r["guven"] is None else f"{r['guven']:.2f}", r["karar"] or "-"]
        satir.append("| " + " | ".join(str(x).replace("|", "/").replace("\n", " ") for x in hucre) + " |")
    g = tc["gecmis"][-1]["ayrinti"] or {}
    eksik = list(dict.fromkeys(r["asama"] for r in tc["satirlar"] if r.get("uyari") == OLCUM_UYARISI))
    if eksik:
        satir.append(f"uyari: {OLCUM_UYARISI} ({', '.join(eksik)}): kanal işinden önce olcum aşaması (tracking planı ya da"
                     " kurulu ölçüm connector'ı)")
    return (f"toolchain {tc['toolchain_id']} | motor {tc['motor']} | status {g.get('status')} | arketip {tc['archetype'] or '-'}"
            f" | bindirme {','.join(tc['overlays']) or '-'}\n" + "\n".join(satir))


PLAN_KULLANIM = 'kullanım: router.py --plan "<hedef>" [--arketip auto|<ad>] [--asamalar auto|a,b] [--out <klasör>] [--json]'


def cli_plan(argv):
    """--plan modu. Çıkış: 0 tamam, 1 flowmap ya da --out dosyası hatası, 2 kullanım hatası."""
    sec = {}
    try:
        i = argv.index("--plan")
        hedef = argv[i + 1] if i + 1 < len(argv) else ""
        if not hedef.strip() or hedef.startswith("--"):
            raise PlanHatasi("hedef boş")
        for bay in ("--arketip", "--asamalar", "--out"):
            if bay in argv:
                j = argv.index(bay)
                if j + 1 >= len(argv) or argv[j + 1].startswith("--"):
                    raise PlanHatasi(f"{bay} değer ister")
                sec[bay] = argv[j + 1]
        a = ayar()
        a["budget_ms"] = a["native_budget_ms"] = PLAN_BUTCE_MS  # plan anı tam havuz: zaman bütçesiyle native katman atlanmaz
        durum = yukle(a)
        tc = toolchain_uret(hedef.strip()[:4000], a, durum, sec.get("--arketip", "auto"), sec.get("--asamalar", "auto"), os.getcwd())
    except PlanHatasi as e:
        print(f"router --plan: {e}\n{PLAN_KULLANIM}", file=sys.stderr)
        return 2
    except RuntimeError as e:
        print(f"router --plan: {e}", file=sys.stderr)
        return 1
    if sec.get("--out"):
        yol = Path(os.path.expanduser(sec["--out"])) / "toolchain.json"
        try:
            onceki = toolchain_oku(yol)
        except (OSError, ValueError) as e:
            print(f"router --plan: {yol} okunamadı, üstüne yazılmadı ({e.__class__.__name__})", file=sys.stderr)
            return 1
        if onceki is not None:
            tc = toolchain_birlestir(onceki, tc)
        try:
            toolchain_yaz(yol, tc)
        except OSError as e:
            print(f"router --plan: {yol} yazılamadı ({e.__class__.__name__})", file=sys.stderr)
            return 1
    print(json.dumps(tc, ensure_ascii=False, indent=1) if "--json" in argv else plan_tablosu(tc))
    return 0


KARAR_KULLANIM = 'kullanım: router.py --plan-karar <row_id> EVET|HAYIR --neden "<metin>" --out <klasör>'


def cli_plan_karar(argv):
    """--plan-karar modu: taahhüt kararının tek yazıcısı. <klasör>/toolchain.json içinde bir satırın karar ve nedenini yazar,
    gecmis'e {olay: karar, ayrinti: {row_id, karar, onceki}} ekler (neden metni gecmis'e girmez); atomik yazım.
    Çıkış: 0 tamam, 1 dosya yok, okunamaz ya da satır yok (dosyaya dokunulmaz), 2 kullanım hatası."""
    try:
        i = argv.index("--plan-karar")
        row_id, karar_ = (argv[i + 1:i + 3] + ["", ""])[:2]
        if not re.fullmatch(r"tc-[0-9a-f]+-[1-9][0-9]*", row_id):
            raise PlanHatasi("row_id geçersiz")
        if karar_ not in ("EVET", "HAYIR"):
            raise PlanHatasi("karar EVET ya da HAYIR olmalı")
        sec = {}
        for bay in ("--neden", "--out"):
            j = argv.index(bay) if bay in argv else -1
            if j < 0 or j + 1 >= len(argv) or argv[j + 1].startswith("--") or not argv[j + 1].strip():
                raise PlanHatasi(f"{bay} değer ister")
            sec[bay] = argv[j + 1]
    except PlanHatasi as e:
        print(f"router --plan-karar: {e}\n{KARAR_KULLANIM}", file=sys.stderr)
        return 2
    yol = Path(os.path.expanduser(sec["--out"])) / "toolchain.json"
    try:
        tc = toolchain_oku(yol)
    except (OSError, ValueError) as e:
        print(f"router --plan-karar: {yol} okunamadı ({e.__class__.__name__})", file=sys.stderr)
        return 1
    satir = next((r for r in (tc or {}).get("satirlar") or [] if r.get("row_id") == row_id), None)
    if satir is None:
        print(f"router --plan-karar: {'toolchain.json yok' if tc is None else 'satır yok: ' + row_id} ({yol})", file=sys.stderr)
        return 1
    onceki = satir.get("karar")
    satir["karar"], satir["neden"] = karar_, sec["--neden"].strip()[:500]
    tc["gecmis"] = list(tc.get("gecmis") or []) + [{"ts": int(time.time()), "olay": "karar",
                                                   "ayrinti": {"row_id": row_id, "karar": karar_, "onceki": onceki}}]
    try:
        toolchain_yaz(yol, tc)
    except OSError as e:
        print(f"router --plan-karar: {yol} yazılamadı ({e.__class__.__name__})", file=sys.stderr)
        return 1
    print(f"{row_id} {karar_}")
    return 0


# ---- modlar ----------------------------------------------------------------
def hook(girdi):
    olay = girdi.get("hook_event_name") or ""
    oturum = girdi.get("session_id") or ""
    if olay == "SessionStart":
        if girdi.get("source") in ("clear", "compact"):
            yol = hafiza_yolu(oturum)
            if yol:
                try:
                    yol.unlink()
                except OSError:
                    pass
        return 0
    if not girdi.get("transcript_path"):
        return 0  # oturum kaydı yok (kalıcı olmayan tek seferlik oturum): öneri ve olay satırı ölçümü kirletir
    if girdi.get("agent_id") or girdi.get("agent_type") or girdi.get("subagent"):
        return 0  # alt ajanlar belirli bir görevle çağrılır: öneri yok
    prompt = (girdi.get("prompt") or "").strip()
    # Kullanıcının kabukta çalıştırdığı komut (! ile), yerel komut çıktıları (/compact vb.) ve harness bildirimleri
    # (arka plan görevi tamamlandı, sistem hatırlatması) bir iş isteği değildir.
    if re.match(r"<(bash-input|bash-stdout|bash-stderr|command-name|command-message|local-command-stdout|local-command-caveat|"
                r"system-reminder|task-notification|agent-message|send_user_message_question_reply)\b", prompt):
        return 0
    # Zamanlanmış tur ve Codex stop-gate incelemesi; genel <task> etiketi kullanıcı istemi olabilir, yalnız stop-gate açılışı eşleşir.
    if re.match(r"<(scheduled-task|heartbeat)\b|<task>\s*Run a stop-gate review\b", prompt):
        rota_yaz(bos_nesne("zamanlanmis", girdi.get("prompt") or ""))
        return 0
    # Oturumlar arası mesaj gerçek iş taşıyabilir: zarf etiketi sıyrılır, gövde yönlendirilir (prompt_hash ham istemden kalır).
    if re.match(r"<cross-session-message\b", prompt):
        prompt = re.sub(r"""^<cross-session-message\b(?:"[^"]*"|[^>"])*>|</cross-session-message>\s*$""", "", prompt).strip()
    prompt = re.sub(r"<pasted_content[^>]*>.*?</pasted_content[^>]*>", " ", prompt, flags=re.S)
    if not prompt or prompt.startswith("/") or len(prompt) < 12 or not INDEKS.exists():
        return 0
    a = ayar()
    ham = girdi.get("prompt") or ""
    if denylist_eslesir(prompt, a.get("query_denylist"), a.get("_denylist_okunamadi")):
        rota_yaz(bos_nesne("denylist", ham))  # terim ve istem yazılmaz; amcore satırı da yok
        return 0
    belgeler, df, uzunluk, ort = yukle(a)
    nesne, sonuc, bilgi = karar(prompt[:4000], a, (belgeler, df, uzunluk, ort), cwd=girdi.get("cwd") or os.getcwd(), ham=ham, girdi=girdi)

    def yaz():
        rota_yaz(nesne)
        golge_baslat(bilgi.get("golge"), nesne)  # shadow: ilk satırdan sonra; çocuk aynı decision_id ile ikinci satırı yazar
    debug = os.environ.get("MASTER_ROUTER_DEBUG")
    if debug:
        print(f"router: kapi={bilgi['kapi']} ust={bilgi['ust']} ret={bilgi['ret']} ms={(time.monotonic() - T0) * 1000:.0f}"
              f" repo_tf={ONBELLEK['repo']} native_atlandi={ONBELLEK['native_atlandi']} rerank_atlandi={bool(bilgi.get('butce'))}"
              f" tf_onbellek={ONBELLEK['durum']}", file=sys.stderr)
        print(f"router: akis={bilgi.get('akis')} status={nesne['status']}", file=sys.stderr)
        for s, b, f in sonuc:
            print(f"  {s:6.2f} fit={f} {b['ad']}", file=sys.stderr)
    gunluk({"t": int(time.time()), "kapi": bilgi["kapi"], "ret": bilgi["ret"], "secilen": [b["ad"] for _, b, _ in sonuc]}, girdi)
    if bilgi.get("jev_sessiz"):
        yaz()  # Jev: yöntem gerekmiyor (needs_method_p < esik_gerekli); blok basılmaz
        return 0
    eylemli = bool(EYLEM.search(prompt)) and len(prompt.split()) >= 6
    komut = guclu_komut(prompt[:4000], belgeler, df, uzunluk, ort, ilk_sira=not sonuc)
    if not sonuc and not komut:
        if bilgi["kapi"] in YEDEK_KAPILAR and eylemli:
            # Geniş yönlendirme: doğrudan eşleşme yoksa da iş atlanmasın; en yakın kümeler ve kodsuz katalog gösterilir.
            if "clusters" in ((nesne.get("jev_akis") or {}).get("uygulanan") or []):
                kumeler = list(nesne["clusters"])  # Jev küme cevabı (p >= esik_birincil)
            else:
                skorlar, _ = ara(prompt[:4000], belgeler, df, uzunluk, ort)
                kumeler = []
                for _, b in skorlar[:8]:
                    if b.get("kume") and b["kume"] not in kumeler and b.get("kaynak") != "native":  # native katalogda yok
                        kumeler.append(b["kume"])
                nesne["clusters"] = kumeler[:2]
            yakin = f" (en yakın kümeler: {', '.join(kumeler[:2])})" if kumeler else ""
            baglam = ("Master yönlendirici: bu istekle doğrudan eşleşen yöntem yok. İş bir yöntem gerektiriyorsa z2o-os:which-skill ile "
                      f"katalogdan uygun yöntem ya da yöntemleri seç{yakin}; gerektirmiyorsa yok say.")
            if nesne.get("connector"):
                baglam += "\n" + connector_satiri(nesne["connector"])  # istemdeki connector adı ya da Jev cevabı (p >= esik_birincil)
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": baglam}}, ensure_ascii=False))
        elif nesne.get("connector"):
            # Tek başına Connector satırı da öneri satırları gibi oturum hafızasına uyar: aynı connector oturumda bir kez basılır.
            h = hafiza_oku(oturum)
            h["n"] += 1
            con_anahtar = "connector:" + str(nesne["connector"].get("id"))
            if con_anahtar not in h["onerilen"]:
                h["onerilen"][con_anahtar] = h["n"]
                print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                                         "additionalContext": connector_satiri(nesne["connector"])}}, ensure_ascii=False))
            hafiza_yaz(oturum, h)
        yaz()
        return 0
    h = hafiza_oku(oturum)
    h["n"] += 1
    ust = [b for _, b, _ in sonuc[:GORUNUR]]
    yeni_var = any(anahtar(b) not in h["onerilen"] for b in ust)
    if komut and anahtar(komut) in h["onerilen"]:
        komut = None
    satirlar = []
    ilk_tasarim = bool(ust) and ust[0].get("ad") == "brainstorm-to-design" and anahtar(ust[0]) not in h["onerilen"]
    if yeni_var:
        eksik = eksik_bagimlilik()
        for i, b in enumerate(ust):
            satirlar.append(birincil_satiri(b, bilgi.get("ek"), eksik) if i == 0 else alternatif_satiri(b, bilgi.get("ek"), eksik))
            h["onerilen"][anahtar(b)] = h["n"]
        if nesne.get("connector"):
            satirlar.append(connector_satiri(nesne["connector"]))
        if ilk_tasarim:
            satirlar.append(TASARIM_KAPISI)
    if komut:
        satir = f"- /z2o-commands:{komut['ad']} [command, kullanıcı çağırır]: {neden(komut)} -> kullanıcıya bu komutu önermeyi düşün"
        if komut_ilk(prompt[:4000], komut, belgeler, df, uzunluk, ort):
            satirlar.insert(0, satir)
        else:
            satirlar.append(satir)
        h["onerilen"][anahtar(komut)] = h["n"]
    if ust and not yeni_var and len(satirlar) < 5:
        satirlar.append("Bu oturumda daha önce önerilen yöntemler yine ilgili olabilir: " + ", ".join(b["ad"] for b in ust) + ".")
    hafiza_yaz(oturum, h)
    if komut and nesne["status"] == "sessiz":
        nesne["status"] = "ok"
    yaz()
    if yeni_var or komut:
        satirlar, kok = kok_kisalt(satirlar)
        satirlar.insert(0, "Master yönlendirici: Birincil uyuyorsa onu aç ve uygula; bir alternatif daha iyi uyuyorsa onu aç, birden çoğu "
                           "uyuyorsa birleştir; hiçbiri uymuyorsa ve iş önemsiz değilse z2o-os:which-skill kataloğuna bak."
                           + (f" Yollar: $KOK={kok}" if kok else ""))
    if not satirlar:
        return 0
    baglam = "\n".join(satirlar)[:9500]
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": baglam}}, ensure_ascii=False))
    return 0


def cli_sorgu(arg):
    a = ayar()
    belgeler, df, uzunluk, ort = yukle()
    top = int(arg.get("top", 5))
    sonuc, bilgi = sec(arg["query"], a, belgeler, df, uzunluk, ort, rerank=arg.get("rerank", False), hepsi=True)
    if arg.get("rerank"):
        gorulen = {b["ad"] for _, b, _ in sonuc}
        skorlar, _ = ara(arg["query"], belgeler, df, uzunluk, ort)
        sonuc += [(s, b, None) for s, b in skorlar if b["ad"] not in gorulen][: max(0, top - len(sonuc))]
    satirlar = [{"ad": b["ad"], "tur": b["tur"], "kume": b.get("kume", ""), "skor": round(s, 2), "uyum": None if f is None else round(f, 2),
                 "kayitli": b.get("kayitli", False), "oneri": b.get("oneri", True), "durum": b.get("durum", "indeksli"),
                 "yol": str(dosya_yolu(b)), "ornekler": b.get("ornek", [])[:3]} for s, b, f in sonuc[:top]]
    if arg.get("json"):
        print(json.dumps({"sorgu": arg["query"], "sonuc": satirlar, "ret": bilgi["ret"]}, ensure_ascii=False, indent=1))
    else:
        for r in satirlar:
            print(f"{r['skor']:6.2f} {r['ad']} [{r['tur']}, {'kayıtlı' if r['kayitli'] else 'kütüphane'}] {r['yol']}")
    return 0


def cli_eval(yol, top):
    a = ayar()
    belgeler, df, uzunluk, ort = yukle()
    dogru = say = 0
    kacan = []
    for satir in Path(yol).read_text(encoding="utf-8").splitlines():
        if not satir.strip() or satir.lstrip().startswith(("//", "#")):
            continue
        f = json.loads(satir)
        # Alanlar: routing-eval biçimi (intent, expected|expected_skill, accept) ya da eski biçim (prompt, beklenen)
        istek = f.get("intent") or f.get("prompt") or ""
        beklenen = f.get("expected") or f.get("expected_skill") or f.get("beklenen") or ""
        kabul = {beklenen, *f.get("accept", [])}
        if beklenen == "none":
            sonuc, _ = sec(istek, a, belgeler, df, uzunluk, ort, rerank=True, hepsi=False)
            adlar = [b["ad"] for _, b, _ in sonuc[:top]]
            isabet = not adlar
        else:
            sonuc, _ = sec(istek, a, belgeler, df, uzunluk, ort, rerank=False, hepsi=True)
            adlar = [b["ad"] for _, b, _ in sonuc[:top]]
            isabet = bool(kabul & set(adlar))
        say += 1
        if isabet:
            dogru += 1
        else:
            kacan.append({"prompt": istek[:80], "beklenen": beklenen, "gelen": adlar})
    print(json.dumps({"toplam": say, "ilk_n_dogru": dogru, "oran": round(dogru / max(say, 1), 3), "kacan": kacan[:20]}, ensure_ascii=False, indent=1))
    return 0


def main():
    argv = sys.argv[1:]
    if "--query" in argv:
        i = argv.index("--query")
        arg = {"query": argv[i + 1], "json": "--json" in argv, "rerank": "--rerank" in argv}
        if "--top" in argv:
            arg["top"] = argv[argv.index("--top") + 1]
        return cli_sorgu(arg)
    if "--eval" in argv:
        top = int(argv[argv.index("--top") + 1]) if "--top" in argv else 3
        return cli_eval(argv[argv.index("--eval") + 1], top)
    if "--plan-karar" in argv:
        return cli_plan_karar(argv)
    if "--plan" in argv:
        return cli_plan(argv)
    if "--jev-golge" in argv:
        golge_cocuk()
        return 0
    if os.environ.get("MASTER_ROUTER_OFF") == "1":
        return 0
    try:
        girdi = json.load(sys.stdin)
    except Exception:
        return 0
    if "--reset" in argv:
        girdi["hook_event_name"], girdi["source"] = "SessionStart", "clear"
    try:
        return hook(girdi)
    except Exception as e:  # fail-open
        if os.environ.get("MASTER_ROUTER_DEBUG"):
            print(f"router hata: {e}", file=sys.stderr)
        if isinstance(girdi, dict) and girdi.get("hook_event_name") == "UserPromptSubmit" and girdi.get("prompt"):
            rota_yaz(bos_nesne("error", girdi.get("prompt")))
        return 0


if __name__ == "__main__":
    sys.exit(main())
