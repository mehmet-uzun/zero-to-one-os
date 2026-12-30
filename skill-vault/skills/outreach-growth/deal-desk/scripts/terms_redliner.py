#!/usr/bin/env python3
"""terms_redliner.py - Flag commercial-contract landmines in a deal's structured terms.

Stdlib only. Input is a structured terms JSON (from the deal intake), NOT contract
prose; full-text contract review belongs to a lawyer or the contract-review skill.

Detects 10 seller-side landmines and returns a ranked list (CRITICAL, HIGH, MEDIUM, LOW)
with the standard counter-position and the approver who must sign each finding.
It never says the terms are fine: zero findings still route to legal sign-off.

Rules and the fields they read:
  UNCAPPED_INDEMNITY        CRITICAL  indemnity_cap is null or absent
  MISSING_DPA_EU_DATA       CRITICAL  eu_data_involved true and dpa_present false
  PERPETUAL_LICENSE_BACK    CRITICAL  ip_assignment == "perpetual_license_back"
  EXCLUSIVITY_UNCOMPENSATED CRITICAL  exclusivity_clause_present and not exclusivity_compensated
  MFN_PRICING               HIGH      mfn_clause_present
  AUTORENEW_LONG_NOTICE     HIGH      auto_renew and auto_renew_notice_days > 30
  AMBIGUOUS_IP              HIGH      ip_assignment == "ambiguous"
  LONG_PAYMENT_TERMS        HIGH      payment_terms_days > 45
  LOW_LIABILITY_CAP         MEDIUM    liability_cap present and < 1.0 (x annual fees)
  BROAD_NON_SOLICIT         MEDIUM    non_solicit_years >= 2

Usage:
    python3 terms_redliner.py --sample
    python3 terms_redliner.py --input deal_terms.json --policy policy.json
    python3 terms_redliner.py --input deal_terms.json --output json
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


SAMPLE_TERMS = {
    "deal_id": "ACME-2026-Q2-117",
    "payment_terms_days": 75,
    "auto_renew": True,
    "auto_renew_notice_days": 90,
    "indemnity_cap": None,
    "liability_cap": 1.0,
    "dpa_present": False,
    "eu_data_involved": True,
    "ip_assignment": "ambiguous",
    "mfn_clause_present": True,
    "exclusivity_clause_present": False,
    "exclusivity_compensated": False,
    "non_solicit_years": 3,
}

SEVERITY_RANK = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}


@dataclass
class Redline:
    rule_id: str
    severity: str
    title: str
    why_it_matters: str
    standard_counter: str
    approver: str
    named_approver: str


def load_policy(path: str | None) -> dict[str, Any]:
    if not path:
        return {}
    return json.loads(Path(path).read_text(encoding="utf-8"))


def name_role(role: str, approvers: dict[str, str]) -> str:
    parts = [p.strip() for p in role.split("+")]
    return " + ".join(f"{p} ({approvers[p]})" if approvers.get(p) else f"{p} (UNNAMED)" for p in parts)


def rules() -> list[dict]:
    return [
        {"id": "UNCAPPED_INDEMNITY", "severity": "CRITICAL", "title": "Uncapped indemnity exposure",
         "predicate": lambda t: t.get("indemnity_cap") is None,
         "why": "A single indemnity claim can exceed the deal's value, or the company's revenue.",
         "counter": "Cap indemnity (for example 12x monthly fees, mutual); carve out only IP "
                    "infringement and gross negligence or willful misconduct, under a super-cap.",
         "approver": "General Counsel + CFO"},
        {"id": "MISSING_DPA_EU_DATA", "severity": "CRITICAL", "title": "EU personal data but no DPA",
         "predicate": lambda t: bool(t.get("eu_data_involved")) and not t.get("dpa_present"),
         "why": "GDPR Art. 28 requires a data processing agreement when a processor handles EU "
                "personal data; missing it is regulatory exposure and an audit failure.",
         "counter": "Attach the standard DPA (with standard contractual clauses where needed) and "
                    "the sub-processor list; block signature until the DPA is countersigned.",
         "approver": "General Counsel + DPO"},
        {"id": "PERPETUAL_LICENSE_BACK", "severity": "CRITICAL",
         "title": "Perpetual license-back of vendor IP",
         "predicate": lambda t: t.get("ip_assignment") == "perpetual_license_back",
         "why": "The customer keeps using your IP after it stops paying; the moat is gone.",
         "counter": "License co-terminous with the subscription, internal use only, "
                    "non-transferable, non-sublicensable, ends on termination.",
         "approver": "General Counsel + CEO"},
        {"id": "EXCLUSIVITY_UNCOMPENSATED", "severity": "CRITICAL",
         "title": "Exclusivity without compensation",
         "predicate": lambda t: bool(t.get("exclusivity_clause_present")) and not t.get("exclusivity_compensated"),
         "why": "Free exclusivity removes addressable market for no economic return.",
         "counter": "Strike it, or tie it to a minimum guaranteed spend paid in advance with an "
                    "exit if the minimum is missed two quarters in a row.",
         "approver": "CRO + General Counsel"},
        {"id": "MFN_PRICING", "severity": "HIGH", "title": "Most-favored-nation pricing clause",
         "predicate": lambda t: bool(t.get("mfn_clause_present")),
         "why": "Any lower price elsewhere triggers refunds or matching; it freezes segment, "
                "bundle and competitive pricing across the base.",
         "counter": "Strike it. If unavoidable: same SKU, volume tier, term, geography and "
                    "segment, limited to 12 months.",
         "approver": "VP Sales + CFO"},
        {"id": "AUTORENEW_LONG_NOTICE", "severity": "HIGH",
         "title": "Auto-renew with notice window over 30 days",
         "predicate": lambda t: bool(t.get("auto_renew")) and int(t.get("auto_renew_notice_days") or 0) > 30,
         "why": "Long notice windows are missed and create disputes and asymmetric exits.",
         "counter": "Non-renewal notice of 30 days, or affirmative re-signature each term.",
         "approver": "Deal Desk Analyst + General Counsel"},
        {"id": "AMBIGUOUS_IP", "severity": "HIGH", "title": "IP ownership ambiguous",
         "predicate": lambda t: t.get("ip_assignment") == "ambiguous",
         "why": "Unclear IP surfaces in diligence and can stall a financing or acquisition.",
         "counter": "Vendor keeps pre-existing IP and improvements; customer owns its data and "
                    "outputs derived solely from it.",
         "approver": "General Counsel"},
        {"id": "LONG_PAYMENT_TERMS", "severity": "HIGH", "title": "Payment terms longer than NET-45",
         "predicate": lambda t: int(t.get("payment_terms_days") or 0) > 45,
         "why": "NET-60 to NET-90 is interest-free financing for the buyer and inflates DSO.",
         "counter": "NET-30; offer a small prepay discount for NET-15; late interest on overdue "
                    "invoices up to the legal maximum.",
         "approver": "CFO + Deal Desk Analyst"},
        {"id": "LOW_LIABILITY_CAP", "severity": "MEDIUM", "title": "Liability cap below 1x annual fees",
         "predicate": lambda t: t.get("liability_cap") is not None and float(t["liability_cap"]) < 1.0,
         "why": "A buyer pushing below 1x often expects outsized claims; accept only if mutual.",
         "counter": "Mutual cap at 1x fees paid in the prior 12 months; super-cap (for example 3x) "
                    "for confidentiality and IP breaches if needed.",
         "approver": "General Counsel"},
        {"id": "BROAD_NON_SOLICIT", "severity": "MEDIUM", "title": "Non-solicit longer than 12 months",
         "predicate": lambda t: int(t.get("non_solicit_years") or 0) >= 2,
         "why": "Multi-year non-solicits limit hiring and are unenforceable in some jurisdictions.",
         "counter": "12 months after the engagement, only staff directly on the project, general "
                    "advertising excluded.",
         "approver": "General Counsel + CHRO"},
    ]


def scan_terms(terms: dict, approvers: dict[str, str] | None = None) -> list[Redline]:
    approvers = approvers or {}
    findings: list[Redline] = []
    for rule in rules():
        try:
            hit = rule["predicate"](terms)
        except (KeyError, TypeError, ValueError):
            continue
        if hit:
            findings.append(Redline(rule["id"], rule["severity"], rule["title"], rule["why"],
                                    rule["counter"], rule["approver"],
                                    name_role(rule["approver"], approvers)))
    findings.sort(key=lambda r: (SEVERITY_RANK[r.severity], r.rule_id))
    return findings


def render_human(deal_id: str, findings: list[Redline]) -> str:
    lines = [f"Terms redline report: {deal_id}", f"{len(findings)} landmine(s) detected.", ""]
    if not findings:
        lines.append("No flagged terms. Still route to General Counsel for sign-off: this scanner "
                     "only checks 10 common patterns in structured terms.")
        return "\n".join(lines)
    for i, f in enumerate(findings, start=1):
        lines += [f"{i}. [{f.severity}] {f.title}",
                  f"   why: {f.why_it_matters}",
                  f"   counter: {f.standard_counter}",
                  f"   approver: {f.named_approver}", ""]
    lines.append("note: Triage, not legal advice. Every CRITICAL and HIGH finding needs the named "
                 "approver's sign-off before signature.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scan structured deal terms for contract landmines.")
    parser.add_argument("--input", help="Path to the terms JSON.")
    parser.add_argument("--policy", help="Path to the approval policy JSON (approver names).")
    parser.add_argument("--output", default="human", choices=["human", "json"])
    parser.add_argument("--sample", action="store_true", help="Use the embedded sample terms.")
    args = parser.parse_args(argv)

    if args.sample:
        terms = SAMPLE_TERMS
    elif args.input:
        terms = json.loads(Path(args.input).read_text(encoding="utf-8"))
    else:
        parser.print_help()
        return 0

    approvers = load_policy(args.policy).get("approvers") or {}
    findings = scan_terms(terms, approvers)
    deal_id = str(terms.get("deal_id", "UNSPECIFIED"))
    if args.output == "json":
        print(json.dumps({"deal_id": deal_id, "finding_count": len(findings),
                          "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(render_human(deal_id, findings))
    return 0


if __name__ == "__main__":
    sys.exit(main())
