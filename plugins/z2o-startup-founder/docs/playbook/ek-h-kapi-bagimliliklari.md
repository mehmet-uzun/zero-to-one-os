## Ek H. Kapılar arası bağımlılık tablosu

Bir kapının bazı ölçütleri, önceki kapılardaki ölçütlerin PASS olmasını ister. Faz sırası (`on_kosul: {kapi, sonuc: gec}`) kapı düzeyinde ilerlemeyi sağlar; bu ek ölçüt düzeyindeki ön koşulları tanımlar. Önemi Mod B'dedir: yeniden giriş fazları önceki fazları atlar, ama atlanan fazdaki bir ölçüt sonraki ölçümün dayanağıysa yine sağlanmalıdır (Bölüm 7.8 kural 8, RT 13). Kanonik veri kapı dosyalarındaki (`.appbuilder/gates/<K>.yaml`) ölçüt `on_kosul` alanı ve kapı düzeyindeki `on_kosul_olcut` listesidir (K7, K8 ve K9P → K5.event; K9 → K6.ortak.olcum; `catalog.py validate` C14); bu tablo insan görünümüdür.

### H.1 Kurallar

1. **Tür.** Varsayılan bağımlılık PASS ister. `kayit:` türü yalnız ön koşulun en az bir değerlendirme kaydı olmasını ister (K9P.seri → K8 ölçütleri).
2. **Değerlendirme sırası.** Bağımlı ölçüt, ön koşulları PASS olmadan değerlendirilmez; sonucu `NOT_ASSESSED(on_kosul)` yazılır ve ön koşul fazın hazırlık alt workflow'una ön iş olarak eklenir.
3. **Dal süzgeci.** Ön koşul ölçütü bu app için türetilmemişse (dal ya da koşul dışı) bağımlılık yok sayılır. Ör. K5.event'in ön koşulları K4.ortak.sablon, K4.B.pql ve K4.T.annotation'dır; C ürününde yalnız K4.ortak.sablon uygulanır.
4. **CONCERNS ön koşul.** Eşiği `sentez` olduğu için en çok CONCERNS alabilen bir ölçüt ön koşulsa (Ek C.3 kural 4), onaylayanın kapı paketindeki açık kabul satırı PASS yerine geçer ve kanıta yazılır. v2 sürümünde böyle bir ön koşul yoktur.
5. **Yön ve döngü.** Bağımlılık yalnız aynı kapıya ya da omurgada önceki kapıya yönelir; döngü yoktur (Ek H.4).
6. **Gerileme.** Bir ön koşul daha sonra FAIL olursa (ör. F9'da aktivasyon event'i akmıyor), bağımlı ölçütlerin sonraki değerlendirmeleri `NOT_ASSESSED(on_kosul)` olur ve o haftanın tek işi ölçüm düzeltmedir (tek funnel düşüşü yerine). Geçmiş kapı kararları değişmez; K9P serisine not düşülür.
7. **Mod B karşılama.** Atlanan fazdaki ön koşul iki yoldan biriyle sağlanır: `belge` (tanım türü ölçütler: anayasa, değer önerisi, aktivasyon tanımı, ürün şablonu; mevcut durumun yazılı belgesi appb-gate-reviewer tarafından ölçüt metnine karşı kontrol edilir, sonuç `PASS` ve `evidence.note: belge`) ya da `olcum` (ölçüm türü ölçütler: event görünürlüğü, güvenlik taraması, ölçüm hazırlığı, RPD, annotation ve metadata kontrolü; yalnız gerçek ölçümle PASS olur, Mod B'de geçmiş veri `F1/raw/`'dan kullanılabilir).

### H.2 Ölçüt bağımlılık tablosu

