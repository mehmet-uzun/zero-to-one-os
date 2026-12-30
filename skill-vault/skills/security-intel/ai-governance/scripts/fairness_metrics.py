#!/usr/bin/env python3
"""Group fairness metrics with a significance-tested four-fifths rule.

Standard library only. Reads a CSV with one row per decision:
  group   (required)  protected or comparison group label
  y_pred  (required)  0/1 decision of the system (1 = favourable outcome)
  y_true  (optional)  0/1 ground truth, enables TPR/FPR/PPV and equalized odds
  score   (optional)  model probability 0-1, enables a calibration check

Per group: n, selection rate, TPR, FPR, PPV, expected calibration error.
Across groups: demographic parity difference, equal opportunity difference
(TPR gap), equalized odds difference (max of TPR and FPR gaps).
Four-fifths rule: impact ratio = group selection rate / reference group rate.
A ratio below 0.8 is reported as an adverse impact SIGNAL only when the rate
difference is also statistically significant (two-sided Fisher exact test
when any expected cell count < 5, otherwise a two-proportion z-test).
Small groups (< --min-group-size) are flagged as inconclusive.

These metrics conflict with each other; pick the ones that fit the decision
and its harms, and record why. A signal is a reason to investigate, not a
legal finding of discrimination.

Usage:
    python3 fairness_metrics.py decisions.csv
    python3 fairness_metrics.py decisions.csv --reference-group A --alpha 0.05 --output json
    python3 fairness_metrics.py decisions.csv --fail-on-signal       # exit 1 on any signal
"""

import argparse
import csv
import json
import math
import sys
from typing import Any, Dict, List, Optional


def rate(num: int, den: int) -> Optional[float]:
    return num / den if den else None


def fisher_two_sided(a: int, b: int, c: int, d: int) -> float:
    """Two-sided Fisher exact p-value for [[a, b], [c, d]]."""
    r1, c1, n = a + b, a + c, a + b + c + d

    def p_of(x: int) -> float:
        return math.comb(c1, x) * math.comb(n - c1, r1 - x) / math.comb(n, r1)

    p_obs = p_of(a)
    lo, hi = max(0, r1 + c1 - n), min(r1, c1)
    return min(1.0, sum(p_of(x) for x in range(lo, hi + 1) if p_of(x) <= p_obs * (1 + 1e-9)))


