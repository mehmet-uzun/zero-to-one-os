#!/usr/bin/env python3
"""ast_grep_helper: thin wrapper around ast-grep (`ast-grep` or `sg`) for codemods.

Single file, Python 3 stdlib only. Subcommands:
  validate PATTERN [--lang L]            offline pattern check, never calls sg
  search   PATTERN [PATH...] --lang L    list matches (file:line:col)
  replace  PATTERN REWRITE [PATH...] --lang L [--apply]
                                         dry-run preview by default; --apply mutates
  scan     [-r RULE_FILE] [-c sgconfig.yml] [-U] [PATH...]   run YAML rules
  doctor                                 show binary and version

Why a wrapper:
  1. Pattern hints: ast-grep patterns are code, not regex. Regex syntax (\\w, .*,
     [a-z], a|b) and incomplete nodes (python trailing ':', function without
     body) are caught before the call.
  2. Two-pass replace: ast-grep silently ignores --update-all when --json is set,
     so preview (json) and apply (update-all) are separate invocations.
  3. Reports the number of files affected, not only matches.

Exit codes: 0 ok, 1 argument error, 2 pattern hint failure, 3 binary not found,
4 ast-grep failed, 5 timeout.

Install ast-grep yourself if missing (optional dependency): brew install ast-grep,
npm install -g @ast-grep/cli, cargo install ast-grep --locked, or pip install ast-grep-cli.
"""
import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys

TIMEOUT_S = 300
LANGS = {
    "bash", "c", "cpp", "csharp", "css", "elixir", "go", "haskell", "html", "java", "javascript", "json",
    "kotlin", "lua", "nix", "php", "python", "ruby", "rust", "scala", "solidity", "swift", "typescript",
    "tsx", "yaml",
}
ALIASES = {
    "js": "javascript", "jsx": "javascript", "ts": "typescript", "py": "python", "rb": "ruby", "rs": "rust",
    "kt": "kotlin", "sh": "bash", "zsh": "bash", "cc": "cpp", "c++": "cpp", "cs": "csharp", "yml": "yaml",
    "golang": "go",
}
REGEX_HINTS = [
    (re.compile(r"\\[wdsb]"), "backslash escapes are regex syntax; use $VAR for an identifier or switch to rg"),
    (re.compile(r"(?<!\$)\.[*+]"), "'.*' and '.+' are regex wildcards; use $$$ for many nodes or $VAR for one"),
    (re.compile(r"\[[a-zA-Z0-9-]+\]"), "character classes are regex syntax; use rg for character-level patterns"),
]


def err(msg):
    print("[ast_grep_helper] " + msg, file=sys.stderr)


def norm_lang(lang):
    if not lang:
        return None
    c = ALIASES.get(lang.lower(), lang.lower())
    if c not in LANGS:
        err("unknown language '%s'" % lang)
        sys.exit(1)
    return c


def hints_for(pattern, lang):
    out = [msg for rx, msg in REGEX_HINTS if rx.search(pattern)]
    stripped = re.sub(r"'[^']*'|\"[^\"]*\"|`[^`]*`", "", pattern)
    if re.search(r"\w\s*\|\s*\w", stripped) and "||" not in stripped:
        out.append("a bare '|' is bitwise-or, not alternation; run two searches or use rg")
    if lang == "python" and re.search(r"^\s*(def|class)\s+\$?\w+[^:]*:\s*$", pattern, re.M):
        out.append("python pattern ends with ':'; drop it (try 'def $FN($$$)')")
    if lang in ("javascript", "typescript", "tsx") and re.search(r"^\s*(async\s+)?function\s+\$?\w+\s*$", pattern):
        out.append("incomplete function pattern; use 'function $NAME($$$) { $$$ }'")
    if lang == "go" and re.search(r"^\s*func\s+\$?\w+\s*$", pattern):
        out.append("incomplete function pattern; use 'func $NAME($$$) { $$$ }'")
    if lang == "rust" and re.search(r"^\s*fn\s+\$?\w+\s*$", pattern):
        out.append("incomplete fn pattern; use 'fn $NAME($$$) -> $RET { $$$ }'")
    return out


def find_binary():
    for name in ("ast-grep", "sg"):
        found = shutil.which(name)
        if not found:
            continue
        if name == "sg" and platform.system() == "Linux":  # util-linux also ships an `sg`
            try:
                out = subprocess.run([found, "--version"], capture_output=True, text=True, timeout=5)
                if out.returncode != 0 or "ast-grep" not in (out.stdout + out.stderr).lower():
                    continue
            except (OSError, subprocess.SubprocessError):
                continue
        return found
    for p in ("/opt/homebrew/bin/ast-grep", "/usr/local/bin/ast-grep", "/opt/homebrew/bin/sg"):
        if os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    return None


def need_binary():
    b = find_binary()
    if not b:
        err("ast-grep not found. Install it (brew install ast-grep | npm i -g @ast-grep/cli | cargo install ast-grep --locked)")
        err("or fall back to rg for the search and small manual edits for the rewrite.")
        sys.exit(3)
    return b


def run(binary, args, capture=True):
    try:
        return subprocess.run([binary] + args, capture_output=capture, text=True, timeout=TIMEOUT_S)
    except subprocess.TimeoutExpired:
        err("ast-grep timed out after %ds" % TIMEOUT_S)
        sys.exit(5)


