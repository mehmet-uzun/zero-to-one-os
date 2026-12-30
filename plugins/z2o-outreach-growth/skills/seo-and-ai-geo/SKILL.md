---
name: seo-and-ai-geo
description: >-
  Teknik SEO denetimi, trafik dususu teshisi, ChatGPT/Perplexity/Google AI Overviews
  icin GEO (AI-SEO) alintilanma optimizasyonu, schema markup ve programatik SEO icin kullan.
---

# Teknik SEO & AI-SEO (GEO) Hakimiyet Hatti

1. **Veri Toplama Onceligi:** Once yerel `SearXNG` (`127.0.0.1:8888`) ve yerel `Firecrawl` (`127.0.0.1:3002`) kullan. Ucretli API/DataForSEO cagrisindan once `~/.claude/ops/budget.json` kontrol et ve onay al.
2. **Teknik SEO Oncelik Sirasi:** Taranabilirlik (`robots.txt`, sitemap, HTTP durum) -> Teknik temel (CWV, mobil, canonical) -> Sayfa ici (baslik, ic link, niyet) -> Schema (JSON-LD) -> Otorite.
3. **AI-SEO (GEO) Kontrol Listesi:** AI tarayicilarina erisim kontrolu, HTML'de erken ve alintilanabilir net cevap bloklari, varlik (entity) netligi, guncel tarihli veriler ve dogrulanabilir dis referanslar. (Garanti vaadi verme, olculebilir denetim listesi sun.)
4. **Kasa Uzmanlari (25+ `claude-seo` + `marketingskills`):** `z2o_route.py --query "seo geo schema programmatic"` ile `skill-vault/skills/outreach-growth/` icindeki uzman skillleri ac.
