#!/usr/bin/env python3
"""debug-leftover-guard: Stop hook that reports debug leftovers in uncommitted changes.

When the main agent finishes a turn, the hook reads only lines ADDED since HEAD (`git diff HEAD`,
staged and unstaged together) plus untracked, non-ignored files, and looks for:
  - tagged debug logs: the [DEBUG-<id>] prefix contract shared with the debug-root-cause skill,
    where <id> is 2-16 letters or digits (usually 4 hex chars). Regex: \\[DEBUG-[0-9A-Za-z]{2,16}\\]
  - Python: the `breakpoint` builtin call, pdb / ipdb / pudb / remote-pdb `set_trace` calls,
    pdb `post_mortem` / `pm` calls, `debugpy.listen`, `debugpy.wait_for_client`, `debugpy.breakpoint`
    (a forgotten breakpoint hangs a non-TTY or CI process)
  - JavaScript / TypeScript: a `debugger` statement
  - scripts (package.json, shell, Makefile, Dockerfile, CI yaml): a --inspect-brk flag or a
    `-m debugpy` / `-m pdb` / --wait-for-client launcher left behind; tagged logs count here too
  - Rust `dbg!`, Ruby `binding.pry` / `binding.irb` / `binding.break` / `byebug`, Go
    `runtime.Breakpoint`, PHP `xdebug_break` / `dd`, Elixir `IEx.pry`, C and C++ `__debugbreak`,
    `__builtin_debugtrap`, `raise(SIGTRAP)`
Pre-existing code is never reported for tracked files: only added diff lines count. Untracked files
count as fully added. Commented-out calls, docs (.md, .rst, .txt) and vendored or minified files are
skipped. A line that carries the comment `debug-leftover: ok` is treated as intentional.

Findings go back as hookSpecificOutput.additionalContext (file:line and kind, at most 10). Claude Code
then continues the turn once so the agent can clean up; no hook error banner is shown. The same set
of findings is reported once per session (state in the temp dir), so an intentional leftover does
not force a continuation on every turn.

Modes
  (no arguments)          hook mode, reads the Stop hook JSON from stdin. Always exits 0.
                          Silent when: stop_hook_active is true, plan mode, not a git work tree,
                          git missing, time budget exceeded, bad input, any internal error (fail-open).
  scan [DIR] [--json] [--no-untracked]
                          manual or pre-commit check of DIR (default: current directory).
                          Exit 0 clean, 1 findings, 2 not a git work tree or git error.
  --self-test             builds throwaway git repos in a temp dir and checks allowed and
                          reported cases. Exit 0 when all pass.

Environment
  MASTER_DEBUG_GUARD_OFF=1          disable the hook (also true, yes, on)
  MASTER_DEBUG_GUARD_UNTRACKED=0    skip untracked files (diff lines only)
  MASTER_DEBUG_GUARD_IGNORE=a,b     extra fnmatch globs (repo-relative paths) to skip

Policy entry point: evaluate(payload) returns the hook output dict or None, so a dispatcher can load
this file with importlib and call it instead of running a separate process.

Stdlib only. No network. Time budget about 400 ms in hook mode. Writes only its small dedupe state
file under the system temp dir.
"""
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time

BUDGET_S = 0.4
SCAN_BUDGET_S = 30.0
MIN_GIT_TIMEOUT_S = 0.05
MAX_REPORT = 10
MAX_DIFF_BYTES = 8 * 1024 * 1024
MAX_UNTRACKED = 200
MAX_FILE_BYTES = 512 * 1024
MAX_LINE_CHARS = 1000
MAX_STATE = 500
OK_MARKER = "debug-leftover: ok"
STATE_DIRNAME = "master-debug-guard"

# Tag contract shared with debug-root-cause: every temporary debug log carries a unique prefix,
# so cleanup is one search. Keep this regex identical in both places.
TAG_RE = re.compile(r"\[DEBUG-[0-9A-Za-z]{2,16}\]")

