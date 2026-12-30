---
name: unstick
description: "Bir problemde takıldığında engeli sınıflandır, unsticker agent'ıyla kök nedeni bul, en iyi öneriyi uygula ve engelin kalktığını doğrula. Get unstuck, root cause, stuck on a bug or decision."
metadata:
  source: "agents:shared"
  runtime: "antigravity"
---

Bir engeli aş. Kök neden analizi ve yeni yaklaşımlar için unsticker agent'ını kullanır.

Engel: $ARGUMENTS

## Adımlar

### Adım 1: Takılma durumunu yakala

Anlatıldıysa onu kullan. Aksi halde şuralardan çıkar:
- Varsa `tasks/todo.md` → Current Task
- hq günlük notunun son girdileri (`~/Downloads/Codex/.Codex/workspace/DailyNotes/GGAAYY.md`)
- Bağlamdaki son araç çağrıları ve hata çıktıları

Engeli bir cümlede ifade et: "[Y] nedeniyle [X]'de takıldım."

### Adım 2: Engeli sınıflandır

| Tür | Sinyaller | Yaklaşım |
|-----|-----------|----------|
| **Bilgi boşluğu** | "Nasıl yapılacağını bilmiyorum..." | Kaynağı oku; kütüphane dokümanı için Context7; web için `web-search-local` skill'i; `tasks/lessons.md` ve kurallarda ara |
| **Karar felci** | "Aralarında karar veremiyorum..." | Artı/eksi listele, geri alınabilir seçeneği seç |
| **Döngüsel debug** | Aynı hata 3+ kez | Geri adım at, problemi yeniden ifade et, zıt yaklaşımı dene |
| **Kapsam karmaşası** | "Bu düşündüğümden büyük" | `yak-shave-detector` agent'ıyla kontrol: doğru problemi mi çözüyorsun? |
| **Çevresel** | Build/deploy/config sorunları | Logları kontrol et, ön koşulları doğrula, temiz durumu dene; yerel servis ise `selfhost`, MCP ise `mcp-doctor` skill'i |

### Adım 3: unsticker'ı devreye sok

```
Agent(unsticker): [problem]'de takıldım.

Denediklerim: [denemeler]
Hata/belirti: [ne oluyor]
Beklenen: [ne olması gerekiyor]

Bunu parçala. Neyi kaçırıyorum?
```

### Adım 4: Öneriyi uygula ve doğrula

En iyi öneriyi uygula ve engelin gerçekten kalktığını doğrula (belirti artık üretilemiyor ya da beklenen davranış görülüyor). Kalkmadıysa sıradaki öneriye geç.

### Adım 5: Çözümü kaydet

Çözüldüyse hq günlük notuna ekle (şirket kuralı kısıtlı yollarındaki NDA/IP içeriği nota yazılmaz):

```markdown
### Çözüm SS:DD
- **Engel:** [ne takılmıştı]
- **Kök neden:** [neden]
- **Düzeltme:** [ne işe yaradı]
```

Düzeltme tekrar edebilecek bir kalıp ortaya çıkarıyorsa `lesson` skill'i ile ders adayı ekle.
