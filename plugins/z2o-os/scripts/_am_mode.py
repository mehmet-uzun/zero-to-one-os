"""_am_mode: guard mode and the attended check, shared by the zero-to-one-os guard hooks.

Byte copies: plugins/{core,guards-code,guards-social,commands,guards-ops}/scripts/_am_mode.py (plugins cannot import
each other; tests/test_guard_simplify.py checks the copies are equal). Edit all five together. Stdlib only, no writes.

mode()            "strict" or "normal": MASTER_GUARD_PROFILE (normal|strict) > profile guard.mode > "normal".
                  Profile file: $AM_PROFILE > $XDG_CONFIG_HOME/zero-to-one-os/profile.json >
                  ~/.config/zero-to-one-os/profile.json. A missing, broken or unknown value reads as "normal".
attended(payload) False when MASTER_GUARD_UNATTENDED=1, CLAUDE_OPS_PROFILE=unattended or the payload's
                  permission_mode is dontAsk; True otherwise, bypassPermissions, auto and acceptEdits included.
                  Who is at the keyboard comes from how the session was started (ops-runner sets the variable),
                  not from the permission mode.

Rule 2 (push, publish, paid call, standing config) asks only prompt in auto and default modes. Measured 291026:
in an interactive bypassPermissions session a PreToolUse hook that returned permissionDecision "ask" showed no
prompt and the call ran, so in bypass mode only "deny" enforces. There the agent asks in chat by policy before
a rule 2 action; no hook can stand in for that answer.
"""
import json
import os

MODES = ("normal", "strict")


def _on(name):
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


def profile_path():
    p = os.environ.get("AM_PROFILE")
    if p:
        return os.path.expanduser(p)
    x = os.environ.get("XDG_CONFIG_HOME")
    base = os.path.expanduser(x) if x else os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "zero-to-one-os", "profile.json")


def mode():
    env = os.environ.get("MASTER_GUARD_PROFILE", "").strip().lower()
    if env in MODES:
        return env
    try:
        with open(profile_path(), encoding="utf-8") as fh:
            g = (json.load(fh) or {}).get("guard") or {}
        m = str(g.get("mode") or "").strip().lower() if isinstance(g, dict) else ""
    except (OSError, ValueError, AttributeError):
        m = ""
    return m if m in MODES else "normal"


def strict():
    return mode() == "strict"


def attended(payload=None):
    if _on("MASTER_GUARD_UNATTENDED"):
        return False
    if os.environ.get("CLAUDE_OPS_PROFILE", "").strip().lower() == "unattended":
        return False
    return not (isinstance(payload, dict) and payload.get("permission_mode") == "dontAsk")
