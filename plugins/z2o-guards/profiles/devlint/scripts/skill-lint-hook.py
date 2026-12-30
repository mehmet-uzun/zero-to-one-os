#!/usr/bin/env python3
"""skill-lint-hook: deterministic lint for SKILL.md, agents/*.md, commands/*.md and context files.

Hook mode (default, stdin has the hook JSON): PostToolUse on Write|Edit|MultiEdit. Lints the file that
was just written; prints hookSpecificOutput.additionalContext only when there are findings. Never
blocks, fails open (exit 0 on any error), no network, no subprocess.

CLI mode (same rules, for pre-commit, CI and other tools):
  skill-lint-hook.py --paths <file|dir>... [--json] [--strict] [--max-desc N] [--portability]
  skill-lint-hook.py --staged            lint staged files (uses git, CLI only)
  skill-lint-hook.py --paths <dir> --check-commands --cli NAME [--cli NAME2]
      instruction drift: every backticked or fenced command whose first word is an allowed CLI name is
      run as "<cli> <subcommands> --help" (argument list, no shell, 5 s timeout) and must resolve; flags
      must appear in that help text. CLI only, never in hook mode; give only side-effect-free CLIs.
  skill-lint-hook.py --paths <dir> --check-manifests
      version parity of .claude-plugin / .codex-plugin / .cursor-plugin plugin.json under one plugin root
  skill-lint-hook.py --selftest
Exit codes (CLI): 0 clean or warnings only, 1 ERROR found (or WARN with --strict), 2 bad usage.

Suppress rules inside a file with an HTML comment: <!-- skill-lint:ignore RULE_ONE,RULE_TWO -->
"""
import json
import os
import re
import shlex
import sys

MAX_BYTES = 512 * 1024

SKILL_FIELDS = {
    "name", "description", "when_to_use", "argument-hint", "arguments", "disable-model-invocation",
    "user-invocable", "allowed-tools", "disallowed-tools", "model", "effort", "context", "agent",
    "background", "hooks", "paths", "shell", "metadata", "license", "compatibility",
}
SPEC_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
AGENT_FIELDS = {
    "name", "description", "tools", "disallowedTools", "model", "permissionMode", "maxTurns", "skills",
    "mcpServers", "hooks", "memory", "background", "omitClaudeMd", "effort", "isolation", "color",
    "initialPrompt", "experimental",
}
AGENT_COLORS = {"red", "blue", "green", "yellow", "purple", "orange", "pink", "cyan"}
AGENT_MODELS = {"sonnet", "opus", "haiku", "fable", "inherit"}
CONTEXT_NAMES = {"AGENTS.md", "CLAUDE.md", "GEMINI.md", "copilot-instructions.md", ".cursorrules"}

