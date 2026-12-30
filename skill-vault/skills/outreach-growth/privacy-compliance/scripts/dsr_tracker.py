#!/usr/bin/env python3
"""Data subject request (DSR / DSAR) tracker with ledger-driven deadlines.

Standard library only. Response periods per regime come from the source ledger
(default ../references/source-ledger.json): GDPR and UK GDPR use calendar
months (Art. 12(3)), KVKK and CCPA use days. Month arithmetic keeps the same
day number in the target month and clamps to its last day (31 Jan -> 28/29 Feb).
A deadline that falls on a weekend is flagged, never moved later.

Lifecycle: received -> identity_pending -> in_progress -> (extended) -> closed.
Every change is appended to the request's audit trail; nothing is rewritten.
  - extend: once, only before the original deadline, only where the regime
    allows it, and only with the date the subject was told and the reason.
  - pause/resume: recorded always; the deadline moves only when the ledger marks
    the regime's pause as "statutory".

Data minimisation: the tracker stores a case reference you choose (ticket id
or pseudonym), never names or e-mail addresses. The data file defaults to a
per-user state path outside any repository. A file inside a git work tree
that git does not ignore is refused unless --allow-unignored is given.

Usage:
    python3 dsr_tracker.py periods
    python3 dsr_tracker.py add --regime gdpr --type access --subject-ref CASE-1042 [--received 2026-10-01]
    python3 dsr_tracker.py identity --id DSR-0001 --verified
    python3 dsr_tracker.py pause --id DSR-0001 --reason "awaiting ID document"
    python3 dsr_tracker.py resume --id DSR-0001
    python3 dsr_tracker.py extend --id DSR-0001 --reason "numerous requests" --notified-on 2026-10-20
    python3 dsr_tracker.py close --id DSR-0001 --outcome completed [--exemptions "third-party data redacted"]
    python3 dsr_tracker.py list [--overdue] [--due-within 7]
    python3 dsr_tracker.py report
    python3 dsr_tracker.py checklist --id DSR-0001
Global options: --data-file PATH (or env DSR_TRACKER_FILE), --ledger PATH, --today YYYY-MM-DD
"""

import argparse
import calendar
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
from typing import Any, Dict, List, Optional

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_LEDGER = os.path.join(HERE, "..", "references", "source-ledger.json")
DEFAULT_DATA = os.path.join(os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state"),
                            "privacy-compliance", "dsr-requests.json")
TYPES = {
    "access": "Right of access (GDPR Art. 15 / KVKK Art. 11 / CCPA right to know)",
    "rectification": "Rectification or correction (GDPR Art. 16 / KVKK Art. 11(1)(d) / CCPA right to correct)",
    "erasure": "Erasure or deletion (GDPR Art. 17 / KVKK Art. 7 and 11(1)(e) / CCPA right to delete)",
    "restriction": "Restriction of processing (GDPR Art. 18)",
    "portability": "Data portability (GDPR Art. 20 / CCPA portable copy)",
    "objection": "Objection (GDPR Art. 21) or opt-out of sale/sharing (CCPA)",
    "automated_decision": "Automated decision safeguards (GDPR Art. 22 / KVKK Art. 11(1)(g))",
    "compensation": "Claim for damages (KVKK Art. 11(1)(h))",
}
CHECKLIST = {
    "access": ["confirmation of processing", "copy of the personal data", "purposes", "categories of data",
               "recipients or categories, incl. third-country recipients and safeguards", "retention period or criteria",
               "rights to rectify, erase, restrict, object and to complain to the authority",
               "source if not collected from the subject", "existence of automated decision-making and meaningful information about the logic"],
    "erasure": ["grounds checked", "exceptions checked (legal retention, legal claims, expression, public interest)",
                "deleted in primary systems, replicas, processors; backups expire on schedule",
                "recipients notified where required (GDPR Art. 19)"],
    "rectification": ["accuracy verified", "corrected in all systems", "recipients notified where required"],
    "portability": ["scope limited to data provided by the subject, processed by automated means on consent or contract",
                    "structured, commonly used, machine-readable format", "direct transmission where technically feasible"],
    "objection": ["direct marketing: stop at once", "other processing: compelling legitimate grounds documented or stop"],
    "restriction": ["ground identified", "processing limited to storage; subject told before lifting"],
    "automated_decision": ["human intervention offered", "subject can express a view and contest"],
    "compensation": ["route to legal"],
}


