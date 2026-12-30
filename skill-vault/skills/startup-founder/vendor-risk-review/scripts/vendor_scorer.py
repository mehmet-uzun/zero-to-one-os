#!/usr/bin/env python3
"""vendor_scorer.py - deterministic 0-100 vendor scorecard with KEEP / REVIEW / REPLACE.

Standard library only, no network. Five weighted dimensions, re-weighted by sector
profile (saas, fintech, healthcare, enterprise):

  reliability    uptime % (95 -> 0, 100 -> 100) minus 5 per incident above 1 in 12 months
  support        P90 first-response hours (<= 1 h -> 100, 72 h -> 0, linear)
  security       sum of certification values, capped at 100 (x0.85 for fintech and healthcare)
  commercial     renewal flexibility: manual 100, fixed-term 80, evergreen 50, auto-renew 35
  strategic_fit  criticality tier vs annual spend

Verdict: KEEP >= 75, REVIEW 50-74.9, REPLACE < 50. Missing inputs are scored as the
worst case and listed, so gaps are visible rather than hidden.

It also prints a renewal calendar (contract end within --horizon days, notice
deadline = end - notice_days) and the review cadence per tier.

Usage:
    python3 vendor_scorer.py --input catalog.json --profile saas [--as-of 2026-10-01] [--format md|json] [--output file]
    python3 vendor_scorer.py --sample
Exit codes: 0 done, 2 input error.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
from pathlib import Path
from typing import Any

PROFILES: dict[str, dict[str, float]] = {
    "saas": {"reliability": 0.30, "support": 0.15, "security": 0.25, "commercial": 0.15, "strategic_fit": 0.15},
    "fintech": {"reliability": 0.25, "support": 0.15, "security": 0.30, "commercial": 0.15, "strategic_fit": 0.15},
    "healthcare": {"reliability": 0.25, "support": 0.15, "security": 0.35, "commercial": 0.10, "strategic_fit": 0.15},
    "enterprise": {"reliability": 0.25, "support": 0.20, "security": 0.25, "commercial": 0.15, "strategic_fit": 0.15},
}
CERT_VALUE = {"SOC2": 15, "SOC2-Type-II": 25, "ISO27001": 20, "HIPAA": 15, "PCI-DSS": 15, "FedRAMP": 20,
              "GDPR-DPA": 10, "CCPA": 5, "ISO27701": 10, "ISO42001": 10}
RENEWAL_SCORE = {"manual-renew": 100, "fixed-term": 80, "evergreen": 50, "auto-renew": 35}
REVIEW_CADENCE = {"tier-1": "quarterly", "tier-2": "semi-annual", "tier-3": "at renewal"}

SAMPLE_CATALOG: list[dict[str, Any]] = [
    {"name": "Acme Identity", "category": "identity", "annual_spend": 180000, "contract_end_date": "2026-12-31",
     "notice_days": 60, "criticality": "tier-1", "uptime_pct": 99.91, "support_response_hours_p90": 4.5,
     "incident_count_last_12m": 3, "security_certs": ["SOC2-Type-II", "ISO27001", "GDPR-DPA"], "renewal_terms": "manual-renew"},
    {"name": "Acme Warehouse", "category": "data-warehouse", "annual_spend": 420000, "contract_end_date": "2027-01-15",
     "notice_days": 90, "criticality": "tier-1", "uptime_pct": 99.97, "support_response_hours_p90": 2.0,
     "incident_count_last_12m": 1, "security_certs": ["SOC2-Type-II", "ISO27001", "HIPAA", "GDPR-DPA"], "renewal_terms": "fixed-term"},
    {"name": "Legacy CRM", "category": "crm", "annual_spend": 95000, "contract_end_date": "2026-11-30", "notice_days": 60,
     "criticality": "tier-2", "uptime_pct": 98.20, "support_response_hours_p90": 38.0, "incident_count_last_12m": 11,
     "security_certs": ["SOC2"], "renewal_terms": "auto-renew"},
    {"name": "Charting Tool", "category": "analytics", "annual_spend": 8000, "contract_end_date": "2027-08-01",
     "criticality": "tier-3", "uptime_pct": 99.50, "support_response_hours_p90": 14.0, "incident_count_last_12m": 2,
     "security_certs": ["SOC2", "GDPR-DPA"], "renewal_terms": "evergreen"},
    {"name": "Boutique QA", "category": "qa-services", "annual_spend": 220000, "contract_end_date": "2026-12-31",
     "notice_days": 30, "criticality": "tier-3", "uptime_pct": 99.00, "support_response_hours_p90": 22.0,
     "incident_count_last_12m": 6, "security_certs": [], "renewal_terms": "auto-renew"},
]


def score_reliability(uptime: float, incidents: int) -> float:
    base = max(0.0, min(100.0, (uptime - 95.0) * 20.0))
    return max(0.0, base - max(0, incidents - 1) * 5)


def score_support(p90_hours: float) -> float:
    if p90_hours <= 1.0:
        return 100.0
    if p90_hours >= 72.0:
        return 0.0
    return 100.0 - (p90_hours - 1.0) * 100.0 / 71.0


def score_security(certs: list[str], profile: str) -> float:
    total = float(sum(CERT_VALUE.get(c, 0) for c in set(certs)))
    if profile in ("healthcare", "fintech"):
        total *= 0.85
    return min(100.0, total)


def score_strategic_fit(tier: str, spend: float) -> float:
    if tier == "tier-1":
        return 100.0 if spend < 50_000 else 80.0 if spend < 250_000 else 60.0
    if tier == "tier-2":
        return 90.0 if spend < 25_000 else 70.0 if spend < 100_000 else 50.0
    return 70.0 if spend < 10_000 else 50.0 if spend < 50_000 else 20.0


def verdict_for(overall: float) -> str:
    return "KEEP" if overall >= 75 else "REVIEW" if overall >= 50 else "REPLACE"


def _parse_date(s: Any) -> _dt.date | None:
    try:
        return _dt.date.fromisoformat(str(s))
    except ValueError:
        return None


def score_vendor(v: dict[str, Any], profile: str) -> dict[str, Any]:
    missing = [k for k in ("uptime_pct", "support_response_hours_p90", "incident_count_last_12m", "security_certs",
                           "renewal_terms", "criticality", "annual_spend") if k not in v]
    tier = str(v.get("criticality", "tier-3"))
    spend = float(v.get("annual_spend", 0) or 0)
    dims = {
        "reliability": score_reliability(float(v.get("uptime_pct", 0.0)), int(v.get("incident_count_last_12m", 0))),
        "support": score_support(float(v.get("support_response_hours_p90", 999.0))),
        "security": score_security(list(v.get("security_certs") or []), profile),
        "commercial": float(RENEWAL_SCORE.get(str(v.get("renewal_terms", "auto-renew")), 50)),
        "strategic_fit": score_strategic_fit(tier, spend),
    }
    overall = sum(dims[k] * w for k, w in PROFILES[profile].items())
    notes: list[str] = []
    if tier == "tier-1" and not v.get("security_certs"):
        notes.append("Tier-1 without certifications: require a current SOC 2 Type II report (or ISO 27001 certificate) before renewal.")
    if v.get("renewal_terms") == "auto-renew" and spend > 50_000:
        notes.append("Auto-renew above 50k a year: renegotiate to manual renewal or a short notice period.")
    if int(v.get("incident_count_last_12m", 0)) >= 5:
        notes.append(f"{v['incident_count_last_12m']} incidents in 12 months: request root-cause analyses and a remediation plan.")
    if missing:
        notes.append("Missing inputs scored as worst case: " + ", ".join(missing) + ". Collect them before deciding.")
    return {"name": str(v.get("name", "Unknown")), "category": str(v.get("category", "uncategorized")), "tier": tier,
            "annual_spend": spend, "overall": round(overall, 1), "verdict": verdict_for(overall),
            "dimensions": {k: round(x, 1) for k, x in dims.items()}, "notes": notes, "missing": missing,
            "review_cadence": REVIEW_CADENCE.get(tier, "at renewal")}


def renewal_calendar(catalog: list[dict[str, Any]], as_of: _dt.date, horizon: int) -> list[dict[str, Any]]:
    rows = []
    for v in catalog:
        end = _parse_date(v.get("contract_end_date"))
        if end is None:
            continue
        notice = int(v.get("notice_days", 0) or 0)
        deadline = end - _dt.timedelta(days=notice)
        days_to_deadline = (deadline - as_of).days
        if (end - as_of).days <= horizon:
            rows.append({"name": v.get("name"), "contract_end": end.isoformat(), "renewal_terms": v.get("renewal_terms"),
                         "notice_days": notice, "notice_deadline": deadline.isoformat(), "days_to_deadline": days_to_deadline,
                         "status": "MISSED" if days_to_deadline < 0 else "URGENT" if days_to_deadline <= 30 else "UPCOMING"})
    return sorted(rows, key=lambda r: r["notice_deadline"])


def render_markdown(scored: list[dict[str, Any]], profile: str, calendar: list[dict[str, Any]], as_of: _dt.date) -> str:
    w = PROFILES[profile]
    out = [f"# Vendor scorecard ({profile} profile, as of {as_of.isoformat()})", "",
           "Weights: " + ", ".join(f"{k} {int(v * 100)}%" for k, v in w.items()), "",
           "| Rank | Vendor | Category | Tier | Annual spend | Overall | Verdict | Review cadence |",
           "|---:|---|---|---|---:|---:|---|---|"]
    ranked = sorted(scored, key=lambda s: s["overall"], reverse=True)
    for i, s in enumerate(ranked, 1):
        out.append(f"| {i} | {s['name']} | {s['category']} | {s['tier']} | {s['annual_spend']:,.0f} | {s['overall']} | "
                   f"{s['verdict']} | {s['review_cadence']} |")
    out += ["", "## Dimensions", "", "| Vendor | Reliability | Support | Security | Commercial | Strategic fit |",
            "|---|---:|---:|---:|---:|---:|"]
    for s in ranked:
        d = s["dimensions"]
        out.append(f"| {s['name']} | {d['reliability']} | {d['support']} | {d['security']} | {d['commercial']} | {d['strategic_fit']} |")
    out += ["", "## Verdicts", ""]
    for verdict in ("KEEP", "REVIEW", "REPLACE"):
        names = [s["name"] for s in ranked if s["verdict"] == verdict]
        out.append(f"- {verdict} ({len(names)}): {', '.join(names) or 'none'}")
    if calendar:
        out += ["", "## Renewal calendar", "", "| Vendor | Contract end | Terms | Notice days | Notice deadline | Days left | Status |",
                "|---|---|---|---:|---|---:|---|"]
        for r in calendar:
            out.append(f"| {r['name']} | {r['contract_end']} | {r['renewal_terms']} | {r['notice_days']} | "
                       f"{r['notice_deadline']} | {r['days_to_deadline']} | {r['status']} |")
    flagged = [s for s in ranked if s["notes"]]
    if flagged:
        out += ["", "## Action notes", ""]
        for s in flagged:
            out.append(f"### {s['name']} ({s['verdict']}, {s['overall']})")
            out += [f"- {n}" for n in s["notes"]]
            out.append("")
    return "\n".join(out).rstrip() + "\n"


def load_catalog(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not all(isinstance(v, dict) for v in data):
        raise ValueError("catalog must be a JSON list of vendor objects")
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score vendors 0-100 with a sector profile.",
                                     formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--sample", action="store_true")
    parser.add_argument("--profile", choices=sorted(PROFILES), default="saas")
    parser.add_argument("--as-of", help="reference date YYYY-MM-DD (default today)")
    parser.add_argument("--horizon", type=int, default=120, help="renewal calendar window in days (default 120)")
    parser.add_argument("--format", choices=("md", "json"), default="md")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        as_of = _dt.date.fromisoformat(args.as_of) if args.as_of else _dt.date.today()
        if args.sample:
            catalog = SAMPLE_CATALOG
        elif args.input:
            catalog = load_catalog(args.input)
        else:
            parser.print_usage(sys.stderr)
            print("error: give --input or --sample", file=sys.stderr)
            return 2
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    scored = [score_vendor(v, args.profile) for v in catalog]
    calendar = renewal_calendar(catalog, as_of, args.horizon)
    if args.format == "json":
        text = json.dumps({"profile": args.profile, "as_of": as_of.isoformat(), "vendors": scored,
                           "renewal_calendar": calendar}, indent=2, ensure_ascii=False)
    else:
        text = render_markdown(scored, args.profile, calendar, as_of)
    if args.output:
        args.output.write_text(text, encoding="utf-8")
        print(f"wrote {args.output}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
