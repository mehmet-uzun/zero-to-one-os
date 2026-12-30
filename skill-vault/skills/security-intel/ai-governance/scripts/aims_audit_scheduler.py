#!/usr/bin/env python3
"""ISO/IEC 42001 clause 9.2 internal audit plan (12 months) with an independence check.

Standard library only.
  - Q1: context, leadership, policy, roles + follow-up of open prior findings
  - Q2: planning (6.x) and the operational risk and impact assessments (8.2-8.4)
  - Q3: support (7.x), operational control (8.1) and half of this year's Annex A controls
  - Q4: performance and improvement (9.x, 10.x) + management review inputs
Applicable Annex A controls rotate over a 3-year cycle (one third per year).

Independence rule: an auditor never audits a clause or control they own.
A quarter without an independent auditor is left UNASSIGNED (never filled with
the least-conflicted person); --strict then exits 1.

Input JSON:
{
  "organization": "Acme", "audit_year": 2027, "cycle_year": 2,          # 1 | 2 | 3
  "ai_systems_in_scope": ["recommender", "support assistant"],
  "applicable_annex_a_controls": ["A.2.2", "A.5.2", "A.6.2.4", "A.7.4", "A.8.4", "A.10.3"],
  "auditors": [{"id": "aud-1", "role": "quality engineer", "owns": ["8.1"]},
               {"id": "aud-2", "role": "external", "owns": []}],
  "prior_findings": [{"ref": "9.2", "severity": "major", "status": "open"}]
}

Usage:
    python3 aims_audit_scheduler.py                    # embedded sample
    python3 aims_audit_scheduler.py scope.json --strict --output json
"""

import argparse
import json
import sys
from typing import Any, Dict, List

Q1 = ["4.1", "4.2", "4.3", "4.4", "5.1", "5.2", "5.3"]
Q2 = ["6.1.1", "6.1.2", "6.1.3", "6.1.4", "6.2", "6.3", "8.2", "8.3", "8.4"]
Q3 = ["7.1", "7.2", "7.3", "7.4", "7.5", "8.1"]
Q4 = ["9.1", "9.2", "9.3", "10.1", "10.2"]


def pick_auditor(scope: List[str], auditors: List[Dict[str, Any]], used: Dict[str, int]) -> Dict[str, Any]:
    free = [a for a in auditors if not set(a.get("owns", [])) & set(scope)]
    if not free:
        conflicts = {a.get("id"): sorted(set(a.get("owns", [])) & set(scope)) for a in auditors}
        return {"id": None, "status": "UNASSIGNED", "reason": "no auditor is independent of this scope", "conflicts": conflicts}
    free.sort(key=lambda a: (used.get(a.get("id"), 0), a.get("id", "")))
    chosen = free[0]
    used[chosen.get("id")] = used.get(chosen.get("id"), 0) + 1
    return {"id": chosen.get("id"), "role": chosen.get("role"), "status": "independent"}


def year_controls(controls: List[str], cycle_year: int) -> List[str]:
    if not controls:
        return []
    n = len(controls)
    cuts = [0, -(-n // 3), -(-2 * n // 3), n]
    i = min(max(cycle_year, 1), 3) - 1
    return controls[cuts[i]:cuts[i + 1]]


def plan(p: Dict[str, Any]) -> Dict[str, Any]:
    year = p.get("audit_year")
    cy = int(p.get("cycle_year", 1))
    auditors = p.get("auditors", [])
    controls = p.get("applicable_annex_a_controls", [])
    this_year = year_controls(controls, cy)
    half = -(-len(this_year) // 2)
    open_prior = [f for f in p.get("prior_findings", []) if f.get("status") != "closed"]
    used: Dict[str, int] = {}
    layout = [
        ("Q1", Q1, [], f"Follow up {len(open_prior)} open prior finding(s): " + ", ".join(f.get("ref", "?") for f in open_prior) if open_prior else "No open prior findings."),
        ("Q2", Q2, this_year[:half], "Sample risk and impact assessments re-run after material model changes."),
        ("Q3", Q3, this_year[half:], "Walk through each AI system in scope: " + ", ".join(p.get("ai_systems_in_scope", []))),
        ("Q4", Q4, [], "Prepare clause 9.3 management review inputs."),
    ]
    quarters = []
    for label, clauses, ctrls, note in layout:
        quarters.append({"quarter": f"{label} {year}" if year else label, "clauses": clauses, "annex_a_controls": ctrls,
                         "auditor": pick_auditor(clauses + ctrls, auditors, used), "note": note})
    audited = set(c for q in quarters for c in q["annex_a_controls"])
    return {"organization": p.get("organization"), "audit_year": year, "cycle_year": cy,
            "quarters": quarters,
            "unassigned_quarters": [q["quarter"] for q in quarters if q["auditor"]["status"] == "UNASSIGNED"],
            "controls_this_year": sorted(audited),
            "controls_other_cycle_years": sorted(set(controls) - audited),
            "rule": "Every clause yearly; every applicable Annex A control at least once per 3-year cycle; nobody audits their own work."}


SAMPLE = {"organization": "Acme", "audit_year": 2027, "cycle_year": 1,
          "ai_systems_in_scope": ["recommender", "support assistant"],
          "applicable_annex_a_controls": ["A.2.2", "A.5.2", "A.6.2.4", "A.7.4", "A.8.4", "A.10.3"],
          "auditors": [{"id": "aud-1", "role": "quality engineer", "owns": ["8.1", "A.6.2.4"]},
                       {"id": "aud-2", "role": "security lead", "owns": ["A.10.3"]},
                       {"id": "aud-3", "role": "external auditor", "owns": []}],
          "prior_findings": [{"ref": "9.2", "severity": "major", "status": "open"}]}


def render_text(r: Dict[str, Any]) -> str:
    out = ["ISO/IEC 42001 INTERNAL AUDIT PLAN (clause 9.2)", f"{r['organization']}  year {r['audit_year']}  cycle year {r['cycle_year']}", ""]
    for q in r["quarters"]:
        a = q["auditor"]
        who = a["id"] if a["status"] == "independent" else "UNASSIGNED (" + a["reason"] + ")"
        out.append(f"{q['quarter']}: auditor {who}")
        out.append(f"   clauses: {', '.join(q['clauses'])}")
        if q["annex_a_controls"]:
            out.append(f"   Annex A: {', '.join(q['annex_a_controls'])}")
        out.append(f"   note: {q['note']}")
    out.append(f"Controls in other cycle years: {', '.join(r['controls_other_cycle_years']) or 'none'}")
    out.append(r["rule"])
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description="ISO/IEC 42001 internal audit plan with independence check.")
    ap.add_argument("path", nargs="?")
    ap.add_argument("--strict", action="store_true", help="exit 1 if any quarter has no independent auditor")
    ap.add_argument("--output", choices=("text", "json"), default="text")
    a = ap.parse_args()
    if a.path:
        try:
            with open(a.path, encoding="utf-8") as f:
                payload = json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            print(f"error: cannot read {a.path}: {e}", file=sys.stderr)
            return 2
    else:
        payload = SAMPLE
    r = plan(payload)
    print(json.dumps(r, indent=2) if a.output == "json" else render_text(r))
    return 1 if (a.strict and r["unassigned_quarters"]) else 0


if __name__ == "__main__":
    sys.exit(main())
