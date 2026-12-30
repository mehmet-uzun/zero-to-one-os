#!/usr/bin/env python3
"""coach metrics: counts work-pattern signals in the user's own files. Reads only; writes nothing; no network.

Sources come from the zero-to-one-os profile (vendored reader ../_am_profile.py):
  sources.daily_notes   notes (*.md, recursive): count, weekend days (date in the file name), repeated open
                        checkboxes (same "- [ ]" text in 3+ notes), handoff headings (coach.handoff_headings,
                        default "Session handoff", "Handoff")
  sources.taskboard, queues.todo   "- [x]" and "- [ ]" lines
  audit.ledger_files[]  JSONL event log, format legacy-ev ("ev", ts DDMMYY-HHMMSS) or audit-log ("kind",
                        "event", ISO ts): errors, denials, warnings, paid calls, session hours (needs start and end)
  queues.outbox.published, queues.outbox.pending   item folders (pending older than approval_gates.stale_days)
  sources.proposals     *.md files (recursive)
  queues.lessons        "### " entries (inside "## Pending Review" when the file has that section)
  budget.spend_dir, budget.legacy_file   this month's paid third-party spend (excluded providers left out)
Window: files modified, and events stamped, less than N days before --now (week 7, month 30, all: no limit).
A source that is not configured, missing or under an isolated directory gives value null with a reason.

Usage: coach_metrics.py [--period week|month|all] [--now YYYY-MM-DDTHH:MM:SS] [--cwd DIR] [--json]
Exit codes: 0 ok, 2 invalid profile or usage, 3 isolated (cwd isolated or isolation config broken), 5 needs-input.
"""
import argparse, datetime, importlib.util, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
METRICS = ("daily_notes", "weekend_days", "overdue_tasks", "handoffs", "tasks", "ledger_events", "session_hours",
           "content_published", "content_pending", "proposals", "lesson_candidates", "spend")
USER_KEYS = ("sources.daily_notes", "sources.taskboard", "queues.todo", "audit.ledger_files", "queues.outbox.published",
             "queues.outbox.pending", "sources.proposals", "queues.lessons")
DAYS = {"week": 7, "month": 30, "all": None}
CHECK_OPEN = re.compile(r"- \[ \]\s*(.*)")
CHECK_DONE = re.compile(r"- \[[xX]\]")
LEGACY = {"PostToolUseFailure": "error", "guard-deny": "deny", "PermissionDenied": "deny", "paid-call": "paid"}


