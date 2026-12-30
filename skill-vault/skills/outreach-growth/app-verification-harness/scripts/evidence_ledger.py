#!/usr/bin/env python3
"""Append-only evidence ledger for real-app verification runs.

Usage:
  evidence_ledger.py add --ledger FILE --feature ID --result pass|fail|blocked|not-run
                         --entry TEXT --expected TEXT --actual TEXT
                         [--artifact PATH]... [--note TEXT] [--map DIR]
  evidence_ledger.py report --ledger FILE [--baseline OLD_FILE]

Rules enforced: result is one of pass, fail, blocked, not-run; blocked needs
--note naming the missing prerequisite; pass needs --actual; a pass needs at
least one --artifact unless --note says why not; with --map the feature ID must
exist in the map. Rows are only appended, never rewritten. Unreachable is never
a pass. `report` prints a table with fail and blocked rows first and, with
--baseline, what changed since the earlier ledger. Standard library only.
Exit 0 ok, 1 rule violated, 2 usage. `report` always exits 0.
"""
import datetime
import glob
import json
import os
import re
import sys

RESULTS = ("pass", "fail", "blocked", "not-run")
ORDER = {"fail": 0, "blocked": 1, "not-run": 2, "pass": 3}


def known_ids(map_dir):
    ids = set()
    for p in glob.glob(os.path.join(map_dir, "F*.md")):
        ids.update(re.findall(r"^- `(F\d+\.[a-z0-9-]+)`", open(p, encoding="utf-8").read(), flags=re.M))
    return ids


def read_rows(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def latest(rows):
    out = {}
    for r in rows:
        out[(r["feature"], r["entry"])] = r
    return out


def cmd_add(o):
    for k in ("ledger", "feature", "result", "entry", "expected", "actual"):
        if not o.get(k):
            return usage(f"--{k} required")
    if o["result"] not in RESULTS:
        return usage("result must be pass, fail, blocked or not-run")
    if o["result"] == "blocked" and not o.get("note"):
        return violation("blocked needs --note naming the missing prerequisite and the route tried")
    if o["result"] == "pass" and not o["artifact"] and not o.get("note"):
        return violation("pass needs an --artifact (screenshot, output file) or a --note saying why none exists")
    if o.get("map") and o["feature"] not in known_ids(o["map"]):
        return violation(f"unknown feature id {o['feature']}")
    row = {"time": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "feature": o["feature"], "result": o["result"], "entry": o["entry"], "expected": o["expected"],
           "actual": o["actual"], "artifacts": o["artifact"], "note": o.get("note", "")}
    os.makedirs(os.path.dirname(os.path.abspath(o["ledger"])), exist_ok=True)
    with open(o["ledger"], "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps({"ok": True, "row": row}, ensure_ascii=False))
    return 0


def cmd_report(o):
    if not o.get("ledger") or not os.path.exists(o["ledger"]):
        return usage("--ledger FILE (existing) required")
    cur = latest(read_rows(o["ledger"]))
    rows = sorted(cur.values(), key=lambda r: (ORDER[r["result"]], r["feature"]))
    counts = {k: sum(1 for r in rows if r["result"] == k) for k in RESULTS}
    print(f"Verdict inputs: {counts['fail']} fail, {counts['blocked']} blocked, {counts['not-run']} not-run, {counts['pass']} pass\n")
    print("| Feature + entry point | Result | Expected | Actual | Evidence | Note |")
    print("|---|---|---|---|---|---|")
    for r in rows:
        print(f"| {r['feature']} {r['entry']} | {r['result']} | {r['expected']} | {r['actual']} | "
              f"{', '.join(r['artifacts'])} | {r['note']} |")
    if o.get("baseline") and os.path.exists(o["baseline"]):
        old = latest(read_rows(o["baseline"]))
        changes = []
        for k, r in cur.items():
            was = old.get(k, {}).get("result")
            if was != r["result"]:
                changes.append((k, was or "absent", r["result"]))
        for k, r in old.items():
            if k not in cur:
                changes.append((k, r["result"], "not checked this run"))
        print("\nChanges since baseline:")
        for (f, e), was, now in sorted(changes):
            print(f"- {f} {e}: {was} -> {now}")
        if not changes:
            print("- none")
    return 0


def usage(msg):
    sys.stderr.write(f"usage error: {msg}\n")
    return 2


def violation(msg):
    sys.stderr.write(f"rule violated: {msg}\n")
    return 1


def main(argv):
    if not argv or argv[0] not in ("add", "report"):
        return usage("expected add or report")
    o = {"artifact": []}
    i = 1
    while i < len(argv):
        a = argv[i]
        if not a.startswith("--") or i + 1 >= len(argv):
            return usage(f"bad argument {a}")
        if a == "--artifact":
            o["artifact"].append(argv[i + 1])
        else:
            o[a[2:]] = argv[i + 1]
        i += 2
    return cmd_add(o) if argv[0] == "add" else cmd_report(o)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
