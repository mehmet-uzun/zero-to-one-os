#!/usr/bin/env python3
"""deal_scorer.py - Score one closing deal on 5 dimensions and name who must sign.

Stdlib only. NEVER approves. Output is a numeric breakdown, a verdict
(APPROVE / REVIEW / ESCALATE / DECLINE) and the approver chain, with names taken
from your policy file. Even APPROVE means "route to these humans for signature".

Dimensions (0-100 each, weighted into a composite):
  margin      30%  post-discount margin vs target and share of margin dollars destroyed
  risk        20%  payment terms, number of redlines, customer tier
  strategic   15%  logo, reference, expansion, renewal flags
  commercial  20%  discount inside or outside the profile's policy band
  term_shape  15%  term length vs preferred, payment timing

Verdict (conservative; critical signals override the composite):
  composite >= 80 and no critical signal  -> APPROVE
  composite 65-79                         -> REVIEW
  composite 50-64 or 1 critical signal    -> ESCALATE
  composite < 50  or 2+ critical signals  -> DECLINE

Usage:
    python3 deal_scorer.py --sample
    python3 deal_scorer.py --input deal.json --profile saas --policy policy.json
    python3 deal_scorer.py --input deal.json --output json
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


SAMPLE_DEAL = {
    "deal_id": "ACME-2026-Q2-117",
    "customer_name": "Acme Corp",
    "arr": 240000,
    "term_months": 24,
    "discount_pct": 28.0,
    "payment_terms_days": 60,
    "list_price": 333333,
    "gross_margin_pct": 78.0,
    "customer_tier": "enterprise",
    "strategic_value": {"logo": True, "reference": False, "expansion": True, "renewal": False},
    "term_redlines": ["uncapped indemnity", "MFN pricing"],
}

# Profiles tune the target margin, the discount band, payment-terms tolerance
# and the preferred term. Override any key with "profile_overrides" in the policy file.
PROFILES: dict[str, dict[str, Any]] = {
    "saas": {"target_gross_margin": 75.0, "discount_band_pct": 25.0,
             "max_payment_terms_days": 30, "preferred_term_months": 24},
    "enterprise-software": {"target_gross_margin": 70.0, "discount_band_pct": 35.0,
                            "max_payment_terms_days": 45, "preferred_term_months": 36},
    "services": {"target_gross_margin": 45.0, "discount_band_pct": 15.0,
                 "max_payment_terms_days": 30, "preferred_term_months": 12},
    "marketplace": {"target_gross_margin": 30.0, "discount_band_pct": 10.0,
                    "max_payment_terms_days": 14, "preferred_term_months": 12},
}

APPROVER_CHAIN = {
    "APPROVE": ["AE", "Deal Desk Analyst", "Director of Sales"],
    "REVIEW": ["AE", "Deal Desk Analyst", "Director of Sales", "VP Sales"],
    "ESCALATE": ["AE", "Deal Desk Analyst", "Director of Sales", "VP Sales", "CFO", "CRO"],
    "DECLINE": ["AE", "Deal Desk Analyst", "VP Sales", "CFO", "CRO", "General Counsel"],
}

CRITICAL_TERMS = (
    "uncapped indemnity", "uncapped liability", "mfn", "most-favored-nation",
    "most favored nation", "perpetual license-back", "perpetual license back", "exclusivity",
    "missing dpa", "no dpa", "without dpa", "dpa missing",
)


@dataclass
class DimensionScore:
    name: str
    score: float
    weight: float
    rationale: str


@dataclass
class DealScorecard:
    deal_id: str
    profile: str
    composite_score: float
    verdict: str
    approver_chain: list[str]
    named_chain: list[str]
    unnamed_roles: list[str]
    dimensions: list[DimensionScore] = field(default_factory=list)
    critical_signals: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def load_policy(path: str | None) -> dict[str, Any]:
    if not path:
        return {}
    return json.loads(Path(path).read_text(encoding="utf-8"))


def name_role(role: str, approvers: dict[str, str]) -> str:
    parts = [p.strip() for p in role.split("+")]
    return " + ".join(f"{p} ({approvers[p]})" if approvers.get(p) else f"{p} (UNNAMED)" for p in parts)


def unnamed_roles(roles: list[str], approvers: dict[str, str]) -> list[str]:
    out: list[str] = []
    for role in roles:
        for p in (x.strip() for x in role.split("+")):
            if not approvers.get(p) and p not in out:
                out.append(p)
    return out


def _clamp(x: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, x))


def score_margin(deal: dict, profile: dict) -> DimensionScore:
    """Fixed-COGS model: discounting the price does not shrink delivery cost.

    net_margin_pct            = (G - D) / (100 - D) * 100
    margin_dollars_destroyed  = D / G * 100
    A 30% discount on an 80% margin product leaves a 71.4% margin but destroys
    37.5% of the margin dollars. Score = min(position, destruction):
      position:    100 at or above target, 0 at target - 30 points
      destruction: 100 at 0% destroyed, 0 at 50% destroyed
    """
    g = float(deal.get("gross_margin_pct", 0.0))
    d = float(deal.get("discount_pct", 0.0))
    target = profile["target_gross_margin"]
    if g <= 0.0 or d >= 100.0:
        return DimensionScore("margin", 0.0, 0.30,
                              f"Gross margin {g:.1f}% with {d:.1f}% discount leaves no margin "
                              f"(target {target:.1f}%)")
    net_margin = (g - d) / (100.0 - d) * 100.0
    destroyed = (d / g) * 100.0
    delta = net_margin - target
    position = _clamp(100.0 + (delta / 30.0) * 100.0)
    destruction = _clamp(100.0 - 2.0 * destroyed)
    score = min(position, destruction)
    return DimensionScore(
        "margin", round(score, 1), 0.30,
        f"Gross margin {g:.1f}% with {d:.1f}% discount -> net margin {net_margin:.1f}% vs target "
        f"{target:.1f}% ({delta:+.1f} pts); {destroyed:.1f}% of margin dollars destroyed",
    )


def score_risk(deal: dict, profile: dict) -> DimensionScore:
    payment_days = int(deal.get("payment_terms_days", 30))
    redlines = deal.get("term_redlines", []) or []
    tier = (deal.get("customer_tier") or "smb").lower()
    payment_max = profile["max_payment_terms_days"]
    score = 100.0
    if payment_days > payment_max:
        score -= min(40.0, (payment_days - payment_max) * 0.8)
    score -= min(40.0, len(redlines) * 12.0)
    if tier == "smb" and payment_days > 30:
        score -= 10.0
    elif tier == "enterprise" and payment_days <= 45:
        score += 5.0
    return DimensionScore("risk", round(_clamp(score), 1), 0.20,
                          f"NET-{payment_days} (profile max {payment_max}), "
                          f"{len(redlines)} redline(s), tier={tier}")


def score_strategic(deal: dict, profile: dict) -> DimensionScore:
    sv = deal.get("strategic_value", {}) or {}
    weights = {"logo": 25, "reference": 20, "expansion": 30, "renewal": 25}
    earned = sum(w for k, w in weights.items() if sv.get(k))
    flags = [k for k in weights if sv.get(k)]
    return DimensionScore("strategic", float(earned), 0.15,
                          "Flags: " + ", ".join(flags) if flags else "No strategic flags set")


def score_commercial(deal: dict, profile: dict) -> DimensionScore:
    d = float(deal.get("discount_pct", 0.0))
    band = profile["discount_band_pct"]
    if d <= band:
        score = 100.0 - (d / band) * 20.0 if band else 100.0
        rationale = f"Discount {d:.1f}% within policy band <= {band:.1f}%"
    else:
        over = d - band
        score = max(0.0, 80.0 - over * 6.0)
        rationale = f"Discount {d:.1f}% EXCEEDS policy band {band:.1f}% by {over:.1f} pts"
    return DimensionScore("commercial", round(score, 1), 0.20, rationale)


def score_term_shape(deal: dict, profile: dict) -> DimensionScore:
    term = int(deal.get("term_months", 12))
    preferred = profile["preferred_term_months"]
    payment_days = int(deal.get("payment_terms_days", 30))
    if term >= preferred:
        length = 100.0
    elif term <= preferred / 2:
        length = 30.0
    else:
        length = 30.0 + ((term - preferred / 2) / (preferred / 2)) * 70.0
    if payment_days <= 30:
        pay = 100.0
    elif payment_days <= 60:
        pay = 70.0
    elif payment_days <= 90:
        pay = 40.0
    else:
        pay = 20.0
    return DimensionScore("term_shape", round(0.6 * length + 0.4 * pay, 1), 0.15,
                          f"{term}-month term (preferred {preferred}), NET-{payment_days} "
                          f"-> length={length:.0f}, payment={pay:.0f}")


def detect_critical(deal: dict, dims: list[DimensionScore]) -> list[str]:
    sigs: list[str] = []
    for r in (x.lower() for x in deal.get("term_redlines", []) or []):
        if any(ct in r for ct in CRITICAL_TERMS):
            sigs.append(f"critical redline: {r}")
    for d in dims:
        if d.name == "margin" and d.score < 30.0:
            sigs.append("margin critically impaired (deep below target or >35% of margin dollars destroyed)")
        if d.name == "commercial" and d.score < 30.0:
            sigs.append("discount far outside policy band")
    return sigs


def verdict_for(composite: float, criticals: list[str]) -> str:
    if len(criticals) >= 2 or composite < 50.0:
        return "DECLINE"
    if len(criticals) == 1 or composite < 65.0:
        return "ESCALATE"
    if composite < 80.0:
        return "REVIEW"
    return "APPROVE"


def score_deal(deal: dict, profile_name: str = "saas", policy: dict | None = None) -> DealScorecard:
    if profile_name not in PROFILES:
        raise ValueError(f"Unknown profile '{profile_name}'. Choose from {list(PROFILES)}.")
    policy = policy or {}
    profile = {**PROFILES[profile_name], **(policy.get("profile_overrides") or {})}
    approvers = policy.get("approvers") or {}

    dims = [score_margin(deal, profile), score_risk(deal, profile), score_strategic(deal, profile),
            score_commercial(deal, profile), score_term_shape(deal, profile)]
    composite = sum(d.score * d.weight for d in dims)
    criticals = detect_critical(deal, dims)
    verdict = verdict_for(composite, criticals)
    chain = APPROVER_CHAIN[verdict]

    notes = [
        "Recommendation only. Nothing is approved until the named humans below sign.",
        "Composite weights: margin 30, risk 20, strategic 15, commercial 20, term shape 15.",
    ]
    if criticals:
        notes.append(f"{len(criticals)} critical signal(s): APPROVE is not possible.")
    sv = deal.get("strategic_value", {}) or {}
    if float(deal.get("discount_pct", 0.0)) > profile["discount_band_pct"] and not any(sv.values()):
        notes.append("Above-band discount with no strategic flag: presumptively unjustified; "
                     "require a written, quantified justification.")
    missing = unnamed_roles(chain, approvers)
    if missing:
        notes.append("UNNAMED roles: " + ", ".join(missing) +
                     ". Put names in the policy file; a role is not an approver.")

    return DealScorecard(
        deal_id=str(deal.get("deal_id", "UNSPECIFIED")),
        profile=profile_name,
        composite_score=round(composite, 1),
        verdict=verdict,
        approver_chain=chain,
        named_chain=[name_role(r, approvers) for r in chain],
        unnamed_roles=missing,
        dimensions=dims,
        critical_signals=criticals,
        notes=notes,
    )


def render_human(card: DealScorecard) -> str:
    lines = [f"Deal scorecard: {card.deal_id}", f"Profile: {card.profile}",
             f"Composite: {card.composite_score}/100", f"Verdict: {card.verdict}", "",
             "Dimensions:"]
    for d in card.dimensions:
        lines.append(f"  - {d.name:10s} {d.score:5.1f}  (weight {d.weight:.2f})")
        lines.append(f"      {d.rationale}")
    lines.append("")
    if card.critical_signals:
        lines.append("Critical signals:")
        lines += [f"  ! {s}" for s in card.critical_signals]
        lines.append("")
    lines.append("Approver chain (humans who must sign):")
    lines.append("  " + " -> ".join(card.named_chain))
    lines.append("")
    lines += [f"note: {n}" for n in card.notes]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score a deal and name the approver chain.")
    parser.add_argument("--input", help="Path to the deal JSON.")
    parser.add_argument("--profile", default="saas", choices=list(PROFILES))
    parser.add_argument("--policy", help="Path to the approval policy JSON (approver names, overrides).")
    parser.add_argument("--output", default="human", choices=["human", "json"])
    parser.add_argument("--sample", action="store_true", help="Use the embedded sample deal.")
    args = parser.parse_args(argv)

    if args.sample:
        deal = SAMPLE_DEAL
    elif args.input:
        deal = json.loads(Path(args.input).read_text(encoding="utf-8"))
    else:
        parser.print_help()
        return 0

    card = score_deal(deal, args.profile, load_policy(args.policy))
    if args.output == "json":
        print(json.dumps(asdict(card), indent=2))
    else:
        print(render_human(card))
    return 0


if __name__ == "__main__":
    sys.exit(main())
