<!-- z2o-startup-founder PRD şablonu (F4H.1, F4H.6; slot requirements_spec). Üç ayrı bölüm: gereksinimler, tasarım, görevler.
Her kabul ölçütü beş EARS kalıbından biriyle yazılır. Kapsam aktivasyona kadar olan yol ve tek core action'dır; geri
kalan özellik Sonraki listesine gider. PRD ürün anayasasına karşı kontrol edilir. F5 bu dosyadaki ölçütlerden
features.json türetir; PRD'de olmayan ölçüt F5'te eklenmez. Köşeli parantezli alanların hepsi doldurulur; dala
uymayan bölüm silinir. -->
# PRD: [app adı]

- Tarih: [YYYY-MM-DD] · Faz: F4 · Kapı: K4 · Dal: [C / B / T] · Mod: [A / B] · Durum: [taslak / onay_bekliyor / onayli]

## Özet

- Tek cümle değer önerisi (F2): [cümle]
- Core action: [tek eylem]
- Kapsam: aktivasyona kadar olan yol ve core action; aktivasyon event'i: [F4/aktivasyon.md'deki ad, birebir]
- Mod B ise kaynak: [koddan çıkarılan mevcut davranış PRD'si yolu ve bağlı teşhis bulguları; Mod A'da "uygulanmaz"]

## 1. Gereksinimler

EARS kalıpları: her zaman (Sistem ... yapmalı), olay (... olduğunda sistem ... yapmalı), durum (... sürdükçe sistem
... yapmalı), istenmeyen (... olursa sistem ... yapmalı), seçenek (... varsa sistem ... yapmalı).

| Kimlik | Kalıp | Kabul ölçütü (EARS) | Kaynak (F2, F3, teşhis bulgusu ya da yorum teması) | Öncelik |
|---|---|---|---|---|
| R1 | [her zaman / olay / durum / istenmeyen / seçenek] | [ölçüt] | [kaynak] | [P0 / P1] |

### Sonraki (kapsam dışı)

- [özellik ve neden şimdi değil]

### Anayasa kontrolü

| Konu | Kural (F2/anayasa.md) | PRD ve ekran metninde durum |
|---|---|---|
| Yasak iddialar | [kural] | [temiz / bulgu ve düzeltme] |
| Gizlilik ilkeleri | [kural] | [temiz / bulgu ve düzeltme] |
| Fiyat ilkeleri | [kural] | [temiz / bulgu ve düzeltme] |

## 2. Tasarım

- Akış: [onboarding'den aktivasyona adımlar; F4/onboarding.md ve F4/aha-ttv.md bağlantısı]
- Ekranlar ve durumlar (boş, yükleniyor, hata, başarı): [liste]
- Veri: [varlıklar ve alanlar; kişisel veri işaretli]
- Silinen sürtünme adımı (F4H.6): [hangi adım silindi ya da makineye verildi, neyle değişti]

### Dal C

- Paywall yeri: [ekran ve an; F2/monetizasyon-hipotezi.md ile tutarlı]
- Aha ekranı metni ve görseli: [metin; görsel brifi]
- Retention mekaniği: [F4/retention-mekanikleri.md bağlantısı ve tetik event'i]

### Dal B

| Rol | Görür | Yapar | Faturalar |
|---|---|---|---|
| [kullanıcı / admin / faturalayan] | [bölümler] | [eylemler] | [evet / hayır] |

- Workspace modeli: [tek ya da çoklu workspace, davet ve paylaşım]
- Entegrasyonlar (kurulum sırasıyla): [liste ve neden bağlanıyor]
- Aktivasyon ve PQL tanımı: [tanımlar; event adları F5 event şemasıyla birebir]
- Denetim kaydı ihtiyacı: [var / yok ve kapsam]

### Dal T

| Tool | Tek cümle amaç | Girdi şeması | readOnlyHint / destructiveHint | Ne zaman çağrılmaz |
|---|---|---|---|---|
| [fiil_nesne] | [amaç] | [alanlar] | [hint] | [durum] |

- Hata semantiği: [durum, mesaj, yeniden denenebilir mi]
- Kimlik doğrulama: [OAuth gerekli mi, kapsamlar]
- Birincil çağıran: [insan / agent]

## 3. Görevler (F5'e devir)

| Görev | Bağlı ölçüt | Kanıt komutu ya da testi |
|---|---|---|
| T1 | [R kimliği] | [uçtan uca test ya da komut] |

## Açık noktalar

- [yoksa "yok"]

## Bağlı kapı ölçütleri

- K4.ortak.ears: PRD kabul ölçütlerinin tamamı EARS kalıbında
- K4.ortak.sablon: v1 §14.3 ürün alanları dolu (navigasyon, onboarding adımları, aha, milestone event adı, silinen adım, ≥ 5 reframe)
- K4.ortak.anayasa: PRD ve ekran metinleri ürün anayasasına uygun
- K4.B.pql: Aktivasyon ve PQL tanımı yazılı, event adları 11.8 ile birebir
- K4.T.annotation: Her tool'da title ve readOnlyHint ya da destructiveHint; listeleme limitleri içinde
