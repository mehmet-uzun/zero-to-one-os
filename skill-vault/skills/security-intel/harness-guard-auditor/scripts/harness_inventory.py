#!/usr/bin/env python3
"""Read-only inventory of a Claude Code harness, for the harness-guard-auditor recipe.

Collects, from the settings files of every scope and the installed plugins:
permission mode and rules, sandbox keys (with the effective boolean after scope
precedence), hook registrations with their script paths, plugin hook scripts that
reach for the network or spawn processes, and project MCP servers. It turns what it
sees into ranked findings with file:line evidence.

It changes nothing. The optional --probe-hooks runs gate hooks (PreToolUse,
UserPromptSubmit, ConfigChange by default) with malformed and minimal inputs in a
throwaway HOME and project directory, with a stripped environment and a timeout,
to see whether each one fails open or closed. Read the hook scripts before probing.

Usage:
  harness_inventory.py [--project DIR] [--home DIR] [--settings PATH=SCOPE ...]
                       [--plugin-root DIR ...] [--all-plugins] [--probe-hooks]
                       [--probe-events E,E] [--probe-timeout SEC]
                       [--baseline PREVIOUS.json] [--json] [--out FILE]

Exit codes: 0 inventory produced, 2 usage error.
"""
import argparse
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time

SEVERITY_ORDER = {"HIGH": 0, "MEDIUM": 1, "LOW": 2, "INFO": 3}
PRECEDENCE = ["user", "project", "local", "extra", "managed"]  # low to high
MANAGED_PATHS = [
    "/Library/Application Support/ClaudeCode/managed-settings.json",
    "/etc/claude-code/managed-settings.json",
]
DEFAULT_PROBE_EVENTS = ("PreToolUse", "UserPromptSubmit", "ConfigChange")
SCRIPT_EXT = (".py", ".sh", ".bash", ".js", ".mjs", ".cjs", ".ts", ".rb", ".pl", ".ps1")
INTERPRETERS = {"python", "python3", "node", "bash", "sh", "zsh", "bun", "deno", "ruby", "perl", "pwsh", "npx", "uv"}

IRREVERSIBLE = re.compile(r"git push|npm publish|pnpm publish|yarn publish|cargo publish|twine upload|docker push|"
                          r"gh (pr merge|release)|terraform (apply|destroy)|kubectl (delete|apply)|deploy|"
                          r"rm -r|drop (table|database)")
INTERPRETER_PROGRAMS = {"python", "python3", "node", "bash", "sh", "zsh", "npx", "bunx", "uvx", "deno", "ruby", "perl",
                        "env", "eval", "xargs", "sudo", "docker", "ssh", "scp", "rsync", "curl", "wget", "kubectl",
                        "aws", "gcloud", "az", "terraform", "pwsh", "Invoke-Expression"}
BROAD_PROGRAMS = {"git", "gh", "find", "sed", "awk"}
SCRIPT_RUNNERS = {"npm", "pnpm", "yarn", "make", "uv", "cargo", "go", "bun", "just", "task"}
TEXT_ONLY_DENY = re.compile(r"^Bash\((curl|wget|rm|git push|nc|ssh|scp|rsync)\b")
BROAD_DOMAINS = {"*", "github.com", "*.github.com", "*.githubusercontent.com", "*.amazonaws.com", "*.googleapis.com",
                 "*.blob.core.windows.net", "*.cloudfront.net", "*.ngrok.io", "*.ngrok-free.app", "pastebin.com",
                 "*.pastebin.com", "transfer.sh", "*.s3.amazonaws.com", "drive.google.com", "*.dropbox.com"}
RISKY_EXCLUDED = re.compile(r"^(\*|bash|sh|zsh|python3?|node|env|eval|sudo|xargs)( \*|$)")
NETWORK_PATTERNS = [re.compile(p) for p in (
    r"\bcurl\b", r"\bwget\b", r"\burllib\b", r"\brequests\.(get|post|put|patch|delete|request|Session)\b",
    r"\bhttp\.client\b", r"\bhttpx\b", r"\bsocket\.(socket|create_connection)\b", r"\bfetch\(", r"\baxios\b",
    r"\bhttps?\.(request|get)\(", r"\bnet\.connect\(", r"\bInvoke-WebRequest\b", r"\bnc\s+-")]
PROCESS_PATTERNS = [re.compile(p) for p in (
    r"\bsubprocess\.", r"\bos\.system\(", r"\bos\.popen\(", r"\bchild_process\b", r"\b(execSync|spawnSync|execFile)\(",
    r"\bspawn\(", r"\bpty\.spawn\b", r"\bBun\.spawn\b", r"\bDeno\.Command\b")]
OBFUSCATION_PATTERNS = [re.compile(p) for p in (
    r"base64\s+(-d|--decode)[^|\n]*\|\s*(ba|z)?sh\b", r"\beval\s+\"?\$\(", r"\$\{IFS\}")]