| Bağımlı ölçüt | Ön koşul | Tür | Dal | Gerekçe | Mod B'de karşılama |
|---|---|---|---|---|---|
| K1B.veri_paketi | K0.hedef, K0.veri_modu | PASS | Mod B | Hedef kanıtı ve veri yolu seçilmeden veri okunmaz (RT 6, karar 11) | K0 her modda koşar |
| K2.ortak.persona | K1A.ortak.persona | PASS | Mod A | Persona F1'de doğrulanır, F2 daraltır | Uygulanmaz (K1A Mod B'de türetilmez) |
| K2.ortak.monetizasyon | K0.tk | PASS | ortak | Model tutarlılık tablosuna (3.6) bağlı | K0 her modda koşar |
| K2.B_mod.hizli | K1B.karar | PASS | Mod B | Hızlı kontrol teşhis kararını girdi alır | K1B Mod B'nin kapısıdır |
| K3.ortak.ses | K0.marka | PASS | ortak | Ses kaynağı `brand.entity` kural paketinden (21.6) | K0 |
| K3.ortak.legal | K0.butce | PASS | ortak | Trademark tutarı F0 tavanıyla kıyaslanır | K0 |
| K3.B_mod.rebrand | K1B.veri_paketi | PASS | Mod B | Keyword trafik payı export'tan ölçülür | K1B |
| K4.ortak.anayasa | K2.ortak.anayasa | PASS | ortak | Metinler onaylı anayasaya göre denetlenir | belge |
| K4.C.aha | K2.ortak.deger | PASS | C | Aha ekranı değer önerisinin ürünleşmiş halidir | belge |
| K5.event | K4.ortak.sablon; B'de ayrıca K4.B.pql; T'de ayrıca K4.T.annotation | PASS | dala göre | Event adı ve aktivasyon tanımı F4'te sabitlenir | belge (sablon, pql); olcum (annotation) |
| K5.B.aktivasyon | K4.B.pql | PASS | B | Aktivasyon ve PQL tanımı F4'ten gelir | belge |
| K6.ortak.uyum | K5.guvenlik, K2.ortak.anayasa | PASS | ortak | Uyum checklist'i güvenlik raporunu ve yasak iddia listesini kanıt alır | olcum (guvenlik); belge (anayasa) |
| K6.ortak.metadata | C'de K3.C.magaza; T'de K4.T.annotation | PASS | C, T | Metadata kontrolü ad ve tool tanımları üzerinde koşar | olcum |
| K6.ortak.olcum | K5.event | PASS | ortak | Ölçüm hazırlığı event akışı olmadan anlamsızdır (yapı taslağı: K9 → K6.olcum zinciri) | olcum |
| K6.T.listeleme | K4.T.annotation | PASS | T | Dizin incelemesi annotation ister | olcum |
| K7.C.indirme, K7.T.baglanti | K5.event | PASS | C, T | Yapı taslağı: K7.C → K5.event; T'de aktif bağlantı tool_call'dan sayılır | olcum |
| K7.C.rpd | K5.event, K6.ortak.olcum | PASS | C | Gelir ve indirme aynı pencereyle, doğrulanmış kaynaktan | olcum |
| K7.B.aktivasyon | K5.event, K5.B.aktivasyon | PASS | B | Oran, tanımı yazılı ve akan event'ten | olcum; belge (tanım) |
| K7.T.basvuru | K6.T.listeleme | PASS | T | Başvuru, kontrol listesi yeşil pakete dayanır | olcum |
| K8.C.cpi, K8.C.event, K8.C.d60, K8.C.ltv, K8.B.nrr, K8.B.grr, K8.B.genisleme, K8.B.marj, K8.T.marj, K8.T.checkout | K5.event | PASS | dala göre | Yapı taslağı: K8 → K5.event; birim ekonomi aktivasyon ölçümü olmadan okunamaz | olcum |
| K8.C.cpi, K8.C.d60 | K7.C.rpd | PASS | C | RPD ölçülmeden CPI kıyası yapılamaz | olcum (Mod B'de geçmiş veriyle) |
| K8.B.nrr, K8.B.grr, K8.B.genisleme | K6.ortak.olcum | PASS | B | Stripe kaynağı salt-okuma ya da export şablonuyla doğrulanmış olmalı | olcum |
| K8.T.marj | K6.ortak.olcum, K5.T.hata | PASS | T | Maliyet ve başarılı çağrı ayrımı ölçülmüş olmalı | olcum |
| K8.ortak.butce | K0.butce | PASS | ortak | Harcama F0 tavanlarıyla kıyaslanır | K0 |
| K9.tablo, K9.tazelik | K6.ortak.olcum | PASS | ortak | Yapı taslağı: K9 → K6.olcum | olcum |
| K9P.seri | K8 ölçütleri (`kayit:K8.*`) | kayıt | ortak | Seri yalnız değerlendirilmiş ölçütten kurulur | Kayıt yoksa ilgili K8 ölçütü önce değerlendirilir |
| K9P.puan_karti | K1B.kaynak | PASS | Mod B | Aylık skor F1-B taban çizgisiyle kıyaslanır | K1B |
| K9P.C.ltv_cac | K8.C.d60 | PASS | C | 12 ay oranı D60 kohort ölçümüne dayanır | olcum |

Kapı içi bağımlılıklar (ör. K0.hedef → K0.cikis, K1B zinciri, K3.ortak.guardian → K3.ortak.ses, K5.T.hata → K5.event, K9.tutarlilik → K9.tazelik, K9P.karar → seri, puan_karti, oldur_kriteri) kapı dosyalarının "Bağımlılıklar" bölümündedir.

### H.3 Mod B yeniden giriş ön koşulları

Bölüm 7.8 kuralıyla seçilen faza girmeden önce, o fazın kapısının bağımlı olduğu ölçütlerin kapanışı (geçişli liste) aşağıdadır. K0 ve K1B Mod B'de her zaman koşmuş olduğu için listede yalnız atlanmış olabilecek fazların ölçütleri ön iş olarak yazılır. F2 dışındaki her yeniden girişte ayrıca K2.B_mod.hizli (30 dakikalık hızlı konum kontrolü) koşar.

| Yeniden giriş fazı | Kapı | Ön iş (atlanmış fazlardan) | Karşılama |
|---|---|---|---|
| F1-A (pivot) | K1A | Yok; pivot yeni Mod A hipotezidir | - |
| F2 | K2 | Yok (K0.tk ve K1B.karar hazır) | - |
| F3 | K3 | Yok (K0.marka, K0.butce, K1B.veri_paketi hazır) | - |
| F4 | K4 | K2.ortak.anayasa; C'de K2.ortak.deger | belge |
| F5 | K5 | K4.ortak.sablon; B'de K4.B.pql; T'de K4.T.annotation | belge; T'de olcum |
| F6 | K6 | K5.event, K5.guvenlik; K2.ortak.anayasa; C'de K3.C.magaza; T'de K4.T.annotation; K5.event'in kapanışı (K4.ortak.sablon, B'de K4.B.pql) | olcum (event, güvenlik, metadata, annotation); belge (anayasa, tanımlar) |
| F7 | K7 | K5.event, K6.ortak.olcum; B'de K5.B.aktivasyon; T'de K6.T.listeleme; kapanış: K4 tanımları | olcum; belge (tanımlar) |
| F8 | K8 | K5.event, K6.ortak.olcum; C'de K7.C.rpd; T'de K5.T.hata; kapanış: K4 tanımları | olcum (RPD ve hata oranı geçmiş veriyle ölçülebilir); belge (tanımlar) |
| F9 (bakım ya da ölçek) | K9 | K6.ortak.olcum ve kapanışı K5.event, K4 tanımları | olcum; belge (tanımlar) |

