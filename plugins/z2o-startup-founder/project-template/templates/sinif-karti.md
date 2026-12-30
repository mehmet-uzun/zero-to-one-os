<!-- z2o-startup-founder şablonu: F0 sınıflandırma kartı, çıktı `F0/00-sinif.md` (adım F0.5; F0.1, F0.4, F0.6 bölümleri de buraya yazılır).
Her cevap önce state.json'a, gerekçesi bu dosyaya yazılır. Sorular kapalı uçludur; seçimi kullanıcı yapar, director yalnız önerir.
Köşeli parantezli her alanı doldur; uygulanmayan alana gerekçesiyle "n/a" yaz. Mod A'da G0 bölümüne "n/a (Mod A)" yaz. -->
# Sınıflandırma kartı: [app adı] (`[slug]`)

- Tarih: [YYYY-MM-DD] · Mod: [A / B] · Rigor: [minimal / standard / full]
- Sınıflandırmayı öneren: appb-product-director · Seçen: kullanıcı

## Tanım

[Tek paragraf: ne, kim için, hangi an. `F0/urun-kisa-tanim.md` ile aynı özet.]

## Çıkış soruları (veri okunmadan önce)

| Soru | Cevap | Cevap zamanı | Not |
|---|---|---|---|
| exit-check (ad ve yol eşleşmesi) | [eşleşme yok] | [YYYY-MM-DD HH:MM] | [state.py exit-check çıktısı özeti] |
| S1b yalıtılmış kapsam mı | [hayır] | [YYYY-MM-DD HH:MM] | [kullanıcının cevabı] |
| S1 mobil oyun mu | [hayır] | [YYYY-MM-DD HH:MM] | [kullanıcının cevabı] |

İlk dosya okuma ya da G0 sorgusu zamanı: [YYYY-MM-DD HH:MM] (çıkış cevaplarından sonra olmalı).

## Cevaplar

| Soru | Cevap | state.json alanı | Gerekçe |
|---|---|---|---|
| S0 yayında ürün ve export erişimi | [a, b ya da c] | `mode` | [gerekçe] |
| S10 marka sahibi | [profil brands[].id ya da new] | `brand.entity`, `brand.rule_pack` | [kural paketi yolu] |
| data_mode (Mod B) | [manuel / baglanti / n/a] | `data_mode` | [baglanti ise G0 ve G4 notu] |
| S4 değerin teslim yeri | [a, b ya da c] | `product.type`, `product.surfaces`, `product.tool_hosts` | [gerekçe] |
| S2 birincil kullanıcı | [a, b ya da c] | `product.type` ya da `product.persona` | [persona tek cümle] |
| S3 kim öder | [self / org / both] | `product.payer`, `product.hybrid` | [gerekçe] |
| S5 fiyat ya da ACV bandı | [bant] | `product.acv_band`, `product.motion` (aday) | [AI özellikli mi, aylık 50 USD altı mı] |
| S6 mobil yapılmaz 5 soru | [a-e evet sayısı] | `product.surfaces`, `product.surface_rationale` | [mobil gerekçesi ya da n/a] |
| S7 ödeme kanalı | [liste] | `product.monetization` | [gerekçe] |
| S8 kullanım ritmi | [habit / workflow / event] | `product.retention` | [gerekçe] |
| S9 pazar ve dil | [pazarlar; diller] | `markets`, `locales` | [gerekçe] |

## G0 hedef kanıtı (yalnız Mod B)

- Kanıt dosyası: `F0/g0-hedef-kaniti.md` (state.py target-proof yazar)
- App Store kimliği ve lookup sonucu: [trackName, bundleId, sorgu tarihi ya da n/a]
- Play paket adı ve listing sonucu: [sayfa başlığı, HTTP durumu ya da n/a]
- Mağaza hesabı (insan beyanı): [hesap adı, beyan tarihi]
- Repo: [rev-parse, remote, son commit özeti ya da n/a]
- Kullanıcının hedef onayı: [kullanıcının cümlesi, tarih]

## Tutarlılık kontrolü (TK)

`tk_check.py` çıkış kodu: [0 / 1]

| Satır | Sonuç (PASS, FAIL, uyarı) | Yeniden sorulacak soru ya da gerekçe sorusu | Kullanıcının cevabı |
|---|---|---|---|
| [TK satır kimliği] | [sonuç] | [soru] | [cevap ya da n/a] |

## Açılacak kulvarlar

| İş | Koşul | start_after |
|---|---|---|
| [katalog kulvarlar listesinden dala uyan iş] | [koşul] | [kapı ya da faz] |

## Bütçe kova tavanları (K0'da onaylanır)

| Kova | Tavan (USD) | Not |
|---|---|---|
| tooling (aylık, global tavana sayılır) | [sayı, 0 geçerli] | [beklenen kalemler] |
| legal_registration (tek seferlik) | [sayı] | [kalemler] |
| ad_spend (aylık tavan) | [sayı] | [not] |
| ad_spend (haftalık limit) | [sayı] | [not] |

Onaylayan ve tarih: [ad, YYYY-MM-DD]
