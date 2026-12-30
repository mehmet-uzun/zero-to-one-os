#!/usr/bin/env python3
"""Weighted decision matrix with sensitivity and close-call analysis.

Usage:
    python3 decision_matrix.py --sample > matrix.json     # print an input example
    python3 decision_matrix.py --file matrix.json         # analyze
    cat matrix.json | python3 decision_matrix.py --file - # read stdin
    python3 decision_matrix.py --file matrix.json --json  # machine-readable output

Input JSON:
    {"decision": "...",
     "criteria": [{"name": "...", "weight": 0.3}],
     "options":  [{"name": "...", "scores": {"<criterion name>": 1..10}}]}

Scores are 1 to 10 (10 is best; phrase risk criteria so that 10 means low risk).
Weights are normalized to sum to 1. A missing score is an error, not a default.
Standard library only. Exit 0 on success, 2 on invalid input.
"""
import argparse
import json
import sys

SAMPLE = {
    "decision": "How to extend runway",
    "criteria": [
        {"name": "Speed to impact", "weight": 0.25},
        {"name": "Execution risk (10 = low risk)", "weight": 0.30},
        {"name": "Team morale impact (10 = positive)", "weight": 0.20},
        {"name": "Runway extension", "weight": 0.15},
        {"name": "Strategic fit", "weight": 0.10},
    ],
    "options": [
        {"name": "Cut costs 25%", "scores": {
            "Speed to impact": 9, "Execution risk (10 = low risk)": 8,
            "Team morale impact (10 = positive)": 2, "Runway extension": 8, "Strategic fit": 5}},
        {"name": "Bridge funding", "scores": {
            "Speed to impact": 6, "Execution risk (10 = low risk)": 5,
            "Team morale impact (10 = positive)": 7, "Runway extension": 6, "Strategic fit": 7}},
        {"name": "Accelerate revenue", "scores": {
            "Speed to impact": 4, "Execution risk (10 = low risk)": 3,
            "Team morale impact (10 = positive)": 9, "Runway extension": 9, "Strategic fit": 10}},
    ],
}


class InputError(Exception):
    pass


def validate(data):
    if not isinstance(data, dict):
        raise InputError("top level must be an object")
    crit = data.get("criteria")
    opts = data.get("options")
    if not isinstance(crit, list) or len(crit) < 2:
        raise InputError("need at least 2 criteria")
    if not isinstance(opts, list) or len(opts) < 2:
        raise InputError("need at least 2 options")
    names = [c.get("name") for c in crit]
    if len(set(names)) != len(names) or not all(names):
        raise InputError("criterion names must be unique and non-empty")
    for c in crit:
        w = c.get("weight")
        if not isinstance(w, (int, float)) or w <= 0:
            raise InputError("criterion '%s' needs a positive weight" % c["name"])
    for o in opts:
        scores = o.get("scores", {})
        for n in names:
            v = scores.get(n)
            if not isinstance(v, (int, float)) or not 1 <= v <= 10:
                raise InputError("option '%s' needs a 1-10 score for '%s'" % (o.get("name"), n))


def normalized(weights):
    total = sum(weights)
    return [w / total for w in weights]


def totals(options, names, weights):
    out = []
    for o in options:
        out.append((o["name"], sum(o["scores"][n] * w for n, w in zip(names, weights))))
    return sorted(out, key=lambda x: x[1], reverse=True)


def sensitivity(options, names, weights):
    """Shift each weight by +-10/20/30 percentage points, rescale the rest, report first flip."""
    base_winner = totals(options, names, weights)[0][0]
    result = {}
    for i, n in enumerate(names):
        flip = None
        for delta in (0.10, 0.20, 0.30):
            for sign in (-1, 1):
                w = list(weights)
                new = min(0.99, max(0.01, w[i] + sign * delta))
                rest = sum(w) - w[i]
                scale = (1 - new) / rest if rest > 0 else 0
                w = [new if j == i else x * scale for j, x in enumerate(w)]
                winner = totals(options, names, w)[0][0]
                if winner != base_winner and flip is None:
                    flip = {"at_points": int(round(delta * 100)), "direction": sign, "winner": winner}
        result[n] = flip
    return base_winner, result


def analyze(data):
    validate(data)
    names = [c["name"] for c in data["criteria"]]
    weights = normalized([c["weight"] for c in data["criteria"]])
    ranked = totals(data["options"], names, weights)
    winner, sens = sensitivity(data["options"], names, weights)
    top = ranked[0][1]
    close = [
        {"option": n, "score": round(s, 2), "gap_pct": round((top - s) / top * 100, 1)}
        for n, s in ranked[1:] if (top - s) / top * 100 <= 15
    ]
    fragile = [n for n, f in sens.items() if f]
    return {
        "decision": data.get("decision", ""),
        "weights": {n: round(w, 3) for n, w in zip(names, weights)},
        "ranking": [{"option": n, "score": round(s, 2)} for n, s in ranked],
        "winner": winner,
        "close_calls": close,
        "sensitivity": sens,
        "confidence": "medium" if fragile or close else "high",
        "fragile_criteria": fragile,
    }


def render(res):
    lines = ["DECISION MATRIX: %s" % res["decision"], "", "Weights"]
    for n, w in res["weights"].items():
        lines.append("  %-40s %5.1f%%" % (n, w * 100))
    lines += ["", "Ranking (weighted score out of 10)"]
    for i, r in enumerate(res["ranking"], 1):
        lines.append("  %d. %-36s %5.2f" % (i, r["option"], r["score"]))
    if res["close_calls"]:
        lines += ["", "Close calls (within 15% of the winner)"]
        for c in res["close_calls"]:
            lines.append("  %s: %.2f (gap %.1f%%): recheck the scores" % (c["option"], c["score"], c["gap_pct"]))
    lines += ["", "Sensitivity (does the winner survive weight shifts of 10 to 30 points?)"]
    for n, f in res["sensitivity"].items():
        if f is None:
            lines.append("  STABLE   %s" % n)
        else:
            sign = "+" if f["direction"] > 0 else "-"
            lines.append("  FRAGILE  %s: flips to '%s' at %s%d points" % (n, f["winner"], sign, f["at_points"]))
    lines += ["", "Confidence: %s" % res["confidence"]]
    if res["fragile_criteria"]:
        lines.append("Validate your weighting of: %s" % ", ".join(res["fragile_criteria"]))
    lines.append("The matrix informs the call; it does not make it. Check the scores before trusting the winner.")
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description="Weighted decision matrix with sensitivity analysis")
    p.add_argument("--file", help="JSON input path, or - for stdin")
    p.add_argument("--sample", action="store_true", help="print an input example and exit")
    p.add_argument("--json", action="store_true", help="print JSON instead of text")
    a = p.parse_args()
    if a.sample:
        print(json.dumps(SAMPLE, indent=2))
        return 0
    if not a.file:
        p.print_usage(sys.stderr)
        return 2
    try:
        raw = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read()
        res = analyze(json.loads(raw))
    except (OSError, ValueError, InputError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    print(json.dumps(res, indent=2) if a.json else render(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
