#!/usr/bin/env python3
"""Deterministic lint for skill, subagent and command files. Standard library only.

Usage:
    python3 scripts/skill_lint.py <path>          # skill dir, SKILL.md, agent .md or command .md
    python3 scripts/skill_lint.py --kind agent agents/reviewer.md
    python3 scripts/skill_lint.py --registered <skill dir>   # apply the 200 char listing budget

Kinds are auto-detected: SKILL.md or a directory containing it = skill; a file under an
`agents/` folder = agent; a file under `commands/` = command. Override with --kind.

Output: one line per finding, FAIL / WARN / ok. Exit code 0 when no FAIL, 1 otherwise.
Checks are structural. They cannot tell whether a description triggers well or whether the
instructions work: measure that with the skill-eval-loop method.
"""

import argparse
import re
import sys
from pathlib import Path

SKILL_KEYS = {
    "name", "description", "when_to_use", "argument-hint", "arguments", "disable-model-invocation",
    "user-invocable", "allowed-tools", "disallowed-tools", "model", "effort", "context", "agent",
    "background", "hooks", "paths", "shell", "metadata", "license", "compatibility", "version",
}
AGENT_KEYS = {
    "name", "description", "tools", "disallowedTools", "model", "permissionMode", "maxTurns", "skills",
    "mcpServers", "hooks", "memory", "background", "omitClaudeMd", "effort", "isolation", "color",
    "initialPrompt", "experimental",
}
COMMAND_KEYS = SKILL_KEYS - {"name", "paths"}
COLORS = {"red", "blue", "green", "yellow", "purple", "orange", "pink", "cyan"}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SECRET_RE = re.compile(
    r"(sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)"
)
PATH_RE = re.compile(r"(/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|C:\\Users\\)")
PLACEHOLDER_RE = re.compile(r"\b(TODO|FIXME|XXX|lorem ipsum)\b|\[(?:TBD|INSERT[^\]]*)\]", re.I)
# remote-code-to-shell pattern, assembled so this file does not contain the literal form
PIPE_SHELL_RE = re.compile(r"(?:cur" r"l|wg" r"et)[^\n|]*\|\s*(?:sudo\s+)?(?:ba)?sh\b")


def split_frontmatter(text: str):
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, text
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return lines[1:i], "\n".join(lines[i + 1:])
    return None, text


def parse_simple_yaml(lines: list[str]) -> dict:
    """Top-level keys only; folded (>, |) and indented continuation lines are joined."""
    out: dict = {}
    key = None
    for line in lines:
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m and not line.startswith((" ", "\t")):
            key = m.group(1)
            val = m.group(2).strip()
            out[key] = "" if val in (">", "|", ">-", "|-") else val.strip('"').strip("'")
        elif key is not None and (line.startswith((" ", "\t")) or not line.strip()):
            if isinstance(out[key], str):
                out[key] = (out[key] + " " + line.strip()).strip()
    return out


class Report:
    def __init__(self):
        self.rows: list[tuple[str, str]] = []

    def fail(self, msg):
        self.rows.append(("FAIL", msg))

    def warn(self, msg):
        self.rows.append(("WARN", msg))

    def ok(self, msg):
        self.rows.append(("ok", msg))

    @property
    def failed(self):
        return any(k == "FAIL" for k, _ in self.rows)


def detect_kind(p: Path) -> str:
    if p.is_dir() or p.name == "SKILL.md":
        return "skill"
    if "agents" in p.parts:
        return "agent"
    if "commands" in p.parts:
        return "command"
    return "skill"


