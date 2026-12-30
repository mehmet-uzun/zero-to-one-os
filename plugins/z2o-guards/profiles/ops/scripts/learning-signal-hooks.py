#!/usr/bin/env python3
"""learning-signal-hooks: deterministic learning signals, no LLM, fail-open, never blocks.

One script, dispatched on hook_event_name:
  UserPromptSubmit   correction phrase (EN/TR) in the prompt -> one-line lesson reminder, once per session
  PostToolUse Bash   strict error pattern in the output       -> one-line reminder, once per session
  PostToolUseFailure Bash  failed command, broad pattern list  -> same reminder (shares the once-per-session slot)
  PostToolUse Skill  every Skill call is appended to the usage ledger (JSONL); silent
  Stop               optional (LEARNING_STOP_NUDGE=1): if a correction was seen this session and lesson-capture
                     was never called, continue the turn once; the next stop always passes

The hook only produces signals. It decides nothing and stays silent when nothing matches.

State and ledger: ${CLAUDE_PLUGIN_DATA:-${XDG_STATE_HOME:-~/.local/state}/learning-signals}/
  skill-usage.jsonl   {ts, session, project, skill, ok}; project is a hash of the working directory, no paths
  sessions/<id>.json  once-per-session flags (swept after 14 days)
Environment: LEARNING_SIGNALS_OFF=1 (all off), LEARNING_CORRECTION_HINT=0, LEARNING_ERROR_HINT=0,
  LEARNING_SKILL_LEDGER=0, LEARNING_STOP_NUDGE=1 (opt-in).
Self-test: python3 learning-signal-hooks.py --self-test
"""
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

CORRECTION_PATTERNS = [
    # English
    r"\bthat'?s (?:not right|wrong|incorrect)\b", r"\bno,? (?:that|this|it)(?:'s| is)? (?:not|wrong)\b",
    r"\b(?:i|we) (?:already )?(?:told|said)(?: you)?\b", r"\bnot like that\b", r"\bdon'?t (?:do|use|add|touch|ever)\b.{0,40}\b(?:again|ever)\b",
    r"\bstop (?:doing|adding|using|changing)\b", r"\bfrom now on\b", r"\b(?:always|never) (?:use|do|add|run|commit|touch|write)\b",
    r"\bi (?:prefer|want you to)\b", r"\bwhy did you\b", r"\bagain\?",
    r"\bremember (?:this|that)\b", r"\bsave (?:this )?as a lesson\b",
    # Turkish
    r"\bhay[ıi]r,? (?:yanl[ıi][şs]|olmad[ıi])", r"\byanl[ıi][şs] (?:yapt[ıi]n|olmu[şs])", r"\bbir daha yapma\b", r"\bbunu (?:yapma|kullanma)\b",
    r"\bher zaman\b.{0,40}\b(?:kullan|yap)", r"\basla\b.{0,40}\b(?:yapma|kullanma|ekleme)", r"\bders olarak kaydet\b",
    r"\bsana (?:s[öo]yledim|demi[şs]tim)\b", r"\bbu b[öo]yle olmaz\b", r"\bbundan sonra\b", r"\btercihim\b", r"\bneden .{0,30}yapt[ıi]n\b",
]
CORRECTION_RE = re.compile("|".join(CORRECTION_PATTERNS), re.I)

# Strict: usable on successful commands (stack traces and tool-chain failures, not bare words like "error:").
ERROR_STRICT = [
    r"Traceback \(most recent call last\)", r"\bnpm ERR!", r"\bpnpm ERR!", r"^panic:", r"segmentation fault",
    r"core dumped", r"\bModuleNotFoundError\b", r"\bCannot find module\b", r"\bcommand not found\b",
    r"\bBuild failed\b", r"\bCompilation failed\b",
]
# Broad: used only when the harness already reports the command as failed.
ERROR_BROAD = ERROR_STRICT + [
    r"\berror:", r"\bERROR:", r"\bFATAL:", r"\bfatal:", r"\bPermission denied\b", r"No such file or directory",
    r"\bENOENT\b", r"\bEACCES\b", r"\bECONNREFUSED\b", r"\bETIMEDOUT\b", r"\bSyntaxError\b", r"\bTypeError\b",
    r"\bImportError\b", r"\bFAILED\b", r"\bTest failed\b",
]
ERROR_EXCLUDE = re.compile(
    r"error[-_]capture|error_handler|errorHandler|error\.log|console\.error|catch \(err|\.error\(|no error|without error|error-free|learning-signal", re.I)
STRICT_RE = re.compile("|".join(ERROR_STRICT), re.M)
BROAD_RE = re.compile("|".join(ERROR_BROAD), re.M)

REMINDERS = {
    "correction": "[learning-signal] The user's message looks like a correction or lasting preference. If it is a durable rule, use the lesson-capture skill to queue ONE rule candidate (never write rules directly).",
    "error": "[learning-signal] A command error was detected. If fixing it needed real investigation and the cause could recur, use lesson-capture to queue the root cause; ignore your own sandbox or typo errors.",
}


def state_root():
    base = os.environ.get("CLAUDE_PLUGIN_DATA")
    if base:
        return Path(base) / "learning-signals"
    return Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state") / "learning-signals"


def project_id(cwd):
    return hashlib.sha1(os.path.abspath(cwd or os.getcwd()).encode()).hexdigest()[:10]


def load_state(root, sid):
    try:
        return json.loads((root / "sessions" / f"{sid}.json").read_text())
    except Exception:
        return {}


