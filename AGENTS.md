# Zero-to-One OS Calisma Kurallari (`AGENTS.md`)

Bu depo, kisisel/musteri/NDA verisi icermeyen, tasinabilir ve 3 harness destekli (`Antigravity`, `Claude Code`, `Codex`) Zero-to-One Startup Survival Operating System cekirdegidir.

## 1. Degismez Guvenlik Sinirlari

- `rm -rf`, `git reset --hard`, `git push --force` kullanma; onayli silmede `trash` kullan.
- Dis gonderim, yayin, deploy, git push, odeme ve kalici ayar degisikligi icin once onay paketi (`UYARI (dis veri)` / `UYARI (geri donusuz)`) sun; push islemini yalniz kullanici yapar.
- Mevcut baska uygulamalarin ayarlarina (`~/.claude`, `~/.Codex`, `~/.agents/skills`, aktif Obsidian kasasi) izinsiz yazma yapma.
- Canli portfoy, harcama defteri, sirket baglami ve Obsidian graf onbellegi yalniz `.gitignore` icindeki `os/runtime/` altinda yasar.
- Her commit ve push oncesi `python3 tools/leak_guard.py --all --strict-portable` 0 bulgu vermelidir.

## 2. Hayatta Kalma Omurgasi (`z2o-os`)

- `F0` (Eleme/Kill) -> `F1A/F1B` (Kesif/Teshis) -> `F2` (Fiyat/Ekonomi/WBS) -> `F3` (Marka/Ses) -> `F4` (**K4 Kod Kilidi Kapisi**) -> `F5` (Atomik Insa) -> `F6` (Uyum/Telemetri) -> `F7` (Lansman) -> `F8` (Buyume/Taslak Outbox) -> `F9` (Haftalik PMF & Kurul).
- `K4` insan onayi (`--quote-file`) gecilmeden uretim kodu yazilmaz. Onayli artefakt degisirse kapi `REOPENED_SHA_DRIFT` olur.
- Obsidian Memory Graph yalniz tek yonlu salt-okunur okunur (`BOLMELER.md` matrisine uygun); yazma `os/runtime/z2o-notes/` altinda bagimsizdir.

## 3. Token Optimizasyonu ve Topluluk Kurulum Katmani (`z2o_setup.py`)

- **Gerektikce kur, ciktiyi maksimize et:** Yeni projelere tum kasayi degil yalniz profiline uygun paketi (`python3 tools/z2o_setup.py plan/apply`) kur; gorev aninda gereken tek skilli `z2o_setup.py need` ile cek.
- **Bosluktan PR'a dongusu:** `need` `GAP` donerse `discover` -> `import`/`scaffold` (6 kapili karantina + `PROVENANCE.json`) -> `contribute` akisiyla `community/skill-<id>` dali olustur.
- **Indeks butunlugu:** `skill-vault/skills/` degistiginde `python3 tools/z2o_index.py` calistir ve `python3 tools/z2o_index.py --check` ile dogrula.
