#!/usr/bin/env python3
"""Read-only inventory of git worktrees and local branches for a safe clean-up.

For every worktree it reports branch, head, last activity, dirty and ignored
entry counts, lock and prunable state, ownership, merge evidence against a base
ref, upstream state and a suggested action. With --branches it also reports
local branches that are not checked out in any worktree.

Nothing is removed, deleted, fetched or pushed. The squash-merge probe writes
one unreachable commit object per checked branch (collected by git gc); pass
--no-squash-check to skip it. Status is read with --no-optional-locks so the
scan does not refresh index files.

Usage:
  python3 worktree_scan.py [--repo .] [--base origin/main] [--stale-days 14]
                           [--owned-dir .worktrees --owned-dir worktrees]
                           [--select PATH] [--protect PATTERN] [--branches]
                           [--no-squash-check] [--format text|json]
  python3 worktree_scan.py selftest

Exit codes: 0 ok, 2 usage or git error.
"""

import argparse
import fnmatch
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

DEFAULT_OWNED = [".worktrees", "worktrees"]
DEFAULT_PROTECTED = ["main", "master", "develop", "development", "trunk",
                     "staging", "production", "release/*"]
PROBE_ENV = {
    "GIT_AUTHOR_NAME": "worktree-scan", "GIT_AUTHOR_EMAIL": "worktree-scan@localhost",
    "GIT_COMMITTER_NAME": "worktree-scan", "GIT_COMMITTER_EMAIL": "worktree-scan@localhost",
}


class ScanError(Exception):
    pass


def git(cwd, *args, check=True, env=None):
    full_env = None
    if env:
        full_env = dict(os.environ)
        full_env.update(env)
    proc = subprocess.run(["git", *args], cwd=str(cwd), text=True,
                          capture_output=True, env=full_env)
    if check and proc.returncode != 0:
        raise ScanError("git %s failed: %s" % (" ".join(args), proc.stderr.strip()))
    return proc


def out(cwd, *args, **kw):
    return git(cwd, *args, **kw).stdout.strip()


def parse_worktrees(repo):
    entries, cur = [], {}
    for line in out(repo, "worktree", "list", "--porcelain").splitlines():
        if not line.strip():
            if cur:
                entries.append(cur)
            cur = {}
            continue
        key, _, value = line.partition(" ")
        cur[key] = value if value else True
    if cur:
        entries.append(cur)
    return entries


