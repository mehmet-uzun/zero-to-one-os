---
name: gate-and-integrity-auditor
description: "K0-K9 faz kapilarini ayri baglamda (appb-gate-reviewer) denetlemek, SHA-256 artefakt butunlugunu dogrulamak ve pre-mortem / kill-criteria stres testi yapmak icin kullan."
---

# Kapi ve Butunluk Denetcisi (`gate-and-integrity-auditor`)

Bir ciktinin ayni baglamda kendi kendini onaylamasini engeller; her kapi oncesi bagimsiz kanit ve stres testi ister.

## 1. Denetim Sirasi

1. **Deterministik Kontrol:** `python3 tools/z2o_os.py gate check <proje> --gate <K>` calistir; eksik dosya, yetersiz boyut, eksik baslik veya SHA-256 sapmasi varsa dur ve once onu gider.
2. **Ayri Baglam Incelemesi:** `invoke_subagent` (`research` veya `self`) ile `skill-vault/agents/appb-gate-reviewer.md` rolunu cagir; her kriter icin `PASS`, `CONCERNS` veya `FAIL` kararini somut dosya/satir kanitiyla yazdir.
3. **Kapi Paketi Uretimi:** `python3 tools/z2o_os.py gate package <proje> --gate <K> --reviewer-file <inceleme.md>` calistir.
4. **Insan Karari Bekleme:** Paketi, riskleri, `kill_criteria` durumunu ve oneriyi kullaniciya sun ve DUR. Kullanici acik cumlesiyle karar verdiginde cumleyi birebir dosyaya yazip `z2o_os.py gate approve --quote-file <dosya>` ile isle.
