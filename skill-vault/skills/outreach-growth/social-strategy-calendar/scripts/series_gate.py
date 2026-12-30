#!/usr/bin/env python3
"""series_gate.py: gate a newsletter or recurring series before the promise is made.

A newsletter notifies every subscriber on every issue; a recurring series teaches an
audience when to expect you. Either is a standing promise about cadence and topic,
and most are abandoned after a few issues because the promise was made against a
month the author happened to have free.

This tool gates the promise before it is made:

  ELIGIBILITY    Newsletters only, and only where the platform profile declares a
                 floor (references/platform_profiles.json, newsletter_min_followers).
                 The platform, not this tool, decides access; the floor is a minimum
                 for evaluation. Below it the answer is "not yet".
  SUSTAINABILITY Cadence x issue cost, checked over a six-month horizon rather than a
                 good week. Six months is roughly when a returning readership exists.
  SHAPE          Issues mapped across the declared pillars with rotating issue types,
                 so the arc is not a dozen variations of the same essay.
  STOP RULE      The condition under which you slow down or end it, written before
                 issue one, while it is still a decision rather than a defeat.

Exit codes:
  0  green: eligible, sustainable, arc emitted
  2  thin: named risks, proceed knowingly
  3  refused: not eligible yet, or the cadence cannot be sustained
  4  input error

Stdlib only. No network. Deterministic.
"""

import argparse
import json
import os
import sys

THIN_AUDIENCE = 500
ISSUE_MINUTES_DEFAULT = 150
HORIZON_MONTHS = 6

CADENCES = {
    "weekly": {"issues_per_month": 4.3, "label": "Weekly"},
    "biweekly": {"issues_per_month": 2.15, "label": "Every two weeks"},
    "monthly": {"issues_per_month": 1.0, "label": "Monthly"},
}

# Rotating issue shapes so the arc does not become a dozen identical essays.
ISSUE_TYPES = [
    ("framework", "A repeatable way to make one decision. The issue people forward."),
    ("teardown", "One real artifact examined in public, with permission or anonymised."),
    ("field-note", "What you actually did this fortnight, including what failed."),
    ("counter-take", "The received wisdom in your field, and where it breaks."),
    ("reader-question", "One question a reader asked, answered at length."),
    ("roundup", "What you read and what changed your mind. Cheapest issue to produce: "
                "keep one in reserve for a bad month."),
]

SAMPLE = {
    "kind": "newsletter", "platform": "linkedin", "followers": 1800, "cadence": "biweekly",
    "minutes_per_month": 420, "issue_minutes": 150,
    "pillars": ["Trust debt in analytics", "Modelling decisions", "Hiring the first analyst"],
    "issues": 12,
}


def platform_floor(platform: str):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references",
                        "platform_profiles.json")
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)["platforms"].get(platform, {}).get("newsletter_min_followers")
    except (OSError, ValueError, KeyError):
        return None


