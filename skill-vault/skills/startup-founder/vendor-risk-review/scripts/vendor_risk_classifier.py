#!/usr/bin/env python3
"""vendor_risk_classifier.py - third-party risk class per vendor across five vectors.

Standard library only, no network. Vectors (each Low / Medium / High / Critical):

  data          worst declared data_access tag (PHI, cardholder: Critical; PII, source-code,
                financial or employee records: High; customer-emails: Medium; logs-only,
                no-customer-data: Low; undeclared: Medium)
  financial     annual_spend x tier multiplier (1.5 / 1.0 / 0.6): >= 500k Critical, >= 150k High,
                >= 50k Medium
  operational   tier-1 without a tested break-glass plan: Critical; tier-1: High; tier-2 without
                plan: High; tier-2: Medium; tier-3: Low. network_access=true raises it to at
                least High (access privilege overrides business tier)
  regulatory    sector profile rules (healthcare: PHI without HIPAA Critical; fintech: cardholder
                without PCI-DSS Critical; ...)
  ai            AI features embedded in the vendor's service: trains on your data with sensitive
                data Critical; trains on your data, or training unknown with sensitive data High;
                AI without model-change notice or with unknown training Medium; otherwise Low

Overall = worst vector; two or more High vectors make it Critical. The class sets the
security assessment depth and frequency; mitigations are listed per vendor.

Usage:
    python3 vendor_risk_classifier.py --input catalog.json --profile saas [--format md|json] [--output file]
    python3 vendor_risk_classifier.py --sample
Exit codes: 0 done, 2 input error.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

LEVELS = ["Low", "Medium", "High", "Critical"]
RANK = {lv: i for i, lv in enumerate(LEVELS)}
DATA_LEVEL = {"PHI": "Critical", "cardholder": "Critical", "PII": "High", "source-code": "High", "financial-records": "High",
              "employee-records": "High", "customer-emails": "Medium", "logs-only": "Low", "no-customer-data": "Low"}
SENSITIVE = {"PHI", "cardholder", "PII", "source-code", "financial-records", "employee-records"}
ASSESSMENT = {
    "Critical": {"frequency": "annual full assessment plus continuous monitoring",
                 "evidence": "SOC 2 Type II report (or ISO 27001 certificate with statement of applicability) issued within "
                             "12 months, penetration test summary, full questionnaire, security review call"},
    "High": {"frequency": "annual", "evidence": "SOC 2 Type II or equivalent certification plus questionnaire"},
    "Medium": {"frequency": "annual questionnaire", "evidence": "current certifications plus standard questionnaire"},
    "Low": {"frequency": "every two years", "evidence": "basic security questionnaire"},
}

SAMPLE_VENDORS: list[dict[str, Any]] = [
    {"name": "Acme Identity", "category": "identity", "annual_spend": 180000, "criticality": "tier-1",
     "data_access": ["PII", "employee-records"], "security_certs": ["SOC2-Type-II", "ISO27001", "GDPR-DPA"],
     "break_glass_plan": True, "subprocessors_disclosed": True, "sbom_provided": True, "incident_notice_hours": 24,
     "soc2_subservice_method": "carve-out", "cuecs_reviewed": True, "ai": {"embedded": False}},
    {"name": "Acme Warehouse", "category": "data-warehouse", "annual_spend": 420000, "criticality": "tier-1",
     "data_access": ["PII", "PHI", "financial-records"], "security_certs": ["SOC2-Type-II", "ISO27001", "HIPAA", "GDPR-DPA"],
     "break_glass_plan": False, "subprocessors_disclosed": True, "sbom_provided": False, "incident_notice_hours": 72,
     "soc2_subservice_method": "carve-out", "cuecs_reviewed": False,
     "ai": {"embedded": True, "trains_on_customer_data": None, "model_change_notice": False}},
    {"name": "Legacy CRM", "category": "crm", "annual_spend": 95000, "criticality": "tier-2",
     "data_access": ["PII", "customer-emails"], "security_certs": ["SOC2"], "break_glass_plan": False,
     "ai": {"embedded": True, "trains_on_customer_data": True, "model_change_notice": False}},
    {"name": "Charting Tool", "category": "analytics", "annual_spend": 8000, "criticality": "tier-3",
     "data_access": ["logs-only"], "security_certs": ["SOC2", "GDPR-DPA"], "break_glass_plan": True},
    {"name": "Facilities Contractor", "category": "facilities", "annual_spend": 12000, "criticality": "tier-3",
     "data_access": ["no-customer-data"], "security_certs": [], "network_access": True},
]


def worst(levels: list[str]) -> str:
    return max(levels, key=lambda lv: RANK[lv])


def v_data(v: dict[str, Any]) -> str:
    tags = v.get("data_access") or []
    return worst([DATA_LEVEL.get(t, "Medium") for t in tags]) if tags else "Medium"


def v_financial(v: dict[str, Any]) -> str:
    mult = {"tier-1": 1.5, "tier-2": 1.0, "tier-3": 0.6}.get(str(v.get("criticality", "tier-3")), 0.6)
    w = float(v.get("annual_spend", 0) or 0) * mult
    return "Critical" if w >= 500_000 else "High" if w >= 150_000 else "Medium" if w >= 50_000 else "Low"


def v_operational(v: dict[str, Any]) -> str:
    tier, plan = str(v.get("criticality", "tier-3")), bool(v.get("break_glass_plan", False))
    level = ("Critical" if not plan else "High") if tier == "tier-1" else ("High" if not plan else "Medium") \
        if tier == "tier-2" else "Low"
    if v.get("network_access") and RANK[level] < RANK["High"]:
        level = "High"
    return level


def v_regulatory(v: dict[str, Any], profile: str) -> str:
    certs, tags = set(v.get("security_certs") or []), set(v.get("data_access") or [])
    soc2 = bool(certs & {"SOC2", "SOC2-Type-II"})
    if profile == "healthcare":
        if "PHI" in tags:
            return "High" if "HIPAA" in certs else "Critical"
        return "High" if "PII" in tags and "SOC2-Type-II" not in certs else "Medium"
    if profile == "fintech":
        if "cardholder" in tags:
            return "High" if "PCI-DSS" in certs else "Critical"
        return "High" if not certs & {"SOC2-Type-II", "ISO27001"} else "Medium"
    if profile == "enterprise":
        if "PII" in tags and "SOC2-Type-II" not in certs:
            return "High"
        return "Medium" if not soc2 else "Low"
    if "PII" in tags:
        return "Medium" if soc2 else "High"
    return "Low"


def v_ai(v: dict[str, Any]) -> str:
    ai = v.get("ai") or {}
    if not ai.get("embedded"):
        return "Low"
    sensitive = bool(set(v.get("data_access") or []) & SENSITIVE)
    trains = ai.get("trains_on_customer_data")
    if trains is True:
        return "Critical" if sensitive else "High"
    if trains is None:
        return "High" if sensitive else "Medium"
    return "Medium" if not ai.get("model_change_notice") else "Low"


def overall(vectors: dict[str, str]) -> str:
    w = worst(list(vectors.values()))
    if w == "High" and sum(1 for lv in vectors.values() if lv == "High") >= 2:
        return "Critical"
    return w


def mitigations(v: dict[str, Any], vec: dict[str, str], profile: str) -> list[str]:
    certs, tags = set(v.get("security_certs") or []), set(v.get("data_access") or [])
    tier = str(v.get("criticality", "tier-3"))
    m: list[str] = []
    if RANK[vec["data"]] >= RANK["High"]:
        m.append("Confirm a current DPA; require encryption in transit and at rest and least-privilege access to your data.")
    if RANK[vec["financial"]] >= RANK["High"]:
        m.append("Check liability cap parity (at least 12 months of fees) and that an insurance certificate is on file.")
    if vec["operational"] == "Critical":
        m.append("Write and test a 72-hour break-glass plan; pre-qualify a backup vendor.")
    if v.get("network_access"):
        m.append("Network access overrides the business tier: segment the vendor's access, enforce MFA, log and review sessions.")
    if vec["regulatory"] == "Critical":
        if profile == "healthcare" and "HIPAA" not in certs:
            m.append("Block PHI until a business associate agreement is signed and HIPAA controls are verified.")
        if profile == "fintech" and "cardholder" in tags and "PCI-DSS" not in certs:
            m.append("Block cardholder data until a current PCI DSS attestation of compliance is on file.")
    if RANK[vec["regulatory"]] >= RANK["High"]:
        m.append("Obtain the latest SOC 2 Type II report and read the exceptions section and the bridge letter.")
    if v.get("soc2_subservice_method") == "carve-out" and not v.get("cuecs_reviewed"):
        m.append("Vendor's SOC 2 carves out its sub-service organisations: get their reports and implement the complementary "
                 "user entity controls (CUECs) the report lists.")
    if tier in ("tier-1", "tier-2"):
        if not v.get("subprocessors_disclosed"):
            m.append("Ask for the sub-processor and key subcontractor list (fourth parties) with data access.")
        if not v.get("sbom_provided"):
            m.append("Require an SBOM or equivalent component list so new component vulnerabilities can be checked fast.")
        hours = v.get("incident_notice_hours")
        if hours is None or float(hours) > 72:
            m.append("Contract: incident notification within 24-72 hours of awareness, not after investigation completes.")
    if RANK[vec["ai"]] >= RANK["Medium"]:
        m.append("AI in the service: contract that your data, inputs and outputs are not used for training, AI sub-processors are "
                 "listed, model changes are notified, and opt-out exists; add the feature to your AI system inventory.")
    if not m:
        m.append("No specific mitigation; routine review at the assessment frequency.")
    return m


def classify(v: dict[str, Any], profile: str) -> dict[str, Any]:
    vec = {"data": v_data(v), "financial": v_financial(v), "operational": v_operational(v),
           "regulatory": v_regulatory(v, profile), "ai": v_ai(v)}
    ov = overall(vec)
    return {"name": str(v.get("name", "Unknown")), "category": str(v.get("category", "uncategorized")),
            "tier": str(v.get("criticality", "tier-3")), "vectors": vec, "overall": ov,
            "assessment": ASSESSMENT[ov], "mitigations": mitigations(v, vec, profile)}


def render_markdown(results: list[dict[str, Any]], profile: str) -> str:
    ranked = sorted(results, key=lambda r: RANK[r["overall"]], reverse=True)
    counts = {lv: sum(1 for r in ranked if r["overall"] == lv) for lv in reversed(LEVELS)}
    out = [f"# Third-party risk matrix ({profile} profile)", "",
           ", ".join(f"{k} {v}" for k, v in counts.items()), "",
           "| Vendor | Tier | Data | Financial | Operational | Regulatory | AI | Overall | Assessment |",
           "|---|---|---|---|---|---|---|---|---|"]
    for r in ranked:
        x = r["vectors"]
        out.append(f"| {r['name']} | {r['tier']} | {x['data']} | {x['financial']} | {x['operational']} | {x['regulatory']} | "
                   f"{x['ai']} | **{r['overall']}** | {r['assessment']['frequency']} |")
    out += ["", "## Mitigations", ""]
    for r in ranked:
        out.append(f"### {r['name']} ({r['overall']})")
        out.append(f"- Evidence to collect: {r['assessment']['evidence']}.")
        out += [f"- {m}" for m in r["mitigations"]]
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Classify third-party risk across five vectors.",
                                     formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--sample", action="store_true")
    parser.add_argument("--profile", choices=("saas", "fintech", "healthcare", "enterprise"), default="saas")
    parser.add_argument("--format", choices=("md", "json"), default="md")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.sample:
            catalog = SAMPLE_VENDORS
        elif args.input:
            catalog = json.loads(args.input.read_text(encoding="utf-8"))
            if not isinstance(catalog, list) or not all(isinstance(v, dict) for v in catalog):
                raise ValueError("catalog must be a JSON list of vendor objects")
        else:
            parser.print_usage(sys.stderr)
            print("error: give --input or --sample", file=sys.stderr)
            return 2
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    results = [classify(v, args.profile) for v in catalog]
    text = json.dumps({"profile": args.profile, "vendors": results}, indent=2, ensure_ascii=False) \
        if args.format == "json" else render_markdown(results, args.profile)
    if args.output:
        args.output.write_text(text, encoding="utf-8")
        print(f"wrote {args.output}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
