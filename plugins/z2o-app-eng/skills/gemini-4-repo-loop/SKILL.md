---
name: gemini-4-repo-loop
description: >-
  Google Gemini 4 (Neon, Carbon, Hydrogen) ile AI ajan ve uygulama gelistirme:
  google-genai SDK, google-adk, langextract, genkit, agent-starter-pack, A2A ve
  gemini-fullstack-langgraph-quickstart secimi ve proje bazli kurulumu icin kullan.
---

# Gemini 4 Repo Loop & Resmi SDK Mimarisi

10+1 Google reposunu globale kurma; sadece projenin asamasina uygun olani proje sanal ortamina ekle.

## 1. En Verimli Asama Sirasi

1. **Baslangic / Ornek:** `google-gemini/cookbook` + `google-gemini/gemini-cli`.
2. **Kalici Ajan Cekirdegi:** `pip install google-genai` (`googleapis/python-genai`) + `pip install google-adk` (`google/adk-python`).
3. **Metinden Yapilandirilmis Veri:** `pip install langextract` (kaynak konumuna bagli JSON cikarimi).
4. **Arastirma Uygulamasi:** `google-gemini/gemini-fullstack-langgraph-quickstart` (model adini guncel Gemini 4 ile dogrula).
5. **Urunlestirme & Bulut:** `genkit` veya `GoogleCloudPlatform/agent-starter-pack`.
6. **Cok Ajanli Protokol:** Tek ajan yetmeyince en son `A2A`.

## 2. Kasa ve Sablonlar

- Tam repo matrisi: `<repo-root>/templates/gemini4-repo-matrix.json`
- Resmi `google-gemini/gemini-skills` kasa yollari icin: `python3 <repo-root>/tools/z2o_route.py --query "gemini-skills adk genai"`
- Kod yazmadan once `context7` ile guncel SDK metodlarini dogrula.
