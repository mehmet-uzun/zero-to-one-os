#!/usr/bin/env python3
"""ISO/IEC 42001:2023 AI management system (AIMS) gap analysis, clauses 4-10.

Standard library only. Scores each requirement as documented / partial /
missing / not_assessed from an evidence inventory and returns a prioritized
remediation list. The weighted coverage is a planning heuristic, not a
conformity verdict: certification decisions belong to the certification body.

Clause titles follow the standard's structure; check the wording against
your licensed copy before quoting it in audit evidence.

Input JSON:
{
  "organization": "Acme",
  "scope": "Recommendation engine and internal LLM tools, incl. AI features in supplier services",
  "evidence": {"4.3": "documented", "5.2": "partial", "6.1.3": "missing", ...}
}
Status values: documented | partial | missing | not_assessed (absent keys are not_assessed).

Usage:
    python3 aims_gap_analyzer.py                    # embedded sample
    python3 aims_gap_analyzer.py evidence.json --output json
"""

import argparse
import json
import sys
from typing import Any, Dict, List

# clause -> (title, weight class, what the evidence must show)
CLAUSES: Dict[str, tuple] = {
    "4.1": ("Understanding the organization and its context, incl. its AI roles", "minor", "context analysis naming the organization's roles (provider, developer, user, ...) and external issues such as applicable AI law"),
    "4.2": ("Needs and expectations of interested parties", "minor", "interested-party list incl. people affected by AI outputs who never use the system"),
    "4.3": ("AIMS scope", "critical", "scope naming every AI system, incl. embedded models and AI features in supplier services, with justified exclusions"),
    "4.4": ("AI management system and its processes", "major", "process map showing how AIMS processes connect to existing ISMS/QMS processes"),
    "5.1": ("Leadership and commitment", "major", "evidence of top management direction, resources and review"),
    "5.2": ("AI policy", "critical", "approved AI policy that fits the organization's purpose, frames AI objectives, commits to applicable requirements and to continual improvement"),
    "5.3": ("Roles, responsibilities and authorities", "critical", "named AIMS owner and RACI for AI roles"),
    "6.1.1": ("Actions to address risks and opportunities (general)", "major", "AI risk criteria distinguishing acceptable and non-acceptable risk"),
    "6.1.2": ("AI risk assessment", "critical", "repeatable method; risk register covering data, model, deployment and retirement"),
    "6.1.3": ("AI risk treatment and Statement of Applicability", "critical", "treatment plan linking each risk to controls; Statement of Applicability with justified inclusion and exclusion of Annex A controls"),
    "6.1.4": ("AI system impact assessment", "major", "process to assess consequences for individuals, groups and society"),
    "6.2": ("AI objectives and planning to achieve them", "minor", "measurable objectives with owners and dates"),
    "6.3": ("Planning of changes", "minor", "changes to the AIMS carried out in a planned manner"),
    "7.1": ("Resources", "minor", "budget, tooling and compute recorded as AIMS resources"),
    "7.2": ("Competence", "major", "competence requirements per AI role and training records"),
    "7.3": ("Awareness", "minor", "awareness of the AI policy across all staff with AI access"),
    "7.4": ("Communication", "minor", "internal and external communication rules incl. AI incidents"),
    "7.5": ("Documented information", "major", "model cards, impact assessments and records under document control"),
    "8.1": ("Operational planning and control", "major", "operational criteria for each lifecycle phase and phase transitions"),
    "8.2": ("AI risk assessment (operation)", "critical", "risk assessments run at planned intervals and after significant change"),
    "8.3": ("AI risk treatment (operation)", "critical", "treatment plan implemented and its effectiveness checked"),
    "8.4": ("AI system impact assessment (operation)", "major", "impact assessments run at planned intervals and after significant change"),
    "9.1": ("Monitoring, measurement, analysis and evaluation", "major", "metrics with thresholds and escalation (performance, drift, fairness)"),
    "9.2": ("Internal audit", "critical", "audit programme with independent auditors and tracked findings"),
    "9.3": ("Management review", "critical", "reviews with AI-specific inputs: risk register changes, incidents, drift, objectives"),
    "10.1": ("Continual improvement", "minor", "improvement actions with measured results"),
    "10.2": ("Nonconformity and corrective action", "major", "one corrective-action loop shared with existing management systems, with AI root-cause categories"),
}

WEIGHT = {"critical": 4, "major": 2, "minor": 1}
SCORE = {"documented": 1.0, "partial": 0.5, "missing": 0.0, "not_assessed": 0.0}
RANK = {"critical": 0, "major": 1, "minor": 2}
STATUS_ORDER = {"missing": 0, "not_assessed": 1, "partial": 2, "documented": 3}

