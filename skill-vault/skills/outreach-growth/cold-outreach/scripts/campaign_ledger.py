#!/usr/bin/env python3
"""campaign_ledger.py: the one ledger of an outreach campaign, <campaign_dir>/ledger.jsonl.

Append-only JSON lines, one event per line: {"v": 1, "event", "at", "company", "step", ...}.
Events and who writes them:
  draft     outreach-campaign (record-run after the approval pack: one per in-review draft, by draft sha)
  approved  the main session after the human approved that draft id in APPROVAL.md (--by names the person);
            a record of the approval, not the approval itself
  sent      the executor after the send and the sent-folder read-back (--ref: message id); needs a matching
            approved event with the same draft sha
  reply     outreach-reply-triage, after the user approved its "Tracking updates proposed" rows
            (record-replies --from <csv>) or one row at a time (reply); needs a sent event to that person

The follow-up time is computed from the ledger, never stored: last sent date + parameters.gap_business_days
of policy.json (default 5, weekdays only), next step initial -> follow_up_1 -> final, at most
parameters.max_touches (default 3). A reply stops the series (whatever the class), except auto_reply
(paused until next_date, else one gap) and later (paused until next_date, else 90 days); a soft bounce
(tracking status soft_bounce:<n>) keeps the series.

Commands
  record-run      --campaign-dir D --run-dir R      draft events from R/drafts.json (idempotent by sha)
  draft           --company C --step S --draft-sha H [--recipient E]
  approve         --company C --step S --draft-sha H --by NAME
  sent            --company C --step S --draft-sha H --ref MESSAGE_ID [--recipient E]
  reply           (--recipient E | --company C) --class CLASS [--status S] [--next-date D] [--ref THREAD]
  record-replies  --from tracking-updates.csv (the reply triage columns)
  state | due     --today YYYY-MM-DD [--json]    per company state; due lists only the follow-ups due today
Every command takes --campaign-dir and an optional --at (ISO 8601, default now).

Exit codes: 0 ok / 2 bad input / 3 refused (an event without its precondition) / 4 some rows of a
file were refused (the rest were written). Stdlib only. No network. Writes only the ledger file.
"""
import argparse
import csv
import datetime
import json
import os
import re
import sys