PY = {".py", ".pyw"}
JS = {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts", ".vue", ".svelte", ".astro",
      ".html", ".htm"}
RB = {".rb", ".rake", ".erb"}
RS = {".rs"}
GO = {".go"}
PHP = {".php"}
EX = {".ex", ".exs"}
CC = {".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".hh", ".hxx", ".m", ".mm"}
SCRIPT_EXT = {".sh", ".bash", ".zsh", ".yml", ".yaml", ".mk"}
SCRIPT_NAMES = {"package.json", "makefile", "gnumakefile", "dockerfile", "containerfile", "procfile",
                "justfile"}
OTHER_CODE = {".java", ".kt", ".kts", ".scala", ".swift", ".cs", ".fs", ".lua", ".r", ".dart", ".pl",
              ".pm", ".hs", ".clj", ".cljs", ".erl", ".zig", ".jl", ".groovy", ".ps1", ".sql"}
CODE = PY | JS | RB | RS | GO | PHP | EX | CC | OTHER_CODE

HASH_COMMENT = PY | RB | EX | SCRIPT_EXT | {".r", ".pl", ".pm", ".ps1"}
DASH_COMMENT = {".lua", ".sql", ".hs"}
HTML_EXT = {".html", ".htm", ".vue", ".svelte", ".astro"}

EXCLUDED_DIRS = {"node_modules", "vendor", "third_party", "third-party", ".venv", "venv",
                 "site-packages", "dist", "__pycache__", ".git", ".vscode", ".idea"}
EXCLUDED_SUFFIXES = (".min.js", ".min.mjs", ".bundle.js", ".map")
EXCLUDED_NAMES = {"launch.json"}

# (kind, regex, family, skip comment lines)
RULES = [
    ("debug tag", TAG_RE, "code", False),
    ("breakpoint()", re.compile(r"(?:^\s*|[;:]\s*)breakpoint\s*\([^()]*\)"), "py", True),
    ("set_trace()", re.compile(
        r"(?:^\s*|[;:]\s*)(?:[A-Za-z_][\w.]*\.)?set_trace\s*\(|^\s*[\w.]+\(.*\)\.set_trace\s*\("),
     "py", True),
    ("pdb post-mortem", re.compile(r"\b(?:i?pdb|pudb)\.(?:post_mortem|pm)\s*\("), "py", True),
    ("debugpy", re.compile(r"\bdebugpy\.(?:listen|wait_for_client|breakpoint)\s*\("), "py", True),
    ("debugger launcher", re.compile(r"-m\s+(?:debugpy|i?pdb)\b|--wait-for-client\b"), "script", True),
    ("debugger statement", re.compile(r"(?:^|[;{})]|\belse\b)\s*debugger\s*(?:;|//|$)"), "js", True),
    ("--inspect-brk", re.compile(r"--inspect-brk\b"), "script", True),
    ("dbg!", re.compile(r"(?<![\w!])dbg!\s*[(\[]"), "rs", True),
    ("pry/byebug", re.compile(
        r"(?<![\w.])(?:binding\.(?:pry|irb|break|b|remote_pry)\b|byebug\b)|^\s*debugger\s*$"), "rb", True),
    ("runtime.Breakpoint()", re.compile(r"\bruntime\.Breakpoint\s*\(\s*\)"), "go", True),
    ("xdebug_break/dd", re.compile(r"\bxdebug_break\s*\(|(?<![\w$>:\\])(?<!function )dd\s*\("),
     "php", True),
    ("IEx.pry", re.compile(r"\bIEx\.pry\b"), "ex", True),
    ("debug trap", re.compile(
        r"\b__debugbreak\s*\(|\b__builtin_debugtrap\s*\(|\braise\s*\(\s*SIGTRAP\s*\)"), "c", True),
]

CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")


class Finding:
    __slots__ = ("path", "line", "kind", "text")

    def __init__(self, path, line, kind, text):
        self.path, self.line, self.kind, self.text = path, line, kind, text


# ---------------------------------------------------------------- classification

def _ignore_globs():
    raw = os.environ.get("MASTER_DEBUG_GUARD_IGNORE", "")
    return [g.strip() for g in raw.split(",") if g.strip()]


def classify(path, globs=()):
    """Return the rule families that apply to a repo-relative path (empty set = skip)."""
    norm = path.replace("\\", "/")
    parts = norm.split("/")
    base = parts[-1].lower()
    if any(p in EXCLUDED_DIRS for p in parts[:-1]) or base in EXCLUDED_NAMES:
        return frozenset()
    if base.endswith(EXCLUDED_SUFFIXES):
        return frozenset()
    if any(fnmatch.fnmatch(norm, g) for g in globs):
        return frozenset()
    ext = os.path.splitext(base)[1]
    fam = set()
    if ext in PY:
        fam.add("py")
    if ext in JS:
        fam.add("js")
    if ext in RB:
        fam.add("rb")
    if ext in RS:
        fam.add("rs")
    if ext in GO:
        fam.add("go")
    if ext in PHP:
        fam.add("php")
    if ext in EX:
        fam.add("ex")
    if ext in CC:
        fam.add("c")
    if ext in SCRIPT_EXT or base in SCRIPT_NAMES or base.startswith("dockerfile"):
        fam.add("script")
    if ext in CODE or "script" in fam:
        fam.add("code")  # the tag rule: a [DEBUG-...] echo in a script or CI file is a leftover too
    return frozenset(fam)


def is_comment(text, path, families):
    s = text.lstrip()
    if not s:
        return False
    ext = os.path.splitext(path.lower())[1]
    if (ext in HASH_COMMENT or "script" in families) and s.startswith("#"):
        return True
    if ext in DASH_COMMENT and s.startswith("--"):
        return True
    if ext in HTML_EXT and s.startswith("<!--"):
        return True
    if ext not in HASH_COMMENT and ext not in DASH_COMMENT:
        if s.startswith(("//", "/*", "*/")) or s == "*" or s.startswith("* "):
            return True
        if ext in PHP and s.startswith("#"):
            return True
    return False


def match_line(path, families, text):
    """Return the kind of the first rule that matches, or None."""
    if not families or len(text) > MAX_LINE_CHARS or OK_MARKER in text:
        return None
    comment = None
    for kind, rx, family, skip_comments in RULES:
        if family not in families:
            continue
        if skip_comments:
            if comment is None:
                comment = is_comment(text, path, families)
            if comment:
                continue
        if rx.search(text):
            return kind
    return None


# ---------------------------------------------------------------- git helpers

def _git(args, cwd, deadline):
    timeout = max(MIN_GIT_TIMEOUT_S, deadline - time.monotonic())
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
    proc = subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=cwd,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=timeout, env=env)
    return proc.returncode, proc.stdout


