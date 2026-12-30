#!/usr/bin/env python3
"""config-change-guard: ConfigChange gate on the settings state, with an alert that outlives the session.

Event: ConfigChange (user_settings, project_settings, local_settings, skills; policy_settings is only logged).
The changed file is parsed and checked for the state it now holds, not for the difference to the last
snapshot (tamper-evident-audit-log keeps the difference rule in its strict profile):

  block  (exit 2: the change is not applied to the running session)
         bypassPermissions    permissions.defaultMode is "bypassPermissions"   sources: user, project, local
         sandbox_disable      sandbox.enabled is false                         sources: user
         disableAllHooks      disableAllHooks is true                          sources: all
         KEY.PATH=JSON        any extra rule from the profile, for example skipDangerousModePermissionPrompt=true
  warn   sandbox_disable_project   sandbox.enabled false in a project or local file
         invalid_json              the file does not parse
A block keeps only the running session safe: the file stays changed on disk and the next session loads it.
So every block and warning is also written as an open line to the alerts file (queues.alerts_file, in the
form the file already uses; a new file gets a header), where the next session brief and an audit see it.

Profile (~/.config/zero-to-one-os/profile.json, read through _am_profile.py):
  config_guard.block[]         rule names; a profile can only add, the three defaults stay
  config_guard.warn[]          rule names (defaults sandbox_disable_project, invalid_json)
  config_guard.block_sources   {"rule": ["user_settings", ...] or ["*"]}: where a block rule applies; [] switches
                               the rule off (block[] itself can only grow)
  gates.disabled[]             "config-change-guard" switches this hook off (a personal hook does the same)
  isolated_dirs[]              a change under an isolated directory names no path in the alert; with
                               own_ops_dir (default true) its log line goes to <dir>/.claude/ops/config-changes.jsonl
Record: one decision line through tamper-evident-audit-log (append_guard_decision; digest and metadata only,
nothing when MASTER_AUDIT_OFF=1), or the isolated directory's own log. File content is never written or printed.

Environment: MASTER_CONFIG_GUARD_OFF=1 disables the hook; AM_PROFILE points at another profile.
Commands: (no arguments) hook mode, JSON on stdin | check SOURCE FILE (prints the decision, writes nothing)
Exit codes in hook mode: 0 allowed (or logged only), 2 blocked. Stdlib only, no network, no jq or md5.
"""
import datetime
import hashlib
import importlib.util
import json
import os
import sys

NAME = "config-change-guard"
HERE = os.path.dirname(os.path.abspath(__file__))
MAX_STDIN = 1 << 20
MAX_FILE = 4 << 20
DEFAULT_SOURCES = {
    "bypassPermissions": ["user_settings", "project_settings", "local_settings"],
    "sandbox_disable": ["user_settings"],
    "disableAllHooks": ["*"],
}
DEFAULT_BLOCK = ["bypassPermissions", "sandbox_disable", "disableAllHooks"]
DEFAULT_WARN = ["sandbox_disable_project", "invalid_json"]
SETTINGS_FILES = {"user_settings": ("~", ".claude", "settings.json"),
                  "project_settings": ("{proj}", ".claude", "settings.json"),
                  "local_settings": ("{proj}", ".claude", "settings.local.json")}


def _load(filename, modname):
    try:
        spec = importlib.util.spec_from_file_location(modname, os.path.join(HERE, filename))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception:
        return None


def _dig(data, dotted):
    cur = data
    for k in dotted.split("."):
        if not isinstance(cur, dict) or k not in cur:
            return None, False
        cur = cur[k]
    return cur, True


def rule_hit(rule, data):
    """True when the parsed settings hold the state the rule names."""
    if rule == "bypassPermissions":
        return isinstance(data.get("permissions"), dict) and data["permissions"].get("defaultMode") == "bypassPermissions"
    if rule in ("sandbox_disable", "sandbox_disable_project"):
        return isinstance(data.get("sandbox"), dict) and data["sandbox"].get("enabled") is False
    if rule == "disableAllHooks":
        return data.get("disableAllHooks") is True
    if "=" in rule:
        key, _, want = rule.partition("=")
        try:
            want = json.loads(want)
        except ValueError:
            return False
        val, ok = _dig(data, key.strip())
        return ok and val == want
    return False


