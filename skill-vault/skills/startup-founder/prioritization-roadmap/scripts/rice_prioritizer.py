#!/usr/bin/env python3
"""RICE prioritization with portfolio analysis, WSJF cross-check, sensitivity test and capacity roadmap.

RICE = (Reach x Impact x Confidence) / Effort. Stdlib only.

Input CSV columns (header required):
  name,reach,impact,confidence,effort[,description]
  optional WSJF columns: user_value,time_criticality,risk_reduction,job_size (1-10 each)
impact:     massive|high|medium|low|minimal, or a number (0.25-3)
confidence: high|medium|low, or a percent (e.g. 70)
effort:     xl|l|m|s|xs, or person-months as a number

Usage:
  python3 rice_prioritizer.py sample                      # writes sample_features.csv
  python3 rice_prioritizer.py features.csv --capacity 15  # person-months per quarter
  python3 rice_prioritizer.py features.csv --output json
"""

import argparse
import csv
import json
import sys

IMPACT = {"massive": 3.0, "high": 2.0, "medium": 1.0, "low": 0.5, "minimal": 0.25}
CONFIDENCE = {"high": 100.0, "medium": 80.0, "low": 50.0}
EFFORT = {"xl": 13.0, "l": 8.0, "m": 5.0, "s": 3.0, "xs": 1.0}
IMPACT_STEPS = ["minimal", "low", "medium", "high", "massive"]
EFFORT_STEPS = ["xs", "s", "m", "l", "xl"]
CONF_STEPS = ["low", "medium", "high"]
WSJF_COLS = ("user_value", "time_criticality", "risk_reduction", "job_size")


def impact_val(v):
    s = str(v).strip().lower()
    return IMPACT[s] if s in IMPACT else float(s)


def conf_val(v):
    s = str(v).strip().lower()
    return CONFIDENCE[s] if s in CONFIDENCE else float(s)


def effort_val(v):
    s = str(v).strip().lower()
    return EFFORT[s] if s in EFFORT else float(s)


def rice(f, reach=None, impact=None, conf=None, effort=None):
    reach = f["reach"] if reach is None else reach
    i = impact_val(f["impact"]) if impact is None else impact
    c = conf_val(f["confidence"]) if conf is None else conf
    e = effort_val(f["effort"]) if effort is None else effort
    return 0.0 if e <= 0 else reach * i * (c / 100.0) / e


def wsjf(f):
    if not all(k in f and f[k] not in ("", None) for k in WSJF_COLS):
        return None
    uv, tc, rr, js = (float(f[k]) for k in WSJF_COLS)
    return (uv + tc + rr) / js if js > 0 else None


def ranks(items, key):
    order = sorted(range(len(items)), key=lambda i: key(items[i]), reverse=True)
    return {items[i]["name"]: pos + 1 for pos, i in enumerate(order)}


def shift(steps, value, delta):
    s = str(value).strip().lower()
    if s not in steps:
        return value
    return steps[max(0, min(len(steps) - 1, steps.index(s) + delta))]


def sensitivity(features):
    """One-at-a-time stress test: shock a single item's estimate, re-rank, report rank drops.

    A uniform shock would not change the order, so each item is shocked alone:
    effort x2, reach / 2, impact one step lower, confidence one step lower.
    Also reports adjacent pairs whose scores are within 2x (order can flip on one wrong estimate).
    """
    base = ranks(features, lambda f: f["rice"])
    shocks = {
        "effort x2": lambda f: rice(f, effort=effort_val(f["effort"]) * 2),
        "reach / 2": lambda f: rice(f, reach=f["reach"] / 2),
        "impact one step lower": lambda f: rice(f, impact=impact_val(shift(IMPACT_STEPS, f["impact"], -1))),
        "confidence one step lower": lambda f: rice(f, conf=conf_val(shift(CONF_STEPS, f["confidence"], -1))),
    }
    drops = []
    for f in features:
        for label, fn in shocks.items():
            scores = {g["name"]: g["rice"] for g in features}
            scores[f["name"]] = fn(f)
            order = sorted(scores, key=lambda n: scores[n], reverse=True)
            new_rank = order.index(f["name"]) + 1
            if new_rank > base[f["name"]] and base[f["name"]] <= 3:
                drops.append({"name": f["name"], "shock": label, "from": base[f["name"]], "to": new_rank,
                              "leaves_top3": new_rank > 3})
    close_pairs = []
    for hi, lo in zip(features, features[1:]):
        if lo["rice"] > 0 and hi["rice"] / lo["rice"] < 2:
            close_pairs.append({"higher": hi["name"], "lower": lo["name"], "ratio": round(hi["rice"] / lo["rice"], 2)})
    return {"top3_rank_drops": drops, "pairs_within_2x": close_pairs}


def quadrant(f):
    hi = impact_val(f["impact"]) >= 2.0
    lo_effort = effort_val(f["effort"]) <= 3.0
    if hi and lo_effort:
        return "quick win"
    if hi:
        return "big bet"
    if lo_effort:
        return "fill-in"
    return "money pit"


