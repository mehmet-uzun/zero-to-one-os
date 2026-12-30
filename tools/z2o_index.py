#!/usr/bin/env python3
"""Deterministic skill-vault index builder (registry.json + bm25_index.json).

Rebuilds the router's 0-token BM25 index from the skills that actually exist under
skill-vault/skills/. Existing registry entries are kept verbatim (stable ranking);
new SKILL.md folders (community imports, scaffolds) are parsed and appended; folders
that disappeared are dropped. Output is byte-stable for the same input, so CI can run
`--check` and contributors never fight over timestamps.

Usage:
  python3 tools/z2o_index.py            # rebuild in place
  python3 tools/z2o_index.py --check    # exit 1 if the committed index is stale
"""

from __future__ import annotations

import argparse
import hashlib
import json
import marshal
import math
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VAULT = ROOT / "skill-vault"
SKILLS_DIR = VAULT / "skills"
REGISTRY = VAULT / "registry.json"
BM25_JSON = VAULT / "bm25_index.json"
BM25_MARSHAL = VAULT / "bm25_index.marshal"

sys.path.insert(0, str(ROOT / "tools"))
from z2o_route import normalize_text, tokenize  # noqa: E402

CLUSTER_HINTS = [
    ("guvenlik", ("security", "vuln", "audit", "secret", "owasp", "threat")),
    ("seo-geo", ("seo", "geo", "search console", "schema")),
    ("e-posta-satis", ("sales", "outreach", "cold", "email", "prospect", "deal")),
    ("frontend-ui", ("ui", "ux", "frontend", "css", "tailwind", "component")),
    ("devops-altyapi", ("docker", "deploy", "ci", "kubernetes", "infra", "cloud")),
    ("tdd-test", ("test", "tdd", "e2e", "coverage")),
    ("debug", ("debug", "bug", "crash", "root cause")),
    ("urun-yonetimi", ("prd", "product", "roadmap", "discovery", "user story")),
    ("llm-uygulama", ("llm", "agent", "rag", "prompt", "embedding", "mcp")),
    ("video-ses", ("video", "audio", "reels", "podcast")),
]


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---"):
        return {}, text
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?", text, re.DOTALL)
    if not m:
        return {}, text
    meta: dict[str, str] = {}
    cur_key = None
    cur: list[str] = []
    for line in m.group(1).splitlines():
        km = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", line)
        if km and not line.startswith((" ", "\t")):
            if cur_key:
                meta[cur_key] = " ".join(cur).strip().strip('"').strip("'")
            cur_key = km.group(1)
            val = km.group(2).strip()
            cur = [] if val in (">", ">-", "|", "|-") else [val]
        elif cur_key and line.startswith((" ", "\t")):
            cur.append(line.strip())
    if cur_key:
        meta[cur_key] = " ".join(cur).strip().strip('"').strip("'")
    return meta, text[m.end():]


def source_of(text: str) -> str:
    m = re.search(r"^\s+source\s*:\s*\"?([^\"\n]+)\"?\s*$", text, re.MULTILINE)
    return m.group(1).strip() if m else "community:local"


def classify_cluster(blob: str) -> str:
    norm = normalize_text(blob)
    for cluster, needles in CLUSTER_HINTS:
        if any(n in norm for n in needles):
            return cluster
    return "diger"


def entry_from_skill(skill_md: Path) -> dict | None:
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    meta, body = parse_frontmatter(text)
    name = (meta.get("name") or skill_md.parent.name).strip()
    desc = re.sub(r"\s+", " ", meta.get("description") or "").strip()
    if not name or not desc:
        return None
    rel = skill_md.relative_to(ROOT).as_posix()
    pillar = skill_md.relative_to(SKILLS_DIR).parts[0]
    headings = " ".join(h.strip("# ").strip() for h in re.findall(r"^#{1,3}\s+.+$", body, re.MULTILINE))[:300]
    return {
        "id": skill_md.parent.name,
        "name": name,
        "description": desc[:500],
        "pillar": pillar,
        "cluster": classify_cluster(f"{name} {desc}"),
        "source": source_of(text),
        "path": rel,
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()[:16],
        "headings": headings,
    }


