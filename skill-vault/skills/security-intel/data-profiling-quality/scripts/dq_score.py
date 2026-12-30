#!/usr/bin/env python3
"""Data Quality Score (DQS) and missingness-mechanism screen for CSV/TSV.

Standard library only, local only, bounded. Reuses the root-bounded I/O helpers
of the sibling scripts. Never modifies data; never prints raw cell values.

Dimensions and weights: completeness 30, consistency 25, validity 20,
uniqueness 15, timeliness 10. Timeliness is scored only when --time-column and
--as-of are given; otherwise the remaining weights are renormalized and the
report says so (no placeholder score is invented).
"""

from __future__ import annotations

import argparse
import hashlib
import math
import statistics
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from _common import (
    DEFAULT_MAX_FILE_BYTES,
    DEFAULT_MAX_ROWS,
    CliError,
    bounded_file_limit,
    checked_input_file,
    display_identifier,
    emit_json,
    run_cli,
)
from _tabular import resolve_column, scan_table

WEIGHTS = {
    "completeness": 30.0,
    "consistency": 25.0,
    "validity": 20.0,
    "uniqueness": 15.0,
    "timeliness": 10.0,
}
SILENT_NULL_TOKENS = frozenset(
    {"n/a", "na", "nan", "null", "none", "nil", "undefined", "missing", "unknown", "-", "?"}
)
SILENT_NUMERIC_SENTINELS = frozenset({"-1", "-9", "-99", "-999", "9999", "99999"})
MIN_NUMERIC_FOR_OUTLIERS = 20
MIN_LEVEL_ROWS = 30
MAX_SEGMENT_LEVELS = 20


def _parse_time(value: str) -> datetime | None:
    text = value.strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _to_float(value: str) -> float | None:
    try:
        number = float(value.strip())
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def _kind(value: str) -> str:
    text = value.strip()
    if text.casefold() in {"true", "false"}:
        return "bool"
    try:
        int(text)
        return "numeric"
    except ValueError:
        pass
    if _to_float(text) is not None:
        return "numeric"
    if len(text) >= 8 and text[:4].isdigit() and _parse_time(text) is not None:
        return "date"
    return "text"


def _quantiles(values: list[float]) -> tuple[float, float]:
    ordered = sorted(values)
    q = statistics.quantiles(ordered, n=4, method="inclusive")
    return q[0], q[2]


def read_columns(path: Path, max_rows: int) -> tuple[list[str], list[list[str]], bool]:
    header: list[str] = []
    cols: list[list[str]] = []

    def on_header(names: list[str]) -> None:
        header.extend(names)
        cols.extend([] for _ in names)

    def on_row(_index: int, row: list[str]) -> None:
        for i, value in enumerate(row):
            cols[i].append(value)

    summary = scan_table(path, max_rows=max_rows, on_header=on_header, on_row=on_row)
    return header, cols, summary.truncated


def parse_ranges(specs: list[str] | None, header: list[str]) -> dict[int, tuple[float | None, float | None]]:
    rules: dict[int, tuple[float | None, float | None]] = {}
    for spec in specs or []:
        try:
            name, bounds = spec.rsplit("=", 1)
            low_s, high_s = bounds.split(":", 1)
            low = float(low_s) if low_s else None
            high = float(high_s) if high_s else None
        except ValueError as exc:
            raise CliError("--range must look like column=min:max (either side may be empty)") from exc
        index = resolve_column(header, name)
        if index is not None:
            rules[index] = (low, high)
    return rules