def settings_flags(source, data, rules):
    """(block flags, warn flags) for parsed settings data."""
    block = []
    for rule in rules["block"]:
        srcs = rules["sources"][rule] if rule in rules["sources"] else (DEFAULT_SOURCES.get(rule) or ["*"])
        if ("*" in srcs or source in srcs) and rule_hit(rule, data):
            block.append(rule)
    warn = []
    if "sandbox_disable_project" in rules["warn"] and source in ("project_settings", "local_settings") \
            and "sandbox_disable" not in block and rule_hit("sandbox_disable_project", data):
        warn.append("sandbox_disable_project")
    for rule in rules["warn"]:
        if rule not in ("sandbox_disable_project", "invalid_json") and rule not in block and rule_hit(rule, data):
            warn.append(rule)
    return block, warn


def rules_from(prof):
    cg = prof.get("config_guard") if isinstance(prof.get("config_guard"), dict) else {}
    block = [r for r in (cg.get("block") or DEFAULT_BLOCK) if isinstance(r, str)]
    for r in DEFAULT_BLOCK:  # a profile can only add block rules
        if r not in block:
            block.append(r)
    warn = [r for r in (cg.get("warn") if isinstance(cg.get("warn"), list) else DEFAULT_WARN) if isinstance(r, str)]
    sources = {k: [s for s in v if isinstance(s, str)] for k, v in (cg.get("block_sources") or {}).items()
               if isinstance(v, list)}
    return {"block": block, "warn": warn, "sources": sources}


def resolve_file(source, file_path, cwd):
    if file_path:
        return os.path.abspath(os.path.expanduser(str(file_path)))
    parts = SETTINGS_FILES.get(source)
    if not parts:
        return ""
    proj = os.environ.get("CLAUDE_PROJECT_DIR") or cwd or os.getcwd()
    first = os.path.expanduser("~") if parts[0] == "~" else proj
    return os.path.join(first, *parts[1:])


def inspect(source, path, rules):
    """{"valid", "sha256", "block", "warn"} for the file; never returns or prints content."""
    out = {"valid": "n/a", "sha256": None, "block": [], "warn": []}
    try:
        with open(path, "rb") as fh:
            raw = fh.read(MAX_FILE + 1)
    except (OSError, TypeError):
        return out
    out["sha256"] = hashlib.sha256(raw).hexdigest()
    if not path.endswith(".json") or source == "skills":
        return out
    try:
        data = json.loads(raw.decode("utf-8")) if raw.strip() else {}
        if not isinstance(data, dict):
            raise ValueError("not an object")
    except (ValueError, UnicodeDecodeError):
        out["valid"] = "false"
        if "invalid_json" in rules["warn"]:
            out["warn"] = ["invalid_json"]
        return out
    out["valid"] = "true"
    out["block"], out["warn"] = settings_flags(source, data, rules)
    return out


def isolation(prof_mod, prof, paths):
    """(isolated, own ops dir or None) for the first path that lies in an isolated directory."""
    if not prof_mod:
        return False, None
    try:
        st = prof_mod.isolation_state()
    except Exception:
        return True, None
    hits = [p for p in paths if p and prof_mod.is_isolated(p, st)]
    if not hits:
        return False, None
    if st.get("error"):
        return True, None
    home = os.path.expanduser("~")
    for item in prof.get("isolated_dirs") or []:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            continue
        root = item["path"]
        root = home + root[1:] if root.startswith("~") else root
        if prof_mod.under_any(hits[0], [root]) and item.get("own_ops_dir", True):
            return True, os.path.join(os.path.abspath(root), ".claude", "ops")
    return True, None


def write_alert(prof_mod, prof, text, level):
    path = ((prof.get("queues") or {}).get("alerts_file")) or os.path.join(os.path.expanduser("~"), ".claude", "ops", "alerts.md")
    try:
        if not os.path.exists(path):
            d = os.path.dirname(path)
            if d:
                os.makedirs(d, mode=0o700, exist_ok=True)
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write("# Ops alerts\n\n")
        if prof_mod:
            prof_mod.append_alert(text, NAME, level=level, path=path)
        else:
            stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            with open(path, "a", encoding="utf-8") as fh:
                fh.write("- [ ] %s | %s | %s: %s\n" % (stamp, NAME, level.upper(), " ".join(text.split())))
    except OSError:
        pass
    return path


