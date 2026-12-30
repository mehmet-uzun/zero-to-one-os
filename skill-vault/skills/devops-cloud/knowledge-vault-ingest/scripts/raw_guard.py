#!/usr/bin/env python3
"""Optional PreToolUse hook for a knowledge vault.

Denies, inside any folder that holds SCHEMA.md and wiki/ (a vault):
  - Write, Edit or MultiEdit on an EXISTING file under raw/ (adding a new raw file is allowed)
  - a change to wiki/log.md that is not a pure append

Everything else passes. Fail-open: on any error it exits 0 with no output.
Shell commands (Bash) are not inspected; this is a guard rail, not a sandbox.

Register in the vault's .claude/settings.json (see references/enforcement.md):
  {"hooks": {"PreToolUse": [{"matcher": "Write|Edit|MultiEdit",
     "hooks": [{"type": "command", "command": "python3 \"<skill-dir>/scripts/raw_guard.py\"", "timeout": 5}]}]}}
"""
import json
import sys
from pathlib import Path


def vault_of(path: Path):
    for cand in path.parents:
        if (cand / "SCHEMA.md").is_file() and (cand / "wiki").is_dir():
            return cand
    return None


def deny(reason: str) -> None:
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason}}))


def appends_only(tool: str, ti: dict, path: Path) -> bool:
    """True only when the change adds text after the current end of the log."""
    try:
        current = path.read_text(encoding="utf-8")
    except OSError:
        return True
    if tool == "Write":
        return ti.get("content", "").startswith(current)
    edits = ti.get("edits") if tool == "MultiEdit" else [ti]
    for e in edits or []:
        old_s, new_s = e.get("old_string", ""), e.get("new_string", "")
        if e.get("replace_all") or not old_s.strip() or not new_s.startswith(old_s):
            return False
        # The anchor must be the end of the file; an insertion in the middle rewrites history.
        if not current.rstrip().endswith(old_s.rstrip()):
            return False
        current = current.rstrip()[: len(current.rstrip()) - len(old_s.rstrip())] + new_s
    return True


def main() -> int:
    try:
        data = json.loads(sys.stdin.read() or "{}")
        tool = data.get("tool_name", "")
        if tool not in ("Write", "Edit", "MultiEdit"):
            return 0
        ti = data.get("tool_input") or {}
        fp = str(ti.get("file_path") or "").replace("\\", "/")
        if not fp:
            return 0
        path = Path(fp)
        if not path.is_absolute():
            path = Path(data.get("cwd") or ".") / path
        path = path.resolve()
        vault = vault_of(path)
        if vault is None:
            return 0
        rel = path.relative_to(vault).parts
        if rel and rel[0] == "raw" and path.exists():
            deny(f"raw/ is immutable: {'/'.join(rel)} already exists. Save a corrected copy as a new "
                 "dated file beside it and point the source page at the new file.")
            return 0
        if rel == ("wiki", "log.md") and path.exists() and not appends_only(tool, ti, path):
            deny("wiki/log.md is append-only: add a new '## [YYYY-MM-DD] op | title' entry at the end "
                 "(append_log.py) instead of changing earlier entries.")
        return 0
    except Exception:
        return 0


if __name__ == "__main__":
    sys.exit(main())
