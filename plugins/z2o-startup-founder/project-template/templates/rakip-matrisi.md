<!-- z2o-startup-founder şablonu: rakip matrisi ve konsantrasyon testi, çıktı `F1/rakip-matrisi.md` (adım F1A.2; fallback en fazla 4 rakip).
Her sinyal satırında değer, kaynak linki ve tarih zorunlu. Sezgisel eşiğin aşılması kendi başına durdur değildir; kapı paketine CONCERNS
olarak girer. Yalnız app'in dalına ait sinyal bölümünü doldur, diğer dal bölümlerini sil. Ücretli veri yalnız budget.py ve kullanıcı onayından sonra. -->
# Rakip matrisi: [app adı]

- Tarih: [YYYY-MM-DD] · Dal: [C / B / T] · Rigor: [minimal / standard / full]

## Konsantrasyon testi: ortak sinyaller

| Sinyal | Eşik | Değer | Kaynak | Tarih | Okuma |
|---|---|---|---|---|---|
| Üst yüzde 10'un gelir payı | yüzde 80 üstü | [değer] | [link] | [YYYY-MM-DD] | [aynı hisle girme / girilebilir] |
| Son 12 ayda yeni app sayısı | kategori büyüklüğünün yüzde 30'u üstü (sezgisel) | [değer] | [link] | [YYYY-MM-DD] | [okuma] |
| Tek büyük kazanan, gerçek ikinci yok | evet / hayır (sezgisel) | [değer] | [link] | [YYYY-MM-DD] | [okuma] |
| Üst 5'in yorumlarında tekrarlanan şikayet | 100+ kullanıcı aynı temada (sezgisel) | [tema ve sayı] | [link] | [YYYY-MM-DD] | [okuma] |

## Dal C sinyalleri

| Sinyal | Değer | Kaynak | Tarih |
|---|---|---|---|
| Mağaza arama sırası ve puanlar | [değer] | [link] | [YYYY-MM-DD] |
| İkinci mağaza sinyalleri (elle) | [değer] | [link] | [YYYY-MM-DD] |

## Dal B sinyalleri

| Sinyal | Ölçüm | Değer | Kaynak | Tarih |
|---|---|---|---|---|
| AI cevaplarında geçen vendor sayısı | 5 kategori sorgusu x 4 asistan | [değer] | [sorgu dosyası] | [YYYY-MM-DD] |
| Review sitesi derinliği | kategori ilk 5'in review sayısı | [değer] | [link] | [YYYY-MM-DD] |
| Alternatif ve karşılaştırma içeriği | lider alternatifleri ve vs sorguları | [değer] | [link] | [YYYY-MM-DD] |

## Dal T sinyalleri

| Sinyal | Ölçüm | Değer | Kaynak | Tarih |
|---|---|---|---|---|
| Aynı işi yapan listeleme sayısı | dizinler, MCP registry, host marketplace | [değer] | [link] | [YYYY-MM-DD] |
| Verified etiketli rakip | var / yok | [değer] | [link] | [YYYY-MM-DD] |
| Host'un yerleşik özelliği | evet / hayır | [değer] | [link] | [YYYY-MM-DD] |

## Rakipler

| Rakip | Konum ve vaat | Fiyat ve birim | Güçlü yan | Zayıf yan (yorum temaları) | Kaynak |
|---|---|---|---|---|---|
| [rakip 1] | [vaat] | [fiyat] | [güçlü] | [zayıf] | [link, tarih] |

## Sonuç

[İki ya da üç cümle: pazar ne kadar yoğun, boşluk nerede, hangi sinyal kapı paketine CONCERNS olarak girmeli.]
