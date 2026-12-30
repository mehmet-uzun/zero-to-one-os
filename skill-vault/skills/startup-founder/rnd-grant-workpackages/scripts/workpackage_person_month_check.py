#!/usr/bin/env python3
"""Deterministic R&D work-package timeline, deliverable, B-plan, and researcher FTE (adam-ay) validator."""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path


def validate_project(proj: dict) -> dict:
    fails = []
    warnings = []
    duration = int(proj.get("duration_months", 12))
    wps = proj.get("work_packages") or []
    if not wps:
        fails.append("no work_packages defined")

    monthly_fte: dict[str, dict[int, float]] = defaultdict(lambda: defaultdict(float))
    total_pm = 0.0
    covered_months: set[int] = set()

    for wp in wps:
        wid = wp.get("id", "?")
        s = int(wp.get("start_month", 1))
        e = int(wp.get("end_month", 1))
        if s < 1 or e > duration or s > e:
            fails.append(f"{wid}: invalid month range {s}..{e} for duration {duration}")
        else:
            covered_months.update(range(s, e + 1))
        if not (wp.get("deliverables") or []):
            fails.append(f"{wid}: missing concrete deliverables")
        if not (wp.get("risk_b_plan") or "").strip():
            fails.append(f"{wid}: missing risk_b_plan")
        months = max(1, e - s + 1)
        for alloc in wp.get("allocations") or []:
            person = str(alloc.get("person", "unknown"))
            pm = float(alloc.get("person_months", 0.0))
            if pm <= 0:
                fails.append(f"{wid}: non-positive person_months for {person}")
                continue
            total_pm += pm
            rate = pm / months
            for m in range(s, e + 1):
                monthly_fte[person][m] += rate

    overloads = []
    for person, m_map in sorted(monthly_fte.items()):
        for m, fte in sorted(m_map.items()):
            if fte > 1.001:
                overloads.append({"person": person, "month": m, "fte": round(fte, 2)})
                fails.append(f"FTE overload: {person} in month {m} has {fte:.2f} FTE (> 1.0)")

    gap_months = sorted(set(range(1, duration + 1)) - covered_months)
    if gap_months:
        warnings.append(f"uncovered timeline months: {gap_months}")

    return {
        "passed": len(fails) == 0,
        "duration_months": duration,
        "work_packages_count": len(wps),
        "total_person_months": round(total_pm, 2),
        "overloads": overloads,
        "gap_months": gap_months,
        "fails": fails,
        "warnings": warnings,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Validate R&D work packages and person-month (adam-ay) caps")
    ap.add_argument("--input", help="Path to R&D project JSON")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        good = {
            "duration_months": 12,
            "work_packages": [
                {"id": "IP1", "start_month": 1, "end_month": 4, "deliverables": ["Baseline benchmark report"], "risk_b_plan": "Fallback to public calibration set", "allocations": [{"person": "Lead-Eng", "person_months": 3.0}]},
                {"id": "IP2", "start_month": 5, "end_month": 12, "deliverables": ["Optimized edge engine"], "risk_b_plan": "Quantized hybrid runtime", "allocations": [{"person": "Lead-Eng", "person_months": 6.0}]},
            ],
        }
        bad = {
            "duration_months": 6,
            "work_packages": [
                {"id": "IP1", "start_month": 1, "end_month": 4, "deliverables": ["Spec"], "risk_b_plan": "Plan B", "allocations": [{"person": "Lead-Eng", "person_months": 3.5}]},
                {"id": "IP2", "start_month": 2, "end_month": 5, "deliverables": [], "risk_b_plan": "", "allocations": [{"person": "Lead-Eng", "person_months": 3.0}]},
            ],
        }
        rg, rb = validate_project(good), validate_project(bad)
        assert rg["passed"] and not rb["passed"] and len(rb["overloads"]) > 0, (rg, rb)
        print(json.dumps({"status": "SELF_TEST_PASS", "sample_pass": rg, "sample_fail_count": len(rb["fails"])}, indent=2))
        return

    if not args.input:
        raise SystemExit("pass --input <project.json> or --self-test")
    res = validate_project(json.loads(Path(args.input).read_text(encoding="utf-8")))
    print(json.dumps(res, indent=2))
    if not res["passed"]:
        sys.exit(2)


if __name__ == "__main__":
    main()