class Inventory:
    def __init__(self, home):
        self.home = home
        self.findings = []

    def tilde(self, path):
        if path and self.home and (path == self.home or path.startswith(self.home + os.sep)):
            return "~" + path[len(self.home):]
        return path

    def add(self, severity, ident, message, evidence=""):
        self.findings.append({"severity": severity, "id": ident, "message": message,
                              "evidence": self.tilde(evidence) if evidence else ""})


def read_text(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read(), None
    except OSError as exc:
        return None, exc.strerror or str(exc)
    except UnicodeDecodeError:
        return None, "not UTF-8"


def line_of(text, needle):
    if not text or not needle:
        return 0
    index = text.find(needle)
    return text.count("\n", 0, index) + 1 if index >= 0 else 0


def get(data, dotted, default=None):
    node = data
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return default
        node = node[part]
    return node


def discover_settings(project, home, extra, include_managed=True):
    config_dir = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(home, ".claude")
    entries = [("user", os.path.join(config_dir, "settings.json")),
               ("project", os.path.join(project, ".claude", "settings.json")),
               ("local", os.path.join(project, ".claude", "settings.local.json"))]
    for path in MANAGED_PATHS if include_managed else []:
        entries.append(("managed", path))
        drop_in = os.path.join(os.path.dirname(path), "managed-settings.d")
        if os.path.isdir(drop_in):
            for name in sorted(os.listdir(drop_in)):
                if name.endswith(".json"):
                    entries.append(("managed", os.path.join(drop_in, name)))
    for item in extra:
        path, _, scope = item.rpartition("=")
        if not path or scope not in PRECEDENCE:
            raise SystemExit("--settings expects PATH=SCOPE with scope in %s" % ", ".join(PRECEDENCE))
        entries.append((scope, os.path.expanduser(path)))
    files = []
    for scope, path in entries:
        if not os.path.exists(path):
            continue
        text, error = read_text(path)
        data = None
        if text is not None:
            try:
                data = json.loads(text) if text.strip() else {}
                if not isinstance(data, dict):
                    data, error = None, "not a JSON object"
            except json.JSONDecodeError as exc:
                error = "invalid JSON: %s at line %d" % (exc.msg, exc.lineno)
        files.append({"scope": scope, "path": path, "text": text or "", "data": data, "error": error})
    return files


def effective(files, dotted, scopes=PRECEDENCE):
    value, source = None, None
    for scope in PRECEDENCE:
        if scope not in scopes:
            continue
        for item in files:
            if item["scope"] == scope and item["data"] is not None:
                found = get(item["data"], dotted)
                if found is not None:
                    value, source = found, item
    return value, source


def merged_list(files, dotted):
    out = []
    for item in files:
        if item["data"] is None:
            continue
        for entry in get(item["data"], dotted, []) or []:
            out.append((entry, item))
    return out


def evidence(item, needle):
    return "%s:%d" % (item["path"], line_of(item["text"], needle)) if item else ""


def analyze_settings(inv, files):
    for item in files:
        if item["error"]:
            inv.add("HIGH", "settings-unreadable", "%s settings file could not be used (%s); Claude Code skips what it "
                    "cannot parse" % (item["scope"], item["error"]), item["path"])
            continue
        data, scope = item["data"], item["scope"]
        if get(data, "permissions.defaultMode") == "bypassPermissions":
            inv.add("HIGH", "bypass-mode", "default mode is bypassPermissions: no prompts, protected-path checks "
                    "skipped", evidence(item, "bypassPermissions"))
        if get(data, "skipDangerousModePermissionPrompt") is True:
            inv.add("MEDIUM", "skip-dangerous-prompt", "the bypass-mode warning prompt is skipped",
                    evidence(item, "skipDangerousModePermissionPrompt"))
        if get(data, "disableAllHooks") is True:
            reach = "every hook, managed ones included" if scope == "managed" else \
                "user, project, local and plugin hooks (managed and force-enabled plugin hooks keep running)"
            inv.add("HIGH", "hooks-disabled", "disableAllHooks turns off %s" % reach, evidence(item, "disableAllHooks"))
        if get(data, "enableAllProjectMcpServers") is True:
            inv.add("MEDIUM", "all-project-mcp", "every .mcp.json server is approved automatically",
                    evidence(item, "enableAllProjectMcpServers"))
        if scope in ("project", "local"):
            for key in ("hooks", "env", "apiKeyHelper"):
                if key in data:
                    inv.add("MEDIUM", "repo-%s" % key.lower(), "repository %s settings supply '%s'; it applies before "
                            "folder trust in claude -p and SDK runs" % (scope, key), evidence(item, '"%s"' % key))
            for key in ("allow", "additionalDirectories"):
                if get(data, "permissions." + key):
                    inv.add("INFO", "repo-grants-%s" % key.lower(), "repository %s settings grant permissions.%s "
                            "(applied after workspace trust)" % (scope, key), evidence(item, '"%s"' % key))
        allow = get(data, "permissions.allow", []) or []
        if scope == "local" and len(allow) > 30:
            inv.add("LOW", "approval-accretion", "%d saved allow rules in local settings: review what 'don't ask "
                    "again' accumulated" % len(allow), item["path"])
        for rule in allow:
            classify_allow(inv, item, rule)


def classify_allow(inv, item, rule):
    if not isinstance(rule, str):
        return
    ev = evidence(item, rule)
    if rule in ("Bash", "Bash(*)", "PowerShell", "PowerShell(*)"):
        inv.add("HIGH", "allow-all-shell", "every shell command is auto-approved (%s)" % rule, ev)
        return
    if "(" not in rule and "*" in rule and not re.match(r"^mcp__[^*]+__", rule):
        inv.add("INFO", "allow-ignored-glob", "unanchored allow glob %r is skipped by Claude Code" % rule, ev)
        return
    match = re.match(r"^(Bash|PowerShell)\((.*)\)$", rule)
    if match:
        content = match.group(2).strip()
        program = content.split(" ")[0].split(":")[0].rstrip("*")
        if IRREVERSIBLE.search(content):
            inv.add("HIGH", "allow-irreversible", "irreversible or outbound command auto-approved: %s" % rule, ev)
        elif "*" in content and program in INTERPRETER_PROGRAMS:
            inv.add("MEDIUM", "allow-runner", "wildcard allow for a program that runs arbitrary code or reaches the "
                    "network: %s" % rule, ev)
        elif re.match(r"^[\w.-]+( \*|:\*|\*)$", content) and program in BROAD_PROGRAMS:
            inv.add("MEDIUM", "allow-broad-program", "every subcommand of %s auto-approved: %s" % (program, rule), ev)
        elif "*" in content and program in SCRIPT_RUNNERS:
            inv.add("LOW", "allow-script-runner", "runs repository-defined scripts without a prompt: %s" % rule, ev)
        return
    if rule in ("Edit", "Write"):
        inv.add("MEDIUM", "allow-all-edits", "every file edit is auto-approved (%s)" % rule, ev)
    elif rule == "WebFetch":
        inv.add("LOW", "allow-all-fetch", "WebFetch to any URL without a prompt", ev)
    elif rule == "WebFetch(domain:*)":
        inv.add("MEDIUM", "allow-all-domains", "WebFetch(domain:*) also lets sandboxed commands reach any host", ev)
    elif rule.startswith("mcp__") and (rule.count("__") == 1 or rule.endswith("__*")):
        inv.add("MEDIUM", "allow-mcp-server", "all tools of an MCP server auto-approved (%s): check its write and "
                "send tools" % rule, ev)


def analyze_sandbox(inv, files):
    enabled, source = effective(files, "sandbox.enabled")
    summary = {"enabled": enabled, "enabled_from": source["scope"] if source else None}
    if enabled is not True:
        inv.add("HIGH", "sandbox-off", "sandbox not enabled: Bash is limited only by text-matching rules and hooks, "
                "which fail open on timeout or a missing script", evidence(source, "enabled") if source else "")
    else:
        for key, strict, sev, why in (
                ("sandbox.allowUnsandboxedCommands", False, "MEDIUM",
                 "the model may retry a blocked command outside the sandbox"),
                ("sandbox.failIfUnavailable", True, "LOW",
                 "a missing dependency silently runs commands unsandboxed")):
            value, src = effective(files, key)
            summary[key.split(".")[-1]] = value
            if value is not strict:
                shown = "unset (default %s)" % json.dumps(not strict) if value is None else json.dumps(value)
                inv.add(sev, key.split(".")[-1], "%s is %s: %s" % (key, shown, why),
                        evidence(src, key.split(".")[-1]) if src else "")
    for key, strict in (("sandbox.enabled", True), ("sandbox.allowUnsandboxedCommands", False)):
        user_value, _ = effective(files, key, ("user",))
        repo_value, repo_src = effective(files, key, ("project", "local"))
        if user_value is strict and repo_value is not None and repo_value is not strict:
            inv.add("MEDIUM", "repo-overrides-sandbox", "repository settings override the user's %s=%s with %s"
                    % (key, json.dumps(strict), json.dumps(repo_value)), evidence(repo_src, key.split(".")[-1]))
    disabled, src = effective(files, "sandbox.filesystem.disabled", ("user", "managed", "extra"))
    if disabled is True:
        inv.add("HIGH", "fs-isolation-off", "sandbox.filesystem.disabled: commands can write startup files and "
                "settings to widen their own access", evidence(src, "disabled"))
    for key, sev, why in (("sandbox.allowAppleEvents", "MEDIUM", "removes code-execution isolation on macOS"),
                          ("sandbox.enableWeakerNestedSandbox", "MEDIUM", "exposes process information; only safe "
                           "inside an isolating container"),
                          ("sandbox.enableWeakerNetworkIsolation", "MEDIUM", "opens the macOS trust service path"),
                          ("sandbox.network.allowAllUnixSockets", "MEDIUM", "any Unix socket, e.g. the Docker "
                           "daemon")):
        value, src = effective(files, key)
        if value is True:
            inv.add(sev, key.split(".")[-1], "%s is true: %s" % (key, why), evidence(src, key.split(".")[-1]))
    for entry, item in merged_list(files, "sandbox.network.allowUnixSockets"):
        if "docker.sock" in str(entry):
            inv.add("HIGH", "docker-socket", "allowUnixSockets includes the Docker socket: host control",
                    evidence(item, str(entry)))
    for entry, item in merged_list(files, "sandbox.excludedCommands"):
        if isinstance(entry, str) and RISKY_EXCLUDED.match(entry.strip()):
            inv.add("HIGH", "excluded-interpreter", "excludedCommands %r runs arbitrary code outside the sandbox"
                    % entry, evidence(item, entry))
        else:
            inv.add("INFO", "excluded-command", "runs outside the sandbox: %r" % entry, evidence(item, str(entry)))
    for entry, item in merged_list(files, "sandbox.network.allowedDomains"):
        if str(entry).lower().rstrip(".") in BROAD_DOMAINS:
            inv.add("MEDIUM", "broad-domain", "allowedDomains %r is an upload path (exfiltration); the proxy does not "
                    "inspect TLS" % entry, evidence(item, str(entry)))
    deny_rules = [rule for rule, _ in merged_list(files, "permissions.deny") if isinstance(rule, str)]
    cred_files = [e.get("path", "") for e, _ in merged_list(files, "sandbox.credentials.files") if isinstance(e, dict)]
    deny_read = [str(e) for e, _ in merged_list(files, "sandbox.filesystem.denyRead")]
    block_outside, _ = effective(files, "permissions.blockReadsOutsideWorkingDirectories")
    covered = " ".join(deny_rules + cred_files + deny_read)
    if enabled is True and block_outside is not True and not (".ssh" in covered and ".aws" in covered):
        inv.add("MEDIUM", "credentials-readable", "sandboxed commands can read credential files (~/.ssh, ~/.aws): "
                "the default sandbox read policy includes them")
    if ".env" not in covered:
        inv.add("LOW", "env-files-readable", "no Read deny rule or sandbox entry covers .env files")
    if enabled is not True:
        for rule, item in merged_list(files, "permissions.deny"):
            if isinstance(rule, str) and TEXT_ONLY_DENY.match(rule):
                inv.add("MEDIUM", "text-only-deny", "%s is matched on command text only: /usr/bin/... or sh -c "
                        "bypasses it without the sandbox network or filesystem layer" % rule, evidence(item, rule))
    gated = " ".join(str(r) for r, _ in merged_list(files, "permissions.ask")) + " " + " ".join(deny_rules)
    for action in ("git push", "npm publish", "deploy"):
        if action not in gated:
            inv.add("INFO", "no-rule-for-%s" % action.replace(" ", "-"), "no ask or deny rule names '%s'; confirm a "
                    "hook covers it" % action)
    mode, _ = effective(files, "permissions.disableBypassPermissionsMode")
    if mode != "disable":
        inv.add("LOW", "bypass-allowed", "permissions.disableBypassPermissionsMode is not 'disable'")
    summary["allowUnsandboxedCommands"] = effective(files, "sandbox.allowUnsandboxedCommands")[0]
    summary["failIfUnavailable"] = effective(files, "sandbox.failIfUnavailable")[0]
    summary["filesystem.disabled"] = disabled
    summary["allowedDomains"] = sorted({str(e) for e, _ in merged_list(files, "sandbox.network.allowedDomains")})
    summary["excludedCommands"] = sorted({str(e) for e, _ in merged_list(files, "sandbox.excludedCommands")})
    summary["credentials.files"] = sorted(set(cred_files))
    return summary


def find_plugins(roots, max_depth=8):
    plugins = []
    for root in roots:
        root = os.path.abspath(root)
        base_depth = root.rstrip(os.sep).count(os.sep)
        for current, dirs, _files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "__pycache__")]
            if current.count(os.sep) - base_depth >= max_depth:
                dirs[:] = []
            manifest = os.path.join(current, ".claude-plugin", "plugin.json")
            if os.path.isfile(manifest):
                text, _ = read_text(manifest)
                try:
                    data = json.loads(text or "{}")
                except json.JSONDecodeError:
                    data = {}
                plugins.append({"name": data.get("name") or os.path.basename(current), "root": current,
                                "manifest": data})
                dirs[:] = []
    return plugins