LEGACY_KEYS = {"8.2_impact_assessment_process": "8.4", "8.3_ai_system_lifecycle": "8.1", "8.4_third_party_relationships": "8.1"}


def normalize(evidence: Dict[str, str]) -> Dict[str, str]:
    out = {}
    for k, v in evidence.items():
        key = LEGACY_KEYS.get(k, k.split("_", 1)[0])
        out[key] = str(v).lower()
    return out


def action(clause: str, status: str) -> str:
    title, _, need = CLAUSES[clause]
    if status == "documented":
        return "Keep; re-verify at the next internal audit."
    if status == "partial":
        return f"Complete '{title}': show {need}; confirm approval, version control and records."
    if status == "not_assessed":
        return f"Collect evidence for '{title}' before scoring."
    return f"Create '{title}': {need}. Assign an owner and a date before the stage 1 audit."


def analyze(payload: Dict[str, Any]) -> Dict[str, Any]:
    ev = normalize(payload.get("evidence", {}))
    unknown = sorted(k for k in ev if k not in CLAUSES)
    findings: List[Dict[str, Any]] = []
    total = got = 0.0
    for clause, (title, sev, _) in CLAUSES.items():
        status = ev.get(clause, "not_assessed")
        if status not in SCORE:
            status = "not_assessed"
        total += WEIGHT[sev]
        got += WEIGHT[sev] * SCORE[status]
        findings.append({"clause": clause, "title": title, "status": status,
                         "weight_class": sev, "action": action(clause, status)})
    findings.sort(key=lambda f: (STATUS_ORDER[f["status"]], RANK[f["weight_class"]], f["clause"]))
    open_ = [f for f in findings if f["status"] != "documented"]
    crit = [f for f in open_ if f["weight_class"] == "critical"]
    major = [f for f in open_ if f["weight_class"] == "major"]
    indicative = "ready_for_stage_1" if not crit and len(major) <= 1 else ("close_majors" if not crit else "close_criticals_first")
    return {
        "organization": payload.get("organization"),
        "scope": payload.get("scope"),
        "weighted_evidence_coverage_pct": round(got / total * 100, 1) if total else 0.0,
        "indicative_readiness": indicative,
        "critical_open": len(crit), "major_open": len(major), "open_total": len(open_),
        "not_assessed": [f["clause"] for f in findings if f["status"] == "not_assessed"],
        "unknown_evidence_keys": unknown,
        "findings": findings,
        "note": "Heuristic for planning; not a conformity verdict. Annex A controls are checked through the risk register and Statement of Applicability.",
    }


SAMPLE = {"organization": "Acme", "scope": "Recommendation engine and internal LLM tools",
          "evidence": {"4.1": "documented", "4.2": "documented", "4.3": "partial", "5.2": "partial",
                       "5.3": "missing", "6.1.2": "documented", "6.1.3": "partial", "6.1.4": "missing",
                       "7.2": "missing", "7.5": "documented", "8.2": "documented", "8.3": "partial",
                       "9.2": "missing", "9.3": "documented", "10.2": "documented"}}


def render_text(r: Dict[str, Any], source: str) -> str:
    out = ["ISO/IEC 42001 AIMS GAP ANALYSIS", f"Source: {source}", f"Scope: {r['scope']}",
           f"Weighted evidence coverage: {r['weighted_evidence_coverage_pct']}% (heuristic)",
           f"Indicative readiness: {r['indicative_readiness']}  critical open: {r['critical_open']}  major open: {r['major_open']}", ""]
    mark = {"missing": "[X]", "not_assessed": "[?]", "partial": "[~]", "documented": "[ok]"}
    for f in r["findings"]:
        out.append(f"{mark[f['status']]:5} {f['clause']:6} {f['title']} [{f['weight_class']}]")
        if f["status"] != "documented":
            out.append(f"      -> {f['action']}")
    if r["unknown_evidence_keys"]:
        out.append(f"Unknown evidence keys ignored: {', '.join(r['unknown_evidence_keys'])}")
    out.append(r["note"])
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description="ISO/IEC 42001 AIMS gap analysis (clauses 4-10).")
    ap.add_argument("path", nargs="?")
    ap.add_argument("--output", choices=("text", "json"), default="text")
    a = ap.parse_args()
    if a.path:
        try:
            with open(a.path, encoding="utf-8") as f:
                payload = json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            print(f"error: cannot read {a.path}: {e}", file=sys.stderr)
            return 1
        source = a.path
    else:
        payload, source = SAMPLE, "<embedded sample>"
    r = analyze(payload)
    print(json.dumps(r, indent=2) if a.output == "json" else render_text(r, source))
    return 0


if __name__ == "__main__":
    sys.exit(main())
