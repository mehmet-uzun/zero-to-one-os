#!/usr/bin/env python3
"""paired_bootstrap: is the candidate-minus-baseline delta bigger than noise?

Pairs items by id across two results files (results format, see
references/directory-contract.md), computes the mean delta of a per-item value,
and a paired bootstrap confidence interval for it. With --cluster-field, whole
clusters (for example all items generated from one source document, or one
conversation) are resampled together, which keeps correlated items from
narrowing the interval falsely. For binary verdicts it also reports the exact
McNemar test on the discordant pairs.

Value per item:
  --field verdict (default): pass = 1, fail or error = 0
  --field <name>: a numeric field such as score, latency_ms or cost_usd
  --pass-at T: with a graded 0-1 field, also count score >= T as pass and report
               the exact McNemar test on those binarized outcomes (McNemar is not
               defined for graded scores themselves; the bootstrap stays on the raw field)

Reading the result: the interval includes 0 -> "not established" (never "no effect").
Known-bad control items are excluded. Resampling uses a fixed --seed so the
interval is reproducible.

Exit codes: 0 report written; 2 input error (unreadable file, nothing paired,
non-numeric field).

Usage:
  paired_bootstrap.py --baseline eval/baseline-v1.json --candidate runs/r7/results.json
  paired_bootstrap.py --baseline B.json --candidate C.json --field score --cluster-field source_doc --json
"""
import argparse
import json
import math
import random
import sys


def load_items(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    items = data["items"] if isinstance(data, dict) else data
    return {str(it["id"]): it for it in items if it.get("control") != "known-bad"}


def value(it, field):
    if field == "verdict":
        return 1.0 if it.get("verdict") == "pass" else 0.0
    v = it.get(field)
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ValueError(f"item {it.get('id')} has non-numeric {field!r}: {v!r}")
    return float(v)


def mcnemar_exact(b, c):
    """Two-sided exact McNemar p-value from discordant counts b and c."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    return min(1.0, 2 * tail)


def percentile(sorted_vals, q):
    if not sorted_vals:
        return float("nan")
    pos = q * (len(sorted_vals) - 1)
    lo, hi = math.floor(pos), math.ceil(pos)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def bootstrap(diffs_by_cluster, iterations, seed, confidence):
    rng = random.Random(seed)
    clusters = list(diffs_by_cluster.values())
    k = len(clusters)
    stats = []
    for _ in range(iterations):
        total, count = 0.0, 0
        for _ in range(k):
            c = clusters[rng.randrange(k)]
            total += sum(c)
            count += len(c)
        stats.append(total / count)
    stats.sort()
    alpha = (1 - confidence) / 2
    return percentile(stats, alpha), percentile(stats, 1 - alpha)


def analyse(base, cand, field, cluster_field, iterations, seed, confidence, pass_at=None):
    ids = sorted(set(base) & set(cand))
    if not ids:
        raise ValueError("no item ids in common between the two files")
    unpaired = len(set(base) ^ set(cand))
    diffs, b_vals, c_vals = {}, [], []
    for i in ids:
        bv, cv = value(base[i], field), value(cand[i], field)
        b_vals.append(bv)
        c_vals.append(cv)
        key = str(cand[i].get(cluster_field) or base[i].get(cluster_field) or i) if cluster_field else i
        diffs.setdefault(key, []).append(cv - bv)
    n = len(ids)
    delta = (sum(c_vals) - sum(b_vals)) / n
    lo, hi = bootstrap(diffs, iterations, seed, confidence)
    if lo > 0:
        reading = "improvement established"
    elif hi < 0:
        reading = "regression established"
    else:
        reading = "not established (interval includes 0)"
    out = {
        "field": field, "n_paired": n, "n_unpaired": unpaired, "clusters": len(diffs),
        "baseline_mean": round(sum(b_vals) / n, 6), "candidate_mean": round(sum(c_vals) / n, 6),
        "delta": round(delta, 6), "ci": [round(lo, 6), round(hi, 6)], "confidence": confidence,
        "iterations": iterations, "seed": seed, "reading": reading,
    }
    if field == "verdict" or pass_at is not None:
        def ok(it):
            v = value(it, field)
            return v == 1 if field == "verdict" else v >= pass_at
        broken = sum(1 for i in ids if ok(base[i]) and not ok(cand[i]))
        fixed = sum(1 for i in ids if not ok(base[i]) and ok(cand[i]))
        out.update({"fixed": fixed, "broken": broken, "mcnemar_p": round(mcnemar_exact(broken, fixed), 6)})
        if field != "verdict":
            out["pass_at"] = pass_at
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Paired bootstrap interval on the candidate-minus-baseline delta.")
    ap.add_argument("--baseline", required=True)
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--field", default="verdict", help="verdict (default) or a numeric item field")
    ap.add_argument("--cluster-field", help="resample whole clusters sharing this item field")
    ap.add_argument("--iterations", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--confidence", type=float, default=0.95)
    ap.add_argument("--pass-at", dest="pass_at", type=float,
                    help="binarize a graded field at this threshold for the McNemar test")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if not 0 < args.confidence < 1 or args.iterations < 100:
        print("paired_bootstrap: need 0 < confidence < 1 and iterations >= 100", file=sys.stderr)
        return 2
    try:
        rep = analyse(load_items(args.baseline), load_items(args.candidate), args.field,
                      args.cluster_field, args.iterations, args.seed, args.confidence, args.pass_at)
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"paired_bootstrap: {e}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(rep, indent=2))
    else:
        scale = 100 if args.field == "verdict" else 1
        unit = " pts" if args.field == "verdict" else ""
        print(f"paired items {rep['n_paired']} (unpaired {rep['n_unpaired']}, clusters {rep['clusters']})")
        print(f"{args.field}: baseline {rep['baseline_mean'] * scale:.2f} -> candidate {rep['candidate_mean'] * scale:.2f}")
        print(f"delta {rep['delta'] * scale:+.2f}{unit}, {int(args.confidence * 100)}% CI "
              f"[{rep['ci'][0] * scale:+.2f}, {rep['ci'][1] * scale:+.2f}]{unit}: {rep['reading']}")
        if "mcnemar_p" in rep:
            print(f"flips: fixed {rep['fixed']}, broken {rep['broken']}; exact McNemar p = {rep['mcnemar_p']:.4f}")
        if rep["n_unpaired"]:
            print("WARNING: items present in only one file were ignored; check the fixture hashes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