def record(payload, decision, res, path, ops_dir):
    reasons = res["block"] + res["warn"]
    if ops_dir:
        line = {"ts": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "ev": "config-change",
                "session": payload.get("session_id"), "cwd": payload.get("cwd"), "source": payload.get("source"),
                "file": path, "sha256": res["sha256"], "valid": res["valid"], "decision": decision}
        if res["block"]:
            line["block"] = ",".join(res["block"])
        if res["warn"]:
            line["warn"] = ",".join(res["warn"])
        try:
            os.makedirs(ops_dir, mode=0o700, exist_ok=True)
            fd = os.open(os.path.join(ops_dir, "config-changes.jsonl"), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            with os.fdopen(fd, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(line, ensure_ascii=False) + "\n")
        except OSError:
            pass
        return
    audit = _load("tamper-evident-audit-log.py", "tamper_evident_audit_log")
    if audit:
        audit.append_guard_decision(NAME, decision, dict(payload, hook_event_name="ConfigChange"), reasons)


def evaluate(payload, write=True):
    """Returns (exit code, stderr text, details). write=False computes the decision only."""
    if os.environ.get("MASTER_CONFIG_GUARD_OFF") == "1" or not isinstance(payload, dict):
        return 0, "", {}
    prof_mod = _load("_am_profile.py", "am_profile")
    try:
        prof = prof_mod.load() if prof_mod else {}
    except Exception:
        prof = {}
    if NAME in ((prof.get("gates") or {}).get("disabled") or []):
        return 0, "", {"skipped": "gates.disabled"}
    source = str(payload.get("source") or "")
    if not source:
        return 0, "", {}
    cwd = payload.get("cwd") or ""
    path = resolve_file(source, payload.get("file_path"), cwd)
    rules = rules_from(prof)
    res = inspect(source, path, rules) if path else {"valid": "n/a", "sha256": None, "block": [], "warn": []}
    blocked = bool(res["block"]) and source != "policy_settings"
    decision = "block" if blocked else ("warn" if (res["warn"] or res["block"]) else "allow")
    details = dict(res, decision=decision, file=path)
    if not write:
        return (2 if blocked else 0), "", details
    isolated, ops_dir = isolation(prof_mod, prof, [path, cwd, os.environ.get("CLAUDE_PROJECT_DIR") or ""])
    where = "an isolated directory (details in its own ops log)" if isolated else (path or source)
    record(payload, decision, res, path, ops_dir if isolated else None)
    alerts = ""
    if blocked:
        alerts = write_alert(prof_mod, prof, "%s change was not applied in this session (%s). The file still holds it and "
                                             "the next session loads it: %s. Revert it unless the user approved it."
                             % (source, ",".join(res["block"]), where), "block")
    elif decision == "warn":
        alerts = write_alert(prof_mod, prof, "%s change has %s: %s" % (source, ",".join(res["warn"] + res["block"]), where),
                             "warn")
    details["alerts_file"] = alerts
    if blocked:
        return 2, "%s: %s change blocked (%s). Details: %s\n" % (NAME, source, ",".join(res["block"]), alerts), details
    return 0, "", details


def main():
    argv = sys.argv[1:]
    if argv[:1] == ["check"] and len(argv) == 3:
        code, _msg, det = evaluate({"source": argv[1], "file_path": argv[2], "cwd": os.getcwd()}, write=False)
        print(json.dumps({"decision": det.get("decision"), "block": det.get("block"), "warn": det.get("warn"),
                          "valid": det.get("valid")}))
        return code
    if argv:
        print(__doc__, file=sys.stderr)
        return 0 if argv[0] in ("-h", "--help") else 2
    try:
        raw = sys.stdin.read(MAX_STDIN + 1)
        payload = json.loads(raw) if raw.strip() and len(raw) <= MAX_STDIN else None
    except Exception:
        return 0
    try:
        code, msg, _det = evaluate(payload)
    except Exception:
        return 0  # a broken hook never blocks the session
    if msg:
        sys.stderr.write(msg)
    return code


if __name__ == "__main__":
    sys.exit(main())
