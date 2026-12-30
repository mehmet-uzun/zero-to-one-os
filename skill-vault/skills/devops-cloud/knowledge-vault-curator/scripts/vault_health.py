#!/usr/bin/env python3
"""Read-only health checks for a knowledge vault. Standard library only.

Subcommands:
  lint     broken links (with likely fix), orphans, unlinked mentions (a
           page's title or alias as plain text on pages that do not link to
           it), stubs and thin pages, rates (orphan, broken link, stub),
           frontmatter against the contract, tags outside the taxonomy,
           name collisions and near-duplicate titles, index drift, log gap and
           size, oversize pages, stale pages, contested and low-confidence pages
  graph    link graph shape: degree, orphan rate, components, hubs, bridge
           pages (articulation points), sinks, clusters named by their tags
  metrics  the four trend numbers (orphan rate, average degree, components,
           stale-concept rate), compared with the last recorded line;
           --append adds a dated line to wiki/metrics.md
  tiers    Hot/Cold: Cold = no inbound link and not edited within --window
           days (opening a file does not count); lists Cold pages related to
           the recent focus, grouped by folder

Needs vaultlib.py from the sibling knowledge-vault-ingest skill.

Usage:
    python3 vault_health.py lint --vault . [--stale-days 90] [--log-gap-days 14] [--mention-min 1] [--json]
    python3 vault_health.py graph --vault . [--top 10] [--json]
    python3 vault_health.py metrics --vault . [--append] [--json]
    python3 vault_health.py tiers --vault . [--window 30] [--focus-days 7] [--per-folder 5] [--json]
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

INGEST = Path(__file__).resolve().parents[2] / "knowledge-vault-ingest" / "scripts"
sys.path.insert(0, str(INGEST))
try:
    import vaultlib  # noqa: E402
except ImportError:
    sys.exit(f"[error] vaultlib.py not found in {INGEST}; install the knowledge-vault-ingest skill next to this one")

REQUIRED = ("title", "type", "summary", "created", "updated")
SOURCE_REQUIRED = ("raw", "raw_sha256", "ingested")
DATE_FIELDS = ("created", "updated", "ingested", "published")
AUTO_FIXABLE = {"NULL_BYTES", "NESTED_QUOTES", "MISSING_CLOSE", "missing:updated"}
METRIC_LINE = re.compile(
    r"^(\d{4}-\d{2}-\d{2}) \| pages (\d+) \| orphan_rate ([\d.]+)% \| avg_degree ([\d.]+) \| "
    r"components (\d+) \(main (\d+)%\) \| stale_concepts ([\d.]+)%")


def load(vault: Path):
    pages = vaultlib.load_pages(vault)
    resolver = vaultlib.Resolver(pages)
    out, inb, broken, ambiguous = vaultlib.build_graph(pages, resolver)
    return pages, resolver, out, inb, broken, ambiguous


def is_stale(p, cutoff: dt.date) -> bool:
    v = p.fm.get("updated")
    try:
        return isinstance(v, str) and dt.date.fromisoformat(v) < cutoff
    except ValueError:
        return False


MENTION_TYPES = ("entity", "concept", "comparison", "synthesis")
CODE_SPAN = re.compile(r"```.*?```|`[^`\n]*`", re.S)


def plain_prose(body: str) -> str:
    """Body text with code, wikilinks, markdown links and the header block removed, case-folded."""
    text = CODE_SPAN.sub(" ", body)
    text = vaultlib.WIKILINK.sub(" ", text)
    text = vaultlib.MDLINK.sub(" ", text)
    text = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith(("> Raw:", "> Status:", "> Reason:",
                                                                                 "> Fingerprint:", "> Monitored:", "#")))
    return " ".join(text.casefold().split())


def unlinked_mentions(pages: list, out: dict, minimum: int) -> list:
    """Pages whose title or alias appears as plain text on pages that do not link to them."""
    prose = {p.key: plain_prose(p.body) for p in pages}
    rows = []
    for target in pages:
        if target.type not in MENTION_TYPES:
            continue
        names = {n.strip().casefold() for n in [target.title, *target.aliases]
                 if len(n.strip()) >= 4 and not n.strip().isdigit()}
        if not names:
            continue
        hits = []
        for p in pages:
            if p.key == target.key or target.key in out[p.key]:
                continue
            text = prose[p.key]
            for n in names:
                i = text.find(n)
                while i >= 0:
                    before = text[i - 1] if i else " "
                    after = text[i + len(n)] if i + len(n) < len(text) else " "
                    if not (before.isalnum() or after.isalnum()):
                        hits.append(p.key)
                        break
                    i = text.find(n, i + 1)
                if hits and hits[-1] == p.key:
                    break
        if len(hits) >= minimum:
            rows.append({"page": target.key, "title": target.title, "mentioned_unlinked_in": sorted(hits),
                         "count": len(hits)})
    rows.sort(key=lambda r: (-r["count"], r["page"]))
    return rows


# ----------------------------------------------------------------------- lint

def cmd_lint(vault: Path, args) -> dict:
    pages, resolver, out, inb, broken, ambiguous = load(vault)
    by_key = {p.key: p for p in pages}
    today = dt.date.fromisoformat(vaultlib.today(args.date))
    names = {}
    for p in pages:
        for n in [p.stem, p.title, *p.aliases]:
            names.setdefault(vaultlib.norm(n), set()).add(p.key)

    broken_rows = []
    for src, target in broken:
        close = difflib.get_close_matches(vaultlib.norm(target), list(names), n=1, cutoff=0.85)
        likely = sorted(names[close[0]])[0] if close else None
        broken_rows.append({"page": src, "target": target, "likely": likely,
                            "kind": "fix-link" if likely else "gap"})

    stubs, thin, oversize, fm_rows = [], [], [], []
    tags = vaultlib.schema_tags(vault)
    for p in pages:
        words = vaultlib.body_words(p.body)
        if words < 40:
            (stubs if not out[p.key] else thin).append({"page": p.key, "words": words})
        lines = p.text.count("\n") + 1
        if lines > 200:
            oversize.append({"page": p.key, "lines": lines})
        issues = list(p.problems)
        if "MISSING_OPEN" not in issues and "MISSING_CLOSE" not in issues and "EMPTY_FRONTMATTER" not in issues:
            for f in REQUIRED:
                if not p.fm.get(f):
                    issues.append(f"missing:{f}")
            if p.fm.get("type") and p.fm.get("type") not in vaultlib.TYPES:
                issues.append(f"bad-type:{p.fm.get('type')}")
            if p.type == "source":
                issues += [f"missing:{f}" for f in SOURCE_REQUIRED if not p.fm.get(f)]
            for f in DATE_FIELDS:
                v = p.fm.get(f)
                if v and not (isinstance(v, str) and re.match(r"^\d{4}-\d{2}-\d{2}$", v)):
                    issues.append(f"bad-date:{f}")
            conf = p.fm.get("confidence")
            if conf and conf not in ("high", "medium", "low"):
                issues.append(f"bad-confidence:{conf}")
            if tags is not None:
                issues += [f"tag-not-in-taxonomy:{t}" for t in vaultlib.as_list(p.fm.get("tags")) if t not in tags]
        if issues:
            fm_rows.append({"page": p.key, "issues": issues,
                            "auto_fixable": [i for i in issues if i in AUTO_FIXABLE],
                            "protected": p.fm.get("maintained_by") == "human"})

    collisions = [{"name": n, "pages": sorted(ks)} for n, ks in names.items() if len(ks) > 1]
    titles = sorted({vaultlib.norm(p.title): p.key for p in pages}.items())
    near = []
    for i, (t1, k1) in enumerate(titles):
        for t2, k2 in titles[i + 1:]:
            if k1 != k2 and difflib.SequenceMatcher(None, t1, t2).ratio() >= 0.88:
                near.append({"pages": [k1, k2], "titles": [by_key[k1].title, by_key[k2].title]})

    index = vault / "wiki" / "index.md"
    in_index, dangling = set(), []
    if index.exists():
        for target, _h, _l, _e, _m in vaultlib.iter_wikilinks(index.read_text(encoding="utf-8", errors="replace")):
            key, _c = resolver.resolve(target)
            if key:
                in_index.add(key)
            else:
                dangling.append(target)
    missing_from_index = sorted(p.key for p in pages if p.key not in in_index)

    entries = vaultlib.log_entries(vault)
    last = entries[-1][0] if entries else None
    gap_days = (today - dt.date.fromisoformat(last)).days if last else None
    cutoff = today - dt.timedelta(days=args.stale_days)
    stale = sorted(p.key for p in pages if is_stale(p, cutoff))
    contested = sorted(p.key for p in pages if p.fm.get("contested") is True or p.fm.get("contradictions"))
    low_conf = sorted(p.key for p in pages if p.fm.get("confidence") == "low")
    single_src = []
    for p in pages:
        if p.type in ("concept", "entity") and not p.fm.get("confidence"):
            srcs = {k for k in out[p.key] if by_key[k].type == "source"}
            if len(srcs) == 1:
                single_src.append(p.key)

    mentions = unlinked_mentions(pages, out, args.mention_min)
    links = sum(len(v) for v in out.values())
    rates = {
        "orphan_rate": round(100 * sum(1 for k in by_key if not inb[k]) / (len(pages) or 1), 1),
        "broken_link_rate": round(100 * len(broken) / ((links + len(broken)) or 1), 1),
        "stub_rate": round(100 * len(stubs) / (len(pages) or 1), 1),
    }

    return {
        "rates": rates,
        "unlinked_mentions": mentions,
        "vault": str(vault), "pages": len(pages),
        "by_type": dict(Counter(p.type or "unknown" for p in pages)),
        "broken_links": broken_rows,
        "ambiguous_links": [{"page": s, "target": t, "candidates": c} for s, t, c in ambiguous],
        "orphans": sorted(k for k in by_key if not inb[k]),
        "stubs": stubs, "thin": thin, "oversize": oversize,
        "frontmatter": fm_rows,
        "name_collisions": collisions, "near_duplicate_titles": near,
        "index": {"missing": missing_from_index, "dangling": dangling, "exists": index.exists()},
        "log": {"entries": len(entries), "last": last, "gap_days": gap_days,
                "gap_warning": gap_days is not None and gap_days > args.log_gap_days,
                "rotate": len(entries) > 500},
        "stale": stale, "contested": contested, "low_confidence": low_conf,
        "single_source_without_confidence": sorted(single_src),
        "protected_pages": sorted(p.key for p in pages if p.fm.get("maintained_by") == "human"),
    }


def print_lint(r: dict) -> None:
    def row(label, items, show=8, fmt=str):
        mark = "OK  " if not items else "WARN"
        print(f"[{mark}] {label}: {len(items)}")
        for it in items[:show]:
            print(f"        {fmt(it)}")
        if len(items) > show:
            print(f"        ... {len(items) - show} more")
    print(f"vault: {r['vault']}  pages: {r['pages']}  " + " ".join(f"{k}={v}" for k, v in sorted(r["by_type"].items())))
    rt = r["rates"]
    print(f"rates: orphan {rt['orphan_rate']}%  broken links {rt['broken_link_rate']}%  stubs {rt['stub_rate']}%")
    row("broken links", r["broken_links"], fmt=lambda b: f"{b['page']} -> [[{b['target']}]]"
        + (f"  likely {b['likely']}" if b["likely"] else "  (gap)"))
    row("ambiguous links", r["ambiguous_links"], fmt=lambda a: f"{a['page']} -> [[{a['target']}]] {a['candidates']}")
    row("orphans", r["orphans"])
    row("unlinked mentions (title as plain text, no link)", r["unlinked_mentions"],
        fmt=lambda u: f"{u['page']} in {u['count']} page(s): {', '.join(u['mentioned_unlinked_in'][:4])}")
    row("stubs (<40 words, no links)", r["stubs"], fmt=lambda s: f"{s['page']} ({s['words']} words)")
    row("frontmatter", r["frontmatter"], fmt=lambda f: f"{f['page']}: {', '.join(f['issues'])}"
        + (" [protected]" if f["protected"] else ""))
    row("name collisions", r["name_collisions"], fmt=lambda c: f"{c['name']!r}: {c['pages']}")
    row("near-duplicate titles", r["near_duplicate_titles"], fmt=lambda n: f"{n['titles']}")
    row("missing from index", r["index"]["missing"])
    row("dangling index links", r["index"]["dangling"])
    row("oversize (>200 lines)", r["oversize"], fmt=lambda o: f"{o['page']} ({o['lines']})")
    row("stale", r["stale"])
    row("contested", r["contested"])
    row("low confidence", r["low_confidence"])
    row("single source, no confidence", r["single_source_without_confidence"])
    lg = r["log"]
    print(f"[{'WARN' if lg['gap_warning'] or lg['rotate'] else 'OK  '}] log: {lg['entries']} entries, last {lg['last']}"
          f" ({lg['gap_days']} days ago){', rotate (>500)' if lg['rotate'] else ''}")


# ---------------------------------------------------------------------- graph

def articulation_points(nodes: list, adj: dict) -> set:
    index, low, parent, aps, counter = {}, {}, {}, set(), [0]
    for root in nodes:
        if root in index:
            continue
        parent[root] = None
        index[root] = low[root] = counter[0]
        counter[0] += 1
        stack, children = [(root, iter(sorted(adj[root])))], Counter()
        while stack:
            v, it = stack[-1]
            w = next(it, None)
            if w is None:
                stack.pop()
                if stack:
                    u = stack[-1][0]
                    low[u] = min(low[u], low[v])
                    if parent[u] is not None and low[v] >= index[u]:
                        aps.add(u)
                continue
            if w not in index:
                parent[w] = v
                children[v] += 1
                index[w] = low[w] = counter[0]
                counter[0] += 1
                stack.append((w, iter(sorted(adj[w]))))
            elif w != parent[v]:
                low[v] = min(low[v], index[w])
        if children[root] > 1:
            aps.add(root)
    return aps


def components(nodes: list, adj: dict) -> list:
    seen, comps = set(), []
    for n in nodes:
        if n in seen:
            continue
        comp, stack = set(), [n]
        while stack:
            v = stack.pop()
            if v in seen:
                continue
            seen.add(v)
            comp.add(v)
            stack.extend(adj[v] - seen)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    return comps


def graph_data(vault: Path, top: int, date: str | None) -> dict:
    pages, _r, out, inb, _b, _a = load(vault)
    by_key = {p.key: p for p in pages}
    nodes = sorted(by_key)
    adj = {n: set(out[n]) | set(inb[n]) for n in nodes}
    comps = components(nodes, adj)
    edges = sum(len(v) for v in out.values())
    n = len(nodes) or 1
    indeg = [len(inb[k]) for k in nodes] or [0]
    mean_in = statistics.mean(indeg)
    today = dt.date.fromisoformat(vaultlib.today(date))
    concepts = [p for p in pages if p.type == "concept"]
    stale_c = [p for p in concepts if is_stale(p, today - dt.timedelta(days=90))]
    clusters = []
    for c in comps[:10]:
        if len(c) < 3:
            continue
        tagc = Counter(t for k in c for t in vaultlib.as_list(by_key[k].fm.get("tags")))
        clusters.append({"size": len(c), "top_tags": [t for t, _ in tagc.most_common(3)], "sample": sorted(c)[:5]})
    bridges = articulation_points(nodes, adj)
    return {
        "pages": len(nodes), "links": edges, "avg_degree": round(edges / n, 2),
        "orphans": sorted(k for k in nodes if not inb[k]),
        "orphan_rate": round(100 * sum(1 for k in nodes if not inb[k]) / n, 1),
        "sinks": sorted(k for k in nodes if not out[k]),
        "components": len(comps), "main_component_pct": round(100 * len(comps[0]) / n) if comps else 0,
        "stale_concept_rate": round(100 * len(stale_c) / (len(concepts) or 1), 1),
        "hubs_inbound": [{"page": k, "inbound": len(inb[k]),
                          "split_candidate": len(inb[k]) >= max(10, 3 * mean_in)}
                         for k in sorted(nodes, key=lambda k: -len(inb[k]))[:top] if inb[k]],
        "hubs_outbound": [{"page": k, "outbound": len(out[k])}
                          for k in sorted(nodes, key=lambda k: -len(out[k]))[:top] if out[k]],
        "bridges": sorted(bridges),
        "clusters": clusters,
    }


def print_graph(g: dict) -> None:
    print(f"pages {g['pages']} | links {g['links']} | avg degree {g['avg_degree']}")
    print(f"orphan rate {g['orphan_rate']}%   (healthy under 5)")
    print(f"components {g['components']}   (main holds {g['main_component_pct']}%)")
    print(f"stale concepts {g['stale_concept_rate']}%   (untouched 90+ days)")
    print("hubs (inbound): " + ", ".join(f"{h['page']} ({h['inbound']}{', split?' if h['split_candidate'] else ''})"
                                         for h in g["hubs_inbound"]))
    print("bridges: " + (", ".join(g["bridges"][:15]) or "none"))
    for c in g["clusters"]:
        print(f"cluster of {c['size']}: tags {c['top_tags']} e.g. {c['sample'][:3]}")
    print(f"sinks (no outbound): {len(g['sinks'])}")


# -------------------------------------------------------------------- metrics

def cmd_metrics(vault: Path, args) -> dict:
    g = graph_data(vault, 5, args.date)
    date = vaultlib.today(args.date)
    line = (f"{date} | pages {g['pages']} | orphan_rate {g['orphan_rate']:.1f}% | avg_degree {g['avg_degree']:.2f} | "
            f"components {g['components']} (main {g['main_component_pct']}%) | stale_concepts {g['stale_concept_rate']:.1f}%")
    path = vault / "wiki" / "metrics.md"
    prev = None
    if path.exists():
        rows = [METRIC_LINE.match(l) for l in path.read_text(encoding="utf-8").splitlines()]
        rows = [m for m in rows if m]
        prev = rows[-1] if rows else None
    delta = None
    warn = None
    if prev:
        delta = {"since": prev.group(1), "pages": g["pages"] - int(prev.group(2)),
                 "orphan_rate": round(g["orphan_rate"] - float(prev.group(3)), 1),
                 "avg_degree": round(g["avg_degree"] - float(prev.group(4)), 2),
                 "components": g["components"] - int(prev.group(5)),
                 "stale_concepts": round(g["stale_concept_rate"] - float(prev.group(7)), 1)}
        if delta["pages"] > 0 and delta["orphan_rate"] > 0:
            warn = "page count and orphan rate both rose: ingest has stopped linking new pages"
    if args.append:
        if not path.exists():
            path.write_text("# Vault metrics\n\nAppend-only. One line per snapshot; compare direction, not single readings.\n\n",
                            encoding="utf-8")
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    return {"line": line, "previous": prev.group(0) if prev else None, "delta": delta, "warning": warn,
            "appended": bool(args.append), "file": str(path)}


# ---------------------------------------------------------------------- tiers

def words_of(p) -> set:
    text = f"{p.title} {p.fm.get('summary') or ''}"
    return {w for w in re.findall(r"\w+", text.lower(), flags=re.UNICODE) if len(w) > 3}


def cmd_tiers(vault: Path, args) -> dict:
    pages, _r, _out, inb, _b, _a = load(vault)
    today = dt.date.fromisoformat(vaultlib.today(args.date))
    hot, cold, recent = [], [], []
    for p in pages:
        age = (today - vaultlib.last_edit(p)).days
        if age <= args.focus_days:
            recent.append(p)
        (hot if inb[p.key] or age <= args.window else cold).append((p, age))
    focus_tags = Counter(t for p in recent for t in vaultlib.as_list(p.fm.get("tags")))
    focus_words = set().union(*[words_of(p) for p in recent]) if recent else set()
    groups = defaultdict(list)
    for p, age in cold:
        tags = set(vaultlib.as_list(p.fm.get("tags")))
        w = words_of(p)
        score = 2 * sum(focus_tags[t] > 0 for t in tags) + (len(w & focus_words) / (len(w | focus_words) or 1)) * 10
        groups[p.key.split("/", 1)[0]].append({"page": p.key, "title": p.title, "days_untouched": age,
                                               "score": round(score, 2)})
    for g in groups.values():
        g.sort(key=lambda r: (-r["score"], -r["days_untouched"]))
    return {"window_days": args.window, "focus_days": args.focus_days, "hot": len(hot), "cold": len(cold),
            "recent_focus": [p.key for p in recent][:20],
            "focus_tags": [t for t, _ in focus_tags.most_common(8)],
            "cold_related_by_folder": {k: v[: args.per_folder] for k, v in sorted(groups.items())}}


def main() -> int:
    ap = argparse.ArgumentParser(description="Read-only vault health checks")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("lint", "graph", "metrics", "tiers"):
        s = sub.add_parser(name)
        s.add_argument("--vault", required=True)
        s.add_argument("--date", help="override today's date (YYYY-MM-DD)")
        s.add_argument("--json", action="store_true")
        if name == "lint":
            s.add_argument("--stale-days", type=int, default=90)
            s.add_argument("--log-gap-days", type=int, default=14)
            s.add_argument("--mention-min", type=int, default=1,
                           help="report a page title found unlinked on at least this many pages")
        if name == "graph":
            s.add_argument("--top", type=int, default=10)
        if name == "metrics":
            s.add_argument("--append", action="store_true", help="add the line to wiki/metrics.md")
        if name == "tiers":
            s.add_argument("--window", type=int, default=30)
            s.add_argument("--focus-days", type=int, default=7)
            s.add_argument("--per-folder", type=int, default=5)
    args = ap.parse_args()
    vault = vaultlib.require_vault(args.vault)
    if args.cmd == "lint":
        r = cmd_lint(vault, args)
        if args.json:
            print(json.dumps(r, indent=2, ensure_ascii=False))
        else:
            print_lint(r)
    elif args.cmd == "graph":
        g = graph_data(vault, args.top, args.date)
        if args.json:
            print(json.dumps(g, indent=2, ensure_ascii=False))
        else:
            print_graph(g)
    elif args.cmd == "metrics":
        m = cmd_metrics(vault, args)
        if args.json:
            print(json.dumps(m, indent=2))
        else:
            print(m["line"])
            if m["delta"]:
                d = m["delta"]
                print(f"since {d['since']}: pages {d['pages']:+d}, orphan rate {d['orphan_rate']:+.1f}, "
                      f"avg degree {d['avg_degree']:+.2f}, components {d['components']:+d}, "
                      f"stale concepts {d['stale_concepts']:+.1f}")
            if m["warning"]:
                print(f"[watch] {m['warning']}")
            if m["appended"]:
                print(f"[ok] appended to {m['file']}")
    else:
        t = cmd_tiers(vault, args)
        if args.json:
            print(json.dumps(t, indent=2, ensure_ascii=False))
        else:
            print(f"hot {t['hot']}  cold {t['cold']}  (window {t['window_days']} days; focus tags {t['focus_tags']})")
            for folder, rows in t["cold_related_by_folder"].items():
                print(f"{folder}:")
                for r in rows:
                    print(f"  {r['page']}  untouched {r['days_untouched']}d  score {r['score']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
