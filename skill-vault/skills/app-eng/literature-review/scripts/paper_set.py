#!/usr/bin/env python3
"""paper_set.py - deterministic bookkeeping for a literature review run.

Stdlib only. No network, no LLM calls. Reads one results file that the agent
appends to after every search, and answers four questions:

  dedupe     which papers are unique (DOI -> index id -> exact title ->
             normalized title + first author + year), found in which indexes
  score      0-7 relevance score (topical 0-3 from the agent's grade,
             recency 0-2, source weight 0-2) and the >= 4 threshold
  aggregate  cross-search signals: repeat hits (>= 3 sub-areas), recurring
             authors, citations per year
  audit      three counts (searches / unique papers / cited) and screening
             flow; exits 1 when a cited paper was not received this session

Results file (JSON):
{
  "session": "lr-example",
  "searches": [
    {"n": 1, "index": "openalex", "query": "graph neural networks",
     "filters": "from_publication_date:2021-01-01", "sub_area": "Solution",
     "kind": "recon|sub-area|review|era|follow-up|snowball|spare",
     "status": "ok|empty|error",
     "papers": [
       {"title": "...", "authors": ["J. Doe"], "year": 2023,
        "doi": "10.1234/abcd", "pmid": "", "arxiv": "", "openalex": "W123",
        "citations": 42, "url": "https://doi.org/10.1234/abcd",
        "venue": "...", "type": "article|preprint|review|book|other"}
     ]}
  ],
  "grades":    [{"key": "doi:10.1234/abcd", "grade": "perfect|high|partial|none"}],
  "screening": [{"key": "...", "stage": "title|abstract|full_text",
                 "decision": "include|exclude", "reason": "wrong outcome"}],
  "cited":     ["doi:10.1234/abcd"]
}

Keys printed by `dedupe` can be used in grades/screening/cited; any alias of a
merged paper (doi:, pmid:, arxiv:, openalex:, s2:) resolves to the same paper.

Usage:
  python3 paper_set.py dedupe results.json [--json]
  python3 paper_set.py score results.json [--historical] [--current-year 2026] [--json]
  python3 paper_set.py aggregate results.json [--current-year 2026] [--json]
  python3 paper_set.py audit results.json [--json]
  python3 paper_set.py --selftest
"""

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import date

ID_FIELDS = ("doi", "pmid", "arxiv", "openalex", "s2")
GRADE_POINTS = {"perfect": 3, "high": 2, "partial": 1, "none": 0}
PEER_REVIEWED = {"article", "journal-article", "review", "proceedings", "conference", "book", "book-chapter"}
PREPRINT = {"preprint", "posted-content"}
THRESHOLD = 4
REPEAT_HIT_MIN = 3


def norm_id(field, value):
    if value in (None, ""):
        return ""
    v = str(value).strip()
    if field == "doi":
        v = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", v, flags=re.I).lower()
    elif field == "arxiv":
        v = re.sub(r"^(https?://arxiv\.org/(abs|pdf)/|arxiv:)", "", v, flags=re.I)
        v = re.sub(r"v\d+$", "", v.replace(".pdf", ""))
    elif field == "openalex":
        v = v.rsplit("/", 1)[-1].upper()
    elif field == "pmid":
        v = re.sub(r"\D", "", v)
    return v.strip()


def fold(text):
    text = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in text if not unicodedata.combining(c)).lower()


def exact_title(title):
    t = " ".join(fold(title).split())
    return t if len(t) >= 20 else ""


def loose_title(title):
    return re.sub(r"[^a-z0-9]", "", fold(title))


def first_author_surname(authors):
    if not authors:
        return ""
    key = author_key(authors[0])
    return key.split()[0] if key else ""


