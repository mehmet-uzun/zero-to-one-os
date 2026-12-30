#!/usr/bin/env python3
"""Session handoff and checkpoint tool. Python 3.9+ standard library, plus git when present.

Subcommands
  where     [--store project|user]          resolved handoff directory and its git-ignore state
  new       SLUG [--kind handoff|checkpoint] [--goal T] [--focus T] [--to NAME]
            [--continues-from FILE|latest] [--store project|user]
                                            write a scaffold and print its path on the first line
  refresh   [--kind K] [--max-age-hours 12] path of a recent same-branch file to update in place
  list      [--any-branch] [--json]         handoffs and checkpoints of this project, newest first
  latest    [--kind K] [--any-branch]       best file to resume from (unfilled scaffolds are skipped)
  check     FILE [--mode strict|warn] [--json] [--no-git]
                                            fidelity, redaction and duplication checks
  stale     FILE [--json]                   staleness of a handoff against the current git state
  clean     [--days 30] [--apply]           move expired files to .archive/ (dry run by default)
  selftest                                  run the built-in fixtures

Storage (same contract as the session-lifecycle-hooks SessionStart loader)
  project mode: <repo root>/.handoff/   (created with a .gitignore containing '*')
  user mode:    ${HANDOFF_HOME:-${XDG_STATE_HOME:-~/.local/state}/claude-handoffs}/<name>-<hash>/
  Write target: --store, then $HANDOFF_STORE, then whichever directory already exists, else project.
  File names:   YYYY-MM-DD-HHMMSS-<slug>.md with a small frontmatter (kind, created, branch, head, ...).

Exit codes: 0 ok; 1 check failed, nothing found or STALE; 2 usage or IO error; 3 VERY_STALE or UNKNOWN.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

NAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})-(\d{6})-([a-z0-9-]+)\.md$")
TODO_RE = re.compile(r"\[TODO:[^\]]*\]")
ALLOW_MARKER = "<!-- handoff:allow secret -->"
KINDS = ("handoff", "checkpoint")

REQUIRED = {
    "handoff": ["Goal", "State", "Tried and failed", "Open decisions", "Next steps", "Artifacts"],
    "checkpoint": ["Completed", "State", "Next steps"],
}
RECOMMENDED = {
    "handoff": ["Current best theory", "Constraints", "Skills to use"],
    "checkpoint": ["Open questions", "Active rules", "Context for next session"],
}
MAX_LINES = {"handoff": 150, "checkpoint": 50}

FOCUS = [
    (r"ship|deploy|release|publish|pr|merge", "Ship",
     ["exact command or pipeline that ships it, and the checks that must be green",
      "who approves, and the rollback plan"]),
    (r"review|audit", "Review",
     ["review checklist and the sensitive files", "similar patterns elsewhere in the codebase"]),
    (r"debug|fix|bug|investigate|regression", "Debug",
     ["exact symptom and the smallest reproduction", "logs or traces that were most informative"]),
    (r"design|plan|scope|architecture|spec", "Design",
     ["outcome the design must achieve and its non-negotiable constraint",
      "rejected alternatives with reasons; what is hard to reverse"]),
    (r"test|qa|coverage", "Test",
     ["test plan and existing coverage", "edge cases and how success is measured"]),
]

ARTIFACT_HINT = re.compile(
    r"(\b[0-9a-f]{7,40}\b|#\d+|\b(?:PR|issue|MR)\s*#?\d+\b|https?://|`[^`]+`"
    r"|\b[\w.-]+/[\w./-]+|\b[\w-]+\.(?:py|md|ts|tsx|js|jsx|json|ya?ml|toml|sql|sh|go|rs|java|rb|cs|kt|swift|c|cc|cpp|h)\b)",
    re.IGNORECASE)

SECRET_PATTERNS = [
    ("aws_access_key", r"\bAKIA[0-9A-Z]{16}\b", "high"),
    ("aws_secret_key", r"(?i)aws.{0,20}(secret|access).{0,20}[=:]\s*['\"]?[A-Za-z0-9/+=]{40}", "high"),
    ("github_token", r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}\b", "high"),
    ("github_fine_grained_token", r"\bgithub_pat_[A-Za-z0-9_]{22,}", "high"),
    ("anthropic_key", r"\bsk-ant-[A-Za-z0-9_-]{20,}", "high"),
    ("openai_style_key", r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}", "high"),
    ("slack_token", r"\bxox[abprs]-[A-Za-z0-9-]{10,}", "high"),
    ("google_api_key", r"\bAIza[0-9A-Za-z_-]{35}\b", "high"),
    ("stripe_key", r"\b(?:sk|pk|rk)_(?:live|test)_[A-Za-z0-9]{16,}\b", "high"),
    ("private_key_block", r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "high"),
    ("jwt", r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}", "high"),
    ("secret_assignment",
     r"(?i)\b(?:password|passwd|pwd|secret|token|api[_-]?key|access[_-]?key|client[_-]?secret|db[_-]?url|database[_-]?url)\b"
     r"\s*[=:]\s*['\"]?[^\s'\"<>`]{6,}", "high"),
    ("db_connection_string", r"\b(?:postgres|postgresql|mysql|mongodb(?:\+srv)?|redis|amqp)://[^\s'\"<>:/]+:[^\s'\"<>@]+@", "high"),
    ("bearer_token", r"(?i)\bbearer\s+[A-Za-z0-9_\-.=]{20,}", "high"),
    ("url_with_token", r"https?://\S*[?&](?:token|access_token|api_key|key|sig)=[^\s&'\"<>]+", "high"),
    ("email_address", r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", "medium"),
    ("private_ip", r"(?<![\d.])(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})(?![\d.])", "low"),
]
SECRET_RES = [(n, re.compile(p), s) for n, p, s in SECRET_PATTERNS]

DUP_PRD = ["problem statement", "success metrics", "out of scope", "user stories", "acceptance criteria"]
DUP_ADR = ["status: accepted", "status: proposed", "consequences:", "alternatives considered"]
DUP_ISSUE = ["steps to reproduce", "expected behavior", "actual behavior"]
DUP_COMMIT = re.compile(r"^(?:feat|fix|docs|chore|refactor|test|ci|build|perf)(?:\([^)]*\))?!?:\s")


# ---------------------------------------------------------------- helpers

def run(cmd, cwd, timeout=5):
    """Run a command; return stdout (unstripped) on exit 0, else None."""
    try:
        r = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def project_root(cwd=None):
    cwd = Path(cwd or os.getcwd()).resolve()
    top = run(["git", "rev-parse", "--show-toplevel"], cwd)
    return Path(top.strip()).resolve() if top and top.strip() else cwd


def project_key(root):
    base = re.sub(r"[^a-z0-9]+", "-", root.name.lower()).strip("-") or "root"
    return "%s-%s" % (base[:40], hashlib.sha1(str(root).encode("utf-8")).hexdigest()[:10])


def user_base():
    if os.environ.get("HANDOFF_HOME"):
        return Path(os.environ["HANDOFF_HOME"]).expanduser()
    xdg = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(xdg).expanduser() / "claude-handoffs"


def store_dirs(root):
    return {"project": root / ".handoff", "user": user_base() / project_key(root)}


def write_target(root, store=None):
    dirs = store_dirs(root)
    store = store or os.environ.get("HANDOFF_STORE")
    if store in dirs:
        return store, dirs[store]
    for mode in ("project", "user"):
        if dirs[mode].is_dir():
            return mode, dirs[mode]
    return "project", dirs["project"]


def ensure_dir(mode, d):
    d.mkdir(parents=True, exist_ok=True)
    if mode == "project":
        gi = d / ".gitignore"
        if not gi.exists():
            gi.write_text("# Handoffs are working documents; this file keeps the whole directory out of git.\n*\n",
                          encoding="utf-8")


def now_local():
    return dt.datetime.now().astimezone()


def git_info(root):
    if (run(["git", "rev-parse", "--is-inside-work-tree"], root) or "").strip() != "true":
        return None
    status = run(["git", "status", "--porcelain"], root) or ""
    dirty = [ln[3:].strip() for ln in status.splitlines() if len(ln) > 3]
    return {
        "branch": (run(["git", "branch", "--show-current"], root) or "").strip() or "(detached)",
        "head": (run(["git", "rev-parse", "--short", "HEAD"], root) or "").strip(),
        "subject": (run(["git", "log", "-1", "--format=%s"], root) or "").strip(),
        "log": [ln for ln in (run(["git", "log", "--oneline", "-5", "--no-decorate"], root) or "").splitlines() if ln],
        "dirty": dirty,
    }


def parse_doc(text):
    fm, body = {}, text
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            for line in text[4:end].splitlines():
                m = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
                if not m:
                    continue
                val = m.group(2).strip()
                if val.startswith('"'):
                    try:
                        val = json.loads(val)
                    except ValueError:
                        val = val.strip('"')
                fm[m.group(1)] = val
            body = text[end + 4:].lstrip("\n")
    return fm, body


def sections(body):
    out, cur, buf = {}, None, []
    for line in body.splitlines():
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            if cur is not None:
                out[cur] = "\n".join(buf).strip()
            cur, buf = m.group(1).strip(), []
        elif cur is not None:
            buf.append(line)
    if cur is not None:
        out[cur] = "\n".join(buf).strip()
    return out


def find_section(secs, name):
    want = name.lower()
    for k, v in secs.items():
        if k.lower() == want or k.lower().startswith(want + " ") or k.lower().startswith(want + ":"):
            return v
    return None


def strip_noise(text):
    text = TODO_RE.sub("", text or "")
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"(?m)^_[^\n]*_\s*$", "", text)  # italic auto-generated lines
    return text.strip()


def substantive(text):
    t = strip_noise(text)
    t = re.sub(r"(?i)^[-*\s]*none\.?$", "", t, flags=re.M).strip()
    return len(t) >= 10


def is_none_value(text):
    t = strip_noise(text)
    return bool(re.fullmatch(r"(?is)[-*\s]*(none|n/a|nothing)[.!]?\s*", t or ""))


def parse_created(value, name_match):
    if value:
        try:
            d = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            return d if d.tzinfo else d.astimezone()
        except ValueError:
            pass
    if name_match:
        try:
            return dt.datetime.strptime(name_match.group(1) + name_match.group(2), "%Y-%m-%d%H%M%S").astimezone()
        except ValueError:
            pass
    return None


def doc_title(body, path):
    m = re.search(r"^#\s+(?:Handoff|Checkpoint)?:?\s*(.+)$", body, re.M)
    return (m.group(1).strip() if m else path.stem)[:70]


def load_candidates(root, kind=None):
    items = []
    for mode, d in store_dirs(root).items():
        if not d.is_dir():
            continue
        for p in sorted(d.glob("*.md")):
            m = NAME_RE.match(p.name)
            if not m:
                continue
            try:
                text = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            fm, body = parse_doc(text)
            k = fm.get("kind", "handoff")
            if kind and k != kind:
                continue
            secs = sections(body)
            items.append({
                "path": p, "mode": mode, "fm": fm, "kind": k,
                "created": parse_created(fm.get("created"), m),
                "branch": fm.get("branch", ""),
                "todo": len(TODO_RE.findall(text)),
                "populated": sum(1 for v in secs.values() if substantive(v)),
                "size": len(text), "title": doc_title(body, p),
            })
    return items


def eligible(c):
    """Implicit discovery skips unreadable, placeholder-only and unfilled scaffolds."""
    return c["todo"] == 0 and c["populated"] >= 2 and c["size"] >= 200


def rank(cands, branch):
    epoch = dt.datetime.min.replace(tzinfo=dt.timezone.utc)
    cands = sorted(cands, key=lambda c: str(c["path"]))
    return sorted(cands, key=lambda c: (bool(branch) and c["branch"] == branch, c["created"] or epoch,
                                        c["populated"], c["size"]), reverse=True)


def current_branch(root):
    gi = git_info(root)
    return gi["branch"] if gi else ""


def slugify(text, limit=40):
    s = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return (s or "handoff")[:limit].rstrip("-")


def age_text(created):
    if not created:
        return "unknown age"
    secs = (now_local() - created).total_seconds()
    if secs < 3600:
        return "%d min ago" % max(0, secs // 60)
    if secs < 86400:
        return "%.1f h ago" % (secs / 3600)
    return "%.1f days ago" % (secs / 86400)


def referenced_paths(text):
    refs = set()
    pats = [r"`([A-Za-z0-9_./-]+\.[A-Za-z0-9]+)(?::\d+(?:-\d+)?)?`",
            r"\|\s*`?([A-Za-z0-9_./-]+/[A-Za-z0-9_.-]+\.[A-Za-z0-9]+)`?\s*\|",
            r"(?:^|\s)([A-Za-z0-9_./-]+/[A-Za-z0-9_.-]+\.[A-Za-z0-9]+):\d+"]
    for pat in pats:
        for m in re.findall(pat, text, re.M):
            p = m.strip()
            if p.startswith(("http", "~", "/")) or "/" not in p or ".." in p:
                continue
            refs.add(p.lstrip("./") if p.startswith("./") else p)
    return sorted(refs)


# ---------------------------------------------------------------- templates

def render(kind, slug, goal, focus, to, cont, gi, created):
    branch = gi["branch"] if gi else ""
    head = gi["head"] if gi else ""
    fm = ["---", "kind: %s" % kind, "created: %s" % created.isoformat(timespec="seconds"),
          "branch: %s" % (branch or "none"), "head: %s" % (head or "none"),
          "continues_from: %s" % (cont or "none"), "audience: %s" % json.dumps(to or "next session", ensure_ascii=False),
          "goal: %s" % json.dumps(goal or "", ensure_ascii=False), "focus: %s" % json.dumps(focus or "", ensure_ascii=False), "---", ""]
    if gi:
        dirty = gi["dirty"]
        shown = ", ".join("`%s`" % d for d in dirty[:8]) + (" and %d more" % (len(dirty) - 8) if len(dirty) > 8 else "")
        git_line = "_Git at creation: branch `%s`, head `%s` (%s), %d uncommitted%s._" % (
            branch, head, gi["subject"][:60], len(dirty), (": " + shown) if dirty else "")
    else:
        git_line = "_Not a git repository._"
    goal_text = goal or "[TODO: the end state the next session must reach, 1-3 sentences, and when to stop]"
    if kind == "checkpoint":
        body = [
            "# Checkpoint: [TODO: one-line title]", "",
            "## Completed", "- [TODO: what was finished, each with its artifact (commit, path, test run)]", "",
            "## State", git_line, "- Tests: [TODO: pass or fail, with the command that shows it]", "",
            "## Open questions", "- [TODO: question, or None]", "",
            "## Next steps", "1. [TODO: highest-priority action with path or command]", "",
            "## Active rules", "- [TODO: 3-5 rules agreed in this conversation that live in no file, or None]", "",
            "## Context for next session", "[TODO: what a fresh context needs; give paths, not content]", "",
        ]
    else:
        body = [
            "# Handoff: [TODO: one-line title]", "",
            "## Goal", goal_text, "",
            "## State", git_line,
            "- Done: [TODO: item - artifact (commit, PR, path) - evidence (test run, command output)]",
            "- In flight: [TODO: item - where it lives now]",
            "- Blocked: [TODO: item - what or who unblocks it, or None]",
            "- Not verified: [TODO: claims without evidence, or None]", "",
            "## Tried and failed", "- [TODO: approach - failed because: exact error or reason, or None]", "",
            "## Current best theory", "[TODO: the path you believe is right and the evidence for it, or None]", "",
            "## Open decisions",
            "- [TODO: Q: one-sentence question | options: a, b | lean: a, because ... | forcing constraint: ..., or None]", "",
            "## Constraints", "- [TODO: what the user required or ruled out, or None]", "",
            "## Next steps", "1. [TODO: first concrete action with file path or command]", "",
            "## Skills to use", "- [TODO: skill-name - why the next session needs it (3-5 entries)]", "",
            "## Artifacts", "- [TODO: branch, PR, issue, file path or URL; one per line, no content]", "",
        ]
        for pattern, label, prompts in FOCUS:
            if focus and re.search(r"\b(?:%s)\b" % pattern, focus, re.I):
                body += ["## Focus: %s" % label] + ["- [TODO: %s]" % p for p in prompts] + [""]
                break
    if cont:
        body += ["_Continues from `%s`; read its Goal and Tried and failed sections first._" % cont, ""]
    return "\n".join(fm + body)


# ---------------------------------------------------------------- checks

def check_text(text, root=None, use_git=True):
    fm, body = parse_doc(text)
    kind = fm.get("kind", "handoff") if fm.get("kind") in KINDS else "handoff"
    secs = sections(body)
    findings = []

    def add(sev, code, msg):
        findings.append({"severity": sev, "code": code, "message": msg})

    todos = TODO_RE.findall(text)
    if todos:
        add("high", "TODO_LEFT", "%d [TODO: ...] placeholder(s) left, first: %s" % (len(todos), todos[0][:60]))
    for name in REQUIRED[kind]:
        val = find_section(secs, name)
        if val is None:
            add("high", "MISSING_SECTION", "required section '## %s' is missing" % name)
        elif not substantive(val) and not is_none_value(val):
            add("high", "EMPTY_SECTION", "required section '## %s' is empty or placeholder" % name)
    missing_rec = [n for n in RECOMMENDED[kind] if find_section(secs, n) is None]

    state = find_section(secs, "Completed" if kind == "checkpoint" else "State") or ""
    label = "done" if kind == "checkpoint" else ""
    for line in state.splitlines():
        m = re.match(r"^\s*[-*]\s+(?:\*\*)?(done|in flight|blocked|not verified)(?:\*\*)?:\s*(.*)$", line, re.I)
        if m:
            label, content = m.group(1).lower(), m.group(2)
        elif re.match(r"^\s*[-*]\s+", line):
            content = re.sub(r"^\s*[-*]\s+", "", line)
        else:
            continue
        if label == "done" and substantive(content) and not is_none_value(content) and not ARTIFACT_HINT.search(content):
            add("high" if kind == "handoff" else "medium", "DONE_WITHOUT_ARTIFACT",
                "done item names no artifact or evidence: %s" % content.strip()[:70])

    if kind == "handoff":
        dec = find_section(secs, "Open decisions")
        if dec is not None and not substantive(dec) and not is_none_value(dec) and use_git and root:
            gi = git_info(root)
            recent = len([ln for ln in (run(["git", "log", "--since=1.day.ago", "--oneline"], root) or "").splitlines() if ln])
            if gi and (gi["dirty"] or recent > 1):
                add("medium", "DECISIONS_EMPTY", "repo has uncommitted or recent work but Open decisions is empty; write decisions or '- None.'")
        skills = find_section(secs, "Skills to use")
        if skills is not None:
            bullets = [b for b in re.findall(r"(?m)^\s*[-*]\s+(.+)$", skills) if substantive(b)]
            if len(bullets) > 5:
                add("medium", "TOO_MANY_SKILLS", "%d skills listed; pick at most 5" % len(bullets))
            elif 0 < len(bullets) < 3:
                add("low", "FEW_SKILLS", "only %d skill(s); 3-5 is the target (a review or verifier skill is often missing)" % len(bullets))
            if any(not re.search(r"\s[-\u2013\u2014:]\s+\S", b) for b in bullets):
                add("low", "SKILL_WITHOUT_WHY", "each skill line needs '- name - why'")
        arts = find_section(secs, "Artifacts") or ""
        for b in re.findall(r"(?m)^\s*[-*]\s+(.+)$", arts):
            if len(b) > 200:
                add("medium", "ARTIFACT_INLINE_CONTENT", "artifact line is %d chars; give a path or URL, not content" % len(b))
                break

    for i, line in enumerate(text.splitlines(), 1):
        if ALLOW_MARKER in line:
            continue
        for name, rx, sev in SECRET_RES:
            if rx.search(line):
                add(sev, "SECRET_" + name.upper(), "line %d may contain %s; redact it or mark a true false positive with %s"
                    % (i, name.replace("_", " "), ALLOW_MARKER))

    dup = 0
    in_code, block_start, block_len = False, 0, 0
    for i, line in enumerate(body.splitlines(), 1):
        low = line.strip().lower()
        if low.startswith("```"):
            if in_code and block_len > 20:
                dup += 1
                add("low", "DUP_LONG_CODE", "code block at line %d has %d lines; link file:lines at a commit instead" % (block_start, block_len))
            in_code, block_start, block_len = (not in_code), i, 0
            continue
        if in_code:
            block_len += 1
            continue
        hit = None
        if any(h in low for h in DUP_PRD) and ("#" in low or ":" in low):
            hit = "PRD or plan content"
        elif any(h in low for h in DUP_ADR):
            hit = "ADR content"
        elif any(h in low for h in DUP_ISSUE):
            hit = "issue content"
        elif DUP_COMMIT.match(low):
            hit = "commit message"
        if hit:
            dup += 1
            add("low", "DUP_ARTIFACT", "line %d looks like pasted %s; reference it by path, ID or hash" % (i, hit))
    if dup > 3:
        add("high", "DUPLICATION", "%d duplicated-artifact signals; replace pasted content with references" % dup)

    nlines = len(body.splitlines())
    if nlines > MAX_LINES[kind]:
        add("medium", "TOO_LONG", "%d body lines; target is %s" % (nlines, "50-100" if kind == "handoff" else "at most 50"))

    if root:
        for ref in referenced_paths(body):
            if not (root / ref).exists():
                add("low", "MISSING_FILE", "referenced path not found from repo root: %s" % ref)

    high = sum(1 for f in findings if f["severity"] == "high")
    med = sum(1 for f in findings if f["severity"] == "medium")
    low = sum(1 for f in findings if f["severity"] == "low")
    score = max(0, 100 - 25 * high - 10 * med - min(15, 3 * low) - 2 * len(missing_rec))
    passed = high == 0 and score >= 70
    return {"kind": kind, "score": score, "passed": passed, "findings": findings,
            "missing_recommended": missing_rec, "lines": nlines}


def staleness(path, root):
    text = path.read_text(encoding="utf-8", errors="replace")
    fm, body = parse_doc(text)
    created = parse_created(fm.get("created"), NAME_RE.match(path.name))
    res = {"file": str(path), "created": created.isoformat() if created else None, "issues": [], "mismatch": []}
    days = (now_local() - created).total_seconds() / 86400 if created else 0.0
    res["age_days"] = round(days, 2)
    gi = git_info(root)
    score = 0
    if days > 30:
        score += 3
    elif days > 7:
        score += 2
    elif days > 1:
        score += 1
    if days > 7:
        res["issues"].append("handoff is %d days old (threshold 7)" % int(days))
    if not gi:
        res.update(level="UNKNOWN", score=None, recommendation="not a git repository; verify state by hand")
        return res
    hb, hh = fm.get("branch", ""), fm.get("head", "")
    hb = "" if hb in ("", "none") else hb
    hh = "" if hh in ("", "none") else hh
    res.update(handoff_branch=hb, current_branch=gi["branch"], head=hh, current_head=gi["head"])
    if hb and hb != gi["branch"]:
        score += 2
        res["mismatch"].append("handoff branch %s, current branch %s" % (hb, gi["branch"]))
    known = bool(hh) and run(["git", "cat-file", "-e", hh + "^{commit}"], root) is not None
    if known:
        commits = int((run(["git", "rev-list", "--count", "%s..HEAD" % hh], root) or "0").strip() or 0)
        changed = set((run(["git", "diff", "--name-only", hh, "HEAD"], root) or "").split())
        if run(["git", "merge-base", "--is-ancestor", hh, "HEAD"], root) is None:
            res["mismatch"].append("recorded head %s is not an ancestor of HEAD (history rewritten or another line of work)" % hh)
    else:
        since = created.isoformat() if created else "1970-01-01"
        commits = len([ln for ln in (run(["git", "rev-list", "--since=" + since, "HEAD"], root) or "").splitlines() if ln])
        changed = set((run(["git", "log", "--since=" + since, "--name-only", "--pretty=format:"], root) or "").split())
        if hh:
            res["mismatch"].append("recorded head %s is not in this repository" % hh)
    changed |= set(gi["dirty"])
    missing = [r for r in referenced_paths(body) if not (root / r).exists()]
    if commits > 50:
        score += 3
    elif commits > 20:
        score += 2
    elif commits > 5:
        score += 1
    if missing:
        score += 2 if len(missing) > 5 else 1
    if len(changed) > 20:
        score += 2
    elif len(changed) > 5:
        score += 1
    if commits:
        res["issues"].append("%d commit(s) since the handoff" % commits)
    if changed:
        res["issues"].append("%d file(s) changed or uncommitted since the handoff" % len(changed))
    if missing:
        res["issues"].append("referenced but missing: " + ", ".join(missing[:5]))
    level = "FRESH" if score == 0 else "SLIGHTLY_STALE" if score <= 2 else "STALE" if score <= 4 else "VERY_STALE"
    rec = {"FRESH": "safe to resume", "SLIGHTLY_STALE": "review the listed changes, then resume",
           "STALE": "verify every assumption and next step against the live state before acting",
           "VERY_STALE": "re-explore the code; consider writing a fresh handoff"}[level]
    res.update(level=level, score=score, commits_since=commits, changed_files=len(changed),
               missing_files=missing, recommendation=rec)
    return res


# ---------------------------------------------------------------- commands

def cmd_where(a):
    root = project_root()
    mode, d = write_target(root, a.store)
    print("mode: %s\ndir: %s\nexists: %s" % (mode, d, d.is_dir()))
    if mode == "project" and run(["git", "rev-parse", "--is-inside-work-tree"], root):
        if not d.is_dir():
            print("git-ignored: not created yet ('new' creates it with a .gitignore that ignores the whole directory)")
        else:
            ignored = run(["git", "check-ignore", "-q", str(d / "probe.md")], root) is not None
            print("git-ignored: %s%s" % (ignored, "" if ignored else
                                         "  (add '.handoff/' to .gitignore, or recreate the directory with 'new')"))
    for m, p in store_dirs(root).items():
        if m != mode and p.is_dir():
            print("also present (%s): %s" % (m, p))
    return 0


def resolve_file(root, ref):
    p = Path(ref).expanduser()
    if p.is_file():
        return p
    for d in store_dirs(root).values():
        if (d / ref).is_file():
            return d / ref
    return None


def cmd_new(a):
    if a.kind not in KINDS:
        print("kind must be one of: %s" % ", ".join(KINDS), file=sys.stderr)
        return 2
    root = project_root()
    mode, d = write_target(root, a.store)
    cont = None
    if a.continues_from:
        if a.continues_from == "latest":
            best = rank([c for c in load_candidates(root) if eligible(c)], current_branch(root))
            cont = best[0]["path"].name if best else None
            if not cont:
                print("note: no earlier handoff to continue from; writing a fresh one", file=sys.stderr)
        else:
            f = resolve_file(root, a.continues_from)
            if not f:
                print("continues-from file not found: %s" % a.continues_from, file=sys.stderr)
                return 2
            cont = f.name
    try:
        ensure_dir(mode, d)
    except OSError as e:
        print("cannot create %s: %s" % (d, e), file=sys.stderr)
        return 2
    created = now_local()
    path = d / ("%s-%s.md" % (created.strftime("%Y-%m-%d-%H%M%S"), slugify(a.slug)))
    if path.exists():
        print("already exists: %s" % path, file=sys.stderr)
        return 2
    path.write_text(render(a.kind, a.slug, a.goal, a.focus, a.to, cont, git_info(root), created), encoding="utf-8")
    print(path)
    print("next: replace every [TODO: ...] in the file, then run: handoff.py check %s" % path)
    return 0


def cmd_refresh(a):
    root = project_root()
    br = current_branch(root)
    cands = [c for c in load_candidates(root, a.kind) if not br or c["branch"] in (br, "", "none")]
    cands = rank(cands, br)
    limit = now_local() - dt.timedelta(hours=a.max_age_hours)
    if cands and cands[0]["created"] and cands[0]["created"] >= limit:
        print(cands[0]["path"])
        return 0
    print("no %s younger than %sh on this branch; write a new one with: new SLUG --continues-from latest"
          % (a.kind, a.max_age_hours), file=sys.stderr)
    return 1


def cmd_list(a):
    root = project_root()
    br = current_branch(root)
    cands = load_candidates(root)
    if not a.any_branch and br:
        cands = [c for c in cands if c["branch"] in (br, "", "none")]
    cands = rank(cands, br)
    if a.json:
        print(json.dumps([{"path": str(c["path"]), "kind": c["kind"], "branch": c["branch"],
                           "created": c["created"].isoformat() if c["created"] else None,
                           "status": "complete" if c["todo"] == 0 else "%d TODO" % c["todo"],
                           "eligible": eligible(c), "title": c["title"]} for c in cands], indent=2))
        return 0 if cands else 1
    if not cands:
        print("no handoffs for %s (dirs: %s)" % (root, ", ".join(str(p) for p in store_dirs(root).values())))
        return 1
    for c in cands:
        print("%-16s  %-10s  %-14s  %-10s  %s\n    %s" % (
            c["created"].strftime("%Y-%m-%d %H:%M") if c["created"] else "?", c["kind"], (c["branch"] or "-")[:14],
            "complete" if c["todo"] == 0 else "%d TODO" % c["todo"], c["title"], c["path"]))
    return 0


def cmd_latest(a):
    root = project_root()
    br = current_branch(root)
    cands = [c for c in load_candidates(root, a.kind) if eligible(c)]
    same = [c for c in cands if not br or c["branch"] in (br, "", "none")]
    pool = cands if a.any_branch else same
    if pool:
        print(rank(pool, br)[0]["path"])
        return 0
    others = rank([c for c in cands if c not in same], br)
    msg = "no completed handoff on branch %s" % (br or "?")
    if others:
        msg += "; other branches: " + ", ".join("%s (%s)" % (c["path"].name, c["branch"]) for c in others[:3])
        msg += "; use --any-branch to pick one"
    print(msg, file=sys.stderr)
    return 1


def cmd_check(a):
    p = Path(a.file)
    try:
        text = p.read_text(encoding="utf-8")
    except OSError as e:
        print("cannot read %s: %s" % (p, e), file=sys.stderr)
        return 2
    res = check_text(text, project_root(), use_git=not a.no_git)
    res["file"] = str(p)
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        print("%s  kind=%s  score=%d/100  lines=%d  verdict=%s" % (p, res["kind"], res["score"], res["lines"],
                                                                  "PASS" if res["passed"] else "FAIL"))
        for f in res["findings"]:
            print("  [%s] %s: %s" % (f["severity"], f["code"], f["message"]))
        if res["missing_recommended"]:
            print("  [info] recommended sections missing: " + ", ".join(res["missing_recommended"]))
    return 0 if res["passed"] or a.mode == "warn" else 1


def cmd_stale(a):
    p = Path(a.file)
    if not p.is_file():
        print("not found: %s" % p, file=sys.stderr)
        return 2
    res = staleness(p, project_root())
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        print("%s\nlevel: %s  (age %.1f days)\nrecommendation: %s" % (p, res["level"], res["age_days"], res["recommendation"]))
        for m in res["mismatch"]:
            print("  MISMATCH: " + m)
        for i in res["issues"]:
            print("  - " + i)
    return {"FRESH": 0, "SLIGHTLY_STALE": 0, "STALE": 1}.get(res["level"], 3)


def cmd_clean(a):
    root = project_root()
    limit = now_local() - dt.timedelta(days=a.days)
    cands = load_candidates(root)
    keep = set()
    for br in {c["branch"] for c in cands}:
        best = rank([c for c in cands if c["branch"] == br and eligible(c)], br)
        if best:
            keep.add(best[0]["path"])
    moves = []
    for c in cands:
        if c["path"] in keep or not c["created"]:
            continue
        unfilled_old = c["todo"] > 0 and c["created"] < now_local() - dt.timedelta(days=1)
        if c["created"] < limit or unfilled_old:
            moves.append(c)
    for c in moves:
        target = c["path"].parent / ".archive" / c["path"].name
        print("%s %s -> %s" % ("archive" if a.apply else "would archive", c["path"], target))
        if a.apply:
            target.parent.mkdir(exist_ok=True)
            c["path"].rename(target)
    if not moves:
        print("nothing older than %d days (newest completed file per branch is always kept)" % a.days)
    elif not a.apply:
        print("dry run; add --apply to move them (nothing is deleted)")
    return 0


# ---------------------------------------------------------------- selftest

def cmd_selftest(_a):
    ok, fails = 0, []

    def expect(name, cond):
        nonlocal ok
        if cond:
            ok += 1
        else:
            fails.append(name)

    created = now_local()
    gi = {"branch": "main", "head": "abc1234", "subject": "init", "log": [], "dirty": []}
    scaffold = render("handoff", "demo", "", "debug the login timeout", "", None, gi, created)
    r = check_text(scaffold, None, use_git=False)
    expect("scaffold fails", not r["passed"] and any(f["code"] == "TODO_LEFT" for f in r["findings"]))
    expect("focus section added", "## Focus: Debug" in scaffold)

    good = "\n".join([
        "---", "kind: handoff", "created: %s" % created.isoformat(timespec="seconds"), "branch: main", "head: abc1234", "---",
        "# Handoff: Acme login timeout", "", "## Goal",
        "Make the Acme login form submit within 2 s on the staging build; stop when the e2e test passes.", "",
        "## State", "- Done: retry wrapper added - commit `abc1234` - `npm test -- login` passes",
        "- In flight: timeout config in `src/auth/config.ts`", "- Blocked: None", "",
        "## Tried and failed", "- Raising the client timeout - failed because the server closes the socket at 1.5 s", "",
        "## Open decisions", "- None.", "", "## Next steps", "1. Read `src/auth/session.ts` and trace the socket close.", "",
        "## Skills to use", "- debug-root-cause - the socket close is still unexplained",
        "- change-review - review before merge", "- web-search - check the proxy timeout defaults", "",
        "## Artifacts", "- Branch: `fix/login-timeout`", "- Issue: #42", ""])
    r = check_text(good, None, use_git=False)
    expect("good handoff passes", r["passed"])

    bad = good.replace("commit `abc1234` - `npm test -- login` passes", "it works now")
    r = check_text(bad, None, use_git=False)
    expect("done item without artifact fails", any(f["code"] == "DONE_WITHOUT_ARTIFACT" for f in r["findings"]) and not r["passed"])

    leaked = good + "\nDeploy key: " + "AKIA" + "ABCDEFGHIJKLMNOP" + "\n"
    expect("aws key detected", not check_text(leaked, None, use_git=False)["passed"])
    allowed = good + "\nExample: " + "AKIA" + "ABCDEFGHIJKLMNOP" + " " + ALLOW_MARKER + "\n"
    expect("allow marker honoured", check_text(allowed, None, use_git=False)["passed"])
    pasted = good + "\n".join(["", "## Notes", "Problem statement: slow", "Steps to reproduce: login",
                               "Expected behavior: fast", "Actual behavior: slow", "feat: add retry"])
    expect("pasted artifacts flagged", any(f["code"] == "DUPLICATION" for f in check_text(pasted, None, use_git=False)["findings"]))

    cp = render("checkpoint", "cp", "", "", "", None, gi, created)
    expect("checkpoint scaffold fails", not check_text(cp, None, use_git=False)["passed"])

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        old_home = os.environ.get("HANDOFF_HOME")
        os.environ["HANDOFF_HOME"] = str(root / "state")
        try:
            d = store_dirs(root)["project"]
            ensure_dir("project", d)
            expect("self-ignoring dir", (d / ".gitignore").read_text().strip().endswith("*"))
            (d / "2026-01-01-100000-old.md").write_text(good.replace(created.isoformat(timespec="seconds"),
                                                                     "2026-01-01T10:00:00+00:00"), encoding="utf-8")
            (d / "2026-01-02-100000-new.md").write_text(scaffold, encoding="utf-8")
            pick = rank([c for c in load_candidates(root) if eligible(c)], "main")
            expect("ranking skips unfilled scaffold", bool(pick) and pick[0]["path"].name == "2026-01-01-100000-old.md")
        finally:
            if old_home is None:
                os.environ.pop("HANDOFF_HOME", None)
            else:
                os.environ["HANDOFF_HOME"] = old_home

    print("selftest: %d passed, %d failed%s" % (ok, len(fails), (": " + ", ".join(fails)) if fails else ""))
    return 0 if not fails else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="Session handoff and checkpoint tool.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("where")
    s.add_argument("--store", choices=["project", "user"])
    s = sub.add_parser("new")
    s.add_argument("slug")
    s.add_argument("--kind", default="handoff")
    s.add_argument("--goal", default="")
    s.add_argument("--focus", default="")
    s.add_argument("--to", default="")
    s.add_argument("--continues-from", dest="continues_from")
    s.add_argument("--store", choices=["project", "user"])
    s = sub.add_parser("refresh")
    s.add_argument("--kind", default="handoff", choices=list(KINDS))
    s.add_argument("--max-age-hours", type=float, default=12)
    s = sub.add_parser("list")
    s.add_argument("--any-branch", action="store_true")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("latest")
    s.add_argument("--kind", choices=list(KINDS))
    s.add_argument("--any-branch", action="store_true")
    s = sub.add_parser("check")
    s.add_argument("file")
    s.add_argument("--mode", choices=["strict", "warn"], default="strict")
    s.add_argument("--json", action="store_true")
    s.add_argument("--no-git", action="store_true")
    s = sub.add_parser("stale")
    s.add_argument("file")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("clean")
    s.add_argument("--days", type=int, default=30)
    s.add_argument("--apply", action="store_true")
    sub.add_parser("selftest")
    a = ap.parse_args(argv)
    return {"where": cmd_where, "new": cmd_new, "refresh": cmd_refresh, "list": cmd_list, "latest": cmd_latest,
            "check": cmd_check, "stale": cmd_stale, "clean": cmd_clean, "selftest": cmd_selftest}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