STEPS = ["initial", "follow_up_1", "final"]
CLASSES = {"interested", "objection", "later", "opt_out", "auto_reply", "wrong_person", "bounce", "needs_human"}
SHA_RE = re.compile(r"^[0-9a-f]{16,64}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.I)
MAX_LINES = 200000


class BadInput(Exception):
    pass


class Refused(Exception):
    pass


def now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def ledger_path(d):
    return os.path.join(d, "ledger.jsonl")


def read_events(d):
    """(events, unreadable line numbers) of the ledger; a missing ledger is empty."""
    events, bad = [], []
    try:
        with open(ledger_path(d), encoding="utf-8") as fh:
            for i, line in enumerate(fh, 1):
                if i > MAX_LINES:
                    break
                if not line.strip():
                    continue
                try:
                    e = json.loads(line)
                except json.JSONDecodeError:
                    bad.append(i)
                    continue
                if isinstance(e, dict) and e.get("event"):
                    events.append(e)
                else:
                    bad.append(i)
    except FileNotFoundError:
        pass
    except OSError as exc:
        raise BadInput(f"cannot read {ledger_path(d)}: {exc}")
    return events, bad


def append(d, events):
    if not events:
        return
    path = ledger_path(d)
    if os.path.islink(path):
        raise BadInput(f"{path} is a symlink; the ledger is a regular file")
    with open(path, "a", encoding="utf-8") as fh:
        for e in events:
            fh.write(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n")


def policy(d):
    params = {}
    try:
        with open(os.path.join(d, "policy.json"), encoding="utf-8") as fh:
            params = (json.load(fh) or {}).get("parameters") or {}
    except FileNotFoundError:
        pass
    except (OSError, json.JSONDecodeError, AttributeError) as exc:
        raise BadInput(f"policy.json is not readable: {exc}")

    def num(k, dflt):
        v = params.get(k)
        return v if isinstance(v, int) and not isinstance(v, bool) and v > 0 else dflt
    return num("gap_business_days", 5), min(num("max_touches", 3), len(STEPS))


def day(s):
    if not isinstance(s, str) or not DATE_RE.match(s[:10]):
        return None
    try:
        return datetime.date.fromisoformat(s[:10])
    except ValueError:
        return None


def add_business_days(d, n):
    while n > 0:
        d += datetime.timedelta(days=1)
        if d.weekday() < 5:
            n -= 1
    return d


def norm(s):
    return str(s or "").strip().lower()


def event(kind, a, **fields):
    e = {"v": 1, "event": kind, "at": a.at or now()}
    e.update({k: v for k, v in fields.items() if v not in (None, "")})
    return e


def check_step(step):
    if step not in STEPS:
        raise BadInput(f"--step must be one of {', '.join(STEPS)}")


def check_sha(sha):
    if not SHA_RE.match(str(sha or "")):
        raise BadInput("--draft-sha must be 16-64 lower-case hex characters (the sha256 of subject plus body)")


def find(events, kind, company, step=None, sha=None):
    return [e for e in events if e.get("event") == kind and norm(e.get("company")) == norm(company)
            and (step is None or e.get("step") == step) and (sha is None or e.get("draft_sha") == sha)]


# ----------------------------------------------------------------------------- writers

def draft_event(events, a, company, step, sha, recipient=None, run=None, template=None):
    check_step(step)
    check_sha(sha)
    if find(events, "draft", company, step, sha):
        return None
    return event("draft", a, company=company, step=step, draft_sha=sha, recipient=norm(recipient) or None,
                 run=run, template_id=template)


def cmd_record_run(a):
    path = os.path.join(a.run_dir, "drafts.json")
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        raise BadInput(f"cannot read {path}: {exc}")
    rows = data.get("drafts") or data.get("items") if isinstance(data, dict) else data
    if not isinstance(rows, list):
        raise BadInput(f"{path}: expected a list of drafts")
    events, _ = read_events(a.campaign_dir)
    new, refused = [], []
    run = os.path.basename(os.path.normpath(a.run_dir))
    for i, r in enumerate(rows):
        if not isinstance(r, dict):
            refused.append(f"row {i}: not an object")
            continue
        company, step, sha = r.get("id") or r.get("company"), r.get("step") or "initial", r.get("sha256") or r.get("draft_sha")
        try:
            if not company:
                raise BadInput("id missing")
            e = draft_event(events + new, a, str(company), step, sha, r.get("recipient") or r.get("email"),
                            run, r.get("template_id"))
        except BadInput as exc:
            refused.append(f"row {i} ({company}): {exc}")
            continue
        if e:
            new.append(e)
    append(a.campaign_dir, new)
    return {"ok": not refused, "appended": len(new), "refused": refused}, (4 if refused else 0)


def cmd_draft(a):
    events, _ = read_events(a.campaign_dir)
    e = draft_event(events, a, a.company, a.step, a.draft_sha, a.recipient)
    append(a.campaign_dir, [e] if e else [])
    return {"ok": True, "appended": 1 if e else 0}, 0


def cmd_approve(a):
    check_step(a.step)
    check_sha(a.draft_sha)
    if not (a.by or "").strip():
        raise BadInput("--by names the person who approved the draft")
    events, _ = read_events(a.campaign_dir)
    drafts = find(events, "draft", a.company, a.step, a.draft_sha)
    if not drafts:
        raise Refused(f"no draft {a.draft_sha[:12]} for {a.company} step {a.step} in the ledger (record-run first)")
    if find(events, "approved", a.company, a.step, a.draft_sha):
        return {"ok": True, "appended": 0}, 0
    append(a.campaign_dir, [event("approved", a, company=a.company, step=a.step, draft_sha=a.draft_sha,
                                  recipient=drafts[-1].get("recipient"), by=a.by.strip())])
    return {"ok": True, "appended": 1}, 0


def cmd_sent(a):
    check_step(a.step)
    check_sha(a.draft_sha)
    if not (a.ref or "").strip():
        raise BadInput("--ref is the send evidence: the message id read back from the sent folder")
    events, _ = read_events(a.campaign_dir)
    if not find(events, "approved", a.company, a.step, a.draft_sha):
        raise Refused(f"draft {a.draft_sha[:12]} for {a.company} step {a.step} has no approved event: "
                      "a send is recorded only for an approved draft")
    if [e for e in find(events, "sent", a.company, a.step) if e.get("ref") == a.ref.strip()]:
        return {"ok": True, "appended": 0}, 0
    rcpt = norm(a.recipient) or find(events, "draft", a.company, a.step, a.draft_sha)[-1].get("recipient")
    append(a.campaign_dir, [event("sent", a, company=a.company, step=a.step, draft_sha=a.draft_sha,
                                  recipient=rcpt, ref=a.ref.strip())])
    return {"ok": True, "appended": 1}, 0


def reply_event(events, a, recipient, company, cls, status=None, next_date=None, ref=None, note=None):
    cls = norm(cls)
    if cls not in CLASSES:
        raise BadInput(f"class must be one of {', '.join(sorted(CLASSES))}")
    if next_date and not day(next_date):
        raise BadInput("next date must be YYYY-MM-DD")
    sent = [e for e in events if e.get("event") == "sent"
            and ((recipient and norm(e.get("recipient")) == norm(recipient))
                 or (not recipient and company and norm(e.get("company")) == norm(company)))]
    if not sent:
        raise Refused(f"no sent event to {recipient or company} in the ledger: a reply is recorded only after a send")
    co = sent[-1].get("company")
    # dedup on the stored values: the resolved recipient (a company-only row resolves to the sent recipient) and the
    # step it answers; the triage draft id (ref) is not part of the key, so re-triaging the same reply adds nothing
    rcpt = norm(recipient) or norm(sent[-1].get("recipient"))
    step = sent[-1].get("step")
    key = (rcpt, str(step or ""), cls, str(status or ""), str(next_date or ""))
    for e in events:
        if e.get("event") == "reply" and (norm(e.get("recipient")), str(e.get("step") or ""), e.get("class"),
                                           str(e.get("status") or ""), str(e.get("next_date") or "")) == key:
            return None
    return event("reply", a, company=co, recipient=rcpt or None, step=step,
                 **{"class": cls}, status=status, next_date=next_date, ref=ref, note=note)


def cmd_reply(a):
    if not (a.recipient or a.company):
        raise BadInput("reply needs --recipient or --company")
    events, _ = read_events(a.campaign_dir)
    e = reply_event(events, a, a.recipient, a.company, a.cls, a.status, a.next_date, a.ref)
    append(a.campaign_dir, [e] if e else [])
    return {"ok": True, "appended": 1 if e else 0}, 0


def cmd_record_replies(a):
    try:
        with open(getattr(a, "from"), encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
    except (OSError, csv.Error) as exc:
        raise BadInput(f"cannot read {getattr(a, 'from')}: {exc}")
    events, _ = read_events(a.campaign_dir)
    new, refused = [], []
    for i, r in enumerate(rows, 2):
        try:
            e = reply_event(events + new, a, (r.get("recipient") or "").strip(), (r.get("company") or "").strip(),
                            r.get("class"), (r.get("tracking_status") or "").strip(), (r.get("next_date") or "").strip(),
                            (r.get("draft_id") or "").strip(), (r.get("notes") or "").strip()[:200])
        except (BadInput, Refused) as exc:
            refused.append(f"line {i}: {exc}")
            continue
        if e:
            new.append(e)
    append(a.campaign_dir, new)
    return {"ok": not refused, "appended": len(new), "refused": refused}, (4 if refused else 0)


# ----------------------------------------------------------------------------- state

def company_state(evs, today, gap, max_touches):
    sent = [e for e in evs if e.get("event") == "sent"]
    steps_sent = []
    for e in sent:
        if e.get("step") not in steps_sent:
            steps_sent.append(e.get("step"))
    last = sent[-1] if sent else None
    rec = next((e.get("recipient") for e in reversed(evs) if e.get("recipient")), None)
    out = {"recipient": rec, "touches": len(steps_sent), "last_step": last.get("step") if last else None,
           "last_touch": (day(last.get("at")) or today).isoformat() if last else None,
           "reply_status": None, "next_step": None, "next_touch": None, "due": False}
    if not last:
        pending = [e for e in evs if e.get("event") in ("draft", "approved")]
        st = "approved" if pending and pending[-1].get("event") == "approved" else "drafted"
        out.update(status=st, next_step=pending[-1].get("step") if pending else "initial", due=True)
        return out
    replies = [e for e in evs if e.get("event") == "reply" and e.get("at", "") >= last.get("at", "")]
    base = add_business_days(day(last.get("at")) or today, gap)
    status = "open"
    if replies:
        r = replies[-1]
        out["reply_status"] = r.get("status") or r.get("class")
        until = day(r.get("next_date"))
        if r.get("class") == "auto_reply":
            status, base = "paused", max(base, until) if until else base
        elif r.get("class") == "later":
            status, base = "paused", until or (day(r.get("at")) or today) + datetime.timedelta(days=90)
        elif r.get("class") == "bounce" and str(r.get("status") or "").startswith("soft_bounce"):
            status = "open"
        else:
            out["status"] = "stopped"
            return out
    idx = STEPS.index(last.get("step")) if last.get("step") in STEPS else len(STEPS) - 1
    if len(steps_sent) >= max_touches or idx >= len(STEPS) - 1:
        out["status"] = "done"
        return out
    out.update(status=status, next_step=STEPS[idx + 1], next_touch=base.isoformat(), due=today >= base)
    return out


def cmd_state(a, only_due=False):
    today = day(a.today)
    if not today:
        raise BadInput("--today must be YYYY-MM-DD")
    events, bad = read_events(a.campaign_dir)
    gap, max_touches = policy(a.campaign_dir)
    by = {}
    for e in events:
        if e.get("company"):
            by.setdefault(norm(e.get("company")), []).append(e)
    rows = []
    for key in sorted(by):
        evs = sorted(by[key], key=lambda e: e.get("at", ""))
        r = {"company": evs[0].get("company")}
        r.update(company_state(evs, today, gap, max_touches))
        rows.append(r)
    res = {"ok": True, "campaign_dir": a.campaign_dir, "today": today.isoformat(), "gap_business_days": gap,
           "max_touches": max_touches, "unreadable_lines": bad}
    if only_due:
        res["due"] = [r for r in rows if r["due"] and r["status"] in ("open", "paused")]
    else:
        res["companies"] = rows
    return res, 0


def render(res):
    rows = res.get("companies") if "companies" in res else res.get("due", [])
    out = [f"{len(rows)} compan{'y' if len(rows) == 1 else 'ies'} on {res['today']} (gap {res['gap_business_days']} "
           f"business days, max {res['max_touches']} touches)"]
    for r in rows:
        out.append(f"  {r['company']:<30} {r['status']:<8} touches {r['touches']} next {r['next_step'] or '-'} "
                   f"{r['next_touch'] or ''}{' DUE' if r['due'] else ''}")
    for n in res.get("unreadable_lines") or []:
        out.append(f"  unreadable ledger line {n}")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Outreach campaign ledger (0 ok / 2 bad input / 3 refused / 4 partly refused).")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def p(name, hlp):
        q = sub.add_parser(name, help=hlp)
        q.add_argument("--campaign-dir", dest="campaign_dir", required=True)
        q.add_argument("--at")
        return q

    q = p("record-run", "Draft events from <run-dir>/drafts.json.")
    q.add_argument("--run-dir", dest="run_dir", required=True)
    for name, hlp in (("draft", "One draft event."), ("approve", "Record the human approval of one draft."),
                      ("sent", "Record a send with its read-back message id.")):
        q = p(name, hlp)
        q.add_argument("--company", required=True)
        q.add_argument("--step", required=True)
        q.add_argument("--draft-sha", dest="draft_sha", required=True)
        q.add_argument("--recipient")
        if name == "approve":
            q.add_argument("--by", required=True)
        if name == "sent":
            q.add_argument("--ref")
    q = p("reply", "Record one reply (reply triage class and tracking status).")
    q.add_argument("--recipient")
    q.add_argument("--company")
    q.add_argument("--class", dest="cls", required=True)
    q.add_argument("--status")
    q.add_argument("--next-date", dest="next_date")
    q.add_argument("--ref")
    q = p("record-replies", "Reply events from the approved tracking updates CSV of reply triage.")
    q.add_argument("--from", required=True)
    for name in ("state", "due"):
        q = p(name, "Per company state." if name == "state" else "Follow-ups due today.")
        q.add_argument("--today", required=True)
        q.add_argument("--json", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    handlers = {"record-run": cmd_record_run, "draft": cmd_draft, "approve": cmd_approve, "sent": cmd_sent,
                "reply": cmd_reply, "record-replies": cmd_record_replies, "state": cmd_state,
                "due": lambda x: cmd_state(x, only_due=True)}
    try:
        if not os.path.isdir(a.campaign_dir):
            raise BadInput(f"campaign dir {a.campaign_dir} does not exist")
        res, code = handlers[a.cmd](a)
    except BadInput as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 2
    except Refused as exc:
        print(json.dumps({"ok": False, "refused": [str(exc)]}, ensure_ascii=False))
        return 3
    if a.cmd in ("state", "due") and not a.json:
        print(render(res))
    else:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    return code


if __name__ == "__main__":
    sys.exit(main())
