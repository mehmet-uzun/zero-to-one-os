#!/usr/bin/env python3
"""Monte Carlo delivery forecast from per-period throughput (items finished per sprint or week).

Usage:
    python3 throughput_forecast.py --history 4,6,3,5,7,5 --remaining 24
    python3 throughput_forecast.py --history 4,6,3,5,7,5 --remaining 24 --seed 7 --runs 10000

Rules: needs at least 3 periods and at least 10 completed items in total, otherwise it
refuses (exit 3). Output is percentile ranges of periods needed, never a single date.
Zero-throughput periods are valid samples. Standard library only.
"""
import argparse
import json
import random
import sys


def percentile(sorted_vals, p):
    idx = min(len(sorted_vals) - 1, max(0, int(round(p / 100 * len(sorted_vals))) - 1))
    return sorted_vals[idx]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--history", required=True, help="comma separated items finished per period, oldest first")
    ap.add_argument("--remaining", type=int, required=True, help="items still to finish")
    ap.add_argument("--runs", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--output", choices=["text", "json"], default="text")
    a = ap.parse_args()
    try:
        hist = [int(x) for x in a.history.split(",") if x.strip() != ""]
    except ValueError:
        print("history must be integers", file=sys.stderr)
        return 2
    if a.remaining < 0 or any(h < 0 for h in hist):
        print("negative values are not allowed", file=sys.stderr)
        return 2
    if len(hist) < 3 or sum(hist) < 10:
        print(f"REFUSED: need >= 3 periods and >= 10 completed items (got {len(hist)} periods, {sum(hist)} items). "
              "A forecast from thin history is noise; collect more data or use a range estimate by hand.",
              file=sys.stderr)
        return 3
    if max(hist) == 0:
        print("REFUSED: all periods are zero", file=sys.stderr)
        return 3
    rng = random.Random(a.seed)
    results = []
    for _ in range(a.runs):
        done, periods = 0, 0
        while done < a.remaining and periods < 1000:
            done += rng.choice(hist)
            periods += 1
        results.append(periods)
    results.sort()
    out = {"remaining_items": a.remaining, "history": hist, "runs": a.runs, "seed": a.seed,
           "periods_needed": {f"p{p}": percentile(results, p) for p in (50, 70, 85, 95)},
           "note": "p70 is the commitment ceiling; quote the range, never one date"}
    if a.output == "json":
        print(json.dumps(out, indent=2))
    else:
        print(f"Remaining items: {a.remaining}; history: {hist}")
        for k, v in out["periods_needed"].items():
            print(f"  {k}: {v} periods or fewer")
        print(out["note"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
