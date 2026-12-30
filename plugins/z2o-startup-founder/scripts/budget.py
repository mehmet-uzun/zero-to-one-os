#!/usr/bin/env python3
"""z2o-startup-founder budget: per-app buckets and the global cap (ARCHITECTURE 4.2, 4.3, 5.5, 6.3, 6.4, 9.2 decision 10).

Three fixed buckets live per app in state.json `budget` (caps written at F0, approved at K0):
  tooling             monthly_usd           spent = events of the current calendar month; counts to the global cap
  legal_registration  one_time_usd          spent = all events (one-time budget)
  ad_spend            monthly_cap_usd       spent = events of the current month
                      weekly_limit_usd      spent = events of the current ISO week (always ask)
Global cap: profile budget.cap_usd (monthly), counted bucket appbuilder.budget.global_cap_bucket (default tooling).
This script cannot see the global ledger; it reports the app's own share of that bucket against the cap and the
profile's ledger status command (budget.commands.status) for the caller to run. budget.cap_usd null: every paid call
in that bucket is asked (ask_each_call). Thresholds: profile budget.warn_pct (80) and budget.stop_pct (100).

A bucket cap of null means "not set": every paid call is asked; a cap of 0 is valid and any spend above it stops.
State per row: no_cap, ok, warn (pct >= warn_pct), stop (pct >= stop_pct).

Profile values are read only through appbuilder_config.py (its _am_profile reader); a missing or broken profile
gives the defaults above. state.json is written atomically (indent 2, UTF-8).

CLI:
  status PATH [--date YYYY-MM-DD] [--json]
  add PATH --bucket B --usd N --item TEXT [--approved-by NAME] [--approval PACKET] [--source estimate|invoice|platform_export]
          [--date YYYY-MM-DD] [--record] [--json]
      --record also writes the paid call to the global ledger with appbuilder.budget.record_command or, when that
      is null, profile budget.commands.record; only for the global cap bucket. The command is split like a shell
      line (no shell); tokens may hold {usd}, {item}, {bucket}, {date}, {slug}; without any placeholder the usd and
      the prefixed item ("<slug>: <item>", or budget.tooling.item_prefix) are appended. No command: state only.
Exit codes: 0 ok, 1 record error (state unreadable or not writable, missing bucket, ledger command failed),
2 usage, 8 warn threshold reached, 9 stop threshold reached (add records first, then reports the threshold).
"""
import argparse, datetime, importlib.util, json, os, re, shlex, subprocess, sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
BUCKETS = ["tooling", "legal_registration", "ad_spend"]
SOURCES = ["estimate", "invoice", "platform_export"]
_CFG = []


class RecordError(Exception):
    pass


class UsageError(Exception):
    pass


