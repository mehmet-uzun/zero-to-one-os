#!/usr/bin/env python3
"""Funnel analysis with bottleneck detection and segment comparison (stdlib only).

Input JSON, single funnel:   {"funnel": {"stages": ["Visit", "Signup", "Paid"], "counts": [1000, 120, 30]}}
Input JSON, segments:        {"stages": [...], "segments": {"organic": {"counts": [...]}, "paid": {"counts": [...]}}}
Counts must be non-increasing; an increase means the stages are not a strict funnel (or the data is dirty) and the
tool refuses instead of reporting a negative drop-off.

Usage: funnel.py data.json [--format json]      Exit codes: 0 ok, 1 input error.
"""
import argparse
import json
import sys


def div(a, b):
    return a / b if b else 0.0


def analyze_funnel(stages, counts):
    if len(stages) != len(counts) or not stages:
        raise ValueError("stages and counts must be non-empty and the same length")
    if any((not isinstance(c, (int, float))) or c < 0 for c in counts):
        raise ValueError("counts must be non-negative numbers")
    for i in range(1, len(counts)):
        if counts[i] > counts[i - 1]:
            raise ValueError("count rises from '%s' (%s) to '%s' (%s): not a strict funnel; dedupe the stage "
                             "definitions first" % (stages[i - 1], counts[i - 1], stages[i], counts[i]))
    metrics, worst_abs, worst_rel = [], (None, -1), (None, -1.0)
    for i, (s, c) in enumerate(zip(stages, counts)):
        m = {"stage": s, "count": c, "cumulative_pct": round(div(c, counts[0]) * 100, 2)}
        if i:
            prev = counts[i - 1]
            drop = prev - c
            rate = div(c, prev) * 100
            m.update(from_previous=stages[i - 1], conversion_pct=round(rate, 2), dropoff=drop,
                     dropoff_pct=round(100 - rate, 2) if prev else 0.0)
            if drop > worst_abs[1]:
                worst_abs = ("%s -> %s" % (stages[i - 1], s), drop)
            if prev and 100 - rate > worst_rel[1]:
                worst_rel = ("%s -> %s" % (stages[i - 1], s), round(100 - rate, 2))
        else:
            m.update(conversion_pct=100.0, dropoff=0, dropoff_pct=0.0)
        metrics.append(m)
    return {"stages": metrics, "overall_pct": round(div(counts[-1], counts[0]) * 100, 2),
            "entries": counts[0], "conversions": counts[-1],
            "bottleneck_absolute": {"transition": worst_abs[0], "lost": worst_abs[1]},
            "bottleneck_relative": {"transition": worst_rel[0], "dropoff_pct": worst_rel[1]}}


def analyze(data):
    if "segments" in data:
        stages = data.get("stages") or (data.get("funnel") or {}).get("stages") or []
        if not stages or not data["segments"]:
            raise ValueError("segments need a 'stages' list and at least one segment")
        results = {k: analyze_funnel(stages, v.get("counts", [])) for k, v in data["segments"].items()}
        ranking = sorted(({"segment": k, "overall_pct": r["overall_pct"], "entries": r["entries"],
                           "conversions": r["conversions"]} for k, r in results.items()),
                         key=lambda x: -x["overall_pct"])
        return {"segments": results, "ranking": ranking}
    f = data.get("funnel") or {}
    return analyze_funnel(f.get("stages", []), f.get("counts", []))


def fmt_one(r, title):
    lines = [title, "  entries %s, conversions %s, overall %.2f%%" % (r["entries"], r["conversions"], r["overall_pct"])]
    for m in r["stages"]:
        lines.append("  %-18s %9s  step %6.1f%%  cumulative %6.1f%%  lost %s" % (
            m["stage"], m["count"], m["conversion_pct"], m["cumulative_pct"], m["dropoff"]))
    b, rel = r["bottleneck_absolute"], r["bottleneck_relative"]
    lines.append("  largest absolute loss: %s (%s)" % (b["transition"], b["lost"]))
    lines.append("  largest relative loss: %s (%s%%)" % (rel["transition"], rel["dropoff_pct"]))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("input_file")
    ap.add_argument("--format", choices=["text", "json"], default="text", dest="fmt")
    a = ap.parse_args(argv)
    try:
        with open(a.input_file, "r", encoding="utf-8") as fh:
            result = analyze(json.load(fh))
    except (OSError, ValueError, TypeError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 1
    if a.fmt == "json":
        print(json.dumps(result, indent=2))
    elif "segments" in result:
        for k, r in result["segments"].items():
            print(fmt_one(r, "SEGMENT " + k))
        print("RANKING: " + ", ".join("%s %.2f%%" % (x["segment"], x["overall_pct"]) for x in result["ranking"]))
    else:
        print(fmt_one(result, "FUNNEL"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