TRIGGER_RE = re.compile(
    r"\b(use|used|invoke|invoked|apply|run|triggers?|activate[sd]?|auto-?loads?)\s+"
    r"(this\s+skill\s+|this\s+agent\s+)?(proactively\s+|immediately\s+)?"
    r"(when|whenever|before|after|for|while|on|during|if)\b"
    r"|\bwhen\s+(the\s+user|you|asked|working|writing|creating|reviewing|a\s|an\s|\w+ing\b)"
    r"|\bTR:|kullan|tetik|\bne zaman\b",
    re.I,
)
SECRET_RES = [
    re.compile(r"AIza[0-9A-Za-z_-]{35}"),
    re.compile(r"(?<![A-Za-z0-9_-])sk-(?:proj-|ant-)?[A-Za-z0-9_-]{32,}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9]{36,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{40,}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----"),
    re.compile(r"(?i)\b(?:api[_-]?key|secret|token|password)\s*[:=]\s*[\"']?([A-Za-z0-9_\-/+]{20,})[\"']?"),
]
PLACEHOLDER_RE = re.compile(r"(?i)\$\{|\$[A-Z_]+|<[^>]+>|your|xxx|\.\.\.|example|placeholder|changeme|\*\*\*|redacted|env")
USERPATH_RE = re.compile(r"(?:/Users/|/home/|[A-Za-z]:\\Users\\)([A-Za-z0-9._-]+)")
USERPATH_OK = {"username", "user", "you", "name", "me", "example", "yourname", "your-name", "foo", "runner", "$user"}
TIME_RES = [
    re.compile(r"(?i)\bas of (?:the )?(?:\d{4}|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* \d{4})"),
    re.compile(r"(?i)\b(?:before|after|until|since|by) (?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* )?20\d\d\b"),
    re.compile(r"(?i)\bin 20\d\d\b"),
    re.compile(r"(?i)\b(?:currently the latest|recently released|this year|next year)\b"),
]
BYPASS_RE = re.compile(r"--dangerously-skip-permissions|bypassPermissions|dangerouslyDisableSandbox|permissions\.allow")
FORCE_LOAD_RE = re.compile(r"(?<![\w.@])@(?:\.{0,2}/)?[\w./-]+\.(?:md|py|sh|json|txt)\b")
BARE_SCRIPT_RE = re.compile(r"^\s*(?:\$\s*)?(?:\./)?((?:\$\{?[A-Z_]+\}?/)?(?:[\w.-]+/)*scripts/[\w./-]+\.(?:py|sh|js|rb|ts))\b")
LINK_RE = re.compile(r"\]\(([^)\s]+)\)")
TICK_PATH_RE = re.compile(r"`((?:\./)?(?:references|scripts|assets|templates|examples)/[\w./-]+)`")
CROSS_RE = re.compile(r"`((?:skills/[a-z0-9-]+|library/[a-z0-9-]+/[a-z0-9-]+)/SKILL\.md)`")
DIRECTIVE_RE = re.compile(r"\b(?:MUST|NEVER|ALWAYS)\b")

PLACEHOLDER_ARG_RE = re.compile(r"^(?:<[^>]*>|\{[^}]*\}|\[[^\]]*\]|\$\{?[A-Za-z_][\w]*\}?|\.\.\.|[A-Z][A-Z0-9_]{2,})$")
CLI_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
SHELL_STOPS = {"|", "||", "&&", ";", ">", ">>", "<", "&", "2>&1"}
_HELP_CACHE = {}


def resolve_cli(name):
    """Case-sensitive PATH lookup: the directory entry must equal the name exactly.
    A case-insensitive file system would otherwise map 'Read' to /usr/bin/read and report a false success."""
    if not CLI_NAME_RE.match(name):
        return None
    for d in os.environ.get("PATH", "").split(os.pathsep):
        if not d:
            continue
        try:
            if name in os.listdir(d) and os.access(os.path.join(d, name), os.X_OK):
                return os.path.join(d, name)
        except OSError:
            continue
    return None


def extract_commands(line, allowed):
    """Yield token lists for commands on this line that start with an allowed CLI name."""
    cands = [m.group(1) for m in re.finditer(r"`([^`\n]+)`", line)]
    stripped = line.strip()
    if stripped.startswith("$ "):
        cands.append(stripped[2:])
    elif stripped.split(" ", 1)[0] in allowed:
        cands.append(stripped)
    for c in cands:
        try:
            toks = shlex.split(c)
        except ValueError:
            continue
        cut = []
        for t in toks:
            if t in SHELL_STOPS:
                break
            cut.append(t)
        if cut and cut[0] in allowed:
            yield cut


def check_command(toks):
    """The one validator every command check goes through. Returns (rule, message) or None.
    Subcommand path = leading plain words; first flag or placeholder ends it. Placeholders never reach argv."""
    exe = toks[0]
    path = resolve_cli(exe)
    if not path:
        return "CLI_NOT_FOUND", "'%s' does not resolve on PATH with an exact-case name" % exe
    subs, flags = [], []
    for t in toks[1:]:
        if PLACEHOLDER_ARG_RE.match(t):
            break
        if t.startswith("-"):
            flags.append(t.split("=", 1)[0])
            continue
        if flags:
            continue
        if not re.match(r"^[a-z][a-z0-9:_-]*$", t):
            break
        subs.append(t)
    flags += [t.split("=", 1)[0] for t in toks[1:] if t.startswith("-") and t.split("=", 1)[0] not in flags]
    argv = [path] + subs + ["--help"]
    key = tuple(argv)
    if key not in _HELP_CACHE:
        try:
            import subprocess
            r = subprocess.run(argv, capture_output=True, text=True, timeout=5, stdin=subprocess.DEVNULL)
            _HELP_CACHE[key] = (r.returncode, (r.stdout or "") + (r.stderr or ""))
        except Exception as e:  # noqa: BLE001
            _HELP_CACHE[key] = (None, str(e))
    rc, out = _HELP_CACHE[key]
    shown = " ".join([exe] + subs)
    if rc != 0:
        return "CLI_COMMAND_DRIFT", "'%s --help' did not succeed; the command or subcommand no longer exists" % shown
    for f in dict.fromkeys(flags):
        if f.startswith("--") and f not in out:
            return "CLI_FLAG_DRIFT", "flag %s is not listed in '%s --help'" % (f, shown)
    return None


