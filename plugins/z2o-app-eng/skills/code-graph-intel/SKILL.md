---
name: code-graph-intel
description: >-
  100+ dosyalik buyuk kod tabanlarinda kor dosya okuma yerine yerel Graphify CLI
  (Tree-sitter AST, 0 LLM token) ile kalici kod haritasi, cagri yolu ve degisiklik
  etki analizi yapmak icin kullan.
---

# Yerel Kod Grafi & Token Ekonomisi (`graphify`)

Buyuk depolarda tek bir degisiklik icin onlarca dosyayi bastan sona okumak yerine once yerel AST haritasini sorgula.

## 1. Kurulum ve Komutlar (Yerel, Kod Disari Cikmaz)

Yerel binary dogrulandi: `~/.local/bin/graphify` ve `~/.local/bin/graphify-mcp`.

```bash
# Proje kokunde grafili analiz ve tazeleme:
~/.local/bin/graphify explain "<sembol_veya_dosya>" --graph graphify-out/graph.json
~/.local/bin/graphify path "<A>" "<B>" --graph graphify-out/graph.json
```

## 2. Zorunlu Kurallar

1. **Kapsam Esigi:** 2-10 dosyalik kucuk projede gereksizdir; 50-100+ dosyalik depolarda kullan.
2. **Tazelik:** Kod degistiyse eski grafa guvenme; `--update` ile graflari yenile.
3. **Kenar Etiketleri:** `EXTRACTED` deterministik AST bagidir; `INFERRED` ve `AMBIGUOUS` etiketlerini kanit sanma, ilgili satiri `read_file` ile dogrula.
4. **Gizlilik:** `.env`, anahtarlar ve gizli dosyalari grafa dahil etme; `graphify-out/` ciktisini commit etmeden once incele (varsayilan `.gitignore` icinde tut).
5. **Derin Referans:** Tam kullanim icin `<repo-root>/skill-vault/skills/security-intel/graphify/SKILL.md` dosyasini oku.
