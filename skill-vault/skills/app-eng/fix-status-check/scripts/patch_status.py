#!/usr/bin/env python3
"""Collect path-scoped evidence on whether a reported finding is fixed on the remote default branch.

Read-only with respect to the working tree: nothing is checked out, reset or merged. The only
write is one remote-tracking ref (refs/remotes/patch-status/default) created by `git fetch`.
All git calls use argument lists (no shell). Git credentials come from the user's own git
configuration; this script never reads, accepts or prints a token.

  python3 patch_status.py --path src/auth/login.py [--commit <sha>] [--repo DIR] [--root DIR]
                          [--remote origin] [--symbol TEXT] [--timeout 120] [--no-fetch]

--path     repo-relative path of the finding (".." and absolute paths are refused)
--commit   commit the finding was reported on (default: HEAD of the owning repository)
--repo     owning repository; default: the nearest enclosing git checkout of --path under --root
--root     workspace root used for owner detection (default: current directory)
--symbol   optional function or string to pickaxe (git log -S) between the two commits
--no-fetch use refs that already exist (offline test); fetch status is then "skipped"

Prints one JSON object. `status` is one of: unavailable, identical_commit, diverged,
path_unchanged, path_changed, path_removed, path_missing_at_commit.
`suggested` is a hint only: present, needs_judgment or unknown. The final verdict is made by
reading `diff`. When status is `unavailable` or `diverged` the answer is always `unknown`;
never convert it into "not patched". Exit code 0 on any evidence result, 2 on bad arguments.
"""
import argparse
import json
import os
import re
import subprocess
import sys

REF = "refs/remotes/patch-status/default"
DIFF_LIMIT = 24000
_URL_AUTH = re.compile(r"(://)[^/@\s]+@")


def scrub(text):
    return _URL_AUTH.sub(r"\1***@", text or "").strip()


def git(repo, *args, timeout=15):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_PAGER="cat", LC_ALL="C")
    try:
        res = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True,
                             timeout=timeout, env=env, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, "", f"{type(exc).__name__}: {exc}"
    return res.returncode, res.stdout, res.stderr


def safe_path(value, root):
    raw = str(value or "").strip().replace("\\", "/")
    if not raw:
        return None, "empty path"
    if raw.startswith("/"):
        return None, "absolute paths are refused; give a repo-relative path"
    parts = [p for p in raw.split("/") if p not in ("", ".")]
    if not parts:
        return None, "empty path"
    if any(p == ".." for p in parts):
        return None, "path contains '..'"
    return "/".join(parts), None


def find_owner(root, rel):
    """Nearest enclosing checkout (primary repo or a vendored dependency) that owns rel."""
    root = os.path.realpath(root)
    cur = os.path.realpath(os.path.join(root, os.path.dirname(rel)))
    while True:
        if os.path.exists(os.path.join(cur, ".git")):
            return cur
        if cur == root or os.path.dirname(cur) == cur:
            return None
        cur = os.path.dirname(cur)


