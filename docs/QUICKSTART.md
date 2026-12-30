# Zero-to-One OS (Z2O) Acik Kaynak Hizli Baslangic Rehberi

Bu rehber, `zero-to-one-os` deposunu ilk kez ceken herkesin kendi isinin niteligine ve varmak istedigi noktaya gore sistemi **parca parca**, **en dusuk token maliyetiyle** ve **mevcut kurulumlarini bozmadan** oturtmasi icin hazirlandi.

## 1. Felsefe: Gerektikce Kur, Ciktiyi Maksimize Et

Kasadaki `2.105` skillin tamamini ajanina baslangicta yuklemek yaklasik **`121.106` baslangic tokeni** harcar; bu da modelin dikkatini dagitir, maliyeti sisirir ve cikti kalitesini dusurur.

`Zero-to-One OS` bunun yerine **4 katmanli progresif yukleme** kullanir:

| Katman | Ne Yuklenir? | Sabit Token Maliyeti | Ne Zaman Calisir? |
| :--- | :--- | :--- | :--- |
| **Katman 0 - Yerel Router** | `tools/z2o_route.py` (BM25 + 12 domain + faz sinyali) | **`0` LLM tokeni** (`<6 ms`) | Her istemde (sohbet/kavram sorularinda sessiz) |
| **Katman 1 - Profil Paketleri** | Yalniz rolune ve hedefine ozel secili aktif skilller | **`~750 - 1.800` token** (`%98.5+` tasarruf) | Proje acilisinda (`z2o_setup.py apply`) |
| **Katman 2 - Gerektikce Cek (`need`)** | Gorev aninda ihtiyac duyulan tek uzman skill + LRU tahliyesi | Butce tavanini asmaz (`lean` `<=1.500`) | Yeni bir gorev/uzmanlik gerektiginde |
| **Katman 3 - Alt Referans & Temizlik** | `references/` ve `scripts/` yalniz ilgili adimda okunur; `prune` ile temizlenir | Kullanim aninda | Uzun soluklu projelerde periyodik |

## 2. Ilk 3 Dakika: Isinin Niteligine ve Varis Noktana Gore Kurulum

### A) Etkilesimli 4 Soruluk Kurulum Sihirbazi

```bash
git clone https://github.com/<owner>/zero-to-one-os.git
cd zero-to-one-os

# 4 soru sorar, once kuru onizleme + token tasarrufu gosterir, onayinla proje icine kurar
python3 tools/z2o_setup.py wizard --target /yol/projen
```

### B) Isini Anlat, Canli Evrimlestir, Bellek + AI Talimatlari + Guncel Modelleri Kur (`tailor`, `evolve`, `memory`, `instructions`, `models`)

Ne yaptigini tek cumlede yazdiginda `tailor` paketleri, proje bellegini (`.z2o/memory/`), **olmazsa olmazlari**, **canli router onizlemesini** ve istege bagli olarak **Codex (`AGENTS.md` + `.codex/profiles/*.toml`), Claude Code (`CLAUDE.md` + `.claude/rules/`) ve Antigravity (`GEMINI.md` + `AGENTS.md`)** sistem talimatlarini tahribatsiz isaretli bloklarla kurar:

```bash
python3 tools/z2o_setup.py tailor \
  "AI ajan tabanli bir B2B SaaS gelistiriyorum, once MVP sonra Stripe odeme, SEO ve Instagram karusel ile buyuyecegim" \
  --with-instructions --budget balanced --target /yol/projen --apply

# Yeni ozellik, kanal, yigin veya kural eklendikce rijit kalmadan canli evrimlestir:
python3 tools/z2o_setup.py evolve "Simdi mobil uygulama ve LinkedIn outreach ekliyoruz" --add-rule "Her PR'da guvenlik taramasi zorunlu" --target /yol/projen --apply

# Bellek, olmazsa olmazlar ve guncel model yonlendirmesi (kod degistirmeden yeni modellere gec):
python3 tools/z2o_setup.py memory note --kind decision --title "Veritabani" --text "Supabase RLS acik" --target /yol/projen
python3 tools/z2o_setup.py must-haves --target /yol/projen
python3 tools/z2o_setup.py models status --target /yol/projen
python3 tools/z2o_setup.py models preset --name max-quality --harness all --target /yol/projen --apply

# Bir asama bittiginde atlanan on kosullari kontrol ederek sonraki skillsete gec:
python3 tools/z2o_setup.py journey --target /yol/projen
python3 tools/z2o_setup.py transition --to launch --target /yol/projen --apply
```

Kurulum yalniz `/yol/projen/` icinde calisir; kuresel `~/.claude`, `~/.Codex`, `~/.agents/skills` veya `~/.gemini` dizinlerine asla dokunmaz ve mevcut `AGENTS.md`/`CLAUDE.md`/`GEMINI.md` metinlerini bozmadan yalniz isaretli bloklari gunceller.

### C) Rol x Varis Noktasi Hazir Receteleri