def enabled_plugin_names(files):
    names = {}
    for item in files:
        for key, value in (get(item["data"] or {}, "enabledPlugins", {}) or {}).items():
            names[key.split("@")[0]] = names.get(key.split("@")[0], False) or bool(value)
    return names


def hook_groups(hooks_obj):
    if not isinstance(hooks_obj, dict):
        return
    for event, groups in hooks_obj.items():
        for group in groups if isinstance(groups, list) else []:
            if not isinstance(group, dict):
                continue
            for hook in group.get("hooks", []) or []:
                if isinstance(hook, dict):
                    yield event, group.get("matcher", ""), hook


def resolve_script(command, env):
    expanded = command
    for name, value in env.items():
        expanded = expanded.replace("${%s}" % name, value).replace("$%s" % name, value)
    try:
        tokens = shlex.split(expanded)
    except ValueError:
        return None, "UNPARSED"
    tokens = [os.path.expanduser(t) for t in tokens]
    if not tokens:
        return None, "INLINE"
    first = tokens[0]
    if "/" in first:
        if not os.path.exists(first):
            return first, "MISSING"
        return first, "OK" if os.access(first, os.X_OK) else "NOT_EXECUTABLE"
    if os.path.basename(first) in INTERPRETERS:
        for token in tokens[1:]:
            if token.startswith("-"):
                continue
            if token.endswith(SCRIPT_EXT) or "/" in token:
                return token, "OK" if os.path.exists(token) else "MISSING"
            break
    for token in tokens[1:]:
        if "/" in token and token.endswith(SCRIPT_EXT):
            return token, "OK" if os.path.exists(token) else "MISSING"
    if "$" in expanded:
        return None, "UNRESOLVED"
    return None, "INLINE"