class TrackerError(Exception):
    pass


def add_months(d: dt.date, months: int) -> dt.date:
    idx = d.month - 1 + months
    year, month = d.year + idx // 12, idx % 12 + 1
    return dt.date(year, month, min(d.day, calendar.monthrange(year, month)[1]))


def add_period(d: dt.date, period: Dict[str, Any]) -> dt.date:
    if period["unit"] == "months":
        return add_months(d, int(period["value"]))
    if period["unit"] == "days":
        return d + dt.timedelta(days=int(period["value"]))
    raise TrackerError(f"unsupported unit {period['unit']}")


def load_ledger(path: str) -> Dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def ledger_warning(reg: Dict[str, Any], today: dt.date, max_age: int) -> Optional[str]:
    lv = reg.get("last_verified")
    if not lv:
        return f"{reg['name']}: period not verified against {reg['official_source']}"
    age = (today - dt.date.fromisoformat(lv)).days
    return f"{reg['name']}: last verified {lv} ({age} days ago)" if age > max_age else None


def check_location(path: str, allow_unignored: bool) -> None:
    folder = os.path.dirname(os.path.abspath(path))
    probe = folder
    while True:
        if os.path.exists(os.path.join(probe, ".git")):
            break
        parent = os.path.dirname(probe)
        if parent == probe:
            return  # not inside a git work tree
        probe = parent
    if allow_unignored:
        return
    git = shutil.which("git")
    if git:
        os.makedirs(folder, exist_ok=True)
        r = subprocess.run([git, "-C", folder, "check-ignore", "-q", os.path.abspath(path)], capture_output=True)
        if r.returncode == 0:
            return
    raise TrackerError(f"{path} is inside a git work tree and not git-ignored; request records hold personal data. "
                       "Use the default state path, add the file to .gitignore, or pass --allow-unignored.")


class Store:
    def __init__(self, path: str, allow_unignored: bool):
        self.path = path
        self.allow = allow_unignored
        self.data = {"requests": []}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                self.data = json.load(f)

    def save(self) -> None:
        check_location(self.path, self.allow)
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        tmp = self.path + ".tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)
        os.replace(tmp, self.path)

    def get(self, rid: str) -> Dict[str, Any]:
        for r in self.data["requests"]:
            if r["id"] == rid:
                return r
        raise TrackerError(f"request {rid} not found")


def event(req: Dict[str, Any], today: dt.date, kind: str, **details: Any) -> None:
    req["audit_trail"].append({"date": today.isoformat(), "event": kind, **details})


def weekend_note(d: dt.date) -> Optional[str]:
    if d.weekday() >= 5:
        return f"deadline falls on a {d.strftime('%A')}; respond on the previous working day unless the regime's period rules say otherwise"
    return None


def cmd_add(st: Store, ledger: Dict[str, Any], a, today: dt.date) -> Dict[str, Any]:
    reg = ledger["regimes"].get(a.regime)
    if not reg:
        raise TrackerError(f"unknown regime {a.regime}; ledger has {', '.join(ledger['regimes'])}")
    if "@" in a.subject_ref:
        raise TrackerError("subject-ref looks like an e-mail address; store a case reference or pseudonym instead")
    received = dt.date.fromisoformat(a.received) if a.received else today
    deadline = add_period(received, reg["dsr_response"])
    rid = f"DSR-{len(st.data['requests']) + 1:04d}"
    req = {"id": rid, "regime": a.regime, "type": a.type, "right": TYPES[a.type], "subject_ref": a.subject_ref,
           "channel": a.channel, "received": received.isoformat(), "deadline": deadline.isoformat(),
           "original_deadline": deadline.isoformat(), "basis": reg["dsr_response"]["basis"],
           "status": "identity_pending", "extended": False, "paused_since": None, "audit_trail": []}
    event(req, today, "received", channel=a.channel, basis=req["basis"])
    st.data["requests"].append(req)
    return req


