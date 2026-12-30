# Zero-to-One OS Birlesik Yonlendirici Kurallari (`z2o-router`)

1. **Yonlendiriciyi Uygula (`[Z2O-ROUTER]`):** Tur basinda `[Z2O-ROUTER]` mesaji geldiyse onerilen Birincil skillin `SKILL.md` dosyasini aktif harness'in dosya okuma araciyla oku ve belirtilen kural + modele uy.
2. **Kasa Aramasini Kullan (`which-skill`):** Gorev ortasinda ek uzmanlik gerekirse 2.099+ skilllik `skill-vault/` kasasini `python3 tools/z2o_route.py --harness <antigravity|claude|codex> --query "<gorev>" --top 5` ile sorgula.
3. **3 Harness Model Matrisi:**
   - **Antigravity:** Gemini 4 Neon (plan/mimari/UI) | Carbon (guvenlik/denetim) | Hydrogen (hizli iterasyon).
   - **Claude Code:** Opus 4.7 (mimari/guvenlik) | Sonnet 4.6 (kod/gunluk) | Haiku 4.5 (alt gorev).
   - **Codex:** Astra (derin/denetim) | Sol (gunluk kod/belge) | Terra (gorsel/UI) | Luna (toplu siniflandirma).
4. **Guvenlik Kilitleri:**
   - K4 insan onayi (`--quote-file`) gecilmeden uretim kodu yazilmaz.
   - Obsidian kasasindan yalniz tek yonlu salt-okunur okuma yapilir; yazma `os/runtime/z2o-notes/` altinda bagimsizdir.
   - Outreach, e-posta, sosyal medya ve reklam icerikleri her zaman taslak kalir; `git push` ve odeme islemini yalniz kullanici yapar.
   - Ucretli API cagrisindan once `python3 tools/z2o_os.py budget status` kontrol edilir (500 USD tavan).
