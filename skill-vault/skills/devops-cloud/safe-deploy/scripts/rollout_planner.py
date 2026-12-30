#!/usr/bin/env python3
"""Plan a staged rollout with abort criteria per phase.

Strategies:
  ring     1 -> 5 -> 25 -> 50 -> 100 %, spread over --duration-days   (risky feature launch)
  linear   equal daily steps to --target-percent                         (medium risk)
  log      fast early, slow tail                                         (low risk)
  cohort   internal -> beta -> free -> paid -> all                       (entitlement-aware)
  canary   1 -> 5 -> 10 -> 25 -> 50 -> 100 % of traffic, --bake-minutes per step (deploy canary)

Each phase carries the abort criteria (--abort-if, or a strategy default) and a
note when it lands on a weekend or puts 100% on a Friday.

Usage:
  python3 rollout_planner.py --strategy ring --population 100000 --duration-days 14
  python3 rollout_planner.py --strategy canary --bake-minutes 15 --abort-if "fast burn alert fires OR 5xx > stable + 0.1pp"
  python3 rollout_planner.py --strategy linear --target-percent 50 --duration-days 5 --start-date 2026-10-05 --format json
Exit: 0 ok, 2 bad input.
"""
import argparse
import json
import math
import sys
from datetime import datetime, timedelta, timezone

RING = [1, 5, 25, 50, 100]
CANARY = [1, 5, 10, 25, 50, 100]
COHORTS = ["internal", "beta", "free", "paid", "all"]
DEFAULT_ABORT = "5xx rate > baseline + 1pp OR p99 latency > baseline x 1.2 OR business metric < baseline x 0.95"
CANARY_ABORT = "canary 5xx rate > stable + 0.1pp OR canary p99 > stable x 1.10 OR metric query returns no data twice (inconclusive = stop)"


def percents(strategy, target, days):
    if strategy == "ring":
        stops = [p for p in RING if p < target] + [target]
    elif strategy == "canary":
        stops = [p for p in CANARY if p < target] + [target]
    elif strategy == "linear":
        n = max(days, 1)
        stops = [round(target * (i + 1) / n, 2) for i in range(n)]
    elif strategy == "log":
        n = max(days, 1)
        stops = [round(target * math.log1p(i + 1) / math.log1p(n), 2) for i in range(n)]
    elif strategy == "cohort":
        stops = [round(target * (i + 1) / len(COHORTS), 2) for i in range(len(COHORTS))]
    else:
        raise ValueError(strategy)
    out = []
    for p in stops:
        if p not in out:
            out.append(p)
    return out


def calendar_note(when, pct):
    notes = []
    if when.weekday() >= 5:
        notes.append("weekend: needs explicit owner approval and on-call coverage")
    if when.weekday() == 4 and pct >= 100:
        notes.append("100% on a Friday: move to Monday")
    return "; ".join(notes)


def build(args):
    start = datetime.fromisoformat(args.start_date).replace(tzinfo=timezone.utc) if args.start_date else datetime.now(timezone.utc)
    stops = percents(args.strategy, args.target_percent, args.duration_days)
    rows = []
    if args.strategy == "canary":
        for i, pct in enumerate(stops):
            rows.append({
                "phase": i + 1,
                "at": f"T+{i * args.bake_minutes}m",
                "percent": pct,
                "users": int(args.population * pct / 100) if args.population else None,
                "cohort": None,
                "hold": f"{args.bake_minutes} min minimum" if pct < 100 else "watch 5m / 15m / 1h / next day",
                "abort_if": args.abort_if or CANARY_ABORT,
                "note": "",
            })
        return rows
    interval = max(1, args.duration_days // max(len(stops) - 1, 1))
    for i, pct in enumerate(stops):
        when = start + timedelta(days=i * interval)
        rows.append({
            "phase": i + 1,
            "at": when.date().isoformat(),
            "percent": pct,
            "users": int(args.population * pct / 100) if args.population else None,
            "cohort": COHORTS[min(i, len(COHORTS) - 1)] if args.strategy == "cohort" else None,
            "hold": f"{interval * 24}h minimum; off-hours do not count" if pct < 100 else "7 days at 100% before removing the flag",
            "abort_if": args.abort_if or DEFAULT_ABORT,
            "note": calendar_note(when, pct),
        })
    return rows


def render(rows, args):
    print(f"# Rollout plan: strategy={args.strategy}, target={args.target_percent}%")
    print("")
    print("Advance only when every abort criterion is clear for the whole hold; on a breach set the flag or traffic back to the previous step (or 0%) and investigate.")
    print("")
    print("| Phase | When | Percent | Users | Cohort | Hold | Abort if | Note |")
    print("|---|---|---|---|---|---|---|---|")
    for r in rows:
        users = f"{r['users']:,}" if r["users"] is not None else "-"
        print(f"| {r['phase']} | {r['at']} | {r['percent']}% | {users} | {r['cohort'] or '-'} | {r['hold']} | {r['abort_if']} | {r['note'] or '-'} |")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--strategy", choices=["ring", "linear", "log", "cohort", "canary"], default="ring")
    ap.add_argument("--population", type=int, default=0, help="users or requests in scope (optional, for counts)")
    ap.add_argument("--target-percent", type=float, default=100)
    ap.add_argument("--duration-days", type=int, default=14)
    ap.add_argument("--bake-minutes", type=int, default=15, help="canary: minimum bake per step")
    ap.add_argument("--start-date", help="YYYY-MM-DD (default: today, UTC)")
    ap.add_argument("--abort-if", help="override abort criteria, e.g. from the SLO burn-rate alert")
    ap.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = ap.parse_args()
    if not 0 < args.target_percent <= 100 or args.population < 0 or args.duration_days < 1 or args.bake_minutes < 1:
        print("ERROR: need 0 < target-percent <= 100, population >= 0, duration-days >= 1, bake-minutes >= 1", file=sys.stderr)
        return 2
    try:
        rows = build(args)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(rows, indent=2))
    else:
        render(rows, args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