def build(kind: str, platform: str, followers: int, cadence: str, minutes_per_month: int,
          issue_minutes: int, pillars: list, issues: int) -> dict:
    findings = []
    spec = CADENCES[cadence]
    noun = "issue" if kind == "newsletter" else "episode"
    floor = platform_floor(platform) if kind == "newsletter" else None

    if floor is not None and followers < floor:
        return {
            "verdict": "NOT_ELIGIBLE", "exit_code": 3, "followers": followers, "floor": floor,
            "finding": f"{followers} followers or connections. The {platform} profile declares "
                       f"{floor} as the floor for newsletter evaluation, and the platform "
                       "applies further criteria it does not publish in full.",
            "instead": "Publish the same material as regular posts on the same day each week. "
                       "It builds the audience the newsletter will need and costs less to "
                       "abandon if the topic turns out to be wrong.",
            "reason_given_once": True,
        }

    if kind == "newsletter" and followers < THIN_AUDIENCE:
        findings.append({
            "severity": "warning", "area": "audience",
            "finding": f"{followers} followers. A newsletter to a small list has a high "
                       "abandonment rate: feedback is too sparse to tell you whether the topic "
                       "is right.",
            "fix": "Run the format as posts for another quarter. A newsletter converts better "
                   "when an audience is already asking for the next one.",
        })

    monthly_cost = spec["issues_per_month"] * issue_minutes
    if monthly_cost > minutes_per_month:
        affordable = [c for c, s in CADENCES.items()
                      if s["issues_per_month"] * issue_minutes <= minutes_per_month]
        return {
            "verdict": "UNSUSTAINABLE", "exit_code": 3, "cadence": cadence,
            "monthly_cost_minutes": round(monthly_cost),
            "monthly_budget_minutes": minutes_per_month, "horizon_months": HORIZON_MONTHS,
            "finding": f"{spec['label']} at {issue_minutes} min/{noun} costs about "
                       f"{round(monthly_cost)} min/month against a {minutes_per_month}-min "
                       f"budget. Over {HORIZON_MONTHS} months that is a "
                       f"{round(monthly_cost * HORIZON_MONTHS)}-minute commitment you cannot pay.",
            "instead": (f"Drop to {', '.join(affordable)}." if affordable else
                        "Cut the cost per issue: a 60-minute field-note format is a real "
                        "newsletter; a 150-minute essay you skip is not. Or publish posts on "
                        "a fixed weekday instead."),
            "rule": "Cadence is the promise. Missing it is worse than never having made it, "
                    "because subscribers opted in to a frequency.",
        }

    headroom = round((minutes_per_month - monthly_cost) / minutes_per_month * 100)
    if headroom < 20:
        findings.append({
            "severity": "warning", "area": "sustainability",
            "finding": f"Only {headroom}% headroom. One busy month breaks the cadence.",
            "fix": "Bank two issues before launching and keep the roundup format in reserve as "
                   "the low-cost issue for a bad month.",
        })

    pillars = [p for p in pillars if str(p).strip()]
    if not pillars:
        pillars = ["(no pillars declared)"]
        findings.append({
            "severity": "warning", "area": "shape",
            "finding": "No pillars declared, so the arc cannot be balanced against positioning.",
            "fix": "Run brief_check.py first. A series with no pillars drifts within three "
                   "episodes.",
        })

    arc = []
    for i in range(issues):
        # Offset the pillar cycle by the type cycle so pillar/type pairs do not repeat
        # in lockstep every LCM(pillars, types) issues.
        pillar = pillars[(i + i // len(ISSUE_TYPES)) % len(pillars)]
        itype, why = ISSUE_TYPES[i % len(ISSUE_TYPES)]
        arc.append({"issue": i + 1, "pillar": pillar, "type": itype, "shape": why})

    verdict, code = ("THIN", 2) if findings else ("GREEN", 0)
    return {
        "verdict": verdict, "exit_code": code, "kind": kind,
        "eligibility": ({"followers": followers, "floor": floor, "eligible": True,
                         "note": "Access is decided by the platform, not by this tool."}
                        if floor is not None else
                        {"applicable": False,
                         "note": "No platform floor declared; check the platform's current help page."}),
        "cadence": {"choice": cadence, "label": spec["label"],
                    "issues_per_month": spec["issues_per_month"],
                    "monthly_cost_minutes": round(monthly_cost),
                    "monthly_budget_minutes": minutes_per_month, "headroom_pct": headroom},
        "arc": arc,
        "findings": findings,
        "stop_rule": [
            "Write it now, before the first " + noun + ".",
            f"If three consecutive {noun}s land below half the median engagement of your regular "
            "posts, the format is not earning its cost: move the material back to posts.",
            f"If you miss two scheduled {noun}s in a quarter, drop the cadence one step instead "
            "of trying to catch up. Subscribers notice frequency, not effort.",
            "Ending it deliberately with a final " + noun + " that says so costs nothing. "
            "Letting it go quiet is the version people remember.",
        ],
        "naming_rule": "Name it after the problem it solves, not after yourself. A stranger "
                       "should be able to tell from the name and the subtitle whether to "
                       "subscribe, who it is for and how often it comes.",
    }


def render_human(r: dict) -> str:
    if r["verdict"] in ("NOT_ELIGIBLE", "UNSUSTAINABLE"):
        lines = [f"Series gate: {r['verdict']}", "=" * 52, r["finding"], "",
                 f"Instead: {r['instead']}"]
        if "rule" in r:
            lines += ["", r["rule"]]
        return "\n".join(lines)
    c = r["cadence"]
    lines = [f"Series gate: {r['verdict']} ({r['kind']})", "=" * 52,
             f"Eligibility : {r['eligibility']['note']}",
             f"Cadence     : {c['label']}, {c['monthly_cost_minutes']} of "
             f"{c['monthly_budget_minutes']} min/month, {c['headroom_pct']}% headroom", ""]
    if r["findings"]:
        lines.append("Findings:")
        for f in r["findings"]:
            lines.append(f"  [{f['severity'].upper():<8}] {f['area']}: {f['finding']}")
            lines.append(f"             fix: {f['fix']}")
        lines.append("")
    lines.append("Arc:")
    lines += [f"  #{a['issue']:<3} {a['type']:<15} {a['pillar']}" for a in r["arc"]]
    lines.append("\nStop rule:")
    lines += [f"  - {s}" for s in r["stop_rule"]]
    lines.append(f"\n{r['naming_rule']}")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Gate and plan a newsletter or series (green=0 / thin=2 / refused=3).")
    ap.add_argument("--kind", choices=["newsletter", "series"], default="newsletter")
    ap.add_argument("--platform", default="generic",
                    help="Platform key from references/platform_profiles.json (default generic).")
    ap.add_argument("--followers", type=int, help="Followers and/or connections.")
    ap.add_argument("--cadence", choices=sorted(CADENCES), default="biweekly")
    ap.add_argument("--minutes-per-month", type=int, default=300,
                    help="Minutes per month you will protect for it.")
    ap.add_argument("--issue-minutes", type=int, default=ISSUE_MINUTES_DEFAULT,
                    help=f"Minutes one issue really takes (default {ISSUE_MINUTES_DEFAULT}).")
    ap.add_argument("--pillar", action="append", default=[],
                    help="A content pillar from the positioning brief. Repeatable.")
    ap.add_argument("--issues", type=int, default=12, help="Issues to lay out (default 12).")
    ap.add_argument("--output", choices=["json", "human"], default="json")
    ap.add_argument("--sample", action="store_true", help="Run a built-in example.")
    args = ap.parse_args()

    if args.sample:
        s = SAMPLE
        kind, platform, followers, cadence = s["kind"], s["platform"], s["followers"], s["cadence"]
        mpm, im, pillars, issues = (s["minutes_per_month"], s["issue_minutes"], s["pillars"],
                                    s["issues"])
    else:
        if args.followers is None:
            ap.error("--followers is required (or use --sample)")
        kind, platform, followers, cadence = (args.kind, args.platform.lower(), args.followers,
                                              args.cadence)
        mpm, im, pillars, issues = (args.minutes_per_month, args.issue_minutes, args.pillar,
                                    args.issues)
    if not 1 <= issues <= 52:
        ap.error("--issues must be between 1 and 52")
    if im <= 0 or mpm <= 0 or followers < 0:
        print("ERROR: minutes must be positive and followers non-negative", file=sys.stderr)
        return 4

    result = build(kind, platform, followers, cadence, mpm, im, pillars, issues)
    print(json.dumps(result, indent=2) if args.output == "json" else render_human(result))
    return result["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