def collect(registry: dict) -> list[dict]:
    on_disk = {p.parent.relative_to(ROOT).as_posix() + "/SKILL.md": p for p in SKILLS_DIR.glob("*/*/SKILL.md")}
    kept: dict[str, dict] = {}
    for item in registry.get("skills", []):
        if item.get("path") in on_disk:
            kept[item["path"]] = item
    for rel, p in sorted(on_disk.items()):
        if rel not in kept:
            e = entry_from_skill(p)
            if e:
                kept[rel] = e
    seen_ids: set[str] = set()
    out = []
    for item in sorted(kept.values(), key=lambda x: (x["pillar"], x["id"])):
        if item["id"] in seen_ids:
            continue
        seen_ids.add(item["id"])
        out.append(item)
    return out


def build(registry: dict) -> tuple[dict, dict]:
    skills = collect(registry)
    reg = dict(registry)
    reg["totalSkills"] = len(skills)
    reg["bySource"] = dict(Counter(s["source"].split(":", 1)[0] for s in skills))
    reg["byPillar"] = dict(Counter(s["pillar"] for s in skills))
    reg["byCluster"] = dict(Counter(s["cluster"] for s in skills))
    reg["skills"] = skills

    docs = []
    df: Counter[str] = Counter()
    total = 0
    for it in skills:
        weighted = f"{it['id']} {it['id']} {it['id']} {it['pillar']} {it['cluster']} {it['description']} {it['description']} {it.get('headings', '')}"
        tf = Counter(tokenize(weighted))
        dl = sum(tf.values()) or 1
        total += dl
        df.update(tf.keys())
        docs.append({
            "id": it["id"], "pillar": it["pillar"], "cluster": it["cluster"], "source": it["source"],
            "path": it["path"], "desc": it["description"][:180], "dl": dl, "tf": dict(tf.most_common(45)),
        })
    n = len(docs) or 1
    bm25 = {
        "version": "1.0.0",
        "generatedAt": registry.get("generatedAt", ""),
        "docCount": n,
        "avgdl": round(total / n, 2),
        "idf": {t: round(math.log(1.0 + (n - f + 0.5) / (f + 0.5)), 4) for t, f in df.items()},
        "docs": docs,
    }
    return reg, bm25


def rebuild_in_place() -> dict:
    """Silently rebuild registry.json, bm25_index.json, and bm25_index.marshal."""
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    reg, bm25 = build(registry)
    reg_txt = json.dumps(reg, indent=2, ensure_ascii=False) + "\n"
    bm25_txt = json.dumps(bm25, separators=(",", ":"), ensure_ascii=False)
    REGISTRY.write_text(reg_txt, encoding="utf-8")
    BM25_JSON.write_text(bm25_txt, encoding="utf-8")
    BM25_MARSHAL.write_bytes(marshal.dumps(bm25))
    return {"status": "REBUILT", "skills": reg["totalSkills"], "docs": bm25["docCount"]}


def main() -> None:
    ap = argparse.ArgumentParser(description="Rebuild skill-vault registry + BM25 index deterministically")
    ap.add_argument("--check", action="store_true", help="Exit 1 if committed index differs from a fresh build")
    args = ap.parse_args()

    if args.check:
        registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
        reg, bm25 = build(registry)
        reg_txt = json.dumps(reg, indent=2, ensure_ascii=False) + "\n"
        bm25_txt = json.dumps(bm25, separators=(",", ":"), ensure_ascii=False)
        stale = []
        if REGISTRY.read_text(encoding="utf-8") != reg_txt:
            stale.append("registry.json")
        if not BM25_JSON.is_file() or BM25_JSON.read_text(encoding="utf-8") != bm25_txt:
            stale.append("bm25_index.json")
        print(json.dumps({"status": "STALE" if stale else "OK", "stale": stale, "skills": reg["totalSkills"]}))
        raise SystemExit(1 if stale else 0)

    print(json.dumps(rebuild_in_place()))


if __name__ == "__main__":
    main()
