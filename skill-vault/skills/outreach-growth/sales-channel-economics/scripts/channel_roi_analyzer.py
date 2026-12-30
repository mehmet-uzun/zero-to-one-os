#!/usr/bin/env python3
"""channel_roi_analyzer.py

Per-channel ROI under three lenses:
  - Cash ROI      (year-1 returns / cash invested)
  - LTV ROI       (new + expansion ARR x profile LTV multiplier + retained ARR) / invested
  - Marginal ROI  (return on the next dollar from a diminishing-returns curve
                   returns = a x invested^b; marginal ROI = b x average ROI)

Emits a deterministic verdict per channel: DOUBLE-DOWN / MAINTAIN / DEFUND / EXIT,
the investment level where the next dollar stops paying back (inflection),
the MDF-to-attributable-pipeline ratio when MDF is spent, and keeps
partner-influenced ARR out of the returns.

ROI here is ARR over investment (a revenue view). Multiply by gross margin
for a profit view before comparing with non-revenue investments.

Stdlib only. Deterministic.

Usage:
    python3 channel_roi_analyzer.py --sample
    python3 channel_roi_analyzer.py --input roi.json --profile saas --output markdown
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from typing import Any

# ltv_multiplier = expected LTV / year-1 ARR. spend_elasticity = b in
# returns = a x invested^b (b < 1 means diminishing returns; lower b = faster
# saturation). cash_roi_target = profile bar. These are modelling defaults, not
# measurements: pass "spend_elasticity" per channel, or a "history" of at least
# two {"invested", "returns"} points and b is fitted from your own data.
PROFILES = {
    "saas": {"ltv_multiplier": 3.5, "spend_elasticity": 0.70, "cash_roi_target": 1.0},
    "api": {"ltv_multiplier": 4.5, "spend_elasticity": 0.75, "cash_roi_target": 0.8},
    "enterprise-software": {"ltv_multiplier": 5.0, "spend_elasticity": 0.80, "cash_roi_target": 0.6},
    "marketplace": {"ltv_multiplier": 2.5, "spend_elasticity": 0.60, "cash_roi_target": 1.2},
    "hardware": {"ltv_multiplier": 1.8, "spend_elasticity": 0.55, "cash_roi_target": 1.5},
}

INVESTMENT_KEYS = ("programs", "headcount_cost", "partner_program_cost", "mdf", "tooling", "training")
MDF_RATIO_TARGET = 5.0   # $ attributable pipeline per $1 MDF within 2 quarters
MDF_RATIO_FLOOR = 3.0    # below this the MDF program is undisciplined


def _num(v: Any, default: float = 0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def elasticity(channel: dict, profile_cfg: dict) -> tuple:
    """Spend elasticity b: fitted from history (log-log least squares), given, or the profile default."""
    hist = [h for h in (channel.get("history") or [])
            if _num(h.get("invested")) > 0 and _num(h.get("returns")) > 0]
    if len(hist) >= 2:
        xs = [math.log(_num(h["invested"])) for h in hist]
        ys = [math.log(_num(h["returns"])) for h in hist]
        mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
        sxx = sum((x - mx) ** 2 for x in xs)
        if sxx > 0:
            b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
            return max(0.05, min(b, 1.0)), f"fitted from {len(hist)} history points"
    if channel.get("spend_elasticity") is not None:
        return max(0.05, min(_num(channel["spend_elasticity"]), 1.0)), "given"
    return profile_cfg["spend_elasticity"], "profile default (assumption)"


def compute_channel_roi(channel: dict, profile_cfg: dict) -> dict:
    name = channel.get("channel", "unnamed")
    inv = channel.get("investment_ttm", {}) or {}
    ret = channel.get("returns_ttm", {}) or {}

    invested = sum(_num(inv.get(k)) for k in INVESTMENT_KEYS)
    new_arr = _num(ret.get("new_arr"))
    exp_arr = _num(ret.get("expansion_arr"))
    retained_arr = _num(ret.get("retained_arr_attributable"))
    influenced_arr = _num(ret.get("influenced_arr"))
    returns_y1 = new_arr + exp_arr + retained_arr

    if invested <= 0:
        return {"channel": name, "error": "investment_ttm sum must be > 0"}

    cash_roi = returns_y1 / invested
    ltv_returns = (new_arr + exp_arr) * profile_cfg["ltv_multiplier"] + retained_arr
    ltv_roi = ltv_returns / invested

    b, b_source = elasticity(channel, profile_cfg)
    marginal_roi = b * cash_roi
    if b >= 1.0:
        inflection_invested = None  # no diminishing returns in the observed range
    elif marginal_roi > 0:
        # marginal ROI at spend I is b * a * I^(b-1); it equals 1.0 at I0 * (b * cash_roi)^(1 / (1 - b))
        inflection_invested = invested * (marginal_roi ** (1.0 / (1.0 - b)))
    else:
        inflection_invested = 0.0

    target = profile_cfg["cash_roi_target"]
    if cash_roi >= target * 1.5 and ltv_roi >= 3.0 and marginal_roi >= 1.0:
        verdict = "DOUBLE-DOWN"
        rationale = ("Cash ROI >= 1.5x the profile target, LTV ROI >= 3.0x and marginal ROI >= 1.0: "
                     "the next dollar still returns more than it costs. Invest more, up to the inflection.")
    elif cash_roi >= target and ltv_roi >= 2.0:
        verdict = "MAINTAIN"
        rationale = ("Cash ROI meets the target and LTV ROI >= 2.0x. Hold investment; check marginal ROI "
                     "before increasing.")
    elif cash_roi >= target * 0.5 or ltv_roi >= 1.5:
        verdict = "DEFUND"
        rationale = ("Cash ROI below target; LTV ROI does not justify current spend. Cut investment 30-50% "
                     "and reassess in 2 quarters.")
    else:
        verdict = "EXIT"
        rationale = ("Cash ROI and LTV ROI both below the floor: the channel destroys value at current load. "
                     "Exit or restructure the program.")

    flags = []
    mdf = _num(inv.get("mdf"))
    mdf_ratio = None
    if mdf > 0:
        pipe = ret.get("mdf_attributable_pipeline")
        if pipe is None:
            flags.append("MDF spent with no attributable pipeline recorded: treat it as an untracked discount "
                         "extension until attribution exists.")
        else:
            mdf_ratio = _num(pipe) / mdf
            if mdf_ratio < MDF_RATIO_FLOOR:
                flags.append(f"MDF returns {mdf_ratio:.1f}x attributable pipeline (< {MDF_RATIO_FLOOR:.0f}x): "
                             "undisciplined; require pipeline commitments before disbursing.")
            elif mdf_ratio < MDF_RATIO_TARGET:
                flags.append(f"MDF returns {mdf_ratio:.1f}x attributable pipeline (target >= {MDF_RATIO_TARGET:.0f}x).")
    if influenced_arr > 0:
        flags.append(f"${influenced_arr:,.0f} influenced (not sourced) ARR excluded from returns.")

    return {
        "channel": name,
        "invested_ttm": round(invested, 2),
        "returns_y1": round(returns_y1, 2),
        "influenced_arr_excluded": round(influenced_arr, 2),
        "cash_roi": round(cash_roi, 3),
        "ltv_roi": round(ltv_roi, 3),
        "marginal_roi": round(marginal_roi, 3),
        "inflection_invested": round(inflection_invested, 2) if inflection_invested is not None else None,
        "spend_elasticity": round(b, 3),
        "elasticity_source": b_source,
        "mdf_pipeline_ratio": round(mdf_ratio, 2) if mdf_ratio is not None else None,
        "verdict": verdict,
        "rationale": rationale,
        "flags": flags,
        "profile_target_cash_roi": target,
    }


def inflection_txt(r: dict) -> str:
    if r["inflection_invested"] is None:
        return "not reached"
    return f"${r['inflection_invested']:,.0f}"


def render_markdown(results: list, profile: str) -> str:
    lines = [
        f"# Channel ROI analysis (profile: `{profile}`)",
        "",
        "| Channel | Invested | Returns Y1 | Cash ROI | LTV ROI | Marginal ROI | Inflection | Verdict |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for r in results:
        if "error" in r:
            lines.append(f"| {r['channel']} | - | - | - | - | - | - | ERROR: {r['error']} |")
            continue
        lines.append(
            f"| {r['channel']} | ${r['invested_ttm']:,.0f} | ${r['returns_y1']:,.0f} | "
            f"{r['cash_roi']:.2f}x | {r['ltv_roi']:.2f}x | {r['marginal_roi']:.2f}x | "
            f"{inflection_txt(r)} | **{r['verdict']}** |"
        )
    lines += ["", "## Verdict rationale"]
    for r in results:
        if "error" in r:
            continue
        lines += [f"### {r['channel']}: {r['verdict']}", r["rationale"],
                  f"- Spend elasticity {r['spend_elasticity']} ({r['elasticity_source']})."]
        lines += [f"- {f}" for f in r["flags"]]
        lines.append("")
    lines += [
        "## Definitions",
        "- **Cash ROI** = year-1 returns (new + expansion + retained ARR attributable to the channel) / invested.",
        "- **LTV ROI** = (new + expansion ARR x profile LTV multiplier + retained ARR) / invested.",
        "- **Marginal ROI** = ROI on the next dollar = spend elasticity b x cash ROI, from returns = a x invested^b. "
        "b comes from the channel's own history when given (2+ spend/return points), otherwise from the profile "
        "default, which is an assumption.",
        "- **Inflection** = invested level where marginal ROI reaches 1.0 = invested x (b x cash ROI)^(1 / (1 - b)). "
        "Below current spend means the channel is already past the point where the next dollar pays back.",
        "- ROI is revenue over investment; multiply by gross margin for a profit view.",
    ]
    return "\n".join(lines)


SAMPLE = {
    "profile": "saas",
    "channels": [
        {
            "channel": "direct",
            "investment_ttm": {"programs": 200_000, "headcount_cost": 1_600_000, "partner_program_cost": 0,
                               "mdf": 0, "tooling": 80_000, "training": 60_000},
            "returns_ttm": {"new_arr": 3_800_000, "expansion_arr": 900_000, "retained_arr_attributable": 2_400_000},
            "history": [{"invested": 1_200_000, "returns": 5_000_000}, {"invested": 1_550_000, "returns": 6_100_000},
                        {"invested": 1_940_000, "returns": 7_100_000}],
        },
        {
            "channel": "partner-led",
            "investment_ttm": {"programs": 150_000, "headcount_cost": 360_000, "partner_program_cost": 280_000,
                               "mdf": 120_000, "tooling": 30_000, "training": 80_000},
            "returns_ttm": {"new_arr": 1_400_000, "expansion_arr": 200_000, "retained_arr_attributable": 900_000,
                            "influenced_arr": 600_000, "mdf_attributable_pipeline": 420_000},
        },
        {
            "channel": "marketplace",
            "investment_ttm": {"programs": 60_000, "headcount_cost": 120_000, "partner_program_cost": 0,
                               "mdf": 0, "tooling": 40_000, "training": 0},
            "returns_ttm": {"new_arr": 200_000, "expansion_arr": 40_000, "retained_arr_attributable": 80_000},
        },
    ],
}


def main() -> int:
    ap = argparse.ArgumentParser(description="Three-lens channel ROI with verdicts")
    ap.add_argument("--input", help="Path to JSON input file")
    ap.add_argument("--output", choices=["json", "markdown"], default="markdown")
    ap.add_argument("--profile", choices=list(PROFILES.keys()), default=None,
                    help="Industry profile (LTV multiplier, spend elasticity, cash ROI target); "
                         "overrides the input file's 'profile' (default saas)")
    ap.add_argument("--sample", action="store_true")
    args = ap.parse_args()

    if args.sample:
        payload = SAMPLE
    elif args.input:
        with open(args.input, encoding="utf-8") as f:
            payload = json.load(f)
    else:
        ap.print_help()
        return 0

    profile = args.profile or payload.get("profile") or "saas"
    if profile not in PROFILES:
        print(f"Unknown profile: {profile}", file=sys.stderr)
        return 2
    channels = payload.get("channels", [])
    if not channels and "channel" in payload:
        channels = [payload]

    results = [compute_channel_roi(c, PROFILES[profile]) for c in channels]
    if args.output == "json":
        print(json.dumps({"profile": profile, "results": results}, indent=2))
    else:
        print(render_markdown(results, profile))
    return 0


if __name__ == "__main__":
    sys.exit(main())
