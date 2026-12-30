#!/usr/bin/env python3
"""saturation_planner.py: method-based sample guidance with an explicit confidence label.

Stdlib only, deterministic, no network. Never claims a prevalence rate from a small-n
usability test. Methods:
  usability            problems found = 1 - (1 - p)^n; ~5 per segment at p=0.31 reaches ~85%
  thematic             ~12 interviews per homogeneous group (more when stakes or heterogeneity are high)
  evaluative-coverage  expected problem coverage for a given n and detection rate
  survey               quantitative sample size from confidence, margin of error and expected
                       proportion, with finite-population correction and per-segment floors

Usage:
    python3 saturation_planner.py --sample
    python3 saturation_planner.py --method usability --segments 2
    python3 saturation_planner.py --method thematic --segments 3 --stakes-high
    python3 saturation_planner.py --method survey --population 4000 --margin 0.05 --segments 3
"""
from __future__ import annotations

import argparse
import json
import math
import sys

METHODS = ["usability", "thematic", "evaluative-coverage", "survey"]
Z = {0.80: 1.282, 0.90: 1.645, 0.95: 1.960, 0.99: 2.576}


def usability_plan(segments, p, target):
    if not 0.0 < p < 1.0 or not 0.0 < target < 1.0:
        raise ValueError("detection-rate and target-coverage must be in (0,1).")
    n = math.ceil(math.log(1 - target) / math.log(1 - p))
    return {"method": "usability", "per_problem_detection_rate": p, "target_coverage": target,
            "n_per_segment": n, "segments": segments, "total_participants": n * segments,
            "coverage_at_5_per_segment": round(1 - (1 - p) ** 5, 3),
            "confidence": "MODERATE" if n >= 5 else "LOW",
            "limits": "Usability tests surface problems, not prevalence. Never report percentages from a small test."}


def thematic_plan(segments, stakes_high):
    n = 15 if stakes_high else 12
    return {"method": "thematic", "n_per_segment": n, "segments": segments, "total_participants": n * segments,
            "confidence": "MODERATE-HIGH",
            "limits": "Saturation is observed, not guaranteed: track the new-theme rate per interview and stop when it "
                      "flattens. Basic themes usually appear by ~6; heterogeneous or high-stakes work needs more."}


def coverage_plan(segments, n, p):
    cov = 1 - (1 - p) ** n
    return {"method": "evaluative-coverage", "per_problem_detection_rate": p, "n_per_segment": n,
            "segments": segments, "expected_problem_coverage": round(cov, 3),
            "confidence": "MODERATE" if cov >= 0.8 else "LOW",
            "limits": "Coverage holds for the assumed detection rate; rarer problems need more participants."}


def survey_plan(segments, population, confidence, margin, proportion):
    if confidence not in Z:
        raise ValueError(f"confidence must be one of {sorted(Z)}.")
    if not 0.0 < margin < 0.5 or not 0.0 < proportion < 1.0:
        raise ValueError("margin must be in (0,0.5); proportion in (0,1).")
    z = Z[confidence]
    n0 = (z ** 2) * proportion * (1 - proportion) / (margin ** 2)
    n = math.ceil(n0 / (1 + (n0 - 1) / population)) if population else math.ceil(n0)
    return {"method": "survey", "confidence_level": confidence, "margin_of_error": margin,
            "expected_proportion": proportion, "population": population or "unbounded",
            "n_overall": n, "n_per_reported_segment": n, "segments": segments,
            "total_if_each_segment_reported_alone": n * segments,
            "confidence": "MODERATE-HIGH",
            "limits": "A survey sized for the whole sample is not sized for each reported segment: each segment you "
                      "report needs its own n (or report it as directional only). Response bias is not fixed by n; "
                      "inflate invitations by the expected response rate."}


def plan(a):
    if a.method == "usability":
        out = usability_plan(a.segments, a.detection_rate, a.target_coverage)
    elif a.method == "thematic":
        out = thematic_plan(a.segments, a.stakes_high)
    elif a.method == "evaluative-coverage":
        out = coverage_plan(a.segments, a.n_per_segment, a.detection_rate)
    else:
        out = survey_plan(a.segments, a.population, a.confidence, a.margin, a.proportion)
    out["disclaimer"] = "Method-based guidance with an explicit confidence label, not a power calculation."
    return out


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Method-based sample guidance with confidence.")
    p.add_argument("--method", choices=METHODS, default="usability")
    p.add_argument("--segments", type=int, default=1)
    p.add_argument("--detection-rate", type=float, default=0.31)
    p.add_argument("--target-coverage", type=float, default=0.85)
    p.add_argument("--stakes-high", action="store_true")
    p.add_argument("--n-per-segment", type=int, default=8)
    p.add_argument("--population", type=int, default=0, help="survey: finite population size (0 = unbounded)")
    p.add_argument("--confidence", type=float, default=0.95, help="survey: confidence level")
    p.add_argument("--margin", type=float, default=0.05, help="survey: margin of error")
    p.add_argument("--proportion", type=float, default=0.5, help="survey: expected proportion (0.5 is conservative)")
    p.add_argument("--output", choices=["human", "json"], default="human")
    p.add_argument("--sample", action="store_true", help="run with embedded sample inputs")
    a = p.parse_args(argv)
    if a.sample:
        a.method, a.segments = "usability", 2
    try:
        r = plan(a)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if a.output == "json":
        print(json.dumps(r, indent=2))
    else:
        print(f"Sample plan (method: {r['method']})\n")
        for k, v in r.items():
            if k != "method":
                print(f"  {k:32s}: {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
