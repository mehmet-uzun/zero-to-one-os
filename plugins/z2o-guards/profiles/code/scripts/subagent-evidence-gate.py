#!/usr/bin/env python3
"""subagent-evidence-gate: SubagentStop hook that refuses a worker's bare "PASS" or "done".

A worker subagent (default agent type: scoped-task-worker) may only finish when its final message
carries a sentinel line

    EVIDENCE_RECORDED: <path>

and <path> is an existing, non-empty regular file inside the working directory whose content looks
like real evidence (command output, test log, diff or measurement). Otherwise the hook returns
{"decision": "block", "reason": ...} and the subagent continues with the reason as its next
instruction.

Rules
  - The sentinel line is read from the LAST matching line of last_assistant_message. The message text
    is data: only the path token is taken from it, never executed, never passed to a shell.
  - The path is resolved with realpath against the hook's cwd and must stay inside that directory
    (no .., no symlink escape). Absolute paths are accepted when they resolve inside the directory.
  - The file must be a regular file with at least 40 non-whitespace characters in its first 64 KB,
    and must not be only a trivial verdict token (PASS, OK, DONE, SUCCESS) repeated.
  - A message that reports a stop status without claiming work (a line starting with NEEDS_CONTEXT,
    BLOCKED or ESCALATE) is allowed through: there is nothing to evidence.
  - stop_hook_active true (the worker was already sent back once): allow. A second block would loop,
    so the second stop is fail-open.
  - Any error, bad input, other event, other agent type: silent exit 0 (fail-open). No network, no
    subprocess, no writes. Runs in a few milliseconds.

Environment
  MASTER_EVIDENCE_GATE=off            disable the hook (also 0, false, no)
  MASTER_EVIDENCE_GATE_TYPES=a,b      agent types the gate applies to (default scoped-task-worker)

Modes
  (no arguments)   hook mode, reads the SubagentStop JSON from stdin, always exits 0.
  --self-test      builds a temp directory and checks allowed and blocked cases; exit 0 when all pass.

Policy entry point: evaluate(payload) returns the hook output dict or None.
"""
import json
import os
import re
import sys
import tempfile

DEFAULT_TYPES = ("scoped-task-worker",)
MIN_NONSPACE = 40
READ_LIMIT = 65536
SENTINEL = re.compile(r"^\s*EVIDENCE_RECORDED\s*:\s*(.+?)\s*$", re.MULTILINE)
STOP_STATUS = re.compile(r"^\s*(NEEDS_CONTEXT|BLOCKED|ESCALATE)\b", re.MULTILINE)
TRIVIAL = {"pass", "passed", "ok", "okay", "done", "success", "succeeded", "true"}

HOW = (
    "Run the verification command, save its real output (test log, diff, measurement) to a file inside "
    "the working directory, and end your final message with a line: EVIDENCE_RECORDED: <relative path>. "
    "A bare PASS or done is not accepted. If you cannot produce evidence, report BLOCKED or NEEDS_CONTEXT "
    "with the reason instead."
)


def _off():
    return os.environ.get("MASTER_EVIDENCE_GATE", "").strip().lower() in ("off", "0", "false", "no")


def _types():
    raw = os.environ.get("MASTER_EVIDENCE_GATE_TYPES", "")
    items = tuple(t.strip() for t in raw.split(",") if t.strip())
    return items or DEFAULT_TYPES


def _clean_path(token):
    token = token.strip().strip("`'\"")
    if token.startswith("<") and token.endswith(">"):
        return ""  # unfilled placeholder such as <path>
    return token


def _inside(root, path):
    try:
        return os.path.commonpath([root, path]) == root
    except ValueError:
        return False


def _check_file(token, cwd):
    """Return an error string, or None when the evidence file is acceptable."""
    if not token or "\x00" in token or len(token) > 512:
        return "the path after EVIDENCE_RECORDED is empty or invalid"
    root = os.path.realpath(cwd)
    full = os.path.realpath(token if os.path.isabs(token) else os.path.join(root, token))
    if not _inside(root, full):
        return "the evidence path resolves outside the working directory"
    if not os.path.isfile(full):
        return "the evidence file does not exist or is not a regular file"
    try:
        with open(full, "rb") as fh:
            data = fh.read(READ_LIMIT)
    except OSError:
        return "the evidence file cannot be read"
    text = data.decode("utf-8", "replace")
    compact = "".join(text.split())
    if len(compact) < MIN_NONSPACE:
        return "the evidence file is empty or too short to be real output"
    words = {w.strip(".:!;,").lower() for w in text.split()}
    if words <= TRIVIAL:
        return "the evidence file contains only a verdict word, not output"
    return None


