#!/usr/bin/env python3
"""progress_receipt.py: immutable progress receipts and delivery health for recurring work.

A run record says the job ran. A receipt says what became usable, whether that was
verified, and, separately, whether the business result moved. Three facts, never one word.

Python 3.8+ standard library only. No network. A port (not a copy) of the work-cycle
receipt model in markfulton/ai-employees (MIT); see ../NOTICE.md.

USAGE
  progress_receipt.py validate --file IN.json [--base DIR]
  progress_receipt.py record   --file IN.json [--base DIR] [--receipts DIR]
  progress_receipt.py health   --routine ID [--receipts DIR] [--threshold 2] [--json]

  --base       artifacts are paths relative to this folder (default: current directory)
  --receipts   receipt store (default: $RUN_GATE_ROOT/progress, else ./.agents/run-gate/progress)

The input schema is in the agent-loop-design method, references/progress-receipt.md.

EXIT CODES  0 ok   1 invalid input or receipt conflict   2 bad usage
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys

DELIVERY = ("advanced", "completed", "blocked", "quiet")
BUSINESS = ("unknown", "unmeasured", "inconclusive", "improved", "no-improvement", "worse")
MEASURED = ("improved", "no-improvement", "worse")
BLOCKER_KINDS = ("permission", "access", "input", "evidence", "dependency")
ID_RE = re.compile(r"^[a-z][a-z0-9-]{0,63}$")
BOOKKEEPING = re.compile(r"(^|/)(leases|progress|state|archive)/|(^|/)runlog\.jsonl$")


class Invalid(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise Invalid(msg)


def text(x):
    return isinstance(x, str) and x.strip() != ""


def stamp(x):
    if not text(x):
        return None
    try:
        t = dt.datetime.fromisoformat(x.replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.astimezone()


def inside(base, rel):
    need(text(rel) and not os.path.isabs(rel) and "\\" not in rel and ".." not in rel.split("/"),
         "artifact must be a relative path inside the base folder: %r" % rel)
    real_base = os.path.realpath(base)
    p = os.path.realpath(os.path.join(base, rel))
    need(p == real_base or p.startswith(real_base + os.sep), "artifact escapes the base folder: %r" % rel)
    return p


def validate(x, base):
    need(isinstance(x, dict) and x.get("schema") == 1, "schema must be 1")
    need(isinstance(x.get("routine"), str) and ID_RE.match(x["routine"]), "routine must be a lowercase id")
    for k in ("period", "work_id", "summary", "next_action", "next_check"):
        need(text(x.get(k)), "progress needs %s" % k)
    obs = stamp(x.get("observed_at"))
    need(obs is not None, "observed_at must be an ISO timestamp")
    need(isinstance(x.get("expected"), bool), "declare expected: true or false (was a deliverable due this period?)")
    need(x.get("delivery") in DELIVERY, "delivery must be one of " + ", ".join(DELIVERY))
    need(x.get("business") in BUSINESS, "business must be one of " + ", ".join(BUSINESS))
    need(isinstance(x.get("artifacts"), list) and isinstance(x.get("blockers"), list), "artifacts and blockers must be arrays")
    if x["business"] in MEASURED:
        need(text(x.get("result_evidence")) and x["result_evidence"] in x["artifacts"],
             "a measured business result needs result_evidence, and it must be one of the artifacts")
    if x["delivery"] in ("advanced", "completed"):
        need(len(x["artifacts"]) > 0, "advanced or completed needs at least one verified deliverable")
    verified = []
    for rel in x["artifacts"]:
        need(not BOOKKEEPING.search(rel), "bookkeeping is not a deliverable: %r" % rel)
        p = inside(base, rel)
        need(os.path.isfile(p), "artifact not found: %r" % rel)
        with open(p, "rb") as f:
            data = f.read()
        need(len(data) > 0, "artifact is empty: %r" % rel)
        verified.append({"path": rel, "sha256": hashlib.sha256(data).hexdigest()})
    for b in x["blockers"]:
        need(isinstance(b, dict), "each blocker is an object")
        for k in ("key", "step", "owner", "evidence", "next_action", "next_check"):
            need(text(b.get(k)), "blocker needs %s" % k)
        need(b.get("kind") in BLOCKER_KINDS, "blocker kind must be one of " + ", ".join(BLOCKER_KINDS))
        v = stamp(b.get("verified_at"))
        need(v is not None, "blocker needs verified_at (checked this run)")
        need(v <= obs, "blocker verification cannot be later than observed_at")
    if x["delivery"] == "blocked":
        need(len(x["blockers"]) > 0, "blocked needs a scoped blocker")
    out = dict(x)
    out["verified_artifacts"] = verified
    return out


def receipts_dir(a):
    if a.receipts:
        return os.path.abspath(os.path.expanduser(a.receipts))
    root = os.environ.get("RUN_GATE_ROOT") or ".agents/run-gate"
    return os.path.abspath(os.path.join(os.path.expanduser(root), "progress"))


def record(x, base, store):
    v = validate(x, base)
    d = os.path.join(store, v["routine"])
    os.makedirs(d, exist_ok=True)
    rid = hashlib.sha256(("%s\n%s\n%s" % (v["period"], v["work_id"], v["observed_at"])).encode()).hexdigest()
    p = os.path.join(d, rid + ".json")
    body = json.dumps(v, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            need(f.read() == body, "receipt id conflict: same period, work_id and observed_at with different content")
        return p
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(body)
    return p


def read_receipts(store, routine):
    need(ID_RE.match(routine or ""), "routine must be a lowercase id")
    d = os.path.join(store, routine)
    rows = []
    if os.path.isdir(d):
        for name in sorted(os.listdir(d)):
            if name.endswith(".json"):
                with open(os.path.join(d, name), encoding="utf-8") as f:
                    rows.append(json.load(f))
    rows.sort(key=lambda r: stamp(r.get("observed_at")) or dt.datetime.min.replace(tzinfo=dt.timezone.utc))
    return rows


def health(rows, threshold=2):
    need(isinstance(threshold, int) and threshold > 0, "threshold must be a positive whole number")
    periods = {}
    for r in rows:  # retries inside one period count once: the last receipt wins
        periods.pop(r["period"], None)
        periods[r["period"]] = r
    folded = list(periods.values())
    streak = 0
    for i in range(len(folded) - 1, -1, -1):
        r = folded[i]
        if not r.get("expected"):
            continue  # nothing was due: neutral, neither progress nor a missed period
        prior = next((p for p in reversed(folded[:i]) if p.get("work_id") == r.get("work_id") and p.get("verified_artifacts")), None)
        hashes = sorted(a["sha256"] for a in r.get("verified_artifacts") or [])
        changed = bool(hashes) and (prior is None or hashes != sorted(a["sha256"] for a in prior["verified_artifacts"]))
        if r.get("delivery") in ("advanced", "completed") and changed:
            break
        streak += 1
    state = "unknown" if not folded else ("stalled" if streak >= threshold else ("at-risk" if streak else "on-track"))
    return {"delivery": state, "eligible_periods_without_progress": streak, "periods": len(folded),
            "latest": folded[-1] if folded else None}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Progress receipts and delivery health.")
    sp = ap.add_subparsers(dest="cmd")
    for name in ("validate", "record"):
        p = sp.add_parser(name)
        p.add_argument("--file", required=True)
        p.add_argument("--base", default=".")
        p.add_argument("--receipts")
    h = sp.add_parser("health")
    h.add_argument("--routine", required=True)
    h.add_argument("--receipts")
    h.add_argument("--threshold", type=int, default=2)
    h.add_argument("--json", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    if not a.cmd:
        ap.print_help()
        return 2
    try:
        if a.cmd == "health":
            res = health(read_receipts(receipts_dir(a), a.routine), a.threshold)
            if a.json:
                print(json.dumps(res, ensure_ascii=False))
            else:
                latest = res["latest"] or {}
                print("%s delivery=%s periods_without_progress=%d latest=%s/%s" % (
                    a.routine, res["delivery"], res["eligible_periods_without_progress"],
                    latest.get("period", "-"), latest.get("delivery", "-")))
            return 0
        with open(a.file, encoding="utf-8-sig") as f:
            x = json.load(f)
        if a.cmd == "validate":
            validate(x, a.base)
            print("valid")
        else:
            print(record(x, a.base, receipts_dir(a)))
        return 0
    except (Invalid, ValueError, OSError) as e:
        print("progress_receipt: " + str(e), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