def load_profile_module():
    p = os.path.join(HERE, "..", "_am_profile.py")
    if not os.path.isfile(p):
        return None
    spec = importlib.util.spec_from_file_location("am_profile", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Ctx:
    def __init__(self, am, prof, state, now, days):
        self.am, self.prof, self.state, self.now, self.days = am, prof, state, now, days
        self.cut = None if days is None else now - datetime.timedelta(days=days)
        self.hint = prof["locale"]["date_format"]

    def get(self, key):
        try:
            return self.am.get(key, prof=self.prof)
        except KeyError:
            return None

    def blocked(self, path):
        return self.am.is_isolated(path, self.state)

    def recent(self, path):
        if self.cut is None:
            return True
        try:
            return datetime.datetime.fromtimestamp(os.path.getmtime(path)) > self.cut
        except OSError:
            return False

    def files(self, root, suffix=".md"):
        out = []
        for base, dirs, names in os.walk(root):
            dirs[:] = sorted(d for d in dirs if not self.blocked(os.path.join(base, d)))
            out += [os.path.join(base, n) for n in sorted(names) if n.endswith(suffix) and self.recent(os.path.join(base, n))]
        return out


def none(key, reason):
    return {"value": None, "source": key, "reason": reason}


def usable(ctx, key, want_dir=None):
    """(path, None) or (None, metric-with-reason)."""
    p = ctx.get(key)
    if not p:
        return None, none(key, "not configured")
    if ctx.blocked(p):
        return None, none(key, "isolated")
    if not os.path.exists(p) or (want_dir is True and not os.path.isdir(p)) or (want_dir is False and not os.path.isfile(p)):
        return None, none(key, "not found")
    return p, None


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def note_metrics(ctx, out):
    key = "sources.daily_notes"
    root, bad = usable(ctx, key, True)
    if bad:
        for m in ("daily_notes", "weekend_days", "overdue_tasks", "handoffs"):
            out[m] = dict(bad)
        return
    notes = ctx.files(root)
    names = [os.path.basename(n) for n in notes]
    hint = ctx.am.detect_date_format(names, ctx.now.date()) or ctx.hint
    days, unparsed, open_seen, heads = set(), 0, {}, 0
    headings = ctx.get("coach.handoff_headings") or ["Session handoff", "Handoff"]
    head_re = re.compile(r"^#{1,4}\s+(%s)\b" % "|".join(re.escape(h) for h in headings), re.I)
    for n in notes:
        m = re.search(r"\d{4}-\d{2}-\d{2}|\d{2}\.\d{2}\.\d{4}|(?<!\d)\d{6}(?!\d)", os.path.basename(n))
        try:
            d = ctx.am.parse_date(m.group(0), hint) if m else None
        except ValueError:
            d = None
        if d is None:
            unparsed += 1
        else:
            days.add(d if isinstance(d, datetime.date) and not isinstance(d, datetime.datetime) else d.date())
        seen = set()
        for ln in read(n).splitlines():
            if head_re.match(ln):
                heads += 1
            c = CHECK_OPEN.search(ln)
            if c and c.group(1).strip():
                seen.add(" ".join(c.group(1).lower().split()))
        for t in seen:
            open_seen[t] = open_seen.get(t, 0) + 1
    out["daily_notes"] = {"value": len(notes), "source": key, "date_format": hint}
    out["weekend_days"] = {"value": sum(1 for d in days if d.weekday() >= 5), "source": key, "dated_days": len(days),
                           "unparsed_names": unparsed}
    late = sorted(((c, t) for t, c in open_seen.items() if c >= 3), reverse=True)
    out["overdue_tasks"] = {"value": len(late), "source": key, "rule": "same open checkbox text in 3+ notes",
                            "items": [{"text": t[:120], "notes": c} for c, t in late[:10]]}
    out["handoffs"] = {"value": heads, "source": key, "headings": headings}


def task_metrics(ctx, out):
    done = opn = 0
    used, reasons = [], {}
    for key in ("sources.taskboard", "queues.todo"):
        p, bad = usable(ctx, key, False)
        if bad:
            reasons[key] = bad["reason"]
            continue
        used.append(key)
        for ln in read(p).splitlines():
            done += 1 if CHECK_DONE.search(ln) else 0
            opn += 1 if CHECK_OPEN.search(ln) else 0
    if not used:
        out["tasks"] = {"value": None, "source": "sources.taskboard,queues.todo", "reason": "; ".join(
            "%s %s" % kv for kv in sorted(reasons.items()))}
        return
    pct = round(100.0 * done / (done + opn), 1) if done + opn else None
    out["tasks"] = {"value": pct, "unit": "percent done", "done": done, "open": opn, "source": ",".join(used),
                    "skipped": reasons}


def ts_of(row):
    try:
        return parse_ts(str(row.get("ts", "")))
    except ValueError:
        return None


def parse_ts(s):
    m = re.fullmatch(r"(\d{2})(\d{2})(\d{2})-(\d{2})(\d{2})(\d{2})", s)
    if m:
        a = [int(x) for x in m.groups()]
        return datetime.datetime(2000 + a[2], a[1], a[0], a[3], a[4], a[5])
    d = datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
    return d.astimezone().replace(tzinfo=None) if d.tzinfo else d


def classify(row, fmt):
    """(class or None, event name, session id, start|end|None)."""
    if fmt == "auto":
        fmt = "legacy-ev" if "ev" in row else "audit-log"
    if fmt == "legacy-ev":
        ev = str(row.get("ev", ""))
        cls = LEGACY.get(ev) or ("warn" if ev.endswith("-warn") else None)
    else:
        ev = str(row.get("event") or row.get("kind") or "")
        dec = str(row.get("decision") or "")
        cls = {"PostToolUseFailure": "error", "PermissionDenied": "deny"}.get(ev) if row.get("kind") == "event" else None
        if row.get("kind") == "guard":
            cls = "deny" if dec == "deny" else ("warn" if dec in ("warn", "ask") else None)
    edge = {"SessionStart": "start", "SessionEnd": "end"}.get(ev)
    return cls, ev, row.get("session"), edge


def ledger_metrics(ctx, out):
    key = "audit.ledger_files"
    files = ctx.get(key) or []
    if not files:
        out["ledger_events"] = none(key, "not configured")
        out["session_hours"] = none(key, "not configured")
        return
    counts = {"error": 0, "deny": 0, "warn": 0, "paid": 0}
    by_event, lines, bad, read_any, reasons, spans = {}, 0, 0, False, [], {}
    for item in files:
        p, fmt = item.get("path"), item.get("format", "auto")
        if not p or ctx.blocked(p):
            reasons.append("%s isolated" % p)
            continue
        if not os.path.isfile(p):
            reasons.append("%s not found" % p)
            continue
        read_any = True
        with open(p, encoding="utf-8", errors="replace") as f:
            for raw in f:
                try:
                    row = json.loads(raw)
                except ValueError:
                    bad += 1
                    continue
                if not isinstance(row, dict):
                    bad += 1
                    continue
                t = ts_of(row)
                if t is None or (ctx.cut is not None and t <= ctx.cut) or t > ctx.now:
                    continue
                lines += 1
                cls, ev, sid, edge = classify(row, fmt)
                by_event[ev] = by_event.get(ev, 0) + 1
                if cls:
                    counts[cls] += 1
                if edge and sid:
                    spans.setdefault(sid, {})[edge] = t
    if not read_any:
        out["ledger_events"] = none(key, "; ".join(reasons) or "not found")
        out["session_hours"] = none(key, "; ".join(reasons) or "not found")
        return
    top = dict(sorted(by_event.items(), key=lambda kv: (-kv[1], kv[0]))[:10])
    out["ledger_events"] = dict(counts, value=counts["error"] + counts["deny"], source=key, events=lines,
                                bad_lines=bad, by_event=top)
    dur = [(s["end"] - s["start"]).total_seconds() / 3600.0 for s in spans.values()
           if "start" in s and "end" in s and s["end"] >= s["start"]]
    if dur:
        out["session_hours"] = {"value": round(sum(dur) / len(dur), 2), "unit": "average hours", "sessions": len(dur),
                                "over_8h": sum(1 for d in dur if d > 8), "source": key}
    else:
        out["session_hours"] = none(key, "no session with both a start and an end event")


def folder_metrics(ctx, out):
    stale = ctx.get("approval_gates.stale_days") or 3
    for name, key in (("content_published", "queues.outbox.published"), ("content_pending", "queues.outbox.pending")):
        p, bad = usable(ctx, key, True)
        if bad:
            out[name] = bad
            continue
        items = [os.path.join(p, n) for n in sorted(os.listdir(p)) if os.path.isdir(os.path.join(p, n))
                 and not ctx.blocked(os.path.join(p, n))]
        rec = {"value": sum(1 for i in items if ctx.recent(i)), "source": key}
        if name == "content_pending":
            old = ctx.now - datetime.timedelta(days=stale)
            rec.update(total=len(items), stale_days=stale,
                       stale=sum(1 for i in items if datetime.datetime.fromtimestamp(os.path.getmtime(i)) < old))
        out[name] = rec
    p, bad = usable(ctx, "sources.proposals", True)
    out["proposals"] = bad or {"value": len(ctx.files(p)), "source": "sources.proposals"}
    p, bad = usable(ctx, "queues.lessons", False)
    if bad:
        out["lesson_candidates"] = bad
    else:
        text = read(p)
        m = re.search(r"^## Pending Review\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
        part = m.group(1) if m else text
        out["lesson_candidates"] = {"value": len(re.findall(r"^### ", part, re.M)), "source": "queues.lessons",
                                    "section": "Pending Review" if m else "whole file"}


def spend_metrics(ctx, out):
    b = ctx.prof["budget"]
    month = ctx.now.strftime("%Y-%m")
    excl = [re.compile(x, re.I) for x in (b.get("excluded") or []) if isinstance(x, str)]
    skip = lambda name: any(r.search(str(name or "")) for r in excl)
    total, rows, unknown, used = 0.0, 0, 0, []
    led = os.path.join(b.get("spend_dir") or "", "ledger.jsonl")
    if b.get("spend_dir") and os.path.isfile(led) and not ctx.blocked(led):
        used.append("budget.spend_dir")
        api, void = [], set()
        for raw in read(led).splitlines():
            try:
                r = json.loads(raw)
            except ValueError:
                continue
            if isinstance(r, dict) and r.get("kind") == "status" and r.get("status") in ("void", "refunded"):
                void.add(r.get("ref"))
            elif isinstance(r, dict) and r.get("kind") == "api":
                api.append(r)
        for r in api:
            try:
                if parse_ts(str(r.get("ts", ""))).strftime("%Y-%m") != month or r.get("id") in void or skip(r.get("provider")):
                    continue
            except ValueError:
                continue
            rows += 1
            if isinstance(r.get("amount_usd"), (int, float)):
                total += r["amount_usd"]
            else:
                unknown += 1
    lf = b.get("legacy_file")
    if lf and os.path.isfile(lf) and not ctx.blocked(lf):
        try:
            data = json.loads(read(lf))
        except ValueError:
            data = {}
        ents = data.get("entries") if isinstance(data, dict) else data
        used.append("budget.legacy_file")
        for e in ents if isinstance(ents, list) else []:
            if not isinstance(e, dict) or str(e.get("period") or e.get("month") or "") != month or skip(e.get("category")):
                continue
            rows += 1
            if isinstance(e.get("amount_usd"), (int, float)):
                total += e["amount_usd"]
            else:
                unknown += 1
    if not used:
        out["spend"] = none("budget.spend_dir", "no spend records")
        return
    cap = b.get("cap_usd")
    out["spend"] = {"value": round(total, 2), "unit": b.get("currency", "USD"), "month": month, "rows": rows,
                    "unknown_amounts": unknown, "cap": cap, "pct": round(100.0 * total / cap, 1) if cap else None,
                    "source": ",".join(used)}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Work-pattern metrics for the coach command (read-only).")
    ap.add_argument("--period", choices=sorted(DAYS), default="week")
    ap.add_argument("--now", help="reference time, ISO (default: now, local time)")
    ap.add_argument("--cwd", help="directory the command runs in (default: the current one)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        now = datetime.datetime.fromisoformat(a.now) if a.now else datetime.datetime.now()
    except ValueError:
        print("coach_metrics: --now must be ISO, e.g. 2026-10-14T12:00:00", file=sys.stderr)
        return 2
    now = now.astimezone().replace(tzinfo=None) if now.tzinfo else now
    am = load_profile_module()
    res = {"period": a.period, "days": DAYS[a.period], "now": now.isoformat(timespec="seconds")}
    if am is None:
        res.update(status="needs-input", missing=list(USER_KEYS), reason="profile reader not found")
        return emit(res, a.json, 5)
    prof = am.load()
    if prof["_meta"]["errors"]:
        res.update(status="invalid", errors=prof["_meta"]["errors"])
        return emit(res, a.json, 2)
    state = am.isolation_state()
    if state["error"] or am.is_isolated(os.path.abspath(a.cwd or os.getcwd()), state):
        res.update(status="isolated", reason=state["error"] or "the working directory is isolated: coach does not run here")
        return emit(res, a.json, 3)
    missing = am.require(USER_KEYS, prof=prof)["missing"]
    res.update(lang=prof["locale"]["lang"], date_format=prof["locale"]["date_format"], missing=missing)
    if not prof["_meta"]["exists"] or len(missing) == len(USER_KEYS):
        res["status"] = "needs-input"
        return emit(res, a.json, 5)
    ctx = Ctx(am, prof, state, now, DAYS[a.period])
    out = {}
    note_metrics(ctx, out)
    task_metrics(ctx, out)
    ledger_metrics(ctx, out)
    folder_metrics(ctx, out)
    spend_metrics(ctx, out)
    enabled = (prof.get("coach") or {}).get("enabled_metrics")
    keep = [m for m in METRICS if not enabled or m in enabled]
    res.update(status="ok", metrics={m: out[m] for m in keep},
               no_data=[m for m in keep if out[m].get("value") is None])
    return emit(res, a.json, 0)


def emit(res, as_json, code):
    if as_json:
        print(json.dumps(res, ensure_ascii=False, indent=1, sort_keys=True))
    else:
        print("coach metrics: %s, period %s" % (res["status"], res["period"]))
        for k, v in (res.get("metrics") or {}).items():
            print("  %-18s %s  (%s%s)" % (k, "no data" if v.get("value") is None else v["value"], v.get("source"),
                                          ", " + v["reason"] if v.get("reason") else ""))
        for k in ("missing", "reason", "errors"):
            if res.get(k):
                print("  %s: %s" % (k, res[k]))
    return code


if __name__ == "__main__":
    sys.exit(main())
