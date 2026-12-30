#!/usr/bin/env python3
"""Rank competing branches (race mode) by a metric, read-only.

For each branch it finds the checked-out worktree, runs the evaluator there,
parses '<metric>: <number>', measures the diff size against the base, and prints
a ranked table. Ties (within --epsilon) are broken by the smaller diff.
It never merges, deletes or edits anything.

  rank_race.py --base main --branch race/a --branch race/b \
      --eval "python bench.py" --metric p50_ms --direction lower [--json]
"""
import argparse, json, re, subprocess, sys


def git(*a):
    r = subprocess.run(["git", *a], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def worktree_of(branch):
    cur = None
    for line in git("worktree", "list", "--porcelain").splitlines():
        if line.startswith("worktree "):
            cur = line[9:]
        elif line.startswith("branch ") and line[7:].replace("refs/heads/", "") == branch:
            return cur
    return None


def diff_lines(base, branch):
    out = git("diff", "--shortstat", f"{base}...{branch}")
    nums = [int(x) for x in re.findall(r"(\d+) (?:insertion|deletion)", out)]
    return sum(nums)


def measure(path, cmd, metric, timeout):
    try:
        r = subprocess.run(cmd, shell=True, cwd=path, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, "timeout"
    if r.returncode != 0:
        return None, f"exit_{r.returncode}"
    val = None
    pat = re.compile(rf"^\s*{re.escape(metric)}\s*[:=]\s*(-?[\d.]+(?:[eE][-+]?\d+)?)\s*$")
    for line in r.stdout.splitlines():
        m = pat.match(line)
        if m:
            val = float(m.group(1))
    return (val, "ok") if val is not None else (None, "metric_not_found")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--base", required=True)
    p.add_argument("--branch", action="append", required=True)
    p.add_argument("--eval", required=True)
    p.add_argument("--metric", required=True)
    p.add_argument("--direction", choices=["lower", "higher"], required=True)
    p.add_argument("--epsilon", type=float, default=0.0)
    p.add_argument("--timeout", type=int, default=300)
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    res = []
    for b in a.branch:
        wt = worktree_of(b)
        if not wt:
            res.append({"branch": b, "metric": None, "note": "no worktree checked out", "diff": diff_lines(a.base, b)})
            continue
        v, note = measure(wt, a.eval, a.metric, a.timeout)
        res.append({"branch": b, "metric": v, "note": note, "diff": diff_lines(a.base, b)})
    ok = [r for r in res if r["metric"] is not None]
    sign = 1 if a.direction == "lower" else -1
    ok.sort(key=lambda r: (sign * r["metric"], r["diff"]))
    # tie-break: within epsilon of the leader, smaller diff first
    if ok:
        lead = ok[0]["metric"]
        tied = [r for r in ok if abs(r["metric"] - lead) <= a.epsilon]
        rest = [r for r in ok if r not in tied]
        tied.sort(key=lambda r: r["diff"])
        ok = tied + rest
    ranked = ok + [r for r in res if r["metric"] is None]
    if a.json:
        print(json.dumps(ranked, indent=1)); return
    print(f"{'RANK':<5}{'BRANCH':<28}{a.metric:<14}{'DIFF LINES':<11}NOTE")
    for i, r in enumerate(ranked, 1):
        rank = str(i) if r["metric"] is not None else "-"
        m = "-" if r["metric"] is None else f"{r['metric']:g}"
        print(f"{rank:<5}{r['branch']:<28}{m:<14}{r['diff']:<11}{r['note']}")
    print("Winner merges only after the user confirms (git merge --no-ff).")


if __name__ == "__main__":
    main()
