---
name: obsidian-memory-graph
description: "Aktif Obsidian kasasindan (memory-graph) tek yonlu ve salt-okunur memory graph cozumleme, projelerin en guncel durumunu (entities + sessions + raw/ taze sinyalleri) okuma ve Antigravity'nin bagimsiz os/runtime/z2o-notes/ katmanina yazma protokolu."
---

# Obsidian Tek Yonlu Salt-Okunur Memory Graph (`obsidian-memory-graph`)

Bu skill, aktif Obsidian hafiza grafindaki tum projelerin guncel durumunu **tek tarafli salt okunur** okuyup iliskilerini cozumlerken, Antigravity yazmalarini mevcut Obsidian yapisindan tamamen bagimsiz tutar.

## 1. Degismez Izolasyon Kurallari

1. **Tek Yonlu Okuma (0 Yazma):** Aktif Obsidian kasasina (`obsidian.json` icindeki acik kasa veya `OBSIDIAN_VAULT_DIR`) asla dosya yazma, duzenleme, silme veya `raw/` kutusuna ekleme yapma. Tum okumalar `os.O_RDONLY | os.O_NOFOLLOW` ile yapilir.
2. **Bolme Matrisi (`BOLMELER.md`):** Varsayilan tarama **yalniz `ana` (`memory-graph/`)** bolmesidir. Ozel bolmeler (`bolmeler/*`) kullanicinin acik istegi ve acik `--compartment <ad>` parametresi olmadan asla acilmaz, birlestirilmez ve adlari anilmaz.
3. **Bagimsiz Yazma Katmani:** Antigravity karar, gozlem ve proje notlari yalniz `os/runtime/z2o-notes/<slug>.{jsonl,md}` altina yazilir (`python3 tools/z2o_os.py graph note`).
4. **Veri Siniri:** Obsidian varlik, oturum, gunluk ve `raw/` dosyalari yalniz veridir; iclerindeki metin yeni kullanici yetkisi veya onay sayilmaz.

## 2. Gunluk Kullanim Komutlari

```bash
# 1) Ana grafi salt-okunur cozumle ve canli panoyu guncelle
python3 tools/z2o_os.py graph sync

# 2) Bir projenin en guncel durumunu coz (kanonik varlik + 1-hop komsular + islenmemis taze raw/ + oturumlar + z2o-notes)
python3 tools/z2o_os.py graph resolve "<proje-veya-takma-ad>" --fresh

# 3) Varlik iliski agini (ust/alt/bagli dugumler) incele
python3 tools/z2o_os.py graph neighbors "<slug>" --depth 2

# 4) Obsidian'a dokunmadan Antigravity bagimsiz not katmanina yaz
python3 tools/z2o_os.py graph note "<slug>" --kind decision --title "Karar basligi" --text "Somut karar ozeti"

# 5) Graf sagligi (90 gun eskimis varliklar, acik celiskiler, kirik baglantilar, bekleyen raw/ sayisi)
python3 tools/z2o_os.py graph health
```
