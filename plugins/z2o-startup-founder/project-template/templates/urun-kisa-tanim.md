<!-- z2o-startup-founder şablonu: ürün kısa tanımı, çıktı `F0/urun-kisa-tanim.md` (adım F0.2). Brif değildir; F1-A problem dosyasının girdisidir.
Köşeli parantezli her alanı doldur; uygulanmayan alana gerekçesiyle "n/a" yaz. Kural paketi bölümünü yalnız marka `new` ise ya da
profildeki markanın ses kartı yoksa doldur; aksi halde "n/a (profil ses kartı: yol)" yaz. -->
# Ürün kısa tanımı: [app adı]

- Tarih: [YYYY-MM-DD] · Mod: [A / B] · Marka (`brand.entity`): [profil brands[].id ya da new]

## Tanım

[Tek paragraf: ürün ne yapar, kimin için, kullanıcı onu hangi anda açar ya da çağırır.]

## Bilinenler ve varsayımlar

| Konu | Bilinen | Varsayım (doğrulanmadı) |
|---|---|---|
| Kullanıcı | [bilinen] | [varsayım] |
| An ve tetik | [bilinen] | [varsayım] |
| Ödeme | [bilinen] | [varsayım] |
| Yayındaki ürün (Mod B) | [mağaza, sürüm, yaş] | [varsayım ya da n/a] |

## Kural paketi

- Ses ilkeleri (taslak, F3'te ses kartına genişler): [üç ilke]
- Rakam kaynağı kuralı: [kamu metnindeki rakamlar hangi kaynaktan gelir]
- İlişkilendirilmemesi gereken markalar (profil brands[]): [liste ya da yok]
- Ses kartı onayı: F3'e kadar `brand.voice_card_approved: false`