def author_key(name):
    """'Jane Doe', 'J. Doe', 'Doe, Jane' and 'Doe J' all map to 'doe j'."""
    raw = str(name or "").strip()
    if not raw:
        return ""
    if "," in raw:
        surname, given = raw.split(",", 1)
    else:
        parts = raw.split()
        if len(parts) > 1 and re.fullmatch(r"[A-Z]{1,3}", parts[-1]):
            surname, given = " ".join(parts[:-1]), parts[-1]
        else:
            surname, given = parts[-1], " ".join(parts[:-1])
    surname = re.sub(r"[^a-z]", "", fold(surname))
    initial = re.sub(r"[^a-z]", "", fold(given))[:1]
    return f"{surname} {initial}".strip()


def paper_keys(p):
    """Identity keys in dedupe priority order: (rule, key)."""
    keys = []
    for f in ID_FIELDS:
        v = norm_id(f, p.get(f))
        if v:
            keys.append(("id", f"{f}:{v}"))
    et = exact_title(p.get("title", ""))
    if et:
        keys.append(("exact-title", "title:" + et))
    lt = loose_title(p.get("title", ""))
    if lt:
        keys.append(("title-author-year", f"tay:{lt}|{first_author_surname(p.get('authors'))}|{p.get('year') or ''}"))
    return keys


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def build(results):
    """Merge papers across searches. Returns (papers, alias->index, stats)."""
    clusters = []          # merged paper dicts
    owner = {}             # key -> cluster index
    raw = 0
    matched_by = Counter()
    for s in results.get("searches", []):
        for p in s.get("papers", []) or []:
            raw += 1
            keys = paper_keys(p)
            hits = []
            for rule, k in keys:
                if k in owner and owner[k] not in [h for _, h in hits]:
                    hits.append((rule, owner[k]))
            if hits:
                matched_by[hits[0][0]] += 1
                target = hits[0][1]
                for _, other in hits[1:]:  # transitive merge
                    if other == target:
                        continue
                    for k2, idx in list(owner.items()):
                        if idx == other:
                            owner[k2] = target
                    merge_into(clusters[target], clusters[other])
                    clusters[other] = None
            else:
                target = len(clusters)
                clusters.append({"papers": [], "indexes": set(), "sub_areas": set(), "searches": set()})
            c = clusters[target]
            c["papers"].append(p)
            c["indexes"].add(s.get("index", "?"))
            if s.get("sub_area"):
                c["sub_areas"].add(s["sub_area"])
            c["searches"].add(s.get("n", len(c["searches"]) + 1))
            for _, k in keys:
                owner[k] = target
    papers = []
    alias = {}
    for i, c in enumerate(clusters):
        if c is None:
            continue
        rec = canonical(c)
        papers.append(rec)
        for k, idx in owner.items():
            if idx == i:
                alias[k] = rec["key"]
    stats = {"raw_records": raw, "unique": len(papers), "duplicates_removed": raw - len(papers),
             "matched_by": dict(matched_by)}
    return papers, alias, stats


def merge_into(a, b):
    a["papers"].extend(b["papers"])
    a["indexes"] |= b["indexes"]
    a["sub_areas"] |= b["sub_areas"]
    a["searches"] |= b["searches"]


def canonical(c):
    ps = c["papers"]

    def first(field):
        for p in ps:
            if p.get(field) not in (None, "", []):
                return p[field]
        return None

    ids = {f: norm_id(f, first(f)) for f in ID_FIELDS if first(f)}
    key = next((f"{f}:{ids[f]}" for f in ID_FIELDS if ids.get(f)), None)
    if not key:
        key = paper_keys(ps[0])[-1][1] if paper_keys(ps[0]) else "untitled"
    cites = [p.get("citations") for p in ps if isinstance(p.get("citations"), (int, float))]
    year = first("year")
    try:
        year = int(str(year)[:4]) if year else None
    except ValueError:
        year = None
    return {"key": key, "ids": ids, "title": first("title") or "", "authors": first("authors") or [],
            "year": year, "venue": first("venue") or "", "type": (first("type") or "").lower(),
            "url": first("url") or "", "citations": max(cites) if cites else None,
            "indexes": sorted(c["indexes"]), "sub_areas": sorted(c["sub_areas"]),
            "search_count": len(c["searches"])}


