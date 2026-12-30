# Yerel değerlendirme aracı

Bu Codex kurulumunda resmi `plugin-eval@openai-curated` paketi CLI üzerinden kuruludur. Canlı konumunu `codex plugin list --available --marketplace openai-curated --json` ile doğrula; sürüm klasörünü tahmin etme. `scripts/plugin-eval.js analyze <seçili-skill> --format markdown` yalnız yerel statik analizdir. Raporu görev çalışma dizinindeki `work/` altına yaz.

`benchmark` ayrı bir canlı model çalıştırmasıdır; kendi başına sonraki adım değildir. Ancak görev kapsamında ölçüm isteniyorsa sınırlandırılmış örnek, süre ve maliyetle değerlendir. Kimlik bilgilerini çıktı paketine taşıma.

Statik skor kalite veya güvenlik sertifikası değildir. Türkçe tetikleyici açıklamaları İngilizce `Use when` regex kontrolünde yanlış uyarı verebilir; puanı yükseltmek için anlamı bozma. İlgili kullanıcı sonucunu ve bağımsız testleri esas al.
