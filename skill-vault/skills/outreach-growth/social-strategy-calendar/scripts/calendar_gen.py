#!/usr/bin/env python3
"""calendar_gen.py: deterministic content calendar with promo rotation and slot states.

Subcommands
  generate     Build N weeks of slots from a config: weighted round-robin over the
               value pillars, promo slots rotated over the items you promote.
  audit-promo  Report days since the last promo of every item, overdue first.
  advance      Move one slot through the state machine and record the history.

Rules enforced
  - Pillar mix: a deterministic "most behind its target" round-robin per platform, so
    shares are honoured without random streaks. Reproducible: same config, same output.
  - Promo rotation: each promoted item is counted in days since its last promo; items
    over the overdue limit (default 21) are flagged; no two promo days on consecutive
    calendar days; promo share is capped (default 20 percent) and reported.
  - Slot states: draft -> in_review -> approved -> handed_off | published. A slot is
    never "scheduled" by this tool. Without a connector for the platform, the furthest a
    slot goes is handed_off (the approved copy goes to the user's own scheduler);
    published needs a reference read back from the platform (post id or URL).

Config (JSON)
  {"start": "2026-11-02", "weeks": 4,
   "pillars": [{"name": "...", "share": 40}, ...],
   "platforms": [{"name": "linkedin", "posts_per_week": 3, "days": ["Tue","Wed","Thu"],
                  "connector": false}],
   "promo": {"per_week": 1, "overdue_days": 21, "max_share": 0.2,
             "items": [{"name": "...", "last_promoted": "2026-10-01"}]}}

Exit codes: 0 ok / 2 ok with warnings / 3 refused transition or invalid config / 4 input error
Stdlib only. No network.
"""

import argparse
import json
import sys
from datetime import date, timedelta

DAY_INDEX = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}
DAY_NAME = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

STATES = ["draft", "in_review", "approved", "handed_off", "published"]
TRANSITIONS = {
    "draft": {"in_review"},
    "in_review": {"approved", "draft"},
    "approved": {"handed_off", "published", "in_review"},
    "handed_off": {"published"},
    "published": set(),
}
FORBIDDEN_NAMES = {"scheduled", "queued", "posted", "live", "sent"}

SAMPLE = {
    "start": "2026-11-02", "weeks": 4,
    "pillars": [{"name": "Trust debt in analytics", "share": 40},
                {"name": "Modelling decisions", "share": 35},
                {"name": "Hiring the first analyst", "share": 15},
                {"name": "Field notes", "share": 10}],
    "platforms": [{"name": "linkedin", "posts_per_week": 4, "days": ["Mon", "Tue", "Wed", "Thu"],
                   "connector": False},
                  {"name": "x", "posts_per_week": 4, "days": ["Mon", "Tue", "Thu", "Fri"],
                   "connector": False}],
    "promo": {"per_week": 1, "overdue_days": 21, "max_share": 0.2,
              "items": [{"name": "Audit offer", "last_promoted": "2026-10-05"},
                        {"name": "Open-source package", "last_promoted": "2026-09-01"},
                        {"name": "Newsletter", "last_promoted": None}]},
}


class ConfigError(Exception):
    pass


def parse_date(value, label):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ConfigError(f"{label}: expected YYYY-MM-DD, got {value!r}")


def weekday_index(name):
    idx = DAY_INDEX.get(str(name).strip().lower()[:3])
    if idx is None:
        raise ConfigError(f"unknown weekday {name!r}")
    return idx


def pillar_sequence(pillars, length):
    """Deterministic weighted round-robin: pick the pillar furthest below its target."""
    total = sum(max(0.0, float(p.get("share") or 0)) for p in pillars)
    if total <= 0:
        raise ConfigError("pillar shares must sum to more than zero")
    targets = [max(0.0, float(p.get("share") or 0)) / total for p in pillars]
    counts = [0] * len(pillars)
    seq = []
    for n in range(length):
        deficits = [targets[i] * (n + 1) - counts[i] for i in range(len(pillars))]
        best = max(range(len(pillars)), key=lambda i: (deficits[i], -i))
        counts[best] += 1
        seq.append(pillars[best]["name"])
    return seq


