#!/usr/bin/env python3
"""Deadline arithmetic for notification duties, from quoted provisions only.

Standard library only, no network. The script knows no legal periods. Each duty
carries the provision's own words (quoted_text), the trigger event the
provision attaches the clock to, that entity's own trigger timestamp with a UTC
offset, the period read from the quote, and the official source URL. The script
shows the arithmetic per entity and duty, sorts by deadline and flags anything
ungrounded.

Input JSON:
{
  "incident_ref": "INC-7",
  "duties": [
    {"entity": "Entity A", "regime": "GDPR", "duty": "Art. 33(1) notification to the lead supervisory authority",
     "quoted_text": "<verbatim sentence from the fetched provision>",
     "trigger_event": "controller became aware of the personal data breach",
     "trigger_time": "2026-10-01T09:30:00+03:00", "trigger_confidence": "confirmed",
     "period": {"hours": 72},                        # one of hours | days | months | working_days
     "display_tz": "Europe/Istanbul",                # optional IANA zone for the local column
     "source_url": "https://eur-lex.europa.eu/eli/reg/2016/679/oj"}
  ]
}

Flags:
  UNGROUNDED  no quoted_text, no trigger_event or no source_url  (exit 1)
  INVALID     timestamp without offset, unknown period unit       (exit 1)
  SOURCE      source_url fails the official-publisher check       (exit 1)
  CHECK       the period number does not appear in the quote (translation or paraphrase?)
  MANUAL      working-day periods: national holiday calendars differ, compute by hand
  ESTIMATED   the trigger time is an estimate; recompute when confirmed

Usage:
    python3 notify_clock.py duties.json [--now 2026-10-02T12:00:00+00:00] [--output json]
"""

import argparse
import calendar
import datetime as dt
import json
import os
import re
import sys
from typing import Any, Dict, List, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import source_check  # noqa: E402

try:
    from zoneinfo import ZoneInfo
except ImportError:  # Python < 3.9
    ZoneInfo = None

WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine",
         10: "ten", 12: "twelve", 14: "fourteen", 15: "fifteen", 24: "twenty-four", 30: "thirty", 72: "seventy-two"}


def add_months(t: dt.datetime, months: int) -> dt.datetime:
    idx = t.month - 1 + months
    y, m = t.year + idx // 12, idx % 12 + 1
    return t.replace(year=y, month=m, day=min(t.day, calendar.monthrange(y, m)[1]))


def parse_time(s: str) -> dt.datetime:
    t = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError("timestamp needs a UTC offset")
    return t


def number_in_quote(n: int, quote: str) -> bool:
    q = quote.lower()
    return bool(re.search(rf"(?<!\d){n}(?!\d)", q)) or (n in WORDS and WORDS[n] in q)