def column_stats(
    index: int,
    values: list[str],
    declared: frozenset[str],
    ranges: dict[int, tuple[float | None, float | None]],
    as_of: datetime | None,
) -> dict[str, Any]:
    n = len(values)
    declared_missing = 0
    silent = 0
    silent_tokens: dict[str, int] = {}
    present: list[str] = []
    for value in values:
        key = value.strip().casefold()
        if key in declared:
            declared_missing += 1
            continue
        if key in SILENT_NULL_TOKENS or key in SILENT_NUMERIC_SENTINELS:
            silent += 1
            silent_tokens[key] = silent_tokens.get(key, 0) + 1
            continue
        present.append(value)
    kinds: dict[str, int] = {}
    for value in present:
        kind = _kind(value)
        kinds[kind] = kinds.get(kind, 0) + 1
    dominant = max(kinds, key=kinds.get) if kinds else None
    dominant_share = (kinds[dominant] / len(present)) if dominant else 1.0
    numerics = [x for x in (_to_float(v) for v in present) if x is not None] if dominant == "numeric" else []
    invalid = 0
    checked = 0
    if len(numerics) >= MIN_NUMERIC_FOR_OUTLIERS:
        q1, q3 = _quantiles(numerics)
        iqr = q3 - q1
        low, high = q1 - 3.0 * iqr, q3 + 3.0 * iqr
        checked += len(numerics)
        invalid += sum(1 for x in numerics if iqr > 0 and (x < low or x > high))
    if index in ranges:
        lo, hi = ranges[index]
        vals = [x for x in (_to_float(v) for v in present) if x is not None]
        checked += len(vals)
        invalid += sum(1 for x in vals if (lo is not None and x < lo) or (hi is not None and x > hi))
    if dominant == "date" and as_of is not None:
        parsed = [p for p in (_parse_time(v) for v in present) if p is not None]
        checked += len(parsed)
        invalid += sum(1 for p in parsed if p > as_of)
    distinct = len(set(present))
    return {
        "rows": n,
        "declared_missing": declared_missing,
        "silent_null_candidates": silent,
        "silent_tokens": dict(sorted(silent_tokens.items())),
        "present": len(present),
        "dominant_type": dominant,
        "dominant_share": dominant_share,
        "mixed_types": bool(kinds) and len(kinds) > 1 and dominant_share >= 0.8,
        "distinct": distinct,
        "constant": distinct <= 1 and bool(present),
        "high_cardinality_text": dominant == "text" and len(present) >= 100 and distinct / len(present) > 0.9,
        "checked": checked,
        "invalid": invalid,
        "numeric_mean": statistics.fmean(numerics) if numerics else None,
        "numeric_std": statistics.pstdev(numerics) if len(numerics) > 1 else None,
        "numeric_bounds": (
            (_quantiles(numerics)[0] - 3 * (_quantiles(numerics)[1] - _quantiles(numerics)[0]),
             _quantiles(numerics)[1] + 3 * (_quantiles(numerics)[1] - _quantiles(numerics)[0]))
            if len(numerics) >= MIN_NUMERIC_FOR_OUTLIERS else None
        ),
    }


def missing_mask(values: list[str], declared: frozenset[str], effective: bool) -> list[bool]:
    out = []
    for value in values:
        key = value.strip().casefold()
        out.append(key in declared or (effective and (key in SILENT_NULL_TOKENS or key in SILENT_NUMERIC_SENTINELS)))
    return out


