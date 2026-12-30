# Codex Harness Profili (`zero-to-one-os`)

- **Model Secimi:** Astra (cok kaynakli derin inceleme ve denetim) | Sol (gunluk belge ve kod) | Terra (ekran ve gorsel yorumlama) | Luna (toplu siniflandirma ve veri ayiklama).
- **Skill Okuma Kurali:** Goreve uygun `SKILL.md` dosyasini desteklenen dosya okuma araciyla ac; olmayan bir `Skill` araci varsayma.
- **Uzman Ajanlar:** `harnesses/codex/agents/*.toml` altinda 82 adet temiz uzman ajan tanimi bulunur (`name`, `description`, `model_reasoning_effort`, `developer_instructions`).
- **Profiller:** `harnesses/codex/profiles/` altinda `gunluk.toml`, `derin.toml`, `denetim.toml`, `gorsel.toml`.
- **Kapilar:** `rm -rf`, `git reset --hard`, `git push --force` yasaktir; push ve dis yayin islemini yalniz kullanici yapar.
