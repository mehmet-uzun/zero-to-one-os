#!/usr/bin/env python3
"""Report CAPA aging, overdue items and program metrics from a CAPA register.

Reads the same register as check_capa.py. Every date calculation is relative to a
fixed reference date (``--as-of`` or ``metadata.review_date``); the tool never
reads the system clock. Metrics describe the CAPA program for management review;
they are not a compliance score.

Findings: OVERDUE (open past due date), AGING_ESCALATION (open longer than the
escalation threshold), EFFECTIVENESS_STALLED (waiting for effectiveness longer than
the stall threshold), DATE_MISSING (an open CAPA without open_date or due_date).

Exit codes: 0 no finding; 1 findings; 2 invalid or unsafe input.

Example:
    python3 scripts/capa_tracker.py register.json --as-of 2026-09-30
"""

from __future__ import annotations

from collections import Counter
from datetime import date
from statistics import median
from typing import Any

from _common import (
    Review,
    build_report,
    emit_report,
    guarded_main,
    load_json,
    require_root_object,
    resolve_as_of,
    standard_parser,
    valid_iso_date,
)

CLOSED = {"closed", "cancelled"}
BUCKETS = ((30, "0-30"), (60, "31-60"), (90, "61-90"), (120, "91-120"))


def _bucket(days: int) -> str:
    for limit, label in BUCKETS:
        if days <= limit:
            return label
    return ">120"


def _d(value: Any) -> date | None:
    return date.fromisoformat(value) if valid_iso_date(value) else None


def analyze(
    data: dict[str, Any],
    as_of: str | None,
    escalate_after: int,
    stall_after: int,
) -> tuple[dict[str, Any], int]:
    review = Review()
    reference = resolve_as_of(as_of, data.get("metadata"))
    if reference is None:
        review.add("AS_OF_REQUIRED", "metadata.review_date", "pass --as-of or set metadata.review_date")
    capas = review.list(data.get("capas"), "capas", min_items=1) or []

    status_counts: Counter[str] = Counter()
    severity_counts: Counter[str] = Counter()
    source_counts: Counter[str] = Counter()
    aging: dict[str, list[str]] = {label: [] for _, label in BUCKETS}
    aging[">120"] = []
    overdue: list[dict[str, Any]] = []
    cycle_days: list[int] = []
    effective = ineffective = reopened = 0

    for index, value in enumerate(capas):
        path = f"capas[{index}]"
        if not isinstance(value, dict):
            review.add("TYPE_OBJECT", path, "must be an object")
            continue
        cid = str(value.get("id", f"#{index}"))
        status = str(value.get("status", "unknown"))
        status_counts[status] += 1
        severity_counts[str(value.get("severity", "unspecified"))] += 1
        source_counts[str(value.get("source_type", "unspecified"))] += 1
        if value.get("recurrence_of"):
            reopened += 1
        result = value.get("effectiveness", {}).get("result") if isinstance(value.get("effectiveness"), dict) else None
        if result == "effective":
            effective += 1
        elif result == "ineffective":
            ineffective += 1

        opened = _d(value.get("open_date"))
        due = _d(value.get("due_date"))
        if status in CLOSED:
            closed_on = _d(value.get("closure_date"))
            if opened and closed_on and closed_on >= opened:
                cycle_days.append((closed_on - opened).days)
            continue
        if opened is None or due is None:
            review.add("DATE_MISSING", path, "open CAPA needs open_date and due_date (YYYY-MM-DD)")
        if reference is None or opened is None:
            continue
        age = (reference - opened).days
        aging[_bucket(max(age, 0))].append(cid)
        if due is not None and reference > due:
            overdue.append({"id": cid, "days_overdue": (reference - due).days, "owner": value.get("owner"), "severity": value.get("severity")})
            review.add("OVERDUE", path, f"{cid} is {(reference - due).days} days past its due date")
        if age > escalate_after:
            review.add(
                "AGING_ESCALATION",
                path,
                f"{cid} open {age} days (> {escalate_after}); escalate to management with a dated plan",
                "review",
            )
        if status == "effectiveness-pending" and age > stall_after:
            review.add(
                "EFFECTIVENESS_STALLED",
                path,
                f"{cid} awaiting effectiveness for a CAPA open {age} days; complete the check or extend with justification",
                "review",
            )

    decided = effective + ineffective
    report = build_report(
        "capa_tracker",
        review.findings,
        metrics={
            "as_of": reference.isoformat() if reference else None,
            "total": len(capas),
            "open": sum(n for s, n in status_counts.items() if s not in CLOSED),
            "overdue": len(overdue),
            "reopened_or_recurrence": reopened,
            "closed_cycle_days_median": median(cycle_days) if cycle_days else None,
            "effectiveness_first_decisions": decided,
            "effective_share": round(effective / decided, 3) if decided else None,
        },
    )
    report["by_status"] = dict(sorted(status_counts.items()))
    report["by_severity"] = dict(sorted(severity_counts.items()))
    report["by_source"] = dict(sorted(source_counts.items()))
    report["aging_open"] = {k: sorted(v) for k, v in aging.items()}
    report["overdue"] = sorted(overdue, key=lambda o: (-o["days_overdue"], o["id"]))
    report["method"] = (
        f"Ages from open_date to the reference date; escalation threshold {escalate_after} days, "
        f"effectiveness stall threshold {stall_after} days. Thresholds are organizational "
        "defaults to be set in the CAPA procedure."
    )
    return report, 1 if review.findings else 0


def main() -> int:
    parser = standard_parser(
        "Report CAPA aging, overdue items and program metrics.",
        "Path to the local CAPA register JSON file",
    )
    parser.add_argument("--as-of", help="Reference date (default: metadata.review_date)")
    parser.add_argument("--escalate-after", type=int, default=90, help="Days open before management escalation (default 90)")
    parser.add_argument("--stall-after", type=int, default=120, help="Days open in effectiveness-pending before a stall flag (default 120)")
    args = parser.parse_args()
    data = require_root_object(load_json(args.input))
    report, code = analyze(data, args.as_of, args.escalate_after, args.stall_after)
    emit_report(report, args.output, force=args.force, compact=args.compact)
    return code


if __name__ == "__main__":
    guarded_main(main)
