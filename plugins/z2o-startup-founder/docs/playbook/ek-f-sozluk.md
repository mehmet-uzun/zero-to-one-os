## Ek F. Sözlük

Bu ek playbook'ta geçen kısaltma ve terimlerin tek tanım yeridir. Tanım, terimin bu playbook'taki kullanımını verir; sayısal eşik ve benchmark burada tekrarlanmaz, Ek G'deki satıra ya da ilgili kapıya (Ek C) gönderme yapılır. Metriklerin kaynak ve sorgu bağlantısı Bölüm 17.5'te, makine okunur hali Ek D'dedir; Ek F ile Ek D çelişirse Ek D kazanır ve Ek F düzeltilir.

Okuma: "Dal" sütunu terimin hangi ürün tipinde kullanıldığını gösterir (C consumer abonelik, B B2B/SaaS, T tool/agent-native, Ortak). Tanımında kaynak gerektiren bir olgu olan satırlar linkli ya da etiketlidir.

### F.1 Playbook sistem terimleri

| Terim | Açılım | Tanım (bu playbook'taki kullanım) | Dal | Bkz. |
|---|---|---|---|---|
| Mod A / Mod B | | Mod A: yeni app ya da tool (0→1). Mod B: mevcut app'in teşhisi, iyileştirmesi, rebrand'i, yeni arayüzü ya da relaunch'ı; F1-B teşhisiyle girer, yeniden giriş kuralıyla omurgaya katılır | Ortak | 0.2, 7.8 |
| C / B / T / H | | Birincil ürün tipi: C consumer abonelik app, B B2B/SaaS, T tool/agent-native. H tipten bağımsız hibrit bindirmesidir (bireysel plan + organizasyon planı, `payer: both`) | Ortak | 0.3, 3.1 |
| `payer` | | Ödeyenin kim olduğu: `user`, `org`, `both`. H bindirmesi `both` ile açılır | Ortak | 3.1, 3.5 |
| F0 ... F9 | Faz | Ortak faz omurgası: F0 giriş, F1-A keşif, F1-B teşhis, F2 strateji, F3 marka, F4 ürün, F5 mimari, F6 lansman hazırlığı, F7 lansman, F8 büyüme, F9 ölçüm ve aylık portföy kararı (eski F10 F9'a katıldı) | Ortak | 4.1, Ek A |
| K0 ... K9, K1A, K1B, K9P | Faz kapısı | Faz sonunda değerlendirilen kabul ölçütleri paketi. K1A Mod A fikir kapısı, K1B Mod B teşhis kapısı, K9P aylık portföy kapısı. Ölçütler `.appbuilder/gates/K*.yaml` dosyasından `gate.py derive` ile türetilir | Ortak | 0.4, Ek C, Ek H |
| G0 ... G4 | İnsan kapısı | Yan etkili işten önce açık insan onayı: G0 hedef kanıtı (salt-okuma sorguyla), G1 yayın ve gönderim, G2 deploy ve push onay paketi, G3 ders terfisi (`slot:lesson_capture` yalnız aday yazar, terfi insan onayıyla), G4 kalıcı yapılandırma (hook, izin, plugin, zamanlanmış iş, kalıcı veri bağlantısı) | Ortak | 0.4, 4.4 |
| `geç` / `netleştir` / `durdur` | Kapı sonucu | Faz kapısının üç değerli sonucu; karar her zaman insandadır | Ortak | 0.4, 4.1 |
| PASS / CONCERNS / NOT_ASSESSED / FAIL | Ölçüt sonucu | Tek bir kabul ölçütünün değerlendirmesi. NOT_ASSESSED, Mod B'de atlanan fazların kapılarında kalır ama Ek H bağımlılıklarını karşılamaz | Ortak | 0.4, Ek C |
| `olcum` | Ölçüm tanımı | Her kapı ölçütünde zorunlu alan: `{kaynak, sorgu, min_orneklem, pencere}`. Doldurulamayan ölçüt kapıya giremez | Ortak | Ek C |
| Onay paketi | | Yan etkili adımdan önce insana sunulan tek dosya: ne, nereye, diff ya da içerik özeti, maliyet ve kova, uyarılar, geri alma komutu | Ortak | 4.4 |
| Alt workflow | | Her fazın `hazırlık → [kapı] → yürütme` bölünmesi. İnsan kapısı yalnız alt workflow sınırında yer alır; yan etkili adım kapıdan sonraki alt workflow'un ilk adımıdır | Ortak | 4.4, Ek A |
| Operasyon kartı | | Her faz bölümünün sonundaki kart; strateji metnini agent'ın yürüteceği adım, slot, kapı ve artefakta bağlar. Plugin baskısında katalogdan üretilmiş alıntıdır | Ortak | 0.1, Ek A |
| `state.json` | Durum dosyası | App başına tek durum dosyası (`{artifact_root}/<slug>/state.json`): tip, mod, faz, kapı sonuçları, türetilmiş ölçütler ve kaynak hash'i, bütçe kovaları, deney backlog'u. Agent ölçüt ekleyemez ya da silemez, yalnız `passes` ve `evidence` yazar | Ortak | 4.3, Ek B |
| Rigor | | Tek düğme: `minimal` / `standard` / `full`; kapı derinliğini ve zorunlu artefakt sayısını belirler | Ortak | 4.5 |
| `guided` | Otomasyon modu | v2.0'daki tek otomasyon modu: agent fazı hazırlar ve yürütür, her K kapısında insan onaylar; G kapıları ayrıca geçerlidir | Ortak | 4.5 |
| Model kademesi | | Adım başına model seviyesi: `director` (yön ve kapı paketi), `lead` (üretim), `specialist` (durum okuma, deterministik kontrol) | Ortak | 4.2, Ek E |
| Slot | | Adımın bağlandığı adlandırılmış yetenek arayüzü; çalışma anında overlay, profil, varsayılan ve fallback sırasıyla bir yönteme çözülür (`toolmap.py resolve`). v2'deki çalışma alanı (`alan`) kavramının yerini alır | Ortak | 21.1, Ek A |
| Olgunluk | `olgunluk` | Fazın ve bileşenin doğrulanma durumu: `dogrulanmis` (F0, F1-A, F1-B, F2) ya da `taslak`; taslak faz reddedilmez, uyarı ve progress satırı üretir | Ortak | 21.1, Ek A |
| `start_after` | | Bir faz işinin dal başına en erken başlama noktası; ör. B satış hattı `start_after: F2`, T dizin başvurusu F5 başında | Ortak | 4.1, 19, Ek A |
| `data_mode` | | Mod B veri yolu: `manuel` (insan export dosyalarını `F1/raw/` altına koyar; v2.0 varsayılanı) ya da `baglanti` (salt-okuma API bağlantısı, G4 ile ayrı alt workflow) | Ortak | 7.1, 17 |
| Bütçe kovası | | App başına üç kova: `tooling` (`budget.py` ile profil `budget.cap_usd` aylık üçüncü taraf tavanına sayılır), `legal_registration` (tek seferlik, onay paketiyle), `ad_spend` (ayrı aylık tavan ve haftalık limit, her harcama sorulur). Tavan rakamları F0'da `state.json`'a yazılır | Ortak | 4.8 |
| `brand.entity` | Marka sahibi şirket | Profil `brands[].id` değerlerinden biri ya da `new`; her değer bir kural paketi (ses kaynağı, rakam kaynağı, ayrım kuralı) çağırır | Ortak | 5.1, 21.6 |
| Yetenek durumu | `durum` | v2 katalog alanı: `dogrulandi`, `alan_bazli`, `yok`. Plugin'de yok; erişim çalışma anında çözülür, bağ yoksa görünür fallback | Ortak | 21.1, Ek A |
| Kanıt etiketi | | doğrulandı, düzeltildi, doğrulanmadı, folklor, sentez; doğrulanmamış iddia karar kuralı yapılmaz | Ortak | 0.5 |
| Pazartesi tablosu | | Dal başına sabit sıralı haftalık metrik tablosu; F9'un ana artefaktı | Ortak | 15.1 |
| Süzülmüş görünüm | `views/<tip>/` (v2) | Agent'ın okuduğu tek dal görünümü; plugin'de faz yöntemi playbook dosyasını ve dal alt başlığını verir, adım listesi `catalog.py steps` ile alınır. Strateji metninin tamamı insan içindir | Ortak | 0.7 |

### F.2 Gelir ve birim ekonomi

| Terim | Açılım | Tanım (bu playbook'taki kullanım) | Dal | Bkz. |
|---|---|---|---|---|
| RPD | Revenue per download | Toplam gelir / toplam indirme, belirli bir pencerede (RevenueCat D60 kullanır). LTV hesaplanana kadar C dalında azami CPI'ın vekilidir | C | 16.4, Ek G.3 |
| Proceeds per download | | App Store Connect Analytics'in peer benchmark metriği; Apple komisyonu sonrası indirme başı gelir. RPD'nin kendi peer grubundaki karşılığı | C | 7.5, Ek G.3 |
| LTV | Lifetime value | Müşterinin ömür boyu brüt katkısı. Lansmandan sonraki ilk 90 günde gerçek LTV yoktur; K8 "D60 RPD > CPI ve tahmini LTV yöntemi yazılı" ölçütünü kullanır, gerçek LTV/CAC yalnız 12 ay verisiyle F9'da okunur | Ortak | 1.3, 14, 15 |
| LTV/CAC | | LTV'nin müşteri edinme maliyetine oranı; v1 hedefi 3 üstü (standart kural, kaynaklı benchmark değil) | C | 15.3 |
| CAC | Customer acquisition cost | Yeni ödeyen müşteri başına toplam satış ve pazarlama maliyeti | Ortak | 16.1 |
| CAC payback | | CAC'ın, müşterinin aylık brüt katkısıyla kaç ayda geri kazanıldığı. B dalında NRR ile birlikte okunur; medyan değer doğrulanmadığı için kapı ölçütü değildir | B | Ek G.6 |
| Burn multiple | | Net nakit yakımı / net yeni ARR (aynı dönem). B dalında bağlam metriği; birincil 2025 medyanı bulunamadığı için kapı ölçütü değildir | B | Ek G.6 |
| Rule of 40 | R40 | Büyüme oranı + kârlılık (FCF ya da EBITDA marjı) toplamı; High Alpha matrisinde bağlam olarak geçer | B | Ek G.6 |
| MRR / ARR | Monthly / annual recurring revenue | Tekrarlayan aylık ve yıllık gelir; ARR = MRR × 12 | Ortak | 15.1 |
| ACV | Annual contract value | Müşteri sözleşmesinin yıllık değeri. B dalında GTM hareketini (self-serve, PLG + sales, sales-led) seçen ana girdi | B | 3.4 |
| ARPU / ARPPU | Average revenue per (paying) user | Kullanıcı ya da ödeyen kullanıcı başı ortalama gelir | Ortak | 16 |
| NRR | Net revenue retention | Bir kohortun 12 ay sonraki gelirinin başlangıç gelirine oranı; genişleme dahil, churn ve daralma düşülmüş. %100 üstü = genişleme churn'ü aşıyor | B | 15.3, Ek G.6, G.7 |
| GRR | Gross revenue retention | NRR'ın genişleme hariç hali; en fazla %100. Ürün ve ICP uyumunun göstergesi, fiyatla düzeltilmez | B | 15.3, Ek G.6, G.7 |
| Brüt marj (AI) | | (Gelir - çıkarım ve barındırma maliyeti) / gelir. B dalında rapor kalemi; %50 altı fiyat modeline credit ya da usage katmanı ekler | B, T | 11.3, 16.5 |
| Action başı marj | | T dalında tool çağrısı ya da action başına gelir eksi çağrı maliyeti; K8 T ölçütü bunun pozitif olmasını ister | T | 11.3, 16.6 |
| Hybrid fiyat | | Platform ya da abonelik tabanı + kullanım, credit ya da seat bileşeni | B, T | 16.5, Ek G.5 |
| Credit modeli | | Önceden satın alınan kullanım birimi paketi; aşım fiyatı ve yıllık taahhütle birlikte satılır | B, T | 16.3, Ek G.5 |
| Consumption / usage-based | | Ölçülen kullanıma (token, çağrı, iş) göre faturalama | B, T | 16.5, 16.6 |
| Outcome-based | | Ölçülebilir sonuç başına fiyat (ör. çözülmüş konuşma). Playbook'ta AI-native için deneysel katman | B, T | 16.5, Ek G.5 |
| Seat | Koltuk | Kullanıcı başı lisans fiyatı | B | 16.5 |
| Meter event | | Faturalanabilir kullanımın faturalama sistemine yazılan olay kaydı (ör. Stripe meter); T dalında her tool çağrısı için | T | 11.7, 16.6 |
| Hard / soft paywall | | Hard: ürün değerinin çoğu ödeme ya da trial olmadan açılmaz. Soft (freemium): ücretsiz katman kalıcı, premium ayrı | C | 16.2, Ek G.3 |
| Consumable | | Tek kullanımlık satın alma (coin, credit); abonelik yanında hybrid katman | C | 16.3 |

### F.3 Huni, aktivasyon ve retention

| Terim | Açılım | Tanım (bu playbook'taki kullanım) | Dal | Bkz. |
|---|---|---|---|---|
| D1 / D7 / D30 | Day-N retention | Kurulumdan N gün sonra geri dönen kullanıcı oranı | C | 15.3, Ek G.4 |
| D35 / D60 dönüşüm | | RevenueCat pencereleri: indirmeden 35 gün içinde ödeme, 60 gün içinde indirme başı gelir | C | Ek G.3 |
| Download-to-paid | | App Store Connect Analytics peer benchmark'ı; indirme → ödeme oranının kendi peer grubundaki karşılığı | C | 7.5, Ek G.3 |
| Trial → paid | | Deneme başlatanların ücretli aboneye dönüşme oranı | C, B | 16.2, 16.5 |
| Free-to-paid | | B dalında ücretsiz kayıttan ücretli müşteriye dönüşüm; ChartMogul 6 aylık pencere kullanır | B | 15.1, Ek G.5 |
| Visitor → signup | | Web ziyaretçisinden kayda dönüşüm; freemium ziyaretçi başına ödeyenle ölçülür | B | 15.1 |
| Reverse trial | | Kayıtta premium açılır, deneme bitince ücretsiz katmana düşülür | B | 16.5 |
| Opt-in / opt-out trial | | Kartsız (opt-in, kullanıcı ödemeyi sonra seçer) ve kartlı (opt-out, iptal edilmezse ücretlenir) deneme | B | 16.5, Ek G.5 |
| Aha anı | | Kullanıcının ürünün vaadini ilk kez yaşadığı an; C'de 60 saniye hedefi | C | 10.4 |
| TTV | Time to value | Kayıttan ilk değere geçen süre. B'de ilk çıktı ve ekip değeri, T'de ilk başarılı tool çağrısı olarak tanımlanır | Ortak | 10.4, Ek G.5 |
| first_action | | C dalında v1 çekirdek event'i: onboarding sonrası ilk anlamlı eylem; v1 hedefi %70+ | C | 10.5, 11.8 |
| Aktivasyon | Activation | Ürüne özgü "değeri gördü" olayı; B'de `activated` event'i, T'de aktif bağlantı | B, T | 10.5, Ek G.5 |
| PQL | Product-qualified lead | Ürün içi davranışı satın alma niyeti gösteren hesap; ilk sürüm tanımı: aktivasyon olayı + ekip daveti + fiyat sayfası ziyareti | B | 10.5, 14.5 |
| Aktif bağlantı | | T dalında son 7 günde en az bir başarılı tool çağrısı yapan kurulum (sentez, ilk ürünle kalibre edilecek) | T | 10.5, 15.1 |
| Churn | | Dönemde iptal eden ya da yenilemeyen müşteri veya gelir oranı; voluntary (iptal) ve involuntary (ödeme başarısızlığı) ayrı izlenir | Ortak | 14.4 |
| Cohort / kohort | | Aynı dönemde kazanılan kullanıcı grubu; retention ve dönüşüm kohort bazında okunur | Ortak | 15 |
| Push izin oranı | | Bildirim izni veren kullanıcı oranı; izin istemi aha ekranından sonra | C | 14.4, Ek G.4 |
| Winback | | Churn etmiş kullanıcıyı geri kazanma akışı (push, e-posta, teklif) | C | 14.4 |

### F.4 B2B GTM, satış ve uyum

| Terim | Açılım | Tanım (bu playbook'taki kullanım) | Dal | Bkz. |
|---|---|---|---|---|
| ICP | Ideal customer profile | En hızlı satın alan, en az churn eden ve en çok genişleyen müşteri tanımı (sektör, büyüklük, rol, acı) | B | 6.1, 8.2 |
| JTBD | Jobs to be done | Müşterinin ürünü "işe aldığı" iş; B dalında problem tanımının çerçevesi | B | 6.1 |
| Ekonomik alıcı | Economic buyer | Bütçeyi onaylayan kişi; kullanıcı ve champion'dan ayrıdır | B | 6.1, 14.5 |
| Champion | | Satın almayı içeriden savunan kullanıcı | B | 14.5 |
| PLG | Product-led growth | Edinim, aktivasyon ve dönüşümün ürün içinden, satış ekibi olmadan yürüdüğü hareket | B | 3.4 |
| Product-led sales | PLS | PLG + PQL'lerin insana (AE, CS) devredildiği hibrit hareket | B | 3.4, 14.5 |
| Sales-led | | Demo, POC ve sözleşmeyle satış; ürün satış aracıdır | B | 3.4 |
| AE / CS | Account executive / customer success | Satışı kapatan ve müşteri başarısını yöneten roller | B | 14.5, 14.8 |
| Day One listesi | | Alıcının araştırmanın başında oluşturduğu vendor kısa listesi; kazananın büyük çoğunluğu bu listededir | B | 6.3, Ek G.8 |
| GEO | Generative engine optimization | İçeriğin AI arama ve chatbot cevaplarında alıntılanmasına yönelik optimizasyon; B'de birinci keşif kanalı | B, Ortak | 12.2 |
| TLA | Thought Leader Ads | LinkedIn'de kişi profilinden yayınlanan gönderinin reklam olarak büyütülmesi | B | 13.4, 14.1 |
| POC | Proof of concept | Müşteri ortamında sınırlı süreli kanıt projesi | B | 14.5 |
| FDE | Forward-deployed engineer | Müşteri tarafında POC ve entegrasyonu yürüten mühendis; maliyeti fiyatta platform ücreti olarak taşınır | B | 14.5 |
| Tasarım ortağı | Design partner | Erken aşamada ürünü birlikte şekillendiren pilot müşteri; B'de F1'de açılır | B | 6.5 |
| SOC 2 Type I / II | | AICPA güvence raporu: Type I kontrollerin tasarımını bir tarihte, Type II işleyişini bir gözlem süresince doğrular | B | 14.5, 18.5 |
| ISO 27001 | | Bilgi güvenliği yönetim sistemi standardı; AB alıcısında SOC 2 alternatifi (hangisinin önce gerektiği doğrulanmadı) | B | 18.5 |
| CAIQ / SIG Lite | | Standart vendor güvenlik anketleri; cevap kütüphanesi ilk enterprise fırsattan önce hazırlanır | B | 14.5 |
| DPA | Data processing agreement | Müşteri verisini işleyen tedarikçiyle yapılan veri işleme sözleşmesi (GDPR Madde 28) | B | 18.5 |
| Trust Center | | Güvenlik, uyum ve alt işleyen bilgisini toplayan herkese açık sayfa | B | 14.5 |
| Private offer | | Marketplace'te (AWS, Microsoft) belirli müşteriye özel fiyatlı teklif; procurement kısayolu | B | 14.6, Ek G.10 |
| MACC | Microsoft Azure Consumption Commitment | Kurumun Azure taahhüt bütçesi; Microsoft Marketplace alımları bu bütçeden düşülebilir | B | 14.6 |
| CPPO | Channel partner private offer | AWS'de kanal partneri üzerinden yapılan private offer | B | Ek G.10 |

### F.5 Mağaza ve ASO

| Terim | Açılım | Tanım (bu playbook'taki kullanım) | Dal | Bkz. |
|---|---|---|---|---|
| ASO | App store optimization | Mağaza araması ve ürün sayfası dönüşümü için metadata, kreatif ve puan optimizasyonu | C | 12.1 |
| ASC | App Store Connect | Apple'ın geliştirici konsolu; Analytics, Sales and Trends ve Analytics Reports API buradadır | C | 7.1, 17.2 |
| CPP | Custom Product Pages | App Store'da varsayılan sayfa dışındaki ek ürün sayfaları; keyword atanan CPP organik aramada o keyword için gösterilir, Apple Ads ad group'una bağlanır | C | 12.1, Ek G.4 |
| CSL | Custom Store Listings | Google Play'de ülke, URL, keyword ya da kullanıcı durumuna göre hedeflenen özel mağaza listesi; CPP'nin Play karşılığı | C | 12.1 |
| PPO | Product Page Optimization | App Store'da ikon, screenshot ve preview için A/B testi; aynı anda 1 test | C | 12.1 |
| Store listing experiments | | Google Play'in mağaza sayfası A/B testi; Apple'dan farklı olarak metin de test edilebilir | C | 12.1 |
| In-App Events | | App Store'da ürün sayfasında ve aramada görünen zamanlı uygulama içi etkinlik kartları | C | 12.1 |
| Asset Library | | WWDC26 ile gelen, sürümden bağımsız onaylanan kreatif varlık kütüphanesi | C | 12.1 |
| Peer benchmark | | Mağaza konsolunun kendi kategori, iş modeli ve hacim grubuna göre verdiği kıyas (Apple: download-to-paid, proceeds per download, retention, crash; Play: Android vitals peer grubu). Play'de mağaza listesi dönüşüm peer yüzdeliği ve ücretsiz olduğu iddiası doğrulanmadı | C | 7.5, Ek G.3 |
| Apple Ads | | Eski adıyla Apple Search Ads; App Store arama reklamları | C | 14.1 |
| TTR / CR / CPT / CPA | Tap-through rate / conversion rate / cost per tap / cost per acquisition | Apple Ads huni metrikleri | C | 14.1 |
| CPI | Cost per install | Kurulum başı reklam maliyeti; C dalında RPD'nin altında tutulur | C | 14.1, K8 |
| Özet puan sıfırlama | | iOS'ta yeni sürümle ortalama puanı sıfırlama; geri alınamaz, yazılı yorumlar kalır | C | 9.6, 7.4 |

### F.6 Ölçüm, atıf ve reklam

| Terim | Açılım | Tanım (bu playbook'taki kullanım) | Dal | Bkz. |
|---|---|---|---|---|
| Event şeması | | İlk commit'te tanımlanan olay listesi: C çekirdek event'leri, B (`activated`, `pql`, `workspace_invite`, `seat_added`, `credit_consumed`), T (`connection_added`, `tool_call`, `tool_error`) | Ortak | 11.8 |
| MMP | Mobile measurement partner | AppsFlyer, Adjust gibi mobil atıf sağlayıcıları; `phase:mobile-attribution` (`taslak`) kapsar | C | 11.8 |
| SKAN | SKAdNetwork | Apple'ın kullanıcı düzeyinde veri vermeden reklam kurulumunu kampanyaya bağlayan gizlilik korumalı atıf çerçevesi; postback'ler gecikmeli ve toplu gelir. Sürüm ayrıntısı bu araştırma turunda birincil kaynaktan okunmadı (doğrulanmadı) | C | 11.8, 17.2 |
| AdAttributionKit | AAK | Apple'ın SKAN'ın yerine getirdiği yeni atıf çerçevesi; SKAN ile birlikte çalışır. Yürürlük ve sürüm ayrıntısı bu turda birincil kaynaktan okunmadı (doğrulanmadı) | C | 11.8, 17.2 |
| ATT | App Tracking Transparency | iOS'ta app'ler arası izleme için zorunlu kullanıcı izni istemi | C | 11.8, 18.4 |
| AEM | Aggregated Event Measurement | Meta'nın iOS'ta toplu ve gecikmeli dönüşüm ölçümü; Advantage+ app kampanyalarında SKAN ile birlikte kullanılır ([Meta](https://developers.facebook.com/docs/app-ads/advantage-app-campaigns)) | C | 14.1 |
| Learning phase | | Meta'da ad set'in optimizasyonu öğrendiği dönem; ad set başına 7 günde en az 50 optimizasyon event'i (v1 §10 ve §15.1, doğrulandı) | C | 14.1, K8 |
| Advantage+ app | | Meta'nın otomatik app kampanya türü (install, purchase, value hedefleri) | C | 14.1 |
| Spark Ads | | TikTok'ta organik gönderinin (kendi ya da creator) reklam olarak büyütülmesi | C | 14.1 |
| ROAS | Return on ad spend | Reklam gelirinin reklam harcamasına oranı | C | 14.1 |
| Share of voice (AI) | | Hedef sorgularda AI cevaplarında markanın geçme payı | B, Ortak | 12.2, 15.1 |
| Hook | | İçeriğin ilk saniyesinde dikkati tutan açılış; v1 hook bankası 50 hook, 3 tür | C | 12.6 |
| Sendability | | İçeriğin ya da ürün çıktısının birine gönderilme eğilimi; v1 3 soru testi | C | 6.3 |

### F.7 Tool ve agent-native

| Terim | Açılım | Tanım (bu playbook'taki kullanım) | Dal | Bkz. |
|---|---|---|---|---|
| MCP | Model Context Protocol | Asistan ve agent'ların dış araç ve veriye bağlandığı açık protokol; güncel spesifikasyon 2026-07-28 (stateless core, uzantılar) ([MCP blog](https://blog.modelcontextprotocol.io/tags/protocol/)) | T, Ortak | 11.4, Ek G.9 |
| Remote MCP | | HTTPS üzerinden barındırılan MCP sunucusu; Claude dizinine gönderilebilen tür | T | 12.3 |
| MCPB | MCP Bundle | Yerel paketlenmiş MCP sunucusu; Claude dizini artık kabul etmiyor, yerel sunucu plugin içinde gider ([Claude docs](https://claude.com/docs/connectors/building/submission)) | T | 12.3 |
| MCP Apps | | MCP'nin ilk resmi uzantısı (SEP-1865); sunucunun host içinde arayüz (ui:// HTML) göstermesi | T | 11.4 |
| Tasks (MCP) | | Uzun süren işler için MCP uzantısı | T | 11.4 |
| Tool annotation | `readOnlyHint` / `destructiveHint` | Tool'un okuma mı yazma mı yaptığını host'a bildiren işaret; Claude dizininde her tool'da `title` ile birlikte zorunlu | T | 12.3, 18.7 |
| Connector | | Claude'da bir MCP sunucusunun kullanıcı hesabına bağlanmış hali | T | 12.3 |
| Plugin | | Claude'da skill, komut, agent ve MCP'yi paketleyen dağıtım birimi; ChatGPT'de app (MCP) + skill + şablon paketi | T | 12.3 |
| Skill | | Bir görev için talimat paketi; Claude dizinine tek başına gönderilmez, plugin içinde gider | T | 12.3 |
| Community / Verified | | Claude dizini etiketleri: varsayılan Community; yüksek faydalı listelemeler otomatik olarak Verified incelemeye alınır, etiket reviewer testinden sonra verilir (düzeltildi) | T | 12.3, Ek G.9 |
| Slug | | Claude dizinindeki kalıcı kısa ad; yayından sonra değişmez, marka kararı gibi verilir | T | 9.2 |
| Host | | Tool'un içinde çalıştığı yüzey: Claude, ChatGPT, IDE, tarayıcı, Slack vb. | T | 6.1, 8.2 |
| Prompt-SEO | | Tool açıklaması, örnek prompt'lar ve listing metninin host modelinin tool'u seçmesine göre yazılması (sentez) | T | 10.2, 12.3 |
| App Intents | | iOS'ta app eylemlerini Siri, Spotlight ve sisteme açan çerçeve; SiriKit'in yerini aldı | C | 11.1, 11.4 |
| AppFunctions | | Android'de app eylemlerini Gemini ve sisteme açan Jetpack kütüphanesi; 1.0.0-alpha13 (7 Ekim 2026), stabil sürüm yok (düzeltildi, [Android](https://developer.android.com/jetpack/androidx/releases/appfunctions)) | C | 11.4 |
| Core action | | UI'dan bağımsız tek domain servisi; App Intent, AppFunction ve MCP tool bu servisin ince adaptörleridir (sentez) | Ortak | 11.1 |
| x402 | | HTTP 402 tabanlı, stablecoin ağırlıklı çağrı başı ödeme protokolü; deney statüsünde | T | 16.6 |
| MPP | Machine Payments Protocol | Tempo ve Stripe'ın oturum çağrılarını toplayıp faturalayan makine ödeme protokolü; deney statüsünde | T | 16.6 |
| Agent store | | Kurumsal ajan mağazaları (Microsoft 365 Agent Store, Gemini Enterprise Agent Gallery) | B, T | 14.6 |

### F.8 Platform, ödeme ve regülasyon

| Terim | Açılım | Tanım (bu playbook'taki kullanım) | Dal | Bkz. |
|---|---|---|---|---|
| IAP | In-app purchase | Mağazanın kendi ödeme sistemiyle uygulama içi satın alma | C | 16.4 |
| Small Business Program | | Apple'ın yıllık 1 milyon USD altı gelirli geliştiricilere %15 komisyon programı | C | 16.4, Ek G.10 |
| Link-out | | Uygulamadan web'deki ödeme sayfasına yönlendirme | C | 16.4, Ek G.10 |
| Alternatif PSP | Payment service provider | Apple AB şartlarında IAP yerine üçüncü taraf ödeme işlemcisi | C | Ek G.10 |
| DMA | Digital Markets Act | AB dijital piyasalar tüzüğü; Apple'ın AB'ye özel şartlarının dayanağı | C | 18.2, Ek G.10 |
| Core Technology Commission | CTC | Apple AB 1 Ekim 2026 şartlarında mağaza dışı dağıtıma uygulanan %5 komisyon; Core Technology Fee'nin yerini aldı | C | Ek G.10 |
| Web checkout | | Aboneliğin uygulama dışında web'de satılması | C | 16.4, Ek G.10 |
| 3.1.3(b) / 3.1.3(c) | App Store Review Guidelines | (b) multiplatform: web'de alınan abonelik app'te kullanılabilir, aynı öğeler IAP olarak da sunulmalı. (c) yalnız organizasyonlara çalışan ve öğrencileri için satılan app IAP'siz erişim verebilir | B, H | 3.5, 16.7 |
| Custom Apps | | Apple Business/School Manager üzerinden belirli organizasyona özel (Private) dağıtım | B | 16.7 |
| 4.2 | Minimum işlev kuralı | App Store'da paketlenmiş web sitesi gibi "app benzeri" olmayan uygulamanın yeri olmadığı kural (metin "doesn't belong" der, "reddedilir" demez) | Ortak | 3.3 |
| PWA | Progressive web app | Ana ekrana eklenebilen web uygulaması | Ortak | 3.3 |
| EU Data Act | | AB veri tüzüğü; SaaS dahil veri işleme hizmetlerinde geçiş (switching) hakları ve 12 Ocak 2027'den itibaren switching ücreti yasağı | B | 18.5 |
| EU AI Act Madde 50 | | AI ile üretilmiş içerik ve AI ile etkileşim için şeffaflık yükümlülükleri | Ortak | 18.1 |
| EAA | European Accessibility Act | AB erişilebilirlik direktifi; kapsamdaki dijital ürün ve hizmetler için | Ortak | 10.8, 18.3 |
| KVKK / GDPR | | Türkiye ve AB kişisel veri mevzuatı | Ortak | 18.4 |

### F.9 Geliştirme, tasarım ve teknik sağlık

| Terim | Açılım | Tanım (bu playbook'taki kullanım) | Dal | Bkz. |
|---|---|---|---|---|
| PRD | Product requirements document | F4'ün ana artefaktı; requirements, design ve tasks ayrımıyla yazılır | Ortak | 10.1 |
| EARS | Easy Approach to Requirements Syntax | Kabul ölçütü yazım kalıbı: "When <tetik>, the <sistem> shall <yanıt>" ve türevleri (durum, olay, istenmeyen davranış, isteğe bağlı özellik). Kiro'daki kullanım ayrıntısı birincil kaynaktan teyit edilmedi (doğrulanmadı) | Ortak | 10.1, 11.6 |
| Ürün anayasası | Constitution | Ses, gizlilik, fiyat ilkeleri ve yasak iddiaları taşıyan, tüm agent'ların okuduğu tek dosya (Spec Kit constitution kavramından) | Ortak | 8.3 |
| JSON feature list | | `passes` alanlı özellik listesi; agent yalnız bu alanı değiştirir, tek seferde tek özellik | Ortak | 11.6 |
| Slopsquatting | | Modelin uydurduğu paket adının kötü niyetle kaydedilmesi; yeni bağımlılık kapısının gerekçesi | Ortak | 4.6, 11.6 |
| Lethal trifecta | | Özel veriye erişim, güvenilmeyen içerik ve dışarı gönderim yeteneğinin aynı agent'ta birleşmesi; araştırma agent'ı ile veri ve gönderim agent'ı ayrı tutulur | Ortak | 4.6 |
| Strangler fig | | Eski sistemi parça parça yeni sistemle değiştirme deseni | Ortak | 7.7, 11.12 |
| DTCG | Design Tokens Community Group | Tasarım token dosya formatı (2025.10); tasarım sisteminin tek kaynağı | Ortak | 10.7 |
| Code Connect | | Figma bileşenlerini kod bileşenlerine eşleyen Figma özelliği | Ortak | 10.7 |
| WCAG 2.2 AA | | Web içeriği erişilebilirlik ölçütleri, AA seviyesi; erişilebilirlik kapısı hedefi | Ortak | 10.8 |
| Core Web Vitals | LCP / INP / CLS | Web performans ölçütleri: LCP ≤ 2,5 s, INP ≤ 200 ms, CLS ≤ 0,1, 75. yüzdelikte ([web.dev](https://web.dev/articles/vitals)) | B, T | 7.3 |
| ANR | Application not responding | Android'de uygulamanın yanıt vermemesi; Play vitals eşiği vardır | C | 7.3 |
| Crash rate / crash-free | | Çökme oranı ve çökmesiz oturum oranı | C | 7.3 |
| Hang rate | | iOS'ta saatte yanıt vermeyen saniye (250 ms üstü takılmalar) | C | 7.3 |
| Target API / 16 KB | | Play'in hedef API seviyesi zorunluluğu ve 16 KB bellek sayfa boyutu desteği; tarihleri 7.3'te | C | 7.3 |
| MASVS / MASTG | | OWASP mobil uygulama güvenliği doğrulama standardı ve test rehberi | C | 11.9, 18.8 |
| RLS | Row-level security | Veritabanında satır düzeyi erişim kuralı (ör. Supabase Postgres) | Ortak | 11.9 |
| PCC | Private Cloud Compute | Apple'ın sunucu tarafı gizlilik korumalı model çıkarımı | C | 11.2 |

