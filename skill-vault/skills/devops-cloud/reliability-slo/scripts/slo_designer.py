#!/usr/bin/env python3
"""Render a complete SLO definition, refusing to call it live while required fields are missing.

Required before an SLO is live: owner, user journey, precise SLI numerator and
denominator, target, window, and a link to the error budget policy. Missing
items render as `<must define>` and the exit code is 1.

If you pass --measured (the SLI actually achieved over the last 30 days, in %),
the tool warns when the target is above what the system has sustained, and
suggests target = floor(measured x 100) / 100 rounded to a common step.

Usage:
  python3 slo_designer.py --service checkout --sli-type request-success-rate --target 99.9 \
      --owner "checkout on-call" --user-journey "customer completes checkout" --policy-doc docs/slo/policy.md
  python3 slo_designer.py ... --measured 99.93 --format json > slo.json
SLI types: request-success-rate, request-latency, availability-time, data-freshness, correctness
Exit: 0 complete, 1 required fields missing or target above measured, 2 bad input.
"""
import argparse
import json
import math
import re
import sys

SLI_TYPES = {
    "request-success-rate": {
        "question": "Did the request succeed?",
        "good": 'sum(rate(http_requests_total{job="<service>",code!~"5.."}[<w>]))',
        "total": 'sum(rate(http_requests_total{job="<service>"}[<w>]))',
        "notes": "Count 5xx and timeouts as bad; 4xx are client errors except 429 (and 401/403 when the operator caused them). Exclude health checks, bots and synthetic traffic.",
    },
    "request-latency": {
        "question": "Was the response fast enough?",
        "good": 'sum(rate(http_request_duration_seconds_bucket{job="<service>",le="<threshold_s>"}[<w>]))',
        "total": 'sum(rate(http_request_duration_seconds_count{job="<service>"}[<w>]))',
        "notes": "Pick the threshold from 30 days of data (around p95 of normal operation); the bucket boundary must exist in the histogram.",
    },
    "availability-time": {
        "question": "Was the service up?",
        "good": "window_seconds - sum(downtime_seconds)",
        "total": "window_seconds",
        "notes": "Define 'down' precisely: how many consecutive failed probes, from where, per region or global.",
    },
    "data-freshness": {
        "question": "Is the data current?",
        "good": "count(records with age < <threshold>)",
        "total": "count(records)",
        "notes": "Measure age at read time, where users see it.",
    },
    "correctness": {
        "question": "Was the answer correct?",
        "good": "count(outputs verified correct)",
        "total": "count(outputs verified)",
        "notes": "Needs ground truth (labels, reconciliation, sampled audits).",
    },
}
# Only the tool's own placeholders count as missing; real text may contain "<" (e.g. "checkout in < 2 s").
PLACEHOLDER = re.compile(r"<(must define[^>]*|threshold_s|service|w)>")
COMMON_TARGETS = [99.999, 99.99, 99.95, 99.9, 99.5, 99.0, 98.0, 95.0, 90.0]


def suggest_target(measured):
    floor2 = math.floor(measured * 100) / 100
    return next((t for t in COMMON_TARGETS if t <= floor2), floor2)


