#!/usr/bin/env python3
"""Seeded, rerunnable analysis skeleton for the data-analyst agent.

Copy it next to the analysis, replace analyse() with the real computation and
keep the structure: fixed seed, input checksum, data gate, every reported number
stored in results.json, a chart-ready CSV, and an independent recomputation of
the headline figure straight from the raw rows (standard library csv, no pandas).

Example (total and share of VALUE by group BY, headline = grand total):
    python3 analysis_template.py data.csv --value amount --by region --out out/

Requires pandas. Exit code 2 means the recomputed headline did not match.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import sys
from pathlib import Path

SEED = 20260101


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def data_gate(df, value: str, by: str) -> dict:
    """Report, never silently fix: rows, duplicates, missing values, impossible values."""
    gate = {
        "rows": int(len(df)),
        "duplicate_rows": int(df.duplicated().sum()),
        "missing_value_cells": int(df[value].isna().sum()),
        "missing_group_cells": int(df[by].isna().sum()),
        "negative_values": int((df[value] < 0).sum()),
    }
    gate["warnings"] = [f"{k}={v}" for k, v in gate.items() if k != "rows" and v]
    return gate


def analyse(df, value: str, by: str):
    """Replace with the real analysis. Returns (headline, table)."""
    table = df.groupby(by, dropna=False)[value].agg(["count", "sum", "mean"]).reset_index()
    table["share"] = table["sum"] / table["sum"].sum()
    return float(df[value].sum()), table.sort_values("sum", ascending=False)


def recompute_headline(path: Path, value: str) -> float:
    """Independent single pass over the raw rows; must not reuse the analysis code."""
    total = 0.0
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            cell = (row.get(value) or "").strip()
            if cell:
                total += float(cell)
    return total


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--value", required=True, help="numeric column to aggregate")
    parser.add_argument("--by", required=True, help="grouping column")
    parser.add_argument("--out", type=Path, required=True, help="output folder (created)")
    args = parser.parse_args()

    import pandas as pd

    random.seed(SEED)
    try:
        import numpy as np

        np.random.seed(SEED)
    except ModuleNotFoundError:
        pass

    df = pd.read_csv(args.csv)
    for column in (args.value, args.by):
        if column not in df.columns:
            parser.error(f"column not found: {column}")
    gate = data_gate(df, args.value, args.by)
    headline, table = analyse(df, args.value, args.by)
    check = recompute_headline(args.csv, args.value)
    matches = math.isclose(headline, check, rel_tol=1e-9, abs_tol=1e-9)

    args.out.mkdir(parents=True, exist_ok=True)
    table.to_csv(args.out / "chart_data.csv", index=False)
    results = {
        "seed": SEED,
        "input": {"file": args.csv.name, "sha256": sha256(args.csv)},
        "data_gate": gate,
        "headline": {"id": "H1", "name": f"total {args.value}", "value": headline, "recomputed": check, "match": matches},
        "tables": {"chart_data.csv": f"{args.value} by {args.by}"},
    }
    (args.out / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(results["headline"]))
    if not matches:
        print("MISMATCH: headline differs from the raw-row recomputation; stop and find out why", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
