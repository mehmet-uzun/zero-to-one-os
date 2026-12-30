---
name: audit
description: "Kalite denetimi: auditor agent'ı ayrı bağlamda son çalışmayı ya da verilen dosya, görev veya alanı T1-T4 seviyesinde inceler; kanıtlı PASS/WARN/FAIL kararı ve ana oturumun uygulayacağı eylemleri döner. Quality audit of recent work or a specific scope."
metadata:
  source: "agents:shared"
  runtime: "antigravity"
---

Denetim görevi. Kapsam ve seviye: $ARGUMENTS

Bu görev ana oturumdan ayrı bir bağlamda çalışır; konuşma geçmişini görmezsin. Gereken bilgiyi dosyalardan ve ops ledger'dan oku (mutlak yollar, tek komut). Dosyalara yazma; kararı raporla, kaydı ana oturum yazar.

## 1. Kapsam

- Kapsamda dosya, görev ya da alan varsa onu denetim hedefi yap.
- Kapsam boşsa hedef "bugünün çalışması": `date +%d%m%y` ile bugünü bul; hq günlük notu `~/Downloads/Codex/.Codex/workspace/DailyNotes/<GGAAYY>.md`, `~/Downloads/Codex/tasks/todo.md` ve ledger'ın bugünkü satırları (`ts` GGAAYY ile başlar; Write/Edit `file_path` satırları değişen dosyaları verir).

## 2. Seviye

Kapsamda T1-T4 yazıyorsa onu kullan (senin K1-K4 katmanlarınla aynı sıra), yoksa T2.

| Seviye | Ne zaman | Derinlik |
|--------|----------|----------|
| T1 | Günlük kapanış | Bariz sorunlar, son 24 saat |
| T2 | Özellik ya da çok adımlı görev sonrası | Bütünlük ve tutarlılık, görev süresi |
| T3 | Haftalık, büyük değişiklik sonrası | Gerileme, ledger kalıpları, bütçe, son 7 gün |
| T4 | Aylık, sistem değişikliği sonrası | Dosyalar arası tutarlılık, kapı eşleşmesi, via negativa, son 30 gün |

## 3. Kontroller

1. **Bütünlük:** istenen tüm öğeler ele alındı mı? `tasks/todo.md` açık adımları ve günlük nottaki "yapılan/kalan" ile karşılaştır.
2. **Doğrulama kanıtı:** "bitti" denen iş için kanıt var mı (test çıktısı, `curl -D-`, ekran görüntüsü; ledger ya da not)? Yoksa "doğrulanmadı".
3. **Tutarlılık:** değişiklikler repo `AGENTS.md`, `~/.Codex/rules/` ve `tasks/lessons.md` kanonik dersleriyle uyumlu mu?
4. **Kapılar:** yayın, gönderim, deploy, push satırlarının karşılığında onay var mı; müşteri verisi dışarı gittiyse tek satır uyarı verilmiş mi?
5. **Bilgi:** ders adayı olacak öğrenim var mı; Pending Review'da zaten var mı?

"Yok" demeden önce ilgili tüm kapsamları tara (proje `.Codex/`, `~/.Codex/`, local ayar dosyaları).

## 4. Rapor

Standart karar biçimini kullan (`DENETİM: PASS|WARN|FAIL | <görev özeti> | <GGAAYY>` ve her kararda en az bir Kanıt satırı; gerekiyorsa OLAY, Ders adayları, Hafıza notu). Sonuna şu bölümü ekle:

```markdown
## Ana oturum eylemleri (uygula)

1. Günlük nota eklenecek blok (şirket kuralı kısıtlı yollarındaki NDA/IP içerik nota girmez):
   ## Denetim SS:DD (T<n>)
   - Sonuç: <PASS/WARN/FAIL>
   - Bulgular: <maddeler>
   - Eylemler: <açılacak düzeltici görevler>
2. FAIL için Görev Panosu'na (`~/Downloads/Codex/.Codex/workspace/TaskBoard.md`) açılacak görevler: <liste ya da "yok">
3. `lesson` skill'iyle Pending Review'a eklenecek ders adayları: <liste ya da "yok">
```