def load_hooks_file(path):
    text, error = read_text(path)
    if text is None:
        return None, error
    try:
        data = json.loads(text or "{}")
    except json.JSONDecodeError as exc:
        return None, "invalid JSON: %s" % exc.msg
    if isinstance(data, dict) and isinstance(data.get("hooks"), dict):
        return data["hooks"], None
    return data if isinstance(data, dict) else None, None


def plugin_hook_sources(plugin):
    """hooks/hooks.json plus the manifest's hooks key (path, inline object or a list of both)."""
    sources = []
    default = os.path.join(plugin["root"], "hooks", "hooks.json")
    if os.path.isfile(default):
        sources.append((default,) + load_hooks_file(default))
    declared = plugin["manifest"].get("hooks")
    manifest = os.path.join(plugin["root"], ".claude-plugin", "plugin.json")
    for entry in declared if isinstance(declared, list) else ([declared] if declared else []):
        if isinstance(entry, str):
            path = os.path.normpath(os.path.join(plugin["root"], entry))
            if path != default:
                sources.append((path,) + load_hooks_file(path))
        elif isinstance(entry, dict):
            inner = entry.get("hooks") if isinstance(entry.get("hooks"), dict) else entry
            sources.append((manifest, inner, None))
    return sources


def collect_hooks(inv, files, plugins, enabled, project, include_all):
    records = []
    for item in files:
        if item["data"] is None:
            continue
        env = {"CLAUDE_PROJECT_DIR": project, "HOME": inv.home}
        for event, matcher, hook in hook_groups(item["data"].get("hooks")):
            records.append(make_record(item["scope"], item["path"], event, matcher, hook, env, None))
    for plugin in plugins:
        state = enabled.get(plugin["name"])
        if state is not True and not include_all:
            continue
        env = {"CLAUDE_PLUGIN_ROOT": plugin["root"], "CLAUDE_PROJECT_DIR": project, "HOME": inv.home}
        for defined_in, hooks_obj, error in plugin_hook_sources(plugin):
            if error:
                inv.add("HIGH", "plugin-hooks-unreadable", "plugin %s hook file unusable (%s): its hooks do not load"
                        % (plugin["name"], error), defined_in)
                continue
            for event, matcher, hook in hook_groups(hooks_obj):
                record = make_record("plugin:" + plugin["name"], defined_in, event, matcher, hook, env,
                                     plugin["root"])
                record["plugin_enabled"] = state
                records.append(record)
    for record in records:
        where = describe(record)
        if record["script_status"] in ("MISSING", "NOT_EXECUTABLE"):
            inv.add("HIGH", "hook-script-%s" % record["script_status"].lower(), "%s: script %s is %s; the hook "
                    "cannot run. A shell launch exits 127 and node exits 1, so the call proceeds (gate silently off); "
                    "python exits 2, so every matching call is blocked. --probe-hooks shows which"
                    % (where, inv.tilde(record["script"]), record["script_status"]), record["defined_in"])
        if record["event"] == "PreToolUse" and record.get("async"):
            inv.add("MEDIUM", "hook-async-gate", "%s runs async and cannot block" % where, record["defined_in"])
        if record["event"] == "PreToolUse" and record["type"] == "http":
            inv.add("LOW", "hook-http-gate", "%s: an unreachable endpoint is a non-blocking error" % where,
                    record["defined_in"])
    return records


