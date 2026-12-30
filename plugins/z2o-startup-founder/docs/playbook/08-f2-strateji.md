## 8. F2 Strateji, konumlandırma ve monetizasyon hipotezi

F2, F1'in onaylı çıktısını (Mod A: problem ve fırsat değerlendirmesi; Mod B: teşhis puan kartı ve karar) dört artefakta çevirir: değer önerisi, GTM dosyası (Hexagon, ICP ya da host-persona), ürün anayasası ve monetizasyon hipotezi. Fazın kapısı K2 KONUM'dur. F2'de dışarıya yazan adım yoktur; G kapısı tetiklenmez, karar yalnız K2 onayıdır.

**Ortak kurallar**

| Kural | İçerik | Kaynak |
|---|---|---|
| Tek cümle, tek persona | Her dalda değer önerisi tek cümledir ve tek bir persona ya da ICP'ye yazılır; "herkes", "tüm yetişkinler", "KOBİ'ler" gibi genellemeler kapıda CONCERNS sayılır | v1 §1 kural 1-2, §3.2 |
| Ölçütler önceden | K2 ölçütleri `gates/K2.md`'den türetilir; agent ölçüt ekleyemez, yalnız `passes` ve `evidence` yazar (bkz. Bölüm 4.3) | yapı kararı 6 |
| Persona özgüllüğü ayrı bağlamda | Persona ve ICP özgüllüğü deterministik kontrolle değil, ayrı bağlamda appb-gate-reviewer incelemesiyle değerlendirilir | RT 11 |
| Rakam kaynaklı | Hipotezlere giren her benchmark rakamı kaynak linki ve kanıt etiketiyle yazılır; `doğrulanmadı` etiketli rakam hipotezin dayanağı olabilir ama kapı eşiği olamaz | Bölüm 0.5 |
| Anayasa tek dosya | Ürün anayasası `F2/anayasa.md` tek dosyadır; sonraki tüm fazların agent'ları onu okur; değişiklik yalnız insan onayıyla yeni sürüm olarak yapılır | [GitHub Spec Kit](https://github.com/github/spec-kit) (constitution deseni, doğrulandı) |
| Monetizasyon burada hipotezdir | Model F2'de seçilir, fiyat testi F9 deney döngüsünde koşar (bkz. Bölüm 15.4); ayrıntılı fiyat kuralları Bölüm 16'dadır | yapı taslağı 8.4 |
| Dal kulvarları | B dalında satış hattı ve güvenlik anketi kulvarı K2 geçince açılır (`start_after: F2`, bkz. Bölüm 14.5); SOC 2 Type I kararı da F2'den sonra açılır (bkz. Bölüm 18.5) | RT 8 |

Kanıt etiketi notu: bu bölümde etiketsiz bırakılan satırlar, araştırma dosyasında birincil kaynaklı (güven yüksek) olup bağımsız doğrulama turunda ayrıca kontrol edilmemiş satırlardır; etiketli satırlar doğrulama tablosundaki sonucu taşır.

### 8.1 Değer önerisi cümlesi

**Ortak kural.** Cümle dört öğe taşır: kim (persona, ICP ya da çağıran), hangi anda (tetik), hangi acı ya da sürtünme, hangi tek mekanikle hangi sonuç; sonuna ödeme anı ve birimi eklenir. Cümle F3'te marka platformunun konumlandırma satırı olur (bkz. 9.3).

**Dal C** (v1 §3.5, aynen):

"\[Persona\], \[tetik anı\]nda \[keskin acı\] hissettiğinde, \[tek mekanik\] ile \[his\] alır; \[paywall anı\]nda \[ödeme biçimi\] ile öder."

Örnek: "Gece 11'de uyuyamayan 25-35 yaş kadın, tavana bakarken, tek tuşla 2 dakikalık nefes balonu ile 'yalnız değilim' hissi alır; 3. gece balonu büyütmek istediğinde haftalık abonelikle öder."

