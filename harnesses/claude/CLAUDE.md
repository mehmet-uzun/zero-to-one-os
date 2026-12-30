# Claude Code Harness Profili (`zero-to-one-os`)

- **Model Matrisi:** Opus 4.7 (mimari, guvenlik, kapi denetimi) | Sonnet 4.6 (gunluk kod/belge) | Haiku 4.5 (alt gorev).
- **Marketplace Kurulumu (Tahribatsiz):** `claude plugin marketplace add <repo-yolu>` -> `claude plugin install z2o-os@zero-to-one-os z2o-router@zero-to-one-os z2o-commands@zero-to-one-os`.
- **Korkuluklar:** `pre_tool_guard.py` + istege bagli `z2o-guards` (`code`, `content`, `social`, `devlint`, `ops`).
- **Onay Kapilari:** G0-G4 ve K0-K9 kapilari `tools/z2o_os.py` ile deterministik yurutulur; `git push` yalniz kullaniciya aittir.
