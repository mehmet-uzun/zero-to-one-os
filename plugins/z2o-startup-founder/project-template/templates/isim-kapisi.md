<!-- z2o-startup-founder isim kapısı şablonu (F3.2, slot name_check, yöntem name-gate). Her aday için beş satır yazılır:
sorgu, tarih, sonuç ve kanıt boş kalmaz. Bir adım kırmızıysa aday elenir ve özet tablosunda elendi yazar; satır
silinmez. Beşinci adımı (karakter testi) ana oturum sayar. Ön arama hukuki görüş değildir; her sonuç hukuki anlam
için doğrulanmadı etiketlidir. Köşeli parantezli alanların hepsi doldurulur; dala uymayan satır ve bölüm silinir. -->
# İsim kapısı: [app adı ya da çalışma adı]

- Tarih: [YYYY-MM-DD] · Faz: F3 · Kapı: K3 · Dal: [C / B / T] · Mod: [A / B] · Durum: [taslak / onay_bekliyor / onayli]

- Kanallar (adım 4): [dalın kanalları]
- Hedef pazarlar ve ofisler: [ülke kodları] · [marka ofisleri]
- Konumlandırma cümlesi (F2): [tek cümle]

## Aday özeti

| Aday | Yeşil adım (/5) | Sonuç | Elenme nedeni |
|---|---|---|---|
| [aday 1] | [0-5] | [geçti / elendi / doğrulanmadı] | [adım no ve neden; yoksa "yok"] |

Seçilen ad: [ad; seçilmediyse "yok" ve sonraki adım]

## Beş adım (aday başına beş satır)

| Aday | # | Adım | Sorgu | Tarih | Sonuç | Kanıt |
|---|---|---|---|---|---|---|
| [aday 1] | 1 | Mağaza, kategori ya da dizin araması | [sorgu ve yer] | [YYYY-MM-DD] | [yeşil / kırmızı] | [link ya da dosya; ilk 10 sonuç] |
| [aday 1] | 2 | Trademark ön araması (sınıf 9; B ve T'de 9 ve 42) | [ofis, sınıf, sorgu] | [YYYY-MM-DD] | [yeşil / kırmızı] | [link ya da dosya] |
| [aday 1] | 3 | Domain (.com, .app ya da .ai) | [sorgulanan alan adları] | [YYYY-MM-DD] | [yeşil / kırmızı] | [kayıt sorgusu çıktısı] |
| [aday 1] | 4 | Kullanıcı adları (dalın kanalları) | [kanal ve aranan ad] | [YYYY-MM-DD] | [yeşil / kırmızı] | [profil URL kontrolü] |
| [aday 1] | 5 | Karakter testi | [alan ve sayım] | [YYYY-MM-DD] | [yeşil / kırmızı] | [ana oturum sayımı] |

## Okunurluk testi (32 px, aday başına bir satır)

Ad ya da kelime markası ve ikon taslağı 32 px yükseklikte (uygulama ikonu, sekme ve bildirim boyutu) açık ve koyu zeminde, tek renkte de gösterilir; bir kişi bakar. Beş adımın yerine geçmez ve 5/5 sayımına girmez: sarı sonuç adayı elemez, açık noktalara yazılır. Görsel taslak yoksa satır "doğrulanmadı" kalır.

| Aday | Ad 32 px'te okunuyor mu | İnce çizgi ya da detay kayboluyor mu | Tek renkte ve koyu zeminde çalışıyor mu | Aynı boyutta ilk 3 rakip ikonundan ayırt ediliyor mu | Sonuç | Kanıt |
|---|---|---|---|---|---|---|
| [aday 1] | [evet / hayır] | [hayır / evet: ne] | [evet / hayır] | [evet / hayır: hangisi] | [yeşil / sarı / doğrulanmadı] | [ekran görüntüsü ya da dosya] |

## Dal ayrıntısı

### Dal C (mağaza alanları)

| Alan | Metin | Karakter | Sınır | Yasak ifade kontrolü |
|---|---|---|---|---|
| App Store adı | [metin] | [sayı] | 2-30 | [temiz / bulgu] |
| App Store alt başlığı | [metin] | [sayı] | 30 | [temiz / bulgu] |
| Google Play başlığı | [metin] | [sayı] | 30 | [temiz / bulgu] |

### Dal B (kategori araması)

- Web, yazılım inceleme siteleri ve bir AI asistanı cevabında kategori sorgusu: [sonuç ve karıştırılabilir ürün listesi]
- Profesyonel ağ şirket sayfası adı: [boş / dolu ve kanıt]

### Dal T (dizin alanları)

| Alan | Metin | Karakter | Sınır |
|---|---|---|---|
| Dizin adı | [metin] | [sayı] | 100 |
| Tek satır açıklama | [metin] | [sayı] | 200 |
| Dizin slug'ı (kalıcı) | [slug] | [sayı] | yayından sonra değişmez |
| Kod barındırma organizasyonu ve paket adı (npm ya da PyPI) | [adlar] | | kurulum talimatı değişirse kırılır |

Ad "MCP" ya da "Plugin" içeriyor mu: [hayır]

## Trademark ön kararı

- Başvuru yapılacak mı: [evet / hayır]
- Evetse: ofis [ofis], sınıflar [sınıflar], tutar resmi tarifeden F3.8'de okunur, kova `legal_registration`
- Hayırsa gerekçe: [gerekçe; evetse "uygulanmaz"]

Not: Ön arama yalnız çakışma sinyalidir; tescil edilebilirlik ve başvuru metni için insan ya da vekil incelemesi gerekir (doğrulanmadı).

## Açık noktalar

- [doğrulanamayan adımlar, insan kontrolü gereken noktalar; yoksa "yok"]

## Bağlı kapı ölçütleri

- K3.ortak.isim: Seçilen ad isim kapısında 5/5 yeşil
- K3.C.magaza: App Store adı 2-30, alt başlık ≤ 30; Play başlığı ≤ 30; Play metadata yasak ifadeleri yok
- K3.B.kategori: Ad, kategori aramasında ve review sitelerinde karıştırılabilir bir ürünle çakışmıyor
- K3.T.dizin: Dizin slug'ı, ad (≤ 100), tek satır (≤ 200) yazılı; ad "MCP" ya da "Plugin" içermiyor
