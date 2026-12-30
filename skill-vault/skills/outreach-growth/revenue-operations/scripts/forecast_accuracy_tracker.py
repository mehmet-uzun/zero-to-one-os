#!/usr/bin/env python3
"""forecast_accuracy_tracker.py - Backward-looking forecast accuracy: MAPE, bias,
trend and per-rep / per-segment breakdown.

Stdlib only. Compares what was forecast with what actually closed. It does not
produce a new forecast (that is the revenue-forecast skill's job).

Input JSON:
  {
    "forecast_periods": [
      {"period": "2025-Q1", "forecast": 480000, "actual": 520000}
    ],
    "category_breakdowns": {                 # optional, any dimension
      "by_rep":     [{"category": "Rep A", "forecast": 200000, "actual": 210000}],
      "by_segment": [{"category": "Enterprise", "forecast": 320000, "actual": 310000}]
    }
  }

Metrics:
  MAPE           mean(|actual - forecast| / |actual|) * 100
                 Excellent <10 | Good 10-15 | Fair 15-25 | Poor >25
  weighted MAPE  each period's error weighted by its actual value
  bias           sum(forecast - actual) / sum(actual) * 100; positive = over-forecasting;
                 within +/-5% is well calibrated
  trend          recent-half MAPE minus early-half MAPE: <= -1 point Improving,
                 >= +1 point Declining, otherwise Stable (step counts shown as detail)

Usage:
    python3 forecast_accuracy_tracker.py --sample
    python3 forecast_accuracy_tracker.py --input forecast_history.json --format text
    python3 forecast_accuracy_tracker.py --input forecast_history.json --format json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


SAMPLE_DATA = {
    "forecast_periods": [
        {"period": "2025-Q1", "forecast": 420000, "actual": 445000},
        {"period": "2025-Q2", "forecast": 480000, "actual": 460000},
        {"period": "2025-Q3", "forecast": 510000, "actual": 525000},
        {"period": "2025-Q4", "forecast": 550000, "actual": 510000},
        {"period": "2026-Q1", "forecast": 520000, "actual": 540000},
        {"period": "2026-Q2", "forecast": 580000, "actual": 560000},
    ],
    "category_breakdowns": {
        "by_rep": [
            {"category": "Rep A", "forecast": 210000, "actual": 225000},
            {"category": "Rep B", "forecast": 185000, "actual": 160000},
            {"category": "Rep C", "forecast": 125000, "actual": 135000},
            {"category": "Rep D", "forecast": 60000, "actual": 40000},
        ],
        "by_segment": [
            {"category": "Enterprise", "forecast": 320000, "actual": 310000},
            {"category": "Mid-Market", "forecast": 180000, "actual": 175000},
            {"category": "SMB", "forecast": 80000, "actual": 75000},
        ],
    },
}


def safe_divide(n: float, d: float, default: float = 0.0) -> float:
    return default if d == 0 else n / d


def mape(rows: list[dict]) -> float:
    errs = [abs(r["actual"] - r["forecast"]) / abs(r["actual"]) for r in rows if r["actual"] != 0]
    return safe_divide(sum(errs), len(errs)) * 100


def weighted_mape(rows: list[dict]) -> float:
    total = sum(abs(r["actual"]) for r in rows)
    if total == 0:
        return 0.0
    return sum((abs(r["actual"]) / total) * (abs(r["actual"] - r["forecast"]) / abs(r["actual"]))
               for r in rows if r["actual"] != 0) * 100


def rating(m: float) -> dict[str, str]:
    if m < 10:
        return {"rating": "Excellent", "description": "Highly predictable, data-driven process"}
    if m < 15:
        return {"rating": "Good", "description": "Reliable, minor variance"}
    if m < 25:
        return {"rating": "Fair", "description": "Needs process improvement"}
    return {"rating": "Poor", "description": "Significant forecasting methodology gaps"}


def bias(rows: list[dict]) -> dict[str, Any]:
    if not rows:
        return {"direction": "None", "bias_pct": 0.0, "avg_bias_amount": 0.0,
                "over_forecast_count": 0, "under_forecast_count": 0, "exact_count": 0, "bias_ratio": 0.0}
    diffs = [r["forecast"] - r["actual"] for r in rows]
    over = sum(1 for d in diffs if d > 0)
    under = sum(1 for d in diffs if d < 0)
    direction = "Over-forecasting" if over > under else "Under-forecasting" if under > over else "Balanced"
    return {
        "direction": direction,
        "avg_bias_amount": round(sum(diffs) / len(diffs), 2),
        "bias_pct": round(safe_divide(sum(diffs), sum(r["actual"] for r in rows)) * 100, 1),
        "over_forecast_count": over,
        "under_forecast_count": under,
        "exact_count": len(diffs) - over - under,
        "bias_ratio": round(safe_divide(over, over + under), 2),
    }


def trend(rows: list[dict]) -> dict[str, Any]:
    if len(rows) < 2:
        return {"trend": "Insufficient data", "period_errors": [], "improving_periods": 0,
                "declining_periods": 0}
    errors = []
    for r in rows:
        e = abs(r["actual"] - r["forecast"]) / abs(r["actual"]) * 100 if r["actual"] else 0.0
        errors.append({"period": r.get("period", "?"), "error_pct": round(e, 1),
                       "forecast": r["forecast"], "actual": r["actual"]})
    improving = sum(1 for a, b in zip(errors, errors[1:]) if b["error_pct"] < a["error_pct"])
    declining = sum(1 for a, b in zip(errors, errors[1:]) if b["error_pct"] > a["error_pct"])
    mid = len(rows) // 2
    early, recent = mape(rows[:mid]), mape(rows[mid:])
    change = recent - early
    return {
        "trend": "Improving" if change <= -1.0 else "Declining" if change >= 1.0 else "Stable",
        "period_errors": errors,
        "improving_periods": improving,
        "declining_periods": declining,
        "early_mape": round(early, 1),
        "recent_mape": round(recent, 1),
        "mape_change": round(change, 1),
    }


def categories(breakdowns: dict) -> dict[str, Any]:
    out = {}
    for name, entries in breakdowns.items():
        rows = []
        for e in entries:
            err = abs(e["actual"] - e["forecast"]) / abs(e["actual"]) * 100 if e["actual"] else 0.0
            diff = e["forecast"] - e["actual"]
            rows.append({"category": e["category"], "forecast": e["forecast"], "actual": e["actual"],
                         "error_pct": round(err, 1),
                         "bias": "Over" if diff > 0 else "Under" if diff < 0 else "Exact",
                         "variance": round(diff, 2), "rating": rating(err)["rating"]})
        rows.sort(key=lambda x: x["error_pct"], reverse=True)
        m = mape(entries)
        out[name] = {"entries": rows, "overall_mape": round(m, 1), "overall_rating": rating(m)["rating"]}
    return out


def recommendations(m: float, b: dict, t: dict, cats: dict) -> list[str]:
    recs = []
    if m > 25:
        recs.append("MAPE above 25%: adopt a structured method (stage-weighted pipeline with "
                    "commit / best case / pipeline categories) and enforce stage exit criteria.")
    elif m > 15:
        recs.append("MAPE above 15%: move to deal-level forecasting with commit / upside / pipeline categories.")
    if b["direction"] == "Over-forecasting" and abs(b["bias_pct"]) > 5:
        recs.append(f"Systematic over-forecasting ({b['bias_pct']}%): tighten qualification and "
                    "stage probabilities; inspect commit deals for evidence.")
    elif b["direction"] == "Under-forecasting" and abs(b["bias_pct"]) > 5:
        recs.append(f"Systematic under-forecasting ({b['bias_pct']}%): review upside deals and "
                    "late-arriving deals; check for sandbagging.")
    if t["trend"] == "Declining":
        recs.append("Accuracy is declining: review the forecasting method and data hygiene.")
    for name, data in cats.items():
        worst = [e["category"] for e in data["entries"] if e["error_pct"] > 25][:3]
        if worst:
            recs.append(f"High error in {name}: {', '.join(worst)}. Coach on forecasting discipline.")
    return recs or ["Forecasting is within tolerance: keep the method and keep monitoring for drift."]


def track(data: dict) -> dict[str, Any]:
    rows = data["forecast_periods"]
    m = mape(rows)
    b, t = bias(rows), trend(rows)
    cats = categories(data.get("category_breakdowns", {}))
    return {"periods_analyzed": len(rows), "mape": round(m, 1), "weighted_mape": round(weighted_mape(rows), 1),
            "accuracy_rating": rating(m), "bias": b, "trend": t, "category_breakdowns": cats,
            "recommendations": recommendations(m, b, t, cats)}


def money(v: float) -> str:
    if abs(v) >= 1_000_000:
        return f"{v / 1_000_000:,.1f}M"
    if abs(v) >= 1_000:
        return f"{v / 1_000:,.1f}K"
    return f"{v:,.0f}"


def render_text(r: dict) -> str:
    b, t = r["bias"], r["trend"]
    L = ["=" * 66, "FORECAST ACCURACY", "=" * 66, "",
         f"MAPE {r['mape']}% | weighted {r['weighted_mape']}% | {r['accuracy_rating']['rating']} "
         f"({r['accuracy_rating']['description']}) | {r['periods_analyzed']} periods", "",
         f"BIAS: {b['direction']} {b['bias_pct']}% (avg {money(b['avg_bias_amount'])}; "
         f"over {b['over_forecast_count']}, under {b['under_forecast_count']}; ratio {b['bias_ratio']})", "",
         f"TREND: {t['trend']}"]
    if t.get("period_errors"):
        L.append(f"  early MAPE {t['early_mape']}% -> recent {t['recent_mape']}% ({t['mape_change']:+.1f})")
        for pe in t["period_errors"]:
            L.append(f"  {pe['period']:10s} forecast {money(pe['forecast']):>8s} actual "
                     f"{money(pe['actual']):>8s} error {pe['error_pct']}%")
    for name, cd in r["category_breakdowns"].items():
        L += ["", f"{name.upper()} (MAPE {cd['overall_mape']}%, {cd['overall_rating']})"]
        for e in cd["entries"]:
            L.append(f"  {e['category']:16s} error {e['error_pct']:5.1f}%  bias {e['bias']:5s}  {e['rating']}")
    L += ["", "RECOMMENDATIONS"] + [f"  {i}. {x}" for i, x in enumerate(r["recommendations"], 1)]
    L += ["", "=" * 66]
    return "\n".join(L)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Measure forecast accuracy and bias.")
    parser.add_argument("--input", help="Path to the forecast history JSON.")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--sample", action="store_true", help="Use the embedded synthetic history.")
    args = parser.parse_args(argv)

    if args.sample:
        data = SAMPLE_DATA
    elif args.input:
        try:
            data = json.loads(Path(args.input).read_text(encoding="utf-8"))
        except FileNotFoundError:
            print(f"ERROR: file not found: {args.input}", file=sys.stderr)
            return 1
        except json.JSONDecodeError as e:
            print(f"ERROR: invalid JSON in {args.input}: {e}", file=sys.stderr)
            return 1
    else:
        parser.print_help()
        return 0

    if "forecast_periods" not in data:
        print("ERROR: missing required field 'forecast_periods'", file=sys.stderr)
        return 1
    result = track(data)
    print(json.dumps(result, indent=2) if args.format == "json" else render_text(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