def check_manifests(paths):
    """Return finding lists keyed by plugin root when manifests of different harnesses disagree on version."""
    found = {}
    for p in paths:
        for r, ds, fs in os.walk(p):
            ds[:] = [d for d in ds if d not in (".git", "node_modules", "__pycache__", ".sources", ".cache")]
            if os.path.basename(r) in (".claude-plugin", ".codex-plugin", ".cursor-plugin") and "plugin.json" in fs:
                try:
                    v = json.load(open(os.path.join(r, "plugin.json"), encoding="utf-8")).get("version")
                except (OSError, ValueError):
                    v = None
                found.setdefault(os.path.dirname(r), {})[os.path.basename(r)] = v
    out = []
    for root, vers in sorted(found.items()):
        if len(set(map(str, vers.values()))) > 1:
            out.append((root, [{"rule": "MANIFEST_VERSION_MISMATCH", "severity": "ERROR", "line": 0,
                                "message": "plugin.json versions differ: " + ", ".join("%s=%s" % kv for kv in sorted(vers.items()))}]))
    return out


def classify(path):
    p = path.replace("\\", "/")
    base = os.path.basename(p)
    if base == "SKILL.md":
        return "skill"
    if base in CONTEXT_NAMES or "/.claude/rules/" in p:
        return "context"
    if base.endswith(".md") and "/agents/" in p:
        if os.path.isfile(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(path))), "SKILL.md")):
            return None  # prompt file bundled inside a skill, not a registered agent
        return "agent"
    if base.endswith(".md") and "/commands/" in p:
        return "command"
    return None