def build_slots(cfg, start):
    slots = []
    for plat in cfg["platforms"]:
        name = plat["name"].lower()
        ppw = int(plat.get("posts_per_week", 3))
        days = sorted({weekday_index(d) for d in plat.get("days", ["Mon", "Tue", "Wed", "Thu", "Fri"])})
        use = days[:ppw]
        for w in range(int(cfg["weeks"])):
            for d in use:
                day = start + timedelta(weeks=w, days=(d - start.weekday()) % 7)
                slots.append({"date": day.isoformat(), "weekday": DAY_NAME[day.weekday()],
                              "week": w + 1, "platform": name,
                              "connector": bool(plat.get("connector", False))})
    slots.sort(key=lambda s: (s["date"], s["platform"]))
    for i, s in enumerate(slots, 1):
        s["id"] = f"S{i:03d}"
    return slots


def pick_promo_slots(slots, per_week):
    """Choose promo slots week by week: spread over the week, never on consecutive
    calendar days, balanced so no platform carries all the promo."""
    chosen = []
    chosen_dates = []
    for week in sorted({s["week"] for s in slots}):
        wk = [s for s in slots if s["week"] == week]
        dates = sorted({s["date"] for s in wk})
        for k in range(per_week):
            ideal = round((k + 0.5) * len(dates) / per_week - 0.5)

            def ratio(slot):
                mine = [x for x in slots if x["platform"] == slot["platform"]]
                return sum(1 for x in chosen if x["platform"] == slot["platform"]) / len(mine)

            def ok(slot):
                d = date.fromisoformat(slot["date"])
                return all(abs((d - c).days) > 1 for c in chosen_dates)

            cands = [x for x in wk if x not in chosen and ok(x)]
            if not cands:
                continue
            best = min(cands, key=lambda x: (round(ratio(x), 6), abs(dates.index(x["date"]) - ideal),
                                             x["date"], x["platform"]))
            chosen.append(best)
            chosen_dates.append(date.fromisoformat(best["date"]))
    return sorted(chosen, key=lambda x: (x["date"], x["platform"]))


def generate(cfg):
    warnings = []
    start = parse_date(cfg.get("start"), "start")
    if not cfg.get("pillars"):
        raise ConfigError("at least one pillar is required")
    if not cfg.get("platforms"):
        raise ConfigError("at least one platform is required")
    total_share = sum(float(p.get("share") or 0) for p in cfg["pillars"])
    if abs(total_share - 100) > 2:
        warnings.append(f"pillar shares sum to {total_share:g}, not 100; they were normalised")

    slots = build_slots(cfg, start)
    promo = cfg.get("promo") or {}
    items = [dict(i) for i in promo.get("items", [])]
    per_week = int(promo.get("per_week", 0)) if items else 0
    overdue_days = int(promo.get("overdue_days", 21))
    max_share = float(promo.get("max_share", 0.2))

    last = {}
    for it in items:
        last[it["name"]] = (parse_date(it["last_promoted"], f"last_promoted of {it['name']}")
                            if it.get("last_promoted") else None)

    for s in slots:
        s.update({"kind": "value", "pillar": None, "promo_item": None, "status": "draft",
                  "ref": None, "history": []})

    if per_week:
        promo_slots = pick_promo_slots(slots, per_week)
        for s in promo_slots:
            d = date.fromisoformat(s["date"])
            ranked = sorted(items, key=lambda it: (
                0 if last[it["name"]] is None else 1,
                -(d - last[it["name"]]).days if last[it["name"]] else 0))
            item = ranked[0]
            since = None if last[item["name"]] is None else (d - last[item["name"]]).days
            s.update({"kind": "promo", "promo_item": item["name"],
                      "days_since_last_promo": since,
                      "was_overdue": since is None or since > overdue_days})
            last[item["name"]] = d
        if len(promo_slots) < per_week * int(cfg["weeks"]):
            warnings.append("fewer promo days than requested: the cadence leaves no "
                            "non-consecutive days; raise posts per week or lower promo.per_week")

    for plat in cfg["platforms"]:
        pname = plat["name"].lower()
        value_slots = [s for s in slots if s["platform"] == pname and s["kind"] == "value"]
        for s, pillar in zip(value_slots, pillar_sequence(cfg["pillars"], len(value_slots))):
            s["pillar"] = pillar

    stats = {}
    for plat in cfg["platforms"]:
        pname = plat["name"].lower()
        mine = [s for s in slots if s["platform"] == pname]
        dist = {}
        for s in mine:
            key = s["pillar"] if s["kind"] == "value" else "(promo)"
            dist[key] = dist.get(key, 0) + 1
        promo_n = dist.get("(promo)", 0)
        share = promo_n / len(mine) if mine else 0
        if share > max_share + 1e-9 and promo_n:
            warnings.append(f"{pname}: promo share {share:.0%} is over the {max_share:.0%} cap")
        stats[pname] = {"slots": len(mine), "distribution": dist,
                        "promo_share": round(share, 3)}
        if int(plat.get("posts_per_week", 3)) > len(set(plat.get("days", range(5)))):
            warnings.append(f"{pname}: posts_per_week exceeds the listed days; only "
                            "one slot per listed day is created")

    overdue_items = []
    end = start + timedelta(weeks=int(cfg["weeks"]))
    for it in items:
        ref = last[it["name"]]
        if ref is None or (end - ref).days > overdue_days:
            overdue_items.append(it["name"])
    if overdue_items:
        warnings.append("items still overdue at the end of the window: " + ", ".join(overdue_items))

    return {
        "meta": {"start": start.isoformat(), "end": (end - timedelta(days=1)).isoformat(),
                 "weeks": int(cfg["weeks"]), "slots": len(slots),
                 "pillars": [p["name"] for p in cfg["pillars"]],
                 "rule": "Weight changes proposed by performance analysis apply only after "
                         "the user approves them; edit the pillar shares in the config, then "
                         "regenerate."},
        "stats": stats, "warnings": warnings, "slots": slots,
    }


