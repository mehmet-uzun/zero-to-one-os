---
name: zero-to-one-os
description: "Antigravity Zero-to-One Startup Survival Operating System (z2o-os) cekirdek protokolu. F0-F9 faz gecisleri, K0-K9 insan kapilari, K4 oncesi kod kilidi, SHA-256 artefakt butunlugu, taslak kilitli outbox ve portfoy panosu yonetimi icin kullan."
---

# Zero-to-One Startup Survival Operating System (`z2o-os`)

Bu skill, bir startup veya urunun fikirden ilk tekrarlanabilir gelire kadar hayatta kalmasini saglayan deterministik omurgayi yonetir.

## 1. Degismez Cekirdek Kurallar

1. **K4 Kod Yazma Kilidi:** `.z2o-os/state.json` icinde `code_write_lock: true` oldugu surece (K4 Spec/UX/Mimari kapisi insan onayiyla gecilmeden) uretim kodu yazma.
2. **SHA-256 Artefakt Butunlugu:** Her faz ciktisi `python3 tools/z2o_os.py artifact <proje> --id <id> --file <yol>` ile kaydedilir. Onayli bir artefakt sonradan degisirse ilgili kapi otomatik `REOPENED_SHA_DRIFT` olur.
3. **Enjeksiyon Korumali Insan Onayi:** Kapi karari (`K0-K9`) veya aksiyon onayi (`G0-G4`) asla kabuk argumaniyla veya ajan tahminiyle yazilmaz. Kullanicinin o oturumdaki acik cumlesi ayri bir dosyaya yazilip `--quote-file` ile verilir.
4. **Tek Kullanimlik Aksiyon Jetonlari:** Her dis gonderim (`G1`), deploy/push (`G2`), kural terfisi (`G3`) ve kalici ayar/ucretli cagri (`G4`) ayri onay alir ve tek kez tuketilir.
5. **Salt Okunur Butce Kalkani:** Ucretli API cagrisindan once `python3 tools/z2o_os.py budget status` calistirilir (%80 uyari, %100 dur).

## 2. Faz Akisi (F0 - F9)

| Faz | Kapi | Odak ve Hayatta Kalma Sorusu | Lider Rol |
| :--- | :--- | :--- | :--- |
| `F0` | `K0` | Kapsam, odeyen kisi, non-goals ve erken oldurme kriteri (`00-intake.md`) | `appb-product-director` |
| `F1A` / `F1B` | `K1A` / `K1B` | Gercek kullanici acisi, rakip ve odeme istegi kaniti (veya mevcut urun teshisi) | `appb-research-lead` |
| `F2` | `K2` | Konumlandirma, fiyat, birim ekonomi ve 2-4 haftalik WBS efor bandi | `appb-strategy-lead` |
| `F3` | `K3` | Isim on taramasi, mesaj evi ve marka ses karti | `appb-brand-lead` |
| `F4` | `K4` | **Kod kilidi kapisi:** Mobbin akislari + `spec.md` + `plan.md` + `PRD.md` (`SPEC FINALIZED`) | `appb-design-lead` |
| `F5` | `K5` | Atomik insa (`repo-loop` + TDD + `/browser` + `semgrep` + `coderabbit` + `leak_guard`) | `appb-build-lead` |
| `F6` | `K6` | KVKK/GDPR/Magaza uyumu, analitik olay semasi, SEO/GEO ve geri alma plani | `appb-compliance-specialist` |
| `F7` | `K7` | G1/G2 onayli kontrollu lansman ve ilk musteri kohortu | `appb-growth-director` |
| `F8` | `K8` | Taslak kilitli `outbox` ile tekrarlanabilir outreach, icerik ve CRO deneyleri | `appb-growth-lead` |
| `F9` | `K9` | Haftalik PMF metrikleri ve `os_board_review.py` ile `SCALE / ITERATE / PIVOT / KILL` | `appb-growth-director` |

## 3. Operasyon Komutlari

```bash
python3 tools/z2o_os.py init-os
python3 tools/z2o_os.py init <proje-klasoru> --slug <slug> --type saas|mobile|agent|game3d|content --goal "<hedef>"
python3 tools/z2o_os.py status --project <proje-klasoru>
python3 tools/z2o_os.py artifact <proje-klasoru> --id <artefakt-id> --file <gorece-yol>
python3 tools/z2o_os.py gate check <proje-klasoru> --gate K0
python3 tools/z2o_os.py gate package <proje-klasoru> --gate K0
python3 tools/z2o_os.py gate approve <proje-klasoru> --gate K0 --result pass --quote-file <onay.txt>
python3 tools/z2o_os.py outbox add <proje-klasoru> --channel email --title "<baslik>"
python3 tools/z2o_os.py dashboard
```
