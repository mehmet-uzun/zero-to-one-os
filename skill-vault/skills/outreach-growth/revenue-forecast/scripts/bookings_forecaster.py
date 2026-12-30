#!/usr/bin/env python3
"""bookings_forecaster.py - 3-tier bookings forecast (commit / best-case / pipe-only) with an explicit assumption block.

Input: JSON with opportunities (stage, amount, close_date, age_days, last_activity_days),
historical stage win rates over the last 4 and last 12 quarters, the target period and
optionally the quota.

Stage win rate = share of opportunities that reached the stage and later closed-won. It is
applied directly as the close probability of an open opportunity in that stage. Legacy keys
"stage_X_to_Y_pct_last_4q" / "_last_12q" are read as win rates too. Rates may be fractions
(0.32) or percents (32).

Output: three forecast numbers with the conversion rate, data window and weighting choice
disclosed in an assumption block. A forecast without disclosed assumptions cannot be checked;
the assumption block is always printed.

Deterministic. Python 3 standard library only.

Usage:
    python3 bookings_forecaster.py --input intake.json --profile saas --output markdown
    python3 bookings_forecaster.py --sample
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

# Commit-grade stages: opportunities here count toward the commit number
COMMIT_GRADE_STAGES = {"commit", "verbal", "contract_out", "contract-out", "closed_won_pending"}

# Best-case stages: weighted-stage opps that pass the time-to-close probability threshold
BEST_CASE_STAGES = {
    "commit", "verbal", "contract_out", "contract-out", "closed_won_pending",
    "proposal", "negotiation", "demo_completed", "demo-completed",
}

# Industry profile: default stage-conversion priors when historical data is missing per stage
PROFILES: dict[str, dict[str, float]] = {
    "saas": {
        "discovery": 0.35, "demo_completed": 0.55, "proposal": 0.65,
        "negotiation": 0.75, "verbal": 0.85, "commit": 0.92,
    },
    "api": {
        "discovery": 0.45, "demo_completed": 0.60, "proposal": 0.70,
        "negotiation": 0.80, "verbal": 0.88, "commit": 0.94,
    },
    "enterprise-software": {
        "discovery": 0.20, "demo_completed": 0.40, "proposal": 0.55,
        "negotiation": 0.68, "verbal": 0.80, "commit": 0.90,
    },
    "marketplace": {
        "discovery": 0.40, "demo_completed": 0.60, "proposal": 0.68,
        "negotiation": 0.78, "verbal": 0.86, "commit": 0.92,
    },
    "services": {
        "discovery": 0.30, "demo_completed": 0.50, "proposal": 0.62,
        "negotiation": 0.72, "verbal": 0.82, "commit": 0.90,
    },
}

# Weighting: blend last-4Q (recent regime) and last-12Q (long-run prior)
W_LAST_4Q = 0.70
W_LAST_12Q = 0.30

# Stalled-opp rule: opp age > AGE_STALL_MULTIPLIER x median stage age AND no activity for
# STALL_ACTIVITY_DAYS -> contribution x STALL_DOWNWEIGHT in commit (best-case is not penalized)
AGE_STALL_MULTIPLIER = 2.0
STALL_ACTIVITY_DAYS = 45
STALL_DOWNWEIGHT = 0.5

COVERAGE_FLOOR = 3.0          # pipeline / commit (and pipeline / quota when given)
REGIME_CHANGE_PP = 0.10       # last-4Q vs last-12Q win-rate gap that signals a regime change
SANDBAG_RATIO, HOCKEY_RATIO = 0.5, 0.8   # best-case / pipe-only bounds


@dataclass
class StageConversion:
    stage: str
    rate: float
    window: str  # "blended", "last_4q", "last_12q", or "profile_prior"
    rationale: str = ""


@dataclass
class OppContribution:
    opp_id: str
    stage: str
    amount: float
    conversion: float
    time_to_close_prob: float
    stalled: bool
    contribution_commit: float
    contribution_best_case: float
    contribution_pipe_only: float


@dataclass
class ForecastResult:
    commit: float
    best_case: float
    pipe_only: float
    pipeline_coverage_ratio: float
    pipeline_risk_pct: float  # variance between commit and pipe-only
    assumptions: dict[str, Any]
    stage_conversions: list[StageConversion]
    opp_contributions: list[OppContribution]
    warnings: list[str] = field(default_factory=list)


def parse_date(s: str | None) -> date | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(str(s)).date()
    except ValueError:
        return None


def _rate(v: Any) -> float | None:
    if v is None:
        return None
    v = float(v)
    return v / 100.0 if v > 1 else v


def windows(hist: dict[str, Any]) -> tuple[dict, dict]:
    last4 = hist.get("stage_win_rate_last_4q") or hist.get("stage_X_to_Y_pct_last_4q") or {}
    last12 = hist.get("stage_win_rate_last_12q") or hist.get("stage_X_to_Y_pct_last_12q") or {}
    return ({str(k).lower(): _rate(v) for k, v in last4.items()},
            {str(k).lower(): _rate(v) for k, v in last12.items()})


def blend_conversion(
    stage: str,
    hist: dict[str, Any],
    profile: str,
) -> StageConversion:
    """Return the blended win rate for a stage with the window disclosed."""
    last4, last12 = windows(hist)
    r4 = last4.get(stage)
    r12 = last12.get(stage)

    if r4 is not None and r12 is not None:
        rate = W_LAST_4Q * float(r4) + W_LAST_12Q * float(r12)
        return StageConversion(
            stage=stage,
            rate=rate,
            window="blended",
            rationale=f"Blended {W_LAST_4Q:.0%} last-4Q ({r4:.2%}) + {W_LAST_12Q:.0%} last-12Q ({r12:.2%}).",
        )
    if r4 is not None:
        return StageConversion(
            stage=stage,
            rate=float(r4),
            window="last_4q",
            rationale=f"Only last-4Q available ({r4:.2%}); no last-12Q data.",
        )
    if r12 is not None:
        return StageConversion(
            stage=stage,
            rate=float(r12),
            window="last_12q",
            rationale=f"Only last-12Q available ({r12:.2%}); no last-4Q data.",
        )
    prior = PROFILES.get(profile, PROFILES["saas"]).get(stage)
    if prior is not None:
        return StageConversion(
            stage=stage,
            rate=prior,
            window="profile_prior",
            rationale=f"No historical data; using '{profile}' profile prior ({prior:.2%}).",
        )
    return StageConversion(
        stage=stage,
        rate=0.20,
        window="fallback",
        rationale="No historical data, no profile prior; using conservative 20% fallback.",
    )


def time_to_close_probability(
    close_date: date | None,
    target_start: date | None,
    target_end: date | None,
    age_days: int,
) -> float:
    """Probability that the opp closes within the target window.

    Step heuristic: 1.0 inside the window, 0.7 up to 30 days after it, 0.5 up to 60, 0.3 up to 90,
    0.15 beyond; 0.4 when the close date is before the window (stale CRM date); 0.5 when unknown.
    """
    if close_date is None or target_end is None:
        return 0.50  # unknown close date: coin flip
    if (target_start is None or target_start <= close_date) and close_date <= target_end:
        return 1.0
    if target_start is not None and close_date < target_start:
        return 0.40  # close date already past: CRM hygiene issue
    days_late = (close_date - target_end).days
    if days_late <= 30:
        return 0.70
    if days_late <= 60:
        return 0.50
    if days_late <= 90:
        return 0.30
    return 0.15


def is_stalled(age_days: int, last_activity_days: int, median_stage_age: int) -> bool:
    if median_stage_age <= 0:
        return last_activity_days > 60
    return age_days > AGE_STALL_MULTIPLIER * median_stage_age and last_activity_days > STALL_ACTIVITY_DAYS


def compute_forecast(ctx: dict[str, Any], profile: str) -> ForecastResult:
    opps = ctx.get("opportunities") or []
    hist = ctx.get("historical_conversion") or {}
    target = ctx.get("target_period") or {}

    target_start = parse_date(target.get("start_date"))
    target_end = parse_date(target.get("end_date"))

    # Median stage age for stall detection: historical medians when supplied
    # ("median_stage_age_days"), otherwise the current pipeline as a weaker proxy.
    by_stage_age: dict[str, list[int]] = {}
    for o in opps:
        stage = str(o.get("stage", "")).lower()
        age = int(o.get("age_days") or 0)
        by_stage_age.setdefault(stage, []).append(age)
    median_stage_age = {s: int(statistics.median(ages)) for s, ages in by_stage_age.items() if ages}
    hist_median = {str(k).lower(): int(v) for k, v in (ctx.get("median_stage_age_days") or {}).items()}
    median_source = "historical median_stage_age_days" if hist_median else "current pipeline (proxy)"
    median_stage_age.update(hist_median)

    # Resolve conversion per unique stage encountered
    unique_stages = sorted({str(o.get("stage", "")).lower() for o in opps})
    stage_conversions = [blend_conversion(s, hist, profile) for s in unique_stages]
    sc_map = {sc.stage: sc for sc in stage_conversions}

    soft_floor = {str(x).lower() for x in (ctx.get("soft_floor_stages") or [])}
    commit_stages = COMMIT_GRADE_STAGES - soft_floor

    commit_total = 0.0
    best_case_total = 0.0
    pipe_only_total = 0.0
    contributions: list[OppContribution] = []
    warnings: list[str] = []

    for o in opps:
        opp_id = str(o.get("opp_id") or o.get("id") or "?")
        stage = str(o.get("stage", "")).lower()
        amount = float(o.get("amount") or 0)
        close_date = parse_date(o.get("close_date"))
        age_days = int(o.get("age_days") or 0)
        last_activity_days = int(o.get("last_activity_days") or 0)

        sc = sc_map.get(stage)
        rate = sc.rate if sc else 0.20
        ttc = time_to_close_probability(close_date, target_start, target_end, age_days)
        median_age = median_stage_age.get(stage, 0)
        stalled = is_stalled(age_days, last_activity_days, median_age)
        stall_mult = STALL_DOWNWEIGHT if stalled else 1.0

        # Commit: commit-grade stages only, full rate x ttc x stall
        contrib_commit = 0.0
        if stage in commit_stages:
            contrib_commit = amount * rate * ttc * stall_mult

        # Best-case: best-case stages, rate x ttc (no stall penalty applied to best-case)
        contrib_best = 0.0
        if stage in BEST_CASE_STAGES:
            contrib_best = amount * rate * ttc

        # Pipe-only: all opps regardless of stage, weighted only by conversion (no ttc, no stall)
        contrib_pipe = amount * rate

        commit_total += contrib_commit
        best_case_total += contrib_best
        pipe_only_total += contrib_pipe

        contributions.append(OppContribution(
            opp_id=opp_id, stage=stage, amount=amount, conversion=rate,
            time_to_close_prob=ttc, stalled=stalled,
            contribution_commit=contrib_commit,
            contribution_best_case=contrib_best,
            contribution_pipe_only=contrib_pipe,
        ))

    # Pipeline coverage = total open pipeline $ / commit (and / quota when given)
    total_pipeline = sum(float(o.get("amount") or 0) for o in opps)
    coverage = (total_pipeline / commit_total) if commit_total > 0 else 0.0
    quota = float(ctx.get("quota") or 0)
    quota_coverage = (total_pipeline / quota) if quota > 0 else None

    if 0 < coverage < COVERAGE_FLOOR:
        warnings.append(
            f"Pipeline coverage is {coverage:.2f}x commit, below the {COVERAGE_FLOOR:.1f}x floor: "
            "the commit is structurally unsupported if a normal share of deals slips."
        )
    if quota_coverage is not None and quota_coverage < COVERAGE_FLOOR:
        warnings.append(
            f"Pipeline covers quota {quota_coverage:.2f}x, below the {COVERAGE_FLOOR:.1f}x floor."
        )

    last4, last12 = windows(hist)
    for st in unique_stages:
        r4, r12 = last4.get(st), last12.get(st)
        if r4 is not None and r12 is not None and abs(r4 - r12) > REGIME_CHANGE_PP:
            warnings.append(
                f"Stage '{st}': last-4Q win rate {r4:.0%} vs last-12Q {r12:.0%} differ by more than "
                f"{REGIME_CHANGE_PP * 100:.0f} pp. Treat as a regime change, not noise; check what changed "
                "before trusting the 70/30 blend."
            )
    stalled = [c.opp_id for c in contributions if c.stalled]
    if stalled:
        warnings.append(f"Stalled opportunities downweighted in commit: {', '.join(stalled)}.")

    pipeline_risk = 0.0
    if pipe_only_total > 0:
        pipeline_risk = (pipe_only_total - commit_total) / pipe_only_total * 100.0

    if best_case_total > 0 and pipe_only_total > 0:
        bc_pipe_ratio = best_case_total / pipe_only_total
        if bc_pipe_ratio < SANDBAG_RATIO:
            warnings.append(
                f"Best-case is {bc_pipe_ratio:.1%} of pipe-only: likely sandbagging (pessimistic rates or "
                "pipeline nobody is working). Decompose before presenting."
            )
        elif bc_pipe_ratio > HOCKEY_RATIO:
            warnings.append(
                f"Best-case is {bc_pipe_ratio:.1%} of pipe-only: likely hockey-sticking (nearly all pipeline "
                "assumed to convert). Find the optimistically weighted stages."
            )

    # Assumption block: always emitted
    assumptions = {
        "rate_definition": "stage win rate (share of opportunities in the stage that later closed-won)",
        "conversion_window_weighting": f"{W_LAST_4Q:.0%} last-4Q + {W_LAST_12Q:.0%} last-12Q (blended)",
        "industry_profile": profile,
        "commit_grade_stages": sorted(commit_stages),
        "soft_floor_stages_excluded_from_commit": sorted(soft_floor) or ["none"],
        "best_case_stages": sorted(BEST_CASE_STAGES),
        "time_to_close_model": ("step function: 1.0 inside window, 0.7 up to 30 days after, 0.5 up to 60, "
                                "0.3 up to 90, 0.15 beyond; 0.4 if the close date is already past; 0.5 if unknown"),
        "median_stage_age_source": median_source,
        "stall_rule": (f"opp age > {AGE_STALL_MULTIPLIER}x median stage age AND last activity > "
                       f"{STALL_ACTIVITY_DAYS} days -> commit contribution x {STALL_DOWNWEIGHT}"),
        "pipeline_coverage": (f"{coverage:.2f}x commit" + (f", {quota_coverage:.2f}x quota" if quota_coverage else "")
                              + f" (floor {COVERAGE_FLOOR:.1f}x)"),
        "stage_conversions_applied": [
            {"stage": sc.stage, "rate": round(sc.rate, 4), "window": sc.window, "rationale": sc.rationale}
            for sc in stage_conversions
        ],
        "data_window_disclosed": True,
        "weighting_choice_disclosed": True,
    }

    return ForecastResult(
        commit=commit_total,
        best_case=best_case_total,
        pipe_only=pipe_only_total,
        pipeline_coverage_ratio=coverage,
        pipeline_risk_pct=pipeline_risk,
        assumptions=assumptions,
        stage_conversions=stage_conversions,
        opp_contributions=contributions,
        warnings=warnings,
    )


def render_markdown(r: ForecastResult, ctx: dict[str, Any], profile: str) -> str:
    L: list[str] = []
    target = ctx.get("target_period") or {}
    L.append("# Bookings Forecast - 3-Tier")
    L.append("")
    L.append(f"**Profile:** `{profile}`  |  **Target period:** {target.get('start_date', '?')} -> {target.get('end_date', '?')}")
    L.append(f"**Opportunities scored:** {len(r.opp_contributions)}")
    L.append("")
    L.append("## Three numbers")
    L.append("")
    L.append(f"| Tier | Amount | Notes |")
    L.append(f"|---|---:|---|")
    L.append(f"| **Commit** | ${r.commit:,.0f} | Commit-grade stages x blended conversion x time-to-close x stall penalty |")
    L.append(f"| **Best-case** | ${r.best_case:,.0f} | Best-case stages x blended conversion x time-to-close |")
    L.append(f"| **Pipe-only** | ${r.pipe_only:,.0f} | All pipeline x blended conversion (no time/stall adjustment) |")
    L.append("")
    L.append(f"**Pipeline-coverage ratio:** {r.pipeline_coverage_ratio:.2f}x (commit-relative)")
    L.append(f"**Pipeline-risk variance:** {r.pipeline_risk_pct:.1f}% (commit-to-pipe gap)")
    L.append("")
    L.append("## Assumption block (always present this with the numbers)")
    L.append("")
    L.append(f"- **Conversion-window weighting:** {r.assumptions['conversion_window_weighting']}")
    L.append(f"- **Industry profile:** `{r.assumptions['industry_profile']}`")
    L.append(f"- **Commit-grade stages:** {', '.join(r.assumptions['commit_grade_stages'])}")
    L.append(f"- **Soft-floor stages excluded from commit:** {', '.join(r.assumptions['soft_floor_stages_excluded_from_commit'])}")
    L.append(f"- **Best-case stages:** {', '.join(r.assumptions['best_case_stages'])}")
    L.append(f"- **Time-to-close model:** {r.assumptions['time_to_close_model']}")
    L.append(f"- **Stall rule:** {r.assumptions['stall_rule']} (median stage age from {r.assumptions['median_stage_age_source']})")
    L.append(f"- **Rate definition:** {r.assumptions['rate_definition']}")
    L.append(f"- **Pipeline coverage:** {r.assumptions['pipeline_coverage']}")
    L.append("")
    L.append("### Stage conversions applied")
    L.append("")
    L.append("| Stage | Rate | Window | Rationale |")
    L.append("|---|---:|---|---|")
    for sc in r.stage_conversions:
        L.append(f"| {sc.stage} | {sc.rate:.2%} | {sc.window} | {sc.rationale} |")
    L.append("")
    if r.warnings:
        L.append("## Warnings")
        for w in r.warnings:
            L.append(f"- {w}")
        L.append("")
    L.append("## Per-opp contributions (top 10 by commit)")
    L.append("")
    top = sorted(r.opp_contributions, key=lambda c: -c.contribution_commit)[:10]
    L.append("| Opp | Stage | Amount | Conv | TTC | Stalled | Commit $ |")
    L.append("|---|---|---:|---:|---:|:---:|---:|")
    for c in top:
        L.append(
            f"| {c.opp_id} | {c.stage} | ${c.amount:,.0f} | {c.conversion:.0%} | "
            f"{c.time_to_close_prob:.0%} | {'Y' if c.stalled else '-'} | ${c.contribution_commit:,.0f} |"
        )
    L.append("")
    L.append("## Next steps")
    L.append("1. Run `cohort_arr_projector.py` to surface leaky cohorts in NRR.")
    L.append("2. Run `funnel_confidence_scorer.py` to score per-stage reliability (CoV).")
    L.append("3. Present commit, best-case and pipe-only together with the assumption block.")
    return "\n".join(L)


def sample_context() -> dict[str, Any]:
    return {
        "opportunities": [
            {"opp_id": "OPP-101", "stage": "commit", "amount": 180000, "close_date": "2026-06-15", "age_days": 45, "last_activity_days": 3},
            {"opp_id": "OPP-102", "stage": "verbal", "amount": 95000, "close_date": "2026-06-22", "age_days": 60, "last_activity_days": 7},
            {"opp_id": "OPP-103", "stage": "verbal", "amount": 220000, "close_date": "2026-08-05", "age_days": 210, "last_activity_days": 55},  # stalled
            {"opp_id": "OPP-104", "stage": "negotiation", "amount": 140000, "close_date": "2026-06-30", "age_days": 90, "last_activity_days": 10},
            {"opp_id": "OPP-105", "stage": "proposal", "amount": 75000, "close_date": "2026-07-15", "age_days": 30, "last_activity_days": 4},
            {"opp_id": "OPP-106", "stage": "proposal", "amount": 250000, "close_date": "2026-09-01", "age_days": 75, "last_activity_days": 12},
            {"opp_id": "OPP-107", "stage": "demo_completed", "amount": 60000, "close_date": "2026-07-30", "age_days": 25, "last_activity_days": 2},
            {"opp_id": "OPP-108", "stage": "discovery", "amount": 110000, "close_date": "2026-08-20", "age_days": 14, "last_activity_days": 5},
            {"opp_id": "OPP-109", "stage": "discovery", "amount": 45000, "close_date": "2026-09-15", "age_days": 8, "last_activity_days": 2},
        ],
        "historical_conversion": {
            "stage_win_rate_last_4q": {
                "discovery": 0.32, "demo_completed": 0.52, "proposal": 0.60,
                "negotiation": 0.72, "verbal": 0.84, "commit": 0.91,
            },
            "stage_win_rate_last_12q": {
                "discovery": 0.38, "demo_completed": 0.58, "proposal": 0.67,
                "negotiation": 0.76, "verbal": 0.87, "commit": 0.93,
            },
        },
        "target_period": {"start_date": "2026-06-01", "end_date": "2026-06-30"},
        "quota": 450000,
        "median_stage_age_days": {
            "discovery": 20, "demo_completed": 25, "proposal": 30,
            "negotiation": 35, "verbal": 45, "commit": 30,
        },
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--input", type=Path, help="Path to forecast-intake JSON.")
    p.add_argument(
        "--profile", default=None, choices=list(PROFILES.keys()),
        help="Industry profile for stage win-rate priors when a stage has no history; "
             "overrides the intake's 'profile' (default saas).",
    )
    p.add_argument("--output", default="markdown", choices=["markdown", "json"], help="Output format.")
    p.add_argument("--sample", action="store_true", help="Run with built-in sample context.")
    args = p.parse_args(argv)

    if args.sample:
        ctx = sample_context()
    elif args.input:
        ctx = json.loads(args.input.read_text())
    else:
        p.error("Provide --input or --sample.")
        return 2

    profile = args.profile or ctx.get("profile") or "saas"
    if profile not in PROFILES:
        p.error(f"Unknown profile in intake: {profile}")
    result = compute_forecast(ctx, profile)
    if args.output == "json":
        out = {
            "profile": profile,
            "commit": round(result.commit, 2),
            "best_case": round(result.best_case, 2),
            "pipe_only": round(result.pipe_only, 2),
            "pipeline_coverage_ratio": round(result.pipeline_coverage_ratio, 3),
            "pipeline_risk_pct": round(result.pipeline_risk_pct, 2),
            "assumptions": result.assumptions,
            "warnings": result.warnings,
            "opp_contributions": [
                {
                    "opp_id": c.opp_id, "stage": c.stage, "amount": c.amount,
                    "conversion": round(c.conversion, 4),
                    "time_to_close_prob": round(c.time_to_close_prob, 3),
                    "stalled": c.stalled,
                    "commit": round(c.contribution_commit, 2),
                    "best_case": round(c.contribution_best_case, 2),
                    "pipe_only": round(c.contribution_pipe_only, 2),
                }
                for c in result.opp_contributions
            ],
        }
        print(json.dumps(out, indent=2))
    else:
        print(render_markdown(result, ctx, profile))
    return 0


if __name__ == "__main__":
    sys.exit(main())
