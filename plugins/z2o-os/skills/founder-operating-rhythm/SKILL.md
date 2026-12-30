---
name: founder-operating-rhythm
description: "Kurucu gunluk ve haftalik isletim ritmi (day-start, day-wrap, weekly-review), haftalik hayatta kalma karnesi (scorecard), 90 gunluk OKR hizalamasi, WIP siniri (maks 2 aktif insa) ve portfoy komuta panosu yonetimi icin kullan."
---

# Kurucu Isletim Ritmi (`founder-operating-rhythm`)

Dagilmayi, sessiz kaynak yakimini ve yari kalmis proje birikimini onleyen duzenli kurucu ritmidir.

## 1. Rituel Dongusu

1. **Gun Baslangici (`day-start`):**
   - `python3 tools/z2o_os.py rhythm day-start` calistir.
   - WIP uyarisini (>2 aktif F5-F6 projesi), `REOPENED_SHA_DRIFT` alarmlarini, 90 gunden eski sirket baglamini ve aylik 500 USD butce yuzdesini kontrol et.
   - Gun icin en fazla 3 ikili (bitti / bitmedi) oncelik sec.
2. **Gun Sonu (`day-wrap`):**
   - `python3 tools/z2o_os.py rhythm day-wrap` calistir; gun icinde uretilen artefaktlarin `z2o_os.py artifact` ile kaydedildigini ve `tasks/todo.md` durumunun guncel oldugunu dogrula.
3. **Haftalik Inceleme (`weekly-review`):**
   - `python3 tools/z2o_os.py rhythm weekly-review` ve `python3 tools/z2o_os.py dashboard` calistir.
   - 8 cekirdek hayatta kalma metrigini (gorusme, WAU, odeme, MRR, deney, P0 hata, API harcamasi, runway) degerlendir.
   - Bekleyen `outbox` taslaklarini insan onayina sun; ders adaylarini `tasks/lessons.md` icinde biriktir (G3 olmadan kalici kurala yazma).
4. **Aylik Hayatta Kalma Kurulu (`board`):**
   - `templates/workflows/os_board_review.py` is akisini `run_workflow` ile kosturup `SCALE / ITERATE / PIVOT / KILL` kararini netlestir.
