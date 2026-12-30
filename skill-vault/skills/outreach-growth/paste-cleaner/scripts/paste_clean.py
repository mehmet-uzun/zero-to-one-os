#!/usr/bin/env python3
"""paste-cleaner: secret scan, terminal-residue cleanup and clipboard I/O.

Flow: read input -> secret scan (on ANSI-stripped text) -> clean -> length check
-> print cleaned text on stdout -> optionally copy to the clipboard.
The summary and any warnings go to stderr.

If the scan finds a likely secret, nothing is printed on stdout and nothing is
copied: a masked report (first 4 + last 4 characters) goes to stderr and the
exit code is 2. Re-run with --redact (replace with [REDACTED]) or
--allow-secrets (the user explicitly chose to continue).

Usage:
  paste_clean.py [FILE|-] [--clipboard-in] [--dest DEST] [--limit N]
                 [--redact | --allow-secrets] [--scan-only] [--no-clean]
                 [--aggressive-prompts] [--copy]
  paste_clean.py --selftest

Exit codes: 0 ok, 2 secrets found (aborted), 3 no input, 4 usage error.
Python 3.8+ standard library only.
"""
import argparse
import math
import os
import re
import shutil
import subprocess
import sys

DESTS = ("plain", "chat", "notes", "social-short", "social-long", "email", "email-rich", "code-host", "markdown", "html")
ALIASES = {"wiki": "notes", "md": "markdown", "post": "social-short", "rich": "email-rich"}
SOFT_LIMIT = {"social-long": 400}
HARD_LIMIT = {"social-short": 280, "social-long": 3000}

# ------------------------------------------------------------------ cleaning
ANSI_RE = re.compile(
    r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)"      # OSC: titles, hyperlinks
    r"|\x1b\[[0-?]*[ -/]*[@-~]"               # CSI: colors, cursor movement, erase
    r"|\x9b[0-?]*[ -/]*[@-~]"                 # 8-bit CSI
    r"|\x1b[()][0-9A-Za-z]"                   # charset selection
    r"|\x1b[@-Z\\-_]"                         # other two-byte escapes
)
BOX_CHARS = "".join(chr(c) for c in range(0x2500, 0x2580))
BOX_VERTICAL = set("│┃║╎╏┆┇┊┋")
BOX_HORIZONTAL = set("─━═╌╍┄┅┈┉╼╾")
BOX_RUN_EDGE = re.compile(r"^[\s" + re.escape(BOX_CHARS) + r"]+|[\s" + re.escape(BOX_CHARS) + r"]+$")
BOX_ONLY_LINE = re.compile(r"^[\s" + re.escape(BOX_CHARS) + r"]*[" + re.escape(BOX_CHARS) + r"][\s" + re.escape(BOX_CHARS) + r"]*$")
PROMPT_RE = re.compile(
    r"^\s*(?:\([\w.-]+\)\s+)?"                              # (venv) prefix
    r"(?:[\w.-]+@[\w.-]+(?::\S*|\s+\S+)?\s*)?"              # user@host:path / user@host dir
    r"(?:[$%❯➜»]|PS [^>\n]*>)\s+(?=\S)"                     # $ % ❯ ➜ » or PowerShell prompt
)
AGGRESSIVE_PROMPT_RE = re.compile(r"^\s*[#>]\s+(?=\S)")
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def strip_ansi(text):
    return ANSI_RE.subn("", text)


def clean(text, aggressive_prompts=False):
    stats = {"ansi": 0, "box": 0, "prompt": 0, "cr": 0, "control": 0, "trailing": 0, "blank_runs": 0}
    text, stats["ansi"] = strip_ansi(text)
    # Backspace overstrike from pagers and man pages: "X\bX" -> "X", "_\bX" -> "X".
    text, n = re.subn(r".\x08", "", text)
    stats["control"] += n
    text = text.replace("\r\n", "\n")
    out_lines = []
    for line in text.split("\n"):
        if "\r" in line:  # carriage-return overwrite (progress bars): keep the last visible state
            stats["cr"] += 1
            parts = [p for p in line.split("\r") if p.strip()]
            line = parts[-1] if parts else ""
        line, n = CONTROL_RE.subn("", line)
        stats["control"] += n
        if BOX_ONLY_LINE.match(line):
            stats["box"] += sum(ch in BOX_CHARS for ch in line)
            continue
        if any(ch in BOX_CHARS for ch in line):
            before = sum(ch in BOX_CHARS for ch in line)
            line = BOX_RUN_EDGE.sub("", line)
            line = "".join("|" if ch in BOX_VERTICAL else "-" if ch in BOX_HORIZONTAL else "+" if ch in BOX_CHARS else ch
                           for ch in line)
            stats["box"] += before
        new, n = PROMPT_RE.subn("", line, count=1)
        if not n and aggressive_prompts:
            new, n = AGGRESSIVE_PROMPT_RE.subn("", line, count=1)
        stats["prompt"] += n
        line = new
        stripped = line.rstrip()
        stats["trailing"] += stripped != line
        out_lines.append(stripped)
    text = "\n".join(out_lines)
    text, stats["blank_runs"] = re.subn(r"\n{4,}", "\n\n\n", text)  # 3+ blank lines -> 2
    return text.strip("\n"), stats


