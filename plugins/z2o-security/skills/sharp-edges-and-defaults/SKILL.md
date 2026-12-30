---
name: sharp-edges-and-defaults
description: >-
  Tehlikeli API kullanimlarini (sharp edges) ve yeni proje/servis kurulumlarindaki
  guvensiz varsayilan ayarlari (insecure defaults) yakalamak icin kullan.
---

# Tehlikeli API & Guvensiz Varsayilanlar Denetimi

1. **Ayar Hijyeni:** CORS `*` + credentials, debug modu acik uretim yapilandirmasi, zayif JWT/session ayarlari, varsayilan parolalar, eksik rate-limit ve RLS kapali tablolarini tara.
2. **Tehlikeli API'ler:** `eval`, `dangerouslySetInnerHTML`, `shell=True`, string birlestirmeli SQL sorgulari, `pickle.loads`, dogrulanmamis SSRF URL'leri ve kodda kalmis `sk_live_`/API anahtarlarini yerel `~/.local/bin/semgrep` ile tara.
3. **Kasa Uzmanlari:** `skill-vault/skills/security-intel/` altindaki `sharp-edges`, `insecure-defaults` ve `static-analysis` skilllerini detay incelemede oku.
4. **Yetki Siniri:** Fuzzing (`ffuf`) yalnizca sahip oldugun veya acik yazili yetkili oldugun hedefte kullanilir.
