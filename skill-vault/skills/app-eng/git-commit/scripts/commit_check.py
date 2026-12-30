#!/usr/bin/env python3
"""Pre-commit checks for a drafted commit: message rules, secret-like paths, path manifest.

Subcommands:
  message [FILE|-]  Validate a commit message draft (from a file or stdin).
                    --conventional          require Conventional Commits subject
                    --types feat,fix,...    allowed types for --conventional
                    --pattern REGEX         the repository's own subject regex (from its
                                            commit-msg hook or lint config); repeatable
                    --max-subject N         subject length limit (default 72)
  paths [--staged | PATH ...]
                    Refuse secret-like file names among the staged (added, copied,
                    modified, renamed) paths or the given paths.
  manifest FILE     Compare staged paths with an expected list (one repo-relative path
                    per line, '#' comments allowed). Any missing or extra path fails.
  selftest          Run the built-in checks.

Exit codes: 0 ok (warnings may be printed), 1 a rule failed, 2 usage or git error.
Only reads; never stages, unstages or commits. No network access.
"""

import argparse
import fnmatch
import re
import subprocess
import sys
from pathlib import PurePosixPath

DEFAULT_TYPES = ["feat", "fix", "docs", "style", "refactor", "perf", "test",
                 "build", "ci", "chore", "revert"]
VAGUE = {"wip", "update", "updates", "updated", "fix", "fixes", "fixed", "bugfix",
         "various fixes", "minor fixes", "small fixes", "changes", "minor changes",
         "misc", "stuff", "tweaks", "cleanup", "clean up", "refactor", "refactoring",
         "refactor code", "code refactor", "improvements", "temp", "test", "commit"}
IMPERATIVE_OK = {"embed", "feed", "need", "seed", "speed", "proceed", "exceed", "succeed",
                 "bring", "string", "ring", "sing", "spring", "ping", "bed", "red", "shed"}
# Secret-like file names (matched against the basename, case-insensitive).
SECRET_PATTERNS = [".env", ".env.*", "*.pem", "*.key", "*.p12", "*.pfx", "*.jks",
                   "*.keystore", "id_rsa*", "id_dsa*", "id_ecdsa*", "id_ed25519*",
                   "credentials*", ".netrc", ".npmrc", ".pypirc", "*.kdbx"]
TEMPLATE_SUFFIXES = (".example", ".sample", ".template", ".dist", ".defaults", ".pub")
CLOSING = re.compile(r"\b(close[sd]?|fix(e[sd])?|resolve[sd]?)\s+#\d+\s*(,|and|&)\s*#\d+", re.I)
CONV_PREFIX = re.compile(r"^[a-z]+(\([^()]*\))?!?:\s*")


def lines_of(text):
    # Drop git template comment lines ("# ..." or "#"), keep issue refs like "#123 ...".
    return [l for l in text.splitlines() if not (l == "#" or l.startswith("# "))]


def check_message(text, conventional=False, types=None, patterns=None, max_subject=72):
    errors, warnings = [], []
    lines = lines_of(text)
    while lines and not lines[0].strip():
        lines.pop(0)
    if not lines:
        return ["empty message"], warnings
    subject = lines[0].rstrip()
    if len(subject) > max_subject:
        errors.append("subject is %d chars, limit %d: move detail into the body" % (len(subject), max_subject))
    if subject.endswith("."):
        errors.append("subject ends with a period")
    if subject != subject.strip():
        errors.append("subject has leading whitespace")
    if len(lines) > 1 and lines[1].strip():
        errors.append("line 2 must be blank between subject and body")
    if conventional:
        t = "|".join(re.escape(x) for x in (types or DEFAULT_TYPES))
        if not re.match(r"^(%s)(\([^()\s]+\))?!?: \S" % t, subject):
            errors.append("not a Conventional Commit subject: expected 'type(scope)!: description' with type in %s"
                          % ",".join(types or DEFAULT_TYPES))
    for p in patterns or []:
        try:
            if not re.search(p, subject):
                errors.append("subject does not match the repository rule: %s" % p)
        except re.error as exc:
            errors.append("invalid --pattern %r: %s" % (p, exc))
    desc = CONV_PREFIX.sub("", subject).strip()
    desc_l = re.sub(r"^\[[^\]]+\]\s*", "", desc).lower().rstrip(".")
    if desc_l in VAGUE or re.match(r"^(update[ds]?|fix(e[sd])?|change[sd]?|tweak(s|ed)?)\s+"
                                    r"(stuff|things|code|files?|it|this)$", desc_l):
        errors.append("vague subject %r: say what changed in behavior and name the unit" % desc)
    if re.match(r"^(update|change|modify|edit)\s+\S+\.[a-z0-9]{1,6}$", desc_l):
        errors.append("subject names a file instead of the behavior change: %r" % desc)
    first = re.split(r"\s+", desc_l, 1)[0] if desc_l else ""
    if first and first not in IMPERATIVE_OK and re.match(r"^[a-z]{3,}(ed|ing)$", first):
        warnings.append("first word %r looks like past tense or -ing; use the imperative ('add', 'fix')" % first)
    body = "\n".join(lines[2:])
    if CLOSING.search(body) or CLOSING.search(subject):
        errors.append("one closing keyword covers only the first issue: write 'closes #1, closes #2'")
    for i, l in enumerate(lines[2:], 3):
        if len(l) > 100 and "://" not in l:
            warnings.append("line %d is %d chars; wrap the body near 72" % (i, len(l)))
    return errors, warnings


def is_secret_path(path):
    name = PurePosixPath(path).name.lower()
    if name.endswith(TEMPLATE_SUFFIXES):
        return None
    for pat in SECRET_PATTERNS:
        if fnmatch.fnmatchcase(name, pat):
            return pat
    return None