def out(obj, code=0):
    print(json.dumps(obj, indent=2, sort_keys=True))
    sys.exit(code)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--path", required=True)
    ap.add_argument("--commit")
    ap.add_argument("--repo")
    ap.add_argument("--root", default=".")
    ap.add_argument("--remote", default="origin")
    ap.add_argument("--symbol")
    ap.add_argument("--timeout", type=int, default=120)
    ap.add_argument("--no-fetch", action="store_true")
    a = ap.parse_args()

    if a.remote.startswith("-"):
        out({"status": "unavailable", "suggested": "unknown", "needs_manual_review": True,
             "reason": "remote name must not start with '-'"}, 2)
    rel, err = safe_path(a.path, a.root)
    if err:
        out({"status": "unavailable", "suggested": "unknown", "needs_manual_review": True,
             "reason": f"unsafe finding path: {err}"})
    repo = a.repo or find_owner(a.root, rel)
    if not repo or not os.path.isdir(repo):
        out({"status": "unavailable", "suggested": "unknown", "needs_manual_review": True,
             "reason": "no git checkout owns this path; pass --repo"})
    repo = os.path.realpath(repo)
    # a path under a dependency checkout is repo-relative to that dependency
    top_rc, top, _ = git(repo, "rev-parse", "--show-toplevel")
    if top_rc == 0 and a.repo is None:
        owner_top = os.path.realpath(top.strip())
        prefix = os.path.relpath(owner_top, os.path.realpath(a.root))
        if prefix != "." and (rel == prefix or rel.startswith(prefix + "/")):
            rel = rel[len(prefix):].lstrip("/")

    rc, target, e = git(repo, "rev-parse", "--verify", "--end-of-options", f"{a.commit or 'HEAD'}^{{commit}}")
    if rc != 0:
        out({"status": "unavailable", "suggested": "unknown", "needs_manual_review": True,
             "reason": f"reported commit not found in the owning repository: {scrub(e)}"})
    target = target.strip()
    result = {"repo": repo, "path": rel, "found_at_commit": target, "worktree_untouched": True}

    branch, fetch = None, "skipped"
    if not a.no_fetch:
        rc, o, e = git(repo, "ls-remote", "--heads", a.remote, "main", timeout=a.timeout)
        if rc != 0:
            out({**result, "status": "unavailable", "suggested": "unknown", "needs_manual_review": True,
                 "fetch": "failed", "reason": f"cannot reach remote: {scrub(e)}"})
        if o.strip():
            branch, spec = "main", f"+refs/heads/main:{REF}"
        else:
            rc, o, e = git(repo, "ls-remote", "--symref", a.remote, "HEAD", timeout=a.timeout)
            m = re.search(r"ref: refs/heads/(\S+)\s+HEAD", o)
            if rc != 0 or not m:
                out({**result, "status": "unavailable", "suggested": "unknown", "needs_manual_review": True,
                     "fetch": "failed", "reason": f"no main branch and default branch unresolved: {scrub(e)}"})
            branch, spec = m.group(1), f"+HEAD:{REF}"
        rc, _, e = git(repo, "fetch", "--quiet", "--no-tags", a.remote, spec, timeout=a.timeout)
        if rc != 0:
            out({**result, "status": "unavailable", "suggested": "unknown", "needs_manual_review": True,
                 "fetch": "failed", "reason": f"fetch failed: {scrub(e)}"})
        fetch = "fetched"
    rc, default, e = git(repo, "rev-parse", "--verify", "--end-of-options", f"{REF}^{{commit}}")
    if rc != 0:
        out({**result, "status": "unavailable", "suggested": "unknown", "needs_manual_review": True,
             "fetch": fetch, "reason": "default-branch ref is not available"})
    default = default.strip()
    result.update({"compared_branch": branch, "default_commit": default, "fetch": fetch})

    if default == target:
        out({**result, "status": "identical_commit", "suggested": "present", "needs_manual_review": False,
             "reason": "reported commit is the current default-branch tip"})
    if git(repo, "merge-base", "--is-ancestor", target, default)[0] != 0:
        shallow = git(repo, "rev-parse", "--is-shallow-repository")[1].strip() == "true"
        why = ("shallow clone, history too short to compare (run git fetch --unshallow yourself)"
               if shallow else "default branch does not descend from the reported commit")
        out({**result, "status": "diverged", "suggested": "unknown", "needs_manual_review": True,
             "reason": why})

    t_has = git(repo, "cat-file", "-e", f"{target}:{rel}")[0] == 0
    d_has = git(repo, "cat-file", "-e", f"{default}:{rel}")[0] == 0
    result.update({"path_at_commit": t_has, "path_at_default": d_has})
    if not t_has:
        out({**result, "status": "path_missing_at_commit", "suggested": "unknown", "needs_manual_review": True,
             "reason": "path does not exist at the reported commit; the reported path is wrong"})
    log = git(repo, "log", "--max-count=20", "--format=%H\t%aI\t%s", f"{target}..{default}", "--", rel)[1]
    commits = [ln for ln in log.splitlines() if ln]
    result["commits_touching_path"] = commits
    renames = git(repo, "log", "--max-count=5", "--diff-filter=DR", "--name-status", "--format=%H\t%s",
                  f"{target}..{default}", "--", rel)[1].strip()
    if renames:
        result["delete_or_rename_log"] = renames
    if a.symbol:
        pick = git(repo, "log", "--max-count=10", "--format=%H\t%s", "-S", a.symbol,
                   f"{target}..{default}", "--", rel)[1]
        result["symbol_changes"] = [ln for ln in pick.splitlines() if ln]
    if not d_has:
        out({**result, "status": "path_removed", "suggested": "needs_judgment", "needs_manual_review": False,
             "reason": "path no longer exists on the default branch: deleted or renamed; read delete_or_rename_log"})
    same_blob = (git(repo, "rev-parse", f"{target}:{rel}")[1] == git(repo, "rev-parse", f"{default}:{rel}")[1])
    if same_blob:
        out({**result, "status": "path_unchanged", "suggested": "present", "needs_manual_review": False,
             "reason": "file is byte-identical on the default branch; a fix could still live in another file"})
    diff = git(repo, "diff", "--no-ext-diff", "--unified=20", target, default, "--", rel)[1]
    truncated = len(diff) > DIFF_LIMIT
    out({**result, "status": "path_changed", "suggested": "needs_judgment", "needs_manual_review": False,
         "diff": diff[:DIFF_LIMIT] + ("\n[diff truncated]" if truncated else ""), "diff_truncated": truncated,
         "reason": "file changed after the reported commit; read the diff and decide"})


if __name__ == "__main__":
    main()
