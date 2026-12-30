#!/usr/bin/env python3
"""Validate a competitor landscape CSV (and optionally its report) before anyone uses it.

CSV columns (header row, any order; extra columns are kept but ignored):
  required: name, type, price, currency, positioning, top_complaint, source_url, source_date
  optional: complaint_reviews (how many public reviews back the top complaint)

Rules (see ../references/landscape-csv.md):
  - type is Direct, Indirect or Substitute (case-insensitive).
  - price is a plain number (dot decimal, no symbol), empty or "unknown"; a number needs currency TRY or USD.
  - every row has an http(s) source_url and a source_date YYYY-MM-DD that is not in the future.
  - source_date older than --max-age-days (default 180) is stale (warning).
  - fewer than 3 rows is a thin landscape (warning); a complaint backed by fewer than 3 reviews,
    or with no count, is thin and is passed on to the buyer panel marked thin.
  - --report competitors.md: needs a gap section ("no gap" is a valid result) and an
    "Information gaps" section.

Usage:
  python3 landscape_check.py competitors.csv [--report competitors.md] [--today YYYY-MM-DD]
                             [--max-age-days 180] [--json] [--strict]

Exit codes: 0 valid, 1 warnings under --strict, 2 invalid input (message on stderr).
Standard library only, local files only, no network, no symlink inputs, inputs capped at 2 MB.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import statistics
import sys
from datetime import date
from pathlib import Path

SCHEMA = "competitive-intelligence/landscape/1"
MAX_BYTES = 2 * 1024 * 1024
REQUIRED = ["name", "type", "price", "currency", "positioning", "top_complaint", "source_url", "source_date"]
TYPES = {"direct": "Direct", "indirect": "Indirect", "substitute": "Substitute"}
CURRENCIES = {"TRY", "USD"}
THIN_MIN = 3
PRICE_RE = re.compile(r"^\d+(\.\d+)?$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")


class LandscapeError(ValueError):
    """Input cannot be read at all (missing file, symlink, too large, not CSV)."""


def read_text(path_text: str) -> str:
    path = Path(path_text)
    if path.is_symlink():
        raise LandscapeError(f"symlink inputs are not allowed: {path}")
    if not path.is_file():
        raise LandscapeError(f"input file not found: {path}")
    if path.stat().st_size > MAX_BYTES:
        raise LandscapeError(f"input exceeds {MAX_BYTES} bytes: {path}")
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise LandscapeError(f"{path}: not UTF-8 text: {exc}") from exc


def parse_date(text: str) -> date | None:
    if not DATE_RE.match(text):
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def parse_reviews(text: str) -> int | None:
    text = text.strip()
    return int(text) if text.isdigit() else None


def sections(markdown: str) -> list[tuple[str, str]]:
    """Return (heading, body) pairs for every markdown heading."""
    out: list[tuple[str, list[str]]] = []
    for line in markdown.splitlines():
        m = HEADING_RE.match(line.strip())
        if m:
            out.append((m.group(2).strip(), []))
        elif out:
            out[-1][1].append(line)
    return [(h, "\n".join(b)) for h, b in out]


def check_report(path_text: str, names: list[str], errors: list[str], warnings: list[str]) -> str | None:
    text = read_text(path_text)
    secs = sections(text)
    info = [b for h, b in secs if "information gap" in h.lower()]
    gap = [b for h, b in secs if re.search(r"\bgaps?\b", h.lower()) and "information" not in h.lower()]
    if not info:
        errors.append("report: missing an 'Information gaps' section (list what could not be verified)")
    if not gap:
        errors.append("report: missing a gap section (state the gap, or 'No gap' plainly)")
        return None
    body = gap[0]
    if re.search(r"\bno gap\b", body, re.IGNORECASE):
        return "no_gap"
    lowered = body.lower()
    if any(n.lower() in lowered for n in names if n):
        return "cited"
    warnings.append("report: gap section cites no competitor from the CSV; tie the gap to rows and their complaints")
    return "uncited"


def check(csv_path: str, today: str | None = None, max_age_days: int = 180, report: str | None = None) -> dict:
    today_d = parse_date(today) if today else date.today()
    if today_d is None:
        raise LandscapeError(f"--today must be YYYY-MM-DD, got {today!r}")
    text = read_text(csv_path)
    try:
        reader = csv.DictReader(io.StringIO(text))
        header = [h.strip() for h in (reader.fieldnames or [])]
        raw_rows = list(reader)
    except csv.Error as exc:
        raise LandscapeError(f"{csv_path}: not valid CSV: {exc}") from exc

    errors: list[str] = []
    warnings: list[str] = []
    result = {
        "schema": SCHEMA, "rows": 0, "by_type": {}, "price_range": {}, "mixed_currency": False,
        "thin_landscape": True, "stale": [], "objections": [], "gap": None,
        "errors": errors, "warnings": warnings,
    }
    missing = [c for c in REQUIRED if c not in header]
    if missing:
        errors.append(f"missing required column(s): {', '.join(missing)}")
        return result

    seen: set[str] = set()
    prices: dict[str, list[float]] = {}
    by_type = {"Direct": 0, "Indirect": 0, "Substitute": 0}
    names: list[str] = []
    for i, raw in enumerate(raw_rows, start=2):
        row = {(k or "").strip(): (v or "").strip() for k, v in raw.items() if k is not None}
        name = row.get("name", "")
        label = f"line {i} ({name or 'no name'})"
        if not name:
            errors.append(f"{label}: name is empty")
        elif name.lower() in seen:
            errors.append(f"{label}: duplicate name")
        seen.add(name.lower())
        names.append(name)

        kind = TYPES.get(row["type"].lower())
        if kind is None:
            errors.append(f"{label}: type must be Direct, Indirect or Substitute, got {row['type']!r}")
        else:
            by_type[kind] += 1

        price, cur = row["price"], row["currency"].upper()
        if price == "" or price.lower() == "unknown":
            if kind != "Substitute":
                warnings.append(f"{label}: price unknown; keep it unknown, never estimate silently")
        elif not PRICE_RE.match(price):
            errors.append(f"{label}: price must be a plain number like 1234.50 (no symbol, no thousands separator), got {price!r}")
        elif not cur:
            errors.append(f"{label}: a price needs a currency (TRY or USD)")
        elif cur not in CURRENCIES:
            errors.append(f"{label}: currency must be TRY or USD, got {cur!r}; convert with a dated rate and note it")
        else:
            prices.setdefault(cur, []).append(float(price))

        url = row["source_url"]
        if not re.match(r"^https?://\S+$", url):
            errors.append(f"{label}: source_url must be an http(s) link, got {url!r}")

        d = parse_date(row["source_date"])
        if d is None:
            errors.append(f"{label}: source_date must be YYYY-MM-DD, got {row['source_date']!r}")
        elif d > today_d:
            errors.append(f"{label}: source_date {d} is in the future (today {today_d})")
        elif (today_d - d).days > max_age_days:
            result["stale"].append(name)
            warnings.append(f"{label}: stale source ({(today_d - d).days} days old, limit {max_age_days}); re-check before use")

        complaint = row["top_complaint"]
        if complaint:
            reviews = parse_reviews(row.get("complaint_reviews", ""))
            result["objections"].append({
                "competitor": name, "type": kind, "complaint": complaint, "reviews": reviews,
                "thin": reviews is None or reviews < THIN_MIN, "source_url": url,
            })

    result["rows"] = len(raw_rows)
    result["by_type"] = by_type
    result["thin_landscape"] = len(raw_rows) < THIN_MIN
    if result["thin_landscape"]:
        warnings.append(f"thin landscape: {len(raw_rows)} row(s), fewer than {THIN_MIN}; search again before concluding")
    if by_type["Direct"] == 0:
        warnings.append("no Direct competitor listed; confirm none exists or say so in the report")
    if by_type["Substitute"] == 0:
        warnings.append("no Substitute listed (do nothing, in-house, a workaround); every buyer solves the problem somehow")
    for cur, vals in prices.items():
        result["price_range"][cur] = {
            "n": len(vals), "min": min(vals), "median": float(statistics.median(vals)), "max": max(vals),
        }
    if len(prices) > 1:
        result["mixed_currency"] = True
        warnings.append("mixed currencies: price ranges are per currency; convert with a dated rate before comparing")
    if report:
        result["gap"] = check_report(report, names, errors, warnings)
    return result


def render_text(r: dict) -> str:
    lines = [f"rows: {r['rows']}  by type: {r['by_type']}  thin landscape: {r['thin_landscape']}"]
    for cur, pr in r["price_range"].items():
        lines.append(f"price {cur}: n={pr['n']} min={pr['min']} median={pr['median']} max={pr['max']}")
    thin = sum(1 for o in r["objections"] if o["thin"])
    lines.append(f"objections for the panel: {len(r['objections'])} ({thin} thin)")
    if r["gap"]:
        lines.append(f"gap: {r['gap']}")
    lines += [f"ERROR {e}" for e in r["errors"]]
    lines += [f"WARN {w}" for w in r["warnings"]]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Validate a competitor landscape CSV (Direct/Indirect/Substitute, dated, linked).")
    ap.add_argument("csv", help="competitors.csv")
    ap.add_argument("--report", help="competitors.md to check for the gap and Information gaps sections")
    ap.add_argument("--today", help="reference date YYYY-MM-DD (default: today)")
    ap.add_argument("--max-age-days", type=int, default=180, help="sources older than this are stale (default 180)")
    ap.add_argument("--json", action="store_true", help="print the full JSON result")
    ap.add_argument("--strict", action="store_true", help="exit 1 when there are warnings")
    args = ap.parse_args(argv)
    if args.max_age_days < 1:
        print("error: --max-age-days must be at least 1", file=sys.stderr)
        return 2
    try:
        r = check(args.csv, today=args.today, max_age_days=args.max_age_days, report=args.report)
    except LandscapeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(r, ensure_ascii=False, indent=2) if args.json else render_text(r))
    if r["errors"]:
        print(f"invalid landscape: {len(r['errors'])} error(s)", file=sys.stderr)
        return 2
    if args.strict and r["warnings"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
