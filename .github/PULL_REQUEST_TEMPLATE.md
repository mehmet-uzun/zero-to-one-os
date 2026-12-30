## Ozet

<!-- Bu degisiklik hangi sorunu veya eksik uzmanligi (GAP) cozuyor? -->

## Degisiklik Turu

- [ ] Yeni topluluk skilli (`z2o_setup.py contribute` ile hazirlandi)
- [ ] Paket / profil / router iyilestirmesi
- [ ] Cekirdek OS / harness / dokumantasyon duzeltmesi

## Koken ve Lisans (Yeni Skill Icin)

- Skill ID ve Pillar:
- Kaynak (`original` veya upstream repo + commit):
- SPDX Lisans (`PROVENANCE.json` ile uyumlu):

## Dogrulama Kontrol Listesi

- [ ] `python3 tools/z2o_index.py --check` -> `OK`
- [ ] `python3 tools/audit_vault.py --verify` -> `0` hata
- [ ] `python3 tools/eval_router.py --harness antigravity --gate` (ve `claude`, `codex`) -> PASS
- [ ] `python3 tools/leak_guard.py --all --strict-portable` -> `0 bulgu`
- [ ] `python3 tools/test_z2o_setup.py` ve `python3 tools/test_harnesses.py` -> `ALL_PASS`
- [ ] `SKILL.md` icerigi prompt-injection ve gizli veri acisindan gozden gecirildi
