#!/usr/bin/env python3
"""Static asset budget gate for a production build directory (standard library only).

Walks a build output directory, computes raw and gzip sizes per asset, groups them by
type, checks them against a budget file and, optionally, against a previous run.

Usage:
  python3 bundle_budget.py --dir dist [--budget budget.json] [--baseline prev.json]
                           [--write current.json] [--json] [--top 10]
                           [--max-growth-pct 5] [--max-growth-kb 10]

Budget file keys (KB; omit or null to skip a check; gzip sizes unless noted):
  js_total_gzip_kb, css_total_gzip_kb, largest_js_chunk_gzip_kb, largest_css_gzip_kb,
  font_total_kb (raw), image_total_kb (raw), total_kb (raw, all assets)

Directory totals are an upper bound of what one page loads. Per-route first-load JS
comes from the framework's build summary or a network trace; record it separately.

Regression vs baseline: a category counts as regressed when its size grows by more than
--max-growth-pct percent AND more than --max-growth-kb kilobytes (both, to ignore noise).

Exit codes: 0 within budget and no regression, 1 budget breach or regression, 2 usage error.
"""

import argparse
import gzip
import json
import os
import sys

CATEGORIES = {
    "js": {".js", ".mjs", ".cjs"},
    "css": {".css"},
    "font": {".woff2", ".woff", ".ttf", ".otf", ".eot"},
    "image": {".png", ".jpg", ".jpeg", ".webp", ".avif", ".gif", ".svg", ".ico"},
    "html": {".html", ".htm"},
}
DEFAULT_BUDGET = {
    "js_total_gzip_kb": 300,
    "css_total_gzip_kb": 100,
    "largest_js_chunk_gzip_kb": 200,
    "largest_css_gzip_kb": None,
    "font_total_kb": 100,
    "image_total_kb": None,
    "total_kb": None,
}
SKIP_DIRS = {"node_modules", ".git", "cache", ".cache"}


def category(name):
    ext = os.path.splitext(name)[1].lower()
    for cat, exts in CATEGORIES.items():
        if ext in exts:
            return cat
    return "other"


def gzip_size(path):
    with open(path, "rb") as fh:
        return len(gzip.compress(fh.read(), compresslevel=9, mtime=0))


def scan(build_dir):
    assets, source_maps = [], []
    for dirpath, dirnames, filenames in os.walk(build_dir):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, build_dir)
            if name.endswith(".map"):
                source_maps.append(rel)
                continue
            cat = category(name)
            raw = os.path.getsize(path)
            gz = gzip_size(path) if cat in ("js", "css", "html") or name.endswith((".svg", ".json")) else raw
            assets.append({"path": rel, "category": cat, "raw": raw, "gzip": gz})
    return assets, source_maps


def summarize(assets):
    totals = {}
    for a in assets:
        t = totals.setdefault(a["category"], {"files": 0, "raw": 0, "gzip": 0})
        t["files"] += 1
        t["raw"] += a["raw"]
        t["gzip"] += a["gzip"]
    largest = {}
    for cat in ("js", "css"):
        items = [a for a in assets if a["category"] == cat]
        if items:
            top = max(items, key=lambda a: a["gzip"])
            largest[cat] = {"path": top["path"], "gzip": top["gzip"]}
    return {"totals": totals, "largest": largest,
            "total_raw": sum(a["raw"] for a in assets)}


def kb(n):
    return round(n / 1024, 1)


def check_budget(summary, budget):
    t, largest = summary["totals"], summary["largest"]
    measured = {
        "js_total_gzip_kb": kb(t.get("js", {}).get("gzip", 0)),
        "css_total_gzip_kb": kb(t.get("css", {}).get("gzip", 0)),
        "largest_js_chunk_gzip_kb": kb(largest.get("js", {}).get("gzip", 0)),
        "largest_css_gzip_kb": kb(largest.get("css", {}).get("gzip", 0)),
        "font_total_kb": kb(t.get("font", {}).get("raw", 0)),
        "image_total_kb": kb(t.get("image", {}).get("raw", 0)),
        "total_kb": kb(summary["total_raw"]),
    }
    rows, breaches = [], []
    for key, limit in budget.items():
        if key not in measured or limit is None:
            continue
        value = measured[key]
        ok = value <= limit
        rows.append({"metric": key, "value_kb": value, "budget_kb": limit, "pass": ok})
        if not ok:
            breaches.append(f"{key}: {value} KB > {limit} KB")
    return measured, rows, breaches


