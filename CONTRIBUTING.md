# Zero-to-One OS (Z2O) Katki Rehberi

Zero-to-One OS, eksik uzmanliklarin topluluk tarafindan kesfedilip guvenli bicimde kasaya eklendigi yasayan bir isletim sistemidir. Yeni bir skill, paket veya arac katkisi gonderirken asagidaki standart sureci izle.

## 1. En Hizli Yol: Yeni Skill Katkisi (`contribute` Hatti)

1. Depoyu fork'la ve yerel olarak klonla.
2. Git kancalarini etkinlestir:
   ```bash
   git config core.hooksPath tools/hooks
   ```
3. Eksik yetenegi dis kaynaktan karantina ile al veya ozgun olarak olustur:
   ```bash
   python3 tools/z2o_setup.py import "gh:<owner>/<repo>:<skill-yolu>" --apply
   # veya ozgun skill icin:
   python3 tools/z2o_setup.py scaffold <yeni-skill-id> --description "<net aciklama>" --apply
   ```
4. Tum kapilari dogrulayip temiz bir branch olustur:
   ```bash
   python3 tools/z2o_setup.py contribute <skill-id>
   ```
5. Uretilen `community/skill-<id>` dalini kendi fork'una push'la ve `.z2o/pr/<id>.md` govdesiyle Pull Request ac (komutlar `contribute` ciktisinda hazir verilir).

## 2. Zorunlu Kabul Kapilari

Her Pull Request asagidaki 5 deterministik kapidan gecmelidir:

1. **Lisans ve Koken (`PROVENANCE.json`):** Bu proje cekirdegi **Apache-2.0** lisansi altindadir (`LICENSE` ve `NOTICE`). Ozgun katkilar Apache-2.0 Madde 5 uyarinca `Apache-2.0` ile lisanslanir. Disaridan alinan her skill `PROVENANCE.json` tasimali ve izinli bir SPDX lisansina (`MIT`, `Apache-2.0`, `BSD-2-Clause`, `BSD-3-Clause`, `ISC`, `MPL-2.0`, `CC-BY-4.0`, `CC0-1.0`, `Unlicense`) sahip olmalidir.
2. **6 Kapili Karantina ve Vault Denetimi:**
   ```bash
   python3 tools/audit_vault.py --verify
   ```
   Gecerli YAML frontmatter (`name`, `description`), sifir calistirilabilir binary, sifir symlink, sifir zararli script.
3. **Deterministik Indeks Butunlugu:**
   ```bash
   python3 tools/z2o_index.py --check
   ```
   `skill-vault/registry.json` ve `skill-vault/bm25_index.json` her zaman `z2o_index.py` ile guncellenmelidir.
4. **Yonlendirici Regresyon Kapisi (3 Harness):**
   ```bash
   python3 tools/eval_router.py --harness antigravity --gate
   python3 tools/eval_router.py --harness claude --gate
   python3 tools/eval_router.py --harness codex --gate
   ```
   `strictTop3Rate >= 0.90`, `unneededRate <= 0.10`, `avgLatencyMs < 60 ms`.
5. **Tasinabilir Sizinti Kilidi (`0 bulgu`) ve Birim Testler:**
   ```bash
   python3 tools/leak_guard.py --all --strict-portable
   python3 tools/test_z2o_os.py
   python3 tools/test_obsidian_graph.py
   python3 tools/test_harnesses.py
   python3 tools/test_z2o_setup.py
   ```
   Kisisel ev dizini yollari, API anahtarlari, gizli kurum/musteri verileri veya uyumsuz eski plugin onekleri kabul edilmez.

## 3. Tasarim Ilkeleri

- **Sifir tahribat:** Hicbir kurulum betigi kullanicinin kuresel `~/.claude`, `~/.Codex`, `~/.agents/skills` veya `~/.gemini` dizinlerinin uzerine yazmaz.
- **Gerektikce kur, ciktiyi maksimize et:** Yeni skilller aciklama alanini kisa, net ve aranabilir tutmalidir (`<= 500` karakter); agir referanslar ayri `references/` altinda tutulmalidir.
- **Harici bagimlilik ekleme:** Cekirdek araclar (`tools/*.py`) yalniz Python 3.9+ standart kutuphanesiyle calisir.
