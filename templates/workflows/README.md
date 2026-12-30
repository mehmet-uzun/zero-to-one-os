# Antigravity `run_workflow` Python İş Akışı Şablonları

Bu dizin, `zero-to-one-os` içindeki çok adımlı iş akışı desenlerinin Antigravity'nin yerleşik `run_workflow` (`phase`, `agent`, `parallel`, `with_budget`) yapısına uyarlanmış Python şablonlarını içerir.

## Şablonlar

1. [site_health_audit.py](site_health_audit.py):
   - **Amaç:** Verilen `url` için salt okunur teknik SEO, erişilebilirlik/ajan uyumu, performans ve güvenlik başlıklarını paralel tarar ve öncelikli bulgu özeti üretir.
   - **Argümanlar:** `{"url": "https://ornek.com"}`
   - **Güvenlik:** Salt okunur; hiçbir dosya, DNS veya sunucu ayarı değiştirmez.
2. [founder_validation_pack.py](founder_validation_pack.py):
   - **Amaç:** Yeni bir 0-to-1 ürün fikri için ICP/problem analizi, rakip/fiyatlandırma taraması ve ilk MVP kapsam/efor (SOW/WBS) tahminini paralel çıkarıp tek bir karar özetinde birleştirir.
   - **Argümanlar:** `{"idea": "Ürün fikri özeti", "market": "TR / Global"}`
   - **Güvenlik:** Yalnız araştırma ve planlama taslağı üretir; kod yazmaz.
3. [multichannel_campaign_draft.py](multichannel_campaign_draft.py):
   - **Amaç:** Tek bir ürün özeti üzerinden B2B soğuk e-posta, LinkedIn paylaşımı ve landing sayfası metin taslaklarını paralel üretip marka/politika ön denetiminden geçirir.
   - **Argümanlar:** `{"product": "Ürün adı ve değer önerisi", "audience": "Hedef kitle", "language": "tr"}`
   - **Güvenlik:** **KESİN TASLAK KİLİDİ** - hiçbir dış gönderim, yayın veya API çağrısı yapmaz.
4. [os_board_review.py](os_board_review.py):
   - **Amaç:** `z2o-os` F9 veya aylık kurul değerlendirmesinde 4 paralel uzmanla (CPO, CTO, CFO, Pre-Mortem Red-Team) `SCALE / ITERATE / PIVOT / KILL` karar paketi üretir.
   - **Argümanlar:** `{"project_summary": "Proje faz, metrik ve risk ozeti", "kill_criteria": "Erken oldurme kriterleri"}`
   - **Güvenlik:** Yalnız karar taslağı üretir; nihai kararı insan `--quote-file` ile kaydeder.

## Çalıştırma Örneği

Antigravity ajanına şablonu `run_workflow` aracıyla çalıştırmasını söyleyin:
- `ScriptPath`: `<calisma-alani>/templates/workflows/founder_validation_pack.py`
- `Args`: `{"idea": "...", "market": "TR"}`
