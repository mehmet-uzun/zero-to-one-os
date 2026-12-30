#!/usr/bin/env python3
"""cron_check.py: validate and explain one cron expression (stdlib only, no network).

Accepts 5 fields (minute hour day-of-month month day-of-week), optionally 6 fields
with seconds FIRST (node-cron, Spring style), or a preset (@hourly, @daily, ...).
Names (jan-dec, sun-sat) and day-of-week 0-7 (0 and 7 are Sunday) are accepted.

Semantics follow Vixie cron: when BOTH day-of-month and day-of-week are restricted
(neither starts with '*'), a day matches if EITHER matches (OR). Otherwise both
must match (AND). Local wall-clock DST semantics: a nonexistent local time is
skipped, a repeated local time fires twice.

Usage:
  cron_check.py --cron "0 9 * * 1-5" --timezone Europe/Berlin
  cron_check.py --cron "*/15 * * * *" --count 5 --json
  cron_check.py --cron "30 2 * * *" --timezone America/New_York --from 2026-03-07T00:00
  cron_check.py --selftest

Exit codes: 0 valid, 1 invalid expression or timezone, 2 usage error.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
except ImportError:  # Python < 3.9
    ZoneInfo = None  # type: ignore
    ZoneInfoNotFoundError = Exception  # type: ignore

PRESETS = {
    "@yearly": "0 0 1 1 *", "@annually": "0 0 1 1 *", "@monthly": "0 0 1 * *",
    "@weekly": "0 0 * * 0", "@daily": "0 0 * * *", "@midnight": "0 0 * * *",
    "@hourly": "0 * * * *",
}
FIELD_NAMES = ["second", "minute", "hour", "day-of-month", "month", "day-of-week"]
RANGES = {"second": (0, 59), "minute": (0, 59), "hour": (0, 23),
          "day-of-month": (1, 31), "month": (1, 12), "day-of-week": (0, 7)}
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
DAYS = ["sun", "mon", "tue", "wed", "thu", "fri", "sat"]
MONTH_FULL = ["January", "February", "March", "April", "May", "June", "July", "August",
              "September", "October", "November", "December"]
DAY_FULL = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
MAX_SCAN_DAYS = 3000  # enough for Feb 29 expressions (8-year gap around 2100)


class CronError(ValueError):
    pass


def _value(tok: str, name: str) -> int:
    t = tok.lower()
    if name == "month" and t in MONTHS:
        return MONTHS.index(t) + 1
    if name == "day-of-week" and t in DAYS:
        return DAYS.index(t)
    if not t.isdigit():
        if any(c in tok for c in "LW#?"):
            raise CronError(f"{name}: '{tok}' uses L, W, # or ? which standard cron does not support")
        raise CronError(f"{name}: '{tok}' is not a number or valid name")
    return int(t)


def parse_field(text: str, name: str) -> set[int]:
    lo, hi = RANGES[name]
    out: set[int] = set()
    if text == "":
        raise CronError(f"{name}: empty field")
    for part in text.split(","):
        if part == "":
            raise CronError(f"{name}: empty list item in '{text}'")
        base, slash, step_s = part.partition("/")
        step = 1
        if slash:
            if not step_s.isdigit() or int(step_s) < 1:
                raise CronError(f"{name}: bad step '{part}'")
            step = int(step_s)
        if base == "*":
            a, b = lo, hi
        elif "-" in base:
            x, _, y = base.partition("-")
            a, b = _value(x, name), _value(y, name)
            if a > b:
                raise CronError(f"{name}: range '{part}' runs backwards (wrap-around is not supported)")
        else:
            a = _value(base, name)
            b = hi if slash else a
        if a < lo or b > hi:
            raise CronError(f"{name}: '{part}' is outside {lo}-{hi}")
        out.update(range(a, b + 1, step))
    if name == "day-of-week" and 7 in out:
        out.discard(7)
        out.add(0)
    return out


class Cron:
    def __init__(self, expr: str):
        self.raw = expr.strip()
        e = PRESETS.get(self.raw.lower(), self.raw)
        if e.startswith("@"):
            raise CronError(f"preset '{self.raw}' is not supported (use one of {', '.join(sorted(PRESETS))})")
        self.expr = e
        fields = e.split()
        if len(fields) == 5:
            fields = ["0"] + fields
            self.has_seconds = False
        elif len(fields) == 6:
            self.has_seconds = True
        else:
            raise CronError(f"expected 5 fields (or 6 with seconds first), got {len(fields)}: {expr!r}")
        self.text = dict(zip(FIELD_NAMES, fields))
        errors = []
        self.sets: dict[str, set[int]] = {}
        for n in FIELD_NAMES:
            try:
                self.sets[n] = parse_field(self.text[n], n)
            except CronError as ex:
                errors.append(str(ex))
        if errors:
            raise CronError("; ".join(errors))
        self.dom_star = self.text["day-of-month"].startswith("*")
        self.dow_star = self.text["day-of-week"].startswith("*")
        self.day_or = not self.dom_star and not self.dow_star

    def day_matches(self, d: date) -> bool:
        if d.month not in self.sets["month"]:
            return False
        dom_ok = d.day in self.sets["day-of-month"]
        dow_ok = ((d.weekday() + 1) % 7) in self.sets["day-of-week"]  # Monday=0 -> Sunday=0
        return (dom_ok or dow_ok) if self.day_or else (dom_ok and dow_ok)

    def minute_matches(self, dt: datetime) -> bool:
        """Wall-clock match ignoring seconds (used for DST gap/overlap checks)."""
        return (self.day_matches(dt.date()) and dt.hour in self.sets["hour"]
                and dt.minute in self.sets["minute"])

    def times_per_day(self) -> int:
        return len(self.sets["hour"]) * len(self.sets["minute"]) * len(self.sets["second"])


def get_tz(name: str):
    if name.upper() == "UTC":
        return timezone.utc
    if ZoneInfo is None:
        raise CronError("zoneinfo needs Python 3.9+; use --timezone UTC")
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, OSError):
        raise CronError(f"IANA timezone '{name}' not found (example: Europe/Berlin)")


def instants_for(naive: datetime, tz) -> list[datetime]:
    """Aware datetimes (in tz) for a wall-clock time: [] if skipped, 2 if repeated."""
    d0 = naive.replace(tzinfo=tz, fold=0)
    d1 = naive.replace(tzinfo=tz, fold=1)
    back = d0.astimezone(timezone.utc).astimezone(tz).replace(tzinfo=None)
    if back != naive:
        return []  # DST gap
    if d0.utcoffset() != d1.utcoffset():
        return [d0, d1]  # DST overlap: fires twice
    return [d0]


def next_runs(cron: Cron, tz, start: datetime, count: int) -> list[datetime]:
    runs: list[datetime] = []
    day = start.astimezone(tz).date()
    for _ in range(MAX_SCAN_DAYS):
        if cron.day_matches(day):
            cands = []
            for h in sorted(cron.sets["hour"]):
                for m in sorted(cron.sets["minute"]):
                    for s in sorted(cron.sets["second"]):
                        for inst in instants_for(datetime(day.year, day.month, day.day, h, m, s), tz):
                            if inst.astimezone(timezone.utc) > start.astimezone(timezone.utc) - timedelta(microseconds=1):
                                cands.append(inst)
            cands.sort(key=lambda x: x.astimezone(timezone.utc))
            runs.extend(cands)
            if len(runs) >= count:
                break
        day += timedelta(days=1)
    return runs[:count]


def dst_effects(cron: Cron, tz, start: datetime, horizon_days: int = 400) -> list[dict]:
    """DST transitions in the horizon where the schedule is skipped or fires twice."""
    if tz is timezone.utc:
        return []
    effects = []
    t0 = start.astimezone(timezone.utc).replace(second=0, microsecond=0)
    prev = t0.astimezone(tz).utcoffset()
    for i in range(1, horizon_days + 1):
        t1 = t0 + timedelta(days=i)
        cur = t1.astimezone(tz).utcoffset()
        if cur != prev:
            lo, hi = t1 - timedelta(days=1), t1  # binary search the transition second
            while (hi - lo).total_seconds() > 1:
                mid = lo + (hi - lo) / 2
                if mid.astimezone(tz).utcoffset() == prev:
                    lo = mid
                else:
                    hi = mid
            tr = hi.replace(microsecond=0)
            before_wall = (tr + prev).replace(tzinfo=None)
            after_wall = (tr + cur).replace(tzinfo=None)
            if cur > prev:
                kind, a, b = "gap", before_wall, after_wall
            else:
                kind, a, b = "overlap", after_wall, before_wall
            hits = []
            w = a.replace(second=0)
            while w < b:
                if cron.minute_matches(w):
                    hits.append(w.strftime("%H:%M"))
                w += timedelta(minutes=1)
            if hits:
                effects.append({
                    "kind": kind, "date": a.strftime("%Y-%m-%d"),
                    "window": f"{a.strftime('%H:%M')}-{b.strftime('%H:%M')}",
                    "times": hits[:6],
                    "effect": "skipped (local time does not exist)" if kind == "gap"
                              else "fires twice (local time repeats)",
                })
        prev = cur
    return effects


# ---------- plain-English description ----------

def _compress(vals: list[int], namer) -> str:
    vals = sorted(vals)
    groups, cur = [], [vals[0]]
    for v in vals[1:]:
        if v == cur[-1] + 1:
            cur.append(v)
        else:
            groups.append(cur)
            cur = [v]
    groups.append(cur)
    parts = []
    for g in groups:
        if len(g) >= 3:
            parts.append(f"{namer(g[0])} through {namer(g[-1])}")
        else:
            parts.extend(namer(v) for v in g)
    return ", ".join(parts[:-1]) + (" and " if len(parts) > 1 else "") + parts[-1] if len(parts) > 1 else parts[0]


def _step_of(text: str):
    if text.startswith("*/") and text[2:].isdigit():
        return int(text[2:])
    return None


def describe(cron: Cron) -> str:
    t, s = cron.text, cron.sets
    mins, hrs = sorted(s["minute"]), sorted(s["hour"])
    sec_part = ""
    if cron.has_seconds:
        st = _step_of(t["second"])
        if t["second"] == "*":
            sec_part = "every second"
        elif st:
            sec_part = f"every {st} seconds"
        else:
            sec_part = "at second " + ", ".join(str(x) for x in sorted(s["second"]))
    if t["minute"] == "*" and t["hour"] == "*":
        time = "every minute"
    elif _step_of(t["minute"]) and t["hour"] == "*":
        time = f"every {_step_of(t['minute'])} minutes"
    elif len(mins) == 1 and t["hour"] == "*":
        time = f"at minute {mins[0]} of every hour"
    elif len(mins) == 1 and _step_of(t["hour"]):
        time = f"at minute {mins[0]} of every {_step_of(t['hour'])} hours"
    elif len(mins) * len(hrs) <= 6:
        time = "at " + ", ".join(f"{h:02d}:{m:02d}" for h in hrs for m in mins)
    else:
        time = (f"at minute {_compress(mins, str)} past hour {_compress(hrs, str)}"
                if t["minute"] != "*" else f"every minute during hour {_compress(hrs, str)}")
    if sec_part:
        time = f"{sec_part}, {time}"
    dom = _compress(sorted(s["day-of-month"]), str) if t["day-of-month"] != "*" else ""
    dow = _compress(sorted(s["day-of-week"]), lambda v: DAY_FULL[v]) if t["day-of-week"] != "*" else ""
    mon = _compress(sorted(s["month"]), lambda v: MONTH_FULL[v - 1]) if t["month"] != "*" else ""
    if dom and dow:
        day = f"on day {dom} of the month or on {dow}" if cron.day_or else f"on day {dom} of the month that is also {dow}"
    elif dom:
        day = f"on day {dom} of the month"
    elif dow:
        day = f"on {dow}"
    else:
        day = "every day"
    out = f"{time[0].upper()}{time[1:]}, {day}"
    if mon:
        out += f", in {mon}"
    return out


def day_counts(cron: Cron, start: datetime, tz, days: int = 30) -> list[tuple[str, int]]:
    d0 = start.astimezone(tz).date()
    per = cron.times_per_day()
    return [((d0 + timedelta(days=i)).isoformat(), per if cron.day_matches(d0 + timedelta(days=i)) else 0)
            for i in range(days)]


def warnings_for(cron: Cron, runs_per_day: int, runs: list, dst: list[dict]) -> list[str]:
    w = []
    t, s = cron.text, cron.sets
    if cron.day_or:
        w.append("Both day-of-month and day-of-week are restricted: cron runs when EITHER matches (OR), "
                 "not when both match. To require both, run daily and check the weekday inside the job.")
    if runs_per_day > 100:
        w.append(f"{runs_per_day} runs on each matching day: more than 100 per day, check this is intended.")
    if not runs:
        w.append("No run found in the next ~8 years: the date combination never occurs (for example Feb 30).")
    for n, size in (("second", 60), ("minute", 60), ("hour", 24)):
        st = None
        txt = t[n]
        if txt.startswith("*/") and txt[2:].isdigit():
            st = int(txt[2:])
        if st and st > 1 and size % st != 0:
            w.append(f"{n} step */{st} does not divide {size} evenly: the gap shrinks at the {'hour' if n != 'hour' else 'day'} "
                     "boundary (for example */7 minutes runs at :56 then :00). Use a divisor or list the times.")
    st = _step_of(t["day-of-month"])
    if st and st > 1:
        w.append(f"day-of-month */{st} restarts on day 1 of every month, so gaps across month ends are uneven.")
    if s["minute"] in ({0}, {30}) and len(s["hour"]) <= 24 and not cron.has_seconds:
        w.append(f"Minute :{min(s['minute']):02d} is where most jobs cluster. Prefer an off-peak minute "
                 "such as :07 or :23, and keep jobs in separate 5-minute slots.")
    for e in dst:
        w.append(f"DST {e['kind']} on {e['date']} ({e['window']} local): {', '.join(e['times'])} {e['effect']}.")
    return w


def build_report(expr: str, tzname: str, start: datetime, count: int) -> dict:
    cron = Cron(expr)
    tz = get_tz(tzname)
    runs = next_runs(cron, tz, start, count)
    dst = dst_effects(cron, tz, start)
    per_day = cron.times_per_day()
    cal = day_counts(cron, start, tz)
    active_days = sum(1 for _, c in cal if c)
    return {
        "expression": cron.raw, "normalized": cron.expr, "fields": cron.text,
        "has_seconds": cron.has_seconds, "timezone": tzname,
        "meaning": describe(cron),
        "runs_per_matching_day": per_day,
        "matching_days_next_30": active_days,
        "runs_next_30_days": sum(c for _, c in cal),
        "next_runs": [{"local": r.isoformat(), "utc": r.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")} for r in runs],
        "calendar_30_days": [{"date": d, "runs": c} for d, c in cal],
        "dst_effects": dst,
        "warnings": warnings_for(cron, per_day, runs, dst),
    }


def render_text(r: dict) -> str:
    L = [f"cron:      VALID: {r['expression']}" + (f"  (= {r['normalized']})" if r["normalized"] != r["expression"] else ""),
         f"timezone:  {r['timezone']}",
         f"meaning:   {r['meaning']}",
         f"frequency: {r['runs_per_matching_day']} run(s) per matching day, {r['matching_days_next_30']} matching day(s) "
         f"and {r['runs_next_30_days']} run(s) in the next 30 days",
         "next runs:"]
    for x in r["next_runs"]:
        L.append(f"  {x['local']}   ({x['utc']})")
    if not r["next_runs"]:
        L.append("  none")
    L.append("30-day calendar (YYYY-MM-DD:runs, matching days only):")
    row = [f"{c['date'][5:]}:{c['runs']}" for c in r["calendar_30_days"] if c["runs"]]
    for i in range(0, len(row), 7):
        L.append("  " + "  ".join(row[i:i + 7]))
    if not row:
        L.append("  no matching days")
    if r["warnings"]:
        L.append("warnings:")
        L.extend(f"  - {w}" for w in r["warnings"])
    return "\n".join(L)


def parse_from(text: str | None, tz) -> datetime:
    if not text:
        return datetime.now(timezone.utc)
    dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=tz)


def selftest() -> int:
    fails = []

    def check(name, cond):
        if not cond:
            fails.append(name)

    c = Cron("*/15 0-6 * * 1-5")
    check("steps", c.sets["minute"] == {0, 15, 30, 45} and c.sets["hour"] == set(range(7)))
    check("dow7", Cron("0 0 * * 7").sets["day-of-week"] == {0})
    check("names", Cron("0 9 * jan-mar mon-fri").sets["month"] == {1, 2, 3})
    check("preset", Cron("@daily").expr == "0 0 * * *")
    for bad in ("0 25 * * *", "0 9 * *", "*/0 * * * *", "0 0 L * *", "5-1 * * * *", "0 0 * * fri-mon"):
        try:
            Cron(bad)
            check("bad:" + bad, False)
        except CronError:
            pass
    utc = timezone.utc
    start = datetime(2026, 1, 1, 0, 0, tzinfo=utc)
    r = next_runs(Cron("0 9 * * 1-5"), utc, start, 3)
    check("weekday", [x.day for x in r] == [1, 2, 5])  # Thu, Fri, Mon
    # OR semantics: 13th OR Friday
    r = next_runs(Cron("0 0 13 * 5"), utc, start, 3)
    check("or", [x.day for x in r] == [2, 9, 13])
    check("feb30", next_runs(Cron("0 0 30 2 *"), utc, start, 1) == [])
    check("leap", next_runs(Cron("0 0 29 2 *"), utc, start, 1)[0].year == 2028)
    ny = get_tz("America/New_York")
    s2 = datetime(2026, 3, 7, 0, 0, tzinfo=ny)
    ef = dst_effects(Cron("30 2 * * *"), ny, s2, 30)
    check("gap", ef and ef[0]["kind"] == "gap" and ef[0]["date"] == "2026-03-08")
    runs = next_runs(Cron("30 2 * * *"), ny, s2, 3)
    check("gap-skip", [x.day for x in runs] == [7, 9, 10])
    s3 = datetime(2026, 10, 31, 0, 0, tzinfo=ny)
    ef = dst_effects(Cron("30 1 * * *"), ny, s3, 30)
    check("overlap", ef and ef[0]["kind"] == "overlap")
    runs = next_runs(Cron("30 1 * * *"), ny, s3, 4)
    check("overlap-twice", [x.day for x in runs] == [31, 1, 1, 2] or [x.day for x in runs][:3] == [31, 1, 1])
    check("describe", describe(Cron("0 9 * * 1-5")) == "At 09:00, on Monday through Friday")
    check("describe2", describe(Cron("*/5 * * * *")) == "Every 5 minutes, every day")
    for f in fails:
        print("FAIL", f)
    print("selftest:", "ok" if not fails else f"{len(fails)} failed")
    return 1 if fails else 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate and explain one cron expression.")
    ap.add_argument("--cron", help="5 fields, 6 fields (seconds first) or a preset such as @daily")
    ap.add_argument("--timezone", default="UTC", help="IANA timezone, default UTC")
    ap.add_argument("--count", type=int, default=10, help="number of next runs (default 10)")
    ap.add_argument("--from", dest="start", help="start instant, ISO 8601 (default now); naive = in --timezone")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.cron:
        print("Provide --cron (or --selftest).", file=sys.stderr)
        return 2
    try:
        tz = get_tz(a.timezone)
        start = parse_from(a.start, tz)
        report = build_report(a.cron, a.timezone, start, max(1, min(a.count, 200)))
    except CronError as e:
        if a.json:
            print(json.dumps({"expression": a.cron, "valid": False, "error": str(e)}, indent=2))
        else:
            print(f"cron:      INVALID: {a.cron}\n  - {e}")
        return 1
    except ValueError as e:
        print(f"bad --from value: {e}", file=sys.stderr)
        return 2
    report["valid"] = True
    print(json.dumps(report, indent=2) if a.json else render_text(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
