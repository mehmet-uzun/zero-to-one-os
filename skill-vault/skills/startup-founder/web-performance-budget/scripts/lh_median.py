#!/usr/bin/env python3
"""Median of several Lighthouse JSON reports, with a regression gate (standard library only).

Usage:
  python3 lh_median.py run1.json run2.json run3.json [--baseline prev-summary.json]
                       [--write summary.json] [--json] [--allow-fewer]
                       [--max-score-drop 5]

- Requires at least 3 runs of the same URL, form factor and Lighthouse version
  (--allow-fewer downgrades the run-count check to a warning).
- Prints the median, min and max of each metric and the spread of the performance score.
- With --baseline (a summary written by --write earlier): a performance score drop of more
  than --max-score-drop points is a regression (exit 1). Metric movements beyond the
  thresholds below are listed as warnings. Baselines from another Lighthouse version,
  URL or form factor are not comparable: reported, gate skipped.

Metric warning thresholds (both conditions must hold):
  LCP, FCP, Speed Index: +10% and +100 ms     TBT: +10% and +50 ms     CLS: +0.02 absolute

Exit codes: 0 ok, 1 regression or inconsistent runs, 2 usage error.
"""

import argparse
import json
import statistics
import sys

METRICS = {
    "fcp_ms": "first-contentful-paint",
    "lcp_ms": "largest-contentful-paint",
    "tbt_ms": "total-blocking-time",
    "cls": "cumulative-layout-shift",
    "speed_index_ms": "speed-index",
    "ttfb_ms": "server-response-time",
    "total_bytes": "total-byte-weight",
    "main_thread_ms": "mainthread-work-breakdown",
}
WARN_RULES = {
    "lcp_ms": ("rel_abs", 0.10, 100), "fcp_ms": ("rel_abs", 0.10, 100),
    "speed_index_ms": ("rel_abs", 0.10, 100), "tbt_ms": ("rel_abs", 0.10, 50),
    "cls": ("abs", None, 0.02),
}


def load(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    perf = data.get("categories", {}).get("performance", {}).get("score")
    audits = data.get("audits", {})
    run = {
        "file": path,
        "version": data.get("lighthouseVersion"),
        "url": data.get("finalDisplayedUrl") or data.get("finalUrl") or data.get("requestedUrl"),
        "form_factor": data.get("configSettings", {}).get("formFactor"),
        "performance": None if perf is None else round(perf * 100),
    }
    for key, audit_id in METRICS.items():
        run[key] = audits.get(audit_id, {}).get("numericValue")
    items = audits.get("network-requests", {}).get("details", {}).get("items")
    run["requests"] = len(items) if isinstance(items, list) else None
    return run


def summarize(runs):
    out = {}
    for key in ["performance", "requests"] + list(METRICS):
        values = [r[key] for r in runs if r[key] is not None]
        if not values:
            continue
        med = statistics.median(values)
        out[key] = {"median": round(med, 3 if key == "cls" else 1), "min": min(values), "max": max(values),
                    "spread": round(max(values) - min(values), 3)}
    return out


def compare(summary, baseline, max_drop):
    regressions, warnings = [], []
    prev = baseline.get("metrics", {})
    if "performance" in summary and "performance" in prev:
        drop = prev["performance"]["median"] - summary["performance"]["median"]
        if drop > max_drop:
            regressions.append(f"performance score {prev['performance']['median']} -> "
                               f"{summary['performance']['median']} (-{drop} points)")
    for key, (mode, rel, absolute) in WARN_RULES.items():
        if key not in summary or key not in prev:
            continue
        before, after = prev[key]["median"], summary[key]["median"]
        diff = after - before
        if mode == "abs" and diff > absolute:
            warnings.append(f"{key}: {before} -> {after} (+{round(diff, 3)})")
        elif mode == "rel_abs" and before and diff > absolute and diff / before > rel:
            warnings.append(f"{key}: {before} -> {after} (+{round(diff)} ms, +{round(diff / before * 100, 1)}%)")
    return regressions, warnings


def main(argv=None):
    p = argparse.ArgumentParser(description="Median of Lighthouse JSON runs with a regression gate.")
    p.add_argument("reports", nargs="+")
    p.add_argument("--baseline")
    p.add_argument("--write")
    p.add_argument("--json", action="store_true")
    p.add_argument("--allow-fewer", action="store_true")
    p.add_argument("--max-score-drop", type=float, default=5.0)
    args = p.parse_args(argv)

    try:
        runs = [load(path) for path in args.reports]
        baseline = None
        if args.baseline:
            with open(args.baseline, encoding="utf-8") as fh:
                baseline = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error reading input: {exc}", file=sys.stderr)
        return 2

    problems, notes = [], []
    if len(runs) < 3:
        (notes if args.allow_fewer else problems).append(f"only {len(runs)} run(s); use at least 3 and the median")
    for field in ("version", "url", "form_factor"):
        values = {r[field] for r in runs}
        if len(values) > 1:
            problems.append(f"runs differ in {field}: {sorted(map(str, values))}")
    summary = summarize(runs)
    meta = {"version": runs[0]["version"], "url": runs[0]["url"], "form_factor": runs[0]["form_factor"],
            "runs": len(runs)}

    regressions, warnings = [], []
    if baseline:
        bmeta = baseline.get("meta", {})
        mismatched = [f for f in ("version", "url", "form_factor") if bmeta.get(f) != meta[f]]
        if mismatched:
            notes.append("baseline not comparable (differs in " + ", ".join(mismatched) + "); gate skipped")
        else:
            regressions, warnings = compare(summary, baseline, args.max_score_drop)

    report = {"meta": meta, "metrics": summary, "problems": problems, "notes": notes,
              "regressions": regressions, "warnings": warnings}
    if args.write:
        with open(args.write, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"[lh-median] Lighthouse {meta['version']} | {meta['form_factor']} | {meta['url']} | {meta['runs']} runs")
        print(f"{'metric':16} {'median':>10} {'min':>10} {'max':>10}")
        for key, s in summary.items():
            print(f"{key:16} {s['median']:>10} {s['min']:>10} {s['max']:>10}")
        for line in problems:
            print("PROBLEM", line)
        for line in notes:
            print("NOTE", line)
        for line in warnings:
            print("WARN", line)
        for line in regressions:
            print("REGRESSION", line)
        print("STATUS:", "FAIL" if problems or regressions else "PASS")
    return 1 if problems or regressions else 0


if __name__ == "__main__":
    sys.exit(main())