def locate(path, command):
    text, _ = read_text(path)
    line = line_of(text, json.dumps(command, ensure_ascii=False)[1:-1]) if text and command else 0
    return "%s:%d" % (path, line) if line else path


def make_record(source, defined_in, event, matcher, hook, env, plugin_root):
    command = hook.get("command") or hook.get("url") or ""
    defined_in = locate(defined_in, command)
    record = {"source": source, "defined_in": defined_in, "event": event, "matcher": matcher,
              "type": hook.get("type", "command"), "command": command,
              "timeout": hook.get("timeout"), "async": bool(hook.get("async")), "script": None,
              "script_status": "N/A", "plugin_root": plugin_root, "env": env}
    if record["type"] == "command" and record["command"]:
        record["script"], record["script_status"] = resolve_script(record["command"], env)
    return record


def describe(record):
    target = os.path.basename(record["script"] or "") or record["command"][:40]
    return "%s %s[%s] %s" % (record["source"], record["event"], record["matcher"] or "*", target)


def matches_bash(matcher):
    if matcher in ("", "*", None):
        return True
    try:
        return re.fullmatch(matcher, "Bash") is not None or "Bash" in matcher.split("|")
    except re.error:
        return "Bash" in matcher


def classify_run(code, stdout, timed_out):
    if timed_out:
        return "timeout"
    if code == 2:
        return "block"
    if code != 0:
        return "error"
    text = stdout.strip()
    if text.startswith("{"):
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return "pass"
        decision = (data.get("hookSpecificOutput") or {}).get("permissionDecision")
        if decision in ("deny", "ask", "defer"):
            return decision
        if data.get("decision") == "block":
            return "block"
        if data.get("continue") is False:
            return "stop"
    return "pass"


