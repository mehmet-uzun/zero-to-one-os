#!/usr/bin/env python3
"""Org health scorer: eight dimensions, 1-10 scores, traffic lights, cascade risk.

Thresholds and stage weights live in an editable profile file (assets/health-profiles.json),
not in this script. Missing metrics are excluded from the score and listed as [data needed].

Input (JSON):
  {"company": "Acme", "stage": "growth",
   "values": {"financial": {"runway": 14, "burn_multiple": 1.6}, "people": {"attrition": 24}},
   "trends": {"people": "declining"}}

Usage:
  python3 health_scorer.py --metrics metrics.json [--profile assets/health-profiles.json] [--json]
  python3 health_scorer.py --sample
Standard library only; local files only; no network; symlink inputs rejected; 2 MB input cap.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

MAX_BYTES = 2 * 1024 * 1024
DEFAULT_PROFILE = Path(__file__).resolve().parent.parent / "assets" / "health-profiles.json"
SAMPLE = {"company": "Acme", "stage": "growth",
          "values": {"financial": {"runway": 14, "burn_multiple": 1.6, "gross_margin": 72},
                     "revenue": {"nrr": 104, "pipeline_coverage": 1.8},
                     "people": {"attrition": 24, "enps": 12}},
          "trends": {"people": "declining", "financial": "stable"}}
# A red dimension lists the dimensions that tend to degrade next, in order.
CASCADE = {"financial": ["people", "engineering", "product"], "revenue": ["financial", "people", "market"],
           "people": ["engineering", "product", "revenue"], "engineering": ["product", "revenue"],
           "product": ["revenue", "market"], "operations": ["all dimensions, over time"],
           "security": ["revenue", "financial", "people"], "market": ["revenue", "financial"]}
ARROW = {"improving": "up", "stable": "flat", "declining": "down", "unknown": "?"}


def read_json(path_text: str) -> dict:
    path = Path(path_text)
    if path.is_symlink():
        raise ValueError(f"symlink inputs are not allowed: {path}")
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError(f"input missing or larger than {MAX_BYTES} bytes: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in {path}: {exc}") from exc


def metric_score(value, green: float, red: float, higher_is_better: bool):
    """Return a 1-10 score. Green band 7-10, between 4-6, red band 1-3."""
    if value is None:
        return None
    if higher_is_better:
        if value >= green:
            return 7 + 3 * min((value - green) / max(abs(green) * 0.3, 0.01), 1.0)
        if value <= red:
            return max(1.0, 3 - 2 * min((red - value) / max(abs(red) * 0.5, 0.01), 1.0))
        return 5.0 if green == red else 4 + 2 * (value - red) / (green - red)
    if value <= green:
        return 7 + 3 * min((green - value) / max(abs(green) * 0.3, 0.01), 1.0)
    if value >= red:
        return max(1.0, 3 - 2 * min((value - red) / max(abs(red) * 0.5, 0.01), 1.0))
    return 5.0 if green == red else 4 + 2 * (red - value) / (red - green)


def light(score) -> str:
    return "unknown" if score is None else "green" if score >= 7 else "yellow" if score >= 4 else "red"


def evaluate(profile: dict, data: dict) -> dict:
    stage = data.get("stage")
    if stage not in profile["weights"]:
        raise ValueError(f"stage must be one of {sorted(profile['weights'])}")
    dims = {}
    for key, dim in profile["dimensions"].items():
        values = data.get("values", {}).get(key, {})
        scored, missing = [], []
        for m in dim["metrics"]:
            band = dict(m)
            band.update(m.get("stages", {}).get(stage, {}))
            score = metric_score(values.get(m["key"]), band["green"], band["red"], band.get("higher_is_better", True))
            if score is None:
                missing.append(m["name"])
            else:
                scored.append((m["name"], values[m["key"]], m["unit"], score))
        avg = round(sum(s[3] for s in scored) / len(scored), 1) if scored else None
        worst = min(scored, key=lambda s: s[3]) if scored else None
        dims[key] = {"name": dim["name"], "owner": dim["owner"], "score": avg, "light": light(avg),
                     "trend": data.get("trends", {}).get(key, "unknown"), "missing": missing,
                     "worst_metric": {"name": worst[0], "value": worst[1], "unit": worst[2]} if worst else None}
    weights = profile["weights"][stage]
    num = sum(d["score"] * weights.get(k, 0) for k, d in dims.items() if d["score"] is not None)
    den = sum(weights.get(k, 0) for k, d in dims.items() if d["score"] is not None)
    overall = round(num / den, 1) if den else None
    reds = [k for k, d in dims.items() if d["light"] == "red"]
    return {"company": data.get("company", "Company"), "stage": stage, "overall": overall,
            "overall_light": light(overall), "dimensions": dims,
            "cascade_risk": {k: CASCADE.get(k, []) for k in reds}}


def render(r: dict) -> str:
    out = [f"ORG HEALTH: {r['company']}  stage: {r['stage']}  overall: {r['overall']}/10 ({r['overall_light']})", ""]
    for key, d in r["dimensions"].items():
        score = "[data needed]" if d["score"] is None else f"{d['score']}"
        out.append(f"  {d['name']:<22} {d['light']:<8} {score:<14} trend {ARROW.get(d['trend'], '?'):<5} owner {d['owner']}")
        if d["light"] == "red" and d["worst_metric"]:
            w = d["worst_metric"]
            out.append(f"      worst metric: {w['name']} = {w['value']} {w['unit']}")
    gaps = [(d["name"], d["missing"]) for d in r["dimensions"].values() if d["missing"]]
    if gaps:
        out.append("\nDATA GAPS (excluded from the score, fill for the next cycle)")
        out += [f"  {n}: {', '.join(m)}" for n, m in gaps]
    out.append("\nCASCADE RISK")
    if r["cascade_risk"]:
        out += [f"  {k} is red: watch {', then '.join(v)}" for k, v in r["cascade_risk"].items()]
    else:
        out.append("  no red dimension")
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description="Score organizational health on eight dimensions.")
    parser.add_argument("--metrics", help="metrics JSON file")
    parser.add_argument("--profile", default=str(DEFAULT_PROFILE), help="thresholds and weights JSON")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--sample", action="store_true", help="print example input and exit")
    args = parser.parse_args()
    if args.sample:
        print(json.dumps(SAMPLE, indent=2))
        return 0
    if not args.metrics:
        parser.error("--metrics is required (or use --sample)")
    try:
        result = evaluate(read_json(args.profile), read_json(args.metrics))
    except (ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2) if args.json else render(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
