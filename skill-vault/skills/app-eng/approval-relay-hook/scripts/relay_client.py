#!/usr/bin/env python3
"""Hook-side client of an approval relay: forwards a permission prompt or a question
to a surface you own (phone, desktop app, chat bot) and prints the decision.

    relay_client.py --socket PATH [--budget SECONDS] [--forward]
    relay_client.py selftest

Register it for PermissionRequest, and for AskUserQuestion on PreToolUse with matcher
"AskUserQuestion". Set the hook timeout in settings to the budget plus 10 seconds.

Fail mode: OPEN AND SILENT. Any problem (no socket, wrong owner or mode, late or
malformed reply, id or fingerprint mismatch, unknown decision) prints nothing and
exits 0, so Claude Code asks in the terminal exactly as if no relay existed.

What it will print, and only this:
  PermissionRequest   allow  only when the reply carries explicit: true (a human action)
                      deny   always honoured
                      anything else: silence
  AskUserQuestion     allow + updatedInput with the original input plus validated
                      answers (keys must be the asked questions, values must be option
                      labels or short free text)
It never returns updatedPermissions: no rule is ever persisted from here.

Wire protocol (one JSON line each way over a Unix socket, local IPC, no network):
  request  {"v":1,"id":<nonce>,"event":..,"tool_name":..,"tool_input":<trimmed>,
            "cwd":..,"session_id":..,"fp":<sha256 of tool_name + canonical tool_input>}
  reply    {"v":1,"id":<same nonce>,"fp":<same fingerprint>,
            "decision":"allow"|"deny"|"ask"|"answer","explicit":true,"answers":{..}}
The decision is bound to the exact request by id and fingerprint, so a reply for another
prompt, or for the same tool with different arguments, is ignored.

The socket path comes from argv in settings, never from the hook payload. The payload is
only data: it is never passed to a shell or used to build a command. No shell, no
subprocess. Python 3.8+ standard library.

Waiting is the one deliberate exception to the "finish in under 500 ms" rule for gates:
only the two waiting events block up to --budget seconds; every other event is
forwarded (with --forward) within 300 ms and never waits.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import socket
import stat
import sys
import tempfile
import threading
import time

CONNECT_TIMEOUT = 0.3
FORWARD_BUDGET = 0.3
DEFAULT_BUDGET = 110.0
MAX_FIELD = 2000
MAX_REPLY = 65536
MAX_ANSWER = 500
DROPPED = ("tool_response", "transcript_path")


def fingerprint(tool_name, tool_input):
    body = json.dumps([tool_name, tool_input], sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def trim(value):
    if isinstance(value, str):
        return value if len(value) <= MAX_FIELD else value[:MAX_FIELD] + "..."
    if isinstance(value, list):
        return [trim(v) for v in value]
    if isinstance(value, dict):
        return {k: trim(v) for k, v in value.items()}
    return value


def private_path(path, want_socket):
    """Owner is us, no group or other access, not a symlink. Anything else: do not talk."""
    try:
        info = os.lstat(path)
    except OSError:
        return False
    if stat.S_ISLNK(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
        return False
    return stat.S_ISSOCK(info.st_mode) if want_socket else stat.S_ISDIR(info.st_mode)


def exchange(sock_path, request, budget, opener=None):
    """Send one line, read one line, all under one monotonic deadline. None on any problem.

    `opener` exists for the self test only (it hands back an already connected socket)."""
    if opener is None and not (private_path(os.path.dirname(os.path.abspath(sock_path)), False)
                               and private_path(sock_path, True)):
        return None
    deadline = time.monotonic() + budget
    conn = None
    try:
        if opener is None:
            conn = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            conn.settimeout(CONNECT_TIMEOUT)
            conn.connect(sock_path)
        else:
            conn = opener()
        conn.settimeout(max(0.05, deadline - time.monotonic()))
        conn.sendall((json.dumps(request, ensure_ascii=False) + "\n").encode("utf-8"))
        if budget <= FORWARD_BUDGET:
            return None
        buf = b""
        while b"\n" not in buf and len(buf) < MAX_REPLY:
            left = deadline - time.monotonic()
            if left <= 0:
                return None
            conn.settimeout(left)
            chunk = conn.recv(4096)
            if not chunk:
                break
            buf += chunk
        line = buf.split(b"\n", 1)[0]
        return json.loads(line.decode("utf-8")) if line and len(line) < MAX_REPLY else None
    except (OSError, ValueError):
        return None
    finally:
        if conn is not None:
            try:
                conn.close()
            except OSError:
                pass


def valid_answers(answers, tool_input):
    questions = tool_input.get("questions")
    if not isinstance(answers, dict) or not isinstance(questions, list) or not answers:
        return False
    asked = {}
    for q in questions:
        if isinstance(q, dict) and isinstance(q.get("question"), str):
            labels = {o.get("label") for o in q.get("options", []) if isinstance(o, dict)}
            asked[q["question"]] = (labels, bool(q.get("multiSelect")))
    for key, value in answers.items():
        if key not in asked:
            return False
        labels, multi = asked[key]
        items = value if isinstance(value, list) else [value]
        if isinstance(value, list) and not multi:
            return False
        if not items or not all(isinstance(i, str) and 0 < len(i) <= MAX_ANSWER for i in items):
            return False
    return True


def decide(payload, reply, request_id, fp):
    """Pure function: the JSON string to print, or None for silence."""
    if not isinstance(reply, dict) or reply.get("v") != 1:
        return None
    if reply.get("id") != request_id or reply.get("fp") != fp:
        return None
    event = payload.get("hook_event_name")
    tool_input = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}
    decision = reply.get("decision")
    if event == "PermissionRequest":
        if decision == "allow" and reply.get("explicit") is True:
            behavior = {"behavior": "allow"}
        elif decision == "deny":
            behavior = {"behavior": "deny", "message": "Denied through the approval relay."}
        else:
            return None
        return json.dumps({"hookSpecificOutput": {"hookEventName": "PermissionRequest", "decision": behavior}})
    if event == "PreToolUse" and payload.get("tool_name") == "AskUserQuestion":
        if decision == "answer" and reply.get("explicit") is True and valid_answers(reply.get("answers"), tool_input):
            updated = dict(tool_input)
            updated["answers"] = reply["answers"]
            return json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow",
                                                      "updatedInput": updated}})
    return None


def relay(payload, sock_path, budget, forward, opener=None):
    event = payload.get("hook_event_name")
    tool_name = payload.get("tool_name", "")
    tool_input = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}
    waits = event == "PermissionRequest" or (event == "PreToolUse" and tool_name == "AskUserQuestion")
    if not waits and not forward:
        return None
    request_id = os.urandom(16).hex()
    fp = fingerprint(tool_name, tool_input)
    slim = {k: v for k, v in payload.items() if k not in DROPPED}
    request = {"v": 1, "id": request_id, "event": event, "tool_name": tool_name,
               "tool_input": trim(tool_input), "cwd": slim.get("cwd", ""),
               "session_id": slim.get("session_id", ""), "fp": fp}
    reply = exchange(sock_path, request, budget if waits else FORWARD_BUDGET, opener)
    return decide(payload, reply, request_id, fp) if waits else None


def main(argv=None):
    parser = argparse.ArgumentParser(description="Approval relay hook client.")
    parser.add_argument("action", nargs="?", choices=["selftest"])
    parser.add_argument("--socket", help="path of the relay's Unix socket (user-owned, mode 0600, in a 0700 directory)")
    parser.add_argument("--budget", type=float, default=DEFAULT_BUDGET, help="seconds to wait for a human decision")
    parser.add_argument("--forward", action="store_true", help="also forward non-waiting events, fire and forget")
    args = parser.parse_args(argv)
    if args.action == "selftest":
        return selftest()
    try:
        if not args.socket:
            return 0
        raw = sys.stdin.buffer.read()
        if raw.startswith(b"\xef\xbb\xbf"):
            raw = raw[3:]
        payload = json.loads(raw.decode("utf-8"))
        if not isinstance(payload, dict):
            return 0
        out = relay(payload, args.socket, max(0.1, min(args.budget, 600.0)), args.forward)
        if out:
            sys.stdout.write(out + "\n")
            sys.stdout.flush()
    except Exception:
        pass
    return 0


# ---------------------------------------------------------------- self test

def _serve_pair(server_end, behaviour):
    """Throwaway relay end of a socket pair. behaviour(request) -> reply dict or None (silent)."""
    try:
        with server_end:
            server_end.settimeout(3)
            data = b""
            while b"\n" not in data:
                chunk = server_end.recv(4096)
                if not chunk:
                    return
                data += chunk
            reply = behaviour(json.loads(data.decode("utf-8")))
            if reply is not None:
                server_end.sendall((json.dumps(reply) + "\n").encode("utf-8"))
            else:
                time.sleep(1.5)
    except (OSError, ValueError):
        pass


def _opener(behaviour):
    def open_pair():
        client, server_end = socket.socketpair()
        threading.Thread(target=_serve_pair, args=(server_end, behaviour), daemon=True).start()
        return client
    return open_pair


def selftest():
    perm = {"hook_event_name": "PermissionRequest", "tool_name": "Bash", "tool_input": {"command": "npm test"},
            "cwd": "/work/acme", "session_id": "s1", "transcript_path": "/x"}
    ask = {"hook_event_name": "PreToolUse", "tool_name": "AskUserQuestion", "cwd": "/work/acme",
           "tool_input": {"questions": [{"question": "Which framework?", "header": "Framework", "multiSelect": False,
                                         "options": [{"label": "React", "description": "a"},
                                                     {"label": "Vue", "description": "b"}]}]}}
    results = []

    def reply_for(kind, **over):
        def behaviour(req):
            if kind == "silent":
                return None
            base = {"v": 1, "id": req["id"], "fp": req["fp"], "decision": kind, "explicit": True}
            if kind == "answer":
                base["answers"] = {"Which framework?": "Vue"}
            base.update(over)
            return base
        return behaviour

    def case(name, payload, behaviour, check, budget=1.0):
        out = relay(payload, "unused", budget, False, _opener(behaviour))
        results.append((name, bool(check(out))))

    case("allow with explicit click", perm, reply_for("allow"), lambda o: o and '"behavior": "allow"' in o)
    case("deny is honoured", perm, reply_for("deny"), lambda o: o and '"behavior": "deny"' in o)
    case("allow without explicit flag is ignored", perm, reply_for("allow", explicit=False), lambda o: o is None)
    case("wrong request id is ignored", perm, reply_for("allow", id="0" * 32), lambda o: o is None)
    case("wrong fingerprint is ignored", perm, reply_for("allow", fp="0" * 64), lambda o: o is None)
    case("ask reply leaves the terminal prompt", perm, reply_for("ask"), lambda o: o is None)
    case("silent relay times out quietly", perm, reply_for("silent"), lambda o: o is None, budget=0.6)
    case("answer maps to updatedInput", ask, reply_for("answer"),
         lambda o: o and json.loads(o)["hookSpecificOutput"]["updatedInput"]["answers"] == {"Which framework?": "Vue"}
         and json.loads(o)["hookSpecificOutput"]["updatedInput"]["questions"] == ask["tool_input"]["questions"])
    case("answer for an unasked question is ignored", ask, reply_for("answer", answers={"Other?": "x"}), lambda o: o is None)
    case("allow is never granted to a question", ask, reply_for("allow"), lambda o: o is None)
    case("non-waiting event without --forward is skipped", {"hook_event_name": "Stop"}, reply_for("allow"), lambda o: o is None)

    import subprocess
    with tempfile.TemporaryDirectory() as tmp:
        os.chmod(tmp, 0o700)
        sock = os.path.join(tmp, "r.sock")
        base = [sys.executable, os.path.abspath(__file__), "--socket", sock, "--budget", "2"]
        absent = subprocess.run(base, input=json.dumps(perm).encode(), stdout=subprocess.PIPE, timeout=5)
        results.append(("run 1: no relay, empty stdout, exit 0", absent.returncode == 0 and absent.stdout == b""))
        garbage = subprocess.run(base, input=b"{not json", stdout=subprocess.PIPE, timeout=5)
        results.append(("run 2: malformed input, empty stdout, exit 0", garbage.returncode == 0 and garbage.stdout == b""))
        os.chmod(tmp, 0o755)
        results.append(("loose directory mode is refused", not private_path(tmp, False)))
        os.chmod(tmp, 0o700)
        results.append(("private directory mode is accepted", private_path(tmp, False)))
        # Real Unix socket end to end, when the host lets this process bind one.
        server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            server.bind(sock)
        except OSError as err:
            print("  (real socket run skipped: bind not permitted here: %s)" % err.strerror)
            server = None
        if server is not None:
            os.chmod(sock, 0o600)
            server.listen(1)
            server.settimeout(5)

            def accept_once():
                try:
                    conn, _ = server.accept()
                    _serve_pair(conn, reply_for("allow"))
                except OSError:
                    pass
            threading.Thread(target=accept_once, daemon=True).start()
            allowed = subprocess.run(base, input=json.dumps(perm).encode(), stdout=subprocess.PIPE, timeout=8)
            ok = allowed.returncode == 0 and \
                json.loads(allowed.stdout)["hookSpecificOutput"]["decision"] == {"behavior": "allow"}
            results.append(("run 3: real socket allow, valid JSON on stdout", ok))
            server.close()

    failed = [n for n, ok in results if not ok]
    for name, ok in results:
        print("  %-52s %s" % (name, "ok" if ok else "FAIL"))
    print("selftest %s" % ("FAILED: " + ", ".join(failed) if failed else "passed"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
