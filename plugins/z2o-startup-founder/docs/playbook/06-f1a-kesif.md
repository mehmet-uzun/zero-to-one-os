## 6. F1-A Keşif ve doğrulama (Mod A)

F1-A yeni app ya da tool fikrini kapı öncesi sınar: problem ve his (ya da iş acısı, ya da host ve çağıran), pazarın konsantrasyonu, paylaşılabilirlik / Day One / tool-first testi ve önceden yazılmış kill kriterleri. Faz bir kapıyla biter (K1A); kill kararı geçerli çıktıdır. Ön koşul K0 `geç` ve `mode: A`. Kaynak: v1 §3.1, §3.3, §3.4, §3.6; ops §2-3; b2b §7; tool §10.

### 6.1 Problem ve his

**Ortak kurallar.**
- Fikir "ne yapıyor" diye değil, "hangi boşluğu ya da acıyı dolduruyor ve bu en çok ne zaman hissediliyor" diye yazılır. Çıktı `F1/problem.md`.
- Tek persona yazılır. Persona özgüllüğü deterministik kontrolle değil, ayrı bağlam incelemesiyle (appb-gate-reviewer) değerlendirilir: "herkes", "tüm yetişkinler", "sağlığına dikkat edenler" ve eşanlamlı genellemeler `FAIL` (RT 11).
- Web araştırması yapan adım ile görüşme notlarına (kişisel veri) erişen adım ayrı agent'ta koşar; araştırma çıktısı yalnız dosya olarak aktarılır (lethal trifecta, doğrulandı; [Simon Willison](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/)). Görüşme notları üçüncü taraf servise gönderilmez; gönderilirse önce `UYARI (dış veri): <ne> → <servis>` satırı.
- Araştırma önce ücretsiz kaynakla: web araması ve sayfa okuma (`slot:web_research`). Ücretli araç (Similarweb, AppTweak, DataForSEO) yalnız `budget.py` sonrası, `tooling` kovasından.

**Dal C.** His haritası v1 §3.1'den aynen:

| Duygu boşluğu | Kazanan örnek | Mekanik | Ödeme anı | Ödeme biçimi |
| --- | --- | --- | --- | --- |
| "Sonra ne olacağını bilmem lazım" | ReelShort, DramaBox | 90 saniyelik bölümler, 10 bölüm ücretsiz | 11. bölüm, öpüşme anı | Coin, abonelik değil |
| "Orada bana ihtiyacı olan bir şey var" | Finch | Küçük kuşa bakmak = kendine bakmak | Gün 1, bedava katman yok | Abonelik, 9,99 USD/ay |
| "Biri beni gerçekten dinlesin" | Astrotalk, AI companion | Gerçek insan / karakter, dakika başı | Sohbetin en yoğun anı | Dakika başı, ön taahhüt yok |
| "Beni aptal gibi hissettirme" | Cal AI | Yazmayı sil, fotoğraf çek | İlk analizden sonra | Trial + abonelik |
| "Telefonum nefes aldı" | Cleaner app'ler | Tek swipe ile 12 GB | 2 saniyede sonuç | Haftalık abonelik |
| "Birlikte bir şey büyütüyoruz" | Pengu, couple app'ler | Ortak sorumluluk, utanç | Hayvan aç kalınca | Premium upgrade |
| "Suçluluk değil akış" | Faith / TikTok-tarzı İncil | Kaydırılabilir kutsal metin | Alışkanlık oturunca | Abonelik |

Kural: Ürün fikrini "ne yapıyor" diye değil, "hangi boşluğu dolduruyor ve kullanıcı o boşluğu en çok ne zaman hissediyor" diye yaz. Paywall o ana konur, onboarding'in sonuna değil.