def resolve_base(repo, base):
    if base:
        if git(repo, "rev-parse", "--verify", "--quiet", base + "^{commit}", check=False).returncode:
            raise ScanError("base ref not found: %s" % base)
        return base
    proc = git(repo, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD", check=False)
    if proc.returncode == 0 and proc.stdout.strip():
        return proc.stdout.strip()
    for cand in ("origin/main", "origin/master", "main", "master"):
        if git(repo, "rev-parse", "--verify", "--quiet", cand + "^{commit}", check=False).returncode == 0:
            return cand
    raise ScanError("cannot infer the base branch; pass --base")


def upstream_map(repo):
    """branch -> (upstream, gone, ahead)"""
    res = {}
    fmt = "%(refname:short)%09%(upstream:short)%09%(upstream:track)"
    for line in out(repo, "for-each-ref", "--format=" + fmt, "refs/heads/").splitlines():
        parts = line.split("\t")
        while len(parts) < 3:
            parts.append("")
        name, up, track = parts[0], parts[1], parts[2]
        ahead = 0
        if "ahead" in track:
            try:
                ahead = int(track.split("ahead", 1)[1].split(",")[0].strip(" ]"))
            except ValueError:
                ahead = 0
        res[name] = (up, track == "[gone]", ahead)
    return res


def merge_status(repo, ref, base, squash_check):
    """'ancestor' | 'patch-equivalent' | 'no' | 'unknown'"""
    if git(repo, "merge-base", "--is-ancestor", ref, base, check=False).returncode == 0:
        return "ancestor"
    if not squash_check:
        return "no"
    mb = git(repo, "merge-base", base, ref, check=False)
    if mb.returncode != 0 or not mb.stdout.strip():
        return "no"
    probe = git(repo, "commit-tree", ref + "^{tree}", "-p", mb.stdout.strip(),
                "-m", "worktree-scan squash probe", check=False, env=PROBE_ENV)
    if probe.returncode != 0:
        return "unknown"
    cherry = git(repo, "cherry", base, probe.stdout.strip(), check=False)
    if cherry.returncode != 0:
        return "unknown"
    lines = [l for l in cherry.stdout.splitlines() if l.strip()]
    if lines and all(l.startswith("-") for l in lines):
        return "patch-equivalent"
    return "no"


def commit_time(cwd, ref="HEAD"):
    proc = git(cwd, "log", "-1", "--format=%ct", ref, check=False)
    try:
        return int(proc.stdout.strip())
    except ValueError:
        return 0


def index_mtime(path):
    proc = git(path, "rev-parse", "--path-format=absolute", "--git-path", "index", check=False)
    try:
        return int(os.path.getmtime(proc.stdout.strip()))
    except (OSError, ValueError):
        return 0


def status_counts(path):
    proc = git(path, "--no-optional-locks", "status", "--porcelain",
               "--untracked-files=all", "--ignored=matching", check=False)
    if proc.returncode != 0:
        return None, None
    dirty = ignored = 0
    for line in proc.stdout.splitlines():
        if line.startswith("!!"):
            ignored += 1
        elif line.strip():
            dirty += 1
    return dirty, ignored


def is_protected(name, patterns):
    return any(fnmatch.fnmatchcase(name, p) for p in patterns)


def within(path, parent):
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def scan(args):
    repo = Path(args.repo).resolve()
    if git(repo, "rev-parse", "--is-inside-work-tree", check=False).returncode:
        raise ScanError("not a git work tree: %s" % repo)
    base = resolve_base(repo, args.base)
    base_short = base.split("/", 1)[1] if base.startswith("origin/") else base
    protected = list(DEFAULT_PROTECTED) + [base_short] + list(args.protect or [])
    entries = parse_worktrees(repo)
    main_root = Path(entries[0]["worktree"]).resolve()
    current = Path(out(repo, "rev-parse", "--show-toplevel")).resolve()
    owned_dirs = [(main_root / d) for d in (args.owned_dir or DEFAULT_OWNED)]
    selected = [Path(s).resolve() for s in (args.select or [])]
    ups = upstream_map(repo)
    now = int(time.time())
    checked_out = set()
    rows = []
    for i, e in enumerate(entries):
        path = Path(e["worktree"]).resolve()
        branch = e.get("branch", "")
        branch = branch[len("refs/heads/"):] if isinstance(branch, str) and branch.startswith("refs/heads/") else ""
        if branch:
            checked_out.add(branch)
        row = {
            "path": str(path), "branch": branch or "(detached)", "head": (e.get("HEAD") or "")[:12],
            "main": i == 0, "current": path == current, "locked": "locked" in e,
            "prunable": "prunable" in e, "owned": any(within(path, d) for d in owned_dirs) or path in selected,
            "selected": path in selected, "age_days": None, "dirty": None, "ignored": None,
            "merged": "n/a", "upstream": "", "upstream_gone": False, "ahead": 0,
            "protected": bool(branch) and is_protected(branch, protected), "action": "keep", "reason": "",
        }
        if branch in ups:
            row["upstream"], row["upstream_gone"], row["ahead"] = ups[branch]
        if row["prunable"] or not path.exists():
            row["prunable"] = True
            row["action"], row["reason"] = "prune", "directory missing; git worktree prune clears the record"
            rows.append(row)
            continue
        last = max(commit_time(path), index_mtime(path))
        row["age_days"] = (now - last) // 86400 if last else None
        row["dirty"], row["ignored"] = status_counts(path)
        if not row["main"]:
            ref = branch or e.get("HEAD", "HEAD")
            row["merged"] = merge_status(repo, ref, base, not args.no_squash_check)
        decide_worktree(row, args.stale_days)
        rows.append(row)

    branches = []
    if args.branches:
        fmt = "%(refname:short)%09%(objectname)%09%(committerdate:unix)"
        for line in out(repo, "for-each-ref", "--format=" + fmt, "refs/heads/").splitlines():
            name, sha, ts = (line.split("\t") + ["", "", ""])[:3]
            if name in checked_out:
                continue
            up, gone, ahead = ups.get(name, ("", False, 0))
            b = {
                "branch": name, "tip": sha, "age_days": (now - int(ts)) // 86400 if ts.isdigit() else None,
                "upstream": up, "upstream_gone": gone, "ahead": ahead,
                "protected": is_protected(name, protected), "merged": "n/a",
                "action": "keep", "reason": "", "restore": "git branch %s %s" % (name, sha),
            }
            if not b["protected"]:
                b["merged"] = merge_status(repo, name, base, not args.no_squash_check)
            decide_branch(b)
            branches.append(b)
    return {"repo": str(main_root), "base": base, "stale_days": args.stale_days,
            "worktrees": rows, "branches": branches}


def decide_worktree(row, stale_days):
    merged = row["merged"] in ("ancestor", "patch-equivalent")
    if row["main"]:
        row["action"], row["reason"] = "keep", "main checkout"
    elif row["current"]:
        row["action"], row["reason"] = "keep", "you are standing in it; run clean-up from the main checkout"
    elif row["locked"]:
        row["action"], row["reason"] = "keep", "locked"
    elif row["protected"]:
        row["action"], row["reason"] = "keep", "protected branch checked out"
    elif not row["owned"]:
        row["action"], row["reason"] = "report", "not owned (harness, another session or created elsewhere); act only if the user selects it"
    elif row["dirty"] is None:
        row["action"], row["reason"] = "ask", "status unreadable"
    elif row["dirty"] > 0:
        row["action"], row["reason"] = "ask", "%d modified or untracked entries; never --force" % row["dirty"]
    elif merged and row["age_days"] is not None and row["age_days"] < 1:
        row["action"], row["reason"] = "ask", "merged but active today"
    elif merged:
        row["action"], row["reason"] = "remove", "clean and %s" % row["merged"]
    elif row["age_days"] is not None and row["age_days"] >= stale_days:
        row["action"], row["reason"] = "ask", "stale (%dd) and not proven merged; check PR state" % row["age_days"]
    else:
        row["action"], row["reason"] = "keep", "not merged"
    if row["action"] == "remove" and row["ignored"]:
        row["reason"] += "; %d ignored entries are deleted by git worktree remove, review them" % row["ignored"]


def decide_branch(b):
    if b["protected"]:
        b["action"], b["reason"] = "keep", "protected"
    elif b["merged"] == "ancestor":
        b["action"], b["reason"] = "delete", "merged; git branch -d"
    elif b["merged"] == "patch-equivalent":
        b["action"], b["reason"] = "ask", "squash-merged; -d refuses, -D only after confirmation"
    elif b["upstream_gone"]:
        b["action"], b["reason"] = "ask", "upstream gone but not proven merged; check PR state"
    else:
        b["action"], b["reason"] = "keep", "not merged"


def render_text(rep):
    lines = ["Base: %s   Main checkout: %s" % (rep["base"], rep["repo"]), "",
             "Worktrees:",
             "| # | Worktree | Branch | Age | Dirty | Ignored | Owned | Merged | Upstream | Action | Reason |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rep["worktrees"], 1):
        up = r["upstream"] + (" [gone]" if r["upstream_gone"] else "") if r["upstream"] else "-"
        lines.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            i, r["path"], r["branch"], "-" if r["age_days"] is None else "%dd" % r["age_days"],
            "-" if r["dirty"] is None else r["dirty"], "-" if r["ignored"] is None else r["ignored"],
            "yes" if r["owned"] else "no", r["merged"], up, r["action"], r["reason"]))
    if rep["branches"]:
        lines += ["", "Branches not checked out in any worktree:",
                  "| # | Branch | Tip | Age | Upstream | Merged | Action | Restore |",
                  "|---|---|---|---|---|---|---|---|"]
        for i, b in enumerate(rep["branches"], 1):
            up = b["upstream"] + (" [gone]" if b["upstream_gone"] else "") if b["upstream"] else "-"
            lines.append("| %d | %s | %s | %s | %s | %s | %s (%s) | `%s` |" % (
                i, b["branch"], b["tip"][:12], "-" if b["age_days"] is None else "%dd" % b["age_days"],
                up, b["merged"], b["action"], b["reason"], b["restore"]))
    return "\n".join(lines)


