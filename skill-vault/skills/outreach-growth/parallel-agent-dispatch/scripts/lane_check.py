#!/usr/bin/env python3
"""Check a parallel lane plan before dispatching agents.

Input: a JSON file shaped like
  {"lanes": [{"id": "api", "owns": ["src/api/", "src/types/auth.ts"],
              "blocked_by": []}, ...],
   "contract_files": ["src/types/contract.ts"]}
Run with --sample for a built-in example.

Checks:
  1. Ownership overlap: no path may be owned by two lanes (a directory owns everything under it).
  2. Contract files are not owned by any worker lane (the lead owns them, read-only for workers).
  3. blocked_by references exist and form no cycle.
  4. Reports the critical path length and the lanes that can start immediately.

Exit 0 when the plan is safe to dispatch, 1 when a check fails, 2 on bad input.
Standard library only; never touches the repository.
"""
import json
import sys


def norm(p):
    p = p.replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return "" if p in (".", "/") else p.rstrip("/")


def overlaps(a, b):
    """True when path a equals b or one is a directory ancestor of the other."""
    a, b = norm(a), norm(b)
    if a == "" or b == "":
        return True
    return a == b or a.startswith(b + "/") or b.startswith(a + "/")


def check(plan):
    problems = []
    lanes = plan.get("lanes", [])
    ids = [l.get("id") for l in lanes]
    if len(set(ids)) != len(ids) or any(not i for i in ids):
        problems.append("lane ids must be unique and non-empty")
    by_id = {l["id"]: l for l in lanes if l.get("id")}

    for i, a in enumerate(lanes):
        for b in lanes[i + 1:]:
            for pa in a.get("owns", []):
                for pb in b.get("owns", []):
                    if overlaps(pa, pb):
                        problems.append(
                            f"ownership overlap: lane '{a.get('id')}' owns '{pa}', lane '{b.get('id')}' owns '{pb}'")

    for c in plan.get("contract_files", []):
        for l in lanes:
            for p in l.get("owns", []):
                if overlaps(c, p):
                    problems.append(
                        f"contract file '{c}' falls under lane '{l.get('id')}' ownership '{p}'; the lead must own it")

    for l in lanes:
        for d in l.get("blocked_by", []):
            if d not in by_id:
                problems.append(f"lane '{l.get('id')}' is blocked by unknown lane '{d}'")

    depth, state = {}, {}

    def visit(i, trail):
        if state.get(i) == 2:
            return depth[i]
        if state.get(i) == 1:
            problems.append("dependency cycle: " + " -> ".join(trail + [i]))
            return 0
        state[i] = 1
        deps = [x for x in by_id[i].get("blocked_by", []) if x in by_id]
        d = 1 + max([visit(x, trail + [i]) for x in deps] or [0])
        state[i], depth[i] = 2, d
        return d

    for i in by_id:
        visit(i, [])
    return problems, depth, by_id


SAMPLE = {
    "lanes": [
        {"id": "api", "owns": ["src/api/"], "blocked_by": []},
        {"id": "ui", "owns": ["src/ui/"], "blocked_by": []},
        {"id": "integration", "owns": ["tests/integration/"], "blocked_by": ["api", "ui"]},
    ],
    "contract_files": ["src/types/contract.ts"],
}


def main(argv):
    try:
        if len(argv) < 2 or argv[1] == "--sample":
            plan = SAMPLE
        else:
            with open(argv[1], encoding="utf-8") as fh:
                plan = json.load(fh)
        if not isinstance(plan, dict):
            raise ValueError("top level must be an object")
        problems, depth, by_id = check(plan)
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"bad input: {e}", file=sys.stderr)
        return 2
    if problems:
        print("FAIL")
        for p in problems:
            print("  - " + p)
        return 1
    crit = max(depth.values()) if depth else 0
    start = [i for i in by_id if not by_id[i].get("blocked_by")]
    print(f"OK: {len(by_id)} lanes, critical path length {crit}, start now: {', '.join(start) or 'none'}")
    if crit > 3:
        print("note: chain depth above 3; prefer a wider, shallower graph")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