**Dal B** (şablon varyantı, sentez):

"\[ICP rolü\], \[şirket tipi ve büyüklüğü\]nde \[tetikleyen iş olayı\] olduğunda \[ölçülebilir iş acısı: süre, maliyet, hata\] yaşar; \[ürün\] \[tek iş akışı\] ile \[ölçülebilir sonuç\] sağlar; \[ekonomik alıcı\] \[fiyat birimi: koltuk, credit, platform ücreti\] üzerinden öder."

Kural: sonuç bir sayı ya da süre içerir ("haftada 6 saat", "kapanış süresi yarıya"); his dili B'de destek mesajıdır, ana cümle değildir. İlk çıktı süresi hedefi (≤ 5 dk, üst çeyrek) cümlenin "tek iş akışı" kısmında karşılanabilir olmalıdır ([Userpilot](https://userpilot.com/saas-product-metrics/), vendor verisi; bkz. Bölüm 10.4).

**Dal T** (şablon varyantı, sentez):

"\[Birincil çağıran: insan ya da agent\], \[host: Claude, ChatGPT, IDE, tarayıcı, Slack\] içinde \[iş\] yaparken \[sürtünme\] yaşadığında, \[tool\] \[tek aksiyon\] ile \[sonuç\] döndürür; \[payer: self ya da org\] \[birim: koltuk, abonelik, action, çağrı\] başına öder."

Kural: "MCP sunucusu var" farklılaşma değildir; cümle, aracın sahip olduğu veriyi ya da aksiyonu söyler (tool §3, ekosistem büyüklüğü düşük güvenli ikincil veri; yön sentez). T cümlesinde ödeme dizin dışında gerçekleşir, çünkü Claude ve ChatGPT dizinlerinde dijital satış yoktur (bkz. 8.4).

### 8.2 GTM Hexagon / ICP / host-persona

**Ortak kural.** Bu alt bölümün çıktısı `F2/gtm.md`'dir ve dal başına tek bir yapı taşır: C'de Hexagon, B'de ICP + konumlandırma + GTM hareketi, T'de host listesi + persona + birincil çağıran. Mod A'da girdi F1 rakip matrisi ve test sonucudur; Mod B'de teşhis puan kartı ve yorum temalarıdır.

**Dal C** (v1 §3.2, aynen)

GTM Hexagon: 6 soru dolmadan reklam yok.

| Soru | Yanlış cevap | Doğru cevap biçimi | Fitness örneği |
| --- | --- | --- | --- |
| Who (kim) | "Herkes", "sağlığına dikkat edenler" | Tek persona, en yanıcı köşe | Ankara'da günde 8 saat oturan yazılımcılar |
| What (ne) | Özellik: AI pose detection | Tek cümle sonuç | Sırt ağrısız bir gün |
| Why (neden şimdi) | "Sağlık önemli" | 6 saatlik, keskin acı | Sabah belin tutuluyor |
| Where (nerede) | Product Hunt, 100 directory | Persona'nın zaten takıldığı tek kanal | TikTok slideshow + App Store arama |
| How (nasıl) | 5 format, 3 CTA | Tek format, tek hook, tek CTA | 6 slayt + SEARCH ON APP STORE |
| When (ne zaman) | "Her gün" | Tetik anı | Sabah uyanınca bel ağrısı tuttuğunda |

Beachhead mantığı: Okyanusun tamamı değil, en yanıcı köşe. Nişte hakimiyet (paralegal'lerin %80'i) geniş pazarda FOMO yaratır; dağıtım olmadan en iyi teknoloji sıfır değerindedir.

K2 için C kuralı: "Yanlış cevap" sütunundaki kalıplar `F2/gtm.md`'de deterministik olarak aranır; persona özgüllüğü ayrıca appb-gate-reviewer tarafından ayrı bağlamda değerlendirilir.

**Dal B**

