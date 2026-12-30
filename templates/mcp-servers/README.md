# Proje Bazlı MCP Sunucu Şablonları

Bu dizin, `zero-to-one-os` reposundan aktarılan mağaza, abonelik, ürün analitiği, hata izleme ve SEO MCP sunucu şablonlarını içerir. Global ortamı şişirmemek için yalnız ilgili projede seçilerek kurulmalıdır.

## Sunucu Kataloğu

| Şablon | Alan | Kullanım Notu |
| :--- | :--- | :--- |
| `app-store-connect` | iOS App Store | Metadata, sürüm ve rapor okuma; yayın/gönderim yalnız açık onayla |
| `revenuecat-mcp` | Mobil abonelik | Gelir ve abonelik metrikleri; önce salt okuma |
| `superwall-mcp` | Paywall / CRO | Paywall konfigürasyonu ve dönüşüm takibi |
| `firebase-mcp` | Firebase / Mobil | Mevcut `firebase` Antigravity eklentisine ek CLI/MCP referansı |
| `google-analytics-mcp` | Ürün analitiği | GA4 metrik okuma (salt okuma) |
| `glitchtip-errors` | Hata izleme | Self-host Sentry/GlitchTip hata taraması |
| `hostinger-mcp` | Hosting / DNS | Yazma, DNS ve ödeme işlemleri her zaman ayrı onaya sunulur |
| `openseo-selfhost` | Teknik SEO | Yerel/self-host SEO tarama hattı |
| `tavily-search` | Web araştırması | Ücretli kredi öncesi `~/.claude/ops/budget.json` kontrol edilir |

## Güvenlik ve Yetki Kuralları

1. **Okuma/yazma ayrımı:** Tüm şablonlar önce salt okuma (`read_only`) yetkisiyle bağlanır.
2. **Dış veri bildirimi:** Üçüncü taraf sunucuya proje veya kullanıcı verisi göndermeden önce `UYARI (dış veri)` satırıyla hangi verinin nereye gideceği belirtilir.
3. **Bütçe ve sır kilidi:** API anahtarları asla repoya veya şablon JSON dosyasına yazılmaz; yalnız yerel `.env` veya güvenli anahtar deposundan sağlanır.
4. **Onay kapısı:** Yayın, mağaza gönderimi, fiyat/paywall güncellemesi, DNS/hosting yazması ve ödeme işlemleri açık kullanıcı onayı olmadan çalıştırılmaz.