def mechanism_screen(
    header: list[str],
    cols: list[list[str]],
    declared: frozenset[str],
    reveal: bool,
) -> list[dict[str, Any]]:
    n = len(cols[0]) if cols else 0
    masks = [missing_mask(c, declared, True) for c in cols]
    # low-cardinality segmenting columns (by present values)
    segment_cols: list[int] = []
    for i, c in enumerate(cols):
        levels = {v.strip().casefold() for v in c}
        if 2 <= len(levels) <= MAX_SEGMENT_LEVELS:
            segment_cols.append(i)
    results = []
    for i, mask in enumerate(masks):
        count = sum(mask)
        if count == 0 or n < 10:
            continue
        pct = 100.0 * count / n
        evidence: list[str] = []
        null_idx = {r for r, m in enumerate(mask) if m}
        for j, other in enumerate(masks):
            if j == i:
                continue
            other_idx = {r for r, m in enumerate(other) if m}
            if not other_idx:
                continue
            jac = len(null_idx & other_idx) / len(null_idx | other_idx)
            if jac > 0.5:
                evidence.append(
                    "co-null with " + display_identifier(header[j], kind="column", reveal_identifiers=reveal)
                )
        blocks = 10
        size = max(1, n // blocks)
        block_rates = []
        for b in range(blocks):
            seg = mask[b * size : (b + 1) * size if b < blocks - 1 else n]
            if seg:
                block_rates.append(sum(seg) / len(seg))
        overall = count / n
        if block_rates and overall > 0 and max(block_rates) / overall >= 3.0 and max(block_rates) >= 0.2:
            evidence.append("nulls concentrated in a row-position block (time or ingestion order effect)")
        for j in segment_cols:
            if j == i:
                continue
            by_level: dict[str, list[int]] = {}
            for r, v in enumerate(cols[j]):
                by_level.setdefault(v.strip().casefold(), []).append(1 if mask[r] else 0)
            rates = [sum(x) / len(x) for x in by_level.values() if len(x) >= MIN_LEVEL_ROWS]
            if len(rates) >= 2 and max(rates) - min(rates) >= 0.05 and max(rates) >= 2 * max(min(rates), 0.005):
                evidence.append(
                    "null rate varies by level of "
                    + display_identifier(header[j], kind="column", reveal_identifiers=reveal)
                )
                break
        if any(e.startswith("co-null") or e.startswith("null rate") for e in evidence):
            label = "MAR suspected"
        elif evidence:
            label = "MNAR suspected (systematic gap)"
        else:
            label = "no structure found by these screens (MCAR is not proven)"
        results.append(
            {
                "column": display_identifier(header[i], kind="column", reveal_identifiers=reveal),
                "missing_pct": round(pct, 2),
                "mechanism_screen": label,
                "evidence": evidence,
                "action": action_for(pct),
                "confidence": "assumed (heuristic screen; needs domain confirmation)",
            }
        )
    return results


def action_for(pct: float) -> str:
    if pct < 1:
        return "negligible: keep rows, note it; imputation optional with indicator"
    if pct < 10:
        return "candidate for imputation with an indicator column, only after mechanism is confirmed"
    if pct < 30:
        return "investigate root cause first; document the assumption; indicator column"
    return "domain review required; do not impute blindly; consider dropping the column"


def row_fingerprints(cols: list[list[str]], skip: int | None = None) -> list[bytes]:
    n = len(cols[0]) if cols else 0
    out = []
    for r in range(n):
        parts = [c[r] for i, c in enumerate(cols) if i != skip]
        out.append(hashlib.blake2s("\0".join(parts).encode("utf-8", "surrogatepass"), digest_size=16).digest())
    return out


def score(
    path: Path,
    max_rows: int,
    missing_tokens: list[str] | None,
    key_columns: list[str] | None,
    time_column: str | None,
    as_of: str | None,
    max_lag_days: float,
    range_specs: list[str] | None,
    split_column: str | None,
    baseline: Path | None,
    reveal: bool,
    monitor: bool,
) -> dict[str, Any]:
    declared = frozenset({"", *(t.strip().casefold() for t in (missing_tokens or []))})
    header, cols, truncated = read_columns(path, max_rows)
    n = len(cols[0]) if cols else 0
    if n == 0:
        raise CliError("the table has no data rows")
    as_of_dt: datetime | None = None
    if as_of:
        try:
            as_of_dt = datetime.combine(date.fromisoformat(as_of), datetime.max.time(), tzinfo=timezone.utc)
        except ValueError as exc:
            raise CliError("--as-of must be an ISO date such as 2026-01-31") from exc
    ranges = parse_ranges(range_specs, header)
    stats = [column_stats(i, c, declared, ranges, as_of_dt) for i, c in enumerate(cols)]
    ident = [display_identifier(h, kind="column", reveal_identifiers=reveal) for h in header]

    cells = n * len(header)
    declared_missing = sum(s["declared_missing"] for s in stats)
    silent = sum(s["silent_null_candidates"] for s in stats)
    completeness = 100.0 * (1 - (declared_missing + silent) / cells)
    consistency = 100.0 * statistics.fmean(s["dominant_share"] for s in stats)
    checked = sum(s["checked"] for s in stats)
    invalid = sum(s["invalid"] for s in stats)
    validity = 100.0 * (1 - invalid / checked) if checked else 100.0

    fps = row_fingerprints(cols)
    dup_rows = n - len(set(fps))
    uniq_parts = [100.0 * (1 - dup_rows / n)]
    dup_keys = None
    if key_columns:
        idxs = [resolve_column(header, k) for k in key_columns]
        keys = [tuple(cols[i][r] for i in idxs if i is not None) for r in range(n)]
        dup_keys = n - len(set(keys))
        uniq_parts.append(100.0 * (1 - dup_keys / n))
    uniqueness = min(uniq_parts)

    timeliness: float | None = None
    lag_days: float | None = None
    if time_column and as_of_dt is not None:
        ti = resolve_column(header, time_column)
        times = [t for t in (_parse_time(v) for v in cols[ti]) if t is not None]
        if times:
            lag_days = (as_of_dt - max(times)).total_seconds() / 86400.0
            if lag_days <= max_lag_days:
                timeliness = 100.0
            else:
                timeliness = max(0.0, 100.0 * (1 - (lag_days - max_lag_days) / (3 * max_lag_days)))
    elif time_column or as_of:
        raise CliError("timeliness needs both --time-column and --as-of")

    dims = {
        "completeness": completeness,
        "consistency": consistency,
        "validity": validity,
        "uniqueness": uniqueness,
    }
    if timeliness is not None:
        dims["timeliness"] = timeliness
    total_w = sum(WEIGHTS[k] for k in dims)
    dqs = sum(dims[k] * WEIGHTS[k] for k in dims) / total_w
    verdict = (
        "production-ready" if dqs >= 85 else "usable with documented caveats" if dqs >= 65 else "remediation required before use"
    )

    findings: list[dict[str, Any]] = []
    for i, s in enumerate(stats):
        if s["silent_null_candidates"]:
            findings.append(
                {
                    "type": "silent_null_candidates",
                    "column": ident[i],
                    "count": s["silent_null_candidates"],
                    "tokens": s["silent_tokens"],
                    "confidence": "likely (confirm the code means unknown before declaring it missing)",
                }
            )
        if s["mixed_types"]:
            findings.append({"type": "mixed_types", "column": ident[i], "dominant_share": round(s["dominant_share"], 4)})
        if s["constant"]:
            findings.append({"type": "constant_column", "column": ident[i]})
        if s["high_cardinality_text"]:
            findings.append({"type": "cardinality_explosion", "column": ident[i], "distinct": s["distinct"]})
    if dup_rows:
        findings.append({"type": "duplicate_rows", "count": dup_rows, "confidence": "verified (exact match)"})
    if dup_keys:
        findings.append({"type": "duplicate_keys", "count": dup_keys, "confidence": "verified (exact match)"})

    leakage = None
    if split_column:
        si = resolve_column(header, split_column)
        split_fp = row_fingerprints(cols, skip=si)
        seen: dict[bytes, set[str]] = {}
        for r, fp in enumerate(split_fp):
            seen.setdefault(fp, set()).add(cols[si][r].strip().casefold())
        crossing = sum(1 for v in seen.values() if len(v) > 1)
        leakage = {"rows_identical_across_splits": crossing, "audit_failed": crossing > 0}
        if crossing:
            findings.append({"type": "split_leakage", "count": crossing, "confidence": "verified (hash match, no raw rows printed)"})

    drift: list[dict[str, Any]] = []
    if baseline is not None:
        bh, bcols, _ = read_columns(baseline, max_rows)
        for i, name in enumerate(header):
            if name not in bh:
                continue
            bs = column_stats(0, bcols[bh.index(name)], declared, {}, None)
            if stats[i]["numeric_mean"] is not None and bs["numeric_mean"] is not None and bs["numeric_std"]:
                shift = abs(stats[i]["numeric_mean"] - bs["numeric_mean"]) / bs["numeric_std"]
                if shift > 2.0:
                    drift.append({"column": ident[i], "mean_shift_in_baseline_sd": round(shift, 2)})
        for d in drift:
            findings.append({"type": "distribution_shift", **d, "confidence": "likely"})

    report: dict[str, Any] = {
        "schema_version": "1.0",
        "rows_scanned": n,
        "columns": len(header),
        "truncated_at_max_rows": truncated,
        "dqs": round(dqs, 1),
        "verdict": verdict,
        "thresholds": {"production_ready": 85, "usable_with_caveats": 65},
        "dimensions": {k: round(v, 1) for k, v in dims.items()},
        "weights_used": {k: WEIGHTS[k] for k in dims},
        "timeliness_scored": timeliness is not None,
        "timeliness_note": None if timeliness is not None else "not scored: pass --time-column and --as-of; weights renormalized",
        "completeness_detail": {
            "declared_missing_cells": declared_missing,
            "silent_null_candidate_cells": silent,
            "silent_nulls_counted_as_missing": True,
        },
        "validity_detail": {"checked_values": checked, "invalid_values": invalid, "method": "3*IQR fences on numeric columns (>=20 values), --range rules, future dates vs --as-of"},
        "uniqueness_detail": {"duplicate_rows": dup_rows, "duplicate_keys": dup_keys},
        "timeliness_detail": {"lag_days": None if lag_days is None else round(lag_days, 2), "max_lag_days": max_lag_days},
        "missingness": mechanism_screen(header, cols, declared, reveal),
        "findings": findings,
        "split_leakage": leakage,
        "security": {"local_only": True, "raw_values_emitted": False, "data_modified": False},
        "notes": [
            "Scores summarize scanned rows only; a truncated scan is not a full validation.",
            "Mechanism labels are heuristic screens, never proof; do not auto-remediate assumed findings.",
        ],
    }
    if monitor:
        report["monitor_thresholds"] = [
            {
                "column": ident[i],
                "max_missing_pct": round(max(1.0, 1.5 * 100.0 * (s["declared_missing"] + s["silent_null_candidates"]) / n), 1),
                "value_bounds": None if s["numeric_bounds"] is None else [round(s["numeric_bounds"][0], 6), round(s["numeric_bounds"][1], 6)],
            }
            for i, s in enumerate(stats)
        ]
    return report


def _main() -> None:
    p = argparse.ArgumentParser(description="Compute a Data Quality Score and missingness-mechanism screen for a CSV/TSV.")
    p.add_argument("input", help="Local .csv or .tsv path inside --root")
    p.add_argument("--root", default=".", help="Existing directory that bounds input and output paths")
    p.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_FILE_BYTES)
    p.add_argument("--max-rows", type=int, default=DEFAULT_MAX_ROWS)
    p.add_argument("--missing-token", action="append", help="Declared missing code (repeat); empty is always missing")
    p.add_argument("--key", action="append", help="Exact key column (repeat for composite keys)")
    p.add_argument("--time-column", help="Exact ISO-8601 timestamp column for timeliness")
    p.add_argument("--as-of", help="Reference date YYYY-MM-DD for timeliness and future-date checks")
    p.add_argument("--max-lag-days", type=float, default=1.0, help="Allowed lag before timeliness decays (default 1)")
    p.add_argument("--range", action="append", dest="ranges", help="Domain rule column=min:max (repeat)")
    p.add_argument("--split-column", help="Exact split column; detects identical rows across splits via hashes")
    p.add_argument("--baseline", help="Known-good CSV/TSV inside --root for 2-sigma mean-shift checks")
    p.add_argument("--monitor", action="store_true", help="Also emit suggested monitoring thresholds")
    p.add_argument("--reveal-identifiers", action="store_true", help="Show sanitized column names instead of tokens")
    p.add_argument("--output", help="Optional .json output path inside --root")
    p.add_argument("--force", action="store_true")
    a = p.parse_args()
    max_bytes = bounded_file_limit(a.max_bytes)
    path = checked_input_file(a.input, root=a.root, suffixes={".csv", ".tsv"}, max_bytes=max_bytes)
    base = (
        checked_input_file(a.baseline, root=a.root, suffixes={".csv", ".tsv"}, max_bytes=max_bytes)
        if a.baseline
        else None
    )
    report = score(
        path,
        a.max_rows,
        a.missing_token,
        a.key,
        a.time_column,
        a.as_of,
        a.max_lag_days,
        a.ranges,
        a.split_column,
        base,
        a.reveal_identifiers,
        a.monitor,
    )
    emit_json(report, output=a.output, root=a.root, force=a.force)


def main() -> int:
    return run_cli(_main)


if __name__ == "__main__":
    raise SystemExit(main())