def roadmap(features, capacity, buffer):
    usable = capacity * (1 - buffer)
    quarters, cur = [], {"quarter": 1, "features": [], "used": 0.0, "oversized": []}
    for f in features:
        e = effort_val(f["effort"])
        if cur["features"] and cur["used"] + e > usable:
            quarters.append(cur)
            cur = {"quarter": len(quarters) + 1, "features": [], "used": 0.0, "oversized": []}
        cur["features"].append(f["name"])
        cur["used"] += e
        if e > usable:
            f["note"] = "effort exceeds usable quarterly capacity: split it"
            cur["oversized"].append(f["name"])
    if cur["features"]:
        quarters.append(cur)
    for q in quarters:
        q["capacity"] = capacity
        q["usable_after_buffer"] = round(usable, 2)
        q["used"] = round(q["used"], 2)
    return quarters


def load(path):
    out = []
    with open(path, newline="", encoding="utf-8") as fh:
        for n, row in enumerate(csv.DictReader(fh), 2):
            try:
                row["reach"] = float(row.get("reach") or 0)
            except ValueError:
                raise SystemExit(f"error: line {n}: reach must be a number, got {row.get('reach')!r}")
            out.append(row)
    return out


def sample(path="sample_features.csv"):
    rows = [
        ["name", "reach", "impact", "confidence", "effort", "description"],
        ["Onboarding checklist", 20000, "massive", "high", "s", "Guide new users to first value"],
        ["Search improvements", 15000, "high", "high", "m", "Better ranking and filters"],
        ["Social login", 12000, "high", "medium", "m", "Third-party sign in"],
        ["Dark mode", 8000, "medium", "high", "s", "Theme option"],
        ["Team collaboration", 4000, "massive", "low", "xl", "Shared workspaces"],
        ["Export to PDF", 3000, "medium", "low", "s", "Report export"],
        ["API rate limiting", 2000, "low", "high", "xs", "Protect the API"],
    ]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(rows)
    print(f"Sample written to {path}")


def main():
    ap = argparse.ArgumentParser(description="RICE prioritization with sensitivity and WSJF cross-check")
    ap.add_argument("input", help="CSV path or the word 'sample'")
    ap.add_argument("--capacity", type=float, default=10, help="person-months per quarter (default 10)")
    ap.add_argument("--buffer", type=float, default=0.2, help="capacity share kept free for unknowns (default 0.2)")
    ap.add_argument("--output", choices=["text", "json", "csv"], default="text")
    a = ap.parse_args()
    if a.input == "sample":
        sample()
        return 0
    try:
        feats = load(a.input)
        for f in feats:
            f["rice"] = round(rice(f), 2)
            f["quadrant"] = quadrant(f)
            w = wsjf(f)
            f["wsjf"] = None if w is None else round(w, 2)
    except (OSError, KeyError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    feats.sort(key=lambda f: f["rice"], reverse=True)
    sens = sensitivity(feats)
    flips = []
    if all(f["wsjf"] is not None for f in feats) and feats:
        rr = ranks(feats, lambda f: f["rice"])
        wr = ranks(feats, lambda f: f["wsjf"])
        flips = [{"name": n, "rice_rank": rr[n], "wsjf_rank": wr[n]} for n in rr if abs(rr[n] - wr[n]) >= 2]
    road = roadmap(feats, a.capacity, a.buffer)
    if a.output == "json":
        print(json.dumps({"features": feats, "sensitivity": sens, "rice_vs_wsjf_rank_gaps": flips, "roadmap": road}, indent=2, default=str))
    elif a.output == "csv":
        w = csv.writer(sys.stdout)
        w.writerow(["rank", "name", "rice", "wsjf", "quadrant"])
        for i, f in enumerate(feats, 1):
            w.writerow([i, f["name"], f["rice"], f["wsjf"], f["quadrant"]])
    else:
        print("RANKED (RICE)")
        for i, f in enumerate(feats, 1):
            print(f"{i:>2}. {f['name']}  RICE={f['rice']}  [{f['quadrant']}]  "
                  f"reach={int(f['reach'])} impact={f['impact']} conf={f['confidence']} effort={f['effort']}"
                  + (f"  WSJF={f['wsjf']}" if f["wsjf"] is not None else ""))
        counts = {}
        for f in feats:
            counts[f["quadrant"]] = counts.get(f["quadrant"], 0) + 1
        print("\nPORTFOLIO:", ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
        print("\nSENSITIVITY (one wrong estimate at a time: effort x2, reach / 2, impact or confidence one step lower)")
        leavers = [d for d in sens["top3_rank_drops"] if d["leaves_top3"]]
        if leavers:
            for d in leavers:
                print(f"- {d['name']} falls out of the top 3 if {d['shock']} (rank {d['from']} -> {d['to']})")
        else:
            print("- no top 3 item leaves the top 3 on a single wrong estimate")
        for p in sens["pairs_within_2x"]:
            print(f"- order fragile: {p['higher']} vs {p['lower']} (score ratio {p['ratio']}x)")
        if flips:
            print("\nRICE vs WSJF rank gaps (>= 2 places): " + ", ".join(f"{x['name']} ({x['rice_rank']} vs {x['wsjf_rank']})" for x in flips))
        print(f"\nROADMAP (capacity {a.capacity:g} person-months per quarter, {int(a.buffer*100)}% buffer)")
        for q in road:
            print(f"Q{q['quarter']}: {q['used']}/{q['usable_after_buffer']}  " + ", ".join(q["features"]))
            if q["oversized"]:
                print("   OVER CAPACITY, split before committing: " + ", ".join(q["oversized"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