def _unquote(p):
    p = p.rstrip("\t")
    if len(p) >= 2 and p[0] == '"' and p[-1] == '"':
        try:
            return p[1:-1].encode("utf-8").decode("unicode_escape").encode("latin-1").decode("utf-8", "replace")
        except (UnicodeError, ValueError):
            return p[1:-1]
    return p


def parse_added_lines(diff_text):
    """Yield (path, new_line_number, text) for each added line of a unified diff."""
    path = None
    in_hunk = False
    new_ln = 0
    for raw in diff_text.splitlines():
        if raw.startswith("diff "):  # "diff --git", and "diff --cc" / "diff --combined" sections
            path, in_hunk = None, False
            continue
        if raw.startswith("@@"):
            m = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", raw)
            if m:
                new_ln = int(m.group(1))
                in_hunk = True
            continue
        if not in_hunk:
            if raw.startswith("+++ "):
                target = _unquote(raw[4:])
                if target == "/dev/null":
                    path = None
                else:
                    path = target[2:] if target.startswith("b/") else target
            continue
        if raw.startswith("+"):
            if path is not None:
                yield path, new_ln, raw[1:]
            new_ln += 1
        elif raw.startswith(" "):
            new_ln += 1
        # "-" (removed) and "\" (no newline marker) do not move the new-file counter