def cmd_extend(req: Dict[str, Any], ledger: Dict[str, Any], a, today: dt.date) -> None:
    reg = ledger["regimes"][req["regime"]]
    ext = reg.get("extension")
    if not ext:
        raise TrackerError(f"{reg['name']} has no extension in the ledger")
    if req["extended"]:
        raise TrackerError("already extended once")
    notified = dt.date.fromisoformat(a.notified_on)
    if notified > dt.date.fromisoformat(req["original_deadline"]):
        raise TrackerError("the subject must be told of the extension within the first period; too late to extend")
    new = add_period(dt.date.fromisoformat(req["deadline"]), ext)
    req.update(deadline=new.isoformat(), extended=True, status="extended")
    event(req, today, "extended", reason=a.reason, notified_on=a.notified_on, basis=ext["basis"], new_deadline=new.isoformat())


def cmd_pause(req: Dict[str, Any], a, today: dt.date) -> None:
    if req["paused_since"]:
        raise TrackerError("already paused")
    req["paused_since"] = today.isoformat()
    event(req, today, "paused", reason=a.reason)


def cmd_resume(req: Dict[str, Any], ledger: Dict[str, Any], today: dt.date) -> Optional[str]:
    if not req["paused_since"]:
        raise TrackerError("not paused")
    days = (today - dt.date.fromisoformat(req["paused_since"])).days
    reg = ledger["regimes"][req["regime"]]
    note = None
    if reg.get("clock_pause") == "statutory":
        req["deadline"] = (dt.date.fromisoformat(req["deadline"]) + dt.timedelta(days=days)).isoformat()
    else:
        note = f"pause of {days} day(s) recorded but deadline unchanged: {reg.get('pause_note', '')}"
    event(req, today, "resumed", paused_days=days, deadline=req["deadline"], note=note)
    req["paused_since"] = None
    return note


def row(req: Dict[str, Any], today: dt.date) -> Dict[str, Any]:
    deadline = dt.date.fromisoformat(req["deadline"])
    open_ = req["status"] != "closed"
    return {"id": req["id"], "regime": req["regime"], "type": req["type"], "status": req["status"],
            "received": req["received"], "deadline": req["deadline"],
            "days_left": (deadline - today).days if open_ else None,
            "overdue": open_ and deadline < today and not req["paused_since"],
            "paused": bool(req["paused_since"]), "weekend": weekend_note(deadline)}


