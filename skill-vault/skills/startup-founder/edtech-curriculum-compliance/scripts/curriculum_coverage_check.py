#!/usr/bin/env python3
"""Deterministic EdTech curriculum coverage, cognitive-load, and child-privacy compliance validator."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def validate_spec(spec: dict) -> dict:
    fails = []
    warnings = []
    age_min = int(spec.get("age_min", 6))
    session_min = float(spec.get("session_minutes", 10))
    privacy = spec.get("privacy") or {}
    if privacy.get("behavioral_ads", False):
        fails.append("child_privacy: behavioral_ads must be false")
    if privacy.get("collects_child_pii_without_consent", False):
        fails.append("child_privacy: cannot collect child PII without verifiable parental/school consent")
    if not privacy.get("parental_gate_on_purchases", False):
        fails.append("child_privacy: parental_gate_on_purchases must be true")
    if privacy.get("dark_pattern_streak_penalty", False):
        warnings.append("pedagogy: replace punitive streak loss with mastery encouragement")
    if age_min <= 7 and session_min > 12:
        warnings.append(f"cognitive_load: session_minutes ({session_min}) exceeds 12 min guideline for age {age_min}")

    standards = set(spec.get("target_standards") or [])
    modules = spec.get("modules") or []
    covered = set()
    for mod in modules:
        m_stds = mod.get("standards") or []
        if not m_stds:
            fails.append(f"module '{mod.get('id', '?')}' has no mapped curriculum standards")
        covered.update(m_stds)
    uncovered = sorted(standards - covered)
    coverage_pct = round(100.0 * len(standards & covered) / len(standards), 1) if standards else 100.0
    if uncovered:
        warnings.append(f"uncovered_standards: {uncovered}")

    return {
        "passed": len(fails) == 0,
        "coverage_pct": coverage_pct,
        "modules_checked": len(modules),
        "uncovered_standards": uncovered,
        "fails": fails,
        "warnings": warnings,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Validate EdTech curriculum alignment and COPPA/GDPR-K gates")
    ap.add_argument("--input", help="Path to EdTech spec JSON file")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        good = {
            "age_min": 6,
            "session_minutes": 10,
            "target_standards": ["CCSS.MATH.1.OA.1", "CCSS.MATH.1.OA.6", "SDG.3.GOOD_HEALTH"],
            "modules": [
                {"id": "lvl-1", "standards": ["CCSS.MATH.1.OA.1", "SDG.3.GOOD_HEALTH"]},
                {"id": "lvl-2", "standards": ["CCSS.MATH.1.OA.6"]},
            ],
            "privacy": {"behavioral_ads": False, "collects_child_pii_without_consent": False, "parental_gate_on_purchases": True},
        }
        bad = {**good, "privacy": {"behavioral_ads": True, "parental_gate_on_purchases": False}}
        r_good = validate_spec(good)
        r_bad = validate_spec(bad)
        assert r_good["passed"] and r_good["coverage_pct"] == 100.0 and not r_bad["passed"], (r_good, r_bad)
        print(json.dumps({"status": "SELF_TEST_PASS", "sample_pass": r_good, "sample_fail_count": len(r_bad["fails"])}, indent=2))
        return

    if not args.input:
        raise SystemExit("pass --input <spec.json> or --self-test")
    res = validate_spec(json.loads(Path(args.input).read_text(encoding="utf-8")))
    print(json.dumps(res, indent=2))
    if not res["passed"]:
        sys.exit(2)


if __name__ == "__main__":
    main()
