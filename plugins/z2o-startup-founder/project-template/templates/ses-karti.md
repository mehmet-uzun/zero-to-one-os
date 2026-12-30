<!-- z2o-startup-founder ses kartı şablonu (F3.4, slot brand_voice_card). Kural paketi brand.entity değerinden gelir:
profildeki bir marka kimliğiyse o markanın ses kartı kaynaktır ve burada yalnız app katmanı yazılır; new ise kart bu
dosyada taslak olarak kurulur. Yeni markanın kartı kullanıcı bu oturumda açık cümleyle onaylayana kadar hiçbir yayın
metninde kullanılmaz; onay cümlesi Onay bölümüne birebir yazılır. Örnek metinler ayrı bağlamda ses kontrolünden geçer,
eşik 8/10. Köşeli parantezli alanların hepsi doldurulur; dala uymayan bölüm silinir. -->
# Ses kartı: [marka ya da app adı]

- Tarih: [YYYY-MM-DD] · Faz: F3 · Kapı: K3 · Dal: [C / B / T] · Mod: [A / B] · Durum: [taslak / onay_bekliyor / onayli]

## Kimlik ve kaynak

| Alan | Değer | Kanıt | Etiket |
|---|---|---|---|
| brand.entity | [profil brands[].id ya da new] | state.json | [doğrulandı / doğrulanmadı] |
| Kural paketi | [kural paketi adı] | [kaynak dosya ya da profil anahtarı] | [doğrulandı / doğrulanmadı] |
| Çekirdek ses kaynağı | [profil brands[].voice yolu ya da "bu dosya (yeni marka)"] | [yol] | [doğrulandı / doğrulanmadı] |
| Rakam kuralı | Her rakam kaynak linkiyle; kaynaksız rakam yazılmaz | F2/anayasa.md | [doğrulandı / doğrulanmadı] |
| İlişkilendirilmeyecek markalar | [profilden liste; yoksa "yok"] | [profil brands[]] | [doğrulandı / doğrulanmadı] |

## Çekirdek ses

- Konumlandırma cümlesi (F2): [tek cümle]
- Üç ses sıfatı: [sıfat 1], [sıfat 2], [sıfat 3]
- Üç yasak ifade: [ifade 1], [ifade 2], [ifade 3]
- Anayasadaki yasak iddialar (F2/anayasa.md): [liste; sağlık, kesinlik, garanti iması dahil]

| Bunu yaz | Bunu yazma | Neden |
|---|---|---|
| [örnek cümle] | [örnek cümle] | [kısa gerekçe] |

## Kitle katmanları

Kitle katmanı çekirdek sesin üstüne eklenir, sesi değiştirmez.

| Katman | Kime | Ton ayarı | Kanıt dili |
|---|---|---|---|
| [B2C / B2B / Yatırımcı] | [kitle] | [ayar] | [rakam ve kanıt kuralı] |

## Kanal başına ton

| Kanal | Format | Ton | Örnek açılış |
|---|---|---|---|
| [lansman kanalı] | [format] | [ton] | [tek cümle] |

## Dal ekleri

### Dal C

- Karakter ya da maskot var mı: [hayır / evet ve bağlı retention mekaniği]
- Karakterin kişiliği (push, onboarding ve paywall'da aynı): [üç cümle]

### Dal B

- Kanıt ve sayı dili: [kural; doğrulanmamış performans iddiası yasak ifadelerdedir]

### Dal T

- Tool `title` adlandırma kuralı: [fiil + nesne kuralı ve iki örnek]
- Örnek prompt dili: [kısa, fiil öncelikli, host'un diliyle uyumlu; iki örnek]

## Örnek metinler ve ses kontrolü

| # | Bağlam | Metin | Ses kontrolü puanı (/10) | İnceleme dosyası |
|---|---|---|---|---|
| 1 | [onboarding, push, paywall ya da duyuru] | [metin] | [puan] | [yol] |
| 2 | [bağlam] | [metin] | [puan] | [yol] |
| 3 | [bağlam] | [metin] | [puan] | [yol] |

## Onay

- Gerekli mi: [evet (brand.entity = new) / hayır (mevcut marka kartı)]
- Kullanıcının onay cümlesi (birebir): [cümle; gerekmiyorsa "uygulanmaz"]
- Onaylayan ve tarih: [ad, YYYY-MM-DD; gerekmiyorsa "uygulanmaz"]
- Profil kaydı (F3.11, insan yapar): [brands[].voice yolu; gerekmiyorsa "uygulanmaz"]

## Açık noktalar

- [yoksa "yok"]

## Bağlı kapı ölçütleri

- K3.ortak.ses: Ses kartı brand.entity kural paketine uygun; yeni markada insan onaylı
- K3.ortak.guardian: Ses kartıyla yazılmış örnek metinler ses kontrolü (slot:brand_voice_check) ≥ 8