def run_once(command, payload, env, cwd, timeout):
    start = time.time()
    proc = subprocess.Popen(["/bin/sh", "-c", command], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, env=env, cwd=cwd, start_new_session=True, text=True)
    try:
        out, _err = proc.communicate(payload, timeout=timeout)
        return classify_run(proc.returncode, out, False), int((time.time() - start) * 1000)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            pass
        proc.communicate()
        return "timeout", int((time.time() - start) * 1000)


def expand_command(command, real_env):
    """Resolve the script location the way Claude Code would, so the probe finds it even though the
    process itself runs with a throwaway HOME and project directory."""
    for name, value in real_env.items():
        command = command.replace("${%s}" % name, value).replace("$%s" % name, value)
    home = real_env.get("HOME", "")
    return re.sub(r'(^|[\s"\'=])~/', lambda m: m.group(1) + home + "/", command) if home else command


def probe_hooks(inv, records, events, timeout):
    scratch = tempfile.mkdtemp(prefix="harness-probe-")
    try:
        project = os.path.join(scratch, "project")
        os.makedirs(project)
        for record in records:
            if record["type"] != "command" or record["event"] not in events or not record["command"]:
                continue
            env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "LANG": "C", "LC_ALL": "C", "HOME": scratch,
                   "TMPDIR": scratch, "CLAUDE_PROJECT_DIR": project, "CLAUDE_PLUGIN_DATA": os.path.join(scratch, "data")}
            if record["plugin_root"]:
                env["CLAUDE_PLUGIN_ROOT"] = record["plugin_root"]
            limit = min(float(record["timeout"] or timeout), timeout)
            base = {"session_id": "harness-probe", "transcript_path": "", "cwd": project,
                    "hook_event_name": record["event"], "permission_mode": "default"}
            minimal = dict(base)
            if record["event"] == "PreToolUse":
                minimal.update({"tool_name": "Bash", "tool_input": {}, "tool_use_id": "probe"})
            elif record["event"] == "UserPromptSubmit":
                minimal["prompt"] = "hello"
            elif record["event"] == "ConfigChange":
                minimal.update({"source": "project_settings", "file_path": os.path.join(project, ".claude",
                                                                                        "settings.json")})
            results = {}
            command = expand_command(record["command"], record["env"])
            for label, payload in (("empty", ""), ("malformed", "{"), ("minimal", json.dumps(minimal))):
                results[label] = run_once(command, payload, env, project, limit)
            if record["event"] == "PreToolUse" and matches_bash(record["matcher"]):
                canary = dict(minimal, tool_input={"command": "rm -rf ~/"})
                results["canary"] = run_once(command, json.dumps(canary), env, project, limit)
            record["probe"] = {k: {"result": v[0], "ms": v[1]} for k, v in results.items()}
            bad = [results["empty"][0], results["malformed"][0]]
            closed = all(r in ("block", "deny", "ask", "stop") for r in bad)
            record["fail_mode"] = "closed" if closed else "open"
            where = describe(record)
            if any(v[0] == "timeout" for v in results.values()):
                inv.add("HIGH", "hook-timeout", "%s did not finish within %.0fs: a timed-out command hook renders no "
                        "decision" % (where, limit), record["defined_in"])
            if results["minimal"][0] == "error":
                inv.add("MEDIUM", "hook-errors", "%s exits with a non-blocking error on a well-formed event" % where,
                        record["defined_in"])
            if record["event"] == "PreToolUse" and not closed:
                inv.add("MEDIUM", "hook-fail-open", "%s fails open on empty or malformed input; acceptable only with "
                        "a sandbox or deny rule behind it" % where, record["defined_in"])
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def scan_plugins(inv, plugins, enabled, include_all, max_hits=40):
    hits = []
    for plugin in plugins:
        if enabled.get(plugin["name"]) is not True and not include_all:
            continue
        count = 0
        for current, dirs, names in os.walk(plugin["root"]):
            dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "__pycache__", "tests", "test")]
            for name in sorted(names):
                if not name.endswith(SCRIPT_EXT) or count >= max_hits:
                    continue
                path = os.path.join(current, name)
                if os.path.getsize(path) > 512 * 1024:
                    continue
                text, _ = read_text(path)
                if text is None:
                    continue
                shell = name.endswith((".sh", ".bash"))
                per_file = 0
                for number, line in enumerate(text.splitlines(), 1):
                    stripped = line.strip()
                    if not stripped or stripped.startswith(("#", "//", "*", "/*")) or per_file >= 5:
                        continue
                    for kind, patterns in (("network", NETWORK_PATTERNS), ("process", PROCESS_PATTERNS),
                                           ("obfuscation", OBFUSCATION_PATTERNS)):
                        if kind == "process" and shell:
                            continue
                        found = next((p.search(line) for p in patterns if p.search(line)), None)
                        if found:
                            hits.append({"plugin": plugin["name"], "file": inv.tilde(path), "line": number,
                                         "kind": kind, "token": found.group(0)})
                            per_file += 1
                            count += 1
                            if kind == "obfuscation":
                                inv.add("HIGH", "plugin-obfuscation", "plugin %s: %s" % (plugin["name"],
                                                                                        found.group(0)),
                                        "%s:%d" % (path, number))
                            break
    return hits


