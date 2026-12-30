---
name: z2o-setup
description: >-
  Zero-to-One OS kurulum ve token optimizasyonu katmani. Repoyu ceken kullaniciyi
  rolune, hedefledigi varis noktasina, harness'ina ve baglam butcesine gore parca
  parca kurar; gorev aninda eksik skill'i gerektikce ceker (need), kasada yoksa
  disarida arar (discover), karantinadan gecirip ekler (import/scaffold) ve
  topluluga branch/PR olarak hazirlar (contribute).
---

# Zero-to-One OS Kurulum ve Token Optimizasyon Katmani (`z2o-setup`)

**Temel ilke:** *Gerektikce kur, ciktiyi maksimize et.*

Repoyu yeni ceken bir kullanicinin projesine 2.099 skillin tamamini basmak (~121.100 baslangic tokeni) baglam penceresini sisirir ve cikti kalitesini dusurur. Bu katman, kullanicinin isinin niteligine ve varmak istedigi noktaya gore yalniz gerekli parcalari proje icine kurar; geri kalan tum kasayi `0` baslangic tokeniyle ulasilabilir tutar.

## 1. 4 Soruluk Profil Kurulumu (`wizard` / `plan` / `apply`)

Kullanici repoyu yeni cektiyse veya yeni bir projeye basliyorsa tek seferde 4 net soru sor (her adimda varsayilani goster, onay olmadan `--apply` calistirma):

1. **Rolun ne?** (`founder`, `developer`, `ai-builder`, `designer`, `marketer`, `sales`, `creator`, `security`, `game-dev`, `agency`)
2. **Su anki varis noktan ne?** (`validate-idea`, `build-mvp`, `ship-mobile`, `monetize`, `launch`, `grow`, `harden`, `content`, `raise`)
3. **Hangi ajan harness'ini kullaniyorsun?** (`antigravity`, `claude`, `codex`, `all`)
4. **Baslangic token butcen ne olsun?**
   - `lean`: en fazla `1.500` baslangic tokeni / `12` aktif skill (en yuksek sinyal-gurultu orani)
   - `balanced` (varsayilan): en fazla `3.000` baslangic tokeni / `24` aktif skill
   - `max`: en fazla `6.000` baslangic tokeni / `48` aktif skill

Once mutlaka kuru onizleme (`plan`) goster ve token tasarrufunu paylas; kullanici onayladiktan sonra `apply` calistir:

```bash
python3 <repo-root>/tools/z2o_setup.py plan --role founder --goal build-mvp --harness all --budget lean --target <proje-yolu>
python3 <repo-root>/tools/z2o_setup.py apply --role founder --goal build-mvp --harness all --budget lean --target <proje-yolu>
```

Kullanici serbest metinle isini anlattiysa `tailor` ile mimari/kilit/paket cikarimi, `.z2o/memory/` proje bellegi, olmazsa olmaz denetimi, canli router onizlemesi ve istege bagli olarak Codex/Claude/Antigravity AI sistem talimatlarini (`--with-instructions`) olustur:

```bash
python3 <repo-root>/tools/z2o_setup.py tailor "B2B SaaS kurucusuyum, MVP insa edip odeme, SEO ve Instagram ile buyuyecegim" --with-instructions --target <proje-yolu> --apply
```

Kurulum rijit kalmaz: kullanici yeni ozellik, kanal, kural veya yigin eklediginde `evolve` ile kurulumu, bellegi ve AI sistem talimatlarini canli guncelle; guncel modeller ciktiginda `models set/preset/import-catalog` ile 3 harnessin model yonlendirmesini guncel tut:

```bash
python3 <repo-root>/tools/z2o_setup.py evolve "<yeni kapsam veya kural>" --add-rule "<ozel kural>" --target <proje-yolu> --apply
python3 <repo-root>/tools/z2o_setup.py memory note --kind decision --title "<baslik>" --text "<ozet>" --target <proje-yolu>
python3 <repo-root>/tools/z2o_setup.py must-haves --target <proje-yolu>
python3 <repo-root>/tools/z2o_setup.py instructions --harness all --target <proje-yolu> --apply
python3 <repo-root>/tools/z2o_setup.py models status --target <proje-yolu>
python3 <repo-root>/tools/z2o_setup.py journey --target <proje-yolu>
python3 <repo-root>/tools/z2o_setup.py transition --to launch --target <proje-yolu> --apply
```

