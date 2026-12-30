<!-- z2o-startup-founder şablonu: teknik sağlık, platform zorunlulukları ve risk kaydı. F1-B'de çıktı `F1/teknik-kontrol.md` (adım F1B.4).
Eşik ve tarihleri her koşuda birincil kaynaktan yeniden kontrol et. Güncelleme çıkarmayı engelleyen zorunluluk ya da mağaza reddi doğuran
bulgu "bloklayıcı" işaretlenir ve yeniden giriş istisnasını tetikler. Bu fazda düzeltme yapılmaz. Köşeli parantezli her alanı doldur. -->
# Teknik kontrol ve risk kaydı: [app adı]

- Tarih: [YYYY-MM-DD] · Dal: [C / B / T] · Yüzeyler: [ios, android, web, tool] · Pencere: son 28 gün

## Platform zorunlulukları ve teknik eşikler

| Kontrol | Eşik ya da son tarih | Ölçülen | Kaynak dosya ya da link | Sonuç (tamam, risk, bloklayıcı, n/a) |
|---|---|---|---|---|
| Mağaza crash ve ANR oranı (genel ve cihaz modeli başına) | [eşik] | [değer] | [kaynak] | [sonuç] |
| Emerging issue (7 günü geçen sorun) | var / yok | [değer] | [kaynak] | [sonuç] |
| Mağaza SDK ve target API zorunluluğu | [tarih] | [son build] | [kaynak] | [sonuç] |
| Sayfa boyutu, bellek ve DEX kuralları | [tarih] | [durum] | [kaynak] | [sonuç] |
| Crash-free oturum | [peer ya da bant] | [değer] | [kaynak] | [sonuç] |
| Hang oranı (trend ve peer, mutlak eşik yok) | trend | [değer] | [kaynak] | [sonuç] |
| Core Web Vitals P75 (web yüzeyi) | LCP 2,5 s, INP 200 ms, CLS 0,1 | [değer] | [kaynak] | [sonuç] |
| Uygulama içinden hesap silme | zorunlu (hesap açılıyorsa) | [var / yok] | [kaynak] | [sonuç] |
| Privacy manifest gerekçeleri | zorunlu | [durum] | [kaynak] | [sonuç] |
| Yaş derecelendirme anketi | cevaplı | [durum] | [kaynak] | [sonuç] |
| Mobil güvenlik seviye 1 (sağlık, finans, çocuk verisinde seviye 2) | açık bulgu yok | [durum] | [kaynak] | [sonuç] |
| T: gecikme ve tool hata oranı | kendi 4 haftalık trendi | [değer] | [kaynak] | [sonuç] |

## Risk kaydı

| Kimlik | Risk | Olasılık | Etki | Kanıt | Bloklayıcı mı | Öneri ve faz | Sahibi |
|---|---|---|---|---|---|---|---|
| [R1] | [risk] | [düşük, orta, yüksek] | [düşük, orta, yüksek] | [kaynak] | [evet / hayır] | [öneri ve faz] | [rol] |

## Özet

- Bloklayıcı bulgular: [liste ya da yok]
- Teknik sağlık (boyut 9) ve güvenlik (boyut 10) için puan önerisi: [puan ve gerekçe]
- Maliyet onayı gereken taramalar: [liste ya da yok]