def compare(measured, baseline, max_pct, max_kb):
    prev = baseline.get("measured", {})
    regressions, deltas = [], []
    for key, value in measured.items():
        if key not in prev or prev[key] is None:
            continue
        before = prev[key]
        diff = round(value - before, 1)
        pct = round((diff / before) * 100, 1) if before else (100.0 if diff > 0 else 0.0)
        deltas.append({"metric": key, "before_kb": before, "after_kb": value, "delta_kb": diff, "delta_pct": pct})
        if diff > max_kb and pct > max_pct:
            regressions.append(f"{key}: {before} -> {value} KB (+{diff} KB, +{pct}%)")
    return deltas, regressions


def main(argv=None):
    p = argparse.ArgumentParser(description="Static asset budget gate for a build directory.")
    p.add_argument("--dir", required=True, help="production build output directory")
    p.add_argument("--budget", help="budget JSON (defaults built in)")
    p.add_argument("--baseline", help="JSON written by a previous --write run")
    p.add_argument("--write", help="write this run's measurements to a JSON file")
    p.add_argument("--json", action="store_true")
    p.add_argument("--top", type=int, default=10, help="largest assets to list")
    p.add_argument("--max-growth-pct", type=float, default=5.0)
    p.add_argument("--max-growth-kb", type=float, default=10.0)
    args = p.parse_args(argv)

    if not os.path.isdir(args.dir):
        print(f"not a directory: {args.dir}", file=sys.stderr)
        return 2
    budget = dict(DEFAULT_BUDGET)
    try:
        if args.budget:
            with open(args.budget, encoding="utf-8") as fh:
                budget.update(json.load(fh))
        baseline = None
        if args.baseline:
            with open(args.baseline, encoding="utf-8") as fh:
                baseline = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error reading input: {exc}", file=sys.stderr)
        return 2

    assets, source_maps = scan(args.dir)
    if not assets:
        print(f"no assets found under {args.dir}; build first", file=sys.stderr)
        return 2
    summary = summarize(assets)
    measured, rows, breaches = check_budget(summary, budget)
    deltas, regressions = ([], [])
    if baseline:
        deltas, regressions = compare(measured, baseline, args.max_growth_pct, args.max_growth_kb)
    top = sorted(assets, key=lambda a: a["gzip"], reverse=True)[:args.top]

    report = {"dir": args.dir, "measured": measured, "budget": rows, "breaches": breaches,
              "deltas": deltas, "regressions": regressions, "source_maps": source_maps,
              "totals": summary["totals"],
              "largest_assets": [{"path": a["path"], "category": a["category"],
                                  "raw_kb": kb(a["raw"]), "gzip_kb": kb(a["gzip"])} for a in top]}
    if args.write:
        with open(args.write, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"[bundle-budget] {args.dir}: {len(assets)} assets")
        print(f"{'metric':28} {'value KB':>10} {'budget KB':>10}  status")
        for r in rows:
            print(f"{r['metric']:28} {r['value_kb']:>10} {r['budget_kb']:>10}  {'ok' if r['pass'] else 'OVER'}")
        print("largest assets (gzip KB):")
        for a in report["largest_assets"]:
            print(f"  {a['gzip_kb']:>8}  {a['category']:6} {a['path']}")
        for d in deltas:
            print(f"delta {d['metric']}: {d['before_kb']} -> {d['after_kb']} KB ({d['delta_kb']:+} KB, {d['delta_pct']:+}%)")
        if source_maps:
            print(f"WARNING: {len(source_maps)} source map(s) in the build output; do not deploy them publicly")
        for b in breaches:
            print(f"BUDGET BREACH {b}")
        for r in regressions:
            print(f"REGRESSION {r}")
        print("STATUS:", "FAIL" if breaches or regressions else "PASS")
    return 1 if breaches or regressions else 0


if __name__ == "__main__":
    sys.exit(main())