# ---------------------------------------------------------------- collection

def collect(cwd, deadline, include_untracked=True, limit=None):
    """Return (findings, top, truncated). findings is empty when nothing is wrong or not a repo."""
    globs = _ignore_globs()
    rc, out = _git(["rev-parse", "--show-toplevel"], cwd, deadline)
    if rc != 0:
        return None, None, False
    top = out.decode("utf-8", "replace").strip()
    if not top:
        return None, None, False
    rc, _ = _git(["rev-parse", "-q", "--verify", "HEAD"], top, deadline)
    has_head = rc == 0

    findings, seen, truncated = [], set(), False
    class_cache = {}

    def families_of(p):
        fam = class_cache.get(p)
        if fam is None:
            fam = classify(p, globs)
            class_cache[p] = fam
        return fam

    def consider(path, ln, text):
        fam = families_of(path)
        if not fam:
            return
        kind = match_line(path, fam, text)
        if kind:
            key = (path, ln)
            if key not in seen:
                seen.add(key)
                findings.append(Finding(path, ln, kind, text.strip()))

    if has_head:
        rc, out = _git(["diff", "HEAD", "--no-color", "--no-ext-diff", "--no-textconv",
                        "--ignore-submodules", "-U0", "--src-prefix=a/", "--dst-prefix=b/", "--"],
                       top, deadline)
        if rc != 0:
            return None, top, False
        if len(out) > MAX_DIFF_BYTES:
            out, truncated = out[:MAX_DIFF_BYTES], True
        for i, (path, ln, text) in enumerate(parse_added_lines(out.decode("utf-8", "replace"))):
            if i % 500 == 0 and time.monotonic() > deadline:
                return findings, top, True
            consider(path, ln, text)

    if include_untracked or not has_head:
        args = ["ls-files", "-z", "--others", "--exclude-standard"]
        if not has_head:
            args.insert(2, "--cached")
        try:
            rc, out = _git(args, top, deadline)
        except subprocess.TimeoutExpired:
            return findings, top, True
        if rc == 0:
            paths = [p for p in out.decode("utf-8", "replace").split("\0") if p]
            paths = [p for p in dict.fromkeys(paths) if families_of(p)]
            if len(paths) > MAX_UNTRACKED:
                paths, truncated = paths[:MAX_UNTRACKED], True
            for path in paths:
                if time.monotonic() > deadline:
                    return findings, top, True
                full = os.path.join(top, path)
                try:
                    if os.path.getsize(full) > MAX_FILE_BYTES:
                        continue
                    with open(full, "rb") as fh:
                        data = fh.read()
                except OSError:
                    continue
                if b"\0" in data[:8192]:
                    continue
                for ln, text in enumerate(data.decode("utf-8", "replace").splitlines(), 1):
                    consider(path, ln, text)
    if limit is not None and len(findings) > limit:
        findings = findings[:limit]
    return findings, top, truncated


# ---------------------------------------------------------------- reporting and dedupe

def _clean(s, n=200):
    s = CONTROL_RE.sub("?", s)
    return s if len(s) <= n else s[: n - 3] + "..."


def _fingerprint(top, f):
    raw = "\0".join((top or "", f.path, f.kind, f.text))
    return hashlib.sha256(raw.encode("utf-8", "replace")).hexdigest()[:20]


def _state_file(session_id, state_dir):
    base = state_dir or os.path.join(tempfile.gettempdir(), STATE_DIRNAME)
    name = hashlib.sha256(str(session_id).encode("utf-8", "replace")).hexdigest()[:24] + ".json"
    return base, os.path.join(base, name)