# ---------------------------------------------------------------- selftest

def selftest():
    tmp = Path(tempfile.mkdtemp(prefix="worktree-scan-selftest-"))
    old = int(time.time()) - 3 * 86400
    env = dict(PROBE_ENV, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_DATE="@%d +0000" % old, GIT_COMMITTER_DATE="@%d +0000" % old)
    saved = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    try:
        def g(cwd, *a):
            git(cwd, *a)
        g(tmp, "init", "-q", "--bare", "-b", "main", "remote.git")
        g(tmp, "init", "-q", "-b", "main", "repo")
        r = tmp / "repo"
        (r / ".gitignore").write_text(".worktrees/\n")
        (r / "a.txt").write_text("a\n")
        g(r, "add", ".")
        g(r, "commit", "-qm", "init")
        g(r, "remote", "add", "origin", str(tmp / "remote.git"))
        g(r, "push", "-q", "-u", "origin", "main")
        # merged by merge commit
        g(r, "checkout", "-q", "-b", "feat-merged")
        (r / "m.txt").write_text("m\n"); g(r, "add", "m.txt"); g(r, "commit", "-qm", "m")
        g(r, "checkout", "-q", "main"); g(r, "merge", "-q", "--no-ff", "-m", "merge m", "feat-merged")
        # squash merged
        g(r, "checkout", "-q", "-b", "feat-squash", "HEAD~1")
        (r / "s.txt").write_text("s\n"); g(r, "add", "s.txt"); g(r, "commit", "-qm", "s")
        g(r, "checkout", "-q", "main"); g(r, "merge", "-q", "--squash", "feat-squash"); g(r, "commit", "-qm", "squash s")
        # open, unmerged
        g(r, "checkout", "-q", "-b", "feat-open")
        (r / "o.txt").write_text("o\n"); g(r, "add", "o.txt"); g(r, "commit", "-qm", "o")
        # upstream gone, unmerged
        g(r, "checkout", "-q", "-b", "feat-gone", "main")
        (r / "g.txt").write_text("g\n"); g(r, "add", "g.txt"); g(r, "commit", "-qm", "g")
        g(r, "push", "-q", "-u", "origin", "feat-gone")
        g(r, "push", "-q", "origin", "--delete", "feat-gone")
        g(r, "fetch", "-q", "--prune", "origin")
        g(r, "checkout", "-q", "main")
        g(r, "push", "-q", "origin", "main")
        # worktrees
        g(r, "worktree", "add", "-q", ".worktrees/merged", "feat-merged")
        g(r, "worktree", "add", "-q", ".worktrees/open", "feat-open")
        (r / ".worktrees/open/untracked.txt").write_text("x\n")
        g(r, "worktree", "add", "-q", str(tmp / "outside"), "feat-squash")
        g(r, "branch", "develop", "main")
        g(r, "worktree", "add", "-q", ".worktrees/develop", "develop")
        for p in (r / ".worktrees/merged", r / ".worktrees/open", tmp / "outside", r / ".worktrees/develop"):
            idx = out(p, "rev-parse", "--path-format=absolute", "--git-path", "index")
            os.utime(idx, (old, old))
        ns = argparse.Namespace(repo=str(r), base="main", stale_days=14, owned_dir=None, select=None,
                                protect=None, branches=True, no_squash_check=False, format="json")
        rep = scan(ns)
        wt = {Path(x["path"]).name: x for x in rep["worktrees"]}
        br = {x["branch"]: x for x in rep["branches"]}
        checks = [
            ("main checkout kept", wt["repo"]["action"] == "keep" and wt["repo"]["main"]),
            ("merged worktree -> remove", wt["merged"]["merged"] == "ancestor" and wt["merged"]["action"] == "remove"),
            ("dirty worktree -> ask", wt["open"]["dirty"] == 1 and wt["open"]["action"] == "ask"),
            ("foreign worktree -> report", wt["outside"]["action"] == "report" and not wt["outside"]["owned"]),
            ("squash detected", wt["outside"]["merged"] == "patch-equivalent"),
            ("owned, merged, protected worktree -> keep", wt["develop"]["merged"] == "ancestor"
             and wt["develop"]["protected"] and wt["develop"]["action"] == "keep"),
            ("gone branch -> ask, not merged", br["feat-gone"]["upstream_gone"] and br["feat-gone"]["merged"] == "no"
             and br["feat-gone"]["action"] == "ask"),
            ("restore line", br["feat-gone"]["restore"].startswith("git branch feat-gone ")),
            ("main not in branch list", "main" not in br),
        ]
        ns.no_squash_check = True
        rep2 = scan(ns)
        wt2 = {Path(x["path"]).name: x for x in rep2["worktrees"]}
        checks.append(("no-squash-check reports no", wt2["outside"]["merged"] == "no"))
        failed = [n for n, ok in checks if not ok]
        for n, ok in checks:
            print("%s %s" % ("PASS" if ok else "FAIL", n))
        if failed:
            print(render_text(rep))
            return 1
        print("selftest OK")
        return 0
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv):
    if argv and argv[0] == "selftest":
        return selftest()
    ap = argparse.ArgumentParser(description="Read-only inventory of git worktrees and branches for a safe clean-up.")
    ap.add_argument("--repo", default=".", help="any path inside the repository (default: .)")
    ap.add_argument("--base", help="ref that merged work lands in (default: origin/HEAD target, else main/master)")
    ap.add_argument("--stale-days", type=int, default=14, help="age after which an unmerged clean worktree is flagged (default 14)")
    ap.add_argument("--owned-dir", action="append", help="worktree parent dir relative to the main checkout that this workflow owns (repeatable; default .worktrees and worktrees)")
    ap.add_argument("--select", action="append", help="worktree path the user explicitly selected (repeatable)")
    ap.add_argument("--protect", action="append", help="extra protected branch pattern, fnmatch style (repeatable)")
    ap.add_argument("--branches", action="store_true", help="also report local branches not checked out anywhere")
    ap.add_argument("--no-squash-check", action="store_true", help="skip the squash probe (writes no objects)")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    args = ap.parse_args(argv)
    try:
        rep = scan(args)
    except ScanError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2
    print(json.dumps(rep, indent=2) if args.format == "json" else render_text(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
