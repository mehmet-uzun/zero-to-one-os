<!-- z2o-startup-founder haftalık KPI (Pazartesi) tablosu şablonu (F9.3, kpi-report yöntemi). Değerler yalnız
`metrics.py compute --app <app> --week <YYYY-Www>` çıktısından ve haftanın export'larından gelir; tahmin yazılmaz,
eksik değer "veri yok" ve nedeniyle yazılır. Satır sırası metrik sözlüğündeki dal bloğunun sırasıdır. Haftanın tek
düşüşünü bu dosya seçmez (F9.4). Köşeli parantezli alanların hepsi doldurulur. -->
# Pazartesi tablosu: [app slug] [YYYY-Www]

- Dal bloğu: [C / B / T / hibrit: B + C] · Pencere: [YYYY-MM-DD] ile [YYYY-MM-DD] · Saat dilimi hizalaması: [satır]
- MANIFEST kontrolü: [`metrics.py manifest-check` sonucu: exit 0 ya da sorun satırları]
- Hazırlayan: [kademe] · Kaynak çıktı: [_slot dosyası yolu]

## Metrikler

| Metrik | Değer | Geçen hafta | Değişim | Hedef (üst yarı) | Kaynak | Güven | Not |
|---|---|---|---|---|---|---|---|
| [metrik kimliği] | [sayı ya da "veri yok"] | [sayı ya da "veri yok"] | [fark] | [hedef ya da "dogrulanmadi"] | [export dosyası ya da degerler.csv] | [normal ya da olcum guveni dusuk] | [veri yok nedeni ya da not] |

## Tazelik

| Kaynak | Son veri tarihi | 7 gün içinde mi |
|---|---|---|
| [kaynak] | [YYYY-MM-DD] | [evet ya da hayır] |

## Tutarlılık çiftleri

| Çift | a | b | Fark `abs(a - b) / max(a, b)` | Pencere ve saat dilimi | %10 üstü mü | Açılan ölçüm işi |
|---|---|---|---|---|---|---|
| [çift adı] | [değer ve kaynak] | [değer ve kaynak] | [oran] | [pencere] | [evet ya da hayır] | [experiments.json kimliği ya da "yok"] |

## Düşüş adayları

| Aday düşüş | Tablo değeri | Dal düşüş tablosundaki olası neden | Yorum %30 kuralı |
|---|---|---|---|
| [huni adımı] | [değer] | [neden] | [tetiklendi ya da tetiklenmedi] |

## Notlar

- [Veri yok satırlarının özeti, ölçüm güveni düşük satırlar ya da "yok"]
