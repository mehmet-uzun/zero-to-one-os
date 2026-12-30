<!-- z2o-startup-founder uyum kontrol listesi şablonu (F6.6, store-compliance yöntemi). Her U satırı bir kez yazılır:
durum yesil | kirmizi | uygulanmaz, kanıt ve kontrol tarihi. Uygulanmayan satır gerekçeyle kapanır, boş kalmaz.
Kanıtsız satır yesil olamaz. Tarihli platform kuralları gönderim anında yeniden kontrol edilir. Bu liste hukuki
tavsiye değildir. Köşeli parantezli alanların hepsi doldurulur. -->
# Uyum kontrol listesi: [app slug]

- Tarih: [YYYY-MM-DD] · Dal: [C / B / T, hibritse +H] · Yüzeyler: [ios, android, web, tool]
- Pazarlar: [state.markets]
- Özet: yesil [sayı] · kirmizi [sayı] · uygulanmaz [sayı]
- Konsolda insanın kontrol edeceği satırlar: [U kimlikleri ya da "yok"]
- Not: Bu liste hukuki tavsiye değildir; açık hukuk soruları `legal_review` slot'una gider.

## Kontrol tablosu

| # | Satır | Uygulanır mı | Durum | Kanıt | Kontrol tarihi | Not |
|---|---|---|---|---|---|---|
| U1 | Hesap açan app'te uygulama içinden hesap silme başlatılabiliyor | [evet ya da hayır, gerekçe] | [yesil, kirmizi ya da uygulanmaz] | [ekran kaydı yolu] | [YYYY-MM-DD] | [not] |
| U2 | iOS build güncel zorunlu Xcode ve SDK sürümüyle | [evet ya da hayır, gerekçe] | [durum] | [build bilgisi kaynağı] | [YYYY-MM-DD] | [kaynak tarihi ve etiketi] |
| U3 | Android target API güncel zorunlu seviyede | [evet ya da hayır, gerekçe] | [durum] | [targetSdkVersion kanıtı] | [YYYY-MM-DD] | [kaynak tarihi ve etiketi] |
| U4 | Android 16 KB page size desteği | [evet ya da hayır, gerekçe] | [durum] | [build analizi] | [YYYY-MM-DD] | [not] |
| U5 | Gizlilik beyanları (nutrition label, privacy manifest, data safety) ve canlı gizlilik politikası URL'si | [evet ya da hayır, gerekçe] | [durum] | [beyan görüntüsü yolu ve `curl -D-` çıktısı] | [YYYY-MM-DD] | [not] |
| U6 | KVKK ve GDPR: aydınlatma, açık rıza, yurt dışı aktarım, çocuk verisi | [evet ya da hayır, gerekçe] | [durum] | [privacy_compliance raporu yolu] | [YYYY-MM-DD] | [not] |
| U7 | Abonelik koşulları (otomatik yenileme, iptal yolu, cayma, mesafeli satış) yerel dilde ve incelendi | [evet ya da hayır, gerekçe] | [durum] | [F6/abonelik-hukuku-YYYY-MM-DD.md ve hukuk inceleme notu] | [YYYY-MM-DD] | [not yoksa kirmizi] |
| U8 | Metadata, landing ve kreatifte yasak iddia yok | [evet ya da hayır, gerekçe] | [durum] | [claims_check sonucu ve deterministik kontrol tablosu] | [YYYY-MM-DD] | [bulunan ifadeler ya da "yok"] |
| U9 | AI içerik işaretleme: makine okunur işaret ve görünür etiket | [evet ya da hayır, gerekçe] | [durum] | [kreatif bankası etiket sütunu] | [YYYY-MM-DD] | [not] |
| U10 | Erişilebilirlik: WCAG 2.2 AA test matrisi koşuldu; erişilebilirlik etiketi kararı yazılı | [evet ya da hayır, gerekçe] | [durum] | [F4/a11y-matrisi.md sonuçları] | [YYYY-MM-DD] | [not] |
| U11 | Pazarlamada puan ve yorum kullanımı kurala uygun | [evet ya da hayır, gerekçe] | [durum] | [paywall ve landing görüntüsü] | [YYYY-MM-DD] | [not] |
| U12 | Mağaza kreatif varlıklarında fiyat, teklif, sıralama, ödül, IAP tanıtımı yok | [evet ya da hayır, gerekçe] | [durum] | [varlık listesi] | [YYYY-MM-DD] | [not] |
| U13 | DPA şablonu, alt işleyici listesi, güvenlik sayfası; veri taşınabilirliği yükümlülükleri | [evet ya da hayır, gerekçe] | [durum] | [sayfa URL'leri ve okuma tarihi] | [YYYY-MM-DD] | [B dalı] |
| U14 | Dizin politikaları ve listing'de monetizasyon beyanı | [evet ya da hayır, gerekçe] | [durum] | [listeleme kontrol listesi satır 6] | [YYYY-MM-DD] | [T dalı ya da B entegrasyon] |
| U15 | Güvenlik taraması ve yeni bağımlılık kapısı yeşil; F6'da eklenen kod için tekrar | [evet ya da hayır, gerekçe] | [durum] | [güvenlik raporu yolu] | [YYYY-MM-DD] | [not] |

## Kırmızı satırlar

| # | Eksik | Kapatacak adım ya da sahip | Hedef tarih |
|---|---|---|---|
| [U kimliği] | [eksik kanıt ya da gereklilik] | [adım kimliği ya da slot] | [YYYY-MM-DD] |

## Doğrulanmadı etiketli dayanaklar

- [Birincil olmayan kaynaklı tarihli kurallar ve satır kimlikleri ya da "yok"]