| Kimsin / Ne Yapiyorsun? | Onerilen Komut | Secilen Paketler |
| :--- | :--- | :--- |
| **Kurucu - Fikir Dogrulama (F0-F2)** | `python3 tools/z2o_setup.py apply --role founder --goal validate-idea --budget lean --target .` | `founder-discovery`, `ops-rhythm` |
| **Gelistirici - MVP Insa (F4-F5)** | `python3 tools/z2o_setup.py apply --role developer --goal build-mvp --budget balanced --target .` | `product-build`, `ui-design` |
| **AI / Ajan Gelistirici** | `python3 tools/z2o_setup.py apply --role ai-builder --goal build-mvp --budget balanced --target .` | `ai-agents`, `product-build`, `ui-design` |
| **Mobil Uygulama + Odeme** | `python3 tools/z2o_setup.py apply --role developer --goal ship-mobile --add-pack payments --target .` | `mobile`, `product-build`, `payments` |
| **Lansman ve Buyume (F6-F8)** | `python3 tools/z2o_setup.py apply --role marketer --goal launch --budget lean --target .` | `growth` |
| **B2B Satis ve Ajans** | `python3 tools/z2o_setup.py apply --role agency --goal grow --budget balanced --target .` | `growth`, `sales`, `ops-rhythm` |
| **Guvenlik ve Uretim Sertlestirme** | `python3 tools/z2o_setup.py apply --role security --goal harden --budget balanced --target .` | `security`, `devops` |
| **Icerik / Video / 3D Oyun** | `python3 tools/z2o_setup.py apply --role creator --goal content --budget lean --target .` (veya `--role game-dev`) | `media` (veya `game`) |

> **Harness secimi:** Yalniz tek bir arac kullaniyorsan `--harness antigravity`, `--harness claude` veya `--harness codex` gecerek yalniz o aracin proje dizinini olusturabilirsin.

## 3. Gunluk Akis: Gerektikce Cek, Izle ve Budama Yap

Projen gelistikce yeni bir ihtiyac ciktiginda (or. Stripe abonelik, Docker, KVKK, SEO) paketi sisirmeden yalniz o skilli cek:

```bash
# 1. Gerektikce tek skill cek (butce dolarsa en az kullanilan unpinned skilli .z2o/trash/ icine alir)
python3 tools/z2o_setup.py need "stripe subscription webhook" --target /yol/projen --apply

# 2. Aktif profil, token sayaci ve acik bosluklari gor
python3 tools/z2o_setup.py status --target /yol/projen

# 3. 30 gundur kullanilmayan skilleri geri donusumlu olarak kapat (kasadan silinmez)
python3 tools/z2o_setup.py prune --days 30 --target /yol/projen --apply
```

## 4. Eksik Icerik Dongusu: Ara -> Karantinaya Al -> Topluluga Branch Gonder

Aradigin uzmanlik 2.105 skilllik kasada yoksa `need` komutu `status: "GAP"` doner ve `.z2o/gaps.jsonl` icine kaydeder. Ayni katman icinden disarida arayip sisteme entegre edebilir ve topluluga temiz bir branch gonderebilirsin:

```bash
# 1. Kasa yakin eslesmelerini ve (onayinla) GitHub'daki SKILL.md depolarini lisans/yildiz sirasiyla tara
python3 tools/z2o_setup.py discover "<eksik uzmanlik>" --online

# 2. Adayi once 6 kapili karantinaya al ve incele (henuz kasaya girmez)
python3 tools/z2o_setup.py import "gh:<owner>/<repo>:<skill-yolu>"

# 3. Karantina temizse kasaya al + registry.json ve bm25_index.json indeksini otomatik guncelle
python3 tools/z2o_setup.py import "gh:<owner>/<repo>:<skill-yolu>" --apply

# (Disarida hic yoksa sifirdan ozgun skill taslagi ac)
python3 tools/z2o_setup.py scaffold <yeni-skill-id> --description "<net aciklama>" --apply

# 4. Lisans + karantina + z2o_index --check + eval_router --gate dogrula ve temiz branch olustur
python3 tools/z2o_setup.py contribute <skill-id>
```

`contribute` komutu:
- `PROVENANCE.json` icindeki SPDX lisansini izin listesine (`MIT`, `Apache-2.0`, `BSD-*`, `ISC`, `MPL-2.0`, `CC-BY-4.0`, `CC0-1.0`, `Unlicense` veya `project`) gore dogrular.
- `tools/z2o_index.py --check`, `tools/eval_router.py --gate` ve `tools/leak_guard.py --strict-portable` (`0 bulgu`) kapilarini calistirir.
- Temiz bir `community/skill-<id>` dali acip commit olusturur, `.z2o/pr/<id>.md` PR aciklamasini yazar ve calistiracagin `git push` + `gh pr create` komutlarini listeler (acik onay olmadan push yapmaz).

Detayli katki kurallari icin [CONTRIBUTING.md](../CONTRIBUTING.md), guvenlik politikasi icin [SECURITY.md](../SECURITY.md) dosyasina bak.
