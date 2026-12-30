#!/usr/bin/env python3
"""Requirement-to-task traceability check (read-only).

Every requirement id (REQ-n, FR-n, NFR-n) defined in the spec must be referenced by
at least one task; every id referenced by a task must exist in the spec; tasks that
reference no id are listed; more than one in-progress task is flagged.

A task unit is a heading like "### Task 3: ..." (its body belongs to it) or, when the
file has no such headings, a checkbox line "- [ ] T001 ...".
Exit codes: 0 clean, 1 findings, 2 input error. Standard library only.
Usage: trace_check.py --spec spec.md [--spec more.md] --tasks tasks.md [--json]
"""
import argparse
import json
import re
import sys

ID = r"(?:REQ|FR|NFR)-\d+"
DEF = re.compile(r"^\s*(?:[-*]\s*|#{1,6}\s*)?\**(" + ID + r")\**\s*[:.)\]]", re.M)
REF = re.compile(r"\b(" + ID + r")\b")
TASK_HEAD = re.compile(r"^#{2,4}\s+(?:Task|T)\s*\d+\b.*$", re.M | re.I)
CHECK = re.compile(r"^(\s*)[-*]\s+\[([ x/~X])\]\s+(.*)$", re.M)


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def task_units(text):
    heads = list(TASK_HEAD.finditer(text))
    units = []
    if heads:
        for i, m in enumerate(heads):
            end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
            units.append((m.group(0).strip(), text[m.start():end]))
        return units
    for m in CHECK.finditer(text):
        if len(m.group(1)) <= 1:  # top-level checkbox lines only
            units.append((m.group(3).strip(), m.group(0)))
    return units


def analyze(spec_texts, tasks_text):
    defined = []
    for t in spec_texts:
        for rid in DEF.findall(t):
            if rid not in defined:
                defined.append(rid)
    units = task_units(tasks_text)
    refs = {}
    unmapped = []
    for title, body in units:
        ids = sorted(set(REF.findall(body)))
        if ids:
            for rid in ids:
                refs.setdefault(rid, []).append(title[:70])
        else:
            unmapped.append(title[:70])
    uncovered = [r for r in defined if r not in refs]
    unknown = sorted(r for r in refs if r not in defined)
    in_progress = len(re.findall(r"\[[/~]\]", tasks_text))
    covered = len(defined) - len(uncovered)
    pct = round(100 * covered / len(defined), 1) if defined else 0.0
    return {
        "requirements": len(defined), "tasks": len(units), "covered": covered,
        "coverage_percent": pct, "uncovered": uncovered,
        "unknown_references": unknown, "unmapped_tasks": unmapped,
        "in_progress_count": in_progress,
        "multiple_in_progress": in_progress > 1,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--spec", action="append", required=True)
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        specs = [read(p) for p in a.spec]
        tasks = read(a.tasks)
    except OSError as e:
        print(f"cannot read input: {e}", file=sys.stderr)
        return 2
    res = analyze(specs, tasks)
    if res["requirements"] == 0:
        print("no requirement ids (REQ-n, FR-n, NFR-n) found in the spec", file=sys.stderr)
        return 2
    bad = bool(res["uncovered"] or res["unknown_references"] or res["unmapped_tasks"]
               or res["multiple_in_progress"])
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"requirements={res['requirements']} tasks={res['tasks']} "
              f"coverage={res['coverage_percent']}%")
        for r in res["uncovered"]:
            print(f"UNCOVERED: {r} has no task")
        for r in res["unknown_references"]:
            print(f"UNKNOWN: {r} referenced by a task but not defined in the spec")
        for t in res["unmapped_tasks"]:
            print(f"UNMAPPED TASK: {t}")
        if res["multiple_in_progress"]:
            print(f"STATUS: {res['in_progress_count']} tasks marked in progress (max 1)")
        if not bad:
            print("OK: every requirement is covered, every task is mapped")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
