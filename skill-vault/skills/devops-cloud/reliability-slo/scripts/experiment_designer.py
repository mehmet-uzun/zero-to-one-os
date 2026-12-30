#!/usr/bin/env python3
"""Design a chaos experiment plan with the seven required sections.

Sections: hypothesis, steady-state metric, attack (type, magnitude, duration,
target), blast radius, abort criteria, rollback, learning question. A plan
without concrete abort criteria, a steady-state metric or a blast radius is
marked DO NOT RUN and the exit code is 1.

Usage:
  python3 experiment_designer.py --target checkout --attack latency --magnitude "+200ms on payment calls" \
      --hypothesis "When payment calls are 200ms slower, checkout p99 stays below 800ms" \
      --steady-metric "checkout p99 latency" --blast-radius "5% of traffic, one region" \
      --abort-if "p99 > 1000ms OR 5xx > baseline + 1pp OR any SEV1/SEV2 page" --owner "checkout on-call"
  python3 experiment_designer.py ... --format json > plan.json     # input for experiment_postmortem.py
Exit: 0 plan complete, 1 required section missing (do not run).
"""
import argparse
import json
import re
import sys

ATTACKS = {
    "latency": ("+200ms on calls to one dependency", "network delay injection (e.g. tc netem) or a fault-injection proxy"),
    "error": ("10% of calls return 5xx", "fault-injection proxy or service-mesh HTTP fault"),
    "cpu": ("80% CPU for the duration", "stress tool (e.g. stress-ng) in the target container"),
    "memory": ("+1 GiB memory pressure", "stress tool in the target container"),
    "disk": ("fill the data volume to 95%", "fallocate or a stress tool on a test volume"),
    "network-partition": ("drop 100% of traffic to one peer", "firewall rule or network fault injection"),
    "dependency-failure": ("100% timeout to one dependency", "service-mesh fault injection or a stopped stub"),
    "time-skew": ("+5 minutes clock offset", "time fault library (e.g. libfaketime) in a test process"),
    "kill-instance": ("terminate 1 of N instances", "orchestrator delete of one pod or instance"),
}
PLACEHOLDER = "<must define>"  # compared by equality: real values may contain "<" (e.g. "p99 < 800ms")
SEVERITY = ["latency", "error", "cpu", "memory", "disk", "kill-instance", "network-partition", "dependency-failure", "time-skew"]


def build(a):
    magnitude, tooling = ATTACKS[a.attack]
    abort = [x.strip() for x in re.split(r"\s+OR\s+", a.abort_if or "") if x.strip()]
    plan = {
        "experiment_id": f"chaos-{a.target}-{a.attack}",
        "target": a.target,
        "owner": a.owner or PLACEHOLDER,
        "hypothesis": a.hypothesis,
        "steady_state": {"metric": a.steady_metric or PLACEHOLDER, "baseline_window": "at least 5 minutes before injection",
                         "tolerance": a.tolerance or "within 5% of baseline"},
        "attack": {"type": a.attack, "magnitude": a.magnitude or magnitude, "duration_min": a.duration_min,
                   "tooling": a.tooling or tooling},
        "blast_radius": a.blast_radius or PLACEHOLDER,
        "abort_criteria": abort,
        "rollback": a.rollback or "Disable the fault injection; confirm the steady-state metric is back within tolerance within 2 minutes; if not, declare an incident.",
        "dashboard": a.dashboard or "<link>",
        "learning_question": a.learning or "What do we expect to learn that we do not know now? Write the prediction before running.",
    }
    missing = []
    if plan["steady_state"]["metric"] == PLACEHOLDER:
        missing.append("steady-state metric")
    if plan["blast_radius"] == PLACEHOLDER:
        missing.append("blast radius")
    if not abort:
        missing.append("abort criteria")
    elif not all(re.search(r"\d", c) or re.search(r"page|sev", c, re.I) for c in abort):
        missing.append("abort criteria must be concrete (numbers or a paging event)")
    if plan["owner"] == PLACEHOLDER:
        missing.append("owner")
    if a.duration_min > 30:
        missing.append("duration over 30 minutes needs a game-day plan, not a single experiment")
    plan["missing"] = missing
    return plan


def render(p):
    a = p["attack"]
    lines = [
        f"# Chaos experiment: {p['experiment_id']}",
        "",
        f"- Target: `{p['target']}`   Owner: {p['owner']}",
        "",
        f"## 1. Hypothesis\n> {p['hypothesis']}",
        "",
        f"## 2. Steady state\n- Metric: {p['steady_state']['metric']}\n- Baseline: {p['steady_state']['baseline_window']}\n- Tolerance: {p['steady_state']['tolerance']}",
        "",
        f"## 3. Attack\n- Type: {a['type']} (severity rank {SEVERITY.index(a['type']) + 1} of {len(SEVERITY)}; start low)\n- Magnitude: {a['magnitude']}\n- Duration: {a['duration_min']} min\n- Tooling: {a['tooling']}",
        "",
        f"## 4. Blast radius\n- {p['blast_radius']}\n- Check: `python3 scripts/blast_radius_calculator.py --traffic-share <f> --user-pop <n> --duration-min {a['duration_min']} --budget-json budget.json`",
        "",
        "## 5. Abort criteria (stop immediately on any)",
    ]
    lines += [f"- {c}" for c in p["abort_criteria"]] or ["- NONE DEFINED"]
    lines += ["", f"## 6. Rollback\n{p['rollback']}", "", f"## 7. Learning question\n> {p['learning_question']}", "",
              f"Dashboard: {p['dashboard']}", ""]
    if p["missing"]:
        lines.append(f"DO NOT RUN: missing {', '.join(p['missing'])}")
    else:
        lines.append("Pre-flight: blast radius GREEN or YELLOW with sign-off, on-call notified, dashboards open, rollback rehearsed.")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", required=True)
    ap.add_argument("--hypothesis", required=True, help='"When <fault>, <metric> stays <tolerance>"')
    ap.add_argument("--attack", required=True, choices=sorted(ATTACKS))
    ap.add_argument("--magnitude")
    ap.add_argument("--duration-min", type=int, default=10)
    ap.add_argument("--steady-metric")
    ap.add_argument("--tolerance")
    ap.add_argument("--blast-radius")
    ap.add_argument("--abort-if", help='OR-separated, e.g. "p99 > 1000ms OR 5xx > baseline + 1pp"')
    ap.add_argument("--rollback")
    ap.add_argument("--tooling")
    ap.add_argument("--dashboard")
    ap.add_argument("--owner")
    ap.add_argument("--learning")
    ap.add_argument("--format", choices=["markdown", "json"], default="markdown")
    a = ap.parse_args()
    plan = build(a)
    print(json.dumps(plan, indent=2) if a.format == "json" else render(plan))
    return 1 if plan["missing"] else 0


if __name__ == "__main__":
    sys.exit(main())
