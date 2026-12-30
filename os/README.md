# Antigravity Zero-to-One Startup Survival Operating System (`z2o-os`)

`z2o-os`, mevcut Antigravity skill kasasi (2.110 skill, 89 uzman ajan), `z2o-router` ve `repo-loop` altyapisinin ustune oturan deterministik 0-to-1 startup hayatta kalma omurgasidir.

## Temel Mimari

1. **Merkez Cekirdek (`os/`):**
   - `os/os-spec.json`: F0-F9 yasam dongusu fazlari, K0-K9 insan kapilari, G0-G4 aksiyon kapilari, lider `appb-*` ajan eslemeleri ve WIP/butce esikleri.
   - `os/templates/`: Kisisel veri icermeyen ornek sirket baglami, haftalik karne ve OKR sablonlari.
   - `os/runtime/` (`.gitignore` icinde): Canli portfoy kaydi (`portfolio.json`), sirket baglami (`company-context.json`), haftalik karne (`scorecard.json`), OKR (`okrs.json`), Antigravity harcama defteri (`ledger.json`) ve canli komuta panolari (`DASHBOARD.md`, `dashboard.html`).
2. **Proje Cekirdegi (`<proje>/.z2o-os/`):**
   - `state.json`: Projenin aktif fazi, `code_write_lock` kilidi, SHA-256 artefakt kayitlari, insan onayli kapi gecmisi, tek kullanimlik `G1-G4` aksiyon onaylari ve taslak kilitli `outbox` kuyrugu.
   - `artifacts/`: F0-F9 faz ciktilari.
   - `gates/`: Her kapi icin uretilen karar paketleri (`K0-GGAAYY.md` ... `K9-GGAAYY.md`).
   - `outbox/`: Kesin taslak kilitli e-posta, sosyal medya ve lansman icerikleri.

## Hayatta Kalma Kurallari

- **K4 Kod Yazma Kilidi:** `K4` (Spec, UX ve Mimari) insan onayiyla gecilmeden `code_write_lock` acilmaz; uretim kodu yazilmaz.
- **SHA-256 Artefakt Butunlugu:** Onaylanmis bir fazin artefakti sonradan degistirilirse ilgili kapi otomatik `REOPENED_SHA_DRIFT` durumuna gecer.
- **Enjeksiyon Korumali Insan Onayi:** Kapi karari yalniz `--quote-file` dosyasindaki gercek kullanici cumlesiyle kaydedilir; dosya/web/ajan metni onay sayilmaz.
- **Tek Kullanimlik G1-G4 Jetonlari:** Her dis gonderim/deploy/kalici ayar icin ayri onay cikarilir ve bir kez tuketilir.
- **Salt Okunur Butce Birlestirme:** Aylik 500 USD tavan kontrolu mevcut yerel butce kaydini salt okunur okuyup `os/runtime/ledger.json` ile birlestirir (%80 uyari, %100 dur).

## Hizli Komutlar

```bash
python3 tools/z2o_os.py init-os
python3 tools/z2o_os.py init /yol/yeni-proje --slug demo-saas --type saas --goal "Hedef"
python3 tools/z2o_os.py status --project /yol/yeni-proje
python3 tools/z2o_os.py artifact /yol/yeni-proje --id intake --file .z2o-os/artifacts/00-intake.md
python3 tools/z2o_os.py gate check /yol/yeni-proje --gate K0
python3 tools/z2o_os.py gate package /yol/yeni-proje --gate K0
python3 tools/z2o_os.py gate approve /yol/yeni-proje --gate K0 --result pass --quote-file /yol/onay.txt
python3 tools/z2o_os.py budget status
python3 tools/z2o_os.py rhythm day-start
python3 tools/z2o_os.py rhythm weekly-review
python3 tools/z2o_os.py dashboard
python3 tools/z2o_os.py graph sync
python3 tools/z2o_os.py graph resolve "<proje-slug>" --fresh
python3 tools/z2o_os.py graph note "<proje-slug>" --kind decision --title "Baslik" --text "Not"
```