def git_lines(*args):
    inside = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], text=True, capture_output=True)
    if inside.returncode != 0 or inside.stdout.strip() != "true":
        raise RuntimeError("not inside a git work tree")
    proc = subprocess.run(["git", *args], text=True, capture_output=True)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or "git %s failed" % " ".join(args))
    return [x for x in proc.stdout.split("\0") if x]


def staged_paths(diff_filter="ACMR"):
    return git_lines("diff", "--cached", "--name-only", "-z", "--diff-filter=" + diff_filter)


def compare_manifest(expected, staged):
    exp = {e.strip() for e in expected if e.strip() and not e.strip().startswith("#")}
    got = set(staged)
    return sorted(exp - got), sorted(got - exp)


def selftest():
    cases = [
        ("feat(auth): rotate refresh tokens on use\n\nTokens expired mid-session.\n", True, True),
        ("Add retry helper for job runner\n", False, True),
        ("WIP\n", False, False),
        ("fix: updates\n", True, False),
        ("Update app.js\n", False, False),
        ("feat: add x.\n", True, False),
        ("feat: add x\nno blank line\n", True, False),
        ("feature: add x\n", True, False),
        ("feat: " + "x" * 80 + "\n", True, False),
        ("fix: handle empty input\n\nCloses #1, #2\n", True, False),
        ("fix: handle empty input\n\nCloses #1, closes #2\n", True, True),
        ("# comment only\n\n", False, False),
    ]
    checks = []
    for msg, conv, ok in cases:
        errs, _ = check_message(msg, conventional=conv)
        checks.append(("message %r -> %s" % (msg.splitlines()[0] if msg.strip() else msg, "ok" if ok else "error"),
                       (not errs) == ok))
    errs, _ = check_message("ABC-12 Add login\n", patterns=[r"^[A-Z]+-\d+ "])
    checks.append(("repo pattern accepted", not errs))
    errs, _ = check_message("Add login\n", patterns=[r"^[A-Z]+-\d+ "])
    checks.append(("repo pattern rejected", bool(errs)))
    _, warns = check_message("feat: added login\n", conventional=True)
    checks.append(("past tense warns", bool(warns)))
    _, warns = check_message("feat: embed fonts\n", conventional=True)
    checks.append(("imperative exception", not warns))
    for p, secret in [(".env", True), ("config/.env.local", True), (".env.example", False),
                      ("certs/server.pem", True), ("id_ed25519", True), ("id_ed25519.pub", False),
                      ("aws/credentials", True), ("src/keys.py", False), ("README.md", False)]:
        checks.append(("path %s -> %s" % (p, "refuse" if secret else "ok"), bool(is_secret_path(p)) == secret))
    missing, extra = compare_manifest(["a.py", "# note", "b.py", ""], ["a.py", "c.py"])
    checks.append(("manifest diff", missing == ["b.py"] and extra == ["c.py"]))
    failed = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print("%s %s" % ("PASS" if ok else "FAIL", n))
    print("selftest OK" if not failed else "selftest FAILED (%d)" % len(failed))
    return 0 if not failed else 1


def main(argv):
    if argv and argv[0] == "selftest":
        return selftest()
    ap = argparse.ArgumentParser(description="Pre-commit checks for a drafted commit.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("message", help="validate a message draft")
    m.add_argument("file", nargs="?", default="-", help="message file, or - for stdin (default)")
    m.add_argument("--conventional", action="store_true")
    m.add_argument("--types", help="comma-separated allowed types for --conventional")
    m.add_argument("--pattern", action="append", help="repository subject regex (repeatable)")
    m.add_argument("--max-subject", type=int, default=72)
    p = sub.add_parser("paths", help="refuse secret-like file names")
    p.add_argument("--staged", action="store_true", help="check staged added/modified paths")
    p.add_argument("paths", nargs="*")
    mf = sub.add_parser("manifest", help="compare staged paths with an expected list")
    mf.add_argument("file")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "message":
            text = sys.stdin.read() if args.file == "-" else open(args.file, encoding="utf-8").read()
            types = [t.strip() for t in args.types.split(",")] if args.types else None
            errors, warnings = check_message(text, args.conventional or bool(types), types,
                                             args.pattern, args.max_subject)
            for w in warnings:
                print("WARN  %s" % w)
            for e in errors:
                print("ERROR %s" % e)
            print("message OK" if not errors else "message rejected (%d)" % len(errors))
            return 1 if errors else 0
        if args.cmd == "paths":
            if not args.staged and not args.paths:
                print("ERROR give --staged or paths", file=sys.stderr)
                return 2
            paths = staged_paths() if args.staged else args.paths
            bad = [(x, is_secret_path(x)) for x in paths if is_secret_path(x)]
            for x, pat in bad:
                print("REFUSE %s (secret-like name, matches %s): unstage with git restore --staged -- %s"
                      % (x, pat, x))
            print("paths OK (%d checked)" % len(paths) if not bad else "paths rejected (%d)" % len(bad))
            return 1 if bad else 0
        if args.cmd == "manifest":
            expected = open(args.file, encoding="utf-8").read().splitlines()
            missing, extra = compare_manifest(expected, staged_paths("ACDMRT"))
            for x in missing:
                print("MISSING %s" % x)
            for x in extra:
                print("EXTRA   %s" % x)
            print("manifest OK" if not (missing or extra) else "manifest mismatch: do not commit")
            return 1 if (missing or extra) else 0
    except (OSError, RuntimeError) as exc:
        print("ERROR %s" % exc, file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
