#!/usr/bin/env python3
"""
purchasing_cycle_analyzer.py - per-category purchasing cycle times with bottleneck flags.

Input: purchase records with dates for each step (request, approval, PO issued, goods
received, payment) and the number of approver hops. Output: per-category median and P90
cycle times and a bottleneck flag for any category whose median request-to-PO time is
more than 2x the cross-category median (theory of constraints: overall throughput is set
by the slowest category, not by the average process).

Usage:
  python3 purchasing_cycle_analyzer.py --sample
  python3 purchasing_cycle_analyzer.py --input pos.json --output cycle.md [--factor 2.0]

Stdlib only. Deterministic.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

LOW_N = 3  # fewer records than this: flag is low confidence


def _parse(d: Any) -> date | None:
    if not d:
        return None
    try:
        return datetime.strptime(str(d)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


@dataclass
class PORecord:
    category: str
    request_date: date | None
    approval_date: date | None
    po_issued_date: date | None
    goods_received_date: date | None
    payment_date: date | None
    approver_hops: int | None

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "PORecord":
        hops = d.get("approver_hops")
        return cls(
            category=str(d.get("category") or "Uncategorized"),
            request_date=_parse(d.get("request_date")),
            approval_date=_parse(d.get("approval_date")),
            po_issued_date=_parse(d.get("po_issued_date")),
            goods_received_date=_parse(d.get("goods_received_date")),
            payment_date=_parse(d.get("payment_date")),
            approver_hops=int(hops) if hops is not None else None,
        )


def _days(a: date | None, b: date | None) -> int | None:
    if a is None or b is None:
        return None
    return (b - a).days


def _p90(values: list[int]) -> float | None:
    if not values:
        return None
    s = sorted(values)
    k = (len(s) - 1) * 0.9
    lo = int(k)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def _median(values) -> float | None:
    return statistics.median(values) if values else None


@dataclass
class CategoryStats:
    category: str
    n: int
    req_to_appr_median: float | None
    req_to_po_median: float | None
    req_to_po_p90: float | None
    po_to_pay_median: float | None
    po_to_pay_p90: float | None
    hops_median: float | None
    bad_dates: int


def per_category_stats(records: list[PORecord]) -> dict[str, CategoryStats]:
    by_cat: dict[str, list[PORecord]] = {}
    for r in records:
        by_cat.setdefault(r.category, []).append(r)
    out: dict[str, CategoryStats] = {}
    for cat, recs in by_cat.items():
        bad = 0

        def collect(a_attr: str, b_attr: str) -> list[int]:
            nonlocal bad
            vals = []
            for r in recs:
                d = _days(getattr(r, a_attr), getattr(r, b_attr))
                if d is None:
                    continue
                if d < 0:  # step dated before the previous step: data error
                    bad += 1
                    continue
                vals.append(d)
            return vals

        r2a = collect("request_date", "approval_date")
        r2po = collect("request_date", "po_issued_date")
        po2pay = collect("po_issued_date", "payment_date")
        hops = [r.approver_hops for r in recs if r.approver_hops is not None and r.approver_hops >= 0]
        out[cat] = CategoryStats(cat, len(recs), _median(r2a), _median(r2po), _p90(r2po),
                                 _median(po2pay), _p90(po2pay), _median(hops), bad)
    return out


def baseline(stats: dict[str, CategoryStats]) -> float:
    meds = [s.req_to_po_median for s in stats.values() if s.req_to_po_median is not None]
    return statistics.median(meds) if meds else 0.0


def _fmt(v: float | None) -> str:
    return "-" if v is None else f"{v:.1f}"


def render_markdown(stats: dict[str, CategoryStats], factor: float) -> str:
    base = baseline(stats)
    threshold = base * factor if base > 0 else None
    L = ["# Purchasing cycle-time scorecard\n", f"- **Categories analyzed:** {len(stats)}"]
    if threshold is not None:
        L.append(f"- **Cross-category median (request to PO):** {base:.1f} days")
        L.append(f"- **Bottleneck threshold ({factor:g}x median):** {threshold:.1f} days\n")
    else:
        L.append("- Not enough dated records for a cross-category baseline\n")

    def is_bottleneck(s: CategoryStats) -> bool:
        return threshold is not None and s.req_to_po_median is not None and s.req_to_po_median > threshold

    L.append("## Per-category cycle times (days)\n")
    L.append("| Category | N | Req to approval median | Req to PO median | Req to PO P90 | "
             "PO to pay median | PO to pay P90 | Approver hops | Bottleneck |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|---|")
    for s in sorted(stats.values(), key=lambda s: -(s.req_to_po_median or 0)):
        flag = "-"
        if is_bottleneck(s):
            flag = "**BOTTLENECK**" + (" (low n)" if s.n < LOW_N else "")
        L.append(f"| {s.category} | {s.n} | {_fmt(s.req_to_appr_median)} | {_fmt(s.req_to_po_median)} | "
                 f"{_fmt(s.req_to_po_p90)} | {_fmt(s.po_to_pay_median)} | {_fmt(s.po_to_pay_p90)} | "
                 f"{_fmt(s.hops_median)} | {flag} |")
    L.append("")

    bad = sum(s.bad_dates for s in stats.values())
    if bad:
        L.append(f"Data warning: {bad} interval(s) skipped because a later step is dated before an "
                 "earlier one. Fix the source dates before trusting the medians.\n")

    bottlenecks = [s for s in stats.values() if is_bottleneck(s)]
    L.append("## Find the constraint\n")
    if bottlenecks:
        for s in bottlenecks:
            share = ""
            if s.req_to_appr_median is not None and s.req_to_po_median:
                share = f", approval takes {s.req_to_appr_median / s.req_to_po_median * 100:.0f}% of it"
            L.append(f"- **{s.category}**: request to PO median {s.req_to_po_median:.1f} d, "
                     f"P90 {_fmt(s.req_to_po_p90)} d, approver hops {_fmt(s.hops_median)}{share}")
        L.append("\nSpeeding up a non-bottleneck category does not change overall throughput. Fix the "
                 "constraint first:\n")
        L.append("- Long request to approval: routing by category risk, parallel review, a higher "
                 "auto-approve limit for low-risk repeat buys.")
        L.append("- Long approval to PO: PO creation friction; use catalog or framework buys for repeat categories.")
        L.append("- Many approver hops: one approver per amount band, not a chain.")
        L.append("- Long PO to pay: accounts payable cycle (matching, batch runs); renegotiate payment "
                 "terms only after measuring.")
    else:
        L.append("No category exceeds the bottleneck threshold. Check the baseline itself: a uniformly "
                 "slow process passes this test too.")
    return "\n".join(L)


SAMPLE_INPUT: list[dict[str, Any]] = [
    {"category": "SaaS / Subscription Software", "request_date": "2026-01-02", "approval_date": "2026-01-03",
     "po_issued_date": "2026-01-04", "goods_received_date": "2026-01-04", "payment_date": "2026-01-15",
     "approver_hops": 1},
    {"category": "SaaS / Subscription Software", "request_date": "2026-02-01", "approval_date": "2026-02-03",
     "po_issued_date": "2026-02-05", "goods_received_date": "2026-02-05", "payment_date": "2026-02-20",
     "approver_hops": 1},
    {"category": "SaaS / Subscription Software", "request_date": "2026-03-01", "approval_date": "2026-03-02",
     "po_issued_date": "2026-03-04", "goods_received_date": "2026-03-04", "payment_date": "2026-03-22",
     "approver_hops": 1},
    {"category": "Outside Counsel", "request_date": "2026-01-05", "approval_date": "2026-02-15",
     "po_issued_date": "2026-02-28", "goods_received_date": "2026-02-28", "payment_date": "2026-03-30",
     "approver_hops": 4},
    {"category": "Outside Counsel", "request_date": "2026-02-01", "approval_date": "2026-03-12",
     "po_issued_date": "2026-03-30", "goods_received_date": "2026-03-30", "payment_date": "2026-04-30",
     "approver_hops": 4},
    {"category": "Outside Counsel", "request_date": "2026-03-01", "approval_date": "2026-04-25",
     "po_issued_date": "2026-05-05", "goods_received_date": "2026-05-05", "payment_date": "2026-06-15",
     "approver_hops": 5},
    {"category": "Cloud Infrastructure", "request_date": "2026-01-10", "approval_date": "2026-01-15",
     "po_issued_date": "2026-01-22", "goods_received_date": "2026-01-22", "payment_date": "2026-02-15",
     "approver_hops": 2},
    {"category": "Cloud Infrastructure", "request_date": "2026-02-05", "approval_date": "2026-02-12",
     "po_issued_date": "2026-02-20", "goods_received_date": "2026-02-20", "payment_date": "2026-03-12",
     "approver_hops": 2},
    {"category": "Recruiting Services", "request_date": "2026-01-15", "approval_date": "2026-01-22",
     "po_issued_date": "2026-01-28", "goods_received_date": "2026-01-28", "payment_date": "2026-02-20",
     "approver_hops": 2},
    {"category": "Recruiting Services", "request_date": "2026-02-10", "approval_date": "2026-02-15",
     "po_issued_date": "2026-02-22", "goods_received_date": "2026-02-22", "payment_date": "2026-03-15",
     "approver_hops": 2},
]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--input", help="JSON list of purchase records")
    p.add_argument("--factor", type=float, default=2.0, help="bottleneck = median above factor x baseline")
    p.add_argument("--output", help="write markdown here instead of stdout")
    p.add_argument("--sample", action="store_true", help="run on built-in sample data")
    a = p.parse_args(argv)
    if a.sample:
        data = SAMPLE_INPUT
    elif a.input:
        try:
            data = json.loads(Path(a.input).read_text())
        except Exception as e:  # noqa: BLE001
            print(f"error reading {a.input}: {e}", file=sys.stderr)
            return 2
    else:
        p.print_help()
        return 0
    md = render_markdown(per_category_stats([PORecord.from_dict(d) for d in data]), a.factor)
    if a.output:
        Path(a.output).write_text(md)
        print(f"wrote {a.output}")
    else:
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
