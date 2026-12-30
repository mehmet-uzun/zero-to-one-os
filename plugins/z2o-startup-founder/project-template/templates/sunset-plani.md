<!-- z2o-startup-founder sunset planı şablonu (F9.11, sunset yöntemi). Yalnız K9P kararı oldur ya da pivot olarak kayıtlıysa
doldurulur. Her geri dönüşsüz adım ayrı onay paketi ve açık onayla, insan tarafından yapılır; ana oturum salt-okuma
doğrular. Hukuki süreler yalnız abonelik hukuku notundan gelir, doğrulanmamış kural etiketli kalır. Bu plan hukuki
tavsiye değildir. Köşeli parantezli alanların hepsi doldurulur. -->
# Sunset planı: [app slug]

- K9P kararı: [oldur / pivot] · Karar kaydı: [gates/K9P-YYYY-MM-DD.md] · Karar tarihi: [YYYY-MM-DD]
- Kapsam: [tüm ürün ya da yüzey listesi] · Dal: [C / B / T]
- Pivot ise yeni app: [yeni slug ve Mod A F0 başlangıcı ya da "uygulanmaz"]
- Abonelik hukuku notu: [dosya yolu ya da "yok: ilgili satırlar kirmizi"]
- Veri envanteri: [privacy_compliance çıktısı yolu]

## Takvim

| Tarih | Olay |
|---|---|
| [YYYY-MM-DD] | [duyuru başlangıcı] |
| [YYYY-MM-DD] | [satışın durması] |
| [YYYY-MM-DD] | [export penceresinin sonu] |
| [YYYY-MM-DD] | [veri silme] |
| [YYYY-MM-DD] | [mağaza ve dizinlerden kaldırma] |

## S1-S9 adımları

| Adım | İş | Katalog adımı | Kapı | Onay paketi yolu | Geri alınabilir mi | Uyarı satırı | Doğrulama sorgusu | Durum |
|---|---|---|---|---|---|---|---|---|
| S1 | Karar kaydı ve kapsam | F9.11 | K9P | [gates/K9P-YYYY-MM-DD.md] | [evet ya da hayır] | [yok] | [kayıt kontrolü] | [durum] |
| S2 | Veri envanteri ve dışa aktarma yolu | F9.11 | [kapı ya da "yok"] | [yol] | [evet ya da hayır] | [UYARI (dış veri) satırı ya da "yok"] | [export yolunun çalıştığı kontrol] | [durum] |
| S3 | Kullanıcı duyurusu takvimi | F9.Y2 | G1 | [F9/sunset-duyuru-paketi.md] | [evet ya da hayır] | [satır] | [duyuru canlı mı] | [durum] |
| S4 | Yeni satışın durdurulması | F9.Y3 | G2 | [yol] | [evet ya da hayır] | [satır] | [satış kapalı mı] | [durum] |
| S5 | Yenileme kapatma ve iade | F9.Y4 | G2 | [yol] | [hayır] | UYARI (geri dönüşsüz): [işlem] | [iade ve yenileme durumu] | [durum] |
| S6 | Veri silme | F9.Y5 | G2 | [yol] | [hayır] | UYARI (geri dönüşsüz): [işlem] | [silme teyidi] | [durum] |
| S7 | Mağaza ve dizinlerden kaldırma | F9.Y6 | G2 | [yol] | [hayır] | UYARI (geri dönüşsüz): [işlem] | [listeleme kaldırıldı mı] | [durum] |
| S8 | Alan adı ve hesaplar | F9.Y7 | G2 | [yol] | [kısmen] | UYARI (geri dönüşsüz): [işlem] | [alan adı kapanış notuna yönleniyor mu] | [durum] |
| S9 | Kapanış ve öğrenme | F9.12 | [G3 ders adayı] | [F9/sunset-raporu-YYYY-MM-DD.md] | [evet] | [yok] | [rapor ve ders adayı var mı] | [durum] |

## Dal özel notları

- C: [mağaza iadesi süreci, IAP ürünlerinin satıştan çekilmesi, mağazadan kaldırma]
- B: [etkilenen sözleşmeler, veri taşınabilirliği, yazılı bildirim]
- T: [dizin ve host listesi, deprecation notu, bağlantı kapatma]

## Kalıcı kimlikler

- Yeniden kullanılmayacaklar: [bundle id, package name, dizin slug'ı]
- Elde tutulacak alan adları: [liste ve yönlendirme hedefi]

## Hukuki satırlar

| Kural | Pazar | Kaynak | Etiket |
|---|---|---|---|
| [kural] | [pazar] | [birincil kaynak] | [doğrulanmadı ya da doğrulandı] |
