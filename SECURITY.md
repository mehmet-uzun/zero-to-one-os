# Guvenlik Politikasi (`SECURITY.md`)

Zero-to-One OS (`zero-to-one-os`), ajan otomasyonunu varsayilan olarak guvenli ve tahribatsiz tutmak uzere tasarlanmistir.

## 1. Yerlesik Guvenlik Katmanlari

- **Tasinabilir Sizinti Kilidi (`tools/leak_guard.py --strict-portable`):** `pre-commit`, `commit-msg` ve `pre-push` kancalari uzerinden gizli anahtarlari, ozel anahtarlari, kisisel ev-dizini yollarini ve yasakli terim hash'lerini engeller.
- **6 Kapili Skill Karantinasi (`tools/z2o_setup.py import`):** Dis kaynaklardan cekilen her skill kasaya girmeden once `.z2o/staging/` altinda frontmatter, engelli binary uzantilari, symlink, boyut siniri, `tools/audit_vault.py` zararli script taramasi + yetki dusurme (`chmod -x`), `leak_guard --strict-portable` ve prompt-injection desen taramasindan gecirilir.
- **Tahribatsiz Kurulum ve Geri Alma:** Kurulum katmani yalniz hedef proje dizinine yazar; hicbir zaman `rm -rf` kullanmaz ve devre disi birakilan skilleri `<proje>/.z2o/trash/` altina tasir.
- **Dis Veri ve Onay Siniri:** Harici GitHub aramasi (`--online`), uzak repo klonlama, `git push`, PR acma ve dis iletisim icerikleri kullanicinin acik onayi olmadan calistirilmaz.

## 2. Guvenlik Acigi Bildirimi

Bir guvenlik acigi, prompt-injection vektoru, zararli skill betigi veya veri sizintisi bulduysaniz:

1. Acigi herkese acik bir Issue veya PR icinde paylasmayin.
2. GitHub uzerinde **Private Vulnerability Reporting** (Security -> Advisories -> Report a vulnerability) ozelligini kullanin veya depo sahibine dogrudan ozel kanaldan ulasin.
3. Raporunuzda etkilenen dosya/komutu, en kucuk yeniden uretim adimlarini ve olasi etkiyi belirtin.