def audit_promo(cfg, as_of):
    promo = cfg.get("promo") or {}
    overdue_days = int(promo.get("overdue_days", 21))
    rows = []
    for it in promo.get("items", []):
        lp = it.get("last_promoted")
        since = None if not lp else (as_of - parse_date(lp, f"last_promoted of {it['name']}")).days
        rows.append({"item": it["name"], "last_promoted": lp, "days_since": since,
                     "overdue": since is None or since > overdue_days})
    rows.sort(key=lambda r: (not r["overdue"], -(r["days_since"] if r["days_since"] is not None else 10**6)))
    return {"as_of": as_of.isoformat(), "overdue_after_days": overdue_days, "items": rows,
            "next_move": (f"Promote '{rows[0]['item']}' next." if rows else "No items configured."),
            "rule": "Never promote on two consecutive days; keep value posts at least four "
                    "times as frequent as promo posts."}


def advance(cal, slot_id, to, ref, note):
    if to in FORBIDDEN_NAMES:
        return None, (f"'{to}' is not a state. This tool never claims a slot is scheduled or "
                      "live; use handed_off (copy given to the user's scheduler) or published "
                      "(with a reference read back from the platform).")
    if to not in STATES:
        return None, f"unknown state '{to}'. States: {', '.join(STATES)}"
    slot = next((s for s in cal["slots"] if s["id"] == slot_id), None)
    if slot is None:
        return None, f"no slot {slot_id}"
    cur = slot["status"]
    if to not in TRANSITIONS[cur]:
        return None, (f"{cur} -> {to} is not allowed. From {cur} the next states are: "
                      f"{', '.join(sorted(TRANSITIONS[cur])) or 'none (terminal)'}.")
    if to == "published":
        if not ref:
            return None, "published needs --ref: the post id or URL read back from the platform"
        if not slot.get("connector") and cur != "handed_off":
            return None, ("this platform has no connector: hand the approved copy off first "
                          "(approved -> handed_off), then record published with the readback ref")
    slot["status"] = to
    if ref:
        slot["ref"] = ref
    slot["history"].append({"from": cur, "to": to, "ref": ref, "note": note})
    return slot, None


