#!/usr/bin/env python3
"""Three-point effort estimate from a CSV of work packages.

Usage: python3 effort_estimate.py packages.csv [--json] [--max-package 3]
CSV header: package,role,best,likely,worst (one unit throughout, e.g. man-months).
Use ; as separator when numbers have a decimal comma. Standard library only; writes nothing.
Exit codes: 0 ok, 1 bad input.
"""
import argparse
import csv
import json
import math
import sys

Z80 = 0.8416  # one-sided 80th percentile of the normal distribution
COLS = ("package", "role", "best", "likely", "worst")


def number(value, where):
    try:
        x = float(value.strip().replace(",", "."))
    except ValueError:
        raise ValueError("%s: %r is not a number" % (where, value))
    if not math.isfinite(x) or x < 0:
        raise ValueError("%s: %r is out of range" % (where, value))
    return x


def read_rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        lines = f.read().splitlines()
    if not lines:
        raise ValueError("file is empty")
    reader = csv.DictReader(lines, delimiter=";" if ";" in lines[0] else ",")
    missing = [c for c in COLS if c not in (reader.fieldnames or [])]
    if missing:
        raise ValueError("missing column: " + ", ".join(missing))
    rows = []
    for i, r in enumerate(reader, 2):
        if None in r or any(r[c] is None for c in COLS):
            raise ValueError("line %d: column count differs from header (decimal comma needs ; as separator)" % i)
        a, m, b = (number(r[c], "line %d %s" % (i, c)) for c in ("best", "likely", "worst"))
        if not a <= m <= b:
            raise ValueError("line %d: expected best <= likely <= worst" % i)
        rows.append({"package": r["package"].strip(), "role": r["role"].strip(), "best": a, "likely": m,
                     "worst": b, "mean": (a + 4 * m + b) / 6, "spread": (b - a) / 6})
    if not rows:
        raise ValueError("no work package")
    return rows


def summarize(rows, max_package=3.0):
    mean = sum(r["mean"] for r in rows)
    roles = {}
    warnings = []
    for r in rows:
        roles[r["role"]] = roles.get(r["role"], 0.0) + r["mean"]
        if r["best"] == r["worst"]:
            warnings.append("%s: single point, no range" % r["package"])
        if r["likely"] > max_package:
            warnings.append("%s: above %g, consider splitting" % (r["package"], max_package))
    return {
        "likely_total": sum(r["likely"] for r in rows),
        "mean_total": mean,
        "p80_independent": mean + Z80 * math.sqrt(sum(r["spread"] ** 2 for r in rows)),
        "p80_together": mean + Z80 * sum(r["spread"] for r in rows),
        "roles": roles,
        "warnings": warnings,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--max-package", type=float, default=3.0)
    a = ap.parse_args(argv)
    try:
        rows = read_rows(a.csv)
    except (OSError, UnicodeDecodeError, ValueError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 1
    s = summarize(rows, a.max_package)
    if a.json:
        print(json.dumps(dict(packages=rows, **s), ensure_ascii=False, indent=1))
        return 0
    print("| Package | Role | Best | Likely | Worst | Mean | Spread |\n|---|---|---|---|---|---|---|")
    for r in rows:
        print("| %s | %s | %.2f | %.2f | %.2f | %.2f | %.2f |" % tuple(
            r[k] for k in ("package", "role", "best", "likely", "worst", "mean", "spread")))
    print("\nLikely total: %.2f\nMean total: %.2f" % (s["likely_total"], s["mean_total"]))
    print("P80, packages independent: %.2f\nP80, packages slip together: %.2f" % (s["p80_independent"], s["p80_together"]))
    print("Mean by role: " + ", ".join("%s %.2f" % kv for kv in s["roles"].items()))
    for w in s["warnings"]:
        print("warning: " + w)
    return 0


if __name__ == "__main__":
    sys.exit(main())
