#!/usr/bin/env python3
"""Rollback runbook generator and gate for a phased change (deploy, migration, cutover).

A change is not approved until every phase has a tested way back. Input is a
plan JSON (see assets/rollback_plan_example.json):

  {"change_id": "...", "service": "...", "owner": "...",
   "triggers": ["optional: conditions that start a rollback"],
   "phases": [{"name": "...", "type": "schema|data|service|config|infra|traffic|flag",
               "forward": "command or action", "rollback": "command or action",
               "verify": "command proving the system is in the expected state after this phase is undone (or forward-fixed)",
               "backup": "restore point for destructive data/schema steps",
               "forward_fix_only": false, "reason": "why rollback is impossible, if forward_fix_only"}]}

Gate rules (FAIL):
  - a phase without `verify`
  - a phase without `rollback`, unless `forward_fix_only` is true and `reason` is given
  - a destructive schema/data step (DROP, TRUNCATE, DELETE, ALTER ... TYPE, RENAME) without `backup`
Warnings: forward_fix_only phases (call them out at approval), rollback text identical to forward.

Output: a markdown runbook (rollback steps in reverse phase order, triggers,
rollback-or-forward-fix matrix, post-rollback checks) or JSON.

Usage:
  python3 rollback_generator.py --input plan.json
  python3 rollback_generator.py --input plan.json --format json --output runbook.json
Exit: 0 gate passed, 1 gate failed, 2 input error.
"""
import argparse
import json
import re
import sys

DESTRUCTIVE = re.compile(r"\b(DROP\s+(TABLE|COLUMN|INDEX|SCHEMA|DATABASE)|TRUNCATE|DELETE\s+FROM|ALTER\s+.*\bTYPE\b|RENAME\s+(COLUMN|TO))\b", re.I | re.S)
DEFAULT_TRIGGERS = [
    "Error rate above 5x baseline for 5 minutes (roll back without waiting)",
    "Availability below the SLO, or the fast burn-rate alert fires",
    "p95 latency above 3x baseline for 10 minutes (decide within 10 minutes)",
    "Any data validation or reconciliation check fails (stop writes, then decide)",
    "Migration or backfill progress unchanged for 30 minutes (pause, decide)",
]
DECISION_MATRIX = [
    ("Critical: outage or data corruption", "any", "Roll back now"),
    ("High: key flow broken for many users", "none or minor", "Roll back unless a fix ships within 30 minutes"),
    ("Medium: degraded, workaround exists", "none", "Forward fix if under 2 hours, otherwise roll back"),
    ("Low: cosmetic or rare edge case", "none", "Forward fix"),
    ("Any severity, schema or data already changed in a way old code cannot handle", "yes", "Forward fix (or restore from the restore point if data is wrong)"),
]


def gate(plan):
    fails, warns = [], []
    phases = plan.get("phases")
    if not isinstance(phases, list) or not phases:
        return ["plan has no phases"], warns
    for i, ph in enumerate(phases, 1):
        name = ph.get("name") or f"phase {i}"
        if not ph.get("verify"):
            fails.append(f"{name}: no `verify` command")
        if ph.get("forward_fix_only"):
            if not ph.get("reason"):
                fails.append(f"{name}: forward_fix_only without `reason`")
            else:
                warns.append(f"{name}: no rollback, forward fix only ({ph['reason']}); state this at approval")
        elif not ph.get("rollback"):
            fails.append(f"{name}: no `rollback`")
        if ph.get("type") in ("schema", "data") and DESTRUCTIVE.search(str(ph.get("forward", ""))) and not ph.get("backup"):
            fails.append(f"{name}: destructive {ph.get('type')} step without `backup` restore point")
        if ph.get("rollback") and ph.get("rollback") == ph.get("forward"):
            warns.append(f"{name}: rollback is identical to forward")
    return fails, warns


def runbook(plan, fails, warns):
    phases = plan.get("phases", [])
    out = [
        f"# Rollback runbook: {plan.get('change_id', 'unnamed change')}",
        "",
        f"- Service: {plan.get('service', '-')}",
        f"- Owner: {plan.get('owner', '<assign before approval>')}",
        f"- Gate: {'PASS' if not fails else 'FAIL'}",
        "",
    ]
    if fails:
        out += ["## Gate failures (fix before approval)", ""] + [f"- {f}" for f in fails] + [""]
    if warns:
        out += ["## Warnings", ""] + [f"- {w}" for w in warns] + [""]
    out += ["## Start a rollback when", ""] + [f"- {t}" for t in (plan.get("triggers") or DEFAULT_TRIGGERS)] + [""]
    out += ["## Rollback or forward fix", "", "| Severity | Data impact | Decision |", "|---|---|---|"]
    out += [f"| {a} | {b} | {c} |" for a, b, c in DECISION_MATRIX] + [""]
    out += ["## Rollback steps (reverse order; run only the phases that were applied)", ""]
    for n, ph in enumerate(reversed(phases), 1):
        out.append(f"### {n}. Undo `{ph.get('name', 'phase')}` ({ph.get('type', 'unspecified')})")
        if ph.get("forward_fix_only"):
            out.append(f"- No rollback: {ph.get('reason', '-')}. Prepare the forward fix instead.")
        else:
            out.append(f"- Rollback: `{ph.get('rollback', '<missing>')}`")
        if ph.get("backup"):
            out.append(f"- Restore point: `{ph['backup']}`")
        out.append(f"- Verify: `{ph.get('verify', '<missing>')}`")
        out.append("- Continue to the next step only after Verify succeeds; if it fails, stop and escalate.")
        out.append("")
    out += [
        "## After rollback",
        "",
        "- Confirm the previous revision is what production serves (version endpoint), not just that the command exited 0.",
        "- Health and error rate back at baseline for 15 minutes; data reconciliation checks pass.",
        "- Feature flags of the change set to off; notify the people who were told about the change.",
        "- Open a blameless postmortem; record what the runbook missed and update it.",
        "",
    ]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", required=True)
    ap.add_argument("--format", choices=["markdown", "json"], default="markdown")
    ap.add_argument("--output", help="write here instead of stdout")
    args = ap.parse_args()
    try:
        with open(args.input, encoding="utf-8") as fh:
            plan = json.load(fh)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    fails, warns = gate(plan)
    if args.format == "json":
        text = json.dumps({"change_id": plan.get("change_id"), "gate": "PASS" if not fails else "FAIL",
                           "failures": fails, "warnings": warns,
                           "triggers": plan.get("triggers") or DEFAULT_TRIGGERS,
                           "rollback_order": [p.get("name") for p in reversed(plan.get("phases", []))]}, indent=2)
    else:
        text = runbook(plan, fails, warns)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print(f"wrote {args.output}; gate {'PASS' if not fails else 'FAIL'}", file=sys.stderr)
    else:
        print(text)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
