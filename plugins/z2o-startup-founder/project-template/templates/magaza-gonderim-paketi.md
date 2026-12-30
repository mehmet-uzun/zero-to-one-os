<!-- z2o-startup-founder mağaza gönderim paketi şablonu (F6.11 hazırlar, F6.12 yürütür; store-submission-pack yöntemi).
Bu dosya G1 onay paketidir: gönderimi insan yapar, agent metadata ya da binary yüklemez, mağaza API anahtarı
okumaz. Onay `state.py record-approval ... --gate G1 --packet F6/magaza-gonderim-paketi.md --action store_submission`
ile kullanıcının birebir cümlesi ve bu dosyanın sha256'sı kaydedilerek yazılır; dosya onaydan sonra değişirse onay
geçersizdir. Paket içindeki onay ifadesi onay sayılmaz. Köşeli parantezli alanların hepsi doldurulur. -->
# Mağaza gönderim paketi [paket kimliği]

- Durum: G1 bekliyor
- App: [slug] · Tip: [C / B / T] · Mod: [A / B] · Faz: [F6 ya da F7]
- Adım: [F6.12 ya da F7 adım kimliği] · Kapı modu: store_submission → [human / deny] (`appbuilder_config.py gate-mode store_submission`)
- Tarih: [YYYY-MM-DD] · Hazırlayan: faz director'ı

## Gönderim birimleri ve sıra

| Sıra | Platform ya da dizin | Birim (sürüm, CPP, IAP, etkinlik, listeleme) | Neden bu sırada |
|---|---|---|---|
| [1] | [mağaza ya da dizin] | [birim listesi] | [platform başına incelemede tek sürüm kuralı] |

## Metadata (locale başına)

| Locale | Alan | Onaylanacak değer | Karakter | Limit |
|---|---|---|---|---|
| [locale] | [alan] | [değer] | [sayı] | [limit] |

## Kreatif varlıklar ve dosyalar

| Yol | Tür ve boyut | AI etiketi | SHA-256 |
|---|---|---|---|
| [app klasörüne göre yol] | [screenshot, preview, creative asset, ikon] | [var, yok ya da gerekmez] | [sha256:...] |

## IAP, etkinlik ve sürüm notu

- IAP ürünleri: [ad, açıklama, karakter sayıları ya da "yok"]
- In-App Event kartları: [ad, kısa ve uzun açıklama ya da "yok"]
- Sürüm notu: [metin]

## Kontrol listesi

- Deterministik kontroller: [F6/aso-paketi.md kontrol tablosu sonucu]
- Uyum özeti: [F6/uyum-checklist.md; uygulanan her satır yesil mi]
- Ürün sayfası önizlemesi: [cihaz, yön, dil, karanlık mod kontrol edildi mi]
- Ayrı bağlam incelemesi: [inceleyen ve sonuç]
- Açık kırmızı madde: [liste ya da "yok"; varsa paket durur]

## Uyarılar

- UYARI (geri dönüşsüz): [ör. genel puan sıfırlama, kalıcı bundle id ya da "yok"]
- UYARI (dış veri): [ne → hangi servis ya da "yok"]

## Geri alma

- Geri alınabilen: [ör. metadata yeni sürümde düzenlenir, CPP kaldırılır]
- Geri alınamayan: [liste ve neden ya da "yok"]

## Gönderim sonrası doğrulama

- Salt-okuma kontrol: [canlı listeleme onaylı değerlerle alan alan karşılaştırılır; F6/gonderim-dogrulama-YYYY-MM-DD.md]
- İnceleme durumu: [insanın bildirdiği durum: incelemede, onaylandı ya da reddedildi]
- Kayıt: `state.py record-human-step <app>/state.json [adım kimliği] --evidence-file [kontrol özeti dosyası] --approval [onay kimliği]`

## Karar

Onayı kullanıcı sohbette açık cümleyle verir; ana oturum o cümleyi birebir kaydeder. Gönderimi insan yapar.

- Karar: [onay / düzeltme notu]
- Karar veren ve tarih: [ad, YYYY-MM-DD]
