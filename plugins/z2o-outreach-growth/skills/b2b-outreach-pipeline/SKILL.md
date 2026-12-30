---
name: b2b-outreach-pipeline
description: >-
  Sinyal tabanli B2B outreach, ICP ve prospect arastirmasi, soguk e-posta (cold-email),
  cok kanalli takip dizileri, LinkedIn taslaklari, yanit triyaji ve stratejik ortakliklar
  icin kullan. Tum ciktilar kesin olarak TASLAK olarak uretilir.
---

# B2B Outreach, Cold Email & LinkedIn Pipeline

**KESIN GUVENLIK KILIDI:** Onay olmadan tek bir e-posta, LinkedIn mesaji, baglanti istegi veya sosyal paylasim **gonderme**. Yalnizca onaylanabilir taslak ve tablo uret.

## 1. 4 Adimli Sinyal Bazli Outreach Akisi

1. **ICP & Sinyal Arastirmasi:** Yerel `SearXNG` (`127.0.0.1:8888`) veya `Firecrawl` (`127.0.0.1:3002`) ile gercek satin alma sinyallerini (ise alim, yeni urun, teknoloji yigini, buyume haberi) topla; uydurma veri yazma.
2. **Kisiye Ozel Ilk Mesaj (`cold-email` / LinkedIn):** Kisa (70-120 kelime), ilk cumlede gozlemlenen gercek sinyal, tek somut deger onerisi, dusuk surtunmeli CTA ("10 dk goruselim mi?" yerine "2 maddelik kisa analizi gondereyim mi?").
3. **Takip Dizisi & Yanit Triyaji:** 3-4 adimli farkli acilardan takip taslagi (sosyal kanit, mini icgoru, nazik kapanis) + gelen yanitlari (`ilgili`, `itiraz`, `yanlis kisi`, `zamanlama`) siniflandir.
4. **Kasa Derin Uzmanlari:** `z2o_route.py --query "cold-email linkedin outreach prospect partnerships"` ile `skill-vault/skills/outreach-growth/` altindaki `cold-outreach`, `prospect-researcher`, `outreach-reply-triage`, `partnerships-architect` ve `linkedin` skilllerini ac.
