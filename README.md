# Zero-to-One OS (`zero-to-one-os`)

Fikirden ilk tekrarlanabilir gelire kadar bir startup'in hayatta kalmasini saglayan **deterministik isletim sistemi**, **2.105 temiz skill / 82 uzman ajan kasasi**, **12 `z2o-*` plugini** ve **tek birlesik router altinda 3 bagimsiz harness adaptoru** (`Antigravity`, `Claude Code`, `Codex`).

Mevcut hicbir kurulumun (`~/.claude`, `~/.Codex`, `~/.agents/skills`, `~/.gemini/config/plugins` veya aktif Obsidian kasasi) yerini bozmadan yan yana (side-by-side) calisir.

## 1. Mimari Genel Bakis

```text
                    [ tools/z2o_route.py ]  (<10ms, 0 LLM token, BM25 + Faz-Duyarli)
                               |
          +--------------------+--------------------+
          |                    |                    |
   harnesses/antigravity  harnesses/claude   harnesses/codex
   (Gemini 4 + PreInv)   (Opus/Sonnet + CC) (Astra/Sol/Terra + 82 TOML)
          |                    |                    |
          +--------------------+--------------------+
                               |
                 [ tools/z2o_os.py + os/os-spec.json ]
        F0-F9 Faz Makinesi | K0-K9 Insan Kapilari | K4 Kod Kilidi
        SHA-256 Butunlugu | G0-G4 Tek Kullanimlik Onay | 500 USD Butce
        Tek Yonlu Salt-Okunur Obsidian Memory Graph -> os/runtime/z2o-notes/
                               |
                 [ tools/z2o_setup.py + os/setup/ ]
        Gerektikce Kur, Ciktiyi Maksimize Et (Token Optimizasyonu)
        wizard -> plan/apply -> need (LRU) -> GAP -> discover -> import -> contribute
                               |
          [ 12 plugins/z2o-* ] + [ skill-vault/ (2.105 skill, 82 ajan) ]
```

## 1.5. Hizli Baslangic: Gerektikce Kur & Ciktiyi Maksimize Et

Repoyu cektikten sonra 2.105 skillin tamamini (~`121.106` token) yuklemek yerine, yalniz isinin niteligine ve varis noktana gore parca parca kurulum yap (`%98.5+` baslangic token tasarrufu; geri kalan tum kasa `0` tokenle `<6 ms` icinde ulasilabilir kalir):

```bash
# 1. Isini tek cumleyle anlat -> paketler + proje bellegi (.z2o/memory) + olmazsa olmazlar + 3-harness AI talimatlari + PLAYBOOK.md
python3 tools/z2o_setup.py tailor "B2B SaaS kuruyorum, Next.js + Stripe MVP sonra SEO ve Instagram ile buyuyecegim" --with-instructions --budget balanced --target /yol/projen --apply

# 2. Dinamik evrim: yeni ozellik, kanal, kural veya stack eklendiginde sistemi canli buyut (rijit kalmaz)
python3 tools/z2o_setup.py evolve "Simdi Docker deploy, LinkedIn outreach ve KVKK uyumu ekliyoruz" --add-rule "Her PR'da migrasyon geri alma testi sart" --target /yol/projen --apply

# 3. Bellek, olmazsa olmazlar, AI sistem talimatlari ve guncel model yonlendirmesi (Codex / Claude Code / Antigravity)
python3 tools/z2o_setup.py memory note --kind decision --title "Odeme" --text "Stripe + iyzico hibrit" --target /yol/projen
python3 tools/z2o_setup.py must-haves --target /yol/projen
python3 tools/z2o_setup.py instructions --harness all --target /yol/projen --apply
python3 tools/z2o_setup.py models status --target /yol/projen
python3 tools/z2o_setup.py models set --harness codex --tier deep --model "gpt-5.4 (high reasoning)" --target /yol/projen --apply

# 4. Asamalar arasi guvenli gecis ve gerektikce skill cekme (LRU + GAP -> discover -> import -> contribute)
python3 tools/z2o_setup.py journey --target /yol/projen
python3 tools/z2o_setup.py transition --to launch --target /yol/projen --apply
python3 tools/z2o_setup.py need "stripe subscription webhook" --target /yol/projen --apply
python3 tools/z2o_setup.py discover "<eksik uzmanlik>" --online
python3 tools/z2o_setup.py contribute <skill-id>
```

Detayli rol x hedef receteleri ve 4 katmanli token mimarisi icin [docs/QUICKSTART.md](docs/QUICKSTART.md), topluluk katki standartlari icin [CONTRIBUTING.md](CONTRIBUTING.md) ve guvenlik modeli icin [SECURITY.md](SECURITY.md) dosyalarina bak.