Kanıt notu (v1 §15.1): tablo bir örnek setidir; karar kuralı tablonun altındaki cümledir. Örneklerin gelir kanıtı: ReelShort ve DramaBox (doğrulandı; [Sensor Tower short drama 2026](https://sensortower.com/blog/state-of-short-drama-apps-2026-report)); AI companion üst %10'un gelir payı %89 (doğrulandı; [TechCrunch](https://techcrunch.com/2025/08/12/ai-companion-apps-on-track-to-pull-in-120m-in-2025)); Cal AI (doğrulandı; [TechCrunch](https://techcrunch.com/?p=3098039)); Astrotalk (şirket açıklaması, denetlenmemiş; [Outlook Business](https://www.outlookbusiness.com/start-up/news/astrotalk-reports-85-revenue-growth-in-fy25-as-tier-i-cities-boost-platform-activity)); Finch 2,5 milyon USD/ay gelir rakamı (doğrulanmadı; yalnız ABD haftalık yaklaşık 380 bin USD tahmini var, [Sensor Tower](https://sensortower.com/blog/2025-q2-unified-top-5-health%20and%20fitness-units-us-600af518241bc16eb8dce802)); Finch fiyat satırı bu turda kontrol edilmedi (doğrulanmadı); Pengu rakamları (doğrulanmadı); cleaner ve Faith satırları kaynak dokümandan, birincil kaynak yok (doğrulanmadı). `F1/problem.md` C şablonu bu beş sütunu doldurur: boşluk, tetik anı, tek mekanik, ödeme anı, ödeme biçimi.

**Dal B.** His haritasının karşılığı iş (JTBD) ve acı haritasıdır; alıcı yapısı çok rollüdür (b2b §12: kullanıcı, champion, ekonomik alıcı, güvenlik ve procurement ayrı). Şablonlar: `NT/product/job-to-be-done`, `NT/product/user-interview-guide`. Tablo sentezdir:

| Sütun | Doldurma kuralı |
|---|---|
| İş (JTBD) | "<Rol>, <bağlam>'da <iş>'i yaptığında" tek cümle |
| Tetik anı | Acının en keskin olduğu iş akışı adımı (kapanış günü, denetim haftası, devir) |
| Bugünkü geçici çözüm | Tablo, e-posta, ajans, iç araç; adıyla |
| Acının maliyeti | Saat, para ya da risk; görüşmeden alıntıyla |
| Kullanıcı / champion | İşi yapan ve ürünü içeride savunacak kişi |
| Ekonomik alıcı | Bütçenin sahibi; unvanı ve bütçe satırı |
| Engelleyici | Güvenlik, procurement, IT; hangi belgeyi isteyeceği |

Kural: Ürün fikrini "hangi işin hangi anında, kimin bütçesinden ödenen bir acıyı azaltıyor" diye yaz. Ekonomik alıcı adlandırılamıyorsa fikir B değil C ya da H adayıdır; F0 yeniden koşar.

**Dal T.** Problem tanımı "hangi host'ta, hangi iş akışında, kim (insan mı agent mı) çağırır" sorusudur. Tablo sentezdir (tool §4, §10):

| Sütun | Doldurma kuralı |
|---|---|
| Host | Claude, ChatGPT, IDE (VS Code, JetBrains), tarayıcı, Raycast, Slack; birden çoksa öncelik sırası |
| İş akışı adımı | Kullanıcının host'ta zaten yaptığı iş; tool'un girdiği an |
| Birincil çağıran | `insan` ya da `agent` |
| Tetik | Komut, prompt, olay |
| Bugünkü yol | Kopyala-yapıştır, ayrı sekme, el ile API |
| Değer birimi | Çağrı, iş ya da koltuk |

Kural: Birincil çağıran agent ise değer birimi usage, insan ise koltuk ya da abonelik, karışıksa abonelik + usage (sentez, orta güven; tool §4). Claude ve ChatGPT dizinlerinde dijital satış olmadığı için gelir yolu dizin dışında yazılır (5.2 Dal T).

**Mod B notu.** Mod B bu fazdan geçmez; F1-B'ye (Bölüm 7) girer. Teşhiste "ürün değeri" boyutu yeniden giriş fazı seçilirse (7.8) F1-A'ya dönülür; o durumda 6.1 tablosu mevcut kullanıcı verisinden doldurulur: `F1/yorum-temalari.md` ve `F1/teshis-puan-karti.md` girdi olur, persona mevcut ödeyen kohorttan yazılır.

### 6.2 Geç mi kaldın? Konsantrasyon testi

**Ortak kurallar.** v1 §3.4 tablosu tüm dallarda ortak çerçevedir ve aynen taşınır:

| Sinyal | Eşik | Karar |
| --- | --- | --- |
| Üst %10'un gelir payı | %80 üstü (AI companion: %89) | Kategoriye aynı hisle girme; daha dar niş ya da yeni his |
| Son 12 ayda yeni app sayısı | Kategori büyüklüğünün %30'u üstü | Pazar doygun, farklılaşma sadece dağıtımla |
| Tek büyük kazanan, gerçek ikincisi yok | Evet | Açık alan var: ikinci olmak için niş + hız |
| Üst 5'in yorumlarında tekrarlanan şikayet | 100+ kullanıcı aynı temada | 8 haftada tek kişiyle çözülebilir bir boşluk |

Açık fikir havuzu (kaynak dokümandan): para biriktirince sakinleşen karakter, ilacını aldığında kendi hapını alan karakter, seninle aynı hızda iyileşen karakter, sigarayı bıraktığın her gün güçlenen karakter.

Kanıt notu: AI companion %89 doğrulandı ([TechCrunch, Appfigures verisi](https://techcrunch.com/2025/08/12/ai-companion-apps-on-track-to-pull-in-120m-in-2025)). Diğer üç eşik v1 kaynak dokümanının sezgisel eşikleridir, birincil kaynakları yoktur (sentez). Bu yüzden K1A'deki ölçüt "test yazılı ve kaynaklı"dır; eşiğin aşılması kendi başına `durdur` üretmez, kapı paketine `CONCERNS` olarak girer ve karar insandadır. Test sonucu `F1/rakip-matrisi.md`'ye her sinyal için değer, kaynak ve tarih satırıyla yazılır. Rakip taraması geniş ve bağımsız bir iş olduğu için `standard` ve `full` rigor'da paralel alt agent'lara bölünebilir; sıkı bağımlı işte bölünmez (doğrulandı; [Anthropic multi-agent](https://www.anthropic.com/engineering/multi-agent-research-system)).

**Dal C.** Veri: iTunes Search API (`slot:aso_metadata`), rakip yorumları için `slot:competitive_research`. Play tarafında veri kaynağı yoktur (env §3 boşluk 7); Play sinyalleri elle ve tarihli yazılır. Gelir payı için ücretli kaynak gerekiyorsa önce `budget.py`.

**Dal B.** Uygulama mağazası sinyalleri B'de zayıftır; konsantrasyon alıcının kısa listesinde ölçülür. B2B alıcılarının %51'i araştırmaya Google'dan çok AI chatbot ile başlıyor; %69'u chatbot önerisiyle ilk planladığından farklı bir vendor seçti (doğrulandı, ifade düzeltildi; [G2 The Answer Economy](https://company.g2.com/news/g2-research-the-answer-economy)). Day One listesinde ortalama yaklaşık 3,6 vendor var (doğrulanmadı: doğrulama turunda ayrıca kontrol edilmedi) ve kazananın %95'i o listede (doğrulandı; [6sense 2025](https://6sense.com/report/buyer-experience/)). Ek sinyaller:

| Sinyal | Ölçüm | Eşik | Karar |
|---|---|---|---|
| AI cevabında geçen vendor sayısı | 5 kategori sorgusu × 4 asistan (ChatGPT, Claude, Gemini, Perplexity); her cevapta geçen vendor'lar sayılır | Aynı 3-4 vendor cevapların çoğunda (sentez; 6sense ortalamasına dayanır) | Kategori kilitli: Day One'a girme planı (6.3) olmadan `netleştir` |
| Review sitesi derinliği | G2 ve Capterra'da kategori ilk 5'inin review sayısı | Eşik yok, değer yazılır (sentez) | İlk 10 review planı 6.3'e girer |
| Alternatif ve karşılaştırma içeriği | "<lider> alternatives", "<lider> vs" sorgularında üst sonuçlar | Eşik yok (sentez) | Boş alan varsa F6 GEO içerik önceliği (12.2) |

**Dal T.** "MCP sunucusu var" farklılaşma değildir; farklılaşma veri ve aksiyon sahipliğidir (sentez, tool §3). Ekosistem büyüklüğü bağlam bilgisidir: MCP Tier 1 SDK'ları ayda yaklaşık yarım milyar indirme (doğrulandı; [MCP blog](https://blog.modelcontextprotocol.io/tags/protocol/)); Glama 97.619 sunucu (ikincil tek kaynak, doğrulanmadı; [tech-insider](https://tech-insider.org/ie/model-context-protocol-mcp-update-2026/)). Ek sinyaller:

| Sinyal | Ölçüm | Eşik | Karar |
|---|---|---|---|
| Dizinde aynı işi yapan listeleme sayısı | Claude dizini, ChatGPT dizini, MCP registry ve hedef host marketplace'inde arama | Eşik yok, sayı yazılır (sentez) | Kalabalıksa farklılaşma 6.1 "değer birimi" ve veri sahipliğiyle yazılır |
| Verified etiketli rakip | Claude dizininde aynı kategoride Verified listeleme | Var / yok | Var: kullanım ve kalite sinyaliyle yarış. Verified incelemeye yükseltme otomatik ve başvurusuzdur; etiket reviewer'ın her tool'u test etmesinden sonra verilir (düzeltildi; [Claude docs](https://claude.com/docs/connectors/verification)) |
| Host'un yerleşik özelliği | Host aynı işi kendi özelliğiyle yapıyor mu | Evet / hayır | Evet: kill kriteri adayı (6.4) |

**Mod B notu.** Mevcut ürün F1-A'ya döndüğünde test kendi kategorisi için yeniden yapılır; Bölüm 3.1'de S0 "c" (yayında ama erişim yok) cevabıyla Mod A'ya giren ürün bu testte rakip olarak işlenir.

### 6.3 Paylaşılabilirlik / Day One / tool-first testi

**Ortak kurallar.** Dal başına üç sorulu test yapılır; her cevap kanıtla (alıntı, ekran görüntüsü, link) `F1/test-sonucu.md`'ye yazılır. Cevapların yeterliliği ayrı bağlam incelemesiyle (appb-gate-reviewer) değerlendirilir. 3/3 dışı sonuç K1A'de `FAIL` değil `CONCERNS` ya da `netleştir` gerekçesidir; karar insandadır.

**Dal C.** Sendability testi v1 §3.3'ten aynen:

1. Tek cümlede anlatılabiliyor mu? ("Pengu sadece bir penguen.")
2. Tek ekran görüntüsü ile paylaşılabiliyor mu? ("Skorun 30 puan düştü.")
3. Arkadaşına gönderirken utanıyor musun yoksa "bak bu çok biz" mi diyorsun?

3 sayfa onboarding ve 10 özellik gerekiyorsa fikir büyütülmez. Anti-overbuilding kuralı: 1 hook, 1 etkileşim, 1 paylaşım ekranı, 1 paywall, 1 TikTok formatı; fazlası overbuilding.

Kanıt notu: test v1 kaynak dokümanının sezgisel çerçevesidir (sentez). 2. ve 3. soru en az 5 hedef persona kişisinin tepkisiyle cevaplanır (yapı taslağındaki başlangıç örneklemi, sentez, kalibre edilecek).

**Dal B.** Day One testi (sentez; b2b §7 bulgularına dayanır):

1. Kategori sorgusunda bir AI asistanının bizi alıntılayabileceği sayfa planı var mı: karşılaştırma, alternatif, entegrasyon, fiyat ve güvenlik sayfaları?
2. Review sitelerinde (G2, Capterra) profil ve ilk 10 review'ı aktif toplama planı var mı?
3. Ekonomik alıcıya tek cümlede iş sonucu (para, saat ya da risk) söylenebiliyor mu?

Kural: Satış ekibi geç gelen sıcak talebe hazırlanır; outbound'dan önce Day One listesine girmek gelir (b2b §7, doğrulanmış 6sense ve G2 verisine dayanan sentez kural).

**Dal T.** Tool-first testi (sentez, orta güven; tool §10):

1. Ürün bir aksiyon ya da veri kaynağı mı?
2. Kullanıcı zaten başka bir yüzeyde (host) çalışıyor mu?
3. ICP geliştirici ya da bilgi çalışanı mı?

3/3 → önce remote MCP + CLI/API, sonra host başına ince eklenti (Claude plugin, ChatGPT plugin, VS Code/Open VSX, Raycast, Slack). 3/3 değilse yüzey kararı Bölüm 3.3'teki "ne zaman mobil app yapılmaz" testiyle yeniden yapılır ve gerekirse F0 yeniden koşar. "Web sarmalayıcı" mobil app yapılmaz; App Store 4.2 metni "reddedilir" değil "doesn't belong" der (düzeltildi; [App Store Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)).

**Mod B notu.** Yeniden girişte C'nin 2. ve 3. sorusu mevcut kullanıcılardan cevaplanır (paylaşım ekranı kullanım verisi, yorumlardaki paylaşım dili); B'de Day One testi mevcut müşterilerin satın alma yolculuğu görüşmeleriyle yapılır.

### 6.4 Fikir değerlendirme kapısı

**Ortak kurallar.**
- Kapı sonucu üç değerlidir: `geç` / `netleştir` / `durdur` (Spec Kit idea assessment go / needs-clarification / kill deseni, doğrulandı; [GitHub Spec Kit](https://github.com/github/spec-kit)). Kill kararı geçerli çıktıdır, başarısızlık sayılmaz.
- Ölçütler önceden yazılır: faz başında `.appbuilder/gates/K1A.md`'den türetilir, `criteria_source.sha256` yazılır; kill kriterleri `F1/firsat-degerlendirme.md`'nin ilk bölümüne, F1A.1 çıktısından önceki tarihle yazılır. Kapı paketi hash'i yeniden hesaplar; uyuşmazlıkta sonuç `netleştir`.
- Ölçüt değerlendirmesi `PASS / CONCERNS / NOT_ASSESSED / FAIL`; karar her zaman insanda (guided). Sentez ya da doğrulanmamış eşiğe dayanan ölçüt en fazla `CONCERNS` üretir, `FAIL` üretmez.
- Kapı paketi workflow ortasında onay beklemez: hazırlık alt workflow'u paketi yazar ve durur; onaydan sonraki iş ayrı yürütme alt workflow'udur (doğrulandı; [Claude Code workflows](https://code.claude.com/docs/en/workflows)).

K1A ölçütleri (ölçüm tanımları 6.6 kartında):

| Kimlik | Dal | Ölçüt | Değerlendirme | Kanıt etiketi |
|---|---|---|---|---|
| K1A.ortak.kill | Hepsi | Kill kriterleri faz başında yazılı ve tarihli | Deterministik | sentez (ops §3) |
| K1A.ortak.konsantrasyon | Hepsi | Konsantrasyon testi 4 sinyali kaynaklı ve tarihli (dal sinyalleri dahil) | Deterministik | v1 §3.4 |
| K1A.ortak.persona | Hepsi | Persona özgül, genelleme yok | Ayrı bağlam (appb-gate-reviewer) | RT 11 |
| K1A.ortak.plan | Hepsi (`standard`, `full`) | Dalına uygun doğrulama döngüsü planı yazılı (6.5) | Deterministik | sentez |
| K1A.C.his | C | His haritası beş sütunu dolu | Deterministik | v1 §3.1 |
| K1A.C.sendability | C | Sendability 3/3 | Ayrı bağlam (appb-gate-reviewer) | v1 §3.3, sentez |
| K1A.B.icp | B | Aynı acıyı söyleyen en az 5 ICP görüşmesi | Deterministik sayım + appb-gate-reviewer | sentez, kalibre edilecek (doğrulanmadı) |
| K1A.B.alici | B | Ekonomik alıcı ve engelleyici rol adlı | Deterministik | b2b §12 |
| K1A.B.dayone | B | Day One testi 3/3 | Ayrı bağlam (appb-gate-reviewer) | sentez (b2b §7) |
| K1A.T.host | T | Host ve birincil çağıran (insan/agent) host dokümanı linkiyle doğrulandı | Deterministik | tool §10 |
| K1A.T.toolfirst | T | Tool-first 3/3 ya da 3.3 yüzey testi sonucu yazılı | Ayrı bağlam (appb-gate-reviewer) | sentez (tool §10) |

Kill kriteri örnekleri (sentez; her app kendi listesini faz başında yazar):

| Dal | Örnek kill kriteri |
|---|---|
| C | Üst %10 gelir payı %80 üstü ve dar niş ya da yeni his bulunamadı; sendability 2. soruya 5 kişiden en fazla 1'i "paylaşırım" dedi |
| B | 5 görüşmede acı tekrar etmiyor ya da ekonomik alıcı adlandırılamıyor; kategori AI cevaplarında kilitli ve GEO planı kurulamıyor |
| T | Host'un yerleşik özelliği aynı işi yapıyor; birincil çağıran belirsiz |

Kapı sonrası: `geç` → F2 (Bölüm 8); B'de tasarım ortağı kulvarı açılır (`start_after: K1A`). `netleştir` → eksik ölçütün adımına dönülür. `durdur` → `state.status = stopped`, karar `F9/portfoy-karari-{date}.md`'ye yazılır; yayında ürün olmadığı için sunset protokolü (15.8) gerekmez.

**Dal C, Dal B, Dal T.** Dal farkı yukarıdaki ölçüt satırlarındadır; ek kural yok.

**Mod B notu.** Mod B'nin kapısı K1B'dir (Bölüm 7). Yeniden girişle F1-A'ya dönüldüğünde K1A ölçütleri aynı kalır, ancak Ek H bağımlılıkları geçerlidir: yeniden giriş fazının kapısı, bağımlı olduğu önceki ölçütler `PASS` olmadan değerlendirilmez.

### 6.5 8 haftalık doğrulama döngüsü

**Ortak kurallar.** Doğrulama döngüsü F1-A'da planlanır, işlemesi sonraki fazlara yayılır. Plan `F1/dogrulama-plani.md`'ye hafta, iş, faz ve kanıt metriği sütunlarıyla yazılır. Döngünün yan etkili işleri (yayın, gönderim, harcama, hesap açma) planda yer alır ama yalnız ilgili fazın yürütme alt workflow'unda ve G kapısından sonra yapılır.

**Dal C.** v1 §3.6'dan aynen:

Eskiden bir hissin para edip etmediğini anlamak ekip + 1 yıl gerektiriyordu; 2026'da AI destekli geliştirme ile 8 haftada çıkarıp Cuma gününe kadar cevap alınır. Döngü: Hafta 1-2 his ve mekanik seçimi (3.1 ve 3.4), Hafta 3-6 tek etkileşimli MVP + hard paywall, Hafta 7-8 TikTok tek format ile 1.000 indirme ve ilk RPD. RPD, hedef CPI'nin üstündeyse devam, değilse hissi değiştir, mekaniği değil.

(Alıntıdaki "3.1 ve 3.4" v1 numaralarıdır; v2'de 6.1 ve 6.2.) Faz eşlemesi:

| Hafta | İş | v2 fazı | Kanıt |
|---|---|---|---|
| 1-2 | His ve mekanik seçimi | F1-A, F2 | K1A, K2 |
| 3-6 | Tek etkileşimli MVP + hard paywall | F4, F5 | K4, K5 (aktivasyon event'i uçtan uca) |
| 7-8 | Tek TikTok formatı, 1.000 indirme, ilk RPD | F6, F7 | K7 (1.000 indirme + RPD ölçüldü) |
| Karar | RPD > hedef CPI → devam; değilse hissi değiştir | F7 → F1-A dönüşü | K7 paketi |

**Dal B.** "10 tasarım ortağı" döngüsü (sentez, kalibre edilecek; b2b Etki 12). Kulvar `start_after: K1A`: K1A `geç` sonrası açılır ve F2-F5 ile paralel yürür.

| Hafta | İş | Çıktı | Not |
|---|---|---|---|
| 1-2 | ICP ve acı görüşmeleri (K1A.B.icp) | `F1/gorusmeler/` | F1-A içinde |
| 3-4 | 10 tasarım ortağı aday listesi ve davet taslakları | `F1/tasarim-ortaklari.md` | Gönderimi insan yapar (onay paketi) |
| 5-8 | İlk çıktıyı ≤ 5 dakikada veren prototiple ortak kullanım | Aktivasyon notları | Aktivasyon tanımı 10.5; TTV hedefi K4 |
| Sonra | İlk ödeyenler; marketplace eşikleri | K7 | Slack Marketplace başvurusu en az 10 aktif workspace kurulumu ister (doğrulandı; [Slack changelog](https://docs.slack.dev/changelog/2026/09/01/slack-marketplace-install-requirement)); HubSpot en az 3 aktif, bağımsız production kurulumu ister (doğrulandı; [HubSpot](https://developers.hubspot.com/docs/apps/developer-platform/list-apps/listing-your-app/app-marketplace-listing-requirements)) |

**Dal T.** "İlk host listesi + ilk 50 aktif bağlantı" döngüsü (sentez, kalibre edilecek; 50 eşiği doğrulanmadı ve kapı ölçütü değildir).

| Hafta | İş | Çıktı | Not |
|---|---|---|---|
| 0 | Hesap doğrulamaları: OpenAI organizasyon doğrulaması, Claude geliştirici portalı, Chrome geliştirici kaydı, Open VSX yayıncı doğrulaması | `F1/hesap-kontrol-listesi.md` | Agent kontrol listesini hazırlar, hesap açma ve doğrulamayı insan yapar; ücret varsa `legal_registration`. ChatGPT'ye yalnız doğrulanmış birey ya da organizasyon gönderebilir (doğrulandı; [OpenAI submission guidelines](https://developers.openai.com/apps-sdk/app-submission-guidelines)) |
| 1-2 | Host listesi ve öncelik (6.1 tablosu) | `F1/problem.md` | F1-A içinde |
| 3-6 | Remote MCP (2026-07-28 spec, stateless) + test hesabı + tool annotation (`title`, `readOnlyHint`/`destructiveHint`) | F5 | Doğrulandı; [MCP blog](https://blog.modelcontextprotocol.io/tags/protocol/), [Claude submission](https://claude.com/docs/connectors/building/submission) |
| F5 başı | Dizin başvuruları | F5 yürütme, G1 | `start_after: F5 başı`; Claude dizininde varsayılan listeleme Community |
| Sonra | İlk aktif bağlantılar, tool hata oranı, Verified inceleme sinyali | K7, F9 | Plugin kurulum, çalıştırma ve hata oranı Usage sekmesinde (doğrulanmadı: araştırma güveni yüksek, doğrulama turunda ayrıca kontrol edilmedi; [Submit a plugin](https://claude.com/docs/plugins/submit)) |

**Mod B notu.** Mod B'de 8 haftalık doğrulama yerine Bölüm 19.4'teki 8 haftalık kurtarma planı uygulanır; yeniden girişle F1-A'ya dönülürse döngü yalnız seçilen boyut için kısaltılmış haliyle (hafta 1-2) koşar.

### 6.6 Operasyon kartı

<!-- appbuilder:katalog-alintisi faz=F1-A kaynak=.appbuilder/workflow-catalog.json sha256=0b5335bf9bfa -->

Bu kart `.appbuilder/workflow-catalog.yaml` kataloğundan üretilmiş alıntıdır; bağlayıcı metin katalog ve kapı dosyasıdır. Adım listesi çalışma anında `python3 "{plugin_root}/scripts/catalog.py" steps --faz F1-A --json` ile alınır.

| Alan | Değer |
|---|---|
| Faz | F1-A, Keşif ve doğrulama |
| Olgunluk | `dogrulanmis` |
| Director | `appb-product-director` |
| Mod | A |
| Amaç | Fikri kapı öncesi sınamak: problem ve his / iş acısı / host ve çağıran, konsantrasyon, sendability / Day One / tool-first; önceden yazılmış kill kriterleriyle K1A kararı |
| Ön koşul | {"kapi": "K0", "mod": "A", "sonuc": "gec"} |
| Kapı | [K1A](../../project-template/.appbuilder/gates/K1A.md) |

| Alt workflow | Tür | Giriş kapısı | Adım | İş | Slot | Çıktı |
|---|---|---|---|---|---|---|
| F1A-hazirlik | hazirlik | K0 | F1A.0 | Ölçüt türetme (gates/K1A.md → criteria[] + sha256) ve kill kriterlerini faz başında yazma | `gate_package` | F1/firsat-degerlendirme.md |
| F1A-hazirlik | hazirlik | K0 | F1A.1 | Problem ve his (C) / JTBD, acı ve alıcı rolleri (B) / host, iş akışı ve çağıran (T) | `intake_brief` | F1/problem.md |
| F1A-hazirlik | hazirlik | K0 | F1A.2 | Konsantrasyon testi (v1 §3.4) ve dal sinyalleri; rakip matrisi | `competitive_research` | F1/rakip-matrisi.md |
| F1A-hazirlik | hazirlik | K0 | F1A.3 | Sendability (C) / Day One (B) / tool-first (T) testi | `stress_test` | F1/test-sonucu.md |
| F1A-hazirlik | hazirlik | K0 | F1A.4 | Dalına uygun doğrulama döngüsü planı (6.5) ve faz eşlemesi | `product_discovery` | F1/dogrulama-plani.md |
| F1A-kapi | kapi |  | F1A.5 | Fırsat değerlendirme özeti ve K1A kapı paketi; hash eşleşmesi; anlamsal ölçütlerin ayrı bağlam incelemesi | `gate_package` | gates/K1A-{date}.md |
| F1A-kulvar-B | yurutme | K1A | F1A.6 | Yürütme (B): 10 tasarım ortağı aday listesi ve davet taslakları; onay paketi; gönderimi insan yapar | `b2b_outbound` | F1/tasarim-ortaklari.md |
| F1A-hesap-T | yurutme | K1A | F1A.7 | Yürütme (T): Hafta 0 hesap doğrulama kontrol listesi; hesap açma ve doğrulamayı insan yapar | `agent_distribution` | F1/hesap-dogrulama.md |
| F1A-kapanis | yurutme | K1A | F1A.8 | Kapanış: gates.K1A kararını state.json'a yaz (yalnız onaylı), progress.md, sonraki faz (geç → F2, durdur → F9 portföy kaydı) | `state_update` |  |

<!-- /appbuilder:katalog-alintisi -->