def parse_json(text):
    if not text.strip():
        return []
    try:
        data = json.loads(text)
        return data if isinstance(data, list) else []
    except ValueError:
        out = []
        for line in text.splitlines():
            line = line.strip().rstrip(",")
            if line.startswith("{"):
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
        return out


def show(matches, replacement=False):
    if not matches:
        print("(no matches)")
        return
    for m in sorted(matches, key=lambda x: (x.get("file", ""), x.get("range", {}).get("start", {}).get("line", 0))):
        st = m.get("range", {}).get("start", {})
        first = (m.get("text") or "").splitlines()[:1]
        print("%s:%s:%s  %s" % (m.get("file", "?"), st.get("line", 0) + 1, st.get("column", 0) + 1, first[0] if first else ""))
        if replacement and m.get("replacement"):
            print("    -> %s" % m["replacement"].splitlines()[0])
    print("%d match(es) in %d file(s)" % (len(matches), len({m.get("file") for m in matches})))


def common(a, sg):
    if a.lang:
        sg += ["--lang", a.lang]
    for g in a.globs or []:
        sg += ["--globs", g]
    return sg + (a.paths or ["."])


def cmd_validate(a):
    hints = hints_for(a.pattern, norm_lang(a.lang))
    for h in hints:
        print("hint: " + h)
    if hints:
        return 2
    print("pattern looks plausible for ast-grep")
    return 0


def check(a, texts):
    bad = [(t, h) for t in texts for h in hints_for(t, a.lang)]
    for _, h in bad:
        err("hint: " + h)
    return bool(bad) and not a.force


def cmd_search(a):
    a.lang = norm_lang(a.lang)
    if check(a, [a.pattern]):
        err("pass --force to call ast-grep anyway")
        return 2
    b = need_binary()
    p = run(b, common(a, ["run", "-p", a.pattern, "--json=compact"]))
    if p.returncode not in (0, 1):
        sys.stderr.write(p.stderr or "")
        return 4
    matches = parse_json(p.stdout)
    if a.json_out:
        print(json.dumps(matches, indent=1))
    else:
        show(matches)
    return 0


def cmd_replace(a):
    a.lang = norm_lang(a.lang)
    if check(a, [a.pattern, a.rewrite]):
        err("pass --force to call ast-grep anyway")
        return 2
    b = need_binary()
    p1 = run(b, common(a, ["run", "-p", a.pattern, "-r", a.rewrite, "--json=compact"]))
    if p1.returncode not in (0, 1):
        sys.stderr.write(p1.stderr or "")
        return 4
    matches = parse_json(p1.stdout)
    if not matches:
        print("no matches; nothing to replace")
        return 0
    if not a.apply:
        print("DRY-RUN (no files changed)")
        show(matches, replacement=True)
        print("re-run with --apply to write")
        return 0
    p2 = run(b, common(a, ["run", "-p", a.pattern, "-r", a.rewrite, "--update-all"]))
    if p2.returncode not in (0, 1):
        sys.stderr.write(p2.stderr or "")
        return 4
    print("APPLIED: %d match(es) in %d file(s). Review with git diff --stat." % (
        len(matches), len({m.get("file") for m in matches})))
    return 0


def cmd_scan(a):
    b = need_binary()
    args = ["scan"]
    if a.config:
        args += ["-c", a.config]
    if a.rule:
        args += ["-r", a.rule]
    if a.apply:
        args.append("-U")
    return run(b, args + (a.paths or []), capture=False).returncode


def cmd_doctor(_a):
    print("python %s on %s" % (sys.version.split()[0], platform.system()))
    b = find_binary()
    if not b:
        print("ast-grep: NOT FOUND (optional; fall back to rg plus manual edits)")
        return 1
    p = run(b, ["--version"])
    print("ast-grep: %s %s" % (b, (p.stdout or p.stderr).strip()))
    return 0 if p.returncode == 0 else 1


def parser():
    ap = argparse.ArgumentParser(prog="ast_grep_helper", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate")
    v.add_argument("pattern")
    v.add_argument("--lang", "-l")
    v.set_defaults(fn=cmd_validate)
    for name, fn in (("search", cmd_search), ("replace", cmd_replace)):
        s = sub.add_parser(name)
        s.add_argument("pattern")
        if name == "replace":
            s.add_argument("rewrite")
            s.add_argument("--apply", action="store_true", help="write changes (default is dry-run)")
        else:
            s.add_argument("--json-out", action="store_true")
        s.add_argument("paths", nargs="*")
        s.add_argument("--lang", "-l")
        s.add_argument("--globs", action="append", help="include or exclude glob, prefix ! to exclude")
        s.add_argument("--force", action="store_true", help="skip pattern hints")
        s.set_defaults(fn=fn)
    sc = sub.add_parser("scan")
    sc.add_argument("paths", nargs="*")
    sc.add_argument("--rule", "-r")
    sc.add_argument("--config", "-c")
    sc.add_argument("--apply", "-U", action="store_true")
    sc.set_defaults(fn=cmd_scan)
    sub.add_parser("doctor").set_defaults(fn=cmd_doctor)
    return ap


def main():
    ap = parser()
    a, extras = ap.parse_known_args()
    bad = [t for t in extras if t.startswith("-")]
    if bad:
        ap.error("unrecognized arguments: " + " ".join(bad))
    if extras:  # paths given after options
        if hasattr(a, "paths"):
            a.paths = list(a.paths or []) + extras
        else:
            ap.error("unrecognized arguments: " + " ".join(extras))
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