## 2. 12 Birlesik `z2o-*` Plugini

| Plugin | Varsayilan | Icerik |
| :--- | :--- | :--- |
| `z2o-os` | acik | F0-F9 hayatta kalma OS, K0-K9 kapilari, Obsidian tek yonlu memory graph, kurucu ritmi, 6 cekirdek kural |
| `z2o-router` | acik | Tek birlesik 3-harness yonlendirici (`which-skill` + kurallar) |
| `z2o-commands` | acik | 36 operasyonel slash komutu + 29 JS workflow + 4 Python orkestrasyon is akisi |
| `z2o-guards` | kapali | 5 deterministik korkuluk profili (`code`, `content`, `social`, `devlint`, `ops`) |
| `z2o-startup-founder` | acik | 0-to-1 yasam dongusu, C-suite kurul, PRD/RICE kesfi, KVKK/GDPR/SOC2 uyum |
| `z2o-app-eng` | acik | Kod grafi (`graphify`), Repo Loop, TDD, debug, React/Next.js, mobil, MCP/Skill insasi |
| `z2o-ui-studio` | acik | Frontend tasarim, `shadcn/ui`, animasyon, web artefaktlari, varlik uretimi, a11y |
| `z2o-security` | acik | 7 Trail of Bits + Semgrep guvenlik denetim skilli |
| `z2o-outreach-growth` | acik | Kesin taslak kilitli B2B outreach, MEDDPICC satis, SEO/AI-GEO, CRO/fiyatlandirma, reklam |
| `z2o-media-ops` | acik | Turkce 5 rollu Reels, Hyperframes, video-use, Docker/Supabase/Cloudflare, GitHub ops |
| `z2o-game-3d` | kapali | Three.js 3D dunya, tarayici oyun mimarisi, Unity 2D/3D/URP koprusu |
| `z2o-mcp` | kapali | Proje bazli 15 MCP sunucu sablonu (magaza, abonelik, analitik, hata izleme, SEO) |

## 3. Tek Router Altinda 3 Harness Secenegi

Tum harness kurulum betikleri varsayilan olarak `--dry-run` calisir ve mevcut sistem dosyalarina dokunmaz:

```bash
python3 tools/z2o_harness.py status
python3 tools/z2o_harness.py route --harness antigravity --query "Yeni SaaS icin PRD ve MVP planla" --envelope
python3 tools/z2o_harness.py route --harness claude --query "PR oncesi guvenlik ve SQLi denetimi yap" --envelope
python3 tools/z2o_harness.py route --harness codex --query "Obsidian memory graph uzerinden proje durumunu cozumle" --envelope

# Tahribatsiz kurulum onizlemesi (mevcut kurulumlara dokunmaz)
python3 tools/z2o_harness.py install --harness antigravity
python3 tools/z2o_harness.py install --harness claude
python3 tools/z2o_harness.py install --harness codex
```

## 4. Zero-to-One OS ve Obsidian Memory Graph Komutlari

```bash
python3 tools/z2o_os.py init-os
python3 tools/z2o_os.py init /yol/yeni-urun --slug demo-saas --type saas --goal "Hedef"
python3 tools/z2o_os.py status --project /yol/yeni-urun
python3 tools/z2o_os.py gate package /yol/yeni-urun --gate K0
python3 tools/z2o_os.py gate approve /yol/yeni-urun --gate K0 --result pass --quote-file /yol/onay.txt
python3 tools/z2o_os.py rhythm day-start
python3 tools/z2o_os.py budget status
python3 tools/z2o_os.py dashboard

# Tek yonlu salt-okunur Obsidian Memory Graph + bagimsiz Antigravity/Z2O yazma katmani
python3 tools/z2o_os.py graph sync
python3 tools/z2o_os.py graph resolve "<proje-slug>" --fresh
python3 tools/z2o_os.py graph note "<proje-slug>" --kind decision --title "Karar" --text "Ozet"
```

## 5. Guvenlik ve Dogrulama

```bash
python3 tools/z2o_index.py --check
python3 tools/audit_vault.py --verify
python3 tools/leak_guard.py --all --strict-portable
python3 tools/test_z2o_os.py
python3 tools/test_obsidian_graph.py
python3 tools/test_harnesses.py
python3 tools/test_z2o_setup.py
python3 tools/eval_router.py --gate
```

## 6. Lisans

Zero-to-One OS cekirdek motoru, 3-harness yonlendirici, kurulum katmani ve ozgun `z2o-*` pluginleri **Apache License, Version 2.0** altinda lisanslanmistir; ayrintilar icin [LICENSE](LICENSE) ve ucuncu taraf atiflari icin [NOTICE](NOTICE) dosyalarina bakin.