Bölüm 7.8'deki örnekle karşılaştırma: retention boyutu F4'e yeniden girişi seçtiğinde K4 ölçütlerinin hiçbiri event ölçümüne bağlı değildir; K5.event F4'ün ön işi değil, F5'in kapısıdır. Veri altyapısı boyutu 0 ise bu durum F4 hazırlığına "K5.event ön iş adayı" notuyla taşınır ve F5'e kadar zorunlu hale gelmez.

### H.4 Doğrulama

```
1. Kenar listesini çıkar: her ölçütün on_kosul sütunu        → doğrula: her hedef id var (ya da kayit: öneki)
2. Yön kontrolü: hedef kapının omurga sırası ≤ kaynak kapı   → doğrula: ileri yönlü kenar sayısı 0
3. Döngü kontrolü: topolojik sıralama                         → doğrula: sıralama tamamlanır
4. Yeniden giriş kapanışı: H.3 tablosu script'le yeniden üretilir → doğrula: tabloyla aynı
5. Faz kartı uyumu: kartlardaki ek_h_bagimlilik alanları        → doğrula: Ek C.6 eşlemesinden sonra dosyalarla aynı
```

v2 tasarım turu koşusu (14 Ekim 2026): 50 kapılar arası kenar (49 PASS, 1 kayıt) ve 16 kapı içi kenar; ileri yönlü kenar 0, döngü 0; H.3 kapanışları script çıktısıyla aynı.

