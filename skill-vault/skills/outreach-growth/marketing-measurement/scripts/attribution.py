#!/usr/bin/env python3
"""Rule-based attribution of journeys to channels (stdlib only).

Models: first-touch, last-touch, last-non-direct, linear, time-decay, position-based.
Every model is an opinion about credit, not a measurement of cause: read the spread between models,
do not pick the flattering one.

Input JSON:
  {"journeys": [{"journey_id": "j1", "converted": true, "revenue": 500.0,
                 "conversion_time": "2025-10-08T09:15:00",        # optional; default = last touch time
                 "touchpoints": [{"channel": "paid_social", "timestamp": "2025-10-01T10:00:00"}, ...]}]}
Touches after conversion_time are ignored. Non-converting journeys are skipped for credit.

Usage:
  attribution.py data.json                          all models, text
  attribution.py data.json --model time-decay --half-life 14
  attribution.py data.json --format json            parseable JSON (nothing else on stdout)
  attribution.py data.json --direct-channel direct  channel name treated as "direct" by last-non-direct
Exit codes: 0 ok, 1 input error.
"""
import argparse
import json
import math
import sys
from datetime import datetime

MODELS = ["first-touch", "last-touch", "last-non-direct", "linear", "time-decay", "position-based"]


def parse_ts(ts):
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(ts, fmt)
        except (ValueError, TypeError):
            continue
    raise ValueError("cannot parse timestamp: %r" % (ts,))


def prepare(journey):
    """Return (touches sorted by time, conversion datetime, revenue) or None when not creditable."""
    if not journey.get("converted", False):
        return None
    touches = journey.get("touchpoints") or []
    if not touches:
        return None
    parsed = sorted(((parse_ts(t["timestamp"]), t["channel"]) for t in touches), key=lambda x: x[0])
    conv = parse_ts(journey["conversion_time"]) if journey.get("conversion_time") else parsed[-1][0]
    parsed = [p for p in parsed if p[0] <= conv]
    if not parsed:
        return None
    revenue = journey.get("revenue", 1.0)
    if revenue is None or revenue < 0:
        raise ValueError("journey %s has an invalid revenue" % journey.get("journey_id", "?"))
    return parsed, conv, float(revenue)


def credit_journey(model, parsed, conv, revenue, half_life, direct):
    channels = [c for _, c in parsed]
    n = len(channels)
    out = {}

    def add(ch, v):
        out[ch] = out.get(ch, 0.0) + v

    if model == "first-touch":
        add(channels[0], revenue)
    elif model == "last-touch":
        add(channels[-1], revenue)
    elif model == "last-non-direct":
        non_direct = [c for c in channels if c != direct]
        add(non_direct[-1] if non_direct else channels[-1], revenue)
    elif model == "linear":
        for c in channels:
            add(c, revenue / n)
    elif model == "time-decay":
        rate = math.log(2) / half_life
        weights = [math.exp(-rate * (conv - t).total_seconds() / 86400.0) for t, _ in parsed]
        total = sum(weights)
        for (t, c), w in zip(parsed, weights):
            add(c, revenue * w / total)
    elif model == "position-based":
        if n == 1:
            add(channels[0], revenue)
        elif n == 2:
            add(channels[0], revenue * 0.5)
            add(channels[1], revenue * 0.5)
        else:
            add(channels[0], revenue * 0.4)
            add(channels[-1], revenue * 0.4)
            for c in channels[1:-1]:
                add(c, revenue * 0.2 / (n - 2))
    else:
        raise ValueError("unknown model %s" % model)
    return out


def run_model(model, journeys, half_life=7.0, direct="direct"):
    credits = {}
    for j in journeys:
        prep = prepare(j)
        if prep is None:
            continue
        for ch, v in credit_journey(model, *prep, half_life, direct).items():
            credits[ch] = credits.get(ch, 0.0) + v
    return credits


def summary(journeys, direct):
    prepared = [p for p in (prepare(j) for j in journeys) if p]
    revenue = sum(p[2] for p in prepared)
    last_touch = {}
    for parsed, _, rev in prepared:
        last_touch[parsed[-1][1]] = last_touch.get(parsed[-1][1], 0.0) + rev
    direct_share = (last_touch.get(direct, 0.0) / revenue * 100) if revenue else 0.0
    notes = []
    if direct_share >= 30:
        notes.append("Direct holds %.0f%% of last-touch credit: a measurement gap (stripped referrers, dark social, "
                     "untracked touches), not a channel. Read last-non-direct and first-touch next to it." % direct_share)
    if len(prepared) < 30:
        notes.append("Only %d converting journeys: treat every split as anecdote, not a finding." % len(prepared))
    return {"journeys": len(journeys), "converted_journeys": len(prepared), "revenue": round(revenue, 2),
            "direct_last_touch_share_pct": round(direct_share, 1), "notes": notes}


def analyze(data, models=None, half_life=7.0, direct="direct"):
    journeys = data.get("journeys") or []
    if not journeys:
        raise ValueError("no 'journeys' array in input")
    res = {m: {k: round(v, 2) for k, v in run_model(m, journeys, half_life, direct).items()}
           for m in (models or MODELS)}
    out = {"summary": summary(journeys, direct), "models": res}
    if "first-touch" in res and "last-touch" in res:
        chans = sorted(set(res["first-touch"]) | set(res["last-touch"]))
        out["first_vs_last"] = [{"channel": c, "first_touch": res["first-touch"].get(c, 0.0),
                                 "last_touch": res["last-touch"].get(c, 0.0),
                                 "spread": round(res["first-touch"].get(c, 0.0) - res["last-touch"].get(c, 0.0), 2)}
                                for c in chans]
    return out


def format_text(r):
    s = r["summary"]
    lines = ["ATTRIBUTION (rule-based credit, not causal measurement)",
             "journeys %d, converted %d, revenue %.2f" % (s["journeys"], s["converted_journeys"], s["revenue"])]
    for n in s["notes"]:
        lines.append("note: " + n)
    for m, credits in r["models"].items():
        total = sum(credits.values()) or 1.0
        lines.append("")
        lines.append("MODEL %s" % m)
        for ch, v in sorted(credits.items(), key=lambda x: -x[1]):
            lines.append("  %-22s %12.2f %6.1f%%" % (ch, v, v / total * 100))
    if "first_vs_last" in r:
        lines.append("")
        lines.append("FIRST vs LAST (the gap is the insight)")
        for row in r["first_vs_last"]:
            lines.append("  %-22s first %10.2f  last %10.2f  spread %10.2f" % (
                row["channel"], row["first_touch"], row["last_touch"], row["spread"]))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("input_file")
    ap.add_argument("--model", choices=MODELS)
    ap.add_argument("--half-life", type=float, default=7.0, help="time-decay half-life in days (default 7)")
    ap.add_argument("--direct-channel", default="direct")
    ap.add_argument("--format", choices=["text", "json"], default="text", dest="fmt")
    a = ap.parse_args(argv)
    if a.half_life <= 0:
        print("error: --half-life must be positive", file=sys.stderr)
        return 1
    try:
        with open(a.input_file, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        result = analyze(data, [a.model] if a.model else None, a.half_life, a.direct_channel)
    except (OSError, ValueError, KeyError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2) if a.fmt == "json" else format_text(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