def save_state(root, sid, st):
    d = root / "sessions"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{sid}.json").write_text(json.dumps(st))
    # sweep old session files, cheap and bounded
    now = time.time()
    for i, p in enumerate(d.iterdir()):
        if i > 200:
            break
        try:
            if now - p.stat().st_mtime > 14 * 86400:
                p.unlink()
        except OSError:
            pass


def ctx(event, text):
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}


def response_text(payload):
    r = payload.get("tool_response")
    parts = []
    if isinstance(r, dict):
        for k in ("stdout", "stderr", "output", "error"):
            v = r.get(k)
            if isinstance(v, str):
                parts.append(v)
    elif isinstance(r, str):
        parts.append(r)
    if isinstance(payload.get("error"), str):
        parts.append(payload["error"])
    return "\n".join(parts)[:20000]


def handle(payload, root):
    if os.environ.get("LEARNING_SIGNALS_OFF") == "1":
        return None
    event = payload.get("hook_event_name") or ""
    sid = re.sub(r"[^A-Za-z0-9_-]", "", str(payload.get("session_id") or "nosession"))[:64] or "nosession"
    st = load_state(root, sid)

    if event == "UserPromptSubmit":
        if os.environ.get("LEARNING_CORRECTION_HINT") == "0" or st.get("correction_hint"):
            return None
        prompt = payload.get("prompt") or ""
        if len(prompt) > 4000 or prompt.lstrip().startswith("/"):
            return None
        if not CORRECTION_RE.search(prompt):
            return None
        st["correction_hint"] = True
        st["correction_pending"] = True
        save_state(root, sid, st)
        return ctx(event, REMINDERS["correction"])

    if event in ("PostToolUse", "PostToolUseFailure"):
        tool = payload.get("tool_name")
        if tool == "Skill":
            if os.environ.get("LEARNING_SKILL_LEDGER") == "0" or event != "PostToolUse":
                return None
            name = str((payload.get("tool_input") or {}).get("skill") or "")[:120]
            if not name:
                return None
            root.mkdir(parents=True, exist_ok=True)
            row = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "session": sid,
                   "project": project_id(payload.get("cwd")), "skill": name, "ok": True}
            with open(root / "skill-usage.jsonl", "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row) + "\n")
            if name.split(":")[-1] == "lesson-capture":
                st["correction_pending"] = False
                save_state(root, sid, st)
            return None
        if tool == "Bash":
            if os.environ.get("LEARNING_ERROR_HINT") == "0" or st.get("error_hint"):
                return None
            text = response_text(payload)
            if not text or ERROR_EXCLUDE.search(text):
                return None
            rx = BROAD_RE if event == "PostToolUseFailure" else STRICT_RE
            if not rx.search(text):
                return None
            st["error_hint"] = True
            save_state(root, sid, st)
            return ctx(event, REMINDERS["error"])
        return None

    if event == "Stop":
        if os.environ.get("LEARNING_STOP_NUDGE") != "1" or payload.get("stop_hook_active"):
            return None
        if not st.get("correction_pending") or st.get("stop_nudged"):
            return None
        st["stop_nudged"] = True
        save_state(root, sid, st)
        return {"decision": "block", "reason": "[learning-signal] This session contained a correction but no lesson was queued. "
                "Queue one rule candidate with lesson-capture, or reply that nothing is worth recording. This check runs once."}
    return None


def self_test():
    import tempfile
    root = Path(tempfile.mkdtemp()) / "ls"
    cases = [
        ({"hook_event_name": "UserPromptSubmit", "session_id": "a", "prompt": "hayır yanlış, bir daha yapma bunu"}, True),
        ({"hook_event_name": "UserPromptSubmit", "session_id": "a", "prompt": "from now on never use tabs"}, False),  # once per session
        ({"hook_event_name": "UserPromptSubmit", "session_id": "b", "prompt": "please add a unit test"}, False),
        ({"hook_event_name": "PostToolUse", "session_id": "c", "tool_name": "Bash", "tool_response": {"stdout": "Traceback (most recent call last)\n x"}}, True),
        ({"hook_event_name": "PostToolUse", "session_id": "d", "tool_name": "Bash", "tool_response": {"stdout": "grep: error: in docs"}}, False),
        ({"hook_event_name": "PostToolUseFailure", "session_id": "e", "tool_name": "Bash", "error": "Permission denied"}, True),
        ({"hook_event_name": "PostToolUse", "session_id": "f", "tool_name": "Skill", "tool_input": {"skill": "git-commit"}}, False),
    ]
    bad = 0
    for p, want in cases:
        got = handle(p, root) is not None
        if got != want:
            bad += 1
            print("FAIL", p)
    rows = (root / "skill-usage.jsonl").read_text().strip().splitlines()
    if len(rows) != 1 or json.loads(rows[0])["skill"] != "git-commit":
        bad += 1
        print("FAIL ledger", rows)
    os.environ["LEARNING_STOP_NUDGE"] = "1"
    if handle({"hook_event_name": "Stop", "session_id": "a"}, root) is None:
        bad += 1
        print("FAIL stop nudge")
    if handle({"hook_event_name": "Stop", "session_id": "a"}, root) is not None:
        bad += 1
        print("FAIL stop once")
    print("self-test:", "OK" if not bad else f"{bad} failure(s)")
    return 1 if bad else 0


def main():
    if "--self-test" in sys.argv:
        return self_test()
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        out = handle(payload, state_root())
        if out:
            sys.stdout.write(json.dumps(out, ensure_ascii=False))
    except Exception:
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
