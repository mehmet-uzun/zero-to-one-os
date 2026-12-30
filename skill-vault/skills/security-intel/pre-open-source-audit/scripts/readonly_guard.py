#!/usr/bin/env python3
"""PreToolUse hook that keeps an auditor agent read-only.

Blocks file-writing tools and any shell command that is not on a read-only
allowlist. Blocking uses exit code 2 with the reason on stderr: exit 1 is a
non-blocking error in Claude Code and would let the call through.

Allowed shell commands: read-only git subcommands, file listing and reading
tools, text filters without in-place edits, xargs feeding an allowed command,
`git clone` into a temporary directory, and this skill's publication_scan.py.
Redirection to files, command substitution, tee and anything else are blocked.

Fails open (exit 0) when the hook input itself cannot be read, as hook scripts
must not break the session; a command that cannot be parsed is blocked. This is
defense in depth for an auditor that is told to stay read-only, not a sandbox:
an allowlisted tool with unusual flags can still write.

Test:
  echo '{"tool_name":"Bash","tool_input":{"command":"git log --oneline | head"}}' | python3 readonly_guard.py; echo $?
  echo '{"tool_name":"Bash","tool_input":{"command":"git push --force"}}' | python3 readonly_guard.py; echo $?
"""
import json
import re
import shlex
import sys

WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
GIT_READ = {"log", "show", "rev-list", "rev-parse", "ls-files", "ls-tree", "grep", "cat-file", "diff", "status",
            "shortlog", "for-each-ref", "check-ignore", "describe", "blame", "count-objects", "symbolic-ref",
            "merge-base", "name-rev", "show-ref", "verify-commit", "verify-tag", "whatchanged", "var", "version"}
READ_CMDS = {"ls", "cat", "head", "tail", "wc", "sort", "uniq", "cut", "tr", "grep", "egrep", "fgrep", "rg",
             "file", "stat", "du", "df", "diff", "cmp", "jq", "echo", "printf", "pwd", "basename", "dirname",
             "realpath", "test", "[", "true", "false", "which", "date", "tree", "shasum", "sha256sum", "md5",
             "md5sum", "column", "nl", "less", "more", "strings", "od", "cd", "comm", "paste", "fold",
             "expand", "sed", "find", "xargs", "python3", "git", "command", "type"}
# sed write/execute: "w file", "e cmd" or "r file" as a command, or w/e as an s///flag
SED_RUN_OR_WRITE = re.compile(r"(?:(?<![\w])[wer]\s+\S)|(?:/[0-9gpiImM]*[we][0-9gpiImM]*\s*(?:$|[;}\s]))")
FIND_BAD = {"-delete", "-exec", "-execdir", "-ok", "-okdir", "-fprint", "-fprint0", "-fprintf", "-fls"}


def deny(reason):
    print(f"read-only audit: {reason}", file=sys.stderr)
    sys.exit(2)


def check_git(args):
    if any(a == "-c" or a.startswith(("--output", "--open-files-in-pager", "-O", "--exec-path=")) for a in args):
        return "git config overrides, --output and pager or exec options can run commands or write files"
    i = 0
    while i < len(args) and args[i].startswith("-"):           # git -C dir, --no-pager
        i += 2 if args[i] == "-C" else 1
    if i >= len(args):
        return None
    sub, rest = args[i], args[i + 1:]
    if sub in GIT_READ:
        if sub == "symbolic-ref" and len([a for a in rest if not a.startswith("-")]) > 1:
            return "git symbolic-ref with two arguments writes a ref"
        return None
    if sub == "branch" and not any(a in ("-d", "-D", "-m", "-M", "-c", "-C", "--delete", "--move", "--copy",
                                         "--set-upstream-to", "-u", "--unset-upstream", "-f", "--force") for a in rest) \
            and all(a.startswith("-") for a in rest):
        return None
    if sub == "tag" and all(a in ("-l", "--list", "-n") or a.startswith(("--sort", "--contains", "--points-at", "-n"))
                            for a in rest):
        return None
    if sub == "remote" and (not rest or rest[0] in ("-v", "show", "get-url")):
        return None
    if sub == "config" and rest and rest[0] in ("--get", "--get-all", "--list", "-l", "--get-regexp"):
        return None
    if sub == "clone":
        dest = [a for a in rest if not a.startswith("-")]
        if len(dest) == 2 and re.match(r"^(\$TMPDIR|\$\{TMPDIR\}|/tmp/|/private/tmp/|/var/folders/)", dest[1]):
            return None
        return "git clone is allowed only into a temporary directory"
    return f"git {sub} is not a read-only command"