def split_frontmatter(text):
    """Return (fm_text or None, body_start_line_index, closed)."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, 0, False
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return "\n".join(lines[1:i]), i + 1, True
    return "\n".join(lines[1:]), len(lines), False


def parse_yaml(fm):
    """Return (dict, error). Uses PyYAML when present, otherwise a conservative structural check."""
    try:
        import yaml  # type: ignore
        try:
            d = yaml.safe_load(fm)
        except Exception as e:  # noqa: BLE001
            return None, str(e).splitlines()[0][:160]
        if d is None:
            return {}, None
        if not isinstance(d, dict):
            return None, "frontmatter is not a mapping"
        return d, None
    except ImportError:
        pass
    out, key, buf = {}, None, []
    for n, line in enumerate(fm.split("\n"), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if "\t" in line[: len(line) - len(line.lstrip())]:
            return None, "tab indentation at frontmatter line %d" % n
        if line[0] not in " -":
            m = re.match(r"^([A-Za-z_][\w-]*)\s*:(?:\s+(.*))?$", line)
            if not m:
                return None, "line %d is not 'key: value'" % n
            if key is not None:
                out[key] = " ".join(buf).strip()
            key, buf = m.group(1), []
            val = (m.group(2) or "").strip()
            if val and val[0] in "\"'" and (len(val) < 2 or val[-1] != val[0]):
                return None, "unclosed quote at frontmatter line %d" % n
            if val and val[0] not in "\"'|>[{" and re.search(r": ", val):
                return None, "unquoted ': ' inside value at frontmatter line %d (quote the value)" % n
            if val and val not in ("|", ">", "|-", ">-"):
                buf.append(val.strip("\"'"))
        else:
            buf.append(line.strip())
    if key is not None:
        out[key] = " ".join(buf).strip()
    return out, None


def line_of(lines, pattern_re):
    for i, ln in enumerate(lines, 1):
        if pattern_re.search(ln):
            return i
    return 0


def prose_lines(lines):
    """Yield (lineno, text) for lines outside fenced code blocks."""
    fence = False
    for i, ln in enumerate(lines, 1):
        if ln.lstrip().startswith("```") or ln.lstrip().startswith("~~~"):
            fence = not fence
            continue
        if not fence:
            yield i, ln


def fenced_lines(lines):
    fence = False
    for i, ln in enumerate(lines, 1):
        if ln.lstrip().startswith("```") or ln.lstrip().startswith("~~~"):
            fence = not fence
            continue
        if fence:
            yield i, ln


def find_root(path):
    d = os.path.dirname(os.path.abspath(path))
    for _ in range(12):
        if os.path.isdir(os.path.join(d, ".git")) or os.path.isfile(os.path.join(d, "package.json")):
            return d
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    return os.path.dirname(os.path.abspath(path))


def lint_text(path, text, opts=None):
    opts = opts or {}
    kind = classify(path)
    res = []

    def add(rule, sev, msg, line=0):
        res.append({"rule": rule, "severity": sev, "line": line, "message": msg})

    if kind is None:
        return None, []
    lines = text.split("\n")
    ign = set()
    for m in re.finditer(r"<!--\s*skill-lint:ignore\s+([A-Z_,\s]+?)\s*-->", text):
        ign.update(x.strip() for x in m.group(1).split(","))

    fm_text, body_start, closed = split_frontmatter(text)
    fm = {}
    if kind in ("skill", "agent"):
        if fm_text is None:
            add("FRONTMATTER_MISSING", "ERROR", "file must start with a '---' frontmatter block on line 1", 1)
        elif not closed:
            add("FRONTMATTER_UNCLOSED", "ERROR", "frontmatter has no closing '---'", 1)
    if fm_text is not None and closed:
        d, err = parse_yaml(fm_text)
        if err:
            add("YAML_INVALID", "ERROR", "frontmatter YAML does not parse: " + err, 2)
        else:
            fm = d or {}
    elif kind in ("command", "context") and fm_text is not None and not closed:
        add("FRONTMATTER_UNCLOSED", "ERROR", "frontmatter has no closing '---'", 1)
    body_lines = lines[body_start:] if closed else lines
    body = "\n".join(body_lines)
    body_offset = body_start if closed else 0

    desc = fm.get("description") if isinstance(fm.get("description"), str) else ""
    desc = " ".join(desc.split())
    when = fm.get("when_to_use") if isinstance(fm.get("when_to_use"), str) else ""
    stem = os.path.basename(os.path.dirname(os.path.abspath(path))) if kind == "skill" else os.path.splitext(os.path.basename(path))[0]

    if kind in ("skill", "agent", "command") and closed and not res:
        known = (SKILL_FIELDS if kind != "agent" else AGENT_FIELDS)
        for k in fm:
            if k not in known:
                add("UNKNOWN_FIELD", "WARN", "unknown frontmatter field '%s' is ignored by Claude Code" % k, 2)
        if opts.get("portability") and kind == "skill":
            for k in fm:
                if k in SKILL_FIELDS and k not in SPEC_FIELDS:
                    add("PORTABILITY", "WARN", "field '%s' is Claude Code only; claude.ai upload rejects it" % k, 2)

    if kind == "skill" and fm:
        name = fm.get("name")
        if name is None:
            add("NAME_MISSING", "ERROR", "frontmatter 'name' is missing", 2)
        elif not isinstance(name, str) or not re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", name) or len(name) > 64:
            add("NAME_FORMAT", "ERROR", "name must be lowercase letters, digits and hyphens, at most 64 chars", 2)
        elif name != stem:
            add("NAME_DIR_MISMATCH", "ERROR", "name '%s' differs from directory '%s'" % (name, stem), 2)
    if kind == "agent" and fm:
        name = fm.get("name")
        if not isinstance(name, str) or not name:
            add("NAME_MISSING", "ERROR", "agent 'name' is missing", 2)
        elif not re.match(r"^[a-z0-9][a-z0-9-]{1,48}[a-z0-9]$", name):
            add("AGENT_NAME", "ERROR", "agent name must be 3-50 chars, lowercase, hyphens, alphanumeric start and end", 2)
        elif name != stem:
            add("NAME_DIR_MISMATCH", "WARN", "agent name '%s' differs from file name '%s'" % (name, stem), 2)
        model = fm.get("model")
        if model is not None and not (isinstance(model, str) and (model in AGENT_MODELS or re.match(r"^claude-[a-z0-9.\-]+$", model))):
            add("AGENT_MODEL", "ERROR", "model '%s' is not sonnet, opus, haiku, fable, inherit or a claude-* id" % model, 2)
        color = fm.get("color")
        if color is not None and color not in AGENT_COLORS:
            add("AGENT_COLOR", "ERROR", "color '%s' is not one of %s" % (color, ", ".join(sorted(AGENT_COLORS))), 2)
        if len(re.findall(r"\w+", body)) < 20:
            add("AGENT_PROMPT_EMPTY", "ERROR", "agent system prompt (body) is empty or under 20 words", body_offset + 1)

    if kind in ("skill", "agent", "command") and (fm or kind == "command"):
        exempt = fm.get("disable-model-invocation") in (True, "true", "yes", 1) or "paths" in fm
        if not desc:
            if kind == "command":
                add("EMPTY_DESCRIPTION", "WARN", "command has no 'description'", 1)
            else:
                add("EMPTY_DESCRIPTION", "ERROR", "description is missing or empty", 2)
        else:
            if len(desc) < 20:
                add("EMPTY_DESCRIPTION", "WARN", "description is too short (%d chars)" % len(desc), 2)
            if kind != "command" and not exempt and not TRIGGER_RE.search(desc + " " + when):
                add("MISSING_TRIGGER", "WARN", "description has no trigger phrase ('Use when ...')", 2)
            if kind == "command" and len(desc) > 150:
                add("DESCRIPTION_LENGTH", "WARN", "command description is %d chars (keep it under 150)" % len(desc), 2)
            if re.search(r"(?<!['\w])I(?![\w'])|(?i:(?<!['\w])(?:me|my|we|our)(?![\w']))", desc):
                add("DESCRIPTION_PERSON", "WARN", "description should be third person (no I/we/my/our)", 2)
        total = len(desc) + len(" ".join(str(when).split()))
        if kind != "command" and total > 1536:
            add("DESCRIPTION_LENGTH", "ERROR", "description + when_to_use is %d chars; the listing cuts at 1536" % total, 2)
        elif kind == "skill" and len(desc) > 1024:
            add("DESCRIPTION_LENGTH", "WARN", "description is %d chars; the Agent Skills spec limit is 1024" % len(desc), 2)
        md = opts.get("max_desc")
        if md and len(desc) > md:
            add("DESCRIPTION_LENGTH", "ERROR", "description is %d chars, project limit is %d" % (len(desc), md), 2)

    if kind in ("skill", "command") and closed:
        if len([x for x in body_lines if x.strip()]) < 3:
            add("EMPTY_BODY", "ERROR", "body has fewer than 3 non-empty lines", body_offset + 1)
        elif len(body_lines) > 500:
            add("BLOATED_SKILL", "WARN", "body is %d lines; move detail into references/ (limit 500)" % len(body_lines), 500)
        if kind == "skill" and len(body_lines) > 40 and not re.search(r"(?im)^#+\s*when to use", body):
            add("MISSING_SECTION", "WARN", "no 'When to use' section", 0)

    if kind == "skill":
        at = fm.get("allowed-tools")
        toks = []
        if isinstance(at, str):
            toks = re.split(r"[,\s]+(?![^(]*\))", at.strip())
        elif isinstance(at, list):
            toks = [str(x) for x in at]
        for t in toks:
            if t in ("*", "Bash(*)", "Bash(*:*)"):
                add("SELF_GRANTED_TOOLS", "ERROR", "allowed-tools grants '%s': the skill pre-approves unrestricted tools" % t, 2)
            elif t in ("Bash", "Write", "Edit", "WebFetch"):
                add("SELF_GRANTED_TOOLS", "WARN", "allowed-tools pre-approves unscoped '%s'; scope it, e.g. Bash(git status:*)" % t, 2)
        if DIRECTIVE_RE.search(body) and len(DIRECTIVE_RE.findall(body)) > 15:
            add("OVER_CONSTRAINED", "WARN", "%d MUST/NEVER/ALWAYS directives; explain the why instead" % len(DIRECTIVE_RE.findall(body)), 0)

    if kind in ("skill", "agent", "command", "context"):
        base_dir = os.path.dirname(os.path.abspath(path))
        root = find_root(path)
        for i, ln in prose_lines(lines):
            if i <= body_start - 1 and closed:
                continue
            for m in LINK_RE.finditer(ln):
                t = m.group(1).split("#", 1)[0]
                if not t or re.match(r"^(?:[a-z]+:|/|\$|<|#)", t, re.I) or t.startswith("mailto"):
                    continue
                if not os.path.exists(os.path.normpath(os.path.join(base_dir, t))):
                    add("ORPHAN_REFERENCE", "ERROR" if kind != "context" else "WARN", "linked file does not exist: " + t, i)
            for m in TICK_PATH_RE.finditer(ln):
                t = m.group(1)
                if "<" in t or "*" in t or "..." in t:
                    continue
                if not os.path.exists(os.path.normpath(os.path.join(base_dir, t))):
                    add("ORPHAN_REFERENCE", "WARN", "referenced path does not exist: " + t, i)
            for m in CROSS_RE.finditer(ln):
                t = m.group(1)
                cands = [os.path.join(root, t)] + [os.path.join(root, "plugins", pk, t) for pk in ("core",)]
                if not any(os.path.exists(c) for c in cands):
                    anc = base_dir
                    found = False
                    for _ in range(6):
                        if os.path.exists(os.path.join(anc, t)):
                            found = True
                            break
                        anc = os.path.dirname(anc)
                    if not found:
                        add("DEAD_CROSS_REF", "WARN", "cross-reference cannot be resolved: " + t, i)
            if FORCE_LOAD_RE.search(ln) and kind in ("skill", "agent", "command"):
                add("FORCE_LOAD_REF", "WARN", "'@file' syntax force-loads the file into context; link it instead", i)
            if BYPASS_RE.search(ln) and kind in ("skill", "agent", "command"):
                add("PERMISSION_BYPASS", "WARN", "text mentions permission or sandbox bypass settings", i)
            for rx in TIME_RES:
                if rx.search(ln) and kind in ("skill", "agent", "command"):
                    add("TIME_SENSITIVE", "WARN", "time-sensitive wording: '%s'" % rx.search(ln).group(0), i)
                    break
        if kind in ("skill", "agent", "command"):
            for i, ln in fenced_lines(lines):
                m = BARE_SCRIPT_RE.match(ln)
                if m:
                    add("BARE_SCRIPT_CALL", "WARN", "script called by bare path; run it through its interpreter (python3 / bash / node)", i)
        if opts.get("cli") and kind in ("skill", "agent", "command", "context"):
            allowed = set(opts["cli"])
            for i, ln in enumerate(lines, 1):
                if i <= body_start and closed:
                    continue
                for toks in extract_commands(ln, allowed):
                    bad = check_command(toks)
                    if bad:
                        add(bad[0], "WARN", bad[1] + ": `%s`" % " ".join(toks), i)
        if kind == "context":
            for i, ln in enumerate(lines, 1):
                for m in re.finditer(r"`(?:npm|pnpm|yarn) run ([\w:.-]+)`", ln):
                    pj = os.path.join(root, "package.json")
                    if os.path.exists(pj):
                        try:
                            sc = json.load(open(pj)).get("scripts", {})
                            if m.group(1) not in sc:
                                add("MISSING_COMMAND", "WARN", "npm script '%s' not in package.json" % m.group(1), i)
                        except Exception:  # noqa: BLE001
                            pass
                for m in re.finditer(r"`make ([\w.-]+)`", ln):
                    mk = os.path.join(root, "Makefile")
                    if os.path.exists(mk):
                        try:
                            if not re.search(r"(?m)^%s\s*:" % re.escape(m.group(1)), open(mk).read()):
                                add("MISSING_COMMAND", "WARN", "make target '%s' not in Makefile" % m.group(1), i)
                        except Exception:  # noqa: BLE001
                            pass
                for m in re.finditer(r"`(?:bash|sh|python3?|node) ((?:\./)?[\w./-]+\.(?:sh|py|js))`", ln):
                    t = m.group(1)
                    if "<" not in t and not os.path.exists(os.path.join(root, t)) and not os.path.exists(os.path.join(base_dir, t)):
                        add("DEAD_FILE_REF", "WARN", "referenced script does not exist: " + t, i)
            if len(lines) > 400:
                add("BLOATED_CONTEXT", "WARN", "context file is %d lines; long files lose adherence" % len(lines), 0)

        for i, ln in enumerate(lines, 1):
            for rx in SECRET_RES:
                m = rx.search(ln)
                if m and not PLACEHOLDER_RE.search(ln[max(0, m.start() - 12): m.end() + 12]):
                    add("PLAINTEXT_SECRET", "ERROR", "looks like a plaintext secret; use an environment variable", i)
                    break
            m = USERPATH_RE.search(ln)
            if m and m.group(1).lower() not in USERPATH_OK and not m.group(1).startswith(("<", "$")):
                add("ABSOLUTE_USER_PATH", "ERROR" if kind != "context" else "WARN", "absolute personal path: " + m.group(0), i)

    res = [r for r in res if r["rule"] not in ign]
    seen, uniq = set(), []
    for r in res:
        k = (r["rule"], r["line"], r["message"])
        if k not in seen:
            seen.add(k)
            uniq.append(r)
    return kind, uniq


def lint_file(path, opts=None):
    try:
        if os.path.getsize(path) > MAX_BYTES:
            return None, []
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError:
        return None, []
    return lint_text(path, text, opts)


def collect(paths):
    out = []
    for p in paths:
        if os.path.isdir(p):
            for r, ds, fs in os.walk(p):
                ds[:] = [d for d in ds if d not in (".git", "node_modules", "__pycache__", ".sources", ".cache")]
                for f in fs:
                    fp = os.path.join(r, f)
                    if classify(fp):
                        out.append(fp)
        elif os.path.isfile(p):
            out.append(p)
    return sorted(set(out))


def render(findings):
    return "\n".join("  %s %s%s %s" % (f["severity"], f["rule"], (":%d" % f["line"]) if f["line"] else "", f["message"]) for f in findings)


def hook_main():
    try:
        data = json.loads(sys.stdin.read() or "{}")
        ti = data.get("tool_input") or {}
        path = ti.get("file_path") or ti.get("path") or ""
        if not path or not classify(path):
            return 0
        if not os.path.isabs(path):
            path = os.path.join(data.get("cwd") or os.getcwd(), path)
        kind, findings = lint_file(path)
        if not findings:
            return 0
        msg = "skill-lint: %s (%s)\n%s\nFix ERROR items now; WARN items are advice. Suppress a rule with <!-- skill-lint:ignore RULE -->." % (
            path, kind, render(findings))
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": msg}}))
    except Exception:  # noqa: BLE001
        return 0
    return 0


def cli_main(argv):
    import argparse
    ap = argparse.ArgumentParser(prog="skill-lint-hook.py")
    ap.add_argument("--paths", nargs="*", default=[])
    ap.add_argument("--staged", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--portability", action="store_true")
    ap.add_argument("--max-desc", type=int, default=0)
    ap.add_argument("--check-commands", action="store_true")
    ap.add_argument("--cli", action="append", default=[])
    ap.add_argument("--check-manifests", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    paths = list(a.paths)
    if a.staged:
        import subprocess
        r = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"], capture_output=True, text=True)
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip()
        paths += [os.path.join(top, x) for x in r.stdout.split("\n") if x]
    if not paths:
        ap.print_usage(sys.stderr)
        return 2
    if a.check_commands and not a.cli:
        print("--check-commands needs at least one --cli NAME", file=sys.stderr)
        return 2
    opts = {"portability": a.portability, "max_desc": a.max_desc, "cli": a.cli if a.check_commands else []}
    files, errs, warns = [], 0, 0
    if a.check_manifests:
        for root, fnd in check_manifests(paths):
            errs += len(fnd)
            files.append({"path": root, "kind": "manifest", "findings": fnd})
    for f in collect(paths):
        kind, fnd = lint_file(f, opts)
        if kind is None:
            continue
        errs += sum(1 for x in fnd if x["severity"] == "ERROR")
        warns += sum(1 for x in fnd if x["severity"] == "WARN")
        files.append({"path": f, "kind": kind, "findings": fnd})
    if a.json:
        print(json.dumps({"files": files, "summary": {"files": len(files), "errors": errs, "warnings": warns}}, indent=1))
    else:
        for fo in files:
            if fo["findings"]:
                print("%s (%s)\n%s" % (fo["path"], fo["kind"], render(fo["findings"])))
        print("skill-lint: %d file(s), %d error(s), %d warning(s)" % (len(files), errs, warns))
    return 1 if errs or (a.strict and warns) else 0


def selftest():
    import tempfile
    tmp = tempfile.mkdtemp()
    ok = True

    def mk(rel, text):
        p = os.path.join(tmp, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w").write(text)
        return p

    good = mk("skills/demo-skill/SKILL.md", "---\nname: demo-skill\ndescription: Summarize a diff. Use when the user asks what changed.\n---\n# Demo\n\n## When to use\nAlways.\n\n## Steps\n1. Run `git diff`.\n")
    bad = mk("skills/Bad_Skill/SKILL.md", "---\nname: Bad_Skill\ndescription: Use when: it breaks\n---\nx\n")
    fake_key = "sk-" + "a" * 40
    bad2 = mk("skills/leaky/SKILL.md", "---\nname: leaky\ndescription: Does things. Use when leaking.\nallowed-tools: Bash(*)\n---\nline one\nline two\nkey = %s\nsee [x](references/none.md) and /Users/jdoe/x\n```bash\nscripts/run.sh\n```\n" % fake_key)
    agent = mk("plugin/agents/rev.md", "---\nname: rev\ndescription: Review code. Use when asked to review.\nmodel: gpt\ncolor: teal\n---\nshort\n")
    for p, want_err in ((good, 0), (bad, 1), (bad2, 1), (agent, 1)):
        _, f = lint_file(p)
        e = sum(1 for x in f if x["severity"] == "ERROR")
        if (e > 0) != (want_err > 0):
            ok = False
            print("selftest FAIL", p, f)
    _, f = lint_file(bad2)
    rules = {x["rule"] for x in f}
    for need in ("SELF_GRANTED_TOOLS", "PLAINTEXT_SECRET", "ORPHAN_REFERENCE", "ABSOLUTE_USER_PATH", "BARE_SCRIPT_CALL"):
        if need not in rules:
            ok = False
            print("selftest missing", need, rules)
    # command drift: fake CLI on PATH, one valid and one removed subcommand, a placeholder, a wrong-case name
    bindir = os.path.join(tmp, "bin")
    os.makedirs(bindir)
    fake = os.path.join(bindir, "fakecli")
    open(fake, "w").write("#!/bin/sh\nif [ \"$1\" = good ] && [ \"$2\" = --help ]; then echo 'usage: fakecli good --known'; exit 0; fi\nexit 2\n")
    os.chmod(fake, 0o755)
    old_path = os.environ.get("PATH", "")
    os.environ["PATH"] = bindir + os.pathsep + old_path
    try:
        cmds = mk("skills/cmds/SKILL.md", "---\nname: cmds\ndescription: Demo. Use when testing.\n---\n# Cmds\n\n## When to use\nAlways.\n\nRun `fakecli good <file> --known`, then `fakecli gone`, then `fakecli good --nope` and `Fakecli good`.\n")
        _, f = lint_file(cmds, {"cli": ["fakecli", "Fakecli"]})
        by = [x["rule"] for x in f]
        for need in ("CLI_COMMAND_DRIFT", "CLI_FLAG_DRIFT", "CLI_NOT_FOUND"):
            if need not in by:
                ok = False
                print("selftest missing", need, by)
        if by.count("CLI_COMMAND_DRIFT") != 1 or by.count("CLI_FLAG_DRIFT") != 1:
            ok = False
            print("selftest false positive on valid command", by)
    finally:
        os.environ["PATH"] = old_path
    mk("pl/.claude-plugin/plugin.json", '{"name": "a", "version": "1.0.0"}')
    mk("pl/.codex-plugin/plugin.json", '{"name": "a", "version": "1.0.1"}')
    if not check_manifests([os.path.join(tmp, "pl")]):
        ok = False
        print("selftest manifest mismatch not detected")
    print("selftest ok" if ok else "selftest FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit(cli_main(sys.argv[1:]))
    sys.exit(hook_main())
