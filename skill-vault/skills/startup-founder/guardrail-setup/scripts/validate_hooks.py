#!/usr/bin/env python3
"""Validate a hooks or settings JSON file before relying on it.

Accepts any of:
    settings.json / settings.local.json   {"hooks": {...}, "permissions": {...}, ...}
    plugin hooks/hooks.json               {"description": "...", "hooks": {...}}
    a bare events object                  {"PreToolUse": [...], ...}

Checks hooks: known event names, matcher groups and handler arrays, handler type
and its required fields, timeouts, `if` only on tool events, `async` on gates,
`once` outside skill frontmatter, matchers on events without matcher support,
bare MCP server prefixes that match nothing, prompt/agent hooks on events that do
not support them, and hook scripts that do not exist (a missing script leaves
the gate silently disabled).

Checks permissions: list shapes, path rules on tools that are never consulted,
MCP rules with parentheses, Bash(command:...) rules, wildcards before the
subcommand in allow rules, unanchored allow globs, and single-slash paths.

Usage:
    validate_hooks.py FILE [--project-dir DIR] [--plugin-root DIR] [--strict]

Exit codes: 0 no errors (warnings allowed unless --strict), 1 errors found,
2 unreadable input. Python 3.8+ standard library only; no network.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import sys

TOOL_EVENTS = {"PreToolUse", "PostToolUse", "PostToolUseFailure", "PermissionRequest", "PermissionDenied"}
NO_MATCHER_EVENTS = {
    "UserPromptSubmit", "PostToolBatch", "Stop", "TeammateIdle", "TaskCreated", "TaskCompleted",
    "WorktreeCreate", "WorktreeRemove", "MessageDisplay", "CwdChanged",
}
KNOWN_EVENTS = TOOL_EVENTS | NO_MATCHER_EVENTS | {
    "SessionStart", "SessionEnd", "Setup", "InstructionsLoaded", "UserPromptExpansion", "Notification",
    "SubagentStart", "SubagentStop", "PreCompact", "PostCompact", "ConfigChange", "DirectoryAdded",
    "FileChanged", "StopFailure", "Elicitation", "ElicitationResult", "PreModelSwitch", "PostModelSwitch",
}
PROMPT_AGENT_EVENTS = {
    "PermissionDenied", "PostToolBatch", "PostToolUse", "PostToolUseFailure", "PreToolUse", "Stop",
    "SubagentStop", "TaskCompleted", "TaskCreated", "TeammateIdle", "UserPromptExpansion", "UserPromptSubmit",
}
BLOCKING_EVENTS = {"PreToolUse", "UserPromptSubmit", "Stop", "SubagentStop", "PreCompact", "ConfigChange", "PostToolBatch"}
TYPES = {"command", "http", "mcp_tool", "prompt", "agent"}
REQUIRED = {"command": ["command"], "http": ["url"], "mcp_tool": ["server", "tool"], "prompt": ["prompt"], "agent": ["prompt"]}
EXACT_MATCHER = re.compile(r"^[A-Za-z0-9_\-\s,|]*$")
PATH_RULE_TOOLS_IGNORED = {"Write", "NotebookEdit", "MultiEdit", "Glob"}


class Report:
    def __init__(self):
        self.items = []

    def add(self, level, where, message):
        self.items.append((level, where, message))

    def count(self, level):
        return sum(1 for item in self.items if item[0] == level)

    def show(self):
        for level, where, message in self.items:
            print("%-5s %s: %s" % (level.upper(), where, message))


def script_paths(command, project_dir, plugin_root):
    """Best-effort list of script files a command hook refers to."""
    expanded = command
    for name, value in (("CLAUDE_PROJECT_DIR", project_dir), ("CLAUDE_PLUGIN_ROOT", plugin_root)):
        if value:
            expanded = expanded.replace("${%s}" % name, value).replace("$%s" % name, value)
    expanded = expanded.replace("~/", os.path.expanduser("~") + "/")
    try:
        tokens = shlex.split(expanded)
    except ValueError:
        return []
    found = []
    for token in tokens:
        if re.search(r"\.(py|sh|bash|js|mjs|ts|rb|pl)$", token) and "$" not in token:
            found.append(token)
    return found


def check_handler(report, where, event, handler, args):
    if not isinstance(handler, dict):
        report.add("error", where, "handler must be an object")
        return
    htype = handler.get("type")
    if htype not in TYPES:
        report.add("error", where, "type %r is not one of %s" % (htype, ", ".join(sorted(TYPES))))
        return
    for field in REQUIRED[htype]:
        if not handler.get(field):
            report.add("error", where, "%s hooks need a non-empty %r" % (htype, field))
    timeout = handler.get("timeout")
    if timeout is not None:
        if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or timeout <= 0:
            report.add("error", where, "timeout must be a positive number of seconds")
        elif event == "PreToolUse" and htype == "command" and timeout > 30:
            report.add("warn", where, "timeout %ss on a PreToolUse gate: gates should finish well under a second; a timed-out PreToolUse command hook does not block" % timeout)
    if "if" in handler:
        if event not in TOOL_EVENTS:
            report.add("error", where, "'if' only works on tool events; on %s this hook never runs" % event)
        elif not re.match(r"^[A-Za-z_*][\w*-]*(\(.*\))?$", str(handler["if"])):
            report.add("warn", where, "'if' should be one permission rule such as Bash(git *) or Edit(*.ts)")
    if handler.get("once") and not args.skill_frontmatter:
        report.add("warn", where, "'once' is honored only in skill frontmatter; it is ignored here")
    if handler.get("async") or handler.get("asyncRewake"):
        if htype != "command":
            report.add("error", where, "async and asyncRewake exist only on command hooks")
        if handler.get("async") and event in BLOCKING_EVENTS:
            report.add("warn", where, "async hook on %s cannot block or decide anything; it is not a gate" % event)
    if htype in ("prompt", "agent") and event not in PROMPT_AGENT_EVENTS:
        if not (htype == "prompt" and event == "PermissionRequest"):
            report.add("error", where, "%s hooks are not supported on %s" % (htype, event))
    if htype in ("prompt", "agent"):
        report.add("note", where, "%s hook calls a model on every matching event: slower and billed; prefer a command hook for deterministic checks" % htype)
    if htype == "command" and handler.get("command"):
        command = str(handler["command"])
        if re.search(r"(^|\s)/(Users|home)/", command):
            report.add("warn", where, "hard-coded home path; use ${CLAUDE_PROJECT_DIR} or ${CLAUDE_PLUGIN_ROOT}")
        if re.search(r"\bcurl\b|\bwget\b|https?://", command):
            report.add("warn", where, "hook command reaches the network; gates should be local and fast")
        for path in script_paths(command, args.project_dir, args.plugin_root):
            candidate = path if os.path.isabs(path) else os.path.join(args.project_dir, path)
            if not os.path.exists(candidate):
                report.add("warn", where, "script %s not found: a missing script makes the hook a silent no-op" % path)
    if htype == "http" and str(handler.get("url", "")).startswith("http://") and not re.match(r"http://(localhost|127\.0\.0\.1|\[::1\])[:/]", str(handler.get("url"))):
        report.add("warn", where, "plain http to a remote host: hook input (including tool arguments) travels unencrypted")


def check_hooks(report, hooks, args):
    if not isinstance(hooks, dict):
        report.add("error", "hooks", "must be an object keyed by event name")
        return 0
    total = 0
    for event, groups in hooks.items():
        where_event = "hooks.%s" % event
        if event not in KNOWN_EVENTS:
            report.add("warn", where_event, "unknown event name (typo, or newer than this checker)")
        if not isinstance(groups, list):
            report.add("error", where_event, "must be a list of matcher groups")
            continue
        for gi, group in enumerate(groups):
            where_group = "%s[%d]" % (where_event, gi)
            if not isinstance(group, dict):
                report.add("error", where_group, "matcher group must be an object")
                continue
            matcher = group.get("matcher")
            if matcher not in (None, "", "*"):
                if event in NO_MATCHER_EVENTS:
                    report.add("warn", where_group, "%s has no matcher support; matcher %r is silently ignored" % (event, matcher))
                if isinstance(matcher, str) and matcher.startswith("mcp__") and EXACT_MATCHER.match(matcher):
                    if matcher.count("__") < 2:
                        report.add("error", where_group, "matcher %r is compared as an exact tool name and matches nothing; use %r" % (matcher, matcher + "__.*"))
                if isinstance(matcher, str) and not EXACT_MATCHER.match(matcher):
                    try:
                        re.compile(matcher)
                    except re.error as err:
                        report.add("error", where_group, "matcher regex does not compile: %s" % err)
            handlers = group.get("hooks")
            if not isinstance(handlers, list) or not handlers:
                report.add("error", where_group, "needs a non-empty 'hooks' list")
                continue
            seen = []
            for hi, handler in enumerate(handlers):
                where = "%s.hooks[%d]" % (where_group, hi)
                check_handler(report, where, event, handler, args)
                key = json.dumps(handler, sort_keys=True)
                if key in seen:
                    report.add("warn", where, "duplicate handler in the same group")
                seen.append(key)
                total += 1
    return total


def check_permissions(report, perms):
    if not isinstance(perms, dict):
        report.add("error", "permissions", "must be an object")
        return
    for kind in ("allow", "ask", "deny"):
        rules = perms.get(kind)
        if rules is None:
            continue
        if not isinstance(rules, list) or not all(isinstance(r, str) for r in rules):
            report.add("error", "permissions.%s" % kind, "must be a list of strings")
            continue
        for rule in rules:
            where = "permissions.%s %r" % (kind, rule)
            m = re.match(r"^([^()]+)(?:\((.*)\))?$", rule)
            if not m:
                report.add("error", where, "not in Tool or Tool(specifier) form")
                continue
            tool, spec = m.group(1), m.group(2)
            if tool in PATH_RULE_TOOLS_IGNORED and spec:
                fix = "Read" if tool == "Glob" else "Edit"
                report.add("error", where, "path rules on %s are never consulted; use %s(%s)" % (tool, fix, spec))
            if tool.startswith("mcp__") and spec is not None:
                report.add("error", where, "mcp__ rules with parentheses are skipped when settings load")
            if tool in ("Bash", "PowerShell") and spec and re.match(r"^\s*command\s*:", spec):
                report.add("error", where, "Bash(command:...) is ignored; write Bash(<command> *)")
            if kind == "allow" and tool == "Bash" and spec and re.match(r"^\S+ \* \S", spec):
                report.add("warn", where, "wildcard before the subcommand allows every subcommand of %s" % spec.split()[0])
            if kind == "allow" and spec is None and ("*" in tool) and not re.match(r"^mcp__[^*]+__", tool):
                report.add("warn", where, "unanchored allow glob is skipped and approves nothing")
            if tool in ("Read", "Edit") and spec and re.match(r"^/(Users|home|etc|var|opt|usr|tmp|private|Volumes|mnt|srv)/", spec):
                report.add("warn", where, "a single leading slash anchors at the settings file location, not the filesystem root; use //%s" % spec.lstrip("/"))
            if kind == "allow" and spec is None and tool in ("Bash", "Edit", "Write", "WebFetch"):
                report.add("warn", where, "allows every %s call without a prompt" % tool)
    for key in ("additionalDirectories",):
        value = perms.get(key)
        if value is not None and not (isinstance(value, list) and all(isinstance(v, str) for v in value)):
            report.add("error", "permissions.%s" % key, "must be a list of strings")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate hooks/settings JSON.",
                                     formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("file")
    parser.add_argument("--project-dir", default=os.getcwd(), help="value for ${CLAUDE_PROJECT_DIR} and relative paths")
    parser.add_argument("--plugin-root", default=None, help="value for ${CLAUDE_PLUGIN_ROOT}")
    parser.add_argument("--skill-frontmatter", action="store_true", help="the hooks come from skill frontmatter ('once' allowed)")
    parser.add_argument("--strict", action="store_true", help="treat warnings as errors")
    args = parser.parse_args(argv)
    if args.plugin_root is None:
        guess = os.path.dirname(os.path.dirname(os.path.abspath(args.file)))
        args.plugin_root = guess if os.path.basename(os.path.dirname(os.path.abspath(args.file))) == "hooks" else None

    try:
        with open(args.file, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError) as err:
        print("ERROR %s: %s" % (args.file, err))
        return 2
    if not isinstance(data, dict):
        print("ERROR %s: top level must be a JSON object" % args.file)
        return 2

    report = Report()
    if "hooks" in data or "permissions" in data:
        handlers = check_hooks(report, data["hooks"], args) if "hooks" in data else 0
        if "permissions" in data:
            check_permissions(report, data["permissions"])
    else:
        handlers = check_hooks(report, data, args)

    report.show()
    errors, warnings = report.count("error"), report.count("warn")
    print("")
    print("%s: %d handler(s), %d error(s), %d warning(s)" % (args.file, handlers, errors, warnings))
    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
