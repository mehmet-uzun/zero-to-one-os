#!/usr/bin/env python3
"""BM25 lookup over the bundled design data (styles, palettes, font pairings,
product-type reasoning, UX guidelines). Standard library only; reads local CSV
files and prints candidates. Writes nothing.

  python3 design_lookup.py "fintech dashboard dense" --domain reasoning
  python3 design_lookup.py "wellness booking calm" --domain color -n 3 --json
  python3 design_lookup.py "luxury editorial" --domain typography
"""
import argparse
import csv
import json
import math
import re
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"

DOMAINS = {
    "style": ("styles.csv", ["Style Category", "Type", "Keywords", "Best For", "AI Prompt Keywords"],
              ["Style Category", "Type", "Keywords", "Primary Colors", "Effects & Animation", "Best For",
               "Do Not Use For", "Accessibility", "CSS/Technical Keywords"]),
    "color": ("colors.csv", ["Product Type", "Notes"],
              ["Product Type", "Primary", "On Primary", "Secondary", "Accent", "Background", "Foreground",
               "Muted", "Border", "Destructive", "Notes"]),
    "typography": ("typography.csv", ["Font Pairing Name", "Category", "Mood/Style Keywords", "Best For",
                                       "Heading Font", "Body Font"],
                   ["Font Pairing Name", "Category", "Heading Font", "Body Font", "Mood/Style Keywords",
                    "Best For", "Google Fonts URL", "Notes"]),
    "reasoning": ("ui-reasoning.csv", ["UI_Category", "Recommended_Pattern", "Style_Priority", "Color_Mood",
                                        "Typography_Mood", "Key_Effects", "Anti_Patterns"],
                  ["UI_Category", "Recommended_Pattern", "Style_Priority", "Color_Mood", "Typography_Mood",
                   "Key_Effects", "Decision_Rules", "Anti_Patterns", "Severity"]),
    "ux": ("ux-guidelines.csv", ["Category", "Issue", "Description", "Platform"],
           ["Category", "Issue", "Platform", "Description", "Do", "Don't", "Severity"]),
}


def tokenize(text):
    return [w for w in re.sub(r"[^\w\s]", " ", str(text).lower()).split() if len(w) > 2]


def load(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def rank(rows, cols, query, k1=1.5, b=0.75):
    docs = [tokenize(" ".join(r.get(c, "") for c in cols)) for r in rows]
    n = len(docs)
    avg = sum(len(d) for d in docs) / n if n else 0
    df = {}
    for d in docs:
        for t in set(d):
            df[t] = df.get(t, 0) + 1
    scored = []
    for i, d in enumerate(docs):
        score = 0.0
        for t in tokenize(query):
            if t not in df:
                continue
            idf = math.log((n - df[t] + 0.5) / (df[t] + 0.5) + 1)
            f = d.count(t)
            score += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * len(d) / (avg or 1)))
        if score > 0:
            scored.append((score, i))
    scored.sort(key=lambda p: -p[0])
    return [(s, rows[i]) for s, i in scored]


def search(query, domain, limit=3, data_dir=DATA):
    fname, cols, out = DOMAINS[domain]
    path = Path(data_dir) / fname
    if not path.is_file():
        return {"error": f"data file not found: {path}"}
    hits = rank(load(path), cols, query)[:limit]
    return {"domain": domain, "query": query, "count": len(hits),
            "results": [{**{c: r.get(c, "") for c in out}, "score": round(s, 3)} for s, r in hits]}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("query")
    p.add_argument("--domain", "-d", choices=sorted(DOMAINS), default="reasoning")
    p.add_argument("--max-results", "-n", type=int, default=3)
    p.add_argument("--data-dir", default=str(DATA))
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    res = search(a.query, a.domain, a.max_results, a.data_dir)
    if "error" in res:
        print(res["error"], file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"domain: {res['domain']} | query: {res['query']} | found: {res['count']}")
        for i, row in enumerate(res["results"], 1):
            print(f"\n[{i}] score {row['score']}")
            for k, v in row.items():
                if k != "score" and v:
                    v = str(v)
                    print(f"- {k}: {v[:300]}{'...' if len(v) > 300 else ''}")
        if not res["count"]:
            print("No verified match. Retry once with a narrower query or another domain; otherwise label any guidance as a fallback.")
    return 0 if res["count"] else 1


if __name__ == "__main__":
    sys.exit(main())
