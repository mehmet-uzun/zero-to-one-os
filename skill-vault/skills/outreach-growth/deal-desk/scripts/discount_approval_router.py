#!/usr/bin/env python3
"""discount_approval_router.py - Route a proposed discount to the humans who must sign.

Stdlib only. It routes a discount that sales or the customer already proposed; it
does not calculate the "right" discount and it never approves. Output: the approver
chain up to the band where the discount lands, names from your policy file, modifiers
applied, and an estimated approval cycle in business days.

Band precedence (first found wins):
  1. "policy_thresholds" inside the deal JSON (one-off override, list of bands)
  2. "discount_bands" in the policy file (your documented discount matrix)
  3. the industry profile defaults below

Default bands (saas profile):
   0-15%  AE | 15-25% Sales Manager | 25-35% Director of Sales | 35-50% VP Sales | 50%+ CFO + CRO

Modifiers (always listed in the output; never applied silently):
  enterprise floor  enterprise tier and ARR >= profile floor -> floor approver is added
  SMB fast lane     smb tier, ARR <= fast-lane ceiling and discount within the second
                    band -> the last hop is dropped

Usage:
    python3 discount_approval_router.py --sample
    python3 discount_approval_router.py --input discount.json --profile saas --policy policy.json
    python3 discount_approval_router.py --input discount.json --output json
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


SAMPLE_INPUT = {
    "deal_id": "ACME-2026-Q2-117",
    "discount_pct": 32.0,
    "deal_size_arr": 240000,
    "customer_tier": "enterprise",
    "policy_thresholds": None,
}

DEFAULT_BANDS = [
    {"max_pct": 15.0, "approver": "AE", "days": 0},
    {"max_pct": 25.0, "approver": "Sales Manager", "days": 1},
    {"max_pct": 35.0, "approver": "Director of Sales", "days": 2},
    {"max_pct": 50.0, "approver": "VP Sales", "days": 3},
    {"max_pct": 100.1, "approver": "CFO + CRO", "days": 5},
]

PROFILES: dict[str, dict[str, Any]] = {
    "saas": {
        "bands": DEFAULT_BANDS,
        "enterprise_floor_approver": "VP Sales",
        "enterprise_floor_arr": 500000,
        "smb_fast_lane_arr": 25000,
    },
    "enterprise-software": {
        "bands": [
            {"max_pct": 20.0, "approver": "AE", "days": 0},
            {"max_pct": 30.0, "approver": "Sales Manager", "days": 1},
            {"max_pct": 40.0, "approver": "Director of Sales", "days": 2},
            {"max_pct": 55.0, "approver": "VP Sales", "days": 4},
            {"max_pct": 100.1, "approver": "CFO + CRO", "days": 7},
        ],
        "enterprise_floor_approver": "VP Sales",
        "enterprise_floor_arr": 1000000,
        "smb_fast_lane_arr": 50000,
    },
    "services": {
        "bands": [
            {"max_pct": 5.0, "approver": "AE", "days": 0},
            {"max_pct": 12.0, "approver": "Sales Manager", "days": 1},
            {"max_pct": 20.0, "approver": "Director of Sales", "days": 2},
            {"max_pct": 30.0, "approver": "VP Services", "days": 3},
            {"max_pct": 100.1, "approver": "CFO + COO", "days": 5},
        ],
        "enterprise_floor_approver": "VP Services",
        "enterprise_floor_arr": 250000,
        "smb_fast_lane_arr": 10000,
    },
    "marketplace": {
        "bands": [
            {"max_pct": 3.0, "approver": "AE", "days": 0},
            {"max_pct": 8.0, "approver": "Sales Manager", "days": 1},
            {"max_pct": 15.0, "approver": "Director of Sales", "days": 2},
            {"max_pct": 25.0, "approver": "VP Sales", "days": 3},
            {"max_pct": 100.1, "approver": "CFO + CRO", "days": 7},
        ],
        "enterprise_floor_approver": "VP Sales",
        "enterprise_floor_arr": 500000,
        "smb_fast_lane_arr": 15000,
    },
}


@dataclass
class RoutingResult:
    deal_id: str
    profile: str
    band_source: str
    discount_pct: float
    deal_size_arr: float
    customer_tier: str
    landing_approver: str
    approver_chain: list[str] = field(default_factory=list)
    named_chain: list[str] = field(default_factory=list)
    unnamed_roles: list[str] = field(default_factory=list)
    estimated_cycle_days: int = 0
    modifiers_applied: list[str] = field(default_factory=list)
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


def normalize_bands(raw: list[dict]) -> list[dict]:
    bands = [{"max_pct": float(b["max_pct"]), "approver": str(b["approver"]),
              "days": int(b.get("days", 2))} for b in raw]
    return sorted(bands, key=lambda x: x["max_pct"])


def bands_for(deal: dict, policy: dict, profile: dict) -> tuple[list[dict], str]:
    if deal.get("policy_thresholds"):
        return normalize_bands(deal["policy_thresholds"]), "deal policy_thresholds"
    if policy.get("discount_bands"):
        return normalize_bands(policy["discount_bands"]), "policy file discount_bands"
    return profile["bands"], "profile defaults"


def route_discount(deal: dict, profile_name: str = "saas", policy: dict | None = None) -> RoutingResult:
    if profile_name not in PROFILES:
        raise ValueError(f"Unknown profile '{profile_name}'. Choose from {list(PROFILES)}.")
    policy = policy or {}
    profile = {**PROFILES[profile_name], **(policy.get("router_overrides") or {})}
    approvers = policy.get("approvers") or {}
    bands, source = bands_for(deal, policy, profile)

    pct = float(deal.get("discount_pct", 0.0))
    arr = float(deal.get("deal_size_arr", 0.0))
    tier = (deal.get("customer_tier") or "mid").lower()

    landing = next((b for b in bands if pct <= b["max_pct"]), bands[-1])
    chain: list[str] = []
    days = 0
    for b in bands:
        chain.append(b["approver"])
        days += b["days"]
        if b is landing:
            break

    modifiers: list[str] = []
    if tier == "enterprise" and arr >= profile["enterprise_floor_arr"]:
        floor = profile["enterprise_floor_approver"]
        if floor not in chain:
            chain.append(floor)
            days += 2
            modifiers.append(f"enterprise floor: ARR {arr:,.0f} >= {profile['enterprise_floor_arr']:,} "
                             f"adds {floor}")

    if (tier == "smb" and arr <= profile["smb_fast_lane_arr"] and len(chain) >= 2
            and len(bands) > 1 and pct <= bands[1]["max_pct"]):
        dropped = chain.pop()
        days = max(0, days - 1)
        modifiers.append(f"SMB fast lane: ARR {arr:,.0f} <= {profile['smb_fast_lane_arr']:,} "
                         f"drops {dropped}")

    ordered: list[str] = []
    for a in chain:
        if a not in ordered:
            ordered.append(a)

    notes = [
        "Routing recommendation only. Nothing is approved until the named humans sign.",
        f"Discount {pct:.1f}% lands in the '{landing['approver']}' band (<= {landing['max_pct']:.1f}%), "
        f"bands from {source}.",
    ]
    if pct > 50.0:
        notes.append("Discount above 50%: finance must re-run the deal's unit economics before signature.")
    missing = unnamed_roles(ordered, approvers)
    if missing:
        notes.append("UNNAMED roles: " + ", ".join(missing) +
                     ". Put names in the policy file; a role is not an approver.")

    return RoutingResult(
        deal_id=str(deal.get("deal_id", "UNSPECIFIED")),
        profile=profile_name,
        band_source=source,
        discount_pct=pct,
        deal_size_arr=arr,
        customer_tier=tier,
        landing_approver=landing["approver"],
        approver_chain=ordered,
        named_chain=[name_role(r, approvers) for r in ordered],
        unnamed_roles=missing,
        estimated_cycle_days=days,
        modifiers_applied=modifiers,
        notes=notes,
    )


def render_human(r: RoutingResult) -> str:
    lines = [f"Discount routing: {r.deal_id}", f"Profile: {r.profile}",
             f"Discount: {r.discount_pct:.1f}%   ARR: {r.deal_size_arr:,.0f}   Tier: {r.customer_tier}",
             "", "Approver chain (in order):"]
    for i, (role, named) in enumerate(zip(r.approver_chain, r.named_chain), start=1):
        marker = "  <-- discount lands here" if role == r.landing_approver else ""
        lines.append(f"  {i}. {named}{marker}")
    lines += ["", f"Estimated approval cycle: {r.estimated_cycle_days} business day(s)"]
    if r.modifiers_applied:
        lines += ["", "Modifiers applied:"] + [f"  * {m}" for m in r.modifiers_applied]
    lines.append("")
    lines += [f"note: {n}" for n in r.notes]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Route a proposed discount to named approvers.")
    parser.add_argument("--input", help="Path to the discount request JSON.")
    parser.add_argument("--profile", default="saas", choices=list(PROFILES))
    parser.add_argument("--policy", help="Path to the approval policy JSON (names, bands).")
    parser.add_argument("--output", default="human", choices=["human", "json"])
    parser.add_argument("--sample", action="store_true", help="Use the embedded sample request.")
    args = parser.parse_args(argv)

    if args.sample:
        deal = SAMPLE_INPUT
    elif args.input:
        deal = json.loads(Path(args.input).read_text(encoding="utf-8"))
    else:
        parser.print_help()
        return 0

    result = route_discount(deal, args.profile, load_policy(args.policy))
    if args.output == "json":
        print(json.dumps(asdict(result), indent=2))
    else:
        print(render_human(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
