#!/usr/bin/env python3
"""run_gate.py: deterministic pre-gate in front of every scheduled run.

It answers "should this fire do any work?" from three small files, before the
agent reads any instruction, contract or report: a PAUSED switch, the routine's
row in schedule.json (days, local time window, period key, budget) and the
routine's lease. On "run" it takes an atomic claim on the period; on every
other verdict it writes the skip record itself, so the run can stop at once.

Python 3.8+ standard library only. No network. Local wall clock only.
A port (not a copy) of the guard and run-state pattern in markfulton/ai-employees
(MIT); see ../NOTICE.md.

USAGE
  run_gate.py [--root DIR] gate <id> [--json] [--now YYYY-MM-DDTHH:MM --no-record]
  run_gate.py [--root DIR] finish <id> --token TOKEN --status completed|partial
                                      [--notes TEXT] [--output TEXT]... [--blocker TEXT]...
  run_gate.py [--root DIR] record <id> --status STATUS [--period P] [--notes TEXT]
                                      [--output TEXT]... [--blocker TEXT]...
  run_gate.py [--root DIR] status [<id>]
  run_gate.py [--root DIR] check

ROOT
  --root, else $RUN_GATE_ROOT, else ./.agents/run-gate. Files under it:
    schedule.json        the routine table (human-owned; see references/schedule-and-leases.md)
    PAUSED               empty file: every routine paused; one id per line: only those
    leases/<id>.json     the claim for the current or last period
    runlog.jsonl         one line per skip, failure and finished run

VERDICTS (first line of stdout, or "verdict" in --json)
  run                    all guards passed; a claim was taken (token in the output)
  skipped-paused         PAUSED covers this routine
  skipped-out-of-window  not a listed day, or outside the local time window
  skipped-already-ran    period completed, another claim active, or period budget used up
  failed                 no or bad schedule row, unreadable lease, orphaned lock

EXIT CODES
  0 run (or finish/record/status/check ok)   10 skipped   11 failed
  2 bad usage   3 record refused (secret, email or multi-line text)   1 other error
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import uuid

DAY_NAMES = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
KEYS = ("day", "week", "month")
LEASE_STATES = ("in-progress", "completed", "partial")
STATUSES = ("ok", "partial", "failed", "skipped-paused", "skipped-out-of-window",
            "skipped-already-ran", "blocked-login", "blocked-input")
ID_RE = re.compile(r"^[a-z][a-z0-9-]{0,63}$")
HHMM = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
ORPHAN_LOCK_S = 120

# A run record carries counts, paths and short notes, never secrets or personal data.
SECRET_CLASSES = [
    ("api-key", re.compile(r"\b(?:sk|pk|rk)[-_](?:live|test|proj|ant)?[-_]?[A-Za-z0-9]{16,}")),
    ("json-web-token", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{16,}")),
    ("google-api-key", re.compile(r"\bAIza[A-Za-z0-9_-]{20,}")),
    ("aws-access-key", re.compile(r"\bAKIA[A-Z0-9]{12,}")),
    ("slack-token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{8,}")),
    ("bearer-token", re.compile(r"\bBearer\s+[A-Za-z0-9._~+/-]{16,}", re.I)),
    ("password-literal", re.compile(r"\bpass(?:word|wd)\s*[:=]\s*\S", re.I)),
    ("private-key-block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("credential-in-url", re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s/@]+:[^\s/@]+@", re.I)),
]
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}")
CAPS = {"notes": 400, "output": 220, "blocker": 320}


class GateError(Exception):
    pass


# ---------------------------------------------------------------- clock

def parse_now(text):
    if not text:
        return dt.datetime.now().replace(microsecond=0)
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})", text)
    if not m:
        raise GateError("--now must look like YYYY-MM-DDTHH:MM (local time)")
    return dt.datetime(*map(int, m.groups()))


def ms(now):
    return int(now.timestamp() * 1000)


def iso_local(now):
    return now.astimezone().isoformat(timespec="seconds")


def period_key(key, now):
    if key == "day":
        return now.strftime("%Y-%m-%d")
    if key == "week":
        y, w, _ = now.isocalendar()
        return "%04d-W%02d" % (y, w)
    if key == "month":
        return now.strftime("%Y-%m")
    raise GateError("unknown key " + repr(key))


def day_allowed(days, now):
    dow = now.weekday()  # 0 = Monday
    dom = now.day
    nxt = (now.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    dim = (nxt - dt.timedelta(days=1)).day
    weekday = dow < 5
    toks = [t for t in re.split(r"[,\s]+", days.strip().lower()) if t]
    if "off" in toks:  # off wins wherever it sits in the list
        return False
    for tok in toks:
        if tok == "daily":
            return True
        if tok == "mon-fri" and weekday:
            return True
        if tok in DAY_NAMES and DAY_NAMES[dow] == tok:
            return True
        if tok == "first-weekday" and weekday and dom <= 7:
            return True
        if tok == "last-weekday" and weekday and dom > dim - 7:
            return True
        m = re.fullmatch(r"dom:(\d{1,2})", tok)
        if m and int(m.group(1)) == dom:
            return True
    return False


def minutes(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def in_window(window, now):
    cur = now.hour * 60 + now.minute
    return minutes(window[0]) <= cur <= minutes(window[1])


# ---------------------------------------------------------------- files

def read_json(path):
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def atomic_write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.%s.tmp" % (path, uuid.uuid4().hex[:8])
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False, sort_keys=True) + "\n")
    os.replace(tmp, path)


def paused(root, rid):
    p = os.path.join(root, "PAUSED")
    if not os.path.exists(p):
        return False
    try:
        with open(p, encoding="utf-8-sig") as f:
            ids = [s.split("#", 1)[0].strip().lower() for s in f.read().splitlines()]
    except OSError:
        return True  # an unreadable pause switch still pauses
    ids = [i for i in ids if i]
    # fail-closed: "*", "all" or any line that is not one routine id pauses every routine
    if not ids or any(i in ("*", "all") or not ID_RE.match(i) for i in ids):
        return True
    return rid in ids


def validate_row(rid, row):
    errs = []
    if not ID_RE.match(rid):
        errs.append("bad routine id %r (lowercase letters, digits, dash)" % rid)
    if not isinstance(row, dict):
        return errs + ["row for %s is not an object" % rid]
    days = row.get("days")
    if not isinstance(days, str) or not days.strip():
        errs.append("%s: days missing" % rid)
    else:
        for tok in [t for t in re.split(r"[,\s]+", days.strip().lower()) if t]:
            if tok not in DAY_NAMES + ["off", "daily", "mon-fri", "first-weekday", "last-weekday"] \
                    and not re.fullmatch(r"dom:([1-9]|[12]\d|3[01])", tok):
                errs.append("%s: unknown day token %r" % (rid, tok))
    w = row.get("window")
    if not (isinstance(w, list) and len(w) == 2 and all(isinstance(x, str) and HHMM.match(x) for x in w)):
        errs.append("%s: window must be [\"HH:MM\", \"HH:MM\"]" % rid)
    elif minutes(w[0]) > minutes(w[1]):
        errs.append("%s: window may not cross midnight; split the routine instead" % rid)
    if row.get("key") not in KEYS:
        errs.append("%s: key must be one of day, week, month" % rid)
    b = row.get("budget_min")
    if not (isinstance(b, int) and not isinstance(b, bool) and 0 < b <= 24 * 60):
        errs.append("%s: budget_min must be a whole number of minutes, 1 to 1440" % rid)
    if "first_run_exempt" in row and not isinstance(row["first_run_exempt"], bool):
        errs.append("%s: first_run_exempt must be true or false (JSON boolean, not a string)" % rid)
    if row.get("key") == "week" and isinstance(days, str) and "sun" in days.lower():
        errs.append("%s: a weekly routine on Sunday shares the ISO week with Monday to Saturday before it; "
                    "pick another day" % rid)
    return errs


def load_row(root, rid):
    p = os.path.join(root, "schedule.json")
    if not os.path.exists(p):
        raise GateError("no schedule.json at " + p)
    try:
        sched = read_json(p)
    except (OSError, ValueError) as e:
        raise GateError("cannot read schedule.json: %s" % e)
    routines = sched.get("routines") if isinstance(sched, dict) else None
    if not isinstance(routines, dict) or rid not in routines:
        raise GateError("no schedule.json row for " + rid)
    errs = validate_row(rid, routines[rid])
    if errs:
        raise GateError("; ".join(errs))
    return routines[rid]


def lease_path(root, rid):
    if not ID_RE.match(rid):
        raise GateError("invalid routine id")
    return os.path.join(root, "leases", rid + ".json")


def read_lease(root, rid):
    p = lease_path(root, rid)
    if not os.path.exists(p):
        return None
    try:
        lease = read_json(p)
    except (OSError, ValueError):
        raise GateError("lease unreadable; preserve leases/%s.json and investigate" % rid)
    ok = (isinstance(lease, dict) and lease.get("schema") == 1 and lease.get("routine") == rid
          and isinstance(lease.get("period"), str) and isinstance(lease.get("token"), str)
          and lease.get("status") in LEASE_STATES
          and all(isinstance(lease.get(k), int) for k in ("started", "deadline", "spent_ms", "budget_ms"))
          and lease["spent_ms"] >= 0 and lease["budget_ms"] > 0 and lease["deadline"] >= lease["started"])
    if not ok:
        raise GateError("lease invalid; preserve leases/%s.json and investigate" % rid)
    return lease


# ---------------------------------------------------------------- leases

def inspect_lease(lease, period, budget_min, now_ms):
    budget = budget_min * 60000
    if lease is None:
        return {"allowed": True, "resume": False, "remaining_ms": budget}
    if lease["status"] == "in-progress" and now_ms < lease["deadline"]:
        return {"allowed": False, "reason": "another claim is active until its deadline"}
    if lease["period"] != period:
        return {"allowed": True, "resume": False, "remaining_ms": budget,
                "previous_incomplete": lease["status"] != "completed"}
    if lease["status"] == "completed":
        return {"allowed": False, "reason": "period completed"}
    # partial: resume with the unused budget; expired in-progress: the run died, count the budget as used
    spent = budget if lease["status"] == "in-progress" else lease["spent_ms"]
    remaining = max(0, budget - spent)
    if remaining > 0:
        return {"allowed": True, "resume": True, "remaining_ms": remaining}
    return {"allowed": False, "reason": "period budget used up; unfinished work waits for the next eligible period"}


class Lock:
    def __init__(self, root, rid, now_s):
        self.path = lease_path(root, rid) + ".lock"
        self.now_s = now_s
        self.fd = None

    def __enter__(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        try:
            self.fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            try:
                age = self.now_s - os.path.getmtime(self.path)
            except OSError:
                age = 0
            if age > ORPHAN_LOCK_S:
                raise GateError("orphaned lock %s (%ds old); make sure no run owns it, then remove it" %
                                (os.path.basename(self.path), age))
            return None
        return self

    def __exit__(self, *exc):
        if self.fd is not None:
            os.close(self.fd)
            try:
                os.unlink(self.path)
            except OSError:
                pass
        return False


def claim_run(root, rid, period, budget_min, now_ms):
    with Lock(root, rid, now_ms / 1000.0) as held:
        if held is None:
            return {"allowed": False, "reason": "claim transaction busy (another fire is claiming right now)"}
        check = inspect_lease(read_lease(root, rid), period, budget_min, now_ms)
        if not check["allowed"]:
            return check
        token = uuid.uuid4().hex
        budget = budget_min * 60000
        lease = {"schema": 1, "routine": rid, "period": period, "token": token, "status": "in-progress",
                 "started": now_ms, "deadline": now_ms + check["remaining_ms"],
                 "spent_ms": budget - check["remaining_ms"], "budget_ms": budget}
        atomic_write(lease_path(root, rid), lease)
        out = dict(check)
        out.update({"token": token, "deadline": lease["deadline"]})
        return out


def finish_run(root, rid, token, status, now_ms):
    if status not in ("completed", "partial"):
        raise GateError("finish status must be completed or partial")
    with Lock(root, rid, now_ms / 1000.0) as held:
        if held is None:
            raise GateError("claim transaction busy; retry in a few seconds")
        lease = read_lease(root, rid)
        if not lease or lease["token"] != token or lease["status"] != "in-progress":
            raise GateError("only the current claim owner may finish (token mismatch or claim not in progress)")
        lease["spent_ms"] = min(lease["budget_ms"], lease["spent_ms"] + max(0, now_ms - lease["started"]))
        lease["status"] = status
        lease["finished"] = now_ms
        atomic_write(lease_path(root, rid), lease)
        return lease


# ---------------------------------------------------------------- decision

def decide(root, rid, now):
    out = {"routine": rid, "verdict": "run", "now": iso_local(now), "period": now.strftime("%Y-%m-%d"),
           "notes": [], "blockers": []}
    if paused(root, rid):
        out["verdict"] = "skipped-paused"
        out["notes"].append("PAUSED covers this routine")
        return out
    try:
        row = load_row(root, rid)
    except GateError as e:
        out["verdict"] = "failed"
        out["blockers"].append(str(e))
        return out
    out.update({"days": row["days"], "window": "%s to %s" % tuple(row["window"]),
                "key": row["key"], "budget_min": row["budget_min"]})
    out["period"] = period_key(row["key"], now)
    try:
        lease = read_lease(root, rid)
    except GateError as e:
        out["verdict"] = "failed"
        out["blockers"].append(str(e))
        return out
    if row.get("first_run_exempt") is True and lease is None:
        out["notes"].append("first run: day and window guards not applied")
    elif not day_allowed(row["days"], now):
        out["verdict"] = "skipped-out-of-window"
        out["notes"].append("%s %s is not a listed day (%s)" % (DAY_NAMES[now.weekday()], now.strftime("%Y-%m-%d"), row["days"]))
        return out
    elif not in_window(row["window"], now):
        out["verdict"] = "skipped-out-of-window"
        out["notes"].append("%s is outside %s to %s" % (now.strftime("%H:%M"), row["window"][0], row["window"][1]))
        return out
    check = inspect_lease(lease, out["period"], row["budget_min"], ms(now))
    if not check["allowed"]:
        out["verdict"] = "skipped-already-ran"
        out["notes"].append(check["reason"])
        return out
    if check.get("previous_incomplete"):
        out["notes"].append("previous period ended unfinished; revalidate carried-over facts")
    out["recovery"] = check
    return out


# ---------------------------------------------------------------- run log

def check_text(field, value):
    if "\n" in value or "\r" in value:
        raise ValueError("%s: multiple lines; a run record is one line" % field)
    for name, rx in SECRET_CLASSES:
        if rx.search(value):
            raise ValueError("%s: looks like a %s; keep it out of the run log" % (field, name))
    if EMAIL.search(value):
        raise ValueError("%s: carries an email address; use an id or a count" % field)


def make_record(rid, period, start, end, status, notes="", outputs=(), blockers=()):
    if status not in STATUSES:
        raise ValueError("status must be one of " + ", ".join(STATUSES))
    # check the full text first: a cut can drop the tail a pattern needs (an email's TLD, a key's length)
    check_text("notes", notes)
    for o in outputs:
        check_text("output", o)
    for b in blockers:
        check_text("blocker", b)
    return {"routine": rid, "period": period, "start": start, "end": end, "status": status,
            "outputs": [o[:CAPS["output"]] for o in outputs], "blockers": [b[:CAPS["blocker"]] for b in blockers],
            "notes": notes[:CAPS["notes"]]}


def append_record(root, rec):
    os.makedirs(root, exist_ok=True)
    line = json.dumps(rec, ensure_ascii=False) + "\n"
    fd = os.open(os.path.join(root, "runlog.jsonl"), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(line)


def last_records(root, rid=None, n=1):
    p = os.path.join(root, "runlog.jsonl")
    out = {}
    if not os.path.exists(p):
        return out
    with open(p, encoding="utf-8-sig") as f:
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if rid and r.get("routine") != rid:
                continue
            out.setdefault(r.get("routine"), []).append(r)
    return {k: v[-n:] for k, v in out.items()}


# ---------------------------------------------------------------- commands

def resolve_root(a):
    return os.path.abspath(os.path.expanduser(a.root or os.environ.get("RUN_GATE_ROOT") or ".agents/run-gate"))


def emit(obj, as_json):
    if as_json:
        print(json.dumps(obj, ensure_ascii=False))
        return
    lines = [obj["verdict"]]
    for k in ("routine", "period", "now", "days", "window", "budget_min", "record"):
        if k in obj:
            lines.append("%s=%s" % (k, obj[k]))
    for n in obj.get("notes", []):
        lines.append("note=" + n)
    for b in obj.get("blockers", []):
        lines.append("blocker=" + b)
    if obj.get("claim"):
        lines.append("claim=" + json.dumps(obj["claim"]))
    print("\n".join(lines))


def cmd_gate(a, root):
    if a.now and not a.no_record:
        raise GateError("--now is for inspection only; add --no-record")
    now = parse_now(a.now)
    v = decide(root, a.id, now)
    if v["verdict"] == "run" and not a.no_record:
        try:
            c = claim_run(root, a.id, v["period"], v["budget_min"], ms(now))
        except GateError as e:
            c = {"allowed": False, "failed": True, "reason": str(e)}
        except OSError as e:  # leases/ not writable: a failed record, never a silent exit 1
            c = {"allowed": False, "failed": True, "reason": "cannot take the claim: %s" % e}
        if c.get("allowed"):
            v["claim"] = {"token": c["token"], "resume": c["resume"], "remaining_ms": c["remaining_ms"],
                          "deadline": dt.datetime.fromtimestamp(c["deadline"] / 1000).astimezone().isoformat(timespec="seconds")}
        else:
            v["verdict"] = "failed" if c.get("failed") else "skipped-already-ran"
            (v["blockers"] if c.get("failed") else v["notes"]).append(c["reason"])
    if v["verdict"] != "run":
        if a.no_record:
            v["record"] = "not written (--no-record)"
        else:
            try:
                append_record(root, make_record(a.id, v["period"], v["now"], v["now"], v["verdict"],
                                                "gate: " + "; ".join(v["notes"]), (), v["blockers"]))
                v["record"] = "written"
            except (OSError, ValueError) as e:
                v["record"] = "not written: %s" % e
    emit(v, a.json)
    return 0 if v["verdict"] == "run" else (11 if v["verdict"] == "failed" else 10)


def cmd_finish(a, root):
    now = dt.datetime.now().replace(microsecond=0)
    rec_status = "ok" if a.status == "completed" else "partial"
    fields = (a.notes or "", a.output or (), a.blocker or ())
    # Validate the record text before the lease changes: a refused note (exit 3) must leave the
    # claim in progress so finish can be retried with clean notes, never a closed lease with no log line.
    make_record(a.id, "-", "-", "-", rec_status, *fields)
    lease = finish_run(root, a.id, a.token, a.status, ms(now))
    start = dt.datetime.fromtimestamp(lease["started"] / 1000).astimezone().isoformat(timespec="seconds")
    append_record(root, make_record(a.id, lease["period"], start, iso_local(now), rec_status, *fields))
    print(json.dumps({"finished": a.id, "period": lease["period"], "status": lease["status"],
                      "spent_min": round(lease["spent_ms"] / 60000, 1)}))
    return 0


def cmd_record(a, root):
    now = dt.datetime.now().replace(microsecond=0)
    period = a.period
    if not period:
        try:
            period = period_key(load_row(root, a.id)["key"], now)
        except GateError:
            period = now.strftime("%Y-%m-%d")
    append_record(root, make_record(a.id, period, iso_local(now), iso_local(now), a.status,
                                    a.notes or "", a.output or (), a.blocker or ()))
    print("record written")
    return 0


def cmd_status(a, root):
    p = os.path.join(root, "schedule.json")
    ids = []
    try:
        ids = sorted(read_json(p).get("routines", {}))
    except (OSError, ValueError, AttributeError):
        pass
    if a.id:
        ids = [a.id]
    last = last_records(root)
    for rid in ids:
        try:
            lease = read_lease(root, rid)
        except GateError as e:
            lease = {"status": "INVALID", "period": str(e)}
        rec = (last.get(rid) or [{}])[-1]
        print("%-28s paused=%-3s lease=%s/%s last=%s %s" % (
            rid, "yes" if paused(root, rid) else "no",
            (lease or {}).get("period", "-"), (lease or {}).get("status", "-"),
            rec.get("status", "-"), rec.get("end", "")))
    return 0


def cmd_check(a, root):
    p = os.path.join(root, "schedule.json")
    try:
        sched = read_json(p)
    except (OSError, ValueError) as e:
        print("schedule.json: %s" % e)
        return 1
    routines = sched.get("routines") if isinstance(sched, dict) else None
    if not isinstance(routines, dict) or not routines:
        print("schedule.json: needs a non-empty \"routines\" object")
        return 1
    errs = [e for rid, row in routines.items() for e in validate_row(rid, row)]
    for e in errs:
        print(e)
    if not errs:
        print("schedule.json: %d routines valid" % len(routines))
    return 1 if errs else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Deterministic pre-gate for scheduled runs.")
    ap.add_argument("--root")
    sp = ap.add_subparsers(dest="cmd")
    g = sp.add_parser("gate"); g.add_argument("id"); g.add_argument("--json", action="store_true")
    g.add_argument("--now"); g.add_argument("--no-record", action="store_true")
    f = sp.add_parser("finish"); f.add_argument("id"); f.add_argument("--token", required=True)
    f.add_argument("--status", required=True, choices=["completed", "partial"])
    r = sp.add_parser("record"); r.add_argument("id"); r.add_argument("--status", required=True, choices=STATUSES)
    r.add_argument("--period")
    for p in (f, r):
        p.add_argument("--notes"); p.add_argument("--output", action="append"); p.add_argument("--blocker", action="append")
    s = sp.add_parser("status"); s.add_argument("id", nargs="?")
    sp.add_parser("check")
    try:
        a = ap.parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    if not a.cmd:
        ap.print_help()
        return 2
    root = resolve_root(a)
    try:
        return {"gate": cmd_gate, "finish": cmd_finish, "record": cmd_record,
                "status": cmd_status, "check": cmd_check}[a.cmd](a, root)
    except GateError as e:
        print("run_gate: " + str(e), file=sys.stderr)
        return 11 if a.cmd == "gate" else 1
    except ValueError as e:
        print("run_gate: refused: " + str(e), file=sys.stderr)
        return 3
    except OSError as e:
        print("run_gate: " + str(e), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
