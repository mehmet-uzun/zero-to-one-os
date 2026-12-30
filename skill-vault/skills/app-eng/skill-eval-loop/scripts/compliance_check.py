#!/usr/bin/env python3
"""Deterministic compliance check of an agent run against an ordered step spec.

Input: a `claude -p --output-format stream-json --verbose` transcript (JSONL), or a
plain JSONL trace with one {"tool": ..., "input": {...}|"...", "output": "..."} per line.
Spec: JSON file, see assets/compliance-spec.example.json.

Each step names a detector (tool names and/or regexes over the tool input and output)
plus optional `after` / `before` step ids. Matching is deterministic: no model call.
A step passes when some event matches the detector AND satisfies its ordering constraints
AND every step it must come after passed on its own checks (a failed prerequisite is never
evidence for a dependant).

Usage:
    python3 scripts/compliance_check.py --spec spec.json --trace run.jsonl [--json]
Exit code: 0 = every required step passed, 1 = a required step failed,
           2 = CANNOT-MEASURE (empty trace, unreadable input, bad spec).
"""

import argparse
import json
import re
import sys
from pathlib import Path


def load_events(path: Path) -> list[dict]:
    events: list[dict] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            raw = json.loads(line)
        except json.JSONDecodeError:
            continue
        if raw.get("type") == "assistant":  # stream-json assistant message
            for item in raw.get("message", {}).get("content", []) or []:
                if item.get("type") == "tool_use":
                    events.append({"tool": item.get("name", ""), "input": item.get("input", {}), "output": ""})
        elif raw.get("type") == "user":  # tool results: attach to the last event
            for item in raw.get("message", {}).get("content", []) or []:
                if isinstance(item, dict) and item.get("type") == "tool_result" and events:
                    content = item.get("content", "")
                    if isinstance(content, list):
                        content = " ".join(str(c.get("text", "")) for c in content if isinstance(c, dict))
                    events[-1]["output"] = (events[-1].get("output", "") + " " + str(content)).strip()
        elif "tool" in raw:  # plain trace line
            events.append({"tool": raw["tool"], "input": raw.get("input", ""), "output": raw.get("output", "")})
    return events


def matches(step: dict, ev: dict) -> bool:
    det = step.get("detector", {})
    tools = det.get("tools")
    if tools and ev["tool"] not in tools:
        return False
    inp = ev["input"] if isinstance(ev["input"], str) else json.dumps(ev["input"], ensure_ascii=False)
    pat = det.get("input_regex")
    if pat and not re.search(pat, inp):
        return False
    pat = det.get("output_regex")
    if pat and not re.search(pat, str(ev.get("output", ""))):
        return False
    return bool(tools or det.get("input_regex") or det.get("output_regex"))


def grade(spec: dict, events: list[dict]) -> dict:
    steps = spec["steps"]
    by_id = {s["id"]: s for s in steps}
    candidates = {s["id"]: [i for i, ev in enumerate(events) if matches(s, ev)] for s in steps}
    chosen: dict[str, int] = {}
    reasons: dict[str, str] = {}

    def resolve(step_id: str, stack: tuple = ()) -> bool:
        if step_id in chosen:
            return True
        if step_id in reasons:
            return False
        if step_id in stack:
            reasons[step_id] = "cyclic after/before constraint"
            return False
        step = by_id[step_id]
        lo, hi = -1, len(events)
        for dep in step.get("after", []):
            if not resolve(dep, stack + (step_id,)):
                reasons[step_id] = f"prerequisite '{dep}' did not pass its own checks"
                return False
            lo = max(lo, chosen[dep])
        cands = [i for i in candidates[step_id] if i > lo]
        for nxt in step.get("before", []):
            first_next = candidates.get(nxt, [])
            if first_next:
                hi = min(hi, min(first_next))
        cands = [i for i in cands if i < hi]
        if not cands:
            reasons[step_id] = ("no matching event" if not candidates[step_id]
                                else "matching events exist but violate the required order")
            return False
        chosen[step_id] = cands[0]
        return True

    results = []
    for s in steps:
        ok = resolve(s["id"])
        results.append({
            "id": s["id"], "required": s.get("required", True), "passed": ok,
            "event_index": chosen.get(s["id"]), "reason": None if ok else reasons.get(s["id"]),
        })
    req = [r for r in results if r["required"]]
    rate = sum(r["passed"] for r in req) / len(req) if req else 0.0
    thr = spec.get("promote_to_hook_below", 0.6)
    return {"spec": spec.get("id", ""), "events": len(events), "steps": results,
            "compliance_rate": round(rate, 3), "recommend_hook_promotion": rate < thr}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spec", required=True, type=Path)
    ap.add_argument("--trace", required=True, type=Path)
    ap.add_argument("--json", action="store_true", help="print JSON instead of a table")
    a = ap.parse_args()
    try:
        spec = json.loads(a.spec.read_text())
        assert spec["steps"] and all("id" in s for s in spec["steps"])
        events = load_events(a.trace)
    except Exception as e:  # noqa: BLE001
        print(f"CANNOT-MEASURE: {e}", file=sys.stderr)
        return 2
    if not events:
        print("CANNOT-MEASURE: no tool calls found in the trace", file=sys.stderr)
        return 2
    res = grade(spec, events)
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"spec={res['spec']} events={res['events']} compliance={res['compliance_rate']:.0%}")
        for r in res["steps"]:
            tag = "PASS" if r["passed"] else ("FAIL" if r["required"] else "skip")
            print(f"  [{tag}] {r['id']}" + (f"  ({r['reason']})" if r["reason"] else f"  (event {r['event_index']})"))
        if res["recommend_hook_promotion"]:
            print("Low compliance: promote the failing steps to a hook (deterministic rules belong in hooks, not prose).")
    return 0 if all(r["passed"] for r in res["steps"] if r["required"]) else 1


if __name__ == "__main__":
    sys.exit(main())