def evaluate(payload):
    if _off() or not isinstance(payload, dict):
        return None
    if payload.get("hook_event_name") != "SubagentStop":
        return None
    if payload.get("stop_hook_active"):
        return None
    # Plugin agent'ları hook girdisine kapsamlı adla gelir ("z2o-os:scoped-task-worker"); karşılaştırma son parçayla yapılır.
    if str(payload.get("agent_type") or "").split(":")[-1] not in _types():
        return None
    msg = payload.get("last_assistant_message")
    if not isinstance(msg, str):
        return None
    if STOP_STATUS.search(msg):
        return None
    found = SENTINEL.findall(msg)
    cwd = payload.get("cwd") if isinstance(payload.get("cwd"), str) and payload.get("cwd") else os.getcwd()
    if not found:
        problem = "the final message has no EVIDENCE_RECORDED line"
    else:
        problem = _check_file(_clean_path(found[-1]), cwd)
    if problem is None:
        return None
    return {"decision": "block", "reason": "Evidence gate: %s. %s" % (problem, HOW)}


def _hook():
    try:
        out = evaluate(json.load(sys.stdin))
    except Exception:
        out = None
    if out:
        sys.stdout.write(json.dumps(out))
    return 0


def _self_test():
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, ".evidence"))
        good = os.path.join(tmp, ".evidence", "run.txt")
        with open(good, "w") as fh:
            fh.write("pytest -q\n" + "tests/test_a.py ....\n" * 5 + "5 passed in 0.12s\n")
        triv = os.path.join(tmp, "triv.txt")
        with open(triv, "w") as fh:
            fh.write("PASS\n" * 20)
        outside = tempfile.NamedTemporaryFile("w", delete=False, suffix=".txt")
        outside.write("x" * 200)
        outside.close()
        link = os.path.join(tmp, "link.txt")
        os.symlink(outside.name, link)

        def case(name, msg, want_block, **extra):
            nonlocal ok
            payload = {"hook_event_name": "SubagentStop", "agent_type": "scoped-task-worker", "cwd": tmp,
                       "stop_hook_active": False, "last_assistant_message": msg}
            payload.update(extra)
            got = evaluate(payload)
            blocked = bool(got and got.get("decision") == "block")
            if blocked != want_block:
                ok = False
            print(("ok  " if blocked == want_block else "FAIL"), name, "->", "block" if blocked else "allow")

        case("valid receipt", "done\nEVIDENCE_RECORDED: .evidence/run.txt", False)
        case("absolute inside", "EVIDENCE_RECORDED: `%s`" % good, False)
        case("bare PASS", "PASS", True)
        case("missing file", "EVIDENCE_RECORDED: .evidence/none.txt", True)
        case("trivial content", "EVIDENCE_RECORDED: triv.txt", True)
        case("dotdot escape", "EVIDENCE_RECORDED: ../../etc/hosts", True)
        case("symlink escape", "EVIDENCE_RECORDED: link.txt", True)
        case("placeholder", "EVIDENCE_RECORDED: <path>", True)
        case("blocked status", "BLOCKED: need the staging URL", False)
        case("second stop", "PASS", False, stop_hook_active=True)
        case("plugin-scoped agent type", "PASS", True, agent_type="z2o-os:scoped-task-worker")
        case("other agent type", "PASS", False, agent_type="Explore")
        case("empty agent type", "PASS", False, agent_type="")
        case("last line wins", "EVIDENCE_RECORDED: .evidence/none.txt\nEVIDENCE_RECORDED: .evidence/run.txt", False)
        case("wrong event", "PASS", False, hook_event_name="Stop")
        os.unlink(outside.name)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(_self_test() if "--self-test" in sys.argv[1:] else _hook())
