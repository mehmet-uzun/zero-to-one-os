#!/usr/bin/env python3
"""winrate_predictor.py - Directional win-probability estimate and bid / no-bid verdict.

Stdlib only. Deterministic additive factor model. It is a qualification discipline
tool, not an oracle: read the band, not the point estimate.

Input JSON (the first three keys come from response_drafter.py "fit_pct"):
  {
    "requirement_fit_pct_strong": 60.0,
    "requirement_fit_pct_partial": 25.0,
    "requirement_fit_pct_gap": 15.0,
    "mandatory_gap_count": 0,                 # from response_drafter.py
    "incumbent_advantage": "none|weak|strong",
    "relationship_strength": "cold|warm|champion",
    "decision_criteria_alignment_pct": 75.0,
    "late_entry": false,                      # entered after the RFP issued, no prior contact
    "competitor_count": 3,
    "deal_size_vs_avg": "below|at|above"
  }

Factors (percentage points):
  base from fit   = clamp(0, 80, 5 * (0.09*strong + 0.01*partial - 0.04*gap))
                    (STRONG counts 3x, PARTIAL 1x, GAP -2x; 100% STRONG -> 45)
  incumbent       none 0 | weak -10 | strong -30
  relationship    cold 0 | warm +10 | champion +25
  late entry      -15 if true
  alignment       >=80% +10 | 50-79% 0 | <50% -10
  competitors     1 +20 | 2 +5 | 3 0 | 4-5 -10 | 6+ -20
  deal size       above average -5 (more scrutiny, more bidders)
  profile shift   enterprise-software +5 | saas 0 | services -5 | healthcare -10 | government -15

Verdict:
  < 20%   NO-BID
  20-34%  PARTNER-BID (bid only with a partner who closes the structural gap)
  >= 35%  BID
  Any MANDATORY gap caps the verdict at PARTNER-BID: win probability is bounded by
  the weakest MANDATORY requirement.
Band: estimate +/- 12 points.

Usage:
    python3 winrate_predictor.py --sample
    python3 winrate_predictor.py --input deal_context.json --profile enterprise-software
    python3 winrate_predictor.py --input deal_context.json --profile government --output json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


PROFILES: dict[str, float] = {
    "enterprise-software": 5.0,
    "saas": 0.0,
    "services": -5.0,
    "government": -15.0,
    "healthcare": -10.0,
}

NO_BID_BELOW = 20.0
BID_FROM = 35.0
BAND = 12.0

SAMPLE_INPUT = {
    "requirement_fit_pct_strong": 60.0,
    "requirement_fit_pct_partial": 25.0,
    "requirement_fit_pct_gap": 15.0,
    "mandatory_gap_count": 0,
    "incumbent_advantage": "weak",
    "relationship_strength": "warm",
    "decision_criteria_alignment_pct": 75.0,
    "late_entry": False,
    "competitor_count": 3,
    "deal_size_vs_avg": "at",
}


def incumbent_factor(level: str) -> float:
    return {"none": 0.0, "weak": -10.0, "strong": -30.0}.get(level, 0.0)


def relationship_factor(level: str) -> float:
    return {"cold": 0.0, "warm": 10.0, "champion": 25.0}.get(level, 0.0)


def alignment_factor(pct: float) -> float:
    if pct >= 80.0:
        return 10.0
    if pct < 50.0:
        return -10.0
    return 0.0


def competitor_factor(count: int) -> float:
    if count <= 1:
        return 20.0
    if count == 2:
        return 5.0
    if count == 3:
        return 0.0
    if count <= 5:
        return -10.0
    return -20.0


def deal_size_factor(size: str) -> float:
    return -5.0 if size == "above" else 0.0


def base_from_fit(strong: float, partial: float, gap: float) -> float:
    raw = 0.03 * strong * 3.0 + 0.01 * partial - 0.02 * gap * 2.0
    return max(0.0, min(80.0, raw * 5.0))


def predict(payload: dict[str, Any], profile: str) -> dict[str, Any]:
    shift = PROFILES.get(profile, PROFILES["saas"])
    strong = float(payload.get("requirement_fit_pct_strong", 0.0))
    partial = float(payload.get("requirement_fit_pct_partial", 0.0))
    gap = float(payload.get("requirement_fit_pct_gap", 0.0))
    mandatory_gaps = int(payload.get("mandatory_gap_count", 0) or 0)

    factors = {
        "base_from_fit": base_from_fit(strong, partial, gap),
        "incumbent_advantage": incumbent_factor(payload.get("incumbent_advantage", "none")),
        "relationship_strength": relationship_factor(payload.get("relationship_strength", "cold")),
        "late_entry": -15.0 if payload.get("late_entry", False) else 0.0,
        "decision_criteria_alignment": alignment_factor(
            float(payload.get("decision_criteria_alignment_pct", 50.0))),
        "competitor_count": competitor_factor(int(payload.get("competitor_count", 3))),
        "deal_size_vs_avg": deal_size_factor(payload.get("deal_size_vs_avg", "at")),
        "industry_profile_shift": shift,
    }
    estimate = max(0.0, min(100.0, sum(factors.values())))

    if estimate < NO_BID_BELOW:
        verdict = "NO-BID"
        rationale = ("Estimate is below the 20% no-bid threshold. Pursuing it spends "
                     "proposal and pre-sales capacity without a credible path to win.")
    elif estimate < BID_FROM:
        verdict = "PARTNER-BID"
        rationale = ("Estimate is in the 20-34% band. Bid only with a partner who closes the "
                     "structural gap (incumbent, late entry, MANDATORY gap or regulatory fit).")
    else:
        verdict = "BID"
        rationale = ("Estimate is 35% or higher. Pursue with themes threaded across "
                     "requirements, every claim sourced and an executive sponsor named.")

    if mandatory_gaps > 0 and verdict == "BID":
        verdict = "PARTNER-BID"
        rationale = (f"{mandatory_gaps} MANDATORY requirement(s) have no proof. Win probability "
                     "is bounded by the weakest MANDATORY item: close the gap before submission "
                     "or bid with a partner who covers it. A solo BID is not recommended.")

    return {
        "profile": profile,
        "winrate_estimate_pct": round(estimate, 1),
        "confidence_band_pct": [round(max(0.0, estimate - BAND), 1),
                                round(min(100.0, estimate + BAND), 1)],
        "verdict": verdict,
        "rationale": rationale,
        "mandatory_gap_count": mandatory_gaps,
        "factor_breakdown": {k: round(v, 1) for k, v in factors.items()},
        "decision_owner": "named human (bid manager or sales leader); this output is a recommendation",
    }


def render_markdown(result: dict[str, Any]) -> str:
    band = result["confidence_band_pct"]
    out = [
        "# Win-probability estimate\n",
        f"**Profile:** {result['profile']}",
        f"**Estimate:** {result['winrate_estimate_pct']}% (band {band[0]}% to {band[1]}%)",
        f"**Recommendation:** **{result['verdict']}**",
        f"**MANDATORY gaps:** {result['mandatory_gap_count']}\n",
        f"> {result['rationale']}\n",
        "## Factor breakdown\n",
        "| Factor | Contribution (pp) |",
        "|---|---|",
    ]
    for k, v in result["factor_breakdown"].items():
        out.append(f"| {k} | {'+' if v >= 0 else ''}{v} |")
    out += [
        "",
        "## Reading the estimate\n",
        "- Directional only. Treat the band as the honest range.",
        "- A high estimate never overrides a MANDATORY gap.",
        "- A low estimate with a champion and a named executive sponsor can be reconsidered; "
        "write the rationale down before committing pursuit effort.",
        f"- Decision owner: {result['decision_owner']}.",
    ]
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Win-probability estimate and bid / no-bid verdict.")
    parser.add_argument("--input", help="Path to the deal-context JSON.")
    parser.add_argument("--profile", choices=list(PROFILES), default="saas",
                        help="Industry profile (default: saas).")
    parser.add_argument("--output", choices=["json", "markdown"], default="markdown")
    parser.add_argument("--sample", action="store_true", help="Use the built-in synthetic input.")
    args = parser.parse_args(argv)

    if args.sample:
        payload = SAMPLE_INPUT
    elif args.input:
        path = Path(args.input)
        if not path.exists():
            print(f"ERROR: input file not found: {args.input}", file=sys.stderr)
            return 1
        payload = json.loads(path.read_text(encoding="utf-8"))
    else:
        parser.print_help()
        return 0

    result = predict(payload, args.profile)
    if args.output == "json":
        print(json.dumps(result, indent=2))
    else:
        print(render_markdown(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