def render_markdown(cal):
    m = cal["meta"]
    lines = [f"# Content calendar {m['start']} to {m['end']}", "",
             f"{m['slots']} slots, {m['weeks']} weeks. All slots start as `draft`.", ""]
    plats = sorted({s["platform"] for s in cal["slots"]})
    for w in range(1, m["weeks"] + 1):
        lines += [f"## Week {w}", "", "| Date | Day | " + " | ".join(plats) + " |",
                  "|---|---|" + "---|" * len(plats)]
        dates = sorted({s["date"] for s in cal["slots"] if s["week"] == w})
        for d in dates:
            row = [d, next(s["weekday"] for s in cal["slots"] if s["date"] == d)]
            for p in plats:
                hit = [s for s in cal["slots"] if s["date"] == d and s["platform"] == p]
                if not hit:
                    row.append("-")
                else:
                    s = hit[0]
                    what = f"PROMO: {s['promo_item']}" if s["kind"] == "promo" else s["pillar"]
                    row.append(f"{s['id']} {what} [{s['status']}]")
            lines.append("| " + " | ".join(row) + " |")
        lines.append("")
    lines.append("## Mix")
    for p, st in cal["stats"].items():
        dist = ", ".join(f"{k}: {v}" for k, v in st["distribution"].items())
        lines.append(f"- {p}: {st['slots']} slots ({dist}); promo share {st['promo_share']:.0%}")
    if cal["warnings"]:
        lines += ["", "## Warnings"] + [f"- {w}" for w in cal["warnings"]]
    return "\n".join(lines)


def load_json(path):
    try:
        raw = sys.stdin.read() if path == "-" else open(path, encoding="utf-8").read()
        return json.loads(raw)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: cannot read {path}: {exc}", file=sys.stderr)
        raise SystemExit(4)


def main():
    ap = argparse.ArgumentParser(description="Content calendar with promo rotation and slot states.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("generate")
    g.add_argument("--config", help="Config JSON ('-' for stdin).")
    g.add_argument("--sample", action="store_true", help="Use the built-in sample config.")
    g.add_argument("--start", help="Override the start date (YYYY-MM-DD).")
    g.add_argument("--weeks", type=int, help="Override the number of weeks.")
    g.add_argument("--format", choices=["json", "markdown"], default="markdown")
    g.add_argument("--out", help="Write the calendar JSON to this file (needed for advance).")

    a = sub.add_parser("audit-promo")
    a.add_argument("--config", required=True)
    a.add_argument("--as-of", required=True, help="Date to count from (YYYY-MM-DD).")

    v = sub.add_parser("advance")
    v.add_argument("--calendar", required=True, help="Calendar JSON written by generate --out.")
    v.add_argument("--slot", required=True)
    v.add_argument("--to", required=True)
    v.add_argument("--ref", help="Post id or URL read back from the platform (for published).")
    v.add_argument("--note", default="")

    args = ap.parse_args()
    try:
        if args.cmd == "generate":
            cfg = SAMPLE if args.sample else load_json(args.config) if args.config else None
            if cfg is None:
                ap.error("generate needs --config or --sample")
            cfg = dict(cfg)
            if args.start:
                cfg["start"] = args.start
            if args.weeks:
                cfg["weeks"] = args.weeks
            cal = generate(cfg)
            if args.out:
                with open(args.out, "w", encoding="utf-8") as fh:
                    json.dump(cal, fh, indent=2)
            print(json.dumps(cal, indent=2) if args.format == "json" else render_markdown(cal))
            return 2 if cal["warnings"] else 0
        if args.cmd == "audit-promo":
            res = audit_promo(load_json(args.config), parse_date(args.as_of, "--as-of"))
            print(json.dumps(res, indent=2))
            return 2 if any(r["overdue"] for r in res["items"]) else 0
        cal = load_json(args.calendar)
        slot, err = advance(cal, args.slot, args.to, args.ref, args.note)
        if err:
            print(f"REFUSED: {err}", file=sys.stderr)
            return 3
        with open(args.calendar, "w", encoding="utf-8") as fh:
            json.dump(cal, fh, indent=2)
        print(json.dumps({"slot": slot["id"], "status": slot["status"], "ref": slot["ref"]}))
        return 0
    except ConfigError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