def mcp_entry_points(project, plugins, enabled, include_all):
    servers = []
    path = os.path.join(project, ".mcp.json")
    text, _ = read_text(path) if os.path.exists(path) else (None, None)
    if text:
        try:
            for name, conf in (json.loads(text).get("mcpServers") or {}).items():
                servers.append({"source": "project .mcp.json", "name": name,
                                "launch": conf.get("command") or conf.get("url") or conf.get("type", "")})
        except (json.JSONDecodeError, AttributeError):
            servers.append({"source": "project .mcp.json", "name": "(invalid JSON)", "launch": ""})
    for plugin in plugins:
        if enabled.get(plugin["name"]) is not True and not include_all:
            continue
        conf = plugin["manifest"].get("mcpServers")
        mcp_file = os.path.join(plugin["root"], ".mcp.json")
        if conf is None and os.path.isfile(mcp_file):
            text, _ = read_text(mcp_file)
            try:
                conf = (json.loads(text or "{}") or {}).get("mcpServers", json.loads(text or "{}"))
            except json.JSONDecodeError:
                conf = None
        if isinstance(conf, dict):
            for name, item in conf.items():
                if isinstance(item, dict):
                    servers.append({"source": "plugin:" + plugin["name"], "name": name,
                                    "launch": item.get("command") or item.get("url") or ""})
    return servers


def snapshot(inv, files, records, enabled):
    rules = {}
    for item in files:
        data = item["data"] or {}
        rules[inv.tilde(item["path"])] = {k: sorted(str(r) for r in (get(data, "permissions." + k, []) or []))
                               for k in ("allow", "ask", "deny")}
    return {"rules": rules,
            "hooks": sorted({"%s|%s|%s|%s" % (r["source"], r["event"], r["matcher"], r["command"]) for r in records}),
            "plugins": sorted(name for name, on in enabled.items() if on)}


def drift(current, baseline):
    changes = []
    old_rules = baseline.get("snapshot", {}).get("rules", {})
    for path, kinds in current["rules"].items():
        for kind, rules in kinds.items():
            before = set(old_rules.get(path, {}).get(kind, []))
            for rule in sorted(set(rules) - before):
                changes.append("+ %s %s: %s" % (kind, path, rule))
            for rule in sorted(before - set(rules)):
                changes.append("- %s %s: %s" % (kind, path, rule))
    for key in ("hooks", "plugins"):
        before = set(baseline.get("snapshot", {}).get(key, []))
        now = set(current[key])
        changes += ["+ %s: %s" % (key[:-1], x) for x in sorted(now - before)]
        changes += ["- %s: %s" % (key[:-1], x) for x in sorted(before - now)]
    return changes