def report(st: Store, today: dt.date) -> Dict[str, Any]:
    reqs = st.data["requests"]
    closed = [r for r in reqs if r["status"] == "closed"]
    late = [r for r in closed if r.get("closed_on", "") > r["deadline"]]
    durations = [(dt.date.fromisoformat(r["closed_on"]) - dt.date.fromisoformat(r["received"])).days for r in closed if r.get("closed_on")]
    return {"as_of": today.isoformat(), "total": len(reqs), "open": len(reqs) - len(closed),
            "overdue_open": [r["id"] for r in reqs if row(r, today)["overdue"]],
            "closed_on_time": len(closed) - len(late), "closed_late": [r["id"] for r in late],
            "extended": [r["id"] for r in reqs if r["extended"]],
            "average_days_to_close": round(sum(durations) / len(durations), 1) if durations else None,
            "by_type": {t: sum(1 for r in reqs if r["type"] == t) for t in TYPES if any(r["type"] == t for r in reqs)}}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Data subject request tracker with ledger-driven deadlines.")
    ap.add_argument("--data-file", default=os.environ.get("DSR_TRACKER_FILE", DEFAULT_DATA))
    ap.add_argument("--ledger", default=DEFAULT_LEDGER)
    ap.add_argument("--today", help="YYYY-MM-DD, default today")
    ap.add_argument("--allow-unignored", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("periods")
    p = sub.add_parser("add")
    p.add_argument("--regime", required=True)
    p.add_argument("--type", required=True, choices=sorted(TYPES))
    p.add_argument("--subject-ref", required=True)
    p.add_argument("--received")
    p.add_argument("--channel", default="unspecified")
    p = sub.add_parser("identity")
    p.add_argument("--id", required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--verified", action="store_true")
    g.add_argument("--failed", action="store_true")
    for name in ("pause", "resume", "extend", "close", "checklist", "show"):
        p = sub.add_parser(name)
        p.add_argument("--id", required=True)
        if name in ("pause", "extend"):
            p.add_argument("--reason", required=True)
        if name == "extend":
            p.add_argument("--notified-on", required=True)
        if name == "close":
            p.add_argument("--outcome", required=True, choices=["completed", "partially_fulfilled", "refused", "withdrawn"])
            p.add_argument("--exemptions", default="")
    p = sub.add_parser("list")
    p.add_argument("--overdue", action="store_true")
    p.add_argument("--due-within", type=int)
    sub.add_parser("report")
    a = ap.parse_args(argv)
    try:
        today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
        ledger = load_ledger(a.ledger)
        max_age = int(ledger.get("max_age_days", 180))
        if a.cmd == "periods":
            for key, reg in ledger["regimes"].items():
                ext = reg.get("extension")
                ext_s = f"+{ext['value']} {ext['unit']} ({ext['basis']})" if ext else "none"
                warn = ledger_warning(reg, today, max_age)
                print(f"{key:8} {reg['dsr_response']['value']} {reg['dsr_response']['unit']} ({reg['dsr_response']['basis']}); "
                      f"extension {ext_s}; pause {reg.get('clock_pause')}; {'NOT VERIFIED: ' + warn if warn else 'verified ' + reg['last_verified']}")
            for item in ledger.get("pending_not_in_force", []):
                print(f"pending, not in force: {item['subject']}")
            return 0
        st = Store(a.data_file, a.allow_unignored)
        out: Any = None
        if a.cmd == "add":
            req = cmd_add(st, ledger, a, today)
            warn = ledger_warning(ledger["regimes"][a.regime], today, max_age)
            out = {**row(req, today), "ledger_warning": warn}
        elif a.cmd in ("list", "report"):
            if a.cmd == "report":
                out = report(st, today)
            else:
                rows = [row(r, today) for r in st.data["requests"]]
                if a.overdue:
                    rows = [x for x in rows if x["overdue"]]
                if a.due_within is not None:
                    rows = [x for x in rows if x["days_left"] is not None and x["days_left"] <= a.due_within]
                out = rows
            print(json.dumps(out, indent=2))
            return 0
        else:
            req = st.get(a.id)
            if a.cmd == "show":
                print(json.dumps(req, indent=2))
                return 0
            if a.cmd == "checklist":
                print(json.dumps({"id": req["id"], "type": req["type"], "items": CHECKLIST.get(req["type"], [])}, indent=2))
                return 0
            if a.cmd == "identity":
                req["status"] = "in_progress" if a.verified else "identity_pending"
                event(req, today, "identity_verified" if a.verified else "identity_failed")
            elif a.cmd == "pause":
                cmd_pause(req, a, today)
            elif a.cmd == "resume":
                note = cmd_resume(req, ledger, today)
                if note:
                    print(f"note: {note}", file=sys.stderr)
            elif a.cmd == "extend":
                cmd_extend(req, ledger, a, today)
            elif a.cmd == "close":
                req.update(status="closed", outcome=a.outcome, closed_on=today.isoformat())
                event(req, today, "closed", outcome=a.outcome, exemptions=a.exemptions, on_time=today.isoformat() <= req["deadline"])
            out = row(req, today)
        st.save()
        print(json.dumps(out, indent=2))
        return 0
    except (TrackerError, OSError, ValueError, KeyError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
