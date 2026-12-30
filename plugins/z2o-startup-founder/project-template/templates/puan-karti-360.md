<!-- z2o-startup-founder şablonu: 11 boyutlu teşhis puan kartı, çıktı `F1/teshis-puan-karti.md` (adım F1B.2; aylık yeniden puanlamada F9.8).
Bantlar ve ağırlıklar audit-360 yönteminin referansındadır. Her satır kaynaklı ve tarihlidir; kaynaksız puan yazılmaz. Birincil verisi hiç
olmayan boyut NOT_ASSESSED yazılır (en fazla 2). Dal C'de iki mağaza ayrı sütunda puanlanır ve düşük olan boyut puanıdır.
Köşeli parantezli her alanı doldur; hibrit app iki kart yazar (bireysel C seti, organizasyon B seti). -->
# Teşhis puan kartı: [app adı]

- Dal ve ağırlık seti: [C / B / T] · Pencere: [YYYY-MM-DD ile YYYY-MM-DD] · Okuma tarihi: [YYYY-MM-DD]
- Girdi: `F1/raw/MANIFEST.md`, [diğer F1 dosyaları]

## Puanlar

| # | Boyut | Puan (0-3 ya da NOT_ASSESSED) | Ölçülen değer | Eşik ya da peer | Kaynak dosya | Pencere | Okuma tarihi | Etiket | Not |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Ürün değeri (PMF) | [puan] | [değer] | [eşik] | [dosya] | [pencere] | [YYYY-MM-DD] | [etiket] | [not] |
| 2 | UX ve erişilebilirlik | [puan] | [değer] | [eşik] | [dosya] | [pencere] | [YYYY-MM-DD] | [etiket] | [not] |
| 3 | Onboarding ve aktivasyon | [puan] | [değer] | [eşik] | [dosya] | [pencere] | [YYYY-MM-DD] | [etiket] | [not] |
| 4 | Retention | [puan] | [değer] | [eşik] | [dosya] | [pencere] | [YYYY-MM-DD] | [etiket] | [not] |
| 5 | Monetizasyon | [puan] | [değer] | [eşik] | [dosya] | [pencere] | [YYYY-MM-DD] | [etiket] | [not] |
| 6 | Mağaza ya da listeleme | [puan] | [değer] | [eşik] | [dosya] | [pencere] | [YYYY-MM-DD] | [etiket] | [not] |
| 7 | Edinim | [puan] | [değer] | [eşik] | [dosya] | [pencere] | [YYYY-MM-DD] | [etiket] | [not] |
| 8 | Marka ve iletişim | [puan] | [değer] | [eşik] | [dosya] | [pencere] | [YYYY-MM-DD] | [etiket] | [not] |
| 9 | Teknik sağlık | [puan] | [değer] | [eşik] | [dosya] | [pencere] | [YYYY-MM-DD] | [etiket] | [not] |
| 10 | Güvenlik ve regülasyon | [puan] | [değer] | [eşik] | [dosya] | [pencere] | [YYYY-MM-DD] | [etiket] | [not] |
| 11 | Veri altyapısı | [puan] | [en büyük kaynak farkı] | yüzde 10 üstü = 0 | [dosya] | [pencere] | [YYYY-MM-DD] | [etiket] | [not] |

## Kaynaklar arası fark (boyut 11)

| Çift | Değer a | Değer b | Pencere ve gün sınırı | Fark |
|---|---|---|---|---|
| [kaynak a ile kaynak b] | [a] | [b] | [pencere, saat dilimi] | [yüzde] |

## Ağırlıklı skor

- Değerlendirilen ağırlık toplamı: [sayı] · Ağırlıklı skor (0-100): [sayı] · NOT_ASSESSED boyutlar: [liste ya da yok]
- Skor yalnız trend ve portföy kıyası içindir; karar ve yeniden giriş boyut puanlarıyla çalışır.

## Yeniden giriş adayları (puan 1 ya da altı)

| Boyut | Puan | Ağırlık | Kaynak |
|---|---|---|---|
| [boyut ya da yok] | [puan] | [ağırlık] | [dosya] |
