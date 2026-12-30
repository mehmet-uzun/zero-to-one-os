#!/usr/bin/env python3
"""Shared helpers for the customer-success scoring scripts (standard library only).

Imported by health_score_calculator.py, churn_risk_analyzer.py and
expansion_opportunity_scorer.py. Not meant to be run directly.
"""

import json
import sys
from datetime import date, datetime
from typing import Any, Dict, Iterable, List, Optional

SEGMENT_ALIASES = {
    "enterprise": "enterprise",
    "ent": "enterprise",
    "mid-market": "mid-market",
    "mid_market": "mid-market",
    "midmarket": "mid-market",
    "mid market": "mid-market",
    "mm": "mid-market",
    "smb": "smb",
    "small business": "smb",
    "small-business": "smb",
}

DEFAULTS_NOTE = (
    "Default weights, thresholds and revenue assumptions are illustrative. "
    "Do not present results as facts about an account until the user confirms "
    "the inputs and the methodology (or supplies --config)."
)

_MISSING = object()


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Return numerator / denominator, or *default* when denominator is zero."""
    if not denominator:
        return default
    return numerator / denominator


def clamp(value: float, lo: float = 0.0, hi: float = 100.0) -> float:
    """Clamp *value* between *lo* and *hi*."""
    return max(lo, min(hi, value))


def normalize_segment(raw: Any) -> Optional[str]:
    """Map a segment label to enterprise / mid-market / smb, or None if unknown."""
    if not isinstance(raw, str):
        return None
    return SEGMENT_ALIASES.get(raw.strip().lower())


def get_path(data: Dict[str, Any], dotted: str) -> Any:
    """Return the value at a dotted path, or the _MISSING sentinel."""
    node: Any = data
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return _MISSING
        node = node[part]
    return node


def missing_fields(customer: Dict[str, Any], required: Iterable[str],
                   allow_empty: Iterable[str] = (),
                   unknown_values: Iterable[str] = ("unknown",)) -> List[str]:
    """List required dotted paths that are absent, null, empty, or explicitly unknown.

    Paths in *allow_empty* may hold an empty list or object (a confirmed "none").
    """
    unknown = {u.lower() for u in unknown_values}
    may_be_empty = set(allow_empty)
    out: List[str] = []
    for path in required:
        value = get_path(customer, path)
        if value is _MISSING or value is None:
            out.append(path)
        elif isinstance(value, str) and (not value.strip() or value.strip().lower() in unknown):
            out.append(f"{path} (unknown)")
        elif isinstance(value, (list, dict)) and not value and path not in may_be_empty:
            out.append(f"{path} (empty)")
    return out


def num(data: Dict[str, Any], key: str, default: float = 0.0) -> float:
    """Read a numeric field; null or non-numeric values fall back to *default*."""
    value = data.get(key, default) if isinstance(data, dict) else default
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    return float(value)


def deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """Return a copy of *base* with *override* merged in recursively."""
    out = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = deep_merge(out[key], value)
        else:
            out[key] = value
    return out


def check_weights(weights: Dict[str, float], label: str) -> None:
    """Exit with an error when weights do not sum to 1.0."""
    total = sum(weights.values())
    if abs(total - 1.0) > 0.001:
        fail(f"{label} must sum to 1.0 (got {total:.3f}). Fix the config.")


def load_json(path: str) -> Any:
    """Load a JSON file or exit with a readable error."""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError:
        fail(f"File not found: {path}")
    except json.JSONDecodeError as exc:
        fail(f"Invalid JSON in {path}: {exc}")
    return None


def load_customers(path: str) -> List[Dict[str, Any]]:
    """Load the customers list from an input file shaped {"customers": [...]}."""
    data = load_json(path)
    customers = data.get("customers") if isinstance(data, dict) else None
    if not isinstance(customers, list) or not customers:
        fail("No customer records found. Expected a JSON object with a non-empty 'customers' list.")
    return customers


def strip_comments(value: Any) -> Any:
    """Drop keys starting with "_" (notes such as "_comment") at every level."""
    if isinstance(value, dict):
        return {k: strip_comments(v) for k, v in value.items() if not str(k).startswith("_")}
    return value


def load_config(path: Optional[str], section: str) -> Dict[str, Any]:
    """Return the config section for one script, or {} when no config is given.

    Keys starting with "_" are notes and are ignored, so a section holding only
    notes leaves the methodology labelled "defaults".
    """
    if not path:
        return {}
    data = load_json(path)
    if not isinstance(data, dict):
        fail("Config must be a JSON object.")
    value = data.get(section, {})
    if not isinstance(value, dict):
        fail(f"Config section '{section}' must be an object.")
    return strip_comments(value)


def parse_date(value: Any) -> Optional[date]:
    """Parse YYYY-MM-DD (extra characters after the date are ignored)."""
    if not isinstance(value, str) or len(value) < 10:
        return None
    try:
        return datetime.strptime(value[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def fail(message: str, code: int = 1) -> None:
    """Print an error to stderr and exit."""
    print(f"Error: {message}", file=sys.stderr)
    sys.exit(code)


def review_flags(customer: Dict[str, Any], required: Iterable[str],
                 allow_empty: Iterable[str] = ()) -> Dict[str, Any]:
    """Return data-completeness fields shared by every script's per-customer output."""
    missing = missing_fields(customer, required, allow_empty)
    segment_raw = customer.get("segment")
    if normalize_segment(segment_raw) is None:
        missing.append(f"segment (unrecognised: {segment_raw!r}; mid-market benchmarks used)")
    return {
        "data_complete": not missing,
        "missing_fields": missing,
        "needs_human_review": bool(missing),
    }


def money(value: float) -> str:
    """Format an amount without assuming a currency symbol."""
    return f"{value:,.0f}"