def check_segment(tokens):
    while tokens and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[0]):   # VAR=value prefix
        tokens = tokens[1:]
    if not tokens:
        return None
    cmd, args = tokens[0].rsplit("/", 1)[-1], tokens[1:]
    if cmd not in READ_CMDS:
        return f"'{cmd}' is not on the read-only allowlist"
    if cmd == "git":
        return check_git(args)
    if cmd == "sed" and any(a == "-i" or a.startswith(("-i", "--in-place")) or (a.startswith("-") and "i" in a[1:] and not a.startswith("--"))
                            for a in args):
        return "sed in-place editing writes files"
    if cmd == "sed" and any(SED_RUN_OR_WRITE.search(a) for a in args if not a.startswith("-")):
        return "sed w, r or e commands can write files or run commands"
    if cmd in ("rg", "egrep", "grep", "fgrep") and any(a == "--pre" or a.startswith(("--pre=", "--pre-glob")) for a in args):
        return "rg --pre runs an external command"
    if cmd == "find" and any(a in FIND_BAD for a in args):
        return "find with -delete, -exec or file output"
    if cmd in ("sort", "tree") and any(a == "-o" or a.startswith(("--output", "-o")) for a in args):
        return f"{cmd} -o writes a file"
    if cmd == "uniq" and len([a for a in args if not a.startswith("-")]) > 1:
        return "uniq with an output file argument writes a file"
    if cmd == "date" and any(a in ("-s", "--set") or a.startswith("--set") for a in args):
        return "date --set changes the clock"
    if cmd == "xargs":
        rest = list(args)
        while rest and rest[0].startswith("-"):
            rest = rest[2:] if rest[0] in ("-n", "-I", "-L", "-P", "-d", "-E", "-s") else rest[1:]
        return check_segment(rest) if rest else "xargs without a command"
    if cmd == "python3":
        if not args or not args[0].endswith("publication_scan.py"):
            return "python3 may only run publication_scan.py"
    if cmd == "command" and args and args[0] not in ("-v", "-V"):
        return "command may only be used as 'command -v'"
    return None


SEPARATORS = {"|", "||", "&&", ";", "&", "|&", "(", ")", ";;"}
WRITE_REDIRECTS = {">", ">>", "&>", "&>>", ">|"}


def check_command(command):
    if re.search(r"\$\(|`|<\(|>\(", command):
        return "command substitution is not allowed; run the inner command separately"
    lex = shlex.shlex(command, posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    try:
        tokens = list(lex)
    except ValueError:
        return "command could not be parsed"
    segments, segment, i = [], [], 0
    while i < len(tokens):
        t = tokens[i]
        if t in SEPARATORS:
            segments.append(segment)
            segment = []
        elif t in WRITE_REDIRECTS:
            target = tokens[i + 1] if i + 1 < len(tokens) else ""
            if target != "/dev/null":
                return f"output redirection to '{target}' writes a file"
            if segment and segment[-1].isdigit():
                segment.pop()                       # descriptor number, e.g. 2>/dev/null
            i += 1
        elif t in (">&", "<&"):
            if segment and segment[-1].isdigit():
                segment.pop()
            i += 1                                  # 2>&1 duplicates a descriptor, no file
        elif t in ("<<", "<<<", "<<-"):
            return "here-documents are not allowed in read-only mode"
        elif t == "<":
            i += 1                                  # reading a file is fine
        elif set(t) <= set("();<>|&"):
            return f"shell operator '{t}' is not allowed"
        else:
            segment.append(t)
        i += 1
    segments.append(segment)
    for seg in segments:
        if seg and seg[0] == "tee":
            return "tee writes files"
        reason = check_segment(seg)
        if reason:
            return reason
    return None


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:  # noqa: BLE001  fail open on unreadable hook input
        return 0
    tool = data.get("tool_name", "")
    if tool in WRITE_TOOLS:
        deny(f"{tool} is disabled; report the change instead of making it")
    if tool == "Bash":
        command = (data.get("tool_input") or {}).get("command", "")
        reason = check_command(command)
        if reason:
            deny(reason)
    return 0


if __name__ == "__main__":
    sys.exit(main())
