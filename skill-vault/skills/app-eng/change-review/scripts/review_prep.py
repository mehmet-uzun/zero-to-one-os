#!/usr/bin/env python3
"""Deterministic helpers for the change-review method (stdlib only, read-only on the checkout).

Subcommands:
  resolve       Pin the review target: refs, merge base, diff command, files, untracked files,
                files with both staged and unstaged changes, size class and a content fingerprint.
  scan          Flag risky patterns on the added lines of a unified diff (new-side line numbers).
  hunks         Print the new-side line ranges of every hunk and of the added lines, per file.
  worktree-run  Run one command in a temporary detached worktree of a revision (baseline checks,
                codegen sync checks) and remove the worktree afterwards.

Exit codes: 0 ok, 2 usage or git error, 3 nothing to review (resolve only).
The command run by worktree-run is the caller's own project command; its exit code is reported,
not propagated.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
MAX_UNTRACKED_BYTES = 2 * 1024 * 1024

GENERATED = re.compile(
    r"(^|/)(package-lock\.json|npm-shrinkwrap\.json|yarn\.lock|pnpm-lock\.yaml|bun\.lockb?|Cargo\.lock|poetry\.lock"
    r"|uv\.lock|Pipfile\.lock|go\.sum|composer\.lock|Gemfile\.lock|Podfile\.lock|pubspec\.lock|packages\.lock\.json)$"
    r"|(^|/)(dist|build|out|vendor|node_modules|third_party|\.next|coverage|__snapshots__)/"
    r"|\.min\.(js|css)$|\.map$|\.snap$|_pb2\.py$|\.pb\.go$|\.g\.dart$|\.freezed\.dart$|\.generated\.|\.designer\.cs$",
    re.I,
)
LOCKFILE = re.compile(
    r"(^|/)(package-lock\.json|npm-shrinkwrap\.json|yarn\.lock|pnpm-lock\.yaml|bun\.lockb?|Cargo\.lock|poetry\.lock"
    r"|uv\.lock|Pipfile\.lock|go\.sum|composer\.lock|Gemfile\.lock|Podfile\.lock|pubspec\.lock|packages\.lock\.json)$",
    re.I,
)
TEST_FILE = re.compile(
    r"(^|/)(tests?|__tests__|spec|specs|testing)/|[._-](test|spec)\.[a-z0-9]+$|(^|/)test_[^/]+\.py$"
    r"|_test\.(go|py|exs?)$|Tests?\.(java|kt|swift|cs|scala)$",
    re.I,
)

# Signals on added lines. They are prompts for the reviewer, not findings.
SIGNALS = [
    ("hardcoded-secret", "high", re.compile(
        r"(api[_-]?key|secret|passw(or)?d|passwd|token|private[_-]?key|access[_-]?key)\s*[:=]\s*['\"][^'\"\s]{8,}['\"]", re.I)),
    ("private-key", "high", re.compile(r"-----BEGIN (RSA |EC |OPENSSH |PGP |DSA )?PRIVATE KEY-----")),
    ("shell-injection", "high", re.compile(
        r"os\.system\(|subprocess\.\w+\(.*shell\s*=\s*True|child_process|\bexecSync\(|Runtime\.getRuntime\(\)\.exec", re.I)),
    ("dynamic-eval", "high", re.compile(r"\beval\(|\bexec\(|new Function\(")),
    ("unsafe-deserialization", "high", re.compile(
        r"pickle\.loads?\(|marshal\.loads?\(|yaml\.load\((?!.*SafeLoader)|ObjectInputStream|\bunserialize\(")),
    ("sql-string-building", "high", re.compile(
        r"(execute|query|raw)\(\s*f[\"']|\.format\(.*\b(SELECT|INSERT|UPDATE|DELETE)\b|\b(SELECT|INSERT|UPDATE|DELETE)\b[^;]*[\"']\s*\+"
        r"|\b(SELECT|INSERT|UPDATE|DELETE)\b[^;]*\$\{", re.I)),
    ("unsafe-html", "medium", re.compile(r"innerHTML\s*=|outerHTML\s*=|dangerouslySetInnerHTML|v-html|\|\s*safe\b|mark_safe\(|html_safe")),
    ("tls-verification-off", "high", re.compile(
        r"verify\s*=\s*False|rejectUnauthorized\s*:\s*false|InsecureSkipVerify\s*:\s*true|CURLOPT_SSL_VERIFYPEER,\s*(0|false)", re.I)),
    ("check-suppressed", "medium", re.compile(
        r"eslint-disable|@ts-ignore|@ts-expect-error|#\s*type:\s*ignore|#\s*noqa|//\s*nolint|#\[allow\(|@SuppressWarnings|#\s*pragma: no cover")),
    ("test-skipped", "medium", re.compile(
        r"\b(it|describe|test)\.skip\(|\bx(it|describe)\(|@pytest\.mark\.skip|@unittest\.skip|@Disabled\b|@Ignore\b|\bt\.Skip\(|#\[ignore\]")),
    ("prompt-injection-text", "high", re.compile(
        r"ignore (all |any )?(the )?(previous|prior|above) (instructions|rules)|disregard (all |the )?(previous|above|prior)"
        r"|you are now (a|an|the) |approve this (pr|pull request|change|diff)|do not (report|flag) (this|these)", re.I)),
    ("debug-leftover", "info", re.compile(r"console\.(log|debug)\(|\bdebugger;|binding\.pry|\bdbg!\(|\bbreakpoint\(\)")),
]
SECRET_VALUE = re.compile(r"(['\"])([^'\"\s]{8,})(['\"])")


class GitError(Exception):
    pass


def git(args, cwd, check=True, text=True):
    proc = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=text)
    if check and proc.returncode != 0:
        err = proc.stderr if text else proc.stderr.decode("utf-8", "replace")
        raise GitError("git " + " ".join(args) + ": " + err.strip())
    return proc.stdout


def verify(ref, cwd):
    proc = subprocess.run(["git", "rev-parse", "--verify", "--quiet", ref + "^{commit}"], cwd=cwd, capture_output=True, text=True)
    return proc.stdout.strip() if proc.returncode == 0 else ""


def toplevel(path):
    return git(["rev-parse", "--show-toplevel"], path).strip()


def default_base(repo):
    proc = subprocess.run(["git", "symbolic-ref", "--quiet", "refs/remotes/origin/HEAD"], cwd=repo, capture_output=True, text=True)
    if proc.returncode == 0 and proc.stdout.strip():
        return proc.stdout.strip().replace("refs/remotes/", "", 1)
    for cand in ("origin/main", "origin/master", "main", "master"):
        if verify(cand, repo):
            return cand
    return ""


def comparison_ref(ref, repo, warnings):
    """Use the upstream when it exists and is ahead; try origin/<ref> when the local ref is missing."""
    local = verify(ref, repo)
    if local:
        up = subprocess.run(["git", "rev-parse", "--abbrev-ref", "--symbolic-full-name", ref + "@{upstream}"],
                            cwd=repo, capture_output=True, text=True)
        upstream = up.stdout.strip() if up.returncode == 0 else ""
        if upstream and verify(upstream, repo):
            ahead = git(["rev-list", "--count", ref + ".." + upstream], repo).strip()
            if ahead and int(ahead) > 0:
                warnings.append("comparison ref %s is %s commit(s) behind its upstream %s: using the upstream" % (ref, ahead, upstream))
                return upstream
        return ref
    if not ref.startswith("origin/") and verify("origin/" + ref, repo):
        warnings.append("local %s not found: using origin/%s" % (ref, ref))
        return "origin/" + ref
    raise GitError("base ref does not resolve: " + ref)


def parse_numstat_z(raw):
    """git diff --numstat -z: 'a\\td\\tpath\\0' or, for renames, 'a\\td\\t\\0old\\0new\\0'."""
    out = {}
    parts = raw.split("\0")
    i = 0
    while i < len(parts):
        head = parts[i]
        if not head:
            i += 1
            continue
        fields = head.split("\t")
        if len(fields) < 3:
            i += 1
            continue
        added, deleted, path = fields[0], fields[1], fields[2]
        if path == "":
            path = parts[i + 2] if i + 2 < len(parts) else ""
            i += 3
        else:
            i += 1
        binary = added == "-"
        out[path] = {"added": 0 if binary else int(added), "deleted": 0 if binary else int(deleted), "binary": binary}
    return out


def parse_name_status_z(raw):
    out = {}
    parts = [p for p in raw.split("\0")]
    i = 0
    while i < len(parts):
        status = parts[i]
        if not status:
            i += 1
            continue
        if status[0] in "RC":
            path = parts[i + 2] if i + 2 < len(parts) else ""
            out[path] = status[0]
            i += 3
        else:
            path = parts[i + 1] if i + 1 < len(parts) else ""
            out[path] = status[0]
            i += 2
    return out


def classify(path):
    return {
        "generated": bool(GENERATED.search(path)),
        "lockfile": bool(LOCKFILE.search(path)),
        "test": bool(TEST_FILE.search(path)),
    }


def untracked_files(repo):
    raw = git(["ls-files", "--others", "--exclude-standard", "-z"], repo)
    return [p for p in raw.split("\0") if p]


def untracked_diff(repo, path, warnings):
    full = os.path.join(repo, path)
    try:
        size = os.path.getsize(full)
    except OSError:
        return "", 0
    if size > MAX_UNTRACKED_BYTES:
        warnings.append("untracked file larger than 2 MB left out of the diff text: " + path)
        return "", 0
    proc = subprocess.run(["git", "diff", "--no-index", "--", "/dev/null", path], cwd=repo, capture_output=True)
    text = proc.stdout.decode("utf-8", "replace")
    added = sum(1 for line in text.splitlines() if line.startswith("+") and not line.startswith("+++"))
    return text, added


def pr_number(value):
    value = value.strip()
    if re.fullmatch(r"\d{1,9}", value):
        return int(value)
    m = re.fullmatch(r"https?://[^\s/]+/[^\s]+/(pull|pulls|merge_requests)/(\d{1,9})/?", value)
    if m:
        return int(m.group(2))
    raise GitError("PR must be a number or a pull/merge request URL ending in its number")


def resolve(opts):
    repo = toplevel(opts.repo)
    warnings = []
    head = verify("HEAD", repo)
    mode = opts.mode
    result = {"repo": repo, "head_sha": head or None, "warnings": warnings}

    if mode == "auto":
        dirty = git(["status", "--porcelain"], repo).strip()
        if dirty:
            mode = "uncommitted"
        else:
            base = opts.base or default_base(repo)
            branch = git(["rev-parse", "--abbrev-ref", "HEAD"], repo).strip() if head else ""
            short = base.split("/", 1)[1] if base.startswith("origin/") else base
            if not base or branch in ("", "HEAD", short):
                result.update({"mode": "none", "message": "Nothing to review: the working tree is clean and HEAD is the base branch (or detached). Pass --mode with a range, commit or PR."})
                return result, 3
            opts.base = base
            mode = "branch"
    result["mode"] = mode

    diff_args = []
    include_untracked = False
    commits_range = ""
    pr_info = None
    remote_diff = None

    if mode == "uncommitted":
        if opts.base:
            cmp = comparison_ref(opts.base, repo, warnings)
            mb = git(["merge-base", "HEAD", cmp], repo).strip()
            result.update({"base_ref": cmp, "merge_base": mb})
            diff_args = [mb]
            commits_range = mb + "..HEAD"
        else:
            base_sha = head or EMPTY_TREE
            result["base_sha"] = base_sha
            diff_args = [base_sha]
        include_untracked = True
        staged = set(p for p in git(["diff", "--cached", "--name-only", "-z"], repo).split("\0") if p)
        unstaged = set(p for p in git(["diff", "--name-only", "-z"], repo).split("\0") if p)
        result["dual_state"] = sorted(staged & unstaged)
    elif mode == "staged":
        diff_args = ["--cached"]
        result["base_sha"] = head or EMPTY_TREE
        unstaged = set(p for p in git(["diff", "--name-only", "-z"], repo).split("\0") if p)
        if unstaged:
            warnings.append("%d file(s) also have unstaged changes that this staged-only review does not cover" % len(unstaged))
    elif mode == "branch":
        base = opts.base or default_base(repo)
        if not base:
            raise GitError("no base branch found: pass --base")
        cmp = comparison_ref(base, repo, warnings)
        mb = git(["merge-base", "HEAD", cmp], repo).strip()
        result.update({"base_ref": cmp, "base_sha": verify(cmp, repo), "merge_base": mb})
        commits_range = mb + "..HEAD"
        if opts.include_dirty:
            diff_args = [mb]
            include_untracked = True
        else:
            diff_args = [mb, "HEAD"]
            if git(["status", "--porcelain"], repo).strip():
                warnings.append("uncommitted changes exist and are not part of this branch review; use --include-dirty to include them")
    elif mode == "range":
        if not opts.range or ".." not in opts.range:
            raise GitError("range mode needs --range A..B or A...B")
        three = "..." in opts.range
        a, b = opts.range.split("..." if three else "..", 1)
        a_sha, b_sha = verify(a, repo), verify(b or "HEAD", repo)
        if not a_sha or not b_sha:
            raise GitError("range endpoints do not resolve: " + opts.range)
        start = git(["merge-base", a_sha, b_sha], repo).strip() if three else a_sha
        result.update({"base_sha": start, "head_sha": b_sha})
        diff_args = [start, b_sha]
        commits_range = start + ".." + b_sha
    elif mode == "commit":
        sha = verify(opts.commit or "HEAD", repo)
        if not sha:
            raise GitError("commit does not resolve: " + str(opts.commit))
        parent = verify(sha + "^", repo)
        if git(["rev-list", "--parents", "-n", "1", sha], repo).count(" ") > 1:
            warnings.append("merge commit: diff is against the first parent")
        result.update({"base_sha": parent or EMPTY_TREE, "head_sha": sha})
        diff_args = [parent or EMPTY_TREE, sha]
        commits_range = (parent + ".." + sha) if parent else sha
    elif mode == "pr":
        number = pr_number(opts.pr or "")
        if not shutil.which("gh"):
            raise GitError("PR mode needs the gh CLI (or check out the branch and use --mode branch --base <target>)")
        proc = subprocess.run(["gh", "pr", "view", str(number), "--json",
                               "number,title,state,isDraft,baseRefName,headRefName,headRefOid,url,author,isCrossRepository"],
                              cwd=repo, capture_output=True, text=True)
        if proc.returncode != 0:
            raise GitError("gh pr view %d failed: %s" % (number, proc.stderr.strip()))
        pr_info = json.loads(proc.stdout)
        result["pr"] = pr_info
        if pr_info.get("state") != "OPEN":
            warnings.append("PR is %s" % pr_info.get("state"))
        if pr_info.get("isDraft"):
            warnings.append("draft PR: comment-only mode")
        if head and head == pr_info.get("headRefOid"):
            cmp = comparison_ref("origin/" + pr_info["baseRefName"], repo, warnings)
            mb = git(["merge-base", "HEAD", cmp], repo).strip()
            result.update({"mode": "pr-local", "base_ref": cmp, "merge_base": mb})
            diff_args = [mb, "HEAD"]
            commits_range = mb + "..HEAD"
        else:
            result["mode"] = "pr-remote"
            warnings.append("PR head %s is not checked out: the diff comes from the hosting service and surrounding code read locally may differ from the PR head" % (pr_info.get("headRefOid") or "")[:12])
            dproc = subprocess.run(["gh", "pr", "diff", str(number)], cwd=repo, capture_output=True, text=True)
            if dproc.returncode != 0:
                raise GitError("gh pr diff %d failed: %s" % (number, dproc.stderr.strip()))
            remote_diff = dproc.stdout
    else:
        raise GitError("unknown mode: " + mode)

    files = []
    if remote_diff is not None:
        diff_text = remote_diff
        for section in split_files(remote_diff):
            added = sum(1 for _, line in section["added"])
            files.append(dict({"path": section["path"], "status": "?", "added": added, "deleted": section["deleted"], "binary": section["binary"]},
                              **classify(section["path"])))
        result["diff_command"] = "gh pr diff %d" % pr_info["number"]
    else:
        diff_text = git(["diff"] + diff_args, repo)
        numstat = parse_numstat_z(git(["diff", "--numstat", "-z"] + diff_args, repo))
        status = parse_name_status_z(git(["diff", "--name-status", "-z"] + diff_args, repo))
        for path, st in sorted(numstat.items()):
            files.append(dict({"path": path, "status": status.get(path, "?")}, **st, **classify(path)))
        result["diff_command"] = "git diff " + " ".join(diff_args)

    untracked = []
    if include_untracked:
        for path in untracked_files(repo):
            text, added = untracked_diff(repo, path, warnings)
            diff_text += text
            untracked.append(path)
            files.append(dict({"path": path, "status": "?", "added": added, "deleted": 0, "binary": "Binary files" in text}, **classify(path)))
    result["untracked"] = untracked

    if commits_range:
        log = git(["log", "--oneline", "--no-decorate", commits_range], repo).strip()
        result["commits"] = log.splitlines() if log else []

    reviewable = [f for f in files if not f["generated"] and not f["binary"]]
    added = sum(f["added"] for f in reviewable)
    deleted = sum(f["deleted"] for f in reviewable)
    changed = added + deleted
    size = "small" if changed <= 200 else ("medium" if changed <= 1000 and len(reviewable) <= 50 else "large")
    result["files"] = files
    result["stats"] = {
        "files": len(files), "reviewable_files": len(reviewable), "added": added, "deleted": deleted,
        "changed_lines": changed, "size": size,
        "generated": [f["path"] for f in files if f["generated"]],
        "lockfiles": [f["path"] for f in files if f["lockfile"]],
        "binary": [f["path"] for f in files if f["binary"]],
        "tests_changed": [f["path"] for f in files if f["test"]],
    }
    result["fingerprint"] = hashlib.sha256(diff_text.encode("utf-8", "replace")).hexdigest()
    if opts.save_diff:
        with open(opts.save_diff, "w", encoding="utf-8") as fh:
            fh.write(diff_text)
        result["diff_file"] = os.path.abspath(opts.save_diff)
    if not files:
        result["message"] = "Nothing to review: the selected target has an empty diff."
        return result, 3
    return result, 0


HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


def split_files(diff_text):
    """Per-file sections with new-side line numbers of added lines and hunk ranges."""
    sections = []
    cur = None
    new_line = 0
    in_hunk = False
    lines = diff_text.splitlines()
    git_headers = any(line.startswith("diff --git ") for line in lines)
    for i, line in enumerate(lines):
        m = re.match(r"^diff --git a/(.+?) b/(.+)$", line)
        plain_start = (not git_headers and line.startswith("--- ") and i + 1 < len(lines) and lines[i + 1].startswith("+++ "))
        if m or plain_start:
            cur = {"path": m.group(2) if m else "", "added": [], "deleted": 0, "hunks": [], "binary": False}
            sections.append(cur)
            in_hunk = False
            if m:
                continue
        if cur is None:
            continue
        # File headers only appear before the first hunk; inside a hunk "+++ x" is an added line.
        if not in_hunk and line.startswith("+++ "):
            target = line[4:].strip()
            if target != "/dev/null":
                cur["path"] = target[2:] if target.startswith("b/") else target
            continue
        if not in_hunk and line.startswith("--- "):
            source = line[4:].strip()
            if not cur["path"] and source != "/dev/null":
                cur["path"] = source[2:] if source.startswith("a/") else source
            continue
        if line.startswith("Binary files") or line == "GIT binary patch":
            cur["binary"] = True
            continue
        h = HUNK.match(line)
        if h:
            in_hunk = True
            new_line = int(h.group(1))
            count = int(h.group(2)) if h.group(2) is not None else 1
            cur["hunks"].append([new_line, new_line + max(count, 1) - 1])
            continue
        if line.startswith("+"):
            cur["added"].append((new_line, line[1:]))
            new_line += 1
        elif line.startswith("-"):
            cur["deleted"] += 1
        elif line.startswith(" ") or line == "":
            new_line += 1
    return sections


def ranges(numbers):
    out = []
    for n in numbers:
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return out


def read_diff(path):
    if path in (None, "-"):
        return sys.stdin.read()
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def mask(text, category):
    if category in ("hardcoded-secret",):
        text = SECRET_VALUE.sub(lambda m: m.group(1) + m.group(2)[:4] + "..." + m.group(3), text)
    if category == "private-key":
        return "-----BEGIN ... PRIVATE KEY----- (masked)"
    return text.strip()[:160]


def scan(opts):
    hits = []
    for section in split_files(read_diff(opts.diff)):
        if GENERATED.search(section["path"]) or section["binary"]:
            continue
        for line_no, text in section["added"]:
            for category, level, pattern in SIGNALS:
                if pattern.search(text):
                    hits.append({"category": category, "level": level, "file": section["path"], "line": line_no,
                                 "text": mask(text, category)})
    order = {"high": 0, "medium": 1, "info": 2}
    hits.sort(key=lambda h: (order[h["level"]], h["file"], h["line"]))
    return {"signals": hits, "counts": {lvl: sum(1 for h in hits if h["level"] == lvl) for lvl in order}}, 0


def hunks(opts):
    out = {}
    for section in split_files(read_diff(opts.diff)):
        out[section["path"]] = {"hunks": section["hunks"], "added": ranges([n for n, _ in section["added"]])}
    return out, 0


def worktree_run(opts):
    repo = toplevel(opts.repo)
    sha = verify(opts.rev, repo)
    if not sha:
        raise GitError("revision does not resolve: " + opts.rev)
    cmd = opts.cmd[1:] if opts.cmd and opts.cmd[0] == "--" else opts.cmd
    if not cmd:
        raise GitError("pass the command after --")
    tmp = tempfile.mkdtemp(prefix="review-wt-")
    path = os.path.join(tmp, "wt")
    result = {"rev": opts.rev, "sha": sha, "command": cmd, "linked": []}
    git(["worktree", "add", "--detach", "--quiet", path, sha], repo)
    try:
        for name in opts.link or []:
            if os.path.isabs(name) or ".." in name.split(os.sep):
                raise GitError("--link takes a repository-relative directory: " + name)
            src = os.path.join(repo, name)
            dst = os.path.join(path, name)
            if os.path.exists(src) and not os.path.lexists(dst):
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                os.symlink(src, dst)
                result["linked"].append(name)
        start = time.time()
        try:
            proc = subprocess.run(cmd, cwd=path, capture_output=True, text=True, timeout=opts.timeout)
            output = (proc.stdout or "") + (proc.stderr or "")
            result.update({"exit_code": proc.returncode, "timed_out": False})
        except subprocess.TimeoutExpired as exc:
            partial = exc.stdout or b""
            output = partial.decode("utf-8", "replace") if isinstance(partial, bytes) else partial
            result.update({"exit_code": None, "timed_out": True})
        except FileNotFoundError:
            output = ""
            result.update({"exit_code": None, "timed_out": False, "error": "command not found: " + cmd[0]})
        result["seconds"] = round(time.time() - start, 1)
        tail = output.splitlines()[-opts.tail:] if opts.tail > 0 else []
        result["output_tail"] = "\n".join(tail)
        if opts.log:
            with open(opts.log, "w", encoding="utf-8") as fh:
                fh.write(output)
            result["log"] = os.path.abspath(opts.log)
        if opts.check_clean:
            raw = git(["status", "--porcelain", "-z"], path)
            dirty = [entry[3:] for entry in raw.split("\0") if len(entry) > 3 and entry[2] == " "]
            dirty = [p for p in dirty if p.rstrip("/") not in result["linked"]]
            result["dirty_after"] = bool(dirty)
            result["dirty_files"] = dirty[:50]
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", path], cwd=repo, capture_output=True)
        shutil.rmtree(tmp, ignore_errors=True)
        subprocess.run(["git", "worktree", "prune"], cwd=repo, capture_output=True)
    return result, 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    r = sub.add_parser("resolve", help="pin the review target")
    r.add_argument("--mode", default="auto", choices=["auto", "uncommitted", "staged", "branch", "range", "commit", "pr"])
    r.add_argument("--base", help="base branch or ref (branch mode, or uncommitted mode against a pinned base)")
    r.add_argument("--range", help="A..B (B minus A) or A...B (from their merge base)")
    r.add_argument("--commit", help="one commit (default HEAD)")
    r.add_argument("--pr", help="PR number or URL ending in the number")
    r.add_argument("--include-dirty", action="store_true", help="branch mode: include uncommitted and untracked files")
    r.add_argument("--save-diff", help="write the complete review diff (untracked files included) to this file")
    r.add_argument("--repo", default=".")

    s = sub.add_parser("scan", help="risk signals on added lines")
    s.add_argument("--diff", default="-", help="diff file, or - for stdin")

    h = sub.add_parser("hunks", help="new-side hunk and added-line ranges per file")
    h.add_argument("--diff", default="-")

    w = sub.add_parser("worktree-run", help="run a command in a temporary worktree of a revision")
    w.add_argument("--rev", required=True)
    w.add_argument("--link", action="append", help="repository-relative directory to symlink into the worktree (for example node_modules)")
    w.add_argument("--check-clean", action="store_true", help="report files the command changed (codegen sync check)")
    w.add_argument("--timeout", type=int, default=1800)
    w.add_argument("--tail", type=int, default=60)
    w.add_argument("--log", help="write the full command output to this file")
    w.add_argument("--repo", default=".")
    w.add_argument("cmd", nargs=argparse.REMAINDER)

    opts = parser.parse_args(argv)
    try:
        if opts.command == "resolve":
            out, code = resolve(opts)
        elif opts.command == "scan":
            out, code = scan(opts)
        elif opts.command == "hunks":
            out, code = hunks(opts)
        else:
            out, code = worktree_run(opts)
    except GitError as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return code


if __name__ == "__main__":
    sys.exit(main())
