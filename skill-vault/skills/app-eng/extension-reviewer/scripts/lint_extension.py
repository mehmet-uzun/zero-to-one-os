#!/usr/bin/env python3
"""lint_extension.py: deterministic, read-only checks for a skill, agent, command, hook config, MCP config or plugin.

Detects the artifact type from the path and reports findings as LEVEL file:line rule message.
It covers only what a script can prove (frontmatter, names, lengths, dead links, absolute paths,
secret patterns, hook and MCP shape). Judgment (trigger quality, knowledge delta, overlap) is the
reviewer's job. The platform's own `claude plugin validate` stays the authority for manifests.

Usage:
    python3 lint_extension.py PATH [PATH ...] [--output text|json] [--strict]
    python3 lint_extension.py --self-test

PATH may be a skill directory or SKILL.md, an agent or command .md, a hook or MCP .json, or a
plugin directory (walked recursively). Never writes, never executes the artifact, no network.
Requires: python3 standard library. Exit codes: 0 no errors, 1 errors (or warnings with --strict), 2 bad invocation.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SECRETS = [("google-key", r"AIza[0-9A-Za-z_-]{35}"), ("openai-style-key", r"(?<![A-Za-z0-9_-])sk-[A-Za-z0-9_-]{32,}"),
           ("github-token", r"gh[pousr]_[A-Za-z0-9]{36,}"), ("slack-token", r"xox[baprs]-[A-Za-z0-9-]{20,}"),
           ("aws-key", r"AKIA[0-9A-Z]{16}"), ("private-key", r"-----BEGIN [A-Z ]*PRIVATE KEY-----")]
ABS_PATH = re.compile(r"(?<![A-Za-z0-9_.])(/Users/[A-Za-z0-9._-]+|/home/[A-Za-z0-9._-]+|C:\\Users\\)")
INVISIBLE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060\ufeff]")
HOOK_EVENTS = {"PreToolUse", "PostToolUse", "PostToolUseFailure", "UserPromptSubmit", "Stop", "SubagentStop", "SubagentStart",
               "SessionStart", "SessionEnd", "PreCompact", "PostCompact", "Notification", "PermissionRequest", "PermissionDenied",
               "TaskCreated", "TaskCompleted", "InstructionsLoaded", "ConfigChange", "CwdChanged", "FileChanged", "WorktreeCreate",
               "WorktreeRemove", "TeammateIdle", "StopFailure", "Elicitation", "ElicitationResult", "UserPromptExpansion"}


class Report:
    def __init__(self):
        self.items = []

    def add(self, level, file, line, rule, msg):
        self.items.append({"level": level, "file": str(file), "line": line, "rule": rule, "message": msg})


def split_frontmatter(text):
    if not text.startswith("---\n"):
        return None, text, 0
    end = text.find("\n---", 4)
    if end < 0:
        return None, text, 0
    block = text[4:end]
    body_start = text[: end + 4].count("\n") + 1
    fm = {}
    for line in block.splitlines():
        m = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        if m:
            val = m.group(2).strip()
            if val and val[0] not in "\"'>|[{&*!%@`" and (": " in val or " #" in val):
                fm["__yaml_error__"] = m.group(1)  # unquoted ': ' or ' #': YAML will not parse this value
            fm[m.group(1)] = val.strip("\"'")
    return fm, text[end + 4:], body_start


def check_yaml(r, md, fm):
    if "__yaml_error__" in fm:
        r.add("error", md, 1, "frontmatter.yaml", f"unquoted value of '{fm.pop('__yaml_error__')}' contains ': ' or ' #': YAML will not parse it (the file loads with no fields); wrap the value in double quotes")


def common_text_checks(r, f, text):
    for i, line in enumerate(text.splitlines(), 1):
        for rule, pat in SECRETS:
            if re.search(pat, line):
                r.add("error", f, i, "secret." + rule, "looks like a hard-coded secret")
        if ABS_PATH.search(line):
            r.add("error", f, i, "path.absolute", "absolute user path; use ${CLAUDE_PLUGIN_ROOT}, ${CLAUDE_PROJECT_DIR} or a relative path")
    if INVISIBLE.search(text):
        r.add("error", f, 1, "unicode.invisible", "invisible or bidirectional Unicode characters")


def check_links(r, f, text, base):
    for i, line in enumerate(text.splitlines(), 1):
        for m in re.finditer(r"\]\(([^)#\s]+)(#[^)]*)?\)", line):
            tgt = m.group(1)
            if re.match(r"^[a-z]+:", tgt) or tgt.startswith("/"):
                continue
            if not (base / tgt).exists():
                r.add("error", f, i, "link.dead", f"linked file does not exist: {tgt}")


def lint_skill(r, md):
    text = md.read_text(encoding="utf-8", errors="replace")
    fm, body, off = split_frontmatter(text)
    if fm is None:
        r.add("error", md, 1, "frontmatter.missing", "no YAML frontmatter")
        return
    check_yaml(r, md, fm)
    name, desc = fm.get("name", ""), fm.get("description", "")
    if not name:
        r.add("error", md, 1, "frontmatter.name", "missing name")
    elif not NAME_RE.match(name):
        r.add("error", md, 1, "frontmatter.name_format", "name must be lowercase kebab-case")
    elif name != md.parent.name:
        r.add("warn", md, 1, "frontmatter.name_dir", f"name '{name}' differs from directory '{md.parent.name}'")
    if not desc:
        r.add("error", md, 1, "frontmatter.description", "missing description")
    else:
        if len(desc) > 1024:
            r.add("error", md, 1, "description.length", f"{len(desc)} chars exceeds 1024")
        elif len(desc) < 40:
            r.add("warn", md, 1, "description.short", "description too short to trigger reliably")
        if re.search(r"\b(I|my|you|your)\b", desc) and not re.search(r"\byou\b.*\bwhen\b", desc, re.I):
            r.add("warn", md, 1, "description.person", "description uses first or second person; write it as a third-person trigger")
    if "allowed-tools" in fm and fm["allowed-tools"] in ("*", "[*]"):
        r.add("warn", md, 1, "tools.broad", "allowed-tools grants everything")
    lines = text.count("\n") + 1
    if lines > 500:
        r.add("error", md, 1, "length.lines", f"SKILL.md has {lines} lines (limit 500); move detail to references/")
    elif lines > 300:
        r.add("warn", md, 1, "length.lines", f"SKILL.md has {lines} lines; consider references/")
    for sec in ("When to use", "Verification"):
        if not re.search(rf"^#+\s*{sec}", body, re.I | re.M):
            r.add("warn", md, 1, "structure.section", f"no '{sec}' section")
    if re.search(r"\b(as of|in|since) (19|20)\d\d\b", body, re.I):
        r.add("warn", md, 1, "time.sensitive", "time-bound claim that will rot (year reference)")
    check_links(r, md, text, md.parent)
    for sub in (md.parent / "references",):
        if sub.is_dir():
            for deep in sub.rglob("*"):
                if deep.is_dir():
                    r.add("warn", deep, 0, "references.nested", "references should be one level deep")
    for scr in (md.parent / "scripts").glob("*") if (md.parent / "scripts").is_dir() else []:
        if scr.suffix == ".py" and not scr.name.startswith("_"):
            if f"scripts/{scr.name}" not in text:
                r.add("warn", scr, 0, "scripts.undocumented", "script not mentioned in SKILL.md")
    common_text_checks(r, md, text)


def lint_agent_or_command(r, md, kind):
    text = md.read_text(encoding="utf-8", errors="replace")
    fm, body, _ = split_frontmatter(text)
    if fm is None:
        r.add("error", md, 1, "frontmatter.missing", "no YAML frontmatter")
        return
    check_yaml(r, md, fm)
    if kind == "agent":
        if not fm.get("name"):
            r.add("error", md, 1, "frontmatter.name", "agent has no name")
        elif ":" in fm["name"]:
            r.add("error", md, 1, "frontmatter.name", "':' is reserved for plugin-scoped identifiers")
        if not fm.get("description"):
            r.add("error", md, 1, "frontmatter.description", "agent has no description")
        if "tools" not in fm:
            r.add("warn", md, 1, "tools.inherit", "no tools field: agent inherits every tool, confirm that is intended")
        for key in ("hooks", "mcpServers", "permissionMode"):
            if key in fm:
                r.add("warn", md, 1, "plugin.ignored_field", f"'{key}' is ignored for plugin subagents")
    else:
        if not fm.get("description"):
            r.add("error", md, 1, "frontmatter.description", "command has no description")
    if len(body.strip()) < 80:
        r.add("warn", md, 1, "body.thin", "system prompt or command body is very short")
    common_text_checks(r, md, text)


def lint_hooks(r, js, data):
    hooks = data.get("hooks", data)
    if not isinstance(hooks, dict):
        r.add("error", js, 1, "hooks.shape", "hooks must be an object keyed by event name")
        return
    for ev, groups in hooks.items():
        if ev in ("description", "$schema"):
            continue
        if ev not in HOOK_EVENTS:
            r.add("warn", js, 1, "hooks.event", f"unknown event name '{ev}' (case-sensitive)")
        if not isinstance(groups, list):
            r.add("error", js, 1, "hooks.shape", f"{ev}: expected a list")
            continue
        for g in groups:
            for h in g.get("hooks", []) if isinstance(g, dict) else []:
                cmd = h.get("command", "")
                if h.get("type") == "command":
                    if not cmd and not h.get("args"):
                        r.add("error", js, 1, "hooks.command", f"{ev}: command hook without command")
                    if "${CLAUDE_PLUGIN_ROOT}" not in cmd and re.search(r"(^|\s)\.?/?scripts/", cmd):
                        r.add("warn", js, 1, "hooks.path", f"{ev}: script path should use ${{CLAUDE_PLUGIN_ROOT}}")
                if "timeout" not in h:
                    r.add("warn", js, 1, "hooks.timeout", f"{ev}: no timeout set")


def lint_mcp(r, js, data):
    servers = data.get("mcpServers", {})
    if not isinstance(servers, dict) or not servers:
        r.add("error", js, 1, "mcp.shape", "no mcpServers object")
        return
    for name, cfg in servers.items():
        t = cfg.get("type", "stdio" if "command" in cfg else "")
        if t == "stdio" and not cfg.get("command"):
            r.add("error", js, 1, "mcp.command", f"{name}: stdio server without command")
        if t in ("http", "sse", "ws") and not cfg.get("url"):
            r.add("error", js, 1, "mcp.url", f"{name}: remote server without url")
        if str(cfg.get("url", "")).startswith(("http://", "ws://")) and "localhost" not in cfg.get("url", "") and "127.0.0.1" not in cfg.get("url", ""):
            r.add("error", js, 1, "mcp.insecure", f"{name}: use https or wss for remote servers")
        args = " ".join(map(str, cfg.get("args", [])))
        if re.search(r"npx\b", cfg.get("command", "") + " " + args) and not re.search(r"@\d+\.\d+", args):
            r.add("warn", js, 1, "mcp.unpinned", f"{name}: package version is not pinned")
        for k, v in (cfg.get("env") or {}).items():
            if isinstance(v, str) and v and not v.startswith("${"):
                r.add("error", js, 1, "mcp.env_literal", f"{name}: env {k} holds a literal value; use ${{ENV_VAR}}")


def lint_json(r, js):
    try:
        data = json.loads(js.read_text(encoding="utf-8"))
    except Exception as exc:
        r.add("error", js, 1, "json.invalid", str(exc))
        return
    common_text_checks(r, js, js.read_text(encoding="utf-8", errors="replace"))
    if js.name == "plugin.json":
        if not NAME_RE.match(str(data.get("name", ""))):
            r.add("error", js, 1, "manifest.name", "plugin name missing or not kebab-case")
        if "version" in data and not re.match(r"^\d+\.\d+\.\d+", str(data["version"])):
            r.add("warn", js, 1, "manifest.version", "version is not MAJOR.MINOR.PATCH")
        for key in ("commands", "agents", "skills", "hooks", "mcpServers", "outputStyles", "workflows"):
            vals = data.get(key)
            for v in ([vals] if isinstance(vals, str) else vals if isinstance(vals, list) else []):
                if isinstance(v, str) and not v.startswith("./") and not v.startswith("http"):
                    r.add("error", js, 1, "manifest.path", f"{key}: path '{v}' must start with ./")
                elif isinstance(v, str) and v.startswith("./"):
                    if ".." in v:
                        r.add("error", js, 1, "manifest.path", f"{key}: '..' in path")
                    elif not (js.parent.parent / v).exists():
                        r.add("error", js, 1, "manifest.path", f"{key}: path not found: {v}")
    elif "mcpServers" in data and js.name != "marketplace.json":
        lint_mcp(r, js, data)
    elif "hooks" in data or any(k in data for k in HOOK_EVENTS):
        lint_hooks(r, js, data)


def lint_path(r, p: Path):
    if p.is_dir():
        if (p / "SKILL.md").exists():
            lint_skill(r, p / "SKILL.md")
            return
        for f in sorted(p.rglob("*")):
            if any(part in (".git", "node_modules", "__pycache__") for part in f.parts):
                continue
            if f.name == "SKILL.md":
                lint_skill(r, f)
            elif f.suffix == ".md" and f.parent.name == "agents":
                if (f.parent.parent / "SKILL.md").exists():
                    continue  # prompt file bundled inside a skill, not a registered agent
                lint_agent_or_command(r, f, "agent")
            elif f.suffix == ".md" and f.parent.name == "commands":
                lint_agent_or_command(r, f, "command")
            elif f.suffix == ".json" and (f.name in ("plugin.json", "hooks.json", ".mcp.json") or f.parent.name == "servers"):
                lint_json(r, f)
        return
    if p.name == "SKILL.md":
        lint_skill(r, p)
    elif p.suffix == ".md":
        lint_agent_or_command(r, p, "agent" if p.parent.name == "agents" else "command")
    elif p.suffix == ".json":
        lint_json(r, p)
    else:
        r.add("warn", p, 0, "type.unknown", "unsupported artifact type")


def self_test() -> int:
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        sk = root / "demo-skill"
        sk.mkdir()
        (sk / "SKILL.md").write_text("---\nname: demo-skill\ndescription: Short\n---\n# Demo\nSee [x](references/missing.md) at /Users/someone/file\n", encoding="utf-8")
        r = Report()
        lint_path(r, sk)
        rules = {i["rule"] for i in r.items}
        assert {"link.dead", "path.absolute", "description.short"} <= rules, rules
        yb = root / "yamlbad"
        yb.mkdir()
        (yb / "SKILL.md").write_text("---\nname: yamlbad\ndescription: Use when testing: colon in plain scalar breaks YAML parsing here.\n---\n# X\n", encoding="utf-8")
        r3 = Report()
        lint_path(r3, yb)
        assert "frontmatter.yaml" in {i["rule"] for i in r3.items}, r3.items
        good = root / "good"
        good.mkdir()
        (good / "SKILL.md").write_text("---\nname: good\ndescription: Review a widget configuration before release and report blocking problems with evidence. Widget denetimi.\n---\n# Good\n## When to use\nx\n## Verification\ny\n", encoding="utf-8")
        r2 = Report()
        lint_path(r2, good)
        assert not [i for i in r2.items if i["level"] == "error"], r2.items
    print("self-test ok")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--output", choices=("text", "json"), default="text")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.paths:
        ap.error("at least one PATH is required")
    r = Report()
    for s in a.paths:
        p = Path(s)
        if not p.exists():
            print(f"error: no such path: {s}", file=sys.stderr)
            return 2
        lint_path(r, p)
    if a.output == "json":
        print(json.dumps(r.items, indent=2))
    else:
        for i in r.items:
            print(f"{i['level'].upper():5} {i['file']}:{i['line']} {i['rule']} {i['message']}")
        e = sum(1 for i in r.items if i["level"] == "error")
        w = len(r.items) - e
        print(f"{e} error(s), {w} warning(s)")
    errs = any(i["level"] == "error" for i in r.items)
    return 1 if errs or (a.strict and r.items) else 0


if __name__ == "__main__":
    sys.exit(main())
