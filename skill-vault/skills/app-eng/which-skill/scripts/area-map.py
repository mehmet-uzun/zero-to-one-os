#!/usr/bin/env python3
"""which-skill destek betiği: yöntem indeksinden işlevsel alan haritasını üretir.

  area-map.py                  alan satırları: tetik ifadeleri + "(dispatcher for: ...)" alt yöntem listesi
  area-map.py --json           aynısı JSON
  area-map.py --check FILE     FILE içinde `backtick` ile anılan yöntem adlarının indekste olup olmadığını denetler
  area-map.py --index PATH     indeks dosyası (varsayılan: bu dosyadan çekirdek plugin kökü/router/index.json)

Yerel overlay (MASTER_LOCAL_DIR ya da ~/.claude/master-local içindeki index.local.json) varsa eklenir.
Yalnız python3 standart kütüphanesi; ağ yok. Kümesi tabloda olmayan yöntemler "Other" alanına düşer.
"""
import json, os, re, sys
from pathlib import Path

# Küme -> işlevsel alan (12-15 alan hedefi; 5'ten az ya da 50'den çok anti-desen).
ALANLAR = [
    ("Idea, spec and planning", "shape an idea, requirements, spec, plan, product discovery and roadmap",
     ["planlama-fikir", "urun-yonetimi"]),
    ("Build and test", "implement a feature, tests first, API, UI, database, end-to-end tests",
     ["tdd-test", "e2e-tarayici-test", "backend-api", "frontend-ui", "veritabani"]),
    ("Debug and fix", "something is broken, error message, regression, slow, flaky",
     ["debug"]),
    ("Review, refactor and debt", "review a diff or PR, simplify, remove dead code, upgrade, tech debt",
     ["kod-inceleme", "refactor-borc"]),
    ("Git, release and docs", "commit, branch, worktree, pull request, changelog, release, README, runbook",
     ["git-surum", "dokumantasyon"]),
    ("Architecture and infrastructure", "system design, ADR, technology choice, CI/CD, containers, cloud, cost and observability",
     ["mimari", "devops-altyapi", "maliyet-gozlem"]),
    ("Security and compliance", "threat model, secrets, audit, guardrail hooks, contracts, privacy, quality management",
     ["guvenlik", "guvenlik-kapisi-hook", "hukuk-uyum"]),
    ("Research, data and charts", "research a topic, scrape or convert documents, analyze data, charts and diagrams",
     ["arastirma-web", "scraping-veri", "veri-analiz", "gorsellestirme"]),
    ("Documents, content and media", "docx, pptx, xlsx, pdf, copywriting, editing, images, video, audio",
     ["ofis-belge", "icerik-yazim", "gorsel-uretim", "video-ses"]),
    ("Marketing and growth", "SEO, social, cold email and sales, paid ads, CRO, app store optimization",
     ["seo-geo", "sosyal-medya", "e-posta-satis", "reklam-buyume", "aso-mobil"]),
    ("Strategy, finance and people", "company strategy, financial model, hiring, meetings, status reports",
     ["strateji-yonetim", "finans", "ik-ekip", "toplanti-iletisim"]),
    ("Agents, memory and automation", "multi-agent work, subagents, workflows, memory, handoff, lessons, scheduled jobs",
     ["orkestrasyon", "bellek-baglam", "ogrenme-iyilestirme", "otomasyon-is-akisi"]),
    ("LLM apps, MCP and authoring", "LLM application, RAG, MCP server, writing skills and prompts, routing",
     ["llm-uygulama", "mcp-entegrasyon", "skill-yazimi", "yonlendirme"]),
    ("Browser, computer and domain-specific", "drive a browser or desktop, science, health, cyber, games",
     ["tarayici-bilgisayar", "sektor-ozel", "diger"]),
]


def indeks_yolu():
    if "--index" in sys.argv:
        return Path(sys.argv[sys.argv.index("--index") + 1])
    return Path(__file__).resolve().parents[3] / "router" / "index.json"


def yukle():
    belgeler = json.loads(indeks_yolu().read_text(encoding="utf-8"))["belgeler"]
    yerel = Path(os.environ.get("MASTER_LOCAL_DIR") or Path.home() / ".claude" / "master-local") / "index.local.json"
    if yerel.exists():
        try:
            ek = json.loads(yerel.read_text(encoding="utf-8"))["belgeler"]
            adlar = {b["ad"] for b in ek}
            belgeler = [b for b in belgeler if b["ad"] not in adlar] + ek
        except Exception:
            pass
    return belgeler


def harita(belgeler):
    kume_alan = {k: i for i, (_, _, kumeler) in enumerate(ALANLAR) for k in kumeler}
    gruplar = {i: [] for i in range(len(ALANLAR))}
    diger = []
    for b in belgeler:
        i = kume_alan.get(b.get("kume", ""))
        (gruplar[i] if i is not None else diger).append(b)
    satirlar = []
    for i, (ad, tetik, _) in enumerate(ALANLAR):
        uyeler = sorted(gruplar[i], key=lambda b: (not b.get("kayitli"), b["ad"]))
        if uyeler:
            satirlar.append({"alan": ad, "tetik": tetik, "adet": len(uyeler),
                             "yontemler": [{"ad": b["ad"], "tur": b["tur"], "gunluk": bool(b.get("kayitli")), "oneri": b.get("oneri", True)} for b in uyeler]})
    if diger:
        satirlar.append({"alan": "Other", "tetik": "no cluster match", "adet": len(diger),
                         "yontemler": [{"ad": b["ad"], "tur": b["tur"], "gunluk": bool(b.get("kayitli")), "oneri": b.get("oneri", True)} for b in diger]})
    return satirlar


def metin(satirlar, sinir=14):
    cikti = []
    for s in satirlar:
        adlar = [("*" if y["gunluk"] else "") + y["ad"] for y in s["yontemler"]]
        fazla = f", +{len(adlar) - sinir} more" if len(adlar) > sinir else ""
        cikti.append(f"- **{s['alan']}** ({s['adet']}): {s['tetik']} (dispatcher for: {', '.join(adlar[:sinir])}{fazla})")
    cikti.append(f"\n{len(satirlar)} areas. * = registered (daily, always visible); others are library methods opened with Read.")
    if not 5 <= len(satirlar) <= 50:
        cikti.append("WARNING: area count outside 5-50 (anti-pattern).")
    return "\n".join(cikti)


def denetle(dosya, belgeler):
    adlar = {b["ad"] for b in belgeler}
    metni = Path(dosya).read_text(encoding="utf-8")
    anilan = sorted(set(re.findall(r"`([a-z][a-z0-9]+(?:-[a-z0-9]+)+)`", metni)))
    # Kuru ad adayları arasında yalnız yöntem adı gibi görünenler (en az bir tire); komut ve dosya adları elenir.
    eksik = [a for a in anilan if a not in adlar and not a.endswith((".py", ".md", ".json"))]
    print(json.dumps({"anilan": len(anilan), "eksik": eksik}, ensure_ascii=False))
    return 1 if eksik else 0


def main():
    belgeler = yukle()
    if "--check" in sys.argv:
        return denetle(sys.argv[sys.argv.index("--check") + 1], belgeler)
    satirlar = harita(belgeler)
    print(json.dumps(satirlar, ensure_ascii=False, indent=1) if "--json" in sys.argv else metin(satirlar))
    return 0


if __name__ == "__main__":
    sys.exit(main())
