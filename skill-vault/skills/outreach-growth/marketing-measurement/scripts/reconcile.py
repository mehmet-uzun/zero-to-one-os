#!/usr/bin/env python3
"""Comparability gate for conversion numbers from several sources (stdlib only).

Refuses to add numbers that do not mean the same thing. Sources are compared on the fields that define a
conversion count; while any field differs, values are reported side by side with their definitions and NO total
is computed. When all sources share the definition, totals and overlap against the source of truth are computed.

Input JSON:
  {"source_of_truth": "backend",
   "sources": [{"name": "backend", "conversions": 120, "value": 9000.0,
                "event": "purchase", "value_definition": "net of refunds", "window_days": 0, "scope": "click",
                "counting": "one_per_order", "dedup_id": "order_id", "timezone": "UTC", "currency": "USD",
                "model": "none", "modeled": false},
               {"name": "platform_a", "conversions": 100, "window_days": 7, "scope": "click_view", ...}]}
Gate fields: event, value_definition, window_days, scope, counting, dedup_id, timezone, currency, model, modeled.
A missing field counts as unknown, and unknown never equals anything.

Usage: reconcile.py data.json [--format json]
Exit codes: 0 comparable (totals computed), 2 not comparable (side by side only), 1 input error.
"""
import argparse
import json
import sys

GATE = ["event", "value_definition", "window_days", "scope", "counting", "dedup_id", "timezone", "currency", "model", "modeled"]


def reconcile(data):
    sources = data.get("sources") or []
    if len(sources) < 2:
        raise ValueError("need at least two sources")
    truth_name = data.get("source_of_truth")
    names = [s.get("name") for s in sources]
    if truth_name not in names:
        raise ValueError("source_of_truth must name one of the sources: %s" % names)
    differing = []
    for f in GATE:
        vals = [s.get(f, "<unknown>") for s in sources]
        if "<unknown>" in vals or len(set(map(json.dumps, vals))) > 1:
            differing.append({"field": f, "values": dict(zip(names, vals))})
    side = [{"name": s["name"], "conversions": s.get("conversions"), "value": s.get("value"),
             "definition": {f: s.get(f, "<unknown>") for f in GATE}} for s in sources]
    out = {"comparable": not differing, "differences": differing, "side_by_side": side, "source_of_truth": truth_name}
    truth = next(s for s in sources if s["name"] == truth_name)
    if not differing:
        total = sum(s.get("conversions", 0) for s in sources)
        out["claimed_total"] = total
        out["verified_by_truth"] = truth.get("conversions")
        out["overlap_claims"] = total - truth.get("conversions", 0)
        out["note"] = ("Claims above the source-of-truth count are the same conversions counted by several systems; "
                       "allocate them with a causal test (holdout), not by trusting the loudest platform.")
    else:
        out["note"] = ("Not comparable: the sources differ on %s. Do not add them. Reconcile windows and definitions "
                       "first (for example align the window, drop view-through, or export on one timezone), then rerun."
                       % ", ".join(d["field"] for d in differing))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("input_file")
    ap.add_argument("--format", choices=["text", "json"], default="text", dest="fmt")
    a = ap.parse_args(argv)
    try:
        with open(a.input_file, "r", encoding="utf-8") as fh:
            r = reconcile(json.load(fh))
    except (OSError, ValueError, StopIteration, TypeError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 1
    if a.fmt == "json":
        print(json.dumps(r, indent=2))
    else:
        print("COMPARABLE: %s" % ("yes" if r["comparable"] else "NO, no total computed"))
        for s in r["side_by_side"]:
            print("  %-14s conversions %-8s value %s" % (s["name"], s["conversions"], s["value"]))
        for d in r["differences"]:
            print("  differs on %s: %s" % (d["field"], d["values"]))
        if r["comparable"]:
            print("  claimed total %s vs source of truth %s (overlap %s)" % (r["claimed_total"], r["verified_by_truth"], r["overlap_claims"]))
        print(r["note"])
    return 0 if r["comparable"] else 2


if __name__ == "__main__":
    sys.exit(main())