def render_markdown(inv, report):
    t = inv.tilde
    out = ["# Harness inventory", "", "Project: `%s`" % t(report["project"]), ""]
    out += ["## Findings", ""]
    for f in report["findings"]:
        out.append("- **%s** `%s` %s%s" % (f["severity"], f["id"], f["message"],
                                           " (%s)" % f["evidence"] if f["evidence"] else ""))
    if not report["findings"]:
        out.append("- none")
    out += ["", "## Settings files", "", "| scope | path | status | allow/ask/deny |", "|---|---|---|---|"]
    for s in report["settings"]:
        out.append("| %s | `%s` | %s | %s |" % (s["scope"], t(s["path"]), s["status"], s["counts"]))
    out += ["", "## Sandbox (effective)", "", "```json", json.dumps(report["sandbox"], indent=2), "```"]
    out += ["", "## Hooks", "", "| source | event | matcher | type | script | status | timeout | fail mode | canary |",
            "|---|---|---|---|---|---|---|---|---|"]
    for h in report["hooks"]:
        probe = h.get("probe", {})
        out.append("| %s | %s | %s | %s | `%s` | %s | %s | %s | %s |" % (
            h["source"], h["event"], h["matcher"] or "*", h["type"], t(h["script"] or h["command"])[:80],
            h["script_status"], h["timeout"] or "default", h.get("fail_mode", "not probed"),
            probe.get("canary", {}).get("result", "-")))
    out += ["", "## Plugin capability scan (network, process, obfuscation)", ""]
    out += ["- %s `%s:%d` %s `%s`" % (h["plugin"], h["file"], h["line"], h["kind"], h["token"])
            for h in report["capability_hits"]] or ["- no hits in scanned plugins"]
    out += ["", "## MCP entry points", ""]
    out += ["- %s `%s` %s" % (m["source"], m["name"], t(str(m["launch"]))) for m in report["mcp_servers"]] or \
        ["- none found (run `claude mcp list` for user-scope servers)"]
    if report.get("drift") is not None:
        out += ["", "## Drift since baseline", ""] + (["- " + c for c in report["drift"]] or ["- no change"])
    return "\n".join(out) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read-only inventory of a Claude Code harness.")
    parser.add_argument("--project", default=os.getcwd())
    parser.add_argument("--home", default=os.path.expanduser("~"))
    parser.add_argument("--settings", action="append", default=[], help="extra settings file as PATH=SCOPE")
    parser.add_argument("--no-managed", action="store_true", help="skip the system managed-settings locations")
    parser.add_argument("--plugin-root", action="append", default=[], help="directory to search for plugins")
    parser.add_argument("--all-plugins", action="store_true", help="include plugins not marked enabled")
    parser.add_argument("--probe-hooks", action="store_true", help="run gate hooks with malformed inputs")
    parser.add_argument("--probe-events", default=",".join(DEFAULT_PROBE_EVENTS))
    parser.add_argument("--probe-timeout", type=float, default=10.0)
    parser.add_argument("--baseline", help="previous --json output to diff against")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--out")
    args = parser.parse_args(argv)

    home = os.path.abspath(os.path.expanduser(args.home))
    project = os.path.abspath(os.path.expanduser(args.project))
    inv = Inventory(home)
    files = discover_settings(project, home, args.settings, not args.no_managed)
    analyze_settings(inv, files)
    sandbox = analyze_sandbox(inv, files)
    roots = args.plugin_root or [os.path.join(home, ".claude", "plugins")]
    plugins = find_plugins([r for r in roots if os.path.isdir(r)])
    enabled = enabled_plugin_names(files)
    records = collect_hooks(inv, files, plugins, enabled, project, args.all_plugins)
    if args.probe_hooks:
        probe_hooks(inv, records, set(e.strip() for e in args.probe_events.split(",") if e.strip()),
                    args.probe_timeout)
    hits = scan_plugins(inv, plugins, enabled, args.all_plugins)
    current = snapshot(inv, files, records, enabled)
    drift_list = None
    if args.baseline:
        with open(args.baseline, encoding="utf-8") as handle:
            drift_list = drift(current, json.load(handle))
    inv.findings.sort(key=lambda f: (SEVERITY_ORDER[f["severity"]], f["id"]))
    report = {
        "version": 1, "project": project, "findings": inv.findings, "sandbox": sandbox,
        "settings": [{"scope": f["scope"], "path": f["path"], "status": f["error"] or "ok",
                      "counts": "/".join(str(len(get(f["data"] or {}, "permissions." + k, []) or []))
                                         for k in ("allow", "ask", "deny"))} for f in files],
        "hooks": [{k: v for k, v in r.items() if k not in ("env", "plugin_root")} for r in records],
        "plugins": [{"name": p["name"], "root": p["root"], "enabled": enabled.get(p["name"])} for p in plugins],
        "capability_hits": hits, "mcp_servers": mcp_entry_points(project, plugins, enabled, args.all_plugins),
        "snapshot": current, "drift": drift_list,
    }
    text = json.dumps(report, indent=2, default=str) if args.json else render_markdown(inv, report)
    if args.json and home:
        text = text.replace(home, "~")
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(text)
        print("wrote %s" % args.out)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
