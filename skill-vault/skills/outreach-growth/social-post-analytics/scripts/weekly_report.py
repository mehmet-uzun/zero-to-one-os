#!/usr/bin/env python3
"""weekly_report.py: weekly review of the best and worst 3 posts, as a dated markdown report.

Reads the same export as post_performance_analyzer.py, takes posts dated within the
last --days (default 7) of the newest post (or --week-ending), lists the top 3 and
bottom 3 by engagement rate with comment share, compares each to the all-time
median, and prints a "proposals for the content calendar" block. Proposals are
suggestions that need the user's approval; nothing changes a calendar by itself.
The week is descriptive: it does not claim causes.

Output goes to stdout, or to --out FILE (use a dated name, e.g. social-report-DDMMYY.md).
Exit codes: 0 report written, 2 fewer than 3 posts in the week, 3 unusable input, 4 unreadable.
Stdlib only. No network.
"""
import argparse
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import median, normalise, read_input  # noqa: E402


def build(rows, week_ending, days):
    clean = [c for c in (normalise(r) for r in rows) if c]
    if not clean:
        return None, 3
    dated = []
    for c in clean:
        try:
            dated.append((datetime.date.fromisoformat(c["date"][:10]), c))
        except ValueError:
            continue
    if not dated:
        return None, 3
    end = datetime.date.fromisoformat(week_ending) if week_ending else max(d for d, _ in dated)
    start = end - datetime.timedelta(days=days - 1)
    week = [c for d, c in dated if start <= d <= end]
    base = median([c["engagement_rate"] for _, c in dated])
    if len(week) < 3:
        return f"Only {len(week)} post(s) between {start} and {end}; need at least 3.", 2
    ranked = sorted(week, key=lambda c: -c["engagement_rate"])
    top, bottom = ranked[:3], ranked[-3:][::-1]

    def row(c):
        rel = (c["engagement_rate"] / base - 1) if base else 0
        return (f"| {c['date']} | {c['title']} | {c['platform']}/{c['format']} | {c['impressions']:,} | "
                f"{c['engagement_rate']:.2%} ({rel:+.0%} vs median) | {c['comment_share']:.0%} |")
    hdr = "| Date | Post | Platform/format | Impressions | Engagement rate | Comment share |\n|---|---|---|---|---|---|"
    md = [f"# Social report, week {start} to {end}", "",
          f"Posts in week: {len(week)}. All-time median engagement rate in this export: {base:.2%} ({len(dated)} posts).", "",
          "## Best 3", hdr] + [row(c) for c in top] + ["", "## Worst 3", hdr] + [row(c) for c in bottom] + ["",
          "## Reading", "- Description only. One week is not evidence; a pattern needs `pattern_miner.py` on 10+ posts.",
          "- Posts younger than 48h are provisional; re-read at 7 days.", "",
          "## Proposals for the content calendar (need your approval)",
          "- Revisit the topic or hook of the best post as a planned follow-up, not a copy.",
          "- For the worst post, check whether it broke a rule (link in body, weak first line, off-pillar) before dropping the format.",
          "- Any format or hook change is a hypothesis: size it with `experiment_planner.py` before promoting it.", "",
          "## Outcome log (fill by hand)", "- Conversations started: ", "- Specific references to posts: ", "- Invitations: "]
    return "\n".join(md) + "\n", 0


def main():
    ap = argparse.ArgumentParser(description="Weekly best/worst 3 report (written=0 / too few posts=2 / unusable=3).")
    ap.add_argument("--input", required=True)
    ap.add_argument("--csv", action="store_true")
    ap.add_argument("--week-ending", help="YYYY-MM-DD; default newest post date.")
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--out", help="Write the report to this file instead of stdout.")
    a = ap.parse_args()
    text, code = build(read_input(a.input, a.csv), a.week_ending, a.days)
    if code == 3 or text is None:
        print("ERROR: no usable dated rows with impressions", file=sys.stderr)
        return 3
    if code == 2:
        print(text)
        return 2
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"written {a.out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