def resolve(key, alias):
    if not key:
        return None
    if key in alias:
        return alias[key]
    if ":" in key:
        f, v = key.split(":", 1)
        if f in ID_FIELDS:
            return alias.get(f"{f}:{norm_id(f, v)}")
    return None


def cmd_dedupe(results, args):
    papers, _, stats = build(results)
    if args.json:
        return {"stats": stats, "papers": papers}
    lines = [f"Raw records: {stats['raw_records']}  unique: {stats['unique']}  "
             f"duplicates removed: {stats['duplicates_removed']}  matched by: {stats['matched_by']}", ""]
    for p in sorted(papers, key=lambda x: (-len(x["indexes"]), x["title"].lower())):
        lines.append(f"{p['key']}  [{', '.join(p['indexes'])}]  {p['year'] or 'n.d.'}  {p['title'][:90]}")
    return "\n".join(lines)


def recency_points(year, current, historical):
    if historical:
        return 2
    if not year:
        return 0
    age = current - year
    return 2 if age <= 2 else 1 if age <= 5 else 0


def source_points(ptype):
    if ptype in PEER_REVIEWED:
        return 2
    if ptype in PREPRINT:
        return 1
    return 0


def cmd_score(results, args):
    papers, alias, _ = build(results)
    by_key = {p["key"]: p for p in papers}
    grades = {}
    unknown = []
    for g in results.get("grades", []):
        k = resolve(g.get("key"), alias)
        if not k:
            unknown.append(g.get("key"))
            continue
        grades[k] = str(g.get("grade", "")).lower()
    rows = []
    for k, p in by_key.items():
        if k not in grades:
            continue
        topical = GRADE_POINTS.get(grades[k], 0)
        rec = recency_points(p["year"], args.current_year, args.historical)
        src = source_points(p["type"])
        total = topical + rec + src
        rows.append({"key": k, "title": p["title"], "grade": grades[k], "topical": topical,
                     "recency": rec, "source": src, "total": total, "keep": total >= THRESHOLD and topical > 0})
    rows.sort(key=lambda r: (-r["total"], r["title"].lower()))
    dist = Counter(r["grade"] for r in rows)
    out = {"threshold": THRESHOLD, "graded": len(rows), "ungraded": len(by_key) - len(rows),
           "kept": sum(r["keep"] for r in rows), "grade_distribution": dict(dist),
           "unknown_keys": unknown, "rows": rows}
    if args.json:
        return out
    lines = [f"Graded {out['graded']} / ungraded {out['ungraded']} / kept (>= {THRESHOLD}) {out['kept']}",
             "Grade distribution: " + ", ".join(f"{n} {g}" for g, n in dist.most_common())]
    if unknown:
        lines.append(f"Unknown keys (not received this session): {unknown}")
    lines.append("")
    for r in rows:
        mark = "keep" if r["keep"] else "drop"
        lines.append(f"{r['total']}/7 {mark:4}  t{r['topical']} r{r['recency']} s{r['source']}  {r['key']}  {r['title'][:70]}")
    return "\n".join(lines)


