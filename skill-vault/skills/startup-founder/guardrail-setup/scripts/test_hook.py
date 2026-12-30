#!/usr/bin/env python3
"""Run a hook command against a sample event and check its decision.

    test_hook.py sample EVENT[:TOOL] [--set key=value ...]      print a sample input
    test_hook.py run --cmd "<hook command>" (--sample EVENT[:TOOL] | --input FILE)
                 [--set key=value ...] [--expect DECISION] [--timeout S]
                 [--project-dir DIR] [--plugin-root DIR] [--malformed]

DECISION is one of: allow, deny, ask, defer, block, none.
    deny/ask/allow/defer   PreToolUse hookSpecificOutput.permissionDecision
                           (exit 2 counts as deny)
    block                  top-level decision "block" on Stop, PostToolUse,
                           UserPromptSubmit and similar (exit 2 counts as block)
    none                   no decision: exit 0 with no decision field

--set fills tool_input fields for tool events (command=..., file_path=...)
and top-level fields otherwise (prompt=..., stop_hook_active=true).
--malformed sends invalid JSON to show whether the hook fails open (exit 0)
or closed (deny/ask), so the choice is deliberate.

The command runs through /bin/sh -c, like a shell-form hook, with
CLAUDE_PROJECT_DIR, CLAUDE_PLUGIN_ROOT and a temporary CLAUDE_ENV_FILE set.
It reports exit code, duration, parsed JSON and format problems: top-level
`decision` on PreToolUse, a missing hookEventName, exit 1 (does not block),
JSON written to stderr, and runs slower than 500 ms.

Exit codes: 0 expectation met (or none given), 1 expectation failed or the
hook timed out, 2 usage error. Python 3.8+ standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time

TOOL_EVENTS = {"PreToolUse", "PostToolUse", "PostToolUseFailure", "PermissionRequest", "PermissionDenied"}
SAMPLE_TOOL_INPUT = {
    "Bash": {"command": "npm test", "description": "Run tests", "timeout": 120000, "run_in_background": False},
    "Write": {"file_path": "/tmp/example-project/src/app.py", "content": "print('hello')\n"},
    "Edit": {"file_path": "/tmp/example-project/src/app.py", "old_string": "hello", "new_string": "hi", "replace_all": False},
    "Read": {"file_path": "/tmp/example-project/README.md"},
    "WebFetch": {"url": "https://example.com/", "prompt": "summarise"},
}


def coerce(value):
    low = value.lower()
    if low in ("true", "false"):
        return low == "true"
    try:
        return int(value)
    except ValueError:
        return value


def build_sample(spec, sets, project_dir):
    event, _, tool = spec.partition(":")
    data = {
        "session_id": "test-session",
        "transcript_path": os.path.join(tempfile.gettempdir(), "test-transcript.jsonl"),
        "cwd": project_dir,
        "permission_mode": "default",
        "hook_event_name": event,
    }
    if event in TOOL_EVENTS:
        tool = tool or "Bash"
        data["tool_name"] = tool
        data["tool_input"] = dict(SAMPLE_TOOL_INPUT.get(tool, {}))
        data["tool_use_id"] = "toolu_test"
        if event == "PostToolUse":
            data["tool_response"] = {"success": True}
    elif event == "UserPromptSubmit":
        data["prompt"] = "Example prompt"
    elif event in ("Stop", "SubagentStop"):
        data["stop_hook_active"] = False
        data["last_assistant_message"] = "Done."
    elif event == "SessionStart":
        data["source"] = "startup"
    for item in sets or []:
        if "=" not in item:
            raise ValueError("--set expects key=value, got %r" % item)
        key, value = item.split("=", 1)
        if event in TOOL_EVENTS and key not in data:
            data["tool_input"][key] = coerce(value)
        else:
            data[key] = coerce(value)
    return data


def decide(event, code, parsed):
    """Return (decision, problems)."""
    problems = []
    decision = "none"
    if parsed is not None and not isinstance(parsed, dict):
        problems.append("stdout JSON is not an object; Claude Code treats it as plain text")
        parsed = None
    hso = (parsed or {}).get("hookSpecificOutput")
    if isinstance(hso, dict):
        if hso.get("hookEventName") != event:
            problems.append("hookSpecificOutput.hookEventName should be %r (got %r)" % (event, hso.get("hookEventName")))
        if hso.get("permissionDecision"):
            decision = hso["permissionDecision"]
            if event != "PreToolUse":
                problems.append("permissionDecision is a PreToolUse field; %s ignores it" % event)
    top = (parsed or {}).get("decision")
    if top is not None:
        if event == "PreToolUse":
            problems.append("top-level 'decision' on PreToolUse is deprecated; put permissionDecision inside hookSpecificOutput")
            decision = {"approve": "allow", "block": "deny"}.get(top, decision)
        elif top == "block":
            decision = "block"
    if code == 2:
        decision = "deny" if event == "PreToolUse" else "block"
    elif code not in (0,) and decision == "none":
        problems.append("exit %d without valid JSON is a non-blocking error: the action proceeds. Use exit 2 or a JSON decision to block" % code)
    return decision, problems


def cmd_sample(args):
    try:
        print(json.dumps(build_sample(args.spec, args.set, args.project_dir), indent=2))
    except ValueError as err:
        sys.stderr.write("%s\n" % err)
        return 2
    return 0


def cmd_run(args):
    if not args.sample and not args.input and not args.malformed:
        sys.stderr.write("give --sample EVENT[:TOOL], --input FILE or --malformed\n")
        return 2
    event = None
    if args.malformed:
        payload = "{not json"
        event = (args.sample or "PreToolUse").partition(":")[0]
    elif args.input:
        with open(args.input, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        for item in args.set or []:
            key, _, value = item.partition("=")
            (data.setdefault("tool_input", {}) if data.get("hook_event_name") in TOOL_EVENTS else data)[key] = coerce(value)
        payload = json.dumps(data)
        event = data.get("hook_event_name", "PreToolUse")
    else:
        try:
            data = build_sample(args.sample, args.set, args.project_dir)
        except ValueError as err:
            sys.stderr.write("%s\n" % err)
            return 2
        payload = json.dumps(data)
        event = data["hook_event_name"]

    with tempfile.TemporaryDirectory(prefix="hook-test-") as tmp:
        env = dict(os.environ)
        env["CLAUDE_PROJECT_DIR"] = args.project_dir
        if args.plugin_root:
            env["CLAUDE_PLUGIN_ROOT"] = args.plugin_root
        env_file = os.path.join(tmp, "env")
        env["CLAUDE_ENV_FILE"] = env_file
        start = time.monotonic()
        try:
            proc = subprocess.run(["/bin/sh", "-c", args.cmd], input=payload, capture_output=True,
                                  text=True, timeout=args.timeout, cwd=args.project_dir, env=env)
        except subprocess.TimeoutExpired:
            print("TIMEOUT after %ss: a timed-out PreToolUse command hook does not block; the call proceeds" % args.timeout)
            return 1
        elapsed = (time.monotonic() - start) * 1000
        env_written = open(env_file).read() if os.path.exists(env_file) else ""

    stdout, stderr = proc.stdout.strip(), proc.stderr.strip()
    parsed = None
    if stdout.startswith("{") and stdout.endswith("}"):
        try:
            parsed = json.loads(stdout)
        except ValueError:
            pass
    decision, problems = decide(event, proc.returncode, parsed)
    if stdout.startswith("{") and stdout.endswith("}") and parsed is None:
        problems.append("stdout looks like JSON but does not parse: non-blocking error, the action proceeds")
    if stderr.startswith("{") and "permissionDecision" in stderr:
        problems.append("decision JSON was written to stderr; Claude Code reads JSON only from stdout")
    if elapsed > 500:
        problems.append("took %.0f ms; keep gates under 500 ms" % elapsed)

    print("event:     %s%s" % (event, " (malformed input)" if args.malformed else ""))
    print("exit:      %d" % proc.returncode)
    print("duration:  %.0f ms" % elapsed)
    print("decision:  %s" % decision)
    if parsed is not None:
        print("stdout:    %s" % json.dumps(parsed)[:400])
    elif stdout:
        print("stdout:    %s" % stdout[:400])
    if stderr:
        print("stderr:    %s" % stderr[:400])
    if env_written:
        print("env file:  %s" % env_written.strip()[:200])
    for problem in problems:
        print("problem:   %s" % problem)
    if args.malformed:
        posture = "fails OPEN (no decision)" if decision in ("none", "allow") else "fails CLOSED (%s)" % decision
        print("posture:   %s" % posture)
    if args.expect:
        if decision != args.expect:
            print("EXPECTATION FAILED: wanted %s, got %s" % (args.expect, decision))
            return 1
        print("expectation met: %s" % args.expect)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run a hook command against a sample event.",
                                     formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = parser.add_subparsers(dest="command")

    p = sub.add_parser("sample")
    p.add_argument("spec", help="EVENT or EVENT:TOOL, e.g. PreToolUse:Bash")
    p.add_argument("--set", action="append")
    p.add_argument("--project-dir", default=os.getcwd())
    p.set_defaults(func=cmd_sample)

    p = sub.add_parser("run")
    p.add_argument("--cmd", required=True, help="the hook command, as written in settings")
    p.add_argument("--sample", help="EVENT or EVENT:TOOL")
    p.add_argument("--input", help="a JSON input file instead of a sample")
    p.add_argument("--set", action="append")
    p.add_argument("--expect", choices=["allow", "deny", "ask", "defer", "block", "none"])
    p.add_argument("--timeout", type=float, default=10.0)
    p.add_argument("--project-dir", default=os.getcwd())
    p.add_argument("--plugin-root")
    p.add_argument("--malformed", action="store_true", help="send invalid JSON to see fail-open or fail-closed")
    p.set_defaults(func=cmd_run)

    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_help()
        return 2
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