1. ICP. Firmografi (sektör, çalışan aralığı, bölge, mevcut araç yığını) ve dört rol ayrı yazılır: kullanıcı, champion, ekonomik alıcı, güvenlik ve procurement (b2b §12 alıcı satırı). Rol başına tek cümle acı ve tek cümle itiraz.
2. Konumlandırma. April Dunford çerçevesi `slot:positioning` ile: rekabetçi alternatifler (rakip ürün ve "Excel + insan" dahil), benzersiz yetenek, bu yeteneğin değeri, değeri en çok önemseyen müşteri, pazar kategorisi. Kategori adı, AI asistanının cevabında geçecek ifadeyle seçilir (aşağıdaki Day One kuralı).
3. GTM hareketi. F0'daki S5 cevabı burada gerekçelendirilir:

| ACV (yıllık) | Hareket (`product.motion`) | Ürünün rolü | Kaynak |
|---|---|---|---|
| < 1-2 bin USD | self-serve | Ürün tek başına satar; düşük CAC şart | [Janz çerçevesi](https://bmannconsulting.com/build-100m-business/), [Growth Unhinged](https://www.growthunhinged.com/p/startups-become-what-they-hunt) (eşikler sezgisel, kendi CAC ile doğrulanır) |
| 2-25 bin USD | plg+sales | PQL'e insan dokunur | aynı |
| 25 bin+ USD | sales-led | Ürün demo ve POC aracıdır | aynı |

Hareket seçiminin retention bedeli: CY2025 medyan GRR sales-led %88, hybrid %80, PLG %79 (doğrulandı; GRR rakamları 226 katılımcıya dayanır, [Aleph x Benchmarkit](https://www.getaleph.com/answers/gross-revenue-retention-saas-2026)). Kural: PLG seçiliyorsa monetizasyon hipotezine (8.4) yıllık plan ve workspace genişlemesi girer.

4. Day One listesi. B2B alıcılarının %51'i araştırmaya Google'dan çok AI chatbot ile başlıyor ve %69'u chatbot önerisiyle ilk planladığından farklı bir vendor seçti (düzeltildi: "değiştirdi" değil "ilk planladığından farklı seçti"; [G2](https://company.g2.com/news/g2-research-the-answer-economy)). Day One listesinde ortalama ~3,6 vendor var ve kazananın %95'i o listede (doğrulandı, [6sense](https://6sense.com/report/buyer-experience/)). Kural: konumlandırma, kategori sayfası, "X alternatifleri", "X vs Y", entegrasyon, fiyat ve güvenlik sayfalarında alıntılanabilir yapıda yazılır; uygulama F6'dadır (bkz. Bölüm 12.2).

K2 için B kuralı: ICP dört rolüyle yazılı, `motion` S5 cevabıyla tutarlı, konumlandırmanın beş bileşeni dolu.

**Dal T**

1. Host listesi. Değerin teslim edildiği host'lar birincil ve ikincil olarak sıralanır. Seçim tablosu (ayrıntılı listeleme kuralları Bölüm 12.3'te):

| Host | Dizin içi dijital satış | Gelir yolu | F2'de not edilecek kısıt | Kaynak |
|---|---|---|---|---|
| Claude connector / plugin | Yok | Harici abonelik ya da usage + OAuth | Listeleme ücretsiz; varsayılan "Community", yüksek faydalı listelemeler otomatik olarak Verified incelemeye alınır (düzeltildi: otomatik olan etiket değil inceleme) | [Claude submission](https://claude.com/docs/connectors/building/submission), [verification](https://claude.com/docs/connectors/verification) |
| ChatGPT plugin (Apps SDK) | Yok (dijital ürün, abonelik, kredi ve upgrade tanıtımı yasak; doğrulandı) | Mevcut hesaba giriş; plan sayfasına yalnız bilgi linki | Plugin edinim hunisi değil, kullanım ve tutundurma yüzeyidir; dizinin Plugin Directory'ye taşınma tarihi (9 Temmuz 2026) doğrulanmadı | [OpenAI guidelines](https://developers.openai.com/apps-sdk/app-submission-guidelines) |
| MCP registry | Yok | Harici | Keşif metadata'sı; trafik kanalı sayılmaz; registry GA doğrulanmadı | [MCP registry preview](https://blog.modelcontextprotocol.io/posts/2025-09-08-mcp-registry-preview/) |
| JetBrains Marketplace | Var, %15 (tavan %25; doğrulandı) | Marketplace lisansı | IDE persona'sı varsa | [JetBrains](https://plugins.jetbrains.com/docs/marketplace/revenue-sharing-and-fees.html) |
| Slack Marketplace | Yok | Harici | Başvuru için en az 10 aktif workspace kurulumu (doğrulandı); persona organizasyon içindeyse tip B'ye kayar (S4) | [Slack changelog](https://docs.slack.dev/changelog/2026/09/01/slack-marketplace-install-requirement) |

2. Persona ve birincil çağıran. İnsan mı agent mı çağırıyor sorusu fiyat birimini belirler (8.4 T ağacı). İnsan çağıran için persona Hexagon'un Who/Why/When satırlarıyla yazılır; agent çağıran için "hangi agent iş akışı, hangi tool çağrısıyla, hangi girdiyle" yazılır.
3. Tool-first koşulları (F1-A'dan taşınır, sentez): ürün bir aksiyon ya da veri kaynağıdır, kullanıcı zaten başka bir yüzeyde çalışır, ICP geliştirici ya da bilgi çalışanıdır (tool §10).
4. Prompt-SEO hazırlığı. ChatGPT dizininde ekran görüntüsü değil örnek prompt vardır ve ada "MCP" ya da "Plugin" eklemek yasaktır; örnek prompt seti F2'de persona dilinden taslaklanır, F6'da listeleme metnine girer ([OpenAI guidelines](https://developers.openai.com/apps-sdk/app-submission-guidelines)).

K2 için T kuralı: en az bir birincil host, birincil çağıran ve fiyat birimi yazılı.

### 8.3 Ürün anayasası

**Ortak kural.** Ürün anayasası, ürünün hiçbir agent çıktısında çiğnenmeyecek ilkelerini tek dosyada toplar: ses, gizlilik, fiyat ve yasak iddialar. Spec Kit'teki constitution deseninden alınır: plan ve çıktılar anayasaya karşı kontrol edilir ([GitHub Spec Kit](https://github.com/github/spec-kit), doğrulandı). Okuyanlar: F3 ses kartı, F4 PRD ve ürün içi içerik (10.11), F6 mağaza ve listeleme metni, F7 ve F8 içerik ve reklam hattı (`slot:content_pipeline` iddia QA adımı), F8 destek makroları.

| Bölüm | Zorunlu içerik | Kural kaynağı |
|---|---|---|
| Ses ilkeleri | 3 ilke (ör. "kısa, sıcak, yargısız"); F3'te ses kartına genişler (9.3) | `brand.entity` kural paketi (Bölüm 21.6) |
| Gizlilik ilkeleri | Toplanan veri listesi ve amacı; müşteri verisi üçüncü tarafa giderse `UYARI (dış veri)`; KVKK/GDPR dayanağı; çocuk verisi tutumu | `slot:privacy_compliance`; Bölüm 18.4 |
| Fiyat ilkeleri | Fiyat değişikliği `always_ask`; iptal ve iade dili açık; paywall'da sosyal kanıt yalnız güncel puan ve izinli yorum | [Apple ratings and reviews](https://developer.apple.com/app-store/ratings-and-reviews/) (pazarlamada puan kuralı, doğrulandı); abonelik tüketici hukuku Bölüm 18.6 |
| Yasak iddialar | Sağlık, kesinlik ve garanti iması yok; sıralama ve üstünlük ifadesi ("#1", "Best of Play") yok; reklam iddiaları TR ve AB kurallarına göre `slot:claims_check` ile kontrol edilir | Mağaza metadata kuralları (env §2.2); [Play metadata politikası](https://support.google.com/googleplay/android-developer/answer/9898842?hl=en) (düzeltildi: "best" ve "free" tek başına değil, sıralama ve promosyon bağlamında yasak) |
| AI şeffaflığı | Üretilen içerik etiketlenir; ayrıntı Bölüm 18.1 | Bölüm 18.1 |
| Rakam kaynağı | `brand.entity` karar kaydı tutan bir markaysa kamu metnindeki her rakam yalnız o markanın karar kaydı dosyasından; diğer markalarda rakam kaynak linkiyle | env §2.2 |

**Dal C.** Ek madde: paywall dürüstlüğü (trial bitiş tarihi ve yenileme fiyatı paywall'da görünür); karakter varsa karakterin sesi push ve onboarding'de aynı kişiliği taşır (v1 §7.4 madde 3, bkz. Bölüm 10.9).

**Dal B.** Ek maddeler: müşteri verisiyle model eğitimi tutumu yazılı (Slack'te AI app'ler için zero-copy ve zero-LLM-training politikası şart, [Slack AI apps](https://slack.com/help/articles/33076000248851)); AB müşterisi varsa veri dışa aktarma ve çıkış planı ürün ilkesidir: EU Data Act switching hükümleri 12 Eylül 2025'ten beri geçerli, en fazla 2 ay bildirim ve 30 günlük geçiş (doğrulandı), switching ücreti 12 Ocak 2027'den itibaren yasak (doğrulandı) ([Latham & Watkins](https://www.lw.com/en/insights/2025/08/EU-Data-Act-Significant-New-Switching-Requirements-Due-to-Take-Effect-for-Data-Processing-Services), [Mishcon de Reya](https://www.mishcon.com/news/eu-data-act-what-cloud-service-vendors-need-to-know-about-new-switching-rights)); hükümlerin mevcut sözleşmelere de uygulandığı (doğrulanmadı), bu yüzden anayasada kural değil, Bölüm 18.5 kontrol maddesi olarak yazılır. Lock-in'e dayalı retention ilkesi yazılmaz.

**Dal T.** Ek maddeler: her tool'un `readOnlyHint` ya da `destructiveHint` beyanı gerçek davranışla aynıdır ([Claude submission](https://claude.com/docs/connectors/building/submission), doğrulandı); ChatGPT plugin'inde harici servisten daha kötü özellik ya da ChatGPT'ye özel ücret yoktur ("Lite plugin" yasak; [OpenAI guidelines](https://developers.openai.com/apps-sdk/app-submission-guidelines)); agent çağrısında kullanıcı verisinin nereye gittiği tool açıklamasında yazılıdır.

### 8.4 Monetizasyon modeli hipotezi

**Ortak kural.** Bu adım bir model ve bir test planı seçer; fiyatı kesinleştirmez. Çıktı `F2/monetizasyon-hipotezi.md`, şablon alanları:

| Alan | İçerik |
|---|---|
| Model | `state.product.monetization` listesi (iap-sub, hybrid-credit, web-sub, seat+usage, usage, outcome-addon) ve 3.6 tutarlılık kontrolüyle uyumu |
| Giriş modeli | Trial, freemium, reverse trial, ücretsiz katman + credit; kartlı mı kartsız mı |
| Birim ve fiyat noktası | Para birimi ve bölge; aylık ve yıllık |
| Ödeme anı | Dal şablonundaki ödeme anı (8.1) |
| Beklenen dönüşüm | Aralık + kaynak linki + kanıt etiketi |
| Test | F9 deney backlog'una girecek ilk deney: hipotez, metrik, minimum örneklem, süre (bkz. Bölüm 15.4) |
| Kill eşiği | Hangi sonuçta model değişir (fiyat değil model) |
| Platform kesintisi | Mağaza, marketplace ya da dizin komisyonu varsayımı (bkz. Bölüm 2.6, 16.4) |

Ortak uyarı: aylık 50 USD altı AI ürünlerinde medyan GRR %23, NRR %32 (doğrulandı; fiyat kovaları yönsel, kova başına ~50 şirket; [ChartMogul AI churn wave](https://chartmogul.com/reports/saas-retention-the-ai-churn-wave/)). Kural: C ve T dalında AI ağırlıklı ürün bu bandaysa hipotez yıllık plan, ekip katmanı ya da upmarket seçeneğinden birini test eder (S5 uyarısının uygulanması).

**Dal C.** Varsayılan başlangıç: hard paywall + "3 gün sonra hatırlat" ikincil yolu ve 7x7 (7 USD/ay + 7 gün trial) testi; paywall hissin zirvesine konur (v1 §8.1-8.2, Bölüm 16.1-16.2). Dayanak: hard paywall D35 dönüşümü %10,7, freemium %2,1 (doğrulandı, [RevenueCat](https://www.revenuecat.com/state-of-subscription-apps)). Hybrid credit katmanı yoğun AI kullanımında eklenir (Bölüm 16.3). İlk platform iOS'tur (v1 §8.6; Türkiye'ye özgü abonelik dönüşüm verisi yok, doğrulanmadı).

**Dal B.** Giriş modeli varsayılanı 14 günlük trial: trial ürünlerinin %62'si 14 gün kullanıyor, birincil giriş noktası olarak trial %57, freemium %26, reverse trial %7 (doğrulandı; rakamlar katılımcı tahmini, [ChartMogul conversion](https://chartmogul.com/reports/saas-conversion-report/)). Kartlı trial yalnız ICP net ve TTV < 1 gün ise (aynı kaynak). Fiyat modeli varsayılanı hybrid: 12 ayda flat-fee %29'dan %22'ye, seat %21'den %15'e düştü, hybrid %27'den %41'e çıktı (doğrulandı, [Growth Unhinged](https://kylepoyar.substack.com/p/2025-state-of-b2b-monetization)). AI brüt marjı 2025'te %45 (doğrulandı, [ICONIQ](https://www.iconiq.com/growth/reports/state-of-ai-2026)); kural: tahmini brüt marj < %50 ise credit ya da usage katmanı zorunlu. Credit modeli PricingSaaS 500'de 35'ten 79 şirkete çıktı (doğrulandı, [Growth Unhinged](https://www.growthunhinged.com/p/2025-state-of-saas-pricing-changes)); şablon: credit paketi + aşım fiyatı + yıllık taahhüt. Outcome fiyatı yalnız sonuç ölçülebilir ve atfedilebilirse deneysel add-on olur: payı ICONIQ'te %23 (AI builder'lar), Poyar'da yaklaşık %5 (genel SaaS; açık makaledeki "%95 için hâlâ ulaşılamaz" ifadesinden çıkarım); fark örneklemden gelir, 2028 için %25 beklentisi doğrulanmadı.

**Dal T.** Fiyat ağacı (sentez, tool §4): insan çağıran → koltuk ya da abonelik; agent çağıran → usage; karışık → abonelik taban + usage aşımı (her tool çağrısında meter event; bkz. Bölüm 11.7). Referans birim fiyatlar: Agentforce 1 action = 0,10 USD, Intercom Fin 0,99 USD / outcome (doğrulandı; [Salesforce](https://www.salesforce.com/news/press-releases/2025/05/15/agentforce-flexible-pricing-news/), [Intercom](https://www.intercom.com/learning-center/intercom-pricing)). Gelir dizin dışındadır: ChatGPT'de dijital satış yasağı doğrulandı; Claude connector'ında harici abonelik kapısının politika durumu doğrulanmadı, bu yüzden hipotez "ücretli kullanıcı kendi hesabını bağlar" varsayımıyla yazılır ve F5 başındaki dizin başvurusunda teyit edilir. x402 ve MPP ana model yapılmaz (düşük güven, deney statüsü).

**Bindirme H (payer: both).** Bireysel plan IAP, takım planı web: 3.1.3(b) web aboneliğinin app'te kullanılmasına izin verir ama aynı öğelerin IAP olarak da sunulmasını ister ([App Store Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)). Hipotez iki blok yazılır: bireysel huni (dal C ya da self-serve kuralı) ve organizasyon hunisi (dal B kuralı). Ayrıntı Bölüm 16.7.

### 8.5 Beachhead ve kanal hipotezi

**Ortak kural.** Tek beachhead ve tek ilk kanal seçilir; kanal hipotezi şu alanları taşır: kanal, persona'nın orada olduğunun kanıtı, ilk ölçüt, test süresi, kill eşiği, bütçe kovası. İkinci kanal ilk kanal ölçütünü geçmeden açılmaz (v1 §1 kural 6 deseni).

**Dal C.** Hexagon'un Where ve How satırı kanal hipotezidir: tek format, tek hook, tek CTA; format 6 hafta döndürülür (v1 §1 kural 6). Paid edinim organik tutma kanıtından (K7) önce açılmaz (`start_after: K7`, bkz. Bölüm 14.1).

**Dal B.** Day One kanalları: GEO sayfaları, review siteleri (G2, Capterra: AI cevaplarında en güvenilen sinyal review sitesi alıntısı, orta güven), LinkedIn kurucu içeriği, ICP CRM ya da iş aracı kullanıyorsa marketplace. Marketplace eşikleri hipoteze takvim olarak girer: HubSpot için en az 3 aktif, bağımsız production kurulumu ([HubSpot](https://developers.hubspot.com/docs/apps/developer-platform/list-apps/listing-your-app/app-marketplace-listing-requirements), doğrulandı), Slack için en az 10 aktif workspace (doğrulandı). Tasarım ortağı kulvarı F1'den beri açıktır; outbound ve güvenlik anketi kulvarı K2 ile açılır (Bölüm 14.5).

**Dal T.** İlk host 8.2'deki birincil host'tur. Dizin başvuruları F5 başında yapılır (`start_after: F5 başı`, Bölüm 12.3), çünkü inceleme süreleri uzayabilir (Slack 2-3 ay, vendor beyanı, doğrulanmadı). ChatGPT için OpenAI organizasyon doğrulaması hafta 0 işidir (yalnız doğrulanmış birey ve organizasyon gönderebilir, doğrulandı). İlk ölçüt "listeleme onayı" değil, en az bir kanalda haftalık aktif bağlantıdır (K7 T ölçütü, Bölüm 13).

### 8.6 Mod B notu

Mod B F2'ye iki yoldan girer: (a) 7.8 kuralı yeniden giriş fazı olarak F2'yi seçtiyse tam F2 koşar; (b) başka bir faza yeniden girişte F2 her zaman 30 dakikalık hızlı konum kontrolünden geçer.

30 dakikalık hızlı kontrol (deterministik liste + director özeti):

| # | Soru | Girdi | "Hayır" ise |
|---|---|---|---|
| 1 | Mevcut değer önerisi cümlesi yazılı mı ve yorum temalarındaki kullanıcı beklentisiyle çelişmiyor mu? | `F1/yorum-temalari.md` | Tam F2 |
| 2 | Persona ya da ICP, gelir getiren kohortla aynı mı? | `F1/teshis-puan-karti.md`, `F1/raw/` | Tam F2 |
| 3 | Monetizasyon modeli teşhisteki monetizasyon boyutuyla uyumlu mu (boyut puanı > 1)? | puan kartı | 8.4 revizyonu |
| 4 | Marka sorunu (ad, ses, görsel) konumlandırmadan mı kaynaklanıyor? | puan kartı marka boyutu, yorum temaları | Önce F2, sonra F3 (9.6) |
| 5 | Ürün anayasası var mı? | `F2/anayasa.md` | 8.3 tek başına koşar |

Yeniden konumlandırma kararı üç seçenekten biridir: konum korunur, konum daraltılır (aynı ürün, daha yanıcı köşe), konum değişir. "Konum değişir" ve ad konumla çelişiyorsa rebrand değerlendirmesi açılır (9.6); rebrand kararı tek başına F2'de verilmez, F3'te etki analiziyle verilir. Monetizasyon revizyonu mevcut abonelere dokunuyorsa fiyat değişikliği `always_ask` kapsamındadır ve F9 deneyi olarak planlanır.

### 8.7 Operasyon kartı

<!-- appbuilder:katalog-alintisi faz=F2 kaynak=.appbuilder/workflow-catalog.json sha256=0b5335bf9bfa -->

Bu kart `.appbuilder/workflow-catalog.yaml` kataloğundan üretilmiş alıntıdır; bağlayıcı metin katalog ve kapı dosyasıdır. Adım listesi çalışma anında `python3 "{plugin_root}/scripts/catalog.py" steps --faz F2 --json` ile alınır.

| Alan | Değer |
|---|---|
| Faz | F2, Strateji, konumlandırma ve monetizasyon hipotezi |
| Olgunluk | `dogrulanmis` |
| Director | `appb-product-director` |
| Mod | A, B |
| Amaç | Değer önerisi, GTM dosyası (Hexagon / ICP / host-persona), ürün anayasası ve monetizasyon hipotezini üretip K2 KONUM kapısından geçirmek |
| Ön koşul | {"mod": {"A": {"kapi": "K1A", "sonuc": "gec"}, "B": {"kapi": "K1B", "not": "reentry_phase = F2 ise tam koşu; değilse yalnız F2.0 hızlı kontrol", "sonuc": "gec"}}} |
| Kapı | [K2](../../project-template/.appbuilder/gates/K2.md) |

| Alt workflow | Tür | Giriş kapısı | Adım | İş | Slot | Çıktı |
|---|---|---|---|---|---|---|
| F2-hazirlik | hazirlik |  | F2.0 | Mod B 30 dakikalık hızlı konum kontrolü (8.6 tablosu) | `stress_test` | F2/hizli-konum-kontrolu-{date}.md |
| F2-hazirlik | hazirlik |  | F2.1 | Değer önerisi cümlesi (dal şablonu, 8.1) | `positioning` | F2/deger-onerisi.md |
| F2-hazirlik | hazirlik |  | F2.2 | GTM dosyası: C Hexagon, B ICP + Dunford konumlandırma + GTM hareketi, T host listesi + persona + birincil çağıran | `positioning` | F2/gtm.md |
| F2-hazirlik | hazirlik |  | F2.3 | Persona / ICP özgüllüğü ayrı bağlam incelemesi | `independent_review` | F2/persona-inceleme.md |
| F2-hazirlik | hazirlik |  | F2.4 | Ürün anayasası (ses, gizlilik, fiyat, yasak iddialar, AI şeffaflığı, rakam kaynağı) | `positioning` | F2/anayasa.md |
| F2-hazirlik | hazirlik |  | F2.5 | Monetizasyon hipotezi (8.4 şablonu) ve ilk deney tanımı | `pricing` | F2/monetizasyon-hipotezi.md |
| F2-hazirlik | hazirlik |  | F2.6 | Beachhead ve kanal hipotezi (8.5) | `gtm_launch_plan` | F2/kanal-hipotezi.md |
| F2-kapi | kapi |  | F2.7 | K2 kapı paketi (ölçüt hash eşleşmesi, kanıt linkleri) | `gate_package` | gates/K2-{date}.md |
| F2-yurutme | yurutme | K2 | F2.8 | state.json güncelleme ve dal kulvarlarını açma (B: satış hattı ve güvenlik anketi 14.5, SOC 2 Type I kararı 18.5) | `gate_package` |  |
| F2-yurutme | yurutme | K2 | F2.9 | Monetizasyon hipotezindeki ilk deneyi deney backlog'una taşıma | `experiment_design` | F2/ilk-deney.md |

<!-- /appbuilder:katalog-alintisi -->