def cmd_aggregate(results, args):
    papers, _, _ = build(results)
    repeat = [p for p in papers if len(p["sub_areas"]) >= REPEAT_HIT_MIN]
    repeat.sort(key=lambda p: (-len(p["sub_areas"]), -(p["citations"] or 0)))
    author_searches = defaultdict(set)
    author_areas = defaultdict(set)
    display = {}
    for s in results.get("searches", []):
        for p in s.get("papers", []) or []:
            for a in p.get("authors") or []:
                ak = author_key(a)
                if not ak:
                    continue
                display.setdefault(ak, str(a))
                author_searches[ak].add(s.get("n"))
                if s.get("sub_area"):
                    author_areas[ak].add(s["sub_area"])
    authors = [{"author": display[a], "searches": len(n), "sub_areas": sorted(author_areas[a])}
               for a, n in author_searches.items() if len(n) >= 2]
    authors.sort(key=lambda x: (-x["searches"], x["author"]))
    cpy = []
    for p in papers:
        if p["year"] and p["citations"] and p["year"] <= args.current_year:
            age = max(args.current_year - p["year"], 1)
            cpy.append({"key": p["key"], "title": p["title"], "year": p["year"], "citations": p["citations"],
                        "per_year": round(p["citations"] / age, 1)})
    cpy.sort(key=lambda x: -x["per_year"])
    multi = [p for p in papers if len(p["indexes"]) >= 2]
    out = {"unique_papers": len(papers),
           "repeat_hits": [{"key": p["key"], "title": p["title"], "sub_areas": p["sub_areas"],
                            "citations": p["citations"]} for p in repeat[:8]],
           "recurring_authors": authors[:5],
           "citations_per_year_top": cpy[:8],
           "multi_index_papers": len(multi)}
    if args.json:
        return out
    lines = [f"Unique papers: {out['unique_papers']}   found in 2+ indexes: {out['multi_index_papers']}", "",
             f"Repeat hits (>= {REPEAT_HIT_MIN} sub-areas, foundational signal):"]
    lines += [f"  {r['key']}  {r['title'][:70]}  areas={len(r['sub_areas'])} cites={r['citations']}"
              for r in out["repeat_hits"]] or ["  (none)"]
    lines.append("Recurring authors (2+ searches):")
    lines += [f"  {a['author']}: {a['searches']} searches, sub-areas {a['sub_areas']}"
              for a in out["recurring_authors"]] or ["  (none)"]
    lines.append("Citations per year (age-normalized):")
    lines += [f"  {c['per_year']}/yr  {c['citations']} cites since {c['year']}  {c['title'][:60]}"
              for c in out["citations_per_year_top"]] or ["  (no citation data)"]
    return "\n".join(lines)


def cmd_audit(results, args):
    papers, alias, stats = build(results)
    searches = results.get("searches", [])
    status = Counter(s.get("status", "ok") for s in searches)
    cited_raw = results.get("cited", [])
    cited, missing = set(), []
    for k in cited_raw:
        r = resolve(k, alias)
        (cited.add(r) if r else missing.append(k))
    flow = defaultdict(lambda: {"include": 0, "exclude": 0, "reasons": Counter()})
    for e in results.get("screening", []):
        st = flow[e.get("stage", "?")]
        d = e.get("decision", "?")
        if d in ("include", "exclude"):
            st[d] += 1
        if d == "exclude":
            st["reasons"][e.get("reason", "unspecified")] += 1
    problems = []
    if missing:
        problems.append(f"cited keys not received this session: {missing}")
    if len(cited) > stats["unique"]:
        problems.append("cited count exceeds unique papers received")
    out = {"searches_executed": len(searches), "search_status": dict(status),
           "raw_records": stats["raw_records"], "duplicates_removed": stats["duplicates_removed"],
           "unique_papers_received": stats["unique"], "papers_cited": len(cited),
           "screening": {k: {"include": v["include"], "exclude": v["exclude"], "reasons": dict(v["reasons"])}
                         for k, v in flow.items()},
           "problems": problems}
    if args.json:
        return out
    lines = [f"Audit: {out['searches_executed']} searches ({dict(status)}) / "
             f"{out['unique_papers_received']} unique papers received / {out['papers_cited']} cited",
             f"Records identified: {stats['raw_records']}, duplicates removed: {stats['duplicates_removed']}"]
    for stage in ("title", "abstract", "full_text"):
        if stage in out["screening"]:
            s = out["screening"][stage]
            lines.append(f"Screen {stage}: include {s['include']}, exclude {s['exclude']} {s['reasons']}")
    lines += [f"PROBLEM: {p}" for p in problems] or ["Consistency: OK"]
    return "\n".join(lines)


