---
name: startup-0to1-blueprint
description: >-
  Sifirdan bire (0-to-1) yeni startup, SaaS, mobil uygulama veya yapay zeka urunu
  kurarken 11 fazli yasam dongusunu, insan onay kapilarini ve repo-loop entegrasyonunu
  yonetir. Yeni fikir, MVP veya urunlestirme baslangicinda kullan.
---

# 0-to-1 Startup & AppBuilder Yasam Dongusu

Bu skill, fikirden ilk odeme yapan musteriye kadar olan sureci dagilmadan, faz faz ve onay kapili yurutur.

## 1. 0-to-1 Faz Siralamasi (Atlama Yasak)

1. **Hizala (`/grill-me`):** Kim icin, hangi aciyi cozuyor, ilk surumde (MVP) neler **yok**, gelir modeli ne? Tek tek sor, her soruda onerini ver.
2. **Pazar & Rakip Dogrulamasi:** Yerel `SearXNG` (`127.0.0.1:8888`) ve `Firecrawl` (`127.0.0.1:3002`) ile 3-5 gercek rakip ve fiyatlandirma benchmark'i cikar.
3. **Spec & Mimari (`/plan` + `repo-loop`):** `spec.md`, `plan.md` ve `PRD.md` olustur. Kullanici `SPEC FINALIZED` demeden tek satir kod yazma.
4. **Tasarim Referansi (`z2o-ui-studio` + `mobbin`):** En az 3 gercek ekran akisi incele, marka tokenlarini sabitle.
5. **Atomik Insa (`z2o-app-eng` + `/goal`):** Her iterasyonda tek gorev, once test (TDD), sonra kod, her fazda `/browser` kaniti.
6. **Guvenlik & Kalite Kapisi (`z2o-security`):** Yerel `semgrep` + `differential-review` + `coderabbit review --agent` (Critical/Major sifir).
7. **Lansman & Ilk 20 Musteri (`z2o-outreach-growth`):** `seo-and-ai-geo` + `cro-pricing-launch` + `b2b-outreach-pipeline` (taslak onayli).
8. **Icerik & Dagitim (`z2o-media-ops`):** `reels-tr-studio` + `hyperframes` ile urun tanitim videolari.

## 2. Kasa Derin Referanslari

Gerekli fazda su derin kasa skilllerini `read_file` ile ac:
- `<repo-root>/skill-vault/skills/startup-founder/` altindaki `app-builder`, `saas-scaffolder`, `business-plan-compiler`, `market-opportunity-research` ve `investor-committee-sim`.
- Yeni proje iskeleti baslatmak icin: `python3 <repo-root>/templates/init_startup_project.py <klasor> --type saas --goal "<hedef>"`.
