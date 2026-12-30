#!/usr/bin/env python3
"""outreach_volume_guard.py: size manual outreach so it stays manual.

Three things restrict an account and volume plans usually trip at least one:
  1. A weekly invitation limit (about 100 in third-party observation; not published
     and adjusted per account). Pending invitations count.
  2. A low acceptance rate at volume is itself a review signal.
  3. Machine-paced behavior (constant per-day rate, hundreds of touches, identical
     wording) is prohibited by platform terms whether or not a machine sent it.

This prices the plan in minutes, checks it against the caps in the platform
profile and refuses volumes a person cannot type. Pending invitations are counted
against the weekly limit. Nothing is sent.

Exit codes: 0 SAFE, 2 TIGHT, 3 OVER, 4 REFUSED (automation plan; do not silently
build a smaller version).
Stdlib only. No network.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import platform_profile  # noqa: E402


def guard(invites, pending, dms, minutes, acceptance, days, p):
    findings = []
    per_day = invites / max(1, days)
    verdict, code = "SAFE", 0
    weekly, ceiling, refuse = p["weekly_invite_limit"], p["daily_manual_ceiling"], p["refuse_daily"]
    mi, md, low = p["minutes_per_invite"], p["minutes_per_dm"], p["low_acceptance"]

    def add(sev, area, finding, fix):
        findings.append({"severity": sev, "area": area, "finding": finding, "fix": fix})

    if per_day > refuse:
        add("refusal", "automation-pattern",
            f"{invites} invitations over {days} day(s) is {per_day:.0f}/day. Nobody reads that many profiles and writes that many specific lines.",
            "Cut to a volume you would actually type. If the number is the point rather than the people, the channel is wrong.")
        verdict, code = "REFUSED", 4
    pipeline = invites + pending
    if pipeline > weekly:
        add("blocking", "invite-limit",
            f"{invites} new + {pending} pending = {pipeline} against a weekly limit observed around {weekly}.",
            f"Withdraw invitations older than three weeks first, then send at most {max(0, weekly - pending)} this week.")
        if code < 3:
            verdict, code = "OVER", 3
    elif pipeline > weekly * 0.8:
        add("warning", "invite-limit", f"{pipeline} of ~{weekly} weekly capacity used, counting {pending} pending.",
            "Clear stale pending invitations before the next batch.")
        if code == 0:
            verdict, code = "TIGHT", 2
    if per_day > ceiling and code < 4:
        add("warning", "pacing", f"{per_day:.0f}/day is above the {ceiling} a person can send with a specific line each.",
            "Spread it unevenly, the way a person's activity looks.")
        if code == 0:
            verdict, code = "TIGHT", 2
    if 0 < acceptance < low:
        add("blocking", "acceptance-rate", f"{acceptance:.0%} acceptance is below the {low:.0%} floor; the targeting is wrong.",
            "Stop sending. Fix who you target and what the note says; warm up with two weeks of genuine comments.")
        if code < 3:
            verdict, code = "OVER", 3
    need = invites * mi + dms * md
    if need > minutes:
        add("blocking", "time-budget", f"{invites} invitations ({mi} min each) + {dms} DMs ({md} min each) needs {need} min; budget is {minutes}.",
            f"Cut to {max(0, (minutes - dms * md) // mi)} invitations, or accept the shortfall as generic messages, which is the same as not sending.")
        if code < 3:
            verdict, code = "OVER", 3
    safe = max(0, int(min(weekly - pending, ceiling * days, minutes // mi if mi else 0)))
    return {"verdict": verdict, "exit_code": code,
            "plan": {"invites": invites, "pending": pending, "dms": dms, "days_active": days, "per_day": round(per_day, 1),
                     "minutes_budget": minutes, "minutes_needed": need, "acceptance_rate": acceptance},
            "caps": {"weekly_invite_limit": weekly, "daily_manual_ceiling": ceiling, "refuse_above_per_day": refuse,
                     "profile": p["name"], "evidence": p.get("evidence", {}),
                     "note": "The platform does not publish exact limits and adjusts them per account; these are conservative working numbers."},
            "safe_volume_this_week": safe, "findings": findings,
            "standing_rules": [
                "Send by hand, one at a time. Automated sending violates platform terms.",
                "Every message carries a line that could only have been written for that person.",
                "Track acceptance weekly. Falling acceptance means wrong targeting, not low volume.",
                "Warm before you ask: two weeks of genuine comments beats any note."]}


def render_human(r):
    pl, c = r["plan"], r["caps"]
    out = [f"Outreach volume: {r['verdict']}", "=" * 52,
           f"Plan  : {pl['invites']} invites (+{pl['pending']} pending), {pl['dms']} DMs over {pl['days_active']} day(s) = {pl['per_day']}/day",
           f"Time  : {pl['minutes_needed']} min needed / {pl['minutes_budget']} min budget",
           f"Caps  : ~{c['weekly_invite_limit']}/week, {c['daily_manual_ceiling']}/day manual ceiling (profile: {c['profile']})",
           f"Safe this week: {r['safe_volume_this_week']} invitations", ""]
    if r["findings"]:
        out.append("Findings:")
        for f in r["findings"]:
            out.append(f"  [{f['severity'].upper():<8}] {f['area']}: {f['finding']}\n             fix: {f['fix']}")
    else:
        out.append("No findings.")
    out.append("\nStanding rules:")
    out += [f"  - {s}" for s in r["standing_rules"]]
    out.append("\n" + c["note"])
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="Size manual outreach against the caps (safe=0 / tight=2 / over=3 / refused=4). Nothing is sent.")
    ap.add_argument("--invites", type=int, default=0)
    ap.add_argument("--pending", type=int, default=0, help="Invitations already pending (counted against the weekly limit).")
    ap.add_argument("--dms", type=int, default=0)
    ap.add_argument("--minutes", type=int, default=120, help="Minutes budgeted this week.")
    ap.add_argument("--acceptance", type=float, default=0.0, help="Recent acceptance rate as a fraction; 0 = unknown.")
    ap.add_argument("--days", type=int, default=5)
    ap.add_argument("--profile", help="JSON file overriding platform_profile.DEFAULT keys.")
    ap.add_argument("--output", choices=["json", "human"], default="json")
    ap.add_argument("--sample", action="store_true", help="Run a built-in over-ambitious plan.")
    a = ap.parse_args()
    prof = platform_profile.load(a.profile)
    if a.sample:
        args = (150, 40, 20, 120, 0.14, 5)
    else:
        if a.invites == 0 and a.dms == 0:
            ap.error("provide --invites and/or --dms (or --sample)")
        if not 0.0 <= a.acceptance <= 1.0:
            ap.error("--acceptance must be a fraction between 0 and 1")
        args = (a.invites, a.pending, a.dms, a.minutes, a.acceptance, max(1, a.days))
    res = guard(*args, prof)
    print(json.dumps(res, indent=2) if a.output == "json" else render_human(res))
    return res["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