def selftest():
    sample = {"searches": [
        {"n": 1, "index": "openalex", "sub_area": "A", "status": "ok", "papers": [
            {"title": "A Study of Graph Neural Networks for Molecules", "authors": ["Jane Doe"], "year": 2023,
             "doi": "https://doi.org/10.1234/ABC", "citations": 90, "type": "article"},
            {"title": "Another Unrelated Paper Title Here", "authors": ["R. Roe"], "year": 2015, "type": "preprint",
             "arxiv": "1501.00001v2", "citations": 10}]},
        {"n": 2, "index": "pubmed", "sub_area": "B", "status": "ok", "papers": [
            {"title": "A study of graph neural networks for molecules", "authors": ["Doe J"], "year": 2023,
             "doi": "10.1234/abc", "pmid": "123"}]},
        {"n": 3, "index": "arxiv", "sub_area": "C", "status": "ok", "papers": [
            {"title": "A Study of Graph Neural Networks for Molecules.", "authors": ["Jane Doe"], "year": 2023,
             "pmid": "PMID: 123"},
            {"title": "Another unrelated paper title here", "authors": ["R. Roe"], "year": 2015,
             "arxiv": "arXiv:1501.00001"}]}],
        "grades": [{"key": "doi:10.1234/abc", "grade": "perfect"}, {"key": "arxiv:1501.00001", "grade": "partial"}],
        "cited": ["pmid:123"]}
    papers, alias, stats = build(sample)
    assert stats["unique"] == 2, stats
    assert stats["duplicates_removed"] == 3, stats
    gnn = next(p for p in papers if p["key"] == "doi:10.1234/abc")
    assert gnn["sub_areas"] == ["A", "B", "C"], gnn
    ns = argparse.Namespace(json=True, current_year=2026, historical=False)
    sc = cmd_score(sample, ns)
    assert sc["kept"] == 1 and sc["rows"][0]["total"] == 6, sc
    au = cmd_audit(sample, ns)
    assert au["papers_cited"] == 1 and not au["problems"], au
    ag = cmd_aggregate(sample, ns)
    assert ag["repeat_hits"][0]["key"] == "doi:10.1234/abc", ag
    assert {author_key(x) for x in ("Jane Doe", "J. Doe", "Doe, Jane", "Doe J")} == {"doe j"}
    assert ag["recurring_authors"] and ag["recurring_authors"][0]["searches"] == 3, ag
    bad = dict(sample, cited=["doi:10.9999/none"])
    assert cmd_audit(bad, ns)["problems"], "missing cited key must be a problem"
    return "selftest OK"


def main(argv):
    ap = argparse.ArgumentParser(description="Literature review bookkeeping (dedupe, score, aggregate, audit).")
    ap.add_argument("command", nargs="?", choices=["dedupe", "score", "aggregate", "audit"])
    ap.add_argument("results", nargs="?", help="results JSON file")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--historical", action="store_true", help="user asked for foundational work: no recency penalty")
    ap.add_argument("--current-year", type=int, default=date.today().year)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        print(selftest())
        return 0
    if not args.command or not args.results:
        ap.print_help()
        return 2
    try:
        results = load(args.results)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: cannot read {args.results}: {exc}", file=sys.stderr)
        return 2
    fn = {"dedupe": cmd_dedupe, "score": cmd_score, "aggregate": cmd_aggregate, "audit": cmd_audit}[args.command]
    out = fn(results, args)
    print(json.dumps(out, indent=2, ensure_ascii=False) if isinstance(out, dict) else out)
    if args.command == "audit":
        problems = out["problems"] if isinstance(out, dict) else ("PROBLEM:" in out)
        return 1 if problems else 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