# ------------------------------------------------------------------ secrets
HIGH = [
    ("cloud access key id (AKIA/ASIA)", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("code-host token (gh*_)", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("code-host fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{60,}")),
    ("LLM API key (sk-ant-)", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
    ("API secret key (sk-)", re.compile(r"\bsk-(?!ant-)(?:proj-|svcacct-|admin-)?[A-Za-z0-9_-]{20,}")),
    ("payment API key (sk_/rk_/pk_live_)", re.compile(r"\b(?:(?:sk|rk)_(?:live|test)|pk_live)_[A-Za-z0-9]{24,}")),
    ("chat token (xox*-)", re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}")),
    ("chat incoming-webhook URL", re.compile(r"https://hooks\.slack\.com/services/[A-Za-z0-9/_-]+")),
    ("bot token (three dot-separated parts)", re.compile(r"\b[MN][A-Za-z0-9]{23,25}\.[\w-]{6}\.[\w-]{27,}")),
    ("cloud API key (AIza)", re.compile(r"\bAIza[0-9A-Za-z_-]{35}")),
    ("integration secret (secret_)", re.compile(r"\bsecret_[A-Za-z0-9]{43}\b")),
    ("issue-tracker API key (lin_api_)", re.compile(r"\blin_api_[A-Za-z0-9]{40,}")),
    ("hosting token (vrcl_)", re.compile(r"\bvrcl_[A-Za-z0-9_-]{20,}")),
    ("bearer token", re.compile(r"\bBearer\s+([A-Za-z0-9_.~+/=-]{20,})")),
    ("JWT", re.compile(r"\beyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}")),
    # whole block, so --redact removes the key body too; an unterminated block is taken to the end of the text
    ("private key block", re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----(?:[\s\S]*?-----END (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----|[\s\S]*)")),
    ("database URL with password", re.compile(r"\b(?:postgres(?:ql)?|mysql|mariadb|mongodb(?:\+srv)?|redis|amqps?)://[^\s:/@]+:([^\s@/]+)@\S+")),
]
AWS_SECRET = re.compile(r"(?<![A-Za-z0-9/+=])[A-Za-z0-9/+=]{40}(?![A-Za-z0-9/+=])")
ENV_LINE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*[=:]\s*['\"]?([^\s'\"#]+)")
GENERIC = re.compile(r"(?<![A-Za-z0-9_+/=-])[A-Za-z0-9_+/=-]{20,}(?![A-Za-z0-9_+/=-])")
UUID = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")
LONG_HEX = re.compile(r"\b[0-9a-fA-F]{32,}\b")
# Word-ish matching where "_", "-" and digits separate words, so API_KEY and my-token count
# but monkey, keyboard and author do not. camelCase names are split before matching.
SENSITIVE_NAME = re.compile(r"(?i)(?<![a-z])(key|token|secret|passw(?:or)?d|pwd|pass|auth|credentials?|private|apikey|accesskey|secretkey|privatekey)s?(?![a-z])")
SECRET_WORDS = re.compile(r"(?i)(?<![a-z])(key|token|secret|password|passwd|api|auth|bearer|credential)s?(?![a-z])")
SAFE_CONTEXT = re.compile(r"(?i)\b(commit|sha\d*|hash|integrity|checksum|digest|fingerprint|etag|revision|rev)\b")
PLACEHOLDER = re.compile(r"(?i)^(x+|\*+|<[^>]*>|\$\{?[A-Za-z_][A-Za-z0-9_]*\}?|changeme|your[-_]?\w*|example\w*|redacted|null|none|true|false|\[redacted\])$")


def entropy(s):
    counts = {c: s.count(c) for c in set(s)}
    return -sum(n / len(s) * math.log2(n / len(s)) for n in counts.values())


def mixed(s):
    return any(c.islower() for c in s) and any(c.isupper() for c in s) and any(c.isdigit() for c in s)


def scan(text):
    """Return findings: dicts with line, kind, confidence, start, end (span to redact)."""
    lines = text.split("\n")
    offsets, pos = [], 0
    for ln in lines:
        offsets.append(pos)
        pos += len(ln) + 1
    found = []

    def add(kind, conf, start, end):
        if any(not (end <= f["start"] or start >= f["end"]) for f in found):
            return
        value = text[start:end]
        if re.fullmatch(r"pk_test_\w+", value):
            return
        line_no = text.count("\n", 0, start) + 1
        found.append({"line": line_no, "kind": kind, "confidence": conf, "start": start, "end": end})

    for kind, rx in HIGH:
        for m in rx.finditer(text):
            if m.lastindex:  # only the secret part (bearer value, URL password)
                add(kind, "high", m.start(1), m.end(1))
            else:
                add(kind, "high", m.start(), m.end())
    for i, ln in enumerate(lines):
        window = "\n".join(lines[max(0, i - 3): i + 4])
        base = offsets[i]
        for m in AWS_SECRET.finditer(ln):
            v = m.group(0)
            if re.fullmatch(r"[0-9a-fA-F]+", v) or not mixed(v):
                continue
            if re.search(r"(?i)aws|secret", window):
                add("cloud secret access key (40 chars near aws/secret)", "high", base + m.start(), base + m.end())
        m = ENV_LINE.match(ln)
        if m:
            name, value = m.group(1), m.group(2)
            if not PLACEHOLDER.match(value) and not value.startswith(("/", "./", "~")) and "://" not in value:
                words = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
                sensitive = bool(SENSITIVE_NAME.search(words)) and len(value) >= 6
                random_like = len(value) >= 20 and entropy(value) >= 3.5 and mixed(value)
                if sensitive or random_like:
                    add(f"env-style value ({name})", "medium", base + m.start(2), base + m.end(2))
        if SECRET_WORDS.search(ln) and not SAFE_CONTEXT.search(ln):
            for g in GENERIC.finditer(ln):
                v = g.group(0)
                if mixed(v) and entropy(v) >= 3.5 and not re.search(r"(?i)sha(1|256|384|512)-", ln[max(0, g.start() - 7):g.start()]):
                    add("generic key or token near a secret word", "medium", base + g.start(), base + g.end())
            for rx, kind in ((UUID, "UUID labeled as secret"), (LONG_HEX, "long hex labeled as secret")):
                for g in rx.finditer(ln):
                    add(kind, "low", base + g.start(), base + g.end())
    found.sort(key=lambda f: f["start"])
    return found


def mask(value):
    if len(value) >= 16:
        return f"{value[:4]}...{value[-4:]}"
    if len(value) >= 8:  # short values: reveal less than half
        return f"{value[:2]}... ({len(value)} chars)"
    return "*" * len(value)


def redact(text, findings):
    for f in sorted(findings, key=lambda f: f["start"], reverse=True):
        text = text[: f["start"]] + "[REDACTED]" + text[f["end"]:]
    return text


# ------------------------------------------------------------------ clipboard
def clipboard_commands():
    env = dict(os.environ)
    if "UTF-8" not in (env.get("LC_ALL", "") + env.get("LC_CTYPE", "") + env.get("LANG", "")).upper():
        env["LANG"] = "en_US.UTF-8"  # pbcopy/pbpaste mangle non-ASCII without a UTF-8 locale
    if sys.platform == "darwin" and shutil.which("pbcopy"):
        return ["pbpaste"], ["pbcopy"], env
    if os.environ.get("WAYLAND_DISPLAY") and shutil.which("wl-copy"):
        return ["wl-paste", "--no-newline"], ["wl-copy"], env
    if shutil.which("xclip"):
        return ["xclip", "-selection", "clipboard", "-o"], ["xclip", "-selection", "clipboard"], env
    if shutil.which("xsel"):
        return ["xsel", "--clipboard", "--output"], ["xsel", "--clipboard", "--input"], env
    ps = shutil.which("powershell.exe") or shutil.which("powershell") or shutil.which("pwsh")
    if ps:  # Windows and WSL
        return ([ps, "-NoProfile", "-Command", "Get-Clipboard -Raw"],
                [ps, "-NoProfile", "-Command", "Set-Clipboard -Value ([Console]::In.ReadToEnd())"], env)
    return None, None, env


def read_clipboard():
    read_cmd, _, env = clipboard_commands()
    if not read_cmd:
        return None
    try:
        out = subprocess.run(read_cmd, capture_output=True, env=env, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return out.stdout.decode("utf-8", errors="replace") if out.returncode == 0 else None


def write_clipboard(text):
    _, write_cmd, env = clipboard_commands()
    if not write_cmd:
        return False, "no clipboard tool found"
    try:
        out = subprocess.run(write_cmd, input=text.encode("utf-8"), capture_output=True, env=env, timeout=10)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)
    return out.returncode == 0, out.stderr.decode("utf-8", errors="replace").strip()


# ------------------------------------------------------------------ driver
def length_note(text, dest, limit):
    n = len(text)
    hard = limit or HARD_LIMIT.get(dest)
    soft = None if limit else SOFT_LIMIT.get(dest)
    if hard and n > hard:
        return f"Characters: {n} / {hard}: over by {n - hard}. Offer to trim or pick another destination; do not cut silently."
    if soft and n > soft:
        return f"Characters: {n} (over the comfortable {soft}; limit {hard}). Mention it; no action needed."
    return f"Characters: {n}" + (f" / {hard}" if hard else "")


def summary(stats):
    parts = [("ansi", "ANSI sequence"), ("box", "box-drawing char"), ("prompt", "prompt prefix"),
             ("cr", "carriage-return overwrite"), ("control", "control char"),
             ("trailing", "line with trailing spaces"), ("blank_runs", "blank-line run")]
    done = [f"{stats[k]} {label}{'s' if stats[k] != 1 else ''}" for k, label in parts if stats.get(k)]
    return "Cleaned: " + (", ".join(done) if done else "nothing to strip")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Secret scan + terminal cleanup + clipboard for pasting.")
    ap.add_argument("input", nargs="?", help="file to read, or '-' for stdin (default: stdin)")
    ap.add_argument("--clipboard-in", action="store_true", help="read the input from the clipboard")
    ap.add_argument("--dest", default="plain", help="destination class: " + ", ".join(DESTS))
    ap.add_argument("--limit", type=int, help="character limit to check instead of the destination default")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--redact", action="store_true", help="replace detected secrets with [REDACTED] and continue")
    g.add_argument("--allow-secrets", action="store_true", help="continue although secrets were detected (user's explicit choice)")
    ap.add_argument("--scan-only", action="store_true", help="only scan; exit 0 clean, 2 findings")
    ap.add_argument("--no-clean", action="store_true", help="skip cleaning (text is already final)")
    ap.add_argument("--aggressive-prompts", action="store_true", help="also strip leading '# ' and '> ' (breaks markdown headings/quotes)")
    ap.add_argument("--copy", action="store_true", help="write the result to the clipboard")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    dest = ALIASES.get(a.dest, a.dest)
    if dest not in DESTS:
        print(f"unknown destination {a.dest!r}; use one of {', '.join(DESTS)}", file=sys.stderr)
        return 4

    if a.clipboard_in:
        raw = read_clipboard()
        if raw is None:
            print("clipboard: could not read (no tool or not permitted); pass the text as a file or on stdin", file=sys.stderr)
            return 3
    elif a.input and a.input != "-":
        with open(a.input, encoding="utf-8", errors="replace") as fh:
            raw = fh.read()
    else:
        raw = sys.stdin.read()
    if not raw.strip():
        print("no input: nothing to clean", file=sys.stderr)
        return 3

    text, _ = strip_ansi(raw)
    findings = scan(text)
    if findings:
        print(f"SECRETS: {len(findings)} likely secret(s) found:", file=sys.stderr)
        for f in findings:
            print(f"  line {f['line']}: {f['kind']} [{f['confidence']}]: {mask(text[f['start']:f['end']])}", file=sys.stderr)
        if a.scan_only:
            return 2
        if a.redact:
            raw = redact(text, findings)
            print("Redacted with [REDACTED]; continuing.", file=sys.stderr)
        elif a.allow_secrets:
            print("Continuing with secrets left in place (explicit user choice).", file=sys.stderr)
        else:
            print("Aborted: nothing printed, nothing copied. Ask: continue, redact or abort (default abort).", file=sys.stderr)
            return 2
    elif a.scan_only:
        print("SECRETS: none found", file=sys.stderr)
        return 0

    if a.no_clean:
        result, stats = raw, {}
    else:
        result, stats = clean(raw, a.aggressive_prompts)
    sys.stdout.write(result + ("\n" if not result.endswith("\n") else ""))
    print(summary(stats) + ". " + length_note(result, dest, a.limit), file=sys.stderr)
    if a.copy:
        if dest in ("email-rich", "html"):
            print("clipboard: skipped for rich/HTML destinations; render to an HTML file instead", file=sys.stderr)
        else:
            ok, err = write_clipboard(result)
            print("clipboard: copied" if ok else f"clipboard: unavailable ({err}); preview only", file=sys.stderr)
    return 0


def selftest():
    esc = "\x1b"
    raw = (f"{esc}[1;32m$ {esc}[0mnpm test\r\n"
           "╭──────────────╮\n│ Name │ Role │\n├──────┼───────┤\n│ Ada  │ PM   │\n╰──────────────╯\n"
           "Downloading 10%\rDownloading 100%\n"
           "(venv) user@box:~/app$ make   \n\n\n\n\n## Heading kept\n> quote kept\n"
           f"{esc}]8;;https://example.com{esc}\\link{esc}]8;;{esc}\\\n")
    out, st = clean(raw)
    assert "\x1b" not in out and "npm test" in out.splitlines()[0], out
    assert "Name | Role" in out and "Ada  | PM" in out and "╭" not in out, out
    assert "Downloading 100%" in out and "10%" not in out, out
    assert "make" in out and "user@box" not in out, out
    assert "## Heading kept" in out and "> quote kept" in out, out
    assert "\n\n\n\n" not in out and st["ansi"] >= 4 and st["prompt"] == 2, (out, st)
    out2, _ = clean("# root-prompt cmd\n> continued", aggressive_prompts=True)
    assert out2 == "root-prompt cmd\ncontinued", out2
    # Fake values are assembled at run time ("".join is not constant-folded), so neither
    # this file nor its bytecode contains a literal that secret scanners would flag.
    fake_aws = "".join(["AK", "IA", "ABCDEFGHIJKLMNOP"])
    fake_gh = "".join(["gh", "p_"] + ["a1B2"] * 9)
    fake_llm = "".join(["sk-", "ant-"] + ["x9Y8"] * 6)
    fake_pem = "".join(["-----BEGIN ", "RSA ", "PRIVATE KEY-----"])
    fake_end = "".join(["-----END ", "RSA ", "PRIVATE KEY-----"])
    text = (f"id={fake_aws}\ntoken: {fake_gh}\nkey {fake_llm}\n{fake_pem}\nMIIEvQIBADANBgkq\n{fake_end}\n"
            "DATABASE_URL=postgres://app:hunter2pass@db:5432/x\nAPI_KEY=Zx81kQp02LmNb77TyRw\n"
            "commit 3f2a9c1d8e7b6a5f4e3d2c1b0a9f8e7d6c5b4a39\npk_test_" + "a" * 30 + "\n")
    found = scan(text)
    kinds = " ".join(f["kind"] for f in found)
    for want in ("AKIA", "gh*_", "sk-ant-", "private key", "database URL", "API_KEY"):
        assert want in kinds, (want, kinds)
    assert not any("commit" in text.split("\n")[f["line"] - 1] for f in found), found
    assert not any("pk_test_" in text[f["start"]:f["end"]] for f in found), found
    red = redact(text, found)
    assert fake_aws not in red and "hunter2pass" not in red and "postgres://app:[REDACTED]@db" in red, red
    assert mask(fake_aws) == fake_aws[:4] + "..." + fake_aws[-4:] and mask("short") == "*****"
    pem = fake_pem + "\nMIIEvQIBADANBgkq\nabcd1234\n" + fake_end
    red_pem = redact("a\n" + pem + "\nb", scan("a\n" + pem + "\nb"))
    assert red_pem == "a\n[REDACTED]\nb", red_pem
    assert scan("Build finished in 3.2s\nAll 42 tests passed\nsee https://example.com/docs/a-b-c") == []
    print("selftest OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