def already_reported(session_id, top, findings, state_dir=None):
    """True when every finding was already reported in this session. Records new ones."""
    if not session_id:
        return False
    fps = {_fingerprint(top, f) for f in findings}
    base, path = _state_file(session_id, state_dir)
    seen = set()
    try:
        with open(path, "r", encoding="utf-8") as fh:
            seen = set(json.load(fh))
    except (OSError, ValueError, TypeError):
        seen = set()
    if fps <= seen:
        return True
    try:
        os.makedirs(base, mode=0o700, exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(sorted(seen | fps)[-MAX_STATE:], fh)
        os.replace(tmp, path)
    except OSError:
        pass
    return False


def render(findings, cwd, top, truncated):
    where = "" if os.path.realpath(cwd) == os.path.realpath(top) else " (paths relative to %s)" % _clean(top, 300)
    lines = ["Debug leftovers in uncommitted changes (lines added since HEAD, plus untracked files)%s:" % where]
    for f in findings[:MAX_REPORT]:
        lines.append("- %s:%d  %s" % (_clean(f.path), f.line, f.kind))
    if len(findings) > MAX_REPORT:
        lines.append("- ... and %d more" % (len(findings) - MAX_REPORT))
    if truncated:
        lines.append("(Scan stopped at its size or time limit; the list may be incomplete.)")
    lines.append(
        "Before you finish: remove the debug code you added in this session (search the [DEBUG- "
        "prefix to catch every tagged log), re-run the affected test, and say what you removed. "
        "If a line is intentional, keep it and add the comment `%s` on that line. "
        "If you did not add it, tell the user instead of editing it." % OK_MARKER)
    lines.append("Full list: python3 \"%s\" scan \"%s\"" % (_clean(os.path.abspath(__file__), 400), _clean(top, 300)))
    return "\n".join(lines)


def evaluate(payload, budget=BUDGET_S, state_dir=None):
    """Hook policy. Returns the JSON-serialisable hook output, or None to stay silent."""
    if os.environ.get("MASTER_DEBUG_GUARD_OFF", "").strip().lower() in ("1", "true", "yes", "on"):
        return None
    if not isinstance(payload, dict) or payload.get("stop_hook_active"):
        return None
    if payload.get("permission_mode") == "plan":
        return None
    event = payload.get("hook_event_name") or "Stop"
    if event not in ("Stop", "SubagentStop"):
        return None
    cwd = payload.get("cwd") or os.getcwd()
    if not isinstance(cwd, str) or not os.path.isdir(cwd):
        return None
    deadline = time.monotonic() + budget
    include_untracked = os.environ.get("MASTER_DEBUG_GUARD_UNTRACKED", "1") != "0"
    findings, top, truncated = collect(cwd, deadline, include_untracked)
    if not findings:
        return None
    if already_reported(payload.get("session_id"), top, findings, state_dir):
        return None
    return {"hookSpecificOutput": {"hookEventName": event,
                                   "additionalContext": render(findings, cwd, top, truncated)}}


# ---------------------------------------------------------------- CLI

def cli_scan(argv):
    target, as_json, untracked = ".", False, True
    for a in argv:
        if a == "--json":
            as_json = True
        elif a == "--no-untracked":
            untracked = False
        elif a.startswith("-"):
            print("unknown option: %s" % a, file=sys.stderr)
            return 2
        else:
            target = a
    if not os.path.isdir(target):
        print("not a directory: %s" % target, file=sys.stderr)
        return 2
    try:
        findings, top, truncated = collect(os.path.abspath(target), time.monotonic() + SCAN_BUDGET_S,
                                           untracked)
    except (OSError, subprocess.SubprocessError) as exc:
        print("git error: %s" % exc, file=sys.stderr)
        return 2
    if findings is None:
        print("not a git work tree (or git failed): %s" % target, file=sys.stderr)
        return 2
    if as_json:
        print(json.dumps({"root": top, "truncated": truncated,
                          "findings": [{"path": f.path, "line": f.line, "kind": f.kind} for f in findings]},
                         indent=2))
    else:
        for f in findings:
            print("%s:%d  %s" % (f.path, f.line, f.kind))
        if truncated:
            print("(truncated)")
        print("%d finding(s)" % len(findings), file=sys.stderr)
    return 1 if findings else 0


def self_test():
    import shutil

    if shutil.which("git") is None:
        print("SKIP: git not found")
        return 2
    results = []

    def check(name, cond):
        results.append((name, bool(cond)))
        print(("PASS " if cond else "FAIL ") + name)

    # Fixture text is assembled from pieces so this file never matches its own rules.
    bp = "break" + "point()"
    st = "pdb." + "set_" + "trace()"
    dbg_js = "debug" + "ger;"
    tag = "[DEBUG-" + "a4f2]"
    run_env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")
    for k in ("MASTER_DEBUG_GUARD_OFF", "MASTER_DEBUG_GUARD_UNTRACKED", "MASTER_DEBUG_GUARD_IGNORE"):
        os.environ.pop(k, None)

    def git(repo, *args):
        subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false", *args],
                       cwd=repo, env=run_env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def write(repo, rel, text):
        full = os.path.join(repo, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(text)

    with tempfile.TemporaryDirectory(prefix="dlg-selftest-") as tmp:
        state = os.path.join(tmp, "state")
        repo = os.path.join(tmp, "repo")
        os.makedirs(repo)
        git(repo, "init", "-q")
        write(repo, "app.py", "def f(x):\n    # %s\n    %s\n    return x\n" % (bp, bp))
        write(repo, "README.md", "Use %s to stop.\n" % bp)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "init")

        def payload(**kw):
            p = {"session_id": kw.pop("sid", "s1"), "cwd": repo, "hook_event_name": "Stop",
                 "stop_hook_active": False, "permission_mode": "default"}
            p.update(kw)
            return p

        out = evaluate(payload(), budget=5, state_dir=state)
        check("clean tree, committed leftover not reported", out is None)

        write(repo, "app.py", "def f(x):\n    # %s\n    %s\n    y = x  # %s\n    %s\n    return y\n"
              % (bp, bp, OK_MARKER, st))
        out = evaluate(payload(), budget=5, state_dir=state)
        ctx = (out or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
        check("added set_trace line reported with file:line", "app.py:5  set_trace()" in ctx)
        check("hookEventName is Stop", (out or {}).get("hookSpecificOutput", {}).get("hookEventName") == "Stop")
        check("pre-existing breakpoint not reported", "app.py:3" not in ctx)

        check("same findings not repeated in the session", evaluate(payload(), budget=5, state_dir=state) is None)
        check("stop_hook_active exits", evaluate(payload(sid="s2", stop_hook_active=True),
                                                 budget=5, state_dir=state) is None)
        check("plan mode exits", evaluate(payload(sid="s3", permission_mode="plan"),
                                          budget=5, state_dir=state) is None)

        write(repo, "web/main.ts", "export function g() {\n  console.log('%s', 1);\n  %s\n  // %s\n}\n"
              % (tag, dbg_js, dbg_js))
        write(repo, "web/package.json", '{"scripts": {"dev": "node --inspect-' + 'brk server.js"}}\n')
        write(repo, "notes.md", "%s\n%s\n" % (tag, dbg_js))
        write(repo, "node_modules/x/index.js", "%s\n" % dbg_js)
        out = evaluate(payload(sid="s4"), budget=5, state_dir=state)
        ctx = (out or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
        check("untracked debug tag reported", "web/main.ts:2  debug tag" in ctx)
        check("untracked debugger statement reported", "web/main.ts:3  debugger statement" in ctx)
        check("commented debugger not reported", "web/main.ts:4" not in ctx)
        check("--inspect-brk in package.json reported", "web/package.json:1  --inspect-brk" in ctx)
        check("markdown and node_modules skipped", "notes.md" not in ctx and "node_modules" not in ctx)

        os.environ["MASTER_DEBUG_GUARD_UNTRACKED"] = "0"
        out = evaluate(payload(sid="s5"), budget=5, state_dir=state)
        ctx = (out or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
        check("untracked switch off keeps diff findings only", "app.py:5" in ctx and "main.ts" not in ctx)
        os.environ.pop("MASTER_DEBUG_GUARD_UNTRACKED", None)

        os.environ["MASTER_DEBUG_GUARD_OFF"] = "1"
        check("MASTER_DEBUG_GUARD_OFF disables", evaluate(payload(sid="s6"), budget=5, state_dir=state) is None)
        os.environ.pop("MASTER_DEBUG_GUARD_OFF", None)

        plain = os.path.join(tmp, "plain")
        os.makedirs(plain)
        write(plain, "x.py", bp + "\n")
        check("non-git directory is silent", evaluate(payload(sid="s7", cwd=plain), budget=5, state_dir=state) is None)

        rows = [
            ("x.rs", "    dbg!(v);", "dbg!"),
            ("x.rb", "  binding.pry", "pry/byebug"),
            ("x.go", "\truntime.Breakpoint()", "runtime.Breakpoint()"),
            ("x.php", "dd($user);", "xdebug_break/dd"),
            ("x.ex", "    require IEx; IEx.pry()", "IEx.pry"),
            ("x.c", "  __debugbreak();", "debug trap"),
            ("x.py", "    import debugpy; debugpy." + "listen(5678)", "debugpy"),
            ("x.py", "    from remote_pdb import set_" + "trace; set_" + "trace(host='127.0.0.1')", "set_trace()"),
            ("x.py", "    RemotePdb('127.0.0.1', 4444).set_" + "trace()", "set_trace()"),
            ("x.py", "    if x: " + bp, "breakpoint()"),
            ("x.py", "    break" + "point(header='here')", "breakpoint()"),
            ("x.py", "    import pdb; pdb.post_" + "mortem(tb)", "pdb post-mortem"),
            ("x.py", "def set_" + "trace(self):", None),
            ("x.py", "    s = 'pdb.set_trace'", None),
            ("x.py", "    sys.settrace(tracer)", None),
            ("x.js", "const debuggerOn = true;", None),
            ("x.mjs", "  await c.resume(); // pause from --inspect-" + "brk", None),
            ("Makefile", "\tnode --inspect-" + "brk app.js", "--inspect-brk"),
            ("run.sh", "python3 -m debug" + "py --listen 5678 app.py", "debugger launcher"),
            ("run.sh", "python3 -m p" + "db app.py", "debugger launcher"),
            ("run.sh", "python3 -m pdb_tools app.py", None),
            ("run.sh", "# python3 -m debug" + "py --listen 5678 app.py", None),
            (".github/workflows/ci.yml", "      - run: echo '[DEBUG-" + "a4f2] env'", "debug tag"),
            ("x.php", "$this->dd(1);", None),
        ]
        for rel, line, want in rows:
            got = match_line(rel, classify(rel), line)
            check("rule %s %r -> %s" % (rel, line.strip(), want), got == want)

        script = os.path.abspath(__file__)
        proc = subprocess.run([sys.executable, script], input=b"not json", stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=10)
        check("malformed stdin exits 0 silently", proc.returncode == 0 and not proc.stdout and not proc.stderr)

    failed = [n for n, ok in results if not ok]
    print("%d/%d passed" % (len(results) - len(failed), len(results)))
    return 0 if not failed else 1


def main():
    argv = sys.argv[1:]
    if argv:
        if argv[0] == "scan":
            return cli_scan(argv[1:])
        if argv[0] == "--self-test":
            return self_test()
        print(__doc__, file=sys.stderr)
        return 2
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else None
        out = evaluate(payload)
        if out:
            sys.stdout.write(json.dumps(out))
    except Exception:  # fail-open: never break the session
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
