#!/usr/bin/env python3
"""Search the owner's own records across several stores. Standard library only. Reads only.

Each store (a folder or file of .md/.txt records) is ranked on its own by two
rankers, BM25 over the text (title, aliases and tags included) and a fuzzy
title match, and all rankings are merged with reciprocal rank fusion
(k=60). Scores from different stores are never compared directly. A quoted
phrase found verbatim, or a query equal to a title or alias, is pinned to the
top. Text is case- and accent-folded, so "karar" also finds "Karar" and
"kararı" needs its own spelling or a synonym line.

A store path that does not exist is an error (exit 2), never a silent empty
result. Generated catalogs (index.md, metrics.md) are skipped by default; the
vault index is read directly, not searched. Page header lines (> Raw:,
> Status: ...) are not indexed. Every run prints which stores were searched and how many records each held.

Usage:
    python3 recall_search.py --query "refresh token rotation" \
        --store wiki=~/vaults/eng/wiki --store memory=~/.claude/projects/<project>/memory \
        --store handoffs=docs/handoffs [--limit 10] [--json]
    python3 recall_search.py --query '"pricing power"' --store wiki=wiki --sort date   # oldest mention first
    python3 recall_search.py --query "RRF" --store notes=notes --synonyms synonyms.txt --since 2026-01-01

Synonyms file: one group per line, `RRF = reciprocal rank fusion = rank fusion`.
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import json
import math
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

K_RRF = 60
MAX_BYTES = 5_000_000
SKIP_DIRS = {".git", "node_modules", ".obsidian", "__pycache__", ".venv"}
STOP = set("""
a an and are as at be been but by can could did do does for from had has have he her his how i if in into is it its
me my no not of on or our she so than that the their them then there these they this to us was we were what when
where which who why will with would you your about also just more most over such only very
ve veya ile bir bu şu o da de ki mi mı mu mü için gibi daha çok en ama fakat ne nasıl neden hangi kadar olan olarak
ise ya hem değil var yok her şey ben sen biz siz onlar bunu şunu buna
""".split())
DATE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})")


def fold(s: str) -> str:
    s = s.replace("ı", "i").replace("İ", "I")
    s = unicodedata.normalize("NFKD", s.casefold())
    return "".join(ch for ch in s if not unicodedata.combining(ch))


def tokens(s: str) -> list:
    stop = {fold(w) for w in STOP}
    return [t for t in re.findall(r"\w+", fold(s), flags=re.UNICODE) if len(t) > 1 and t not in stop]


def frontmatter(text: str):
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end < 0:
        return {}, text
    fm = {}
    for line in text[3:end].splitlines():
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if m:
            v = m.group(2).strip()
            if v.startswith("[") and v.endswith("]"):
                fm[m.group(1)] = [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
            else:
                fm[m.group(1)] = v.strip("'\"")
    return fm, text[end + 4:]


HEADER_LINE = re.compile(r"(?m)^> (Raw|Status|Reason|Fingerprint|Monitored):.*$")


def load_store(label: str, root: Path, exts: set, skip_names: set = frozenset()):
    files = [root] if root.is_file() else [
        f for f in sorted(root.rglob("*"))
        if f.is_file() and not any(p in SKIP_DIRS or p.startswith(".") for p in f.relative_to(root).parts[:-1])]
    docs, skipped = [], 0
    for f in files:
        if f.suffix.lower().lstrip(".") not in exts or f.name.startswith(".") or (root.is_dir() and f.name.lower() in skip_names):
            continue
        if f.stat().st_size > MAX_BYTES:
            skipped += 1
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        fm, body = frontmatter(text)
        body = HEADER_LINE.sub("", body)
        title = fm.get("title") if isinstance(fm.get("title"), str) else ""
        if not title:
            m = re.search(r"^# (.+)$", body, flags=re.M)
            title = m.group(1).strip() if m else f.stem
        aliases = fm.get("aliases") if isinstance(fm.get("aliases"), list) else []
        tags = fm.get("tags") if isinstance(fm.get("tags"), list) else []
        date, date_source = "", ""
        for k in ("date", "updated", "created", "ingested"):
            v = fm.get(k)
            if isinstance(v, str) and DATE_RE.match(v):
                date, date_source = v[:10], f"frontmatter:{k}"
                break
        if not date:
            m = DATE_RE.match(f.name)
            if m:
                date, date_source = m.group(1), "filename"
            else:
                # File time is a proxy, not the record's own date: report it as such.
                date, date_source = dt.date.fromtimestamp(f.stat().st_mtime).isoformat(), "mtime"
        rel = str(f.relative_to(root)) if root.is_dir() else f.name
        indexed = " ".join([body, title, title, " ".join(aliases), " ".join(tags), f.stem.replace("-", " ")])
        toks = tokens(indexed)
        docs.append({"store": label, "path": str(f), "rel": rel.replace(os.sep, "/"), "title": title,
                     "aliases": aliases, "date": date, "date_source": date_source,
                     "text": body.strip(), "folded": fold(text),
                     "folded_body": fold(body.strip()),
                     "tf": Counter(toks), "len": len(toks)})
    return docs, skipped


def bm25(docs: list, query: list, k1: float = 1.5, b: float = 0.75) -> list:
    n = len(docs)
    if not n or not query:
        return []
    avg = sum(d["len"] for d in docs) / n or 1
    df = Counter()
    for d in docs:
        df.update(set(d["tf"]))
    out = []
    for i, d in enumerate(docs):
        s = 0.0
        for t in set(query):
            tf = d["tf"].get(t)
            if not tf:
                continue
            idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
            s += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * d["len"] / avg))
        if s > 0:
            out.append((i, s))
    out.sort(key=lambda x: -x[1])
    return out


def fuzzy(docs: list, q: str, floor: float = 0.6) -> list:
    fq = fold(q).strip()
    out = []
    for i, d in enumerate(docs):
        names = [d["title"], *d["aliases"], Path(d["rel"]).stem.replace("-", " ")]
        best = max(difflib.SequenceMatcher(None, fq, fold(nm)).ratio() for nm in names if nm)
        if best >= floor:
            out.append((i, best))
    out.sort(key=lambda x: -x[1])
    return out


def load_synonyms(path: str | None) -> list:
    if not path:
        return []
    groups = []
    for line in Path(path).expanduser().read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.lstrip().startswith("#"):
            parts = [p.strip() for p in re.split(r"[=,]", line) if p.strip()]
            if len(parts) > 1:
                groups.append(parts)
    return groups


def snippet(doc: dict, terms: list, phrases: list, width: int = 240) -> str:
    low = doc["folded_body"]
    idx = -1
    for p in phrases + terms:
        idx = low.find(fold(p))
        if idx >= 0:
            break
    text = doc["text"]
    if idx < 0:
        idx = 0
    start = max(0, idx - width // 3)
    s = " ".join(text[start:start + width].split())
    return ("..." if start else "") + s + ("..." if start + width < len(text) else "")


def main() -> int:
    ap = argparse.ArgumentParser(description="Search own records across stores with per-store ranking and RRF fusion")
    ap.add_argument("--query", required=True)
    ap.add_argument("--store", action="append", required=True, help="label=path (folder or file); repeatable")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--synonyms", help="file with lines like 'a = b = c'")
    ap.add_argument("--since", help="only records dated on or after YYYY-MM-DD")
    ap.add_argument("--until", help="only records dated on or before YYYY-MM-DD")
    ap.add_argument("--sort", choices=["rank", "date"], default="rank", help="date = oldest first among the hits")
    ap.add_argument("--ext", default="md,markdown,txt", help="comma-separated extensions to read")
    ap.add_argument("--skip-names", default="index.md,metrics.md",
                    help="file names never treated as records (generated catalogs); empty string keeps all")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    exts = {e.strip().lower().lstrip(".") for e in args.ext.split(",") if e.strip()}
    skip_names = {n.strip().lower() for n in args.skip_names.split(",") if n.strip()}
    phrases = re.findall(r"\"([^\"]+)\"", args.query)
    qtext = args.query
    for grp in load_synonyms(args.synonyms):
        if any(fold(term) in fold(args.query) for term in grp):
            qtext += " " + " ".join(grp)
    qtoks = tokens(qtext)
    if not qtoks and not phrases:
        print("[error] the query has no searchable words", file=sys.stderr)
        return 2

    stores, all_docs = [], []
    for spec in args.store:
        if "=" not in spec:
            print(f"[error] --store needs label=path, got {spec!r}", file=sys.stderr)
            return 2
        label, path = spec.split("=", 1)
        root = Path(path).expanduser()
        if not root.exists():
            print(f"[error] store {label}: {root} not found. Report it as unavailable, not as 'no records'.",
                  file=sys.stderr)
            return 2
        docs, skipped = load_store(label.strip(), root.resolve(), exts, skip_names)
        if args.since:
            docs = [d for d in docs if d["date"] >= args.since]
        if args.until:
            docs = [d for d in docs if d["date"] <= args.until]
        stores.append({"label": label.strip(), "path": str(root), "records": len(docs), "skipped_large": skipped})
        all_docs.append(docs)

    fused = defaultdict(float)
    signals = defaultdict(dict)
    pinned = {}
    for s_idx, docs in enumerate(all_docs):
        for name, ranking in (("bm25", bm25(docs, qtoks)), ("title", fuzzy(docs, args.query.replace('"', "")))):
            for rank, (i, _score) in enumerate(ranking, start=1):
                fused[(s_idx, i)] += 1.0 / (K_RRF + rank)
                signals[(s_idx, i)][name] = rank
        fq = fold(args.query.replace('"', "")).strip()
        for i, d in enumerate(docs):
            if fq and fq in [fold(n) for n in [d["title"], *d["aliases"]]]:
                pinned[(s_idx, i)] = "title or alias match"
            elif phrases and all(fold(p) in d["folded"] for p in phrases):
                pinned[(s_idx, i)] = "quoted phrase found"
                fused.setdefault((s_idx, i), 0.0)

    keys = sorted(fused, key=lambda k: (k not in pinned, -fused[k]))[: args.limit]
    if args.sort == "date":
        keys.sort(key=lambda k: all_docs[k[0]][k[1]]["date"])
    hits = []
    for rank, k in enumerate(keys, start=1):
        d = all_docs[k[0]][k[1]]
        hits.append({"rank": rank, "store": d["store"], "path": d["path"], "rel": d["rel"], "title": d["title"],
                     "date": d["date"], "date_source": d["date_source"],
                     "rrf": round(fused[k], 5), "signals": signals.get(k, {}),
                     "pinned": pinned.get(k), "snippet": snippet(d, qtoks, phrases)})
    for s in stores:
        s["hits"] = sum(1 for h in hits if h["store"] == s["label"])

    if args.json:
        print(json.dumps({"query": args.query, "expanded_terms": qtoks, "stores": stores, "hits": hits},
                         indent=2, ensure_ascii=False))
    else:
        print(f"query: {args.query}")
        for h in hits:
            pin = f"  [pinned: {h['pinned']}]" if h["pinned"] else ""
            undated = ", file time only: treat as undated" if h["date_source"] == "mtime" else ""
            print(f"\n{h['rank']:>2}. [{h['store']}] {h['rel']}  ({h['date']}{undated}){pin}")
            print(f"    {h['title']}")
            print(f"    {h['snippet']}")
        if not hits:
            print("\nno matching records; try 2-3 alternative terms or a synonym line before concluding")
        print("\nstores searched: " + "; ".join(
            f"{s['label']} ({s['records']} records, {s['hits']} hits"
            + (f", {s['skipped_large']} too large" if s["skipped_large"] else "") + ")" for s in stores))
    return 0


if __name__ == "__main__":
    sys.exit(main())
