#!/usr/bin/env python3
"""Blameless postmortem for a chaos experiment, from its plan and a results log.

Results log: free text plus `key=value` lines; recognized keys:
  outcome=held|refuted|inconclusive   aborted=true|false   duration_actual_min=12
  learned=...   surprised=...   failed=...   held=...
Follow-up actions come from --follow-up (repeatable, "action :: owner :: due").

Gates (exit 1): no outcome, no learning recorded, no follow-up action, or blaming language.
Postmortems that blame people stop teams from running experiments; describe
conditions and mechanisms instead.

Usage:
  python3 experiment_postmortem.py --plan plan.json --result-log results.txt \
      --follow-up "Lower payment client timeout to 800ms :: checkout on-call :: 2026-10-20"
Exit: 0 complete, 1 gate failed, 2 input error.
"""
import argparse
import json
import re
import sys

BLAME = ["fault of", "should have known", "careless", "stupid", "incompetent", "lazy", "didn't bother", "obviously", "human error", "blame"]


def parse_results(text):
    out = {"_raw": text}
    for line in text.splitlines():
        m = re.match(r"^\s*([\w.-]+)\s*=\s*(.+?)\s*$", line)
        if m:
            out[m.group(1).lower()] = m.group(2)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", required=True, help="JSON from experiment_designer.py --format json")
    ap.add_argument("--result-log", required=True)
    ap.add_argument("--follow-up", action="append", default=[], help='"action :: owner :: due"')
    ap.add_argument("--format", choices=["markdown", "json"], default="markdown")
    a = ap.parse_args()
    try:
        with open(a.plan, encoding="utf-8") as fh:
            plan = json.load(fh)
        with open(a.result_log, encoding="utf-8", errors="replace") as fh:
            res = parse_results(fh.read())
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    blame = sorted({b for b in BLAME if b in res["_raw"].lower()})
    follow = []
    for f in a.follow_up:
        parts = [p.strip() for p in f.split("::")]
        follow.append({"action": parts[0], "owner": parts[1] if len(parts) > 1 else "<owner>", "due": parts[2] if len(parts) > 2 else "<date>"})
    gaps = []
    outcome = res.get("outcome", "").lower()
    if outcome not in ("held", "refuted", "inconclusive"):
        gaps.append("outcome (held, refuted or inconclusive)")
    if not res.get("learned"):
        gaps.append("at least one learning (learned=...)")
    if not follow:
        gaps.append("at least one follow-up action with an owner")
    if blame:
        gaps.append(f"blameless wording (found: {', '.join(blame)})")

    pm = {
        "experiment_id": plan.get("experiment_id"), "target": plan.get("target"), "hypothesis": plan.get("hypothesis"),
        "outcome": outcome or "<unrecorded>", "aborted": res.get("aborted", "<unrecorded>"),
        "duration_planned_min": plan.get("attack", {}).get("duration_min"), "duration_actual_min": res.get("duration_actual_min", "<unrecorded>"),
        "learned": res.get("learned", "<unrecorded>"), "surprised": res.get("surprised", "<nothing recorded: push harder next time>"),
        "failed": res.get("failed", "<none recorded>"), "held": res.get("held", "<none recorded>"),
        "follow_ups": follow, "gaps": gaps,
    }
    if a.format == "json":
        print(json.dumps(pm, indent=2))
    else:
        lines = [
            f"# Experiment postmortem: {pm['experiment_id']}",
            "",
            f"- Target: `{pm['target']}`  Outcome: **{pm['outcome']}**  Aborted: {pm['aborted']}",
            f"- Duration: planned {pm['duration_planned_min']} min, actual {pm['duration_actual_min']} min",
            "",
            f"## Hypothesis\n> {pm['hypothesis']}",
            "", f"## What we learned\n{pm['learned']}",
            "", f"## What surprised us\n{pm['surprised']}",
            "", f"## What failed\n{pm['failed']}",
            "", f"## What held\n{pm['held']}",
            "", "## Follow-up actions", "", "| Action | Owner | Due |", "|---|---|---|",
        ]
        lines += [f"| {f['action']} | {f['owner']} | {f['due']} |" for f in follow] or ["| <none> | | |"]
        lines += ["", "## Next experiment", "Build on the learning: same attack with larger magnitude if it held, or a re-run after the fix if it was refuted."]
        if gaps:
            lines += ["", f"INCOMPLETE: missing {'; '.join(gaps)}"]
        print("\n".join(lines))
    return 1 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
