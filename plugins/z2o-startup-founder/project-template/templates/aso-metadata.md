<!-- z2o-startup-founder ASO metadata şablonu (F6.1b, F6.2, F6.10). Yalnız product.surfaces ios ya da android içeriyorsa
doldurulur; uygulanmayan bölüm "uygulanmaz" ve gerekçeyle kapanır. Limitler deterministik kontrol edilir (karakter
sayısı her alanın yanında). Keyword seti pazar ve dil başına ayrı araştırılır, çeviri keyword seti sayılmaz.
Gönderimi insan yapar (templates/magaza-gonderim-paketi.md, G1). Köşeli parantezli alanların hepsi doldurulur. -->
# ASO paketi: [app slug]

- Tarih: [YYYY-MM-DD] · Dal: [C / B / T] · Yüzeyler: [ios, android]
- Pazarlar ve locale'ler: [state.markets ve locale listesi]
- Girdiler: [F6/aso-tarama.md, F2/deger-onerisi.md, F2/anayasa.md, F1/yorum-temalari.md (Mod B) ya da "yok"]

## Keyword haritası

| Küme | Keyword'ler | Locale | Yuva (ad, alt başlık, keyword alanı, ek locale) | CPP / CSL | Kaynak ve kanıt etiketi |
|---|---|---|---|---|---|
| [küme adı] | [virgülle keyword'ler] | [locale] | [yuva] | [sayfa kimliği] | [kaynak; doğrulandı ya da doğrulanmadı] |

Kural: bir keyword kombinasyonu yalnız bir özel ürün sayfasına aittir; ad ve alt başlıktaki kelimeler keyword alanında tekrar edilmez; rakip ve marka adı yok.

## App Store metadata (locale başına)

| Locale | Alan | Değer | Karakter | Limit | Sonuç |
|---|---|---|---|---|---|
| [locale] | App name | [değer] | [sayı] | 30 | [geçti ya da kaldı] |
| [locale] | Subtitle | [değer] | [sayı] | 30 | [geçti ya da kaldı] |
| [locale] | Keyword alanı | [virgülle, boşluksuz] | [sayı] | 100 | [geçti ya da kaldı] |
| [locale] | Promotional text | [değer] | [sayı] | 170 | [geçti ya da kaldı] |
| [locale] | Açıklama ilk cümlesi | [değer önerisi cümlesi] | [sayı] | - | [geçti ya da kaldı] |

## Google Play metadata (locale başına)

| Locale | Alan | Değer | Karakter | Limit | Sonuç |
|---|---|---|---|---|---|
| [locale] | Ad | [değer] | [sayı] | 30 | [geçti ya da kaldı] |
| [locale] | Kısa açıklama | [değer] | [sayı] | 80 | [geçti ya da kaldı] |
| [locale] | Uzun açıklama | [dosya yolu ya da metin] | [sayı] | 4000 | [geçti ya da kaldı] |

## Özel ürün sayfaları ve özel mağaza listelemeleri

| Kimlik | Platform | Persona ya da kanal | Keyword kümesi | Deep link hedefi | İlk 3 kare mesajı |
|---|---|---|---|---|---|
| [kimlik] | [ios ya da android] | [persona] | [küme] | [ekran] | [kanca, aha, sosyal kanıt] |

## Kreatif brifi özeti

- Screenshot seti: [cihaz boyutları, kare sayısı, ilk 3 kare sırası]
- Preview videosu: [var ya da yok; ilk 3 saniye sessiz kanca]
- AI etiketi gereken kareler: [liste ya da "yok"]

## In-App Event takvimi (ilk 3 ay)

| Etkinlik | Başlangıç | Bitiş | Tanıtım başlangıcı | Rozet | Bağlı retention mekaniği |
|---|---|---|---|---|---|
| [ad] | [YYYY-MM-DD] | [YYYY-MM-DD] | [YYYY-MM-DD] | [rozet] | [mekanik] |

## Puan istemi anları

| Platform | An | Tetik event'i | Not |
|---|---|---|---|
| ios | [aha, seri ya da büyük sürüm] | [event adı] | [365 günde en çok 3 sistem istemi] |
| android | [an] | [event adı] | [ön filtre sorusu yok] |

## Deterministik kontrol tablosu

| Kontrol | Kapsam | Sonuç | Bulgu |
|---|---|---|---|
| Karakter limitleri | [tüm locale'ler] | [geçti ya da kaldı] | [alan listesi ya da "yok"] |
| Tekrar (ad, alt başlık, keyword alanı) | [locale'ler] | [geçti ya da kaldı] | [kelimeler ya da "yok"] |
| Yasak ifade (sıralama, fiyat promosyonu, program atfı, sağlık, kesinlik) | [alanlar] | [geçti ya da kaldı] | [ifadeler ya da "yok"] |
| Rakip ve marka adı | [alanlar] | [geçti ya da kaldı] | [adlar ya da "yok"] |

## Açık noktalar

- [Doğrulanmadı etiketli dayanaklar, karar bekleyen sorular ya da "yok"]