def z_two_sided(x1: int, n1: int, x2: int, n2: int) -> float:
    p = (x1 + x2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    if se == 0:
        return 1.0
    z = (x1 / n1 - x2 / n2) / se
    return math.erfc(abs(z) / math.sqrt(2))


def compare(x1: int, n1: int, x2: int, n2: int) -> Dict[str, Any]:
    a, b, c, d = x1, n1 - x1, x2, n2 - x2
    n = n1 + n2
    expected_min = min((a + b) * (a + c), (a + b) * (b + d), (c + d) * (a + c), (c + d) * (b + d)) / n if n else 0
    if expected_min < 5:
        return {"test": "fisher_exact", "p_value": fisher_two_sided(a, b, c, d)}
    return {"test": "two_proportion_z", "p_value": z_two_sided(x1, n1, x2, n2)}


def ece(pairs: List[tuple], bins: int) -> Optional[float]:
    if not pairs:
        return None
    total, err = len(pairs), 0.0
    for i in range(bins):
        lo, hi = i / bins, (i + 1) / bins
        inb = [(s, y) for s, y in pairs if (lo <= s < hi) or (i == bins - 1 and s == 1.0)]
        if inb:
            err += len(inb) / total * abs(sum(s for s, _ in inb) / len(inb) - sum(y for _, y in inb) / len(inb))
    return err


def load(path: str, gcol: str, pcol: str, tcol: str, scol: str) -> Dict[str, Dict[str, list]]:
    groups: Dict[str, Dict[str, list]] = {}
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or gcol not in reader.fieldnames or pcol not in reader.fieldnames:
            raise ValueError(f"CSV needs columns '{gcol}' and '{pcol}'")
        has_t, has_s = tcol in reader.fieldnames, scol in reader.fieldnames
        for row in reader:
            g = groups.setdefault(row[gcol], {"pred": [], "true": [], "score": []})
            g["pred"].append(int(row[pcol]))
            if has_t and row[tcol] != "":
                g["true"].append(int(row[tcol]))
            if has_s and row[scol] != "":
                g["score"].append(float(row[scol]))
    return groups


def analyze(groups: Dict[str, Dict[str, list]], reference: Optional[str], alpha: float, min_n: int, bins: int) -> Dict[str, Any]:
    per: Dict[str, Dict[str, Any]] = {}
    for g, d in groups.items():
        pred, true, score = d["pred"], d["true"], d["score"]
        n, sel = len(pred), sum(pred)
        m: Dict[str, Any] = {"n": n, "selected": sel, "selection_rate": rate(sel, n), "small_sample": n < min_n}
        if true and len(true) == n:
            tp = sum(1 for p, t in zip(pred, true) if p == 1 and t == 1)
            fp = sum(1 for p, t in zip(pred, true) if p == 1 and t == 0)
            pos, neg = sum(true), n - sum(true)
            m.update(tpr=rate(tp, pos), fpr=rate(fp, neg), ppv=rate(tp, sel))
        if score and true and len(score) == len(true):
            m["expected_calibration_error"] = ece(list(zip(score, true)), bins)
        per[g] = m
    if not per:
        raise ValueError("no rows")
    ref = reference if reference in per else max(per, key=lambda k: per[k]["selection_rate"] or 0)
    r = per[ref]
    signals, comparisons = [], {}
    for g, m in per.items():
        if g == ref:
            continue
        ratio = (m["selection_rate"] / r["selection_rate"]) if r["selection_rate"] else None
        test = compare(m["selected"], m["n"], r["selected"], r["n"])
        sig = test["p_value"] < alpha
        if ratio is None:
            verdict = "undefined_reference_rate_zero"
        elif ratio < 0.8 and sig:
            verdict = "adverse_impact_signal"
            signals.append(g)
        elif ratio < 0.8:
            verdict = "below_0.8_not_significant"
        elif sig:
            verdict = "significant_difference_ratio_ok"
        else:
            verdict = "no_signal"
        if m["small_sample"] or r["small_sample"]:
            verdict += "_small_sample_inconclusive"
        comparisons[g] = {"impact_ratio": ratio, **test, "verdict": verdict}

    def gap(key: str) -> Optional[float]:
        vals = [m[key] for m in per.values() if m.get(key) is not None]
        return (max(vals) - min(vals)) if len(vals) >= 2 else None

    tpr_gap, fpr_gap = gap("tpr"), gap("fpr")
    eo = max(x for x in (tpr_gap, fpr_gap) if x is not None) if (tpr_gap is not None or fpr_gap is not None) else None
    return {"reference_group": ref, "alpha": alpha, "min_group_size": min_n, "groups": per,
            "four_fifths": comparisons,
            "demographic_parity_difference": gap("selection_rate"),
            "equal_opportunity_difference": tpr_gap,
            "equalized_odds_difference": eo,
            "max_calibration_error_gap": gap("expected_calibration_error"),
            "adverse_impact_signals": signals,
            "note": "Signals require investigation and documented reasoning; they are not a legal finding."}


def main() -> int:
    ap = argparse.ArgumentParser(description="Group fairness metrics with significance-tested four-fifths rule.")
    ap.add_argument("csv")
    ap.add_argument("--group-col", default="group")
    ap.add_argument("--pred-col", default="y_pred")
    ap.add_argument("--true-col", default="y_true")
    ap.add_argument("--score-col", default="score")
    ap.add_argument("--reference-group")
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--min-group-size", type=int, default=30)
    ap.add_argument("--bins", type=int, default=10)
    ap.add_argument("--fail-on-signal", action="store_true")
    ap.add_argument("--output", choices=("text", "json"), default="text")
    a = ap.parse_args()
    try:
        groups = load(a.csv, a.group_col, a.pred_col, a.true_col, a.score_col)
        r = analyze(groups, a.reference_group, a.alpha, a.min_group_size, a.bins)
    except (OSError, ValueError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if a.output == "json":
        print(json.dumps(r, indent=2))
    else:
        print(f"Reference group: {r['reference_group']}  alpha: {r['alpha']}")
        for g, m in r["groups"].items():
            extra = "".join(f" {k}={m[k]:.3f}" for k in ("tpr", "fpr", "ppv", "expected_calibration_error") if m.get(k) is not None)
            print(f"  {g}: n={m['n']} selection_rate={m['selection_rate']:.3f}{extra}{' SMALL' if m['small_sample'] else ''}")
        for g, c in r["four_fifths"].items():
            ratio = "n/a" if c["impact_ratio"] is None else f"{c['impact_ratio']:.3f}"
            print(f"  {g} vs {r['reference_group']}: ratio={ratio} {c['test']} p={c['p_value']:.4f} -> {c['verdict']}")
        for k in ("demographic_parity_difference", "equal_opportunity_difference", "equalized_odds_difference", "max_calibration_error_gap"):
            if r[k] is not None:
                print(f"  {k}: {r[k]:.3f}")
        print(r["note"])
    return 1 if (a.fail_on_signal and r["adverse_impact_signals"]) else 0


if __name__ == "__main__":
    sys.exit(main())
