<!-- z2o-startup-founder şablonu: stres testi ve pre-mortem. F1-A'da çıktı `F1/test-sonucu.md` (adım F1A.3: dal testi + pre-mortem); diğer
fazlarda stress_test slot'unun fallback'i (yalnız pre-mortem bölümü). Dal testinde yalnız app'in dalına ait bölümü doldur, diğerlerini sil;
fallback kullanımında dal testi bölümlerini sil. 3/3 dışı sonuç kendi başına FAIL değildir; karar insanındır. Köşeli parantezli her alanı doldur. -->
# Stres testi: [app adı]

- Tarih: [YYYY-MM-DD] · Dal: [C / B / T] · Faz ve adım: [faz, adım kimliği]

## Dal C: sendability testi

| Soru | Cevap | Kanıt (alıntı, ekran görüntüsü, link) |
|---|---|---|
| 1. Tek cümlede anlatılabiliyor mu? | [evet / hayır] | [kanıt] |
| 2. Tek ekran görüntüsüyle paylaşılabiliyor mu? | [evet / hayır] | [en az 5 hedef persona tepkisi] |
| 3. Arkadaşına gönderirken utanır mı, "bak bu çok biz" mi der? | [evet / hayır] | [en az 5 hedef persona tepkisi] |

## Dal B: Day One testi

| Soru | Cevap | Plan ya da kanıt linki |
|---|---|---|
| 1. AI asistanının alıntılayabileceği sayfa planı var mı? | [evet / hayır] | [kanıt] |
| 2. Review sitelerinde profil ve ilk 10 review planı var mı? | [evet / hayır] | [kanıt] |
| 3. Ekonomik alıcıya iş sonucu tek cümlede söylenebiliyor mu? | [evet / hayır] | [cümle] |

## Dal T: tool-first testi

| Soru | Cevap | Kanıt |
|---|---|---|
| 1. Ürün bir aksiyon ya da veri kaynağı mı? | [evet / hayır] | [kanıt] |
| 2. Kullanıcı zaten başka bir host'ta mı çalışıyor? | [evet / hayır] | [kanıt] |
| 3. ICP geliştirici ya da bilgi çalışanı mı? | [evet / hayır] | [kanıt] |

3/3 değilse yüzey testi sonucu ve F0 yeniden koşma kararı: [sonuç ya da n/a]

## Pre-mortem

Varsayım: [tarih] itibarıyla bu ürün ya da plan başarısız oldu. En olası nedenler:

| # | Başarısızlık hikayesi | Olasılık (düşük, orta, yüksek) | Erken sinyal | Önleme ya da test | Kill kriteriyle bağı |
|---|---|---|---|---|---|
| 1 | [hikaye] | [olasılık] | [sinyal] | [önlem] | [kriter numarası ya da yok] |

## Sonuç

[Kaç soru evet, hangi kanıt eksik, kapı paketine hangi CONCERNS girmeli.]