def compute(d: Dict[str, Any], allow: set, now: Optional[dt.datetime]) -> Dict[str, Any]:
    flags: List[str] = []
    out = {k: d.get(k) for k in ("entity", "regime", "duty", "trigger_event", "trigger_time", "source_url")}
    for k in ("quoted_text", "trigger_event", "source_url"):
        if not d.get(k):
            flags.append(f"UNGROUNDED: {k} missing")
    if d.get("source_url"):
        r = source_check.check(d["source_url"], allow)
        if r["ok"] != "yes":
            flags.append(f"SOURCE: {r['reason']}")
    if d.get("trigger_confidence", "confirmed") != "confirmed":
        flags.append("ESTIMATED: trigger time is an estimate; recompute when confirmed")
    period = d.get("period") or {}
    if len(period) != 1:
        flags.append("INVALID: period must have exactly one unit")
        out.update(deadline_utc=None, arithmetic=None, flags=flags)
        return out
    unit, value = next(iter(period.items()))
    try:
        start = parse_time(d.get("trigger_time", ""))
    except (ValueError, TypeError) as e:
        flags.append(f"INVALID: trigger_time {e}")
        out.update(deadline_utc=None, arithmetic=None, flags=flags)
        return out
    value = int(value)
    if d.get("quoted_text") and not number_in_quote(value, d["quoted_text"]):
        flags.append(f"CHECK: '{value}' not found in the quoted text")
    if unit == "hours":
        end = start + dt.timedelta(hours=value)
    elif unit == "days":
        end = start + dt.timedelta(days=value)
    elif unit == "months":
        end = add_months(start, value)
    elif unit == "working_days":
        flags.append("MANUAL: working-day period; apply the member state's holiday calendar by hand")
        out.update(deadline_utc=None, arithmetic=f"{start.isoformat()} + {value} working days = compute by hand", flags=flags)
        return out
    else:
        flags.append(f"INVALID: unknown unit {unit}")
        out.update(deadline_utc=None, arithmetic=None, flags=flags)
        return out
    end_utc = end.astimezone(dt.timezone.utc)
    out["deadline_utc"] = end_utc.isoformat()
    out["deadline_trigger_offset"] = end.isoformat()
    tz = d.get("display_tz")
    if tz and ZoneInfo:
        try:
            out["deadline_local"] = end_utc.astimezone(ZoneInfo(tz)).isoformat() + f" ({tz})"
        except Exception:
            flags.append(f"CHECK: unknown display_tz {tz}")
    out["arithmetic"] = f"{start.isoformat()} + {value} {unit} = {end.isoformat()}"
    if now:
        left = end_utc - now.astimezone(dt.timezone.utc)
        hours = left.total_seconds() / 3600
        out["hours_left"] = round(hours, 1)
        out["status"] = "OVERDUE" if hours < 0 else ("DUE <24h" if hours < 24 else "open")
    out["flags"] = flags
    return out


def run(doc: Dict[str, Any], now: Optional[dt.datetime], allow: set) -> Dict[str, Any]:
    rows = [compute(d, allow, now) for d in doc.get("duties", [])]
    rows.sort(key=lambda r: (r.get("deadline_utc") is None, r.get("deadline_utc") or ""))
    blocking = [r for r in rows if any(f.split(":")[0] in ("UNGROUNDED", "INVALID", "SOURCE") for f in r["flags"])]
    return {"incident_ref": doc.get("incident_ref"), "now": now.isoformat() if now else None,
            "duties": rows, "blocking_issues": len(blocking),
            "note": "Deadlines are arithmetic on quoted provisions and each entity's own trigger time. Not legal advice."}


def main() -> int:
    ap = argparse.ArgumentParser(description="Deadline arithmetic from quoted notification provisions.")
    ap.add_argument("path")
    ap.add_argument("--now", help="ISO timestamp with offset; default: current UTC time")
    ap.add_argument("--allow-file", help="extra official domains, one per line")
    ap.add_argument("--output", choices=("text", "json"), default="text")
    a = ap.parse_args()
    try:
        with open(a.path, encoding="utf-8") as f:
            doc = json.load(f)
        now = parse_time(a.now) if a.now else dt.datetime.now(dt.timezone.utc)
        allow = source_check.load_allow(a.allow_file)
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    r = run(doc, now, allow)
    if a.output == "json":
        print(json.dumps(r, indent=2))
    else:
        print(f"Incident {r['incident_ref']}  now {r['now']}")
        for x in r["duties"]:
            print(f"- [{x['entity']}] {x['regime']}: {x['duty']}")
            print(f"    trigger: {x['trigger_event']} at {x['trigger_time']}")
            print(f"    {x.get('arithmetic')}  -> UTC {x.get('deadline_utc')}  {x.get('deadline_local', '')}  {x.get('status', '')}")
            print(f"    source: {x['source_url']}")
            for fl in x["flags"]:
                print(f"    ! {fl}")
        print(r["note"])
    return 1 if r["blocking_issues"] else 0


if __name__ == "__main__":
    sys.exit(main())
