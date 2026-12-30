<!-- z2o-startup-founder şablonu: monetizasyon hipotezi ve birim ekonomi, çıktı `F2/monetizasyon-hipotezi.md` (adım F2.5; fallback olarak pricing
ve unit_economics slot'ları). Bu dosya model ve test planı seçer, fiyatı kesinleştirmez; fiyat değişikliği her zaman sorulur.
Her rakam link ve kanıt etiketiyle. Hibrit app iki blok yazar (bireysel huni ve organizasyon hunisi). Köşeli parantezli her alanı doldur. -->
# Monetizasyon hipotezi: [app adı]

- Tarih: [YYYY-MM-DD] · Dal: [C / B / T] · Hibrit: [evet / hayır] · state `product.monetization`: [liste]

## Hipotez alanları

| Alan | İçerik |
|---|---|
| Model | [iap-sub, hybrid-credit, web-sub, seat+usage, usage, outcome-addon; tutarlılık kontrolü sonucu] |
| Giriş modeli | [trial, freemium, reverse trial, ücretsiz katman ve credit; kartlı mı] |
| Birim ve fiyat noktası | [para birimi, bölge, aylık ve yıllık] |
| Ödeme anı | [değer önerisindeki ödeme anı] |
| Beklenen dönüşüm | [aralık, link, etiket] |
| Test | [ilk deney: hipotez, metrik, minimum örneklem, süre] |
| Kill eşiği | [hangi sonuçta model değişir] |
| Platform kesintisi | [mağaza, marketplace ya da dizin komisyonu varsayımı ve kaynağı] |

## Birim ekonomi (ödeme başına, bölge başına)

| Satır | [bölge 1] | [bölge 2] | Kaynak |
|---|---|---|---|
| Liste fiyatı | [tutar] | [tutar] | [kaynak] |
| Vergi (KDV ya da satış vergisi) | [tutar] | [tutar] | [kaynak] |
| Platform kesintisi | [tutar] | [tutar] | [kaynak] |
| Ödeme ve altyapı maliyeti | [tutar] | [tutar] | [kaynak] |
| AI ve çıkarım maliyeti | [tutar] | [tutar] | [kaynak] |
| Net gelir | [tutar] | [tutar] | [hesap] |
| Brüt marj | [yüzde] | [yüzde] | [hesap] |

## Uyarılar

- AI ürünü ve aylık 50 USD altı ise test edilecek seçenek: [yıllık plan / ekip katmanı / upmarket / n/a]
- Brüt marj yüzde 50 altı ise credit ya da usage katmanı: [plan ya da n/a]
- Mevcut abonelere dokunan değişiklik (Mod B): [yok ya da F9 deneyi olarak plan]