def cfg_module():
    if not _CFG:
        spec = importlib.util.spec_from_file_location("appb_appbuilder_config", str(SCRIPTS / "appbuilder_config.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _CFG.append(m)
    return _CFG[0]


def settings(env=None):
    """Budget settings from the profile (fail-safe)."""
    out = {"cap_usd": None, "warn_pct": 80, "stop_pct": 100, "on_cap": "deny", "status_command": None,
           "record_command": None, "global_cap_bucket": "tooling", "approver": None, "notice": "WARNING (budget)"}
    cfg = cfg_module()
    try:
        ab = cfg.load(env, warn=False)
        out["global_cap_bucket"] = ab["budget"]["global_cap_bucket"]
        out["record_command"] = ab["budget"]["record_command"]
    except Exception:
        pass
    try:
        P = cfg.reader()
        prof = P.load(os.environ if env is None else env) if P is not None else {}
    except Exception:
        prof = {}
    b = prof.get("budget") or {}
    if isinstance(b.get("cap_usd"), (int, float)) and not isinstance(b.get("cap_usd"), bool):
        out["cap_usd"] = b["cap_usd"]
    for k in ("warn_pct", "stop_pct"):
        if isinstance(b.get(k), int) and not isinstance(b.get(k), bool):
            out[k] = b[k]
    if out["warn_pct"] >= out["stop_pct"]:
        out["warn_pct"], out["stop_pct"] = 80, 100
    if b.get("on_cap") in ("deny", "ask"):
        out["on_cap"] = b["on_cap"]
    cmds = b.get("commands") or {}
    out["status_command"] = cmds.get("status")
    if out["record_command"] is None:
        out["record_command"] = cmds.get("record")
    ag = prof.get("approval_gates") or {}
    out["approver"] = ag.get("approver")
    notices = ag.get("notices")
    if isinstance(notices, dict) and "budget" in notices:
        n = notices.get("budget")
        out["notice"] = n if isinstance(n, str) else ""
    return out


def read_state(path):
    p = Path(path)
    try:
        st = json.loads(p.read_text(encoding="utf-8"))
    except OSError as e:
        raise RecordError("state file cannot be read: %s (%s)" % (p, e.__class__.__name__))
    except ValueError as e:
        raise RecordError("state file is not valid JSON: %s (%s)" % (p, e))
    if not isinstance(st, dict) or not isinstance(st.get("budget"), dict):
        raise RecordError("state file has no budget object: %s" % p)
    return st


def write_state(path, st):
    p = Path(path)
    tmp = p.with_name(".%s.tmp-%d" % (p.name, os.getpid()))
    try:
        tmp.write_text(json.dumps(st, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(str(tmp), str(p))
    except OSError as e:
        raise RecordError("state file cannot be written: %s (%s)" % (p, e.__class__.__name__))


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _parse_date(s):
    try:
        return datetime.datetime.strptime(s, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def _row(bid, period, spent, cap, s, note=None):
    if cap is None:
        pct, state = None, "no_cap"
    elif cap == 0:
        pct = 0.0 if spent == 0 else None
        state = "ok" if spent == 0 else "stop"
        if spent:
            note = "tavan 0, harcama var"
    else:
        pct = round(100.0 * spent / cap, 1)
        state = "stop" if pct >= s["stop_pct"] else ("warn" if pct >= s["warn_pct"] else "ok")
    r = {"id": bid, "period": period, "spent_usd": round(spent, 2), "cap_usd": cap, "pct": pct, "state": state,
         "ask_each_call": cap is None}
    if note:
        r["note"] = note
    return r


def status(path, d=None, env=None):
    d = d or datetime.date.today()
    st = read_state(path)
    s = settings(env)
    b = st["budget"]
    month = d.strftime("%Y-%m")
    y, w, _ = d.isocalendar()
    events = [e for e in b.get("events") or [] if isinstance(e, dict) and _num(e.get("usd"))]
    bad = [e for e in b.get("events") or [] if not (isinstance(e, dict) and _num(e.get("usd")) and _parse_date(e.get("date")))]

    def total(bucket, pred):
        return float(sum(e["usd"] for e in events if e.get("bucket") == bucket and _parse_date(e.get("date")) and pred(_parse_date(e["date"]))))

    def cap(group, key):
        v = (b.get(group) or {}).get(key)
        return v if _num(v) else None

    in_month = lambda x: x.strftime("%Y-%m") == month
    in_week = lambda x: x.isocalendar()[:2] == (y, w)
    rows = [
        _row("tooling", month, total("tooling", in_month), cap("tooling", "monthly_usd"), s),
        _row("legal_registration", "toplam", total("legal_registration", lambda x: True), cap("legal_registration", "one_time_usd"), s),
        _row("ad_spend", month, total("ad_spend", in_month), cap("ad_spend", "monthly_cap_usd"), s),
        _row("ad_spend", "%04d-W%02d" % (y, w), total("ad_spend", in_week), cap("ad_spend", "weekly_limit_usd"), s),
    ]
    gb = s["global_cap_bucket"]
    glob = {"bucket": gb, "cap_usd": s["cap_usd"], "month": month, "on_cap": s["on_cap"],
            "ledger_status_command": s["status_command"], "ask_each_call": gb is not None and s["cap_usd"] is None}
    if gb is not None:
        share = total(gb, in_month)
        g = _row("global:" + gb, month, share, s["cap_usd"], s, "yalnız bu app'in payı; global defter ayrıca okunur")
        glob.update({"app_spent_usd": g["spent_usd"], "app_share_pct": g["pct"], "state": g["state"]})
    else:
        glob.update({"app_spent_usd": None, "app_share_pct": None, "state": "none"})
    states = [r["state"] for r in rows] + [glob["state"]]
    level = "stop" if "stop" in states else ("warn" if "warn" in states else "ok")
    return {"app": st.get("app"), "date": d.isoformat(), "warn_pct": s["warn_pct"], "stop_pct": s["stop_pct"],
            "buckets": rows, "global": glob, "level": level, "caps_approved": bool(b.get("caps_approved")),
            "invalid_events": len(bad), "notice": s["notice"]}


def exit_for(level):
    return 9 if level == "stop" else (8 if level == "warn" else 0)


def _notice(r):
    if r["level"] == "ok" or not r.get("notice"):
        return
    parts = ["%s %s%s" % (x["id"], x["period"], (" %d%%" % round(x["pct"])) if x["pct"] is not None else "")
             for x in r["buckets"] if x["state"] in ("warn", "stop")]
    if r["global"].get("state") in ("warn", "stop"):
        parts.append("global %s" % r["global"]["bucket"])
    word = "durdur eşiği" if r["level"] == "stop" else "uyarı eşiği"
    print("%s: %s: %s" % (r["notice"], word, ", ".join(parts)), file=sys.stderr)


def _record_global(cmd, ev, slug, item_prefix):
    item = (item_prefix if item_prefix is not None else ("%s: " % slug if slug else "")) + ev["item"]
    vals = {"usd": ("%g" % ev["usd"]), "item": item, "bucket": ev["bucket"], "date": ev["date"], "slug": slug or ""}
    toks = shlex.split(cmd)
    if not toks:
        raise RecordError("record command is empty")
    has = any(re.search(r"\{(usd|item|bucket|date|slug)\}", t) for t in toks)
    args = [re.sub(r"\{(usd|item|bucket|date|slug)\}", lambda m: vals[m.group(1)], t) for t in toks]
    if not has:
        args += [vals["usd"], item]
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as e:
        raise RecordError("global ledger command failed: %s" % e.__class__.__name__)
    if p.returncode != 0:
        raise RecordError("global ledger command exit %d: %s" % (p.returncode, (p.stderr or p.stdout).strip()[:200]))
    return args


def add(path, bucket, usd, item, approved_by=None, approval=None, source=None, d=None, record=False, env=None):
    if bucket not in BUCKETS:
        raise UsageError("unknown bucket: %s (one of %s)" % (bucket, ", ".join(BUCKETS)))
    if not _num(usd) or usd < 0:
        raise UsageError("--usd must be a number >= 0")
    if not item or not item.strip():
        raise UsageError("--item must not be empty")
    if source is not None and source not in SOURCES:
        raise UsageError("--source must be one of %s" % ", ".join(SOURCES))
    d = d or datetime.date.today()
    st = read_state(path)
    b = st["budget"]
    if not isinstance(b.get(bucket), dict):
        raise RecordError("state budget has no %s bucket" % bucket)
    s = settings(env)
    ev = {"date": d.isoformat(), "bucket": bucket, "usd": usd, "item": item.strip(),
          "approved_by": approved_by if approved_by else s["approver"]}
    if approval:
        ev["approval"] = approval
    if source:
        ev["source"] = source
    notes = []
    if record:
        ev["recorded_global"] = False
        if bucket != s["global_cap_bucket"]:
            notes.append("--record: %s global tavana sayılmaz; yalnız state" % bucket)
        elif not s["record_command"]:
            notes.append("--record: kayıt komutu yok (appbuilder.budget.record_command, budget.commands.record); yalnız state")
    b.setdefault("events", []).append(ev)
    if isinstance(st.get("updated"), str) and re.match(r"^\d{4}-\d{2}-\d{2}$", st["updated"]):
        st["updated"] = d.isoformat()
    write_state(path, st)
    err = None
    if record and bucket == s["global_cap_bucket"] and s["record_command"]:
        try:
            _record_global(s["record_command"], ev, st.get("app"), (b.get("tooling") or {}).get("item_prefix"))
            ev["recorded_global"] = True
            write_state(path, st)
        except RecordError as e:
            err = str(e)
    r = status(path, d, env)
    r["added"] = ev
    r["notes"] = notes
    if err:
        r["record_error"] = err
    return r


def _print_status(r):
    print("| Kova | Dönem | Harcanan (USD) | Tavan (USD) | Yüzde | Durum |")
    print("|---|---|---|---|---|---|")
    for x in r["buckets"]:
        print("| %s | %s | %s | %s | %s | %s |" % (x["id"], x["period"], x["spent_usd"], "-" if x["cap_usd"] is None else x["cap_usd"],
                                                 "-" if x["pct"] is None else "%s%%" % x["pct"], x["state"]))
    g = r["global"]
    print("\nGlobal tavan: kova %s, tavan %s, bu app'in payı %s USD (%s), durum %s%s" % (
        g["bucket"], "yok (her ücretli çağrı sorulur)" if g["cap_usd"] is None else g["cap_usd"], g["app_spent_usd"],
        "-" if g["app_share_pct"] is None else "%s%%" % g["app_share_pct"], g["state"],
        "; defter: %s" % g["ledger_status_command"] if g.get("ledger_status_command") else ""))
    print("Eşikler: uyarı %d%%, durdur %d%%. Sonuç: %s" % (r["warn_pct"], r["stop_pct"], r["level"]))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="budget.py", description="z2o-startup-founder per-app budget buckets")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("status")
    p.add_argument("path")
    p.add_argument("--date")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("add")
    p.add_argument("path")
    p.add_argument("--bucket", required=True)
    p.add_argument("--usd", required=True)
    p.add_argument("--item", required=True)
    p.add_argument("--approved-by")
    p.add_argument("--approval")
    p.add_argument("--source")
    p.add_argument("--date")
    p.add_argument("--record", action="store_true")
    p.add_argument("--json", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    if not a.cmd:
        ap.print_usage(sys.stderr)
        return 2
    try:
        d = None
        if a.date:
            d = _parse_date(a.date)
            if d is None:
                raise UsageError("--date must be YYYY-MM-DD")
        if a.cmd == "status":
            r = status(a.path, d)
        else:
            try:
                usd = float(a.usd)
            except ValueError:
                raise UsageError("--usd must be a number")
            if usd != usd or usd in (float("inf"), float("-inf")):
                raise UsageError("--usd must be a finite number")
            r = add(a.path, a.bucket, int(usd) if usd.is_integer() else usd, a.item, a.approved_by, a.approval, a.source, d, a.record)
    except UsageError as e:
        print("budget.py: %s" % e, file=sys.stderr)
        return 2
    except RecordError as e:
        print("budget.py: %s" % e, file=sys.stderr)
        return 1
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        if a.cmd == "add":
            print("kayıt: %s %s USD, %s" % (r["added"]["bucket"], r["added"]["usd"], r["added"]["item"]))
        _print_status(r)
    for n in r.get("notes", []):
        print("budget.py: %s" % n, file=sys.stderr)
    _notice(r)
    if r.get("record_error"):
        print("budget.py: %s" % r["record_error"], file=sys.stderr)
        return 1
    return exit_for(r["level"])


if __name__ == "__main__":
    sys.exit(main())