def lint(path: Path, kind: str, registered: bool) -> Report:
    r = Report()
    skill_dir = None
    path = path.resolve()
    if path.is_dir():
        skill_dir = path
        path = path / "SKILL.md"
    elif path.name == "SKILL.md":
        skill_dir = path.parent
    if not path.is_file():
        r.fail(f"file not found: {path}")
        return r
    text = path.read_text(encoding="utf-8", errors="replace")
    fm_lines, body = split_frontmatter(text)
    if fm_lines is None:
        r.fail("frontmatter missing: the first line must be `---` and a closing `---` must follow")
        fm = {}
    else:
        fm = parse_simple_yaml(fm_lines)
        # always, with or without PyYAML: ': ' breaks the parse, ' #' parses but silently cuts the value
        unquoted = False
        for line in fm_lines:
            m = re.match(r"^([A-Za-z_][\w-]*):\s+([^\"'>|\[{&*!%@`].*)$", line)
            if m and (": " in m.group(2) or " #" in m.group(2)):
                unquoted = True
                r.fail(f"frontmatter key '{m.group(1)}' is unquoted but contains ': ' or ' #': YAML fails or drops the rest as a comment; wrap the value in double quotes")
        try:  # full YAML check when available
            import yaml  # type: ignore

            data = yaml.safe_load("\n".join(fm_lines))
            if not isinstance(data, dict):
                r.fail("frontmatter is not a YAML mapping")
            else:
                fm = {k: ("" if v is None else v) for k, v in data.items()}
        except ImportError:
            pass
        except Exception as e:  # noqa: BLE001
            if not unquoted:
                r.fail(f"frontmatter YAML does not parse: {str(e).splitlines()[0]} (Claude Code would load the skill with no fields)")
        compat = str(fm.get("compatibility", "") or "")
        if len(compat) > 500:
            r.fail(f"compatibility is {len(compat)} characters (spec limit 500)")

    known = {"skill": SKILL_KEYS, "agent": AGENT_KEYS, "command": COMMAND_KEYS}[kind]
    for k in fm:
        if k not in known:
            r.warn(f"unrecognized frontmatter key '{k}' (ignored silently by Claude Code; check spelling and hyphens)")

    name = str(fm.get("name", "") or "")
    if kind in ("skill", "agent"):
        if not name:
            (r.fail if kind == "agent" else r.warn)("missing `name`")
        elif kind == "skill":
            if not NAME_RE.match(name) or len(name) > 64:
                r.fail(f"name '{name}' must be lowercase letters, digits, single hyphens, at most 64 characters")
            if skill_dir and name != skill_dir.name:
                r.fail(f"name '{name}' differs from directory '{skill_dir.name}'")
            if name.lower() == "synced":
                r.fail("'synced' is a reserved skill name")
            if re.search(r"claude|anthropic", name):
                r.warn("name contains 'claude' or 'anthropic': rejected by some distribution paths; prefer a prefix such as 'cc-'")
        else:
            if not re.match(r"^[a-z0-9][a-z0-9-]{1,48}[a-z0-9]$", name):
                r.fail(f"agent name '{name}' must be 3-50 characters: lowercase letters, digits, hyphens, alphanumeric at both ends")
            if ":" in name:
                r.fail("agent name must not contain ':' (reserved for plugin scope)")

    desc = str(fm.get("description", "") or "")
    when = str(fm.get("when_to_use", "") or "")
    if kind == "command":
        if not desc:
            r.warn("command has no `description` (the first line of the body is used)")
        elif len(desc) > 150:
            r.warn(f"command description is {len(desc)} characters (keep at most 150)")
        if "disable-model-invocation" not in fm:
            r.warn("command without `disable-model-invocation: true` stays visible to the model and costs listing budget")
    else:
        if not desc:
            r.fail("missing `description` (the model cannot decide when to use this)")
        else:
            total = len(desc) + len(when)
            if len(desc) > 1024 and kind == "skill":
                r.fail(f"description is {len(desc)} characters (portable limit 1024)")
            if total > 1536:
                r.fail(f"description + when_to_use is {total} characters; the listing truncates at 1,536")
            if registered and total > 200:
                r.fail(f"registered skill/agent description is {total} characters (budget 200)")
            if not registered and len(desc) > 300 and total <= 1536:
                r.warn(f"description is {len(desc)} characters; front-load the key use case, long ones are truncated in crowded listings")
            if kind == "skill" and not re.search(r"\b(use when|use this|use for|when|if)\b", desc + " " + when, re.I) and "TR:" not in desc:
                r.warn("description has no trigger condition (when to use); it should say when, not only what")
            if re.search(r"\b(step 1|first,? .* then|then .* then)\b", desc, re.I):
                r.warn("description summarizes the workflow; list trigger conditions instead (the model may follow the summary and skip the body)")
            if re.search(r"\b(I can|I will|you can use me)\b", desc):
                r.warn("description should be third person")

    if kind == "agent":
        color = str(fm.get("color", "") or "")
        if color and color not in COLORS:
            r.fail(f"color '{color}' is not one of {sorted(COLORS)}")
        model = str(fm.get("model", "") or "")
        if model and model not in {"sonnet", "opus", "haiku", "fable", "inherit"} and not model.startswith("claude-"):
            r.warn(f"model '{model}' is not an alias or a full model id")
        if len(body) < 200:
            r.warn("agent body (system prompt) is very short: add role, process, output format, stop condition")
        if len(body) > 10000:
            r.warn("agent system prompt is over 10,000 characters")
        for need in ("output", "when"):
            if need not in body.lower():
                r.warn(f"agent body never mentions '{need}': define the output format and when it is invoked")

    lines = text.count("\n") + 1
    if lines > 500:
        r.fail(f"{lines} lines (limit 500): move detail into references/")
    elif lines > 400:
        r.warn(f"{lines} lines, approaching the 500 line limit")
    if kind == "skill":
        for h in ("when to use", "steps", "verification"):
            if not re.search(rf"^#+\s*{h}", body, re.I | re.M):
                r.warn(f"no '{h}' section heading")

    if SECRET_RE.search(text):
        r.fail("possible secret or private key in the text")
    if PATH_RE.search(text):
        r.fail("personal absolute path found (/Users/..., /home/...); use repo-relative or placeholder paths")
    if PLACEHOLDER_RE.search(body):
        r.warn("unfinished placeholder (TODO / TBD / INSERT) in the body")
    if PIPE_SHELL_RE.search(text):
        r.fail("remote download piped into a shell found")

    if skill_dir:
        for m in re.finditer(r"\]\(((?!https?://|#|mailto:)[^)\s]+)\)", text):
            target = m.group(1).split("#")[0]
            if target and not (skill_dir / target).exists():
                r.fail(f"broken relative link: {target}")
        for m in re.finditer(r"`((?:references|scripts|assets)/[A-Za-z0-9_./-]+)`", text):
            if not (skill_dir / m.group(1)).exists():
                r.warn(f"mentioned file does not exist: {m.group(1)}")
        d = skill_dir / "scripts"
        if d.is_dir():
            for f in d.glob("*.py"):
                try:
                    compile(f.read_text(encoding="utf-8"), str(f), "exec")
                except SyntaxError as e:
                    r.fail(f"{f.relative_to(skill_dir)} does not compile: {e.msg} (line {e.lineno})")
        refs = skill_dir / "references"
        if refs.is_dir():
            for f in refs.glob("*.md"):
                t = f.read_text(encoding="utf-8", errors="replace")
                n = t.count("\n") + 1
                if n > 300 and not re.search(r"^#+\s*(table of )?contents", t, re.I | re.M):
                    r.warn(f"references/{f.name} has {n} lines and no contents section")
    if not r.failed and not any(k == "WARN" for k, _ in r.rows):
        r.ok("no findings")
    return r


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", type=Path)
    ap.add_argument("--kind", choices=["skill", "agent", "command"])
    ap.add_argument("--registered", action="store_true", help="always-listed skill or agent: 200 character description budget")
    a = ap.parse_args()
    kind = a.kind or detect_kind(a.path)
    rep = lint(a.path, kind, a.registered)
    for tag, msg in rep.rows:
        print(f"[{tag}] {msg}")
    return 1 if rep.failed else 0


if __name__ == "__main__":
    sys.exit(main())