**Tahribatsizlik kilidi:** Kurulum yalniz `<proje>/.agents/skills/`, `<proje>/.claude/skills/` ve `<proje>/.z2o/setup.json` icine yazar. Kullanicinin kuresel `~/.claude`, `~/.Codex`, `~/.agents/skills` veya `~/.gemini` dizinlerine asla dokunmaz; projede onceden var olan kisisel skillleri `skip-conflict` ile korur.

## 2. Token Optimizasyonu: 4 Katmanli Progresif Yukleme

Her oturumda cikti kalitesini artirip gereksiz token yakmamak icin su 4 katmana uy:

- **Katman 0 (`0` LLM tokeni):** `tools/z2o_route.py` yerel BM25 indeksiyle `<6 ms` icinde yalniz ilgili alani ve en yuksek puanli 1-3 skilli onerir; gundelik sohbet veya kavram sorularinda sessiz kalir (`{}`).
- **Katman 1 (`~750 - 1.800` token):** Proje acilisinda yalniz kullanicinin profiline ait aktif skill ozetleri gorunur (2.099 skillin tamamina kiyasla `%98.5+` tasarruf).
- **Katman 2 (Gorev aninda `need` + LRU tahliyesi):** O anki gorev proje icinde kurulu olmayan bir uzmanlik gerektiriyorsa yalniz o skilli cek:
  ```bash
  python3 <repo-root>/tools/z2o_setup.py need "<gorev veya skill-id>" --target <proje-yolu> --apply
  ```
  Aktif skill sayisi veya token butcesi dolarsa `need`, cekirdek (`pinned`) skilllere dokunmadan en uzun suredir kullanilmayan (LRU) skilli guvenle `<proje>/.z2o/trash/` altina tasir (kasadan silinmez).
- **Katman 3 (Icerik okuma ve temizlik disiplini):** Oncelikle yalniz Birincil `SKILL.md` dosyasini oku; `references/` veya `scripts/` alt dosyalarini yalniz ilgili adim geldiginde ac. Periyodik olarak kullanilmayanlari kapat:
  ```bash
  python3 <repo-root>/tools/z2o_setup.py status --target <proje-yolu>
  python3 <repo-root>/tools/z2o_setup.py prune --days 30 --target <proje-yolu> --apply
  ```

## 3. Bosluktan Topluluk Branch'ine Dongu (`GAP -> discover -> import/scaffold -> contribute`)

`need` komutu kasada esik degeri (`6.0`) gecen bir uzmanlik bulamazsa `status: "GAP"` doner ve `.z2o/gaps.jsonl` icine kaydeder. Bu durumda tahmin yurutmek yerine su donguyu izle:

1. **Ara (`discover`):** Once yerel kasada yakin eslesmeleri, kullanici onay verirse yerel skill dizinlerini (`--scan-local`) veya GitHub'i (`--online`, `UYARI (dis veri)` ile) tara:
   ```bash
   python3 <repo-root>/tools/z2o_setup.py discover "<eksik uzmanlik>" --online
   ```
2. **Karantinaya Al ve Entegre Et (`import` veya `scaffold`):**
   - Dis kaynak bulduysan once onizleme (`--apply` olmadan) ile 6 kapili karantinayi calistir (frontmatter, binary/symlink engeli, boyut siniri, `audit_vault` zararli script taramasi, `leak_guard --strict-portable`, prompt-injection uyarilari + `PROVENANCE.json` lisans kaydi):
     ```bash
     python3 <repo-root>/tools/z2o_setup.py import "gh:<owner>/<repo>:<yol>"
     python3 <repo-root>/tools/z2o_setup.py import "gh:<owner>/<repo>:<yol>" --apply
     ```
   - Hicbir yerde yoksa ozgun skill taslagi ac:
     ```bash
     python3 <repo-root>/tools/z2o_setup.py scaffold <yeni-skill-id> --description "<net aciklama>" --apply
     ```
3. **Topluluga Entegre Branch Hazirla (`contribute`):**
   ```bash
   python3 <repo-root>/tools/z2o_setup.py contribute <skill-id>
   ```
   Bu komut SPDX lisans izin listesini, karantinayi, `z2o_index.py --check` butunlugunu ve `eval_router.py --gate` regresyon kapısını dogrular; temiz bir `community/skill-<id>` dali acip commit olusturur ve `.z2o/pr/<id>.md` PR aciklamasini uretir. `git push` ve PR acma adimi yalniz kullanicinin acik onayiyla (`--open-pr` veya kendi terminal komutuyla) yapilir.
