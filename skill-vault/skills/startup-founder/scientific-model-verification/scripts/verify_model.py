#!/usr/bin/env python3
"""Solver-agnostic verification checks for scientific model runs. Standard library only, offline.

  provenance  hash input files, record package versions and platform into a NEW json file
  refine      compare scalar results of a baseline run against refined runs (grid, tolerance, horizon)
  conserve    drift, sign and sum checks on a trajectory CSV (never clips or repairs values)
  replay      compare two numeric CSVs column by column (archive replay, analytic reference)

Exit codes: 0 check passed, 1 check failed or unresolved, 2 invalid input.
A passing check says the numerics behave; it never says the model matches reality.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata
import json
import math
import platform
import sys
from pathlib import Path


class Bad(ValueError):
    pass


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def fresh(path):
    path = Path(path)
    if path.exists():
        raise Bad(f"{path} exists; write each run to a new path")
    return path


def read_csv(path):
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.reader(handle)
        header = next(reader, None)
        if not header or len(set(header)) != len(header):
            raise Bad(f"{path}: needs a header row with unique column names")
        cols = {h: [] for h in header}
        for n, row in enumerate(reader, 2):
            if len(row) != len(header):
                raise Bad(f"{path}: row {n} has {len(row)} cells, expected {len(header)}")
            for h, cell in zip(header, row):
                try:
                    value = float(cell)
                except ValueError:
                    raise Bad(f"{path}: row {n}, column {h}: not numeric ({cell!r})") from None
                if not math.isfinite(value):
                    raise Bad(f"{path}: row {n}, column {h}: nonfinite value")
                cols[h].append(value)
    if not next(iter(cols.values())):
        raise Bad(f"{path}: no data rows")
    return cols


def need(cols, name, path):
    if name not in cols:
        raise Bad(f"{path}: no column {name!r}; have {sorted(cols)}")
    return cols[name]


def provenance(args):
    files = {}
    for f in args.file:
        if not Path(f).is_file():
            raise Bad(f"{f}: not a file")
        files[str(f)] = sha256(f)
    packages = {}
    for p in args.package:
        try:
            packages[p] = importlib.metadata.version(p)
        except importlib.metadata.PackageNotFoundError:
            packages[p] = "not installed"
    out = fresh(args.output)
    record = {"python": platform.python_version(), "platform": platform.platform(), "files_sha256": files,
              "packages": packages, "note": args.note or "",
              "reminder": "Record the delay or observable definition, units, solver tolerances and mesh with the results."}
    out.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return {"written": str(out), **record}, True


def refine(args):
    runs = json.loads(Path(args.runs).read_text(encoding="utf-8"))
    if not isinstance(runs, dict) or args.baseline not in runs:
        raise Bad(f"runs JSON must be an object containing the baseline run {args.baseline!r}")
    base = runs[args.baseline]
    quantities = args.quantity or sorted(base)
    rows, ok = [], True
    for name, values in runs.items():
        if name == args.baseline:
            continue
        for q in quantities:
            b, v = base.get(q), values.get(q)
            if b is None or v is None or not all(isinstance(x, (int, float)) and math.isfinite(x) for x in (b, v)):
                rows.append({"run": name, "quantity": q, "status": "unresolved", "reason": "missing, null or nonfinite value"})
                ok = False
                continue
            change = abs(v - b) / max(abs(b), args.floor)
            passed = change <= args.rtol
            ok &= passed
            rows.append({"run": name, "quantity": q, "baseline": b, "value": v, "relative_change": change,
                         "status": "within_tolerance" if passed else "exceeds_tolerance"})
    if not rows:
        raise Bad("No refined runs to compare")
    return {"rtol": args.rtol, "baseline": args.baseline, "comparisons": rows,
            "numerically_resolved": ok,
            "note": "Agreement between runs is a numerical-resolution check, not an error bar and not model validity. Report the grid, tolerance and horizon next to the value."}, ok


def conserve(args):
    cols = read_csv(args.csv)
    checks, ok = [], True
    for name in args.drift:
        v = need(cols, name, args.csv)
        scale = max(abs(v[0]), args.floor)
        drift = max(abs(x - v[0]) for x in v) / scale
        passed = drift <= args.rtol
        ok &= passed
        checks.append({"check": "drift", "column": name, "max_scaled_drift": drift, "limit": args.rtol, "passed": passed})
    for spec in args.min_value:
        name, _, bound = spec.partition("=")
        try:
            low = float(bound)
        except ValueError:
            raise Bad(f"--min-value expects COLUMN=NUMBER, got {spec!r}") from None
        smallest = min(need(cols, name, args.csv))
        passed = smallest >= low
        ok &= passed
        checks.append({"check": "lower_bound", "column": name, "minimum": smallest, "bound": low, "passed": passed,
                       "note": "A violation is a model or solver problem; do not clip it."})
    for spec in args.sum:
        names, _, target = spec.partition("=")
        group = names.split("+")
        try:
            goal = float(target)
        except ValueError:
            raise Bad(f"--sum expects COL1+COL2=NUMBER, got {spec!r}") from None
        data = [need(cols, n, args.csv) for n in group]
        err = max(abs(sum(vals) - goal) for vals in zip(*data))
        passed = err <= args.atol
        ok &= passed
        checks.append({"check": "sum", "columns": group, "target": goal, "max_abs_error": err, "limit": args.atol, "passed": passed})
    if not checks:
        raise Bad("Nothing to check: pass --drift, --min-value or --sum")
    return {"csv": str(args.csv), "rows": len(next(iter(cols.values()))), "checks": checks, "passed": ok}, ok


def replay(args):
    a, b = read_csv(args.a), read_csv(args.b)
    shared = [c for c in a if c in b] if not args.column else args.column
    if not shared:
        raise Bad("No shared columns to compare")
    rows, ok = [], True
    for c in shared:
        x, y = need(a, c, args.a), need(b, c, args.b)
        if len(x) != len(y):
            raise Bad(f"column {c}: different lengths ({len(x)} vs {len(y)}); align the grids first")
        worst_abs = max(abs(p - q) for p, q in zip(x, y))
        worst_rel = max(abs(p - q) / max(abs(p), abs(q), args.floor) for p, q in zip(x, y))
        passed = all(abs(p - q) <= args.atol + args.rtol * abs(q) for p, q in zip(x, y))
        ok &= passed
        rows.append({"column": c, "max_abs_diff": worst_abs, "max_rel_diff": worst_rel, "passed": passed})
    return {"a": str(args.a), "b": str(args.b), "atol": args.atol, "rtol": args.rtol, "columns": rows, "passed": ok}, ok


def build():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="action", required=True)
    s = sub.add_parser("provenance")
    s.add_argument("--file", action="append", default=[], help="input, model or config file to hash (repeatable)")
    s.add_argument("--package", action="append", default=[], help="installed package whose version to record (repeatable)")
    s.add_argument("--note", help="free text, e.g. delay definition and units")
    s.add_argument("--output", required=True, type=Path)
    s = sub.add_parser("refine")
    s.add_argument("--runs", required=True, type=Path, help='JSON: {"baseline": {"q": 1.0}, "finer": {"q": 1.001}}')
    s.add_argument("--baseline", default="baseline")
    s.add_argument("--quantity", action="append", help="quantity to compare (default: all in baseline)")
    s.add_argument("--rtol", type=float, default=0.01)
    s.add_argument("--floor", type=float, default=1e-300, help="denominator floor for near-zero baselines")
    s = sub.add_parser("conserve")
    s.add_argument("--csv", required=True, type=Path)
    s.add_argument("--drift", action="append", default=[], help="column that must stay at its initial value")
    s.add_argument("--min-value", action="append", default=[], help="COLUMN=LOWER_BOUND (for example concentration=-1e-12)")
    s.add_argument("--sum", action="append", default=[], help="COL1+COL2=TARGET (for example A+B=1)")
    s.add_argument("--rtol", type=float, default=1e-6, help="scaled drift limit")
    s.add_argument("--atol", type=float, default=1e-8, help="sum error limit")
    s.add_argument("--floor", type=float, default=1.0, help="denominator floor for drift scaling")
    s = sub.add_parser("replay")
    s.add_argument("--a", required=True, type=Path)
    s.add_argument("--b", required=True, type=Path)
    s.add_argument("--column", action="append")
    s.add_argument("--atol", type=float, default=1e-9)
    s.add_argument("--rtol", type=float, default=1e-6)
    s.add_argument("--floor", type=float, default=1e-300)
    return p


def main(argv=None):
    args = build().parse_args(argv)
    try:
        for name in ("rtol", "atol", "floor"):
            if getattr(args, name, 0) < 0:
                raise Bad(f"--{name} must be nonnegative")
        report, ok = {"provenance": provenance, "refine": refine, "conserve": conserve, "replay": replay}[args.action](args)
    except (Bad, OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
