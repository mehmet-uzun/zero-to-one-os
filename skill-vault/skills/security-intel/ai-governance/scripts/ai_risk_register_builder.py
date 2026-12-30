#!/usr/bin/env python3
"""AI risk register with ISO/IEC 42001 Annex A control mapping (ISO/IEC 23894 style).

Standard library only. For each identified risk:
  - severity from a 5x5 likelihood x impact matrix (1-4 low, 5-9 medium,
    10-16 high, 17-25 critical)
  - control IDs validated against the Annex A catalogue below
  - treatment option (modify / share / retain / avoid_or_escalate)
  - residual verdict (heuristic count of applied controls per severity)

Gate: a high or critical risk without at least one valid Annex A control is
BLOCKED and the register does not pass (exit code 1). A retained critical risk
needs a named management sign-off.

Annex A control titles are paraphrased; check them against your licensed copy
of ISO/IEC 42001:2023 before quoting them in audit evidence.

Input JSON:
{
  "organization": "Acme",
  "ai_system": "Recommendation engine v3",
  "risks": [
    {"id": "R-001", "source": "training_data", "event": "...", "consequence": "...",
     "likelihood": 3, "impact": 4, "owner": "data lead",
     "controls_applied": ["A.7.4", "A.5.4"],
     "risk_acceptance": {"by": "CTO", "date": "2026-09-30"}}
  ]
}

Usage:
    python3 ai_risk_register_builder.py                 # embedded sample (fails the gate on purpose)
    python3 ai_risk_register_builder.py risks.json --output json
"""

import argparse
import json
import sys
from typing import Any, Dict, List

ANNEX_A = {
    "A.2.2": "AI policy", "A.2.3": "Alignment with other organizational policies", "A.2.4": "Review of the AI policy",
    "A.3.2": "AI roles and responsibilities", "A.3.3": "Reporting of concerns",
    "A.4.2": "Resource documentation", "A.4.3": "Data resources", "A.4.4": "Tooling resources",
    "A.4.5": "System and computing resources", "A.4.6": "Human resources",
    "A.5.2": "AI system impact assessment process", "A.5.3": "Documentation of AI system impact assessments",
    "A.5.4": "Assessing AI system impact on individuals or groups", "A.5.5": "Assessing societal impacts of AI systems",
    "A.6.1.2": "Objectives for responsible development", "A.6.1.3": "Processes for responsible design and development",
    "A.6.2.2": "AI system requirements and specification", "A.6.2.3": "Documentation of design and development",
    "A.6.2.4": "AI system verification and validation", "A.6.2.5": "AI system deployment",
    "A.6.2.6": "AI system operation and monitoring", "A.6.2.7": "AI system technical documentation",
    "A.6.2.8": "AI system recording of event logs",
    "A.7.2": "Data for development and enhancement", "A.7.3": "Acquisition of data", "A.7.4": "Quality of data",
    "A.7.5": "Data provenance", "A.7.6": "Data preparation",
    "A.8.2": "System documentation and information for users", "A.8.3": "External reporting",
    "A.8.4": "Communication of incidents", "A.8.5": "Information for interested parties",
    "A.9.2": "Processes for responsible use", "A.9.3": "Objectives for responsible use", "A.9.4": "Intended use",
    "A.10.2": "Allocating responsibilities", "A.10.3": "Suppliers", "A.10.4": "Customers",
}
assert len(ANNEX_A) == 38


def severity(likelihood: int, impact: int) -> str:
    s = max(1, min(5, likelihood)) * max(1, min(5, impact))
    return "low" if s <= 4 else "medium" if s <= 9 else "high" if s <= 16 else "critical"


def treatment(sev: str, n: int) -> str:
    if sev == "critical" and n == 0:
        return "avoid_or_escalate"
    if sev in ("high", "critical"):
        return "modify"
    if sev == "medium":
        return "modify" if n < 2 else "retain"
    return "retain"


def residual(sev: str, n: int) -> str:
    need = {"low": 0, "medium": 1, "high": 2, "critical": 3}[sev]
    if n < need:
        return "additional_treatment_required"
    return "acceptable_with_management_signoff" if sev == "critical" else "acceptable"


