<!-- z2o-startup-founder mimari karar şablonu (F5.1, slot architecture; çıktı F5/mimari.md). Dosya bir özet tablo ve karar
başına bir ADR bloğu taşır; ADR bloğu her karar için tekrarlanır. Her kararda seçenekler, karar, sonuçlar ve geri
dönüş maliyeti yazılır. Fiyat, sürüm ve platform şartları okuma tarihiyle ve kaynak linkiyle yazılır. Dala uymayan
satır silinir; köşeli parantezli alanların hepsi doldurulur. -->
# Mimari ve kararlar: [app adı]

- Tarih: [YYYY-MM-DD] · Faz: F5 · Kapı: K5 · Dal: [C / B / T] · Mod: [A / B] · Durum: [taslak / onay_bekliyor / onayli]
- Girdiler: F4/prd.md, F4/aktivasyon.md, F2/anayasa.md, F2/monetizasyon-hipotezi.md, F3/marka-platformu.md

## Özet

| Konu | Karar | ADR |
|---|---|---|
| Yüzey ve ilk platform | [karar] | [ADR-1] |
| Stack | [karar] | [ADR-2] |
| Backend ve senkron (local-first) | [karar] | [ADR-3] |
| AI yönlendirme (cihaz, ucuz, orta, üst katman) | [karar] | [ADR-4] |
| Core action servisi ve agentic adaptörler (App Intent, AppFunction, MCP tool) | [karar] | [ADR-5] |
| Ödeme altyapısı | [karar] | [ADR-6] |
| Analitik, atıf ve gözlemlenebilirlik | [karar] | [ADR-7] |

Kalıcı tanımlayıcılar (F3): bundle ID [değer] · package name [değer] · dizin slug'ı ve paket adları [değer]

## ADR-[numara]: [karar başlığı]

- Durum: [önerildi / kabul / yerine geçildi: ADR numarası]
- Bağlam: [hangi gereksinim ya da kısıt bu kararı istiyor; PRD ölçüt kimlikleri]
- Seçenekler:

| Seçenek | Artı | Eksi | Maliyet (kaynak ve okuma tarihi) |
|---|---|---|---|
| [seçenek] | [artı] | [eksi] | [maliyet] |

- Karar: [seçilen seçenek ve tek cümle gerekçe]
- Sonuçlar: [neyi kolaylaştırır, neyi zorlaştırır; güvenlik ve gizlilik etkisi]
- Geri dönüş maliyeti: [düşük / orta / yüksek ve neden]
- Doğrulama: [kararın tuttuğunu gösterecek test, ölçüm ya da komut]

## Dal notları

- Dal C: [tek platformla başlama gerekçesi; on-device işler; offline deneyim]
- Dal B: [tenant sınırı, rol bazlı erişim, denetim kaydı]
- Dal T: [stateless uzak sunucu, tool başına meter event, host listesi]

## Açık noktalar

- [yoksa "yok"]

## Bağlı kapı ölçütleri

- K5.guvenlik: Güvenlik taraması yeşil: açık high ya da critical yok, secret yok, RLS ya da kural negatif testleri geçti
- K5.bagimlilik: Yeni bağımlılık kapısı yeşil: eklenen her paket kayıt defterinde var, yaş ve indirme kontrolü kayıtlı, insan onaylı
- K5.mimari: Mimari kurallar CI'da zorlanıyor: fitness kontrolü exit 0, kasıtlı ihlal koşusunun log'u kayıtlı, adr_lint temiz
- Enforced by: [kararı zorlayan fitness kuralının adı, örnek AD-1-layers; kararı bir kontrol zorlamıyorsa satır silinir]
