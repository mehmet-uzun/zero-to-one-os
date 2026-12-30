#!/usr/bin/env python3
"""Deterministic brake for a repair or review loop (stdlib only, no network, no shell).

Each `decide` call is one check of the current artifact. The first call is the initial
check; every later call follows one repair. The loop stops on: clean result, repeated
defect signature (oscillation), plateau (severity counts not improving), max repairs,
or wall clock. Residual defects are delivered with the report unless an integrity
defect remains, which blocks delivery. Severity is fixed by the caller's defect list.

Usage:
  repair_brake.py init   --state S.json [--max-attempts 3] [--plateau 2] [--wall-clock-s 900]
                         [--integrity CODE ...] [--now ISO]
  repair_brake.py decide --state S.json --defects D.json [--artifact-ok] [--now ISO]
  D.json: [{"code": "x", "severity": "blocker|major|minor"}, ...]   ([] means clean)
Exit codes: 0 repair or deliver, 1 block, 2 usage or IO error. JSON goes to stdout.
"""
import argparse
import json
import sys
from datetime import datetime, timezone

SEV = {"blocker": 0, "major": 1, "minor": 2}


def now_iso(value):
    if value:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    return datetime.now(timezone.utc)


def measure(defects):
    m = [0, 0, 0]
    for d in defects:
        m[SEV[d["severity"]]] += 1
    return m


def signature(defects):
    return "|".join(sorted({d["code"] for d in defects}))


def decide(state, defects, now, artifact_ok=False):
    for d in defects:
        if d.get("severity") not in SEV or not isinstance(d.get("code"), str):
            raise ValueError("each defect needs a string code and severity blocker|major|minor")
    m, sig = measure(defects), signature(defects)
    prev = state["attempts"][-1] if state["attempts"] else None
    non_progress = state["non_progress"] + 1 if prev and not m < prev["measure"] else 0
    repairs = sum(1 for a in state["attempts"] if a["action"] == "repair")
    blocking = [d for d in defects if d["code"] in set(state["integrity"])]
    elapsed = (now - datetime.fromisoformat(state["started_at"])).total_seconds()
    b = state["budget"]
    if not defects:
        action, reason = "deliver", "clean"
    else:
        if sig in state["seen"]:
            reason = "oscillation"
        elif non_progress >= b["plateau"]:
            reason = "plateau"
        elif repairs >= b["max_attempts"]:
            reason = "max_attempts"
        elif elapsed >= b["wall_clock_s"]:
            reason = "wall_clock"
        else:
            reason = None
        if reason is None:
            action = "repair"
        elif blocking:
            action, reason = "block", "blocking"
        else:
            action = "deliver" if artifact_ok else "block"
    state["attempts"].append({"at": now.isoformat(), "measure": m, "signature": sig, "action": action})
    state["non_progress"] = non_progress
    if sig not in state["seen"]:
        state["seen"].append(sig)
    return {"action": action, "reason": reason, "residual": defects if action != "repair" else [],
            "to_fix": defects if action == "repair" else [], "measure": m}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init")
    i.add_argument("--state", required=True)
    i.add_argument("--max-attempts", type=int, default=3)
    i.add_argument("--plateau", type=int, default=2)
    i.add_argument("--wall-clock-s", type=int, default=900)
    i.add_argument("--integrity", nargs="*", default=[])
    i.add_argument("--now")
    d = sub.add_parser("decide")
    d.add_argument("--state", required=True)
    d.add_argument("--defects", required=True)
    d.add_argument("--artifact-ok", action="store_true")
    d.add_argument("--now")
    a = p.parse_args(argv)
    try:
        if a.cmd == "init":
            st = {"started_at": now_iso(a.now).isoformat(), "budget": {"max_attempts": a.max_attempts,
                  "plateau": a.plateau, "wall_clock_s": a.wall_clock_s}, "integrity": sorted(a.integrity),
                  "attempts": [], "non_progress": 0, "seen": []}
            with open(a.state, "w") as f:
                json.dump(st, f, indent=2)
            print(json.dumps({"ok": True}))
            return 0
        with open(a.state) as f:
            st = json.load(f)
        with open(a.defects) as f:
            defects = json.load(f)
        out = decide(st, defects, now_iso(a.now), a.artifact_ok)
        with open(a.state, "w") as f:
            json.dump(st, f, indent=2)
        print(json.dumps(out))
        return 1 if out["action"] == "block" else 0
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
