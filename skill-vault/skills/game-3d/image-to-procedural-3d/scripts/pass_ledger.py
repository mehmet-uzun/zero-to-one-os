#!/usr/bin/env python3
"""Pass and correction ledger for staged image-to-3D reconstruction.

Standard library only, no network. The correction count is derived from the
recorded decisions, never from memory. Exit codes: 0 ok, 1 invalid input,
3 hard stop (correction cap reached or a stop decision was recorded).

  pass_ledger.py init --file L.json --reference img.png
  pass_ledger.py record --file L.json --pass blockout --action refine-code \
      --score 0.62 --evidence shot.png --summary "guard too short"
  pass_ledger.py status --file L.json
  pass_ledger.py selftest
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

PASSES = ["blockout", "structural-pass", "form-refinement", "material-pass",
          "surface-pass", "lighting-pass", "interaction-pass", "optimization-pass"]
ACTIONS = {"continue", "refine-spec", "refine-code", "request-input", "stop"}
CORRECTIONS = {"refine-spec", "refine-code"}
PER_PASS_CAP = 3
TOTAL_CAP = 6


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def counts(data):
    per, total = {}, 0
    for r in data["history"]:
        if r["action"] in CORRECTIONS:
            per[r["pass"]] = per.get(r["pass"], 0) + 1
            total += 1
    return per, total


def current_pass(data):
    done = {r["pass"] for r in data["history"] if r["action"] == "continue"}
    for p in PASSES:
        if p not in done:
            return p
    return None


def status(data):
    per, total = counts(data)
    stopped = None
    if any(r["action"] == "stop" for r in data["history"]):
        stopped = "stop decision recorded"
    elif total >= TOTAL_CAP:
        stopped = f"total correction cap {TOTAL_CAP} reached"
    else:
        for p, n in per.items():
            if n >= PER_PASS_CAP and not any(
                    r["pass"] == p and r["action"] == "continue" for r in data["history"]):
                stopped = f"correction cap {PER_PASS_CAP} reached on {p}"
    return {"currentPass": current_pass(data), "correctionsPerPass": per,
            "correctionsTotal": total, "caps": [PER_PASS_CAP, TOTAL_CAP],
            "hardStop": stopped, "records": len(data["history"])}


def cmd_record(args):
    data = load(args.file)
    cur = current_pass(data)
    if args.action not in ACTIONS or args.pass_id not in PASSES:
        print("invalid pass or action", file=sys.stderr)
        return 1
    if cur is None:
        print("all passes already continued", file=sys.stderr)
        return 1
    if args.pass_id != cur:
        print(f"only the current pass may be recorded: {cur}", file=sys.stderr)
        return 1
    if status(data)["hardStop"]:
        print("hard stop: " + status(data)["hardStop"], file=sys.stderr)
        return 3
    if args.score is not None and not 0 <= args.score <= 1:
        print("score must be within 0-1", file=sys.stderr)
        return 1
    if args.action == "continue" and (not args.evidence or args.score is None):
        print("continue needs a score and at least one --evidence file", file=sys.stderr)
        return 1
    for e in args.evidence or []:
        if not Path(e).exists():
            print(f"evidence file not found: {e}", file=sys.stderr)
            return 1
    data["history"].append({"pass": args.pass_id, "action": args.action, "score": args.score,
                            "evidence": args.evidence or [], "summary": args.summary or ""})
    save(args.file, data)
    st = status(data)
    print(json.dumps(st, ensure_ascii=False))
    return 3 if st["hardStop"] else 0


def selftest():
    with tempfile.TemporaryDirectory() as d:
        f = str(Path(d) / "l.json")
        ev = str(Path(d) / "shot.png")
        Path(ev).write_bytes(b"x")
        save(f, {"reference": "r.png", "history": []})

        class A:  # minimal args object
            pass

        def rec(p, a, s=None, e=None):
            x = A()
            x.file, x.pass_id, x.action, x.score = f, p, a, s
            x.evidence, x.summary = e, ""
            return cmd_record(x)
        assert rec("blockout", "continue", 0.5) == 1          # evidence missing
        assert rec("structural-pass", "refine-code") == 1     # wrong pass
        assert rec("blockout", "refine-code") == 0
        assert rec("blockout", "refine-spec") == 0
        assert rec("blockout", "refine-code") == 3            # third correction hits the cap
        assert rec("blockout", "continue", 0.7, [ev]) == 3    # hard stop blocks further records
        print("selftest ok")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init")
    i.add_argument("--file", required=True)
    i.add_argument("--reference", required=True)
    r = sub.add_parser("record")
    r.add_argument("--file", required=True)
    r.add_argument("--pass", dest="pass_id", required=True)
    r.add_argument("--action", required=True)
    r.add_argument("--score", type=float)
    r.add_argument("--evidence", action="append")
    r.add_argument("--summary")
    s = sub.add_parser("status")
    s.add_argument("--file", required=True)
    sub.add_parser("selftest")
    a = ap.parse_args()
    try:
        if a.cmd == "init":
            save(a.file, {"reference": a.reference, "history": []})
            print("initialized")
            return 0
        if a.cmd == "record":
            return cmd_record(a)
        if a.cmd == "status":
            st = status(load(a.file))
            print(json.dumps(st, ensure_ascii=False, indent=1))
            return 3 if st["hardStop"] else 0
        return selftest()
    except (OSError, ValueError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
