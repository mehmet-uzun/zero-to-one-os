#!/usr/bin/env python3
"""comment_target_planner.py: build a weekly commenting roster inside a real time budget.

Commenting is the cheapest distribution for an account with no audience, and the
one people do worst: the same three huge accounts, 400 other comments in the
thread, "great post". This builds a five-day roster from accounts you name,
scored on audience overlap, posting frequency and tier, with three rules that keep
it from becoming a pattern:

  - no account more than N times a week (default 2; commenting daily on one
    person reads as following them around)
  - at least one peer-tier account per day when peers exist (reciprocity compounds)
  - never more than half a day's slots in the "huge" tier

Output is a roster, not comment text. Nothing is posted.

Exit codes: 0 roster built, 2 budget below one comment a day (reduced roster),
3 no usable accounts, 4 bad input.
Stdlib only. No network.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import platform_profile  # noqa: E402

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]

TIERS = {
    "huge": {"factor": 1.0, "note": "10x+ your size. Crowded threads; only worth it if you are early and add something the post missed."},
    "larger": {"factor": 1.5, "note": "2-10x your size. Best ratio of reachable audience to competition."},
    "peer": {"factor": 1.3, "note": "Roughly your size. Reciprocity compounds here and lasts a year."},
    "smaller": {"factor": 0.9, "note": "Smaller than you. Low reach today, high goodwill."},
}

SAMPLE_ACCOUNTS = [
    "Account A:5:4:larger", "Account B:4:6:huge", "Account C:5:3:peer",
    "Account D:4:2:peer", "Account E:3:5:larger", "Account F:5:1:smaller",
]


def parse_account(spec):
    parts = spec.split(":")
    if len(parts) != 4:
        raise ValueError(f"expected name:overlap:posts_per_week:tier, got '{spec}'")
    name, overlap, freq, tier = parts
    tier = tier.strip().lower()
    if tier not in TIERS:
        raise ValueError(f"unknown tier '{tier}' in '{spec}'; choose from {sorted(TIERS)}")
    try:
        overlap_i, freq_i = int(overlap), int(freq)
    except ValueError:
        raise ValueError(f"overlap and posts_per_week must be integers in '{spec}'")
    if not 1 <= overlap_i <= 5:
        raise ValueError(f"overlap must be 1-5 in '{spec}'")
    if freq_i < 0:
        raise ValueError(f"posts_per_week cannot be negative in '{spec}'")
    return {"name": name.strip(), "overlap": overlap_i, "posts_per_week": freq_i, "tier": tier}


def score(a):
    # Diminishing returns: a daily poster is not five times the opportunity of a twice-weekly one.
    return round(a["overlap"] * min(a["posts_per_week"], 5) ** 0.5 * TIERS[a["tier"]]["factor"], 2)


def build(accounts, minutes_per_day, prof):
    mpc = prof["minutes_per_comment"]
    cap = prof["max_comments_per_account_per_week"]
    if not accounts:
        return {"verdict": "NO_ACCOUNTS", "exit_code": 3,
                "instruction": "Name the accounts first. Ten is plenty: people whose audience you want, "
                               "whose posts you would read anyway, who post often enough to give an opening."}
    per_day = minutes_per_day // mpc
    findings, verdict, code = [], "ROSTER", 0
    if per_day < 1:
        per_day, verdict, code = 1, "BELOW_BUDGET", 2
        findings.append({"severity": "warning", "area": "budget",
                         "finding": f"{minutes_per_day} min/day is under the {mpc} minutes one substantive comment takes.",
                         "fix": "Comment on alternate days rather than writing a worse comment daily."})
    scored = sorted(({**a, "score": score(a)} for a in accounts), key=lambda a: (-a["score"], a["name"]))
    tc = {t: sum(1 for a in scored if a["tier"] == t) for t in TIERS}
    if tc["peer"] == 0:
        findings.append({"severity": "warning", "area": "mix",
                         "finding": "No peer-tier accounts; every relationship in the list is one-directional.",
                         "fix": "Add three or four people at roughly your size."})
    if tc["huge"] > len(scored) / 2:
        findings.append({"severity": "warning", "area": "mix",
                         "finding": f"{tc['huge']}/{len(scored)} accounts are huge; most comments in their threads are never read.",
                         "fix": "Rebalance toward larger and peer."})
    used = {a["name"]: 0 for a in scored}
    roster, cursor = [], 0
    for day in DAYS:
        slots, huge_today, peer_today, attempts = [], 0, 0, 0
        while len(slots) < per_day and attempts < len(scored) * 4:
            a = scored[cursor % len(scored)]
            cursor += 1
            attempts += 1
            if used[a["name"]] >= cap or any(s["name"] == a["name"] for s in slots):
                continue
            if a["tier"] == "huge" and huge_today >= max(1, per_day // 2):
                continue
            slots.append({"name": a["name"], "tier": a["tier"], "score": a["score"], "why": TIERS[a["tier"]]["note"]})
            used[a["name"]] += 1
            huge_today += a["tier"] == "huge"
            peer_today += a["tier"] == "peer"
        if per_day >= 2 and peer_today == 0 and tc["peer"]:
            findings.append({"severity": "info", "area": "mix",
                             "finding": f"{day} has no peer-tier slot after the weekly cap was applied.",
                             "fix": "Add another peer account."})
        roster.append({"day": day, "comments": slots, "minutes": len(slots) * mpc})
    total = sum(len(d["comments"]) for d in roster)
    if total < per_day * len(DAYS):
        findings.append({"severity": "warning", "area": "supply",
                         "finding": f"Only {total} of {per_day * len(DAYS)} weekly slots filled without exceeding {cap} per account.",
                         "fix": f"Add accounts; you need about {-(-per_day * len(DAYS) // cap)} to fill the week."})
    return {"verdict": verdict, "exit_code": code, "minutes_per_day": minutes_per_day,
            "comments_per_day": per_day, "weekly_slots_filled": total, "accounts_scored": scored,
            "roster": roster, "at_weekly_cap": [n for n, c in used.items() if c >= cap], "findings": findings,
            "comment_rules": [
                "Add something the post did not say: a counter-example, a number, the case where it breaks. Agreement is not a comment.",
                "Never paste the same comment twice; identical comments at volume are inauthentic engagement.",
                "Comment because you read it. If you have nothing to add, skip the slot.",
                "Two to four sentences. A comment longer than the post is a post.",
                "Reply to replies on your comment; that sub-thread is where people meet you."]}


def render_human(r):
    if r["verdict"] == "NO_ACCOUNTS":
        return "Comment roster: NO_ACCOUNTS\n" + "=" * 40 + "\n" + r["instruction"]
    out = [f"Comment roster: {r['verdict']}  ({r['comments_per_day']}/day, {r['minutes_per_day']} min/day)", "=" * 60]
    for d in r["roster"]:
        names = ", ".join(f"{c['name']} [{c['tier']}]" for c in d["comments"]) or "(no slots)"
        out.append(f"  {d['day']}  {names}  ({d['minutes']} min)")
    out.append("\nScored accounts:")
    for a in r["accounts_scored"]:
        out.append(f"  {a['score']:>5}  {a['name']:<22} {a['tier']:<8} overlap {a['overlap']}/5, {a['posts_per_week']} posts/wk")
    if r["at_weekly_cap"]:
        out.append("\nAt weekly cap: " + ", ".join(r["at_weekly_cap"]))
    if r["findings"]:
        out.append("\nFindings:")
        for f in r["findings"]:
            out.append(f"  [{f['severity'].upper():<8}] {f['area']}: {f['finding']}\n             fix: {f['fix']}")
    out.append("\nComment rules:")
    out += [f"  - {c}" for c in r["comment_rules"]]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="Build a weekly commenting roster (roster=0 / below-budget=2 / no-accounts=3). Nothing is posted.")
    ap.add_argument("--account", action="append", default=[], help="name:overlap(1-5):posts_per_week:tier (huge|larger|peer|smaller). Repeatable.")
    ap.add_argument("--minutes-per-day", type=int, default=18)
    ap.add_argument("--profile", help="JSON file overriding platform_profile.DEFAULT keys.")
    ap.add_argument("--output", choices=["json", "human"], default="json")
    ap.add_argument("--sample", action="store_true", help="Build a roster from sample accounts.")
    a = ap.parse_args()
    prof = platform_profile.load(a.profile)
    try:
        accounts = [parse_account(s) for s in (SAMPLE_ACCOUNTS if a.sample else a.account)]
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 4
    res = build(accounts, 18 if a.sample else a.minutes_per_day, prof)
    print(json.dumps(res, indent=2) if a.output == "json" else render_human(res))
    return res["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