def annotate(r: Dict[str, Any]) -> Dict[str, Any]:
    li, im = int(r.get("likelihood", 0) or 0), int(r.get("impact", 0) or 0)
    raw = [str(c).strip().upper() for c in r.get("controls_applied", []) or []]
    valid = [c for c in raw if c in ANNEX_A]
    unknown = [c for c in raw if c not in ANNEX_A]
    sev = severity(li, im)
    issues = []
    if not (1 <= li <= 5 and 1 <= im <= 5):
        issues.append("likelihood and impact must be 1-5")
    if sev in ("high", "critical") and not valid:
        issues.append("BLOCKED: high or critical risk without a valid Annex A control")
    if unknown:
        issues.append(f"unknown control IDs: {', '.join(unknown)}")
    if not r.get("owner"):
        issues.append("no risk owner")
    verdict = residual(sev, len(valid))
    acc = r.get("risk_acceptance") or {}
    if verdict == "acceptable_with_management_signoff" and not (acc.get("by") and acc.get("date")):
        issues.append("critical risk retained without a named management sign-off")
    return {"id": r.get("id"), "source": r.get("source"), "event": r.get("event"),
            "consequence": r.get("consequence"), "owner": r.get("owner"), "likelihood": li, "impact": im,
            "score": li * im, "severity": sev,
            "controls": [{"id": c, "title": ANNEX_A[c]} for c in valid],
            "treatment_option": treatment(sev, len(valid)), "residual_verdict": verdict, "issues": issues}


def analyze(payload: Dict[str, Any]) -> Dict[str, Any]:
    rank = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    risks = sorted((annotate(r) for r in payload.get("risks", [])), key=lambda x: (rank[x["severity"]], -x["score"]))
    blocked = [r["id"] for r in risks if any(i.startswith("BLOCKED") for i in r["issues"])]
    counts = {k: sum(1 for r in risks if r["severity"] == k) for k in rank}
    return {"organization": payload.get("organization"), "ai_system": payload.get("ai_system"),
            "total_risks": len(risks), "by_severity": counts, "blocked": blocked,
            "needs_more_treatment": [r["id"] for r in risks if r["residual_verdict"] == "additional_treatment_required"],
            "passes_gate": not blocked, "risks": risks}


SAMPLE = {"organization": "Acme", "ai_system": "Recommendation engine v3", "risks": [
    {"id": "R-001", "source": "training_data", "event": "Training data under-represents a user group",
     "consequence": "Unequal recommendation quality", "likelihood": 3, "impact": 4, "owner": "data lead",
     "controls_applied": ["A.7.4", "A.5.4"]},
    {"id": "R-002", "source": "model", "event": "Concept drift after deployment", "consequence": "Accuracy loss",
     "likelihood": 4, "impact": 3, "owner": "ml lead", "controls_applied": ["A.6.2.6", "A.6.2.4"]},
    {"id": "R-003", "source": "oversight", "event": "High-impact use launched without impact assessment",
     "consequence": "Untracked harm", "likelihood": 3, "impact": 5, "owner": "product lead", "controls_applied": []},
]}


def render_text(r: Dict[str, Any], source: str) -> str:
    out = ["AI RISK REGISTER (ISO/IEC 42001 Annex A)", f"Source: {source}", f"System: {r['ai_system']}",
           f"Risks: {r['total_risks']} by severity {r['by_severity']}", f"Gate: {'PASS' if r['passes_gate'] else 'FAIL'}", ""]
    for x in r["risks"]:
        out.append(f"[{x['id']}] {x['event']}  L{x['likelihood']} x I{x['impact']} = {x['score']} -> {x['severity'].upper()}")
        out.append(f"    controls: {', '.join(c['id'] for c in x['controls']) or 'NONE'}; treatment: {x['treatment_option']}; residual: {x['residual_verdict']}")
        for i in x["issues"]:
            out.append(f"    ! {i}")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description="AI risk register with Annex A control gate.")
    ap.add_argument("path", nargs="?")
    ap.add_argument("--output", choices=("text", "json"), default="text")
    a = ap.parse_args()
    if a.path:
        try:
            with open(a.path, encoding="utf-8") as f:
                payload = json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            print(f"error: cannot read {a.path}: {e}", file=sys.stderr)
            return 2
        source = a.path
    else:
        payload, source = SAMPLE, "<embedded sample>"
    r = analyze(payload)
    print(json.dumps(r, indent=2) if a.output == "json" else render_text(r, source))
    return 0 if r["passes_gate"] else 1


if __name__ == "__main__":
    sys.exit(main())
