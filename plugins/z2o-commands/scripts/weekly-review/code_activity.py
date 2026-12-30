#!/usr/bin/env python3
"""code_activity.py - Optional git activity module for the weekly review.

Stdlib only. Needs git and a repository. Reports commits, active days, work sessions
(45 minute gap rule), focus score, commit type mix, fix ratio, test line ratio, AI-assisted
commits, per-author totals, and a delta against the previous JSON snapshot.

Usage:
  python code_activity.py --repo . --days 7 [--snapshot-dir DIR] [--json]
Writes DIR/activity-YYYY-MM-DD.json when --snapshot-dir is given (previous snapshot is
read first for the delta). Times use the local timezone.
Exit codes: 0 ok, 2 not a git repo or no commits in the window.
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta

GAP = 45 * 60
TEST_RE = re.compile(r"(\.test\.|\.spec\.|_test\.|_spec\.|(^|/)tests?/)")
TYPE_RE = re.compile(r"^(feat|fix|refactor|test|chore|docs|perf|style|build|ci)(\(.+?\))?!?:", re.I)


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip() or "git failed")
    return r.stdout


def collect(repo, days):
    since = (datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
             - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S")
    out = git(repo, "log", f"--since={since}", "--no-merges", "--numstat",
              "--format=@@%H|%at|%aN|%s|%(trailers:key=Co-Authored-By,valueonly,separator=;)")
    commits, cur = [], None
    for line in out.splitlines():
        if line.startswith("@@"):
            h, at, au, rest = line[2:].split("|", 3)
            subj, _, trailer = rest.rpartition("|")
            cur = {"hash": h, "ts": int(at), "author": au, "subject": subj,
                   "ai": "claude" in trailer.lower(),
                   "add": 0, "del": 0, "test_add": 0, "files": []}
            commits.append(cur)
        elif line.strip() and cur is not None:
            parts = line.split("\t")
            if len(parts) == 3:
                a, d, f = parts
                a = int(a) if a.isdigit() else 0
                d = int(d) if d.isdigit() else 0
                cur["add"] += a
                cur["del"] += d
                cur["files"].append(f)
                if TEST_RE.search(f):
                    cur["test_add"] += a
    return commits


def sessions(commits):
    ts = sorted(c["ts"] for c in commits)
    groups, cur = [], [ts[0]]
    for t in ts[1:]:
        if t - cur[-1] > GAP:
            groups.append(cur)
            cur = [t]
        else:
            cur.append(t)
    groups.append(cur)
    kinds = Counter()
    for g in groups:
        minutes = (g[-1] - g[0]) / 60
        kinds["deep" if minutes >= 50 else "medium" if minutes >= 20 else "micro"] += 1
    return len(groups), dict(kinds)


def analyze(commits, days):
    total = len(commits)
    add = sum(c["add"] for c in commits)
    dele = sum(c["del"] for c in commits)
    test_add = sum(c["test_add"] for c in commits)
    types = Counter()
    for c in commits:
        m = TYPE_RE.match(c["subject"])
        types[m.group(1).lower() if m else "other"] += 1
    tops = Counter()
    for c in commits:
        for f in set(x.split("/")[0] if "/" in x else "(root)" for x in c["files"]):
            tops[f] += 1
    top_dir, top_n = (tops.most_common(1)[0] if tops else ("", 0))
    n_sess, kinds = sessions(commits)
    fix_ratio = round(100 * types["fix"] / total, 1)
    authors = {}
    for c in commits:
        a = authors.setdefault(c["author"], {"commits": 0, "add": 0, "del": 0, "biggest": ("", 0)})
        a["commits"] += 1
        a["add"] += c["add"]
        a["del"] += c["del"]
        if c["add"] + c["del"] > a["biggest"][1]:
            a["biggest"] = (c["subject"], c["add"] + c["del"])
    for a in authors.values():
        a["biggest"] = a["biggest"][0]
    return {
        "window_days": days, "commits": total, "authors": authors,
        "active_days": len({datetime.fromtimestamp(c["ts"]).date().isoformat() for c in commits}),
        "insertions": add, "deletions": dele,
        "test_line_ratio_pct": round(100 * test_add / add, 1) if add else 0.0,
        "sessions": n_sess, "session_kinds": kinds,
        "commit_types": dict(types), "fix_ratio_pct": fix_ratio,
        "review_gap_warning": fix_ratio > 50,
        "focus_score_pct": round(100 * top_n / total, 1), "focus_dir": top_dir,
        "ai_assisted_commits": sum(1 for c in commits if c["ai"]),
    }


def delta(cur, prev):
    keys = ["commits", "active_days", "sessions", "test_line_ratio_pct", "fix_ratio_pct", "focus_score_pct"]
    return {k: round(cur[k] - prev[k], 1) for k in keys if k in prev and isinstance(prev[k], (int, float))}


def main(argv):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--repo", default=".")
    p.add_argument("--days", type=int, default=7)
    p.add_argument("--snapshot-dir")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    try:
        commits = collect(a.repo, a.days)
    except (RuntimeError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if not commits:
        print("error: no commits in the window", file=sys.stderr)
        return 2
    res = analyze(commits, a.days)
    if a.snapshot_dir:
        os.makedirs(a.snapshot_dir, exist_ok=True)
        prevs = sorted(glob.glob(os.path.join(a.snapshot_dir, "activity-*.json")))
        if prevs:
            try:
                with open(prevs[-1], encoding="utf-8") as f:
                    res["delta_vs_previous"] = delta(res, json.load(f))
            except (OSError, ValueError):
                print("warning: previous snapshot unreadable, no delta", file=sys.stderr)
        name = f"activity-{datetime.now().date().isoformat()}.json"
        with open(os.path.join(a.snapshot_dir, name), "w", encoding="utf-8") as f:
            json.dump(res, f, indent=2)
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Window {res['window_days']}d: {res['commits']} commits, {res['active_days']} active days, "
              f"{res['sessions']} sessions {res['session_kinds']}")
        print(f"+{res['insertions']} / -{res['deletions']}, test line ratio {res['test_line_ratio_pct']}%, "
              f"focus {res['focus_score_pct']}% on {res['focus_dir']}, AI-assisted {res['ai_assisted_commits']}")
        print(f"Types {res['commit_types']}, fix ratio {res['fix_ratio_pct']}%"
              + ("  WARNING: above 50%, possible review gap" if res["review_gap_warning"] else ""))
        for n, v in res["authors"].items():
            print(f"  {n}: {v['commits']} commits +{v['add']}/-{v['del']}; biggest: {v['biggest']}")
        if "delta_vs_previous" in res:
            print(f"Delta vs previous snapshot: {res['delta_vs_previous']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
