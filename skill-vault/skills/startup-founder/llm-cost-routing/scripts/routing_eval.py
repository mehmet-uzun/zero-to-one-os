#!/usr/bin/env python3
"""Routing eval: calibrate a cheap gate's confidence threshold, fail-closed.

Standard library only. Input is a JSONL file of labelled decisions made by the gate
(a rule, a classic classifier or a small model) on held-out items:

  {"id": "m1", "expected": "spam", "predicted": "spam", "confidence": 0.97}

At threshold t the gate HANDLES an item when confidence >= t and its prediction is not
the escalation label; everything else ESCALATES to the expensive path (big model or a
person). A handled item with a wrong label is an error the expensive path never sees.

Errors involving a critical label must be zero by default. The escalation label is always
critical (an item that needed the expensive path but was handled cheaply); add labels whose
mistakes are costly with --critical. The recommended threshold is the lowest one
(most traffic diverted) that keeps the handled error rate <= --max-error and critical
errors <= --max-critical. If no threshold qualifies, the answer is "no gate": keep the
decision on the expensive path. A gate that guesses is worse than no gate.

Usage:
  python3 routing_eval.py decisions.jsonl [--max-error 0.01] [--critical needs_human --critical fraud]
                          [--escalate-label escalate] [-o routing_eval.json]
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

GRID = [0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 0.97, 0.99]


def load(path):
    rows = []
    for n, ln in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not ln.strip():
            continue
        r = json.loads(ln)
        for key in ("expected", "predicted"):
            if key not in r:
                raise ValueError(f"line {n}: missing '{key}'")
        r["confidence"] = float(r.get("confidence", 1.0))
        rows.append(r)
    if not rows:
        raise ValueError("no rows")
    return rows


def at_threshold(rows, t, escalate_label, critical):
    handled = [r for r in rows if r["confidence"] >= t and r["predicted"] != escalate_label]
    errors = [r for r in handled if r["predicted"] != r["expected"]]
    crit = [r for r in errors if r["expected"] in critical or r["predicted"] in critical]
    return {"threshold": t, "handled": len(handled), "escalated": len(rows) - len(handled),
            "coverage": round(len(handled) / len(rows), 4),
            "errors": len(errors), "error_rate_handled": round(len(errors) / len(handled), 4) if handled else 0.0,
            "critical_errors": len(crit),
            "error_examples": [{k: r.get(k) for k in ("id", "expected", "predicted", "confidence")} for r in errors[:5]]}


def evaluate(rows, max_error, critical, escalate_label, max_critical):
    thresholds = sorted(set(GRID) | {round(r["confidence"], 4) for r in rows})
    table = [at_threshold(rows, t, escalate_label, critical) for t in thresholds]
    ok = [s for s in table if s["handled"] and s["error_rate_handled"] <= max_error and s["critical_errors"] <= max_critical]
    best = min(ok, key=lambda s: s["threshold"]) if ok else None
    overall = sum(1 for r in rows if r["predicted"] == r["expected"]) / len(rows)
    confusion = Counter((r["expected"], r["predicted"]) for r in rows)
    verdict = (f"gate at confidence >= {best['threshold']}: handles {best['coverage']:.0%} of items, "
               f"{best['error_rate_handled']:.2%} errors on handled, {best['critical_errors']} critical; "
               "the rest escalates" if best else
               "no threshold meets the error limits: keep this decision on the expensive path (no gate)")
    return {"items": len(rows), "accuracy_all_items": round(overall, 4),
            "limits": {"max_error": max_error, "max_critical": max_critical, "critical_labels": sorted(critical),
                       "escalate_label": escalate_label},
            "recommended": best, "verdict": verdict,
            "sweep": [{k: v for k, v in s.items() if k != "error_examples"} for s in table if s["threshold"] in GRID],
            "confusion": [{"expected": e, "predicted": p, "count": n} for (e, p), n in confusion.most_common()]}


def main(argv=None):
    p = argparse.ArgumentParser(description="Calibrate a gate's confidence threshold, fail-closed.")
    p.add_argument("decisions")
    p.add_argument("--max-error", type=float, default=0.01, help="allowed error rate on handled items")
    p.add_argument("--max-critical", type=int, default=0)
    p.add_argument("--critical", action="append", default=[], help="label whose errors are critical (repeatable)")
    p.add_argument("--escalate-label", default="escalate", help="prediction meaning 'send to the expensive path'")
    p.add_argument("-o", "--output")
    a = p.parse_args(argv)
    try:
        critical = set(a.critical) | {a.escalate_label}
        result = evaluate(load(a.decisions), a.max_error, critical, a.escalate_label, a.max_critical)
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    if a.output:
        Path(a.output).write_text(json.dumps(result, indent=2, ensure_ascii=False))
    print(f"Items: {result['items']}  accuracy over all items: {result['accuracy_all_items']:.2%}")
    print(f"{'threshold':>9} {'coverage':>8} {'err_rate':>8} {'critical':>8}")
    for s in result["sweep"]:
        print(f"{s['threshold']:>9} {s['coverage']:>8.2%} {s['error_rate_handled']:>8.2%} {s['critical_errors']:>8}")
    print(result["verdict"])
    return 0 if result["recommended"] else 3


if __name__ == "__main__":
    sys.exit(main())
