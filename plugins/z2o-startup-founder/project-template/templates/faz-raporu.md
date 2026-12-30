<!-- z2o-startup-founder faz raporu şablonu (F7.8 lansman raporu; report_writing slot'unun fallback'i, F9.9 ve F9.12'de
destek). Rapor kapı paketine girdi olur, kapı kararının yerine geçmez; ölçüt metni yalnız kapı dosyasındadır.
Sayılar yalnız Pazartesi tablosundan ya da export'tan gelir, her sayı kaynağıyla yazılır. Köşeli parantezli
alanların hepsi doldurulur. -->
# Faz raporu: [app slug] [faz] ([YYYY-MM-DD])

- Dal: [C / B / T] · Mod: [A / B] · Rapor dönemi: [YYYY-MM-DD] ile [YYYY-MM-DD]
- İlgili kapı: [K kimliği] · Kapı dosyası: [.appbuilder/gates/K?.yaml yolu]

## Özet

[İki ya da üç cümle: ne yapıldı, sonuç ne, kararı en çok ne etkiliyor.]

## Yapılanlar

| Adım | Çıktı | Durum | Not |
|---|---|---|---|
| [adım kimliği] | [dosya yolu] | [tamam, eksik ya da uygulanmaz] | [not] |

## Ölçümler

| Metrik | Değer | Hedef | Kaynak (Pazartesi tablosu ya da export) | Kanıt etiketi |
|---|---|---|---|---|
| [metrik] | [değer ya da "veri yok"] | [hedef] | [dosya yolu] | [doğrulandı ya da doğrulanmadı] |

## Yayın ve onay kaydı

| Paket | Kapı | Onay kimliği | Yayın ya da işlem tarihi | Salt-okuma doğrulama |
|---|---|---|---|---|
| [paket kimliği] | [G1, G2 ya da AA] | [approvals[] kimliği] | [YYYY-MM-DD] | [doğrulama dosyası ya da "bekliyor"] |

## Ne işe yaradı, ne yaramadı

- İşe yarayan: [kanıtlı madde]
- Yaramayan: [kanıtlı madde]
- Belirsiz: [veri yetersiz madde]

## Riskler ve açık noktalar

- [Risk, sahibi ve sonraki adım ya da "yok"]

## Kapıya öneri

- Önerilen sonuç: [gec / netlestir / durdur] ve gerekçe: [kısa gerekçe]
- Netleştir ise önerilen rework adımları: [adım kimlikleri ya da "yok"]
- Not: Kararı insan verir; bu öneri karar değildir.
