---
name: github-repo-ops
description: "Yetkili gh CLI ile GitHub repo, issue, Pull Request, CI/Actions log inceleme ve surum notu (release) hazirlama icin kullan. Push islemini yalniz kullanici yapar."
---

# GitHub Repo Operasyonlari (`github-repo-ops`)

## 1. Yetki Siniri

- **Serbest (salt okunur / yerel):** `gh auth status`, `gh repo view`, `gh issue list`, `gh pr view`, `gh pr checks`, `gh run view --log-failed`, yerel `git status`, `git diff`, `git commit`.
- **Insan Kapisi (G2):** Uzak depoya `git push`, `gh repo create --push`, `gh pr merge`, `gh release create` islemleri oncesi onay paketi (`UYARI (dis veri)` + `UYARI (geri donusuz)` + geri alma yolu) sunulur; push islemini kullanici yapar.
- **Yasak:** `git push --force`, `git reset --hard`, `rm -rf`.

## 2. Teslim Oncesi Kontrol

1. `python3 tools/leak_guard.py --staged --strict-portable` (0 bulgu).
2. Test ve derleme kaniti (`pytest` / `npm test` / `audit_vault.py`).
3. Acik PR ozeti ve geri alma plani.