def build(args):
    meta = SLI_TYPES[args.sli_type]
    bad = (100 - args.target) / 100
    w = f"{args.window_days}d"
    fill = lambda s: s.replace("<service>", args.service).replace("<w>", w).replace(
        "<threshold_s>", str(args.latency_threshold_s) if args.latency_threshold_s else "<threshold_s>")
    slo = {
        "slo_id": f"slo-{args.service}-{args.sli_type}",
        "service": args.service,
        "owner": args.owner or "<must define>",
        "user_journey": args.user_journey or f"<must define: {meta['question']}>",
        "sli": {
            "type": args.sli_type,
            "numerator": args.numerator or fill(meta["good"]),
            "denominator": args.denominator or fill(meta["total"]),
            "notes": meta["notes"],
        },
        "target_percent": args.target,
        "window_days": args.window_days,
        "error_budget": {
            "fraction": round(bad, 10),
            "minutes_per_window": round(bad * args.window_days * 24 * 60, 4),
            "policy_doc": args.policy_doc or "<must define>",
        },
        "alerts": f"python3 scripts/error_budget_calculator.py --target {args.target} --window-days {args.window_days} --format prometheus --service {args.service}",
        "review_cadence": args.review_cadence,
        "measured_30d_percent": args.measured,
    }
    missing = [k for k, v in (("owner", slo["owner"]), ("user_journey", slo["user_journey"]),
                              ("error_budget.policy_doc", slo["error_budget"]["policy_doc"]),
                              ("sli.numerator", slo["sli"]["numerator"]), ("sli.denominator", slo["sli"]["denominator"]))
               if PLACEHOLDER.search(str(v))]
    warnings = []
    if args.measured is not None and args.target > args.measured:
        warnings.append(f"target {args.target}% is above the measured {args.measured}%: the system has not sustained it; "
                        f"start at {suggest_target(args.measured)}% and tighten later")
    if args.measured is None:
        warnings.append("no --measured value: pick the target from 30 days of real SLI data, not from habit")
    return slo, missing, warnings


def render(slo, missing, warnings):
    eb = slo["error_budget"]
    lines = [
        f"# SLO: {slo['slo_id']}",
        "",
        f"- Service: `{slo['service']}`",
        f"- Owner: {slo['owner']}",
        f"- User journey: {slo['user_journey']}",
        f"- Review cadence: {slo['review_cadence']}",
        "",
        "## SLI",
        f"- Type: {slo['sli']['type']}",
        f"- Good events (numerator): `{slo['sli']['numerator']}`",
        f"- Valid events (denominator): `{slo['sli']['denominator']}`",
        f"- Notes: {slo['sli']['notes']}",
        "",
        "## Objective",
        f"- Target: {slo['target_percent']}% over a rolling {slo['window_days']}-day window",
        f"- Error budget: {eb['fraction']} of events, {eb['minutes_per_window']} min of full-outage equivalent per window",
        f"- Error budget policy: {eb['policy_doc']}",
        "",
        "## Alerts",
        f"- `{slo['alerts']}`",
    ]
    if slo["measured_30d_percent"] is not None:
        lines += ["", f"Measured over the last 30 days: {slo['measured_30d_percent']}%"]
    if missing:
        lines += ["", f"NOT LIVE: missing {', '.join(missing)}"]
    for w in warnings:
        lines.append(f"WARNING: {w}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--service", required=True)
    ap.add_argument("--sli-type", required=True, choices=sorted(SLI_TYPES))
    ap.add_argument("--target", type=float, required=True)
    ap.add_argument("--window-days", type=int, default=28)
    ap.add_argument("--owner")
    ap.add_argument("--user-journey")
    ap.add_argument("--numerator", help="override the good-events expression")
    ap.add_argument("--denominator", help="override the valid-events expression")
    ap.add_argument("--latency-threshold-s", type=float, help="request-latency: threshold in seconds (a histogram bucket bound)")
    ap.add_argument("--policy-doc")
    ap.add_argument("--measured", type=float, help="SLI achieved over the last 30 days, percent")
    ap.add_argument("--review-cadence", default="quarterly")
    ap.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = ap.parse_args()
    if not 50 <= args.target < 100 or args.window_days < 1:
        print("ERROR: need 50 <= target < 100 and window-days >= 1", file=sys.stderr)
        return 2
    slo, missing, warnings = build(args)
    if args.format == "json":
        print(json.dumps({**slo, "missing": missing, "warnings": warnings}, indent=2))
    else:
        print(render(slo, missing, warnings))
    target_too_high = args.measured is not None and args.target > args.measured
    return 1 if missing or target_too_high else 0


if __name__ == "__main__":
    sys.exit(main())
