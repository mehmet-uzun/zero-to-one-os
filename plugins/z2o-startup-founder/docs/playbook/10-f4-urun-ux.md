## 10. F4 Ürün, UX ve tasarım

Kullanıcı düşünmemeli: tanıdık navigasyon, kısa onboarding, ilk oturumda değer, ölçülebilir aktivasyon ve geri getiren bir mekanik. F4 bu ilkeyi üç dala ayrı ayrı uygular ve sonunda K4 SPEC kapısıyla F5'e (Bölüm 11) yazılı, test edilebilir bir spec teslim eder. F4 kod yazmaz; prototip, spec, token dosyası ve test matrisi üretir.

v1 §6 girişindeki "ilk seansı bitirenin Day 7 retention'ı bitirmeyenin 3-5 katı" iddiası kaynak doküman iddiasıdır, bağımsız doğrulanmadı (doğrulanmadı); yön bilgisi olarak kalır, hedef ya da kapı ölçütü yapılmaz.

| Alan | Değer |
|---|---|
| Ön koşul | K3 `geç` (Bölüm 9); Mod B'de K1B sonrası yeniden giriş fazı F4 seçildiyse (7.8) ve F2 30 dakikalık hızlı konum kontrolü yapıldıysa |
| Okunan girdiler | `F2/deger-onerisi.md`, `F2/gtm.md`, `F2/anayasa.md` (8.3), `F2/monetizasyon-hipotezi.md`, `F3/marka-platformu.md`, ses kartı; Mod B'de `F1/teshis-puan-karti.md`, `F1/yorum-temalari.md` |
| Kapı | K4 SPEC (10.12'deki ölçütler; tam tanım Ek C) |
| İnsan kapısı | K4 onayı; ürün içi içerik CMS'te canlıya alınacaksa G1 (10.11) |
| Bütçe | `tooling`: ücretli görsel, video, ses ve tasarım aracı üretimi (`budget.py` önce) |
| Dal başına sıra | C, B, T üçü de K3'ten sonra başlar; T'de tool adları (10.2) F3 isim kapısıyla birlikte düşünülür, çünkü dizin slug'ı kalıcıdır (9.2) |

### 10.1 PRD ve kabul ölçütü

**Ortak kurallar**

- PRD üç ayrı belgeye bölünür: gereksinimler (ne ve kabul ölçütü), tasarım (akış, ekran, durum, veri), görevler (F5'e giden iş listesi). Bu ayrım Kiro'nun `requirements.md` / `design.md` / `tasks.md` üçlüsünden alınmıştır; Kiro ayrıntıları birincil kaynaktan (kiro.dev) teyit edilmedi, yalnız ikincil kaynak okundu ([SD Times](https://sdtimes.com/ai/amazon-launches-spec-driven-ai-ide-kiro/)) (doğrulanmadı). Ayrımın kendisi bir yazım disiplinidir, karar kuralı değildir.
- Her kabul ölçütü EARS kalıbıyla yazılır:

| Kalıp | Biçim | Örnek |
|---|---|---|
| Her zaman | Sistem `<yanıt>` yapmalı | Sistem onboarding'i en fazla 3 adımda tamamlatmalı |
| Olay | `<tetik>` olduğunda sistem `<yanıt>` yapmalı | Kullanıcı 3. adımı bitirdiğinde sistem aha ekranını göstermeli |
| Durum | `<durum>` sürdükçe sistem `<yanıt>` yapmalı | Reduce Transparency açıkken sistem cam efektlerini opak zeminle çizmeli |
| İstenmeyen | `<koşul>` olursa sistem `<yanıt>` yapmalı | OAuth başarısız olursa sistem hata nedenini ve yeniden dene düğmesini göstermeli |
| Seçenek | `<özellik>` varsa sistem `<yanıt>` yapmalı | Ekip planı varsa sistem davet ekranını ilk oturumda göstermeli |

- PRD ürün anayasasını (8.3) okur: yasak iddialar, gizlilik ve fiyat ilkeleri PRD metnine ve ekran kopyasına girmez. Spec Kit'teki "constitution'a karşı plan kontrolü" deseni buradan gelir ([GitHub Spec Kit](https://github.com/github/spec-kit), doğrulandı).
- Kapsam kuralı: PRD yalnız aktivasyona kadar olan yolu (10.3-10.5) ve tek core action'ı eksiksiz tanımlar; geri kalan özellikler "sonraki" listesine gider. v1 §5.2 Hafta 3-4 "tek etkileşim" ilkesinin genellenmiş halidir (sentez).
- Kabul ölçütleri F5'te `features.json` girdilerine dönüşür (11.6); PRD'de olmayan ölçüt F5'te eklenmez, PRD'ye geri dönülür.

**Dal C.** PRD'de ayrıca: paywall yeri (Bölüm 16), aha ekranı metni ve görseli (10.4), activation milestone event adı (10.5), silinen yazma adımı (10.6), retention mekaniği (10.9). Bunlar v1 §14.3 alanlarıdır; boş alan = K4 geçilmedi (Bölüm 20 ilkesi).

**Dal B.** PRD'de ayrıca: roller ve izin matrisi (kullanıcı, admin, faturalayan), workspace modeli, entegrasyon listesi ve kurulum sırası, aktivasyon ve PQL tanımı (10.5), denetim kaydı ihtiyacı (sentez; güvenlik ayrıntısı Bölüm 18).

**Dal T.** PRD'de ayrıca: tool listesi (ad, tek cümle amaç, girdi şeması, `readOnlyHint` / `destructiveHint` beyanı), hata semantiği (hangi durumda hangi mesaj, yeniden denenebilir mi), kimlik doğrulama gereksinimi, birincil çağıran (insan mı agent mı, 6.1). Dizin şartları 10.2 ve 12.3'te.

**Mod B notu.** Sıfırdan PRD yazılmaz. Önce mevcut davranış koddan çıkarılır (`slot:requirements_spec`), sonra yalnız teşhiste ≤ 1 puan alan boyutun (7.2) hedefli iyileştirme spec'i EARS ile yazılır; her spec bir teşhis bulgusuna ve yorum temasına (`F1/yorum-temalari.md`) bağlanır.

### 10.2 Navigasyon

**Ortak kurallar.** Tanıdık kalıp icat edilen kalıbı yener (Jakob yasası); core action en kolay erişilen yerdedir; ayarlar birincil navigasyonda değildir.

**Dal C** (v1 §6.1, aynen)

**v1 §6.1 Navigasyon: Jakob yasası**

| Kural | Uygulama | Hata |
| --- | --- | --- |
| En fazla 5 tab | Home, Keşfet, + (Create), İlerleme, Profil | 6-7 buton; ayarlar alt tab'da |
| Home en solda, Profil en sağda | Kas hafızası | Düzen değişikliği (Snapchat 2018: 1,2 milyon imzalı dilekçe) |
| Ortadaki buton core action | Kamera, +, "Başla" | Ortada ayarlar |
| Sola kaydır = geri, aşağı çek = yenile | Refleksleri bozma | Özel jest icat etmek |
| Ayarlar sağ üstte veya Profil içinde |  | Ayarlar tab'ı |

**Dal B** (sentez, kalibre edilecek)

| Kural | Uygulama | Hata |
|---|---|---|
| Uygulama kabuğu sabit | Sol kenar çubuğu (birincil bölümler) + üst çubuk (workspace seçici, arama, kullanıcı menüsü) | Her sayfada farklı navigasyon |
| Rol bazlı görünürlük | Kullanıcı yetkisi olmayan bölümü görmez; admin bölümü ayrı | Tıklayınca "yetkiniz yok" ekranı |
| Core action her ekrandan bir tık | "Yeni ..." düğmesi kabukta | Core action'ı ayarlar altında saklamak |
| Boş durum yol gösterir | Boş liste = ilk çıktıyı üretme düğmesi + örnek veri | Boş tablo |
| Mobil ikincil istemci | Mobilde yalnız saha ve bildirim akışları (S6) | Web kabuğunun küçültülmüş kopyası |

**Dal T.** T'de navigasyon menü değil, tool adlandırmasıdır; host modeli tool'u adından ve açıklamasından seçer.

| Kural | Kaynak |
|---|---|
| Her tool `title` ve uygun `readOnlyHint` ya da `destructiveHint` taşır | [Claude docs: submission](https://claude.com/docs/connectors/building/submission) (doğrulandı) |
| Claude dizini: ad 100, tek satır 200, açıklama 2.000 karakter, 1-5 kategori; slug yayından sonra değişmez | [Claude docs: submission](https://claude.com/docs/connectors/building/submission) (doğrulandı) |
| ChatGPT: ada "MCP" ya da "Plugin" eklenmez; metadata ile modeli yönlendirmeye çalışan açıklama yasak; dizinde örnek prompt gösterilir | [OpenAI submission guidelines](https://developers.openai.com/apps-sdk/app-submission-guidelines) |
| Tool adı fiil + nesne, tek iş; açıklama ne zaman çağrılacağını ve ne zaman çağrılmayacağını söyler; aynı işi yapan iki tool yok | sentez |
| "Prompt-SEO": tool açıklaması ve örnek prompt seti aynı kullanıcı niyet listesinden yazılır; dizin listeleme metni (12.3) bu listeden türer | tool §2 (sentez) |

**Mod B notu.** Mevcut navigasyon değiştirilecekse 10.10 kuralları geçerlidir: kas hafızasını bozan değişiklik opt-in beta ile başlar. T'de mevcut tool adı değiştirmek, ona bağlı kullanıcı prompt'larını kırar; eski ad bir sürüm boyunca takma ad olarak kalır (sentez).

### 10.3 Onboarding ve kelime psikolojisi

**Ortak kurallar.** Onboarding'in tek işi kullanıcıyı aktivasyon olayına (10.5) en kısa yoldan getirmektir; sorulan her soru deneyimi kişiselleştirir ya da sorulmaz. Metinler kaygı değil fayda dilindedir ve ürün anayasasındaki (8.3) ses kurallarına uyar.

**Dal C** (v1 §6.2-6.3, aynen)

**v1 §6.2 Onboarding: 15 kural, 3 adım**

| Kural | Açıklama |
| --- | --- |
| Amaçlı sor | Her sorunun deneyimi kişiselleştirdiği belli olsun ("Hangi dili öğrenmek istiyorsun?") |
| Tap > type | Klavye açtırma %18-25 terk (Baymard); seçtir, slider kullan |
| Alakasız adımı atla | Conditional flow dönüşümü \~%30 artırır (Typeform) |
| Opsiyonel kurulumu atlanabilir yap | Profil fotoğrafı, bildirim izni: "Daha sonra" |
| Cevapları hemen kullan | "Evde başlangıç programın hazır"; Spotify Drake seçince 5 saniye sonra Drake |
| 3 adım, progress bar | 1/3 Hedefin → 2/3 Seviyen → 3/3 Planın hazır |
| 1 ekranda 1 soru | 5 soruyu yığma |
| Görsel seçtir | Yazı yerine görsel kart |
| Sosyal kanıt ekle | "10.000 kişi bunu seçti" |
| Geri dönebilsin | Hata izni |
| İlk adım en kolay |  |
| Son adımda kutlama | Confetti, ses |
| Kayıt ekranını geciktir | Önce değer, sonra e-posta |
| Kişiselleştirilmiş başlık | Onboarding cevaplarından: "Evde başlangıç kilo verme planın hazır" |
| Akıcı geçiş | 0,3 saniyelik micro-animation; donma = terk |

v2 notu: Baymard (%18-25) ve Typeform (\~%30) rakamları v1'de kaynak linki olmadan geçer ve bağımsız doğrulama turunda yoktu (doğrulanmadı); kuralların yönü korunur, rakamlar hedef ya da kapı ölçütü yapılmaz. "Sosyal kanıt" satırındaki sayı yalnız gerçek veriyle yazılır; uydurma sayı ürün anayasası (8.3) ihlalidir.

**v1 §6.3 Kelime psikolojisi: kaygı yerine fayda**

Duolingo Japonya deneyi: "Take a placement test" yerine "Check your English level" ile seviye testi tamamlama 2 katına çıktı (kaynak doküman, @agenticmatt reel; birincil Duolingo kaynağı bulunamadı, doğrulanmalı) (doğrulanmadı).

| Kaygı yaratan | Fayda odaklı | Neden |
| --- | --- | --- |
| Seviye testi yap | Seviyeni kontrol et | Test = fail riski, kontrol = merak |
| Anketi doldur | Planını oluştur | Anket = iş, plan = sonuç |
| Kişisel bilgileri gir | Sana özel yapalım | Bilgi verme = risk |
| Abonelik başlat | 7 gün ücretsiz dene | Abonelik = para kaybı |
| İzin ver | Daha iyi sonuç al | İzin = kontrol kaybı |
| Profil oluştur | İlerlemeni kaydet | Profil = iş |
| Derse başla | Bugün de kendini seçen biri ol | Görev değil kimlik |

Kural: Atlanan onboarding adımının buton metnini değiştir; soruyu değil faydayı göster.

**Dal B** (sentez, kalibre edilecek)

| Adım | Kural |
|---|---|
| Kayıt | İş e-postası ya da SSO; kart istenmez (giriş modeli Bölüm 16) |
| İlk soru | Rol ve hedef; cevap boş durumu ve örnek veriyi seçer |
| İlk çıktı | Örnek veriyle ya da tek dosya içe aktarmayla ilk çıktı (10.4); entegrasyon kurulumu ilk çıktıdan sonra |
| Entegrasyon kurulumu | En çok kullanılan 1-2 entegrasyon önce; her biri "neden bağlıyorum" faydasıyla |
| Ekip daveti | İlk çıktıdan sonra, çıktıyı paylaşma bağlamında ("bunu ekibinle paylaş"); davet PQL sinyalidir (10.5) |
| Kelime | v1 §6.3 ilkesi B'ye taşınır: "Entegrasyon kur" yerine "Verini getir", "Kullanıcı ekle" yerine "Ekibinle paylaş" |

**Dal T.** T'de onboarding, bağlantı akışı ve ilk tool çağrısıdır.

| Adım | Kural | Kaynak |
|---|---|---|
| Bağlantı | Kimlik doğrulamalı serviste OAuth 2.0; kamu verisi sunan sunucuda auth zorunlu değil | [Claude docs: submission](https://claude.com/docs/connectors/building/submission) (doğrulandı) |
| İnceleme hesabı | Claude için dolu test hesabı; ChatGPT için örnek verili demo hesabı, yeni kayıt ya da erişilemez 2FA isteyen hesap reddedilir | [Claude docs](https://claude.com/docs/connectors/building/submission), [OpenAI guidelines](https://developers.openai.com/apps-sdk/app-submission-guidelines) (doğrulandı) |
| İlk çağrı | Bağlantıdan sonra kullanıcıya kopyalanabilir 3 örnek prompt; ilki salt-okuma (`readOnlyHint`) tool'u çağırır | sentez |
| Hata metni | OAuth ya da kota hatası insan diliyle, ne yapılacağıyla ve doküman linkiyle döner | sentez |
| Ödeme | ChatGPT içinde plan gösterilmez, abonelik başlatılmaz, upgrade tanıtılmaz; yalnız bilgi amaçlı plan sayfası linki | [OpenAI guidelines](https://developers.openai.com/apps-sdk/app-submission-guidelines) (doğrulandı) |

**Mod B notu.** Onboarding iyileştirmesi teşhisteki "Onboarding / aktivasyon" boyutundan (7.2) ve yorum taksonomisinin "onboarding" etiketinden başlar. Her değişiklik tek değişkenli deney olarak F9 deney backlog'una (15.4) yazılır; aynı anda iki onboarding değişikliği yayına alınmaz.

### 10.4 Aha ve time-to-value

**Ortak kurallar.** Aha ekranı, kullanıcının ürünün kendisi için işe yaradığını gördüğü ilk andır; aynı ekran onboarding sonunda ve pazarlama kreatifinin son karesinde kullanılır. Hedef süre dala göre değişir ve K4'te prototip testiyle ölçülür.

| Dal | Hedef | Kaynak ve kanıt durumu |
|---|---|---|
| C | 60 saniyede aha; 5 kişilik prototip testinde 60 saniyede "işe yarıyor" | v1 §5.2 Hafta 2 kabul ölçütü |
| B | İlk çıktı ≤ 5 dakika (üst çeyrek); ekip değeri 1-7 gün | [Userpilot](https://userpilot.com/saas-product-metrics/) (vendor verisi, orta güven); ortalama TTV yaklaşık 1,5 gün aynı kaynakta |
| T | İlk konuşmada ilk başarılı tool çağrısı | b2b §12 (sentez) |

**Dal C** (v1 §6.4, aynen)

**v1 §6.4 Aha ekranı ve time-to-value 60 saniye**

Aha ekranı, kullanıcının 2 saniyede "aa bu benim için" dediği ekrandır; hem onboarding'in sonunda hem her TikTok videosunun son slaytında aynı ekran kullanılır.

| Kategori | Aha ekranı |
| --- | --- |
| Fitness | "Senin için evde 15 dakikalık program hazır" |
| Meditasyon / uyku | "Stres seviyen %30 düştü" veya nefes balonu büyüdü |
| Finans | "Ayda 847 TL boşa gidiyor" |
| Beslenme | Fotoğraf → 2 saniyede kalori (Cal AI) |
| Golf | "9 iron ile 122 yarda, bunker'dan kaçın" (Scratch AI) |
| Companion / pet | Karakter adını söylüyor ve ilk görevi veriyor |

2026 best practice: 60 saniyede değer, 1 habit loop kapanır; AI-native asistanlı onboarding (sohbetle hedef al, planı otomatik kur) ile 3,2x activation artışı iddiası (kaynak doküman, üçüncü taraf, doğrulanmadı).

v2 notu: Sağlık ve iyi oluş kategorisinde aha metni ürün anayasasının (8.3) sağlık, kesinlik ve garanti iması yasağından geçer; "Stres seviyen %30 düştü" türü ölçüm iddiası yalnız ürün bunu gerçekten ölçüyorsa yazılır.

**Dal B.** İlk çıktı örnek veriyle de gelebilir; boş hesapta kullanıcıya veri girdirmek TTV'yi uzatır (10.6). Self-serve ürünlerde TTV hedefi "1 günün altı" sınırıyla çelişmez; aud §5'teki self-serve medyan 22 dakika ve B2B genel medyan 9 gün verisi tek kaynaklı ve vendor verisidir ([GrowthSpree](https://www.growthspreeofficial.com/blogs/b2b-saas-time-to-first-value-ttfv-benchmarks-2026-by-product-category-onboarding-impact-conversion)) (doğrulanmadı); hedef değil, yön bilgisidir.

**Dal T.** İlk başarılı çağrı, bağlantıdan sonraki ilk konuşmada, kullanıcı ek parametre yazmadan gerçekleşmelidir. Ölçüm `connection_added` → ilk `tool_call` (başarılı) aralığıdır (11.8).

**Mod B notu.** Mevcut ürünün TTV'si event verisinden (`F1/raw/` export'u, manuel mod) ölçülür; ölçülemiyorsa bu bir bulgudur ve teşhiste "Veri altyapısı" boyutuna yazılır (7.2), F4'te varsayımla hedef konmaz.

### 10.5 Aktivasyon milestone ve PQL

**Ortak kurallar.** Aktivasyon tek bir event'tir, adı F4'te konur ve F5 event şemasına (11.8) birebir geçer. Hedef oranlar yönlendiricidir; K5'te ölçülen şey event'in uçtan uca görünmesidir, oran değil (RT 10).

**Dal C** (v1 §6.5, aynen)

**v1 §6.5 Activation milestone**

90 gün kalan kullanıcıların %80+'ının Day 1'de yaptığı tek aksiyonu bul ve onboarding'i ona göre tasarla.

| Kategori | Milestone örneği |
| --- | --- |
| Meditasyon | İlk 3 nefes egzersizini bitirme |
| Yemek | İlk 1 tarifi kaydetme |
| Fitness | İlk 15 dakikalık seansı bitirme |
| Pet / companion | Karaktere isim verme + ilk besleme |
| Short drama | 10 ücretsiz bölümü bitirme |

Ölçüm: first\_meaningful\_action event'i; hedef %70+. Altındaysa paid durur, Bölüm 6'ya dönülür.

v2 notu: "Bölüm 6" v1 numarasıdır; v2'de karşılığı bu bölümdür (Bölüm 10). Yeni üründe "90 gün kalan kullanıcı" verisi yoktur; F4'te milestone hipotez olarak seçilir, F9'da ilk 4 haftanın kohort verisiyle doğrulanır. %70 hedefi K5'te yalnız TestFlight kohortu ≥ 20 kişiyse ölçülür ve kapı ölçütü değildir (RT 10, 0.4).

**Dal B**

| Konu | Kural | Kaynak ve kanıt durumu |
|---|---|---|
| Aktivasyon tanımı | İlk çıktı + ikinci oturumda tekrar kullanım (ürüne göre yazılır) | sentez |
| Aktivasyon hedefi | 90 günde %35+; AI aracında %50+ | [Userpilot](https://userpilot.com/saas-product-metrics/) (62 B2B SaaS, vendor verisi, orta güven) |
| Kıyas | B2B/SaaS aktivasyon ortalaması %36, medyanı %30; tüm ürünlerde ortalama %34, medyan %25 | [Lenny](https://www.lennysnewsletter.com/p/what-is-a-good-activation-rate) (düzeltildi) |
| PQL tanımı (ilk sürüm) | Aktivasyon olayı + ekip daveti + fiyat sayfası ziyareti | b2b §4 karar kuralı; arkadaki PQL dönüşüm rakamları 2022 verisi ([ProductLed](https://productled.com/blog/product-led-growth-benchmarks)) (doğrulanmadı) |
| Event'ler | `activated`, `pql`, `workspace_invite` ilk commit'te (11.8) | b2b §4 |
| PQL'in kullanımı | `motion` plg+sales ya da sales-led ise PQL satış hattına gider (14.5); self-serve'de yalnız lifecycle tetiğidir (14.4) | Bölüm 3 S5 |

**Dal T**

| Konu | Kural | Kaynak |
|---|---|---|
| Aktif bağlantı | Son 7 günde en az 1 başarılı `tool_call` yapan bağlantı (sentez, kalibre edilecek) | sentez |
| Event'ler | `connection_added`, `tool_call`, `tool_error` (11.8) | tool Etki 7 |
| Ölçüm kaynağı | Claude plugin Usage sekmesi (kurulum, sürüm, çalıştırma, hata oranı) ve connector sağlık metrikleri; kendi tarafında LLM iz aracı (ör. Langfuse) | [Submit a plugin](https://claude.com/docs/plugins/submit) |
| İlk 30 gün | Tool hata oranı ve kullanım izlenir; Verified incelemeye yükselme kullanım ve kaliteye bağlıdır | [Claude docs: verification](https://claude.com/docs/connectors/verification) (düzeltildi: otomatik olan Verified etiketi değil, Verified incelemeye yükseltmedir) |

**Mod B notu.** Mevcut aktivasyon tanımı değiştirilirse eski ve yeni tanım F9 tablosunda en az 4 hafta yan yana raporlanır; tanım değişikliği trend kırılmasıdır, iyileşme sayılmaz.

### 10.6 Yazmayı sil

**Ortak kurallar.** Her dalda aynı soru: kullanıcıyı yavaşlatan ya da aptal gibi hissettiren adım hangisi? O adım kaldırılır ya da makine tarafından yapılır. F4 çıktısında en az bir "silinen sürtünme adımı" yazılı olur (v1 §14.3).

**Dal C** (v1 §6.6, aynen)

**v1 §6.6 Yazmayı sil**

Cal AI dersi: kalori takibini icat etmediler, yazmayı sildiler. Her app için sor: kullanıcıyı aptal gibi hissettiren adım hangisi? Fotoğraf, ses kaydı, tek dokunuş ile değiştir; on-device model bunu ücretsiz yapar (Bölüm 4.2).

v2 notu: v1 Bölüm 4.2'nin v2 karşılığı 11.2'dir (On-device AI).

**Dal B** (sentez). Elle veri girişi yerine içe aktarma (CSV, entegrasyon), boş form yerine önceden doldurulmuş şablon, onay zinciri yerine varsayılan kural. Silinen adım genellikle "ilk çıktıdan önceki veri girişi"dir.

**Dal T** (sentez). Kullanıcıdan parametre istemek yerine bağlamdan çıkarım ve makul varsayılan; tool çağrısı başına onay yerine `readOnlyHint` taşıyan tool'ları onaysız çağrılabilir tutmak (host izin modeline bağlı). Silinen adım genellikle "kimlik, hesap ya da kaynak seçimi"dir.

**Mod B notu.** Yorum madenciliğinde "eksik özellik" ve "onboarding" etiketli yorumlar (aud §4) silinecek adımın aday listesidir.

### 10.7 Tasarım sistemi ve tasarım→kod hattı

**Ortak kurallar**

| Kural | Kaynak ve kanıt durumu |
|---|---|
| Token'lar tek kaynakta: DTCG 2025.10 JSON (`F4/tokens.json`); Figma variables ve kod (Swift, Compose, CSS) bu dosyadan üretilir. DTCG 2025.10 ilk stabil sürümdür (28 Ekim 2025); W3C standardı değil, Final Community Group Report'tur; tema, multi-brand, Display P3 ve OKLCH destekler | [W3C DTCG duyuru](https://www.w3.org/community/design-tokens/2025/10/28/design-tokens-specification-reaches-first-stable-version/), [Spec 2025.10](https://www.designtokens.org/tr/2025.10/) (doğrulandı) |
| Tasarım→kod varsayılanı Figma remote MCP + Code Connect; desktop sunucu yalnız kurumsal ihtiyaçta. Code Connect eşlemesi olmayan component'ten üretilen kod taslaktır, merge edilmez | [Figma MCP docs](https://developers.figma.com/docs/figma-mcp-server/) (doğrulandı) |
| Figma MCP'nin plan ve koltuk şartı resmi sayfada açık değil; kurulumdan önce kontrol edilir | [Toolradar](https://toolradar.com/blog/figma-mcp-server) (doğrulanmadı) |
| Figma Make ve Google Stitch yalnız keşif ve varyant üretimi içindir; çıktıları doğrudan ship edilmez, production değişikliği PR ve test kapısından geçer (11.6) | [Figma blog](https://www.figma.com/blog/figma-make-now-on-your-local-code/) (orta güven); Stitch değerlendirmesi düşük güven ([Edana](https://edana.ch/en/2026/03/29/google-stitch-ai-driven-ui-design-revolution-or-just-a-prototype-accelerator-full-analysis-and-real-world-applications/)) (doğrulanmadı) |
| Tasarım sistemi minimumu: renk, tipografi, boşluk, radius, motion token'ları; 12-15 temel component; açık ve koyu tema; Reduce Transparency ve Increase Contrast durumları | dsg Etki 1 (sentez) |
| Marka token'ları F3'ten (9.3-9.4) gelir; F4 yeni renk ya da font eklemez, eksikse F3'e not düşer | sentez |
| Ücretli tasarım üretimi (ör. Gemini görsel) yalnız yürütme alt workflow'unda, `budget.py` kontrolünden sonra | Karar 5, 12 |

**Dal C.** iOS'ta Liquid Glass tasarım dili ve kullanıcı erişilebilirlik ayarları (Reduce Transparency, Increase Contrast, Reduce Motion, 26.1'de Tinted) şeffaflığı değiştirir; kendi cam ve blur bileşenleri bu ayarlara uyar ([heise](https://heise.de/-10445465), orta güven). Android'de Material 3 stabil sürüm varsayılandır; Expressive API'lerinin çoğu alpha'dadır ve production kullanımı alpha riski olarak işaretlenir ([Compose M3 release notes](https://developer.android.com/jetpack/androidx/releases/compose-material3); stabil sürüm duyurusu bulunamadı, doğrulanmadı).

**Dal B.** Web için token → CSS değişkenleri; component kütüphanesi bir kez seçilir (shadcn/Tailwind ya da eşdeğeri) ve token'lara bağlanır. Yoğun veri ekranları (tablo, filtre, form) için ayrı yoğunluk ölçeği tanımlanır (sentez).

**Dal T.** Görsel arayüz yoksa tasarım sistemi doküman sitesi, MCP App UI'ı (varsa) ve listeleme görselleri içindir. MCP üzerinden tasarım verisi alan agent'lar için repo'da `DESIGN.md` ya da token dosyası tutulur (dsg Etki 9, sentez). MCP App UI'ı host'lar arasında farklı davranır; host farkları test matrisine girer ([SEP-1865](https://modelcontextprotocol.io/seps/1865-mcp-apps-interactive-user-interfaces-for-mcp), doğrulandı).

**Mod B notu.** Mevcut ürünün renk, font ve boşluk değerleri koddan çıkarılıp DTCG dosyasına dökülür; yeni tasarım sistemi bu envanterin üstüne kurulur. Görsel dil değişikliği 10.10 kurallarına bağlıdır (opt-in, kademeli).

### 10.8 Erişilebilirlik kapısı

**Ortak kurallar**

| Kural | Kaynak ve kanıt durumu |
|---|---|
| Hedef WCAG 2.2 AA. EN 301 549 V4.1.1 (ETSI, 2 Eylül 2026) web, doküman ve yazılım bazını WCAG 2.2 AA'ya taşıyor; OJEU atfı için beklenen tarih 16 Aralık 2026, o tarihe kadar yasal referans V3.2.1 (WCAG 2.1) | [NDA](https://nda.ie/news/en301549-published) (doğrulandı; 16 Aralık "beklenen" tarih), [WCAG 2.2](https://www.w3.org/TR/WCAG22/) |
| WCAG 2.2 ile gelen ve test matrisine ayrı satır olarak giren maddeler: 24x24 hedef boyutu, odağın gizlenmemesi, sürükleme alternatifi, erişilebilir kimlik doğrulama, tekrar giriş istememe, tutarlı yardım | [Deque](https://www.deque.com/blog/en-301-549-v4-1-1-is-final-what-changed-what-it-means-and-what-you-should-do/), [WCAG 2.2](https://www.w3.org/TR/WCAG22/) |
| EAA 28 Haziran 2025'ten beri uygulanıyor; tüketiciyle web ya da mobil app üzerinden sözleşme kurulan e-ticaret hizmetleri kapsamda, AB'ye satan AB dışı şirketler dahil | [Travers Smith](https://www.traverssmith.com/knowledge/knowledge-container/a-new-milestone-for-accessibility-the-european-accessibility-act-now-applies/) (orta güven) |
| IAP ile abonelik satışının EAA "e-ticaret hizmeti" sayılması hukuki yorumdur, üye devlet uygulamasına bağlıdır (doğrulanmadı); bu yüzden WCAG 2.2 AA hedefi EAA kapsam sorusuna bağlanmaz, her dalda geçerlidir | dsg §3, açık soru 1 |
| Mikro işletme istisnası (10 kişiden az ve 2 milyon EUR altı) yalnız hizmetler içindir; kamu ihalesi ve B2B alıcılar yine EN 301 549 isteyebilir. İstisnaya güvenilmez | [Level Access](https://www.levelaccess.com/blog/eu-accessibility-requirements-and-eaa-compliance/) (orta güven) |
| Test matrisi (`F4/a11y-matrisi.md`) satır başına: kritik akış (onboarding, core action, ödeme, hesap silme) x yardımcı teknoloji ya da ayar x beklenen sonuç x kanıt yolu. K4'te matrisin yazılı olması, K6'da (12.4) satırların kanıtlı yeşil olması aranır | sentez |

**Dal C**

| Platform | Kural | Kaynak |
|---|---|---|
| iOS | QA matrisine VoiceOver, Dynamic Type (Larger Text), Dark Interface, Reduce Transparency açık, Increase Contrast açık, Reduce Motion durumları | dsg §2-3 |
| iOS mağaza | Accessibility Nutrition Labels: 9 özellik beyanı, şimdilik gönüllü, Apple ileride zorunlu olacağını söylüyor, tarih yok. Beyan için o özellikle tüm ortak görevler tamamlanabilmeli; yanıltıcı beyan Guideline 2.3 ihlali. Launch listesinde (12.4) en az VoiceOver, Larger Text, Dark Interface, Sufficient Contrast; yalnız ortak görev testinden geçen işaretlenir | [Apple ASC Help](https://developer.apple.com/help/app-store-connect/manage-app-accessibility/overview-of-accessibility-nutrition-labels) (doğrulandı; zorunluluk tarihi yok) |
| Android | TalkBack ve font ölçeği iç QA ile; Play'deki erişilebilirlik beyanı yalnız AccessibilityService API kullanan app'ler için | [Play Console Help](https://support.google.com/googleplay/android-developer/answer/10964491?hl=en) (doğrulandı; "Apple benzeri etiket yok" yokluk iddiası doğrulanmadı) |

**Dal B.** Web uygulamasında 320, 768 ve 1440 genişliklerde axe taraması, klavye ile tam gezinme ve ekran okuyucu testi; yoğun tablo ve formlar için odak sırası ve hata mesajı ilişkilendirmesi ayrı satır. Kamu ya da kurumsal alıcı erişilebilirlik uyum beyanı isteyebilir; matris bu beyanın kaynağıdır (sentez).

**Dal T.** Görsel UI yoksa kapsam doküman sitesi ve hata metinleridir. MCP App UI'ı varsa web kuralları uygulanır; host'un kendi erişilebilirlik davranışı ayrı test edilir (sentez).

**Mod B notu.** Teşhiste "UX ve erişilebilirlik" boyutunun eşiği kritik akışlarda erişilebilirlik hatası 0'dır (aud §1); bu boyut ≤ 1 ise F4 yeniden girişinde ilk iş, mevcut kritik akışların matrisle taranmasıdır.

### 10.9 Retention mekanik tasarımı

**Ortak kurallar.** Mekanik seti `product.retention` alanına göre seçilir (Bölüm 3 S8):

| `retention` | Mekanik seti | Bölüm |
|---|---|---|
| habit | v1 §7.1-7.4 psikoloji mekanikleri; içerik ağırlıklıysa 10.11 | 10.9 Dal C |
| workflow | Workspace genişlemesi, entegrasyon derinliği, yıllık plan, çoklu yüzeyden çağrılma | 10.9 Dal B ve T |
| event | Hatırlatma ve lifecycle mesajları ağırlıklı | 14.4 |

AI ürünlerinde churn daha hızlıdır ve yüksek ARPU'yu tutan mekaniktir, AI değil. ChartMogul verisinde AI-native medyan GRR %40, NRR %48; aylık 50 USD altı ürünlerde GRR %23 ([ChartMogul](https://chartmogul.com/reports/saas-retention-the-ai-churn-wave/), doğrulandı; fiyat kovaları yönseldir, kova başına yaklaşık 50 şirket). Bu nedenle her dalda F4 çıktısı en az bir retention mekaniği ve onun event'ini (11.8) tanımlar. Retention mekaniği tasarımı için envanterde doğrudan skill yoktur (skillset adayı, 21.8).

**Dal C** (v1 §7 giriş ve §7.1-7.4, aynen)

Retention bu playbook'un en pahalı ve en kârlı bölümüdür: AI app'lerde 12 aylık abonelik retention'ı %21,1 (AI olmayanlarda %30,7) ve aylık planda churn %30 daha hızlı ([RevenueCat 2026](https://www.revenuecat.com/state-of-subscription-apps)); yüksek ARPU'yu tutan şey AI değil, psikoloji. Formül: (Kimlik + Kaybetme korkusu + Kişilik + Açık döngü) × Sosyal baskı × Duygusal kanca, üstüne her gün sıfırlanan bir problem.

**v1 §7.1 Dört psikoloji hilesi (Duolingo modeli)**

| Hile | Mekanik | Metin örneği | Beklenen etki |
| --- | --- | --- | --- |
| Kimlik sat | Görev değil kimlik; seri "kendini seçen biri" kanıtı | "3 gündür kendini seçen birisin" (sayı değil kimlik) | Day 7 artışı (kaynak doküman, rakam yok) |
| Kaybetme korkusu | Büyüyen obje (çiçek, ateş), kaçırınca solma; streak freeze haftada 1 | "12 saatlik serin tehlikede, 5 dakikada kurtar" + geri sayım | Streak freeze retention'ı \~%15 artırır (kaynak doküman iddiası, doğrulanmadı) |
| Kişilik | Maskot bot gibi konuşmaz | "Dün seni görmedim, iyi misin?" (suçlama değil merak) | Push açılma oranı |
| Açık döngü (Zeigarnik) | Yarım kalanı tamamlama isteği | "Haftalık hedefin %75 tamamlandı, 1 adım kaldı" | Dönüş oranı |

**v1 §7.2 Her gün sıfırlanan problem (Surfline modeli)**

Surfline'ın problemi her gün sıfırlanır: dalga, rüzgar, gelgit değişir, dünkü rapor bugün çöp. Tek seferlik "araç" değil, günlük sıfırlanan problemi çözen "günlük araç" ol.

| Yanlış (tek seferlik tüketim) | Doğru (günlük sıfırlanan) | Premium = gelecek planlama |
| --- | --- | --- |
| 10 video, 10 makale | Her sabah "Bugün nasılsın?", cevaba göre içerik | Ücretsiz bugünkü seans; paralı 7 günlük plan + "7 gün yaparsan X olur" tahmini |
| Tek analiz raporu | Her gün yeni skor (aura, stres, bütçe) | Paralı: 16 güne kadar tahmin (Surfline), trend grafiği |
| Statik karakter | Her gün acıkan, büyüyen karakter | Paralı: karakteri hızlandırma, koruma |

**v1 §7.3 Sosyal baskı ve duygusal kanca (Pengu modeli)**

Duolingo'da seri seninle, Surfline'da dalga seninle ilgili; Pengu'da sorumluluk arkadaşınla ortak: birlikte beslemezsen penguen ölür. Sosyal baskı tek başına Day 30 retention'ı %10-15 artırabilir (kaynak doküman iddiası, doğrulanmadı).

| Kategori | Sosyal baskı mekaniği | Duygusal kanca |
| --- | --- | --- |
| Fitness | Arkadaşla ortak challenge; biri yapmazsa ikisinin serisi yanar | Utanç |
| Meditasyon / uyku | İkili nefes seansı; partner bekliyor | Yalnız değilim |
| Finans | Ortak bütçe; partner harcayınca bildirim | Statü, kontrol |
| Dil | 2 kişi olmadan ders başlamıyor | Gurur |
| İlişki | Birlikte büyüyen ağaç / nefes balonu | Bağ |
| Statü | AI aura skoru düşüyor | Kaygı, merak |

**v1 §7.4 Karakter tasarımı (Finch modeli)**

Kendine bakmıyorsun, küçük bir kuşa bakıyorsun; kuş üzülünce sen su içiyorsun. Finch kitlesinin %75'i kadın, 25-35 yaş, 550 bin yorumda 4,95 yıldız (kaynak doküman, Appfigures tahmini) (doğrulanmadı).

1. Karakterin ihtiyacı kullanıcının yapmasını istediğin davranışa bağlanır (matini sermeyince karakter üzülür).
2. Karakter günlük sıfırlanır (acıkır, yorulur) ve paylaşılabilir bir anlık durumu olur ("bak bugün ne oldu").
3. Karakterin sesi tutarlıdır; push ve onboarding aynı kişiliği taşır.
4. Paywall karakteri kurtarmak, hızlandırmak veya süslemek için konur; işlevi kilitlemek için değil.

v2 notları: Maskot yalnız bir retention mekaniğine bağlıysa yapılır (9.4). Kaybetme korkusu ve sosyal baskı metinleri ürün anayasasının (8.3) ses kurallarından geçer; suçlayıcı ya da utandırıcı push kopyası `slot:brand_voice_check` incelemesinde (eşik 8/10) düşer. Push ve winback zamanlaması 14.4'tedir; F4 yalnız mekaniği ve tetik event'ini tanımlar. v1 §7.5 (Push ve winback) tablosu 14.4'e, v1 §7.6 (Retention kontrol tablosu) 15.3'e aynen taşınır (yapı taslağı (e) eşlemesi); burada tekrarlanmaz.

**Dal B** (b2b §12)

| Kaldıraç | Ürün tasarımına etkisi |
|---|---|
| Workspace genişlemesi | Paylaşım, yorum ve atama akışları core action'ın içinde; tek kullanıcıyla değer sınırlı kalacak şekilde tasarım |
| Entegrasyon derinliği | Her yeni entegrasyon bir geri dönüş tetiği; entegrasyon listesi PRD'de önceliklendirilir |
| Yıllık plan | Fiyat sayfası ve faturalama Bölüm 16; F4'te yalnız plan yükseltme noktası (limit ekranı) tasarlanır |
| Genişleme hareketi | Koltuk, kullanım ve üst plan sinyali event olarak tasarlanır (`seat_added`, `credit_consumed`); NRR'yi üreten hareket 14.8 |

Hedef: NRR ≥ %100 ([Aleph x Benchmarkit](https://www.getaleph.com/answers/gross-revenue-retention-saas-2026), doğrulandı: CY2025 medyan NRR %102, GRR %84). Hedef K8'de ölçülür, F4'te değil.

**Dal T** (b2b §12, tool §10; sentez)

| Kaldıraç | Ürün tasarımına etkisi |
|---|---|
| İş akışına gömülme | Tool kullanıcının zaten çalıştığı host'ta, ek geçiş gerektirmeden iş bitirir |
| Çoklu yüzeyden çağrılma | Aynı core action servisi Claude, ChatGPT, IDE ve CLI'dan çağrılır (11.1 üç adaptör ilkesi) |
| Kayıtlı bağlam | Kullanıcının tercihleri ve son işleri sunucu tarafında saklanır; her konuşmada yeniden sorulmaz (gizlilik kuralı 8.3) |

**Mod B notu.** Teşhiste retention boyutu peer grubun 25. yüzdeliğinin altındaysa (aud §1) önce mevcut mekaniğin event'i ölçülüyor mu kontrol edilir; ölçülmüyorsa iş F5 event şemasına (11.8) gider, F4'te yeni mekanik eklenmez.

### 10.10 Yeni arayüz ve redesign (Mod B)

Bu alt bölüm yalnız Mod B'de ve K1B karar matrisi (7.7) "kurtar" ya da "yeniden kur" verdiğinde, teşhiste UX boyutu yeniden giriş fazı olarak F4'ü seçtiyse uygulanır. Relaunch ve rebrand seçimi 7.9'dadır; marka tarafı 9.6.

**Ortak kurallar**

| Kural | Kaynak ve kanıt durumu |
|---|---|
| Eski sürüm bir gecede kapatılmaz; özellik paritesi olmadan zorunlu geçiş yok | Sonos 2024 vakası: zorla geçilen yeniden yazılmış app krize döndü, 120 günde 9 güncelleme ile toparlandı; 2026'daki yeni navigasyon opt-in beta ([Customer Experience Dive](https://www.customerexperiencedive.com/news/sonos-software-updates-restore-trust/747597/), [Headphonesty](https://www.headphonesty.com/2026/03/sonos-revamping-app-users-decide-live/); orta güven) |
| Yeni arayüz önce kullanıcı ayarıyla açılan opt-in beta, sonra staged rollout | aud §9 |
| Önce stabilite, sonra navigasyon ve onboarding | CallRail vakası ([Pendo](https://www.pendo.io/customers/callrail/)) vendor vakası, düşük güven (doğrulanmadı); Essent vakası şirket beyanı ([Essent](https://it.essent.nl/articles/software/an-essent-case-study-rebuilding-the-essent-app)) (doğrulanmadı). Kural, teşhiste teknik sağlık 0 ise "kurtar" önceliğiyle (aud §1, doğrulandı eşikleri) zaten örtüşür |
| Puan toparlanması büyüme demek değil; relaunch sonrası 90 gün edinim ve retention izlenir | Foursquare 2014 vakası ([VentureBeat](https://venturebeat.com/business/as-relaunch-hype-subsides-will-foursquare-survive), orta güven, eski) |
| Parite listesi PRD'nin parçasıdır: mevcut her özellik "korunur / değişir / kaldırılır + gerekçe" olarak yazılır; kaldırılan özellik için kullanıcı iletişimi G1'den geçer | sentez |
| Geri dönüş yolu: beta bayrağı kapatılınca eski arayüze dönülebilir; rollback planı F5 sürüm hattında (11.12) | sentez |

**Dal C.** Mobilde staged rollout mağaza araçlarıyla yapılır (Play kademeli yayın, App Store aşamalı yayın); sürüm yayını G2 kapsamındadır ve F5/F6'da yürütülür. Yeniden yazımda iOS puan sıfırlama kararı ayrı ve geri alınamaz bir karardır; kuralı 9.6'da.

**Dal B.** Yeni arayüz önce iç kullanıcılara ve tasarım ortaklarına, sonra workspace bazında açılır; admin geçiş tarihini kendi seçebilir. Sözleşmeli müşteride kaldırılan özellik sözleşme kapsamındaysa satış ve CS (14.8) önceden haberdar edilir (sentez).

**Dal T.** Tool şeması değişikliği sürümlüdür: eski tool adı ve şeması bir sürüm boyunca desteklenir, deprecation notu dokümanda ve listelemede yayınlanır; MCP'nin resmi deprecation politikası referanstır ([MCP blog](https://blog.modelcontextprotocol.io/tags/protocol/), doğrulandı).

**Mod B notu.** Bu alt bölümün kendisi Mod B'dir. Çıktı `F4/redesign-plani.md`: parite listesi, beta kohortu, rollout yüzdeleri ve tarihleri, geri dönüş koşulu, izlenecek 90 günlük metrikler.

### 10.11 Ürün içi içerik operasyonu

Yalnız `retention: habit` ve içerik ağırlıklı ürünlerde uygulanır (meditasyon, kurs, tarif, program, short drama). Diğer ürünlerde: B'de şablon ve örnek veri, T'de örnek prompt ve tarifler (dal profili tablosu, Bölüm 3) 10.3 ve 10.4 içinde tasarlanır; bu alt bölüm atlanır ve K4'te ilgili ölçüt `NOT_ASSESSED` olur.

**Ortak kurallar**

| Kural | Ayrıntı |
|---|---|
| İçerik takvimi | Kaç birim, hangi sıklıkta, hangi seriden; 10.9'daki "her gün sıfırlanan problem" mekaniği içerik ihtiyacını belirler |
| Üretim hattı | Yazı → ses → video sırası; yazı için marka sesi (`slot:brand_voice_card`) ve `slot:humanize`, `slot:brand_voice_check` eşiği 8/10; ses için ses üretim aracı, video için `slot:video_production`, görsel için `slot:image_generation` (envanter §1.8) |
| Maliyet | Ücretli üretim `tooling` kovasından, her üretim turundan önce `budget.py`. Referans fiyatlar: Veo 3.1 saniye başı Standard 0,40 USD (720p/1080p), Fast 0,10-0,12, Lite 0,05-0,08 ([Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing), doğrulandı); Nano Banana 2 görsel başı yaklaşık 0,067 USD (1K), daha ucuz Nano Banana 2.1 ve 2 Lite (1K yaklaşık 0,0336) de listede (düzeltildi). Video üretim aracı plan fiyatları yalnız ikincil kaynakta (doğrulanmadı); karar kuralı yapılmaz. Kapanan araç riski için her üretim adımında en az 2 sağlayıcı (Sora 2 API 24 Eylül 2026'da kapandı, [OpenAI deprecations](https://developers.openai.com/api/docs/deprecations), doğrulandı) |
| Kalite ve iddia kontrolü | Her içerik birimi ürün anayasasından (8.3) geçer: sağlık, kesinlik ve garanti iması yok; reklam iddiası niteliğindeki cümleler `slot:claims_check` ile kontrol edilir |
| AI üretim işareti | Ürün kendi içinde AI görsel, video ya da ses üretiyorsa ya da sunuyorsa: AB Code of Practice (10 Haziran 2026) sağlayıcıdan gerektiğinde en az iki katmanlı makine okunur işaret ister (imzalı metadata + watermark). C2PA Kod'da adıyla geçmez; IPTC yorumuna göre imzalı metadata alt tedbirinin kriterlerini karşılayan tek yaygın teknolojidir, watermark katmanı için değil ([Komisyon](https://digital-strategy.ec.europa.eu/en/news/commission-publishes-code-practice-marking-and-labelling-ai-generated-content), [IPTC](https://iptc.org/?p=9208); düzeltildi). Gerçekçi sentetik insan ya da olay içeren içerik kullanıcıya görünür etiketle sunulur (Bölüm 18) |
| Yerelleştirme | S9 locale haritasına göre; çeviri hattı, terim sözlüğü ve QA 12.8'de. İçerik takvimi locale başına ayrı satır taşır |
| Yayın | İçerik build ile gidiyorsa sürüm yayınıyla (G2, F5/F6); CMS'ten canlıya alınıyorsa her yayın partisi G1 onay paketidir (ayrı alt workflow, 10.12) |
| Metrik | İçerik birimi başına başlatma ve tamamlama oranı (`content_started`, `content_completed`, 11.8'e eklenir); en düşük tamamlanan %20 birim çeyrek başında yenilenir ya da kaldırılır (sentez, kalibre edilecek) |

**Dal C.** Short drama ve kurs türünde ücretsiz bölüm sayısı activation milestone'udur (v1 §6.5 tablosu: "10 ücretsiz bölümü bitirme"); içerik takvimi bu sayıyı her zaman stokta tutar.

**Dal B.** Şablon ve örnek veri seti PRD'nin parçasıdır; ayrı içerik operasyonu açılmaz.

**Dal T.** Örnek prompt ve tarif seti dizin listelemesiyle (12.3) aynı kaynaktan yazılır; ayrı içerik operasyonu açılmaz.

**Mod B notu.** Mevcut içerik kataloğunun birim başı tamamlama oranı export'tan çıkarılır; en düşük dilim yenileme listesinin ilk girdisidir. Yorumlarda "içerik kalitesi" etiketi (aud §4) bu listeye bağlanır.

### 10.12 Operasyon kartı

<!-- appbuilder:katalog-alintisi faz=F4 kaynak=.appbuilder/workflow-catalog.json sha256=0b5335bf9bfa -->

Bu kart `.appbuilder/workflow-catalog.yaml` kataloğundan üretilmiş alıntıdır; bağlayıcı metin katalog ve kapı dosyasıdır. Adım listesi çalışma anında `python3 "{plugin_root}/scripts/catalog.py" steps --faz F4 --json` ile alınır.

| Alan | Değer |
|---|---|
| Faz | F4, Ürün, UX ve tasarım |
| Olgunluk | `taslak` |
| Director | `appb-product-director` |
| Mod | A, B |
| Amaç | Aktivasyona kadar olan yolu, core action'ı, tasarım sistemini, erişilebilirlik test matrisini ve retention mekaniğini EARS kabul ölçütlü, prototiple test edilmiş bir spec olarak F5'e teslim etmek. F4 kod yazmaz, yayın yapmaz. |
| Ön koşul | {"mod": {"A": {"kapi": "K3", "sonuc": "gec"}, "B": {"kapi": "K1B", "kosul": "state.reentry_phase == F4 ve F2 30 dk hızlı kontrol yapıldı", "sonuc": "gec"}}} |
| Kapı | [K4](../../project-template/.appbuilder/gates/K4.md) |

| Alt workflow | Tür | Giriş kapısı | Adım | İş | Slot | Çıktı |
|---|---|---|---|---|---|---|
| F4-hazirlik | hazirlik |  | F4H.1 | PRD: gereksinim / tasarım / görev ayrımı, EARS kabul ölçütleri (10.1) | `requirements_spec` | F4/prd.md |
| F4-hazirlik | hazirlik |  | F4H.2 | Navigasyon / uygulama kabuğu / tool adlandırma (10.2) | `ux_design` | F4/navigasyon.md |
| F4-hazirlik | hazirlik |  | F4H.3 | Onboarding akışı ve mikro metin, kelime reframe listesi (10.3) | `conversion_cro` | F4/onboarding.md |
| F4-hazirlik | hazirlik |  | F4H.4 | Aha ekranı ve tıklanabilir prototip (10.4) | `design_variants` | F4/aha-ttv.md |
| F4-hazirlik | hazirlik |  | F4H.5 | Aktivasyon milestone, PQL ve aktif bağlantı tanımı; event adları (10.5) | `product_analytics` | F4/aktivasyon.md |
| F4-hazirlik | hazirlik |  | F4H.6 | Yazmayı sil: silinen sürtünme adımı (10.6) | `usability_review` | F4/prd.md |
| F4-hazirlik | hazirlik |  | F4H.7 | Tasarım sistemi ve DTCG 2025.10 token dosyası (10.7) | `ux_design` | F4/tokens.json, F4/tasarim-sistemi.md |
| F4-hazirlik | hazirlik |  | F4H.8 | Erişilebilirlik test matrisi, WCAG 2.2 AA (10.8) | `usability_review` | F4/a11y-matrisi.md |
| F4-hazirlik | hazirlik |  | F4H.9 | Retention mekaniği ve tetik event'i (10.9) | `retention_mechanics` | F4/retention-mekanikleri.md |
| F4-hazirlik | hazirlik |  | F4H.9b | Ürün içi içerik planı: takvim, üretim hattı, iddia kontrolü, metrik (10.11) | `content_pipeline` | F4/icerik-plani.md |
| F4-hazirlik | hazirlik |  | F4H.10 | Redesign planı: parite listesi, opt-in beta, staged rollout, geri dönüş (10.10) | `requirements_spec` | F4/redesign-plani.md |
| F4-hazirlik | hazirlik |  | F4H.11 | Prototip testi: C 5 kişi 60 sn aha; B ilk çıktı ≤ 5 dk; T ilk konuşmada ilk başarılı çağrı | `product_discovery` | F4/prototip-testi.md |
| F4-kapi | kapi |  | F4H.12 | K4 kapı paketi (ölçütler gates/K4.md'den türetilir, hash eşleşmesi) | `gate_package` | gates/K4-{date}.md |
| F4-yurutme | yurutme | K4 | F4Y.1 | Ücretli tasarım, görsel, ses ve video üretimi (varsa): budget.py kontrolü, üretim, kayıt | `image_generation` | F4/varlik-uretimi-{date}.md |
| F4-yurutme | yurutme | K4 | F4Y.2 | F5 devri: PRD görevleri → features.json tohumu, tokens.json → kod reposunda ayrı branch (push yok) | `implementation_plan` | features.json |
| F4-icerik-yayin | yurutme | K4 | F4C.1 | Onaylı içerik partisini CMS'te canlıya alma (onay paketi onay paketi dosyası) | `publish_handoff` | F4/icerik-yayin-{date}.md |

<!-- /appbuilder:katalog-alintisi -->
