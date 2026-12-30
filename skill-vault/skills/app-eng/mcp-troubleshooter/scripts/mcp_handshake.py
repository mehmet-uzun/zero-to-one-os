#!/usr/bin/env python3
"""Read-only MCP handshake test for stdio and streamable-HTTP servers.

Sends initialize, notifications/initialized, tools/list (and optionally one
tools/call) and reports what came back. Never prints secret values.

Usage:
  mcp_handshake.py --stdio "npx -y @acme/docs-mcp@1.4.2" [--env KEY=VAL ...]
  mcp_handshake.py --http https://mcp.acme.example/mcp [--token-env ACME_TOKEN]
  add --call TOOL --args '{"q": "x"}' to call one tool (use a read-only tool)

Stdio notes: the child inherits the current environment. Stdout must carry
only JSON-RPC lines; any other stdout line is reported as a framing problem.
Exit codes: 0 handshake and tools/list succeeded, 1 failure, 2 usage error.
"""
import argparse
import json
import os
import queue
import shlex
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

PROTOCOL = "2025-06-18"
UA = "mcp-handshake/1.0"


def init_msg():
    return {"jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": PROTOCOL, "capabilities": {},
                       "clientInfo": {"name": "mcp-handshake", "version": "1.0"}}}


def summarize_tools(resp):
    tools = ((resp or {}).get("result") or {}).get("tools") or []
    names = [t.get("name", "?") for t in tools]
    print("tools/list: %d tools" % len(names))
    for n in names[:40]:
        print("  - " + n)
    if len(names) > 40:
        print("  ... %d more" % (len(names) - 40))
    return names


def report_result(label, resp, raw_len):
    if resp is None:
        print("%s: no response" % label)
        return False
    if "error" in resp:
        print("%s: JSON-RPC error %s" % (label, json.dumps(resp["error"])[:300]))
        return False
    print("%s: ok (%d chars)" % (label, raw_len))
    if raw_len > 100000:
        print("  warning: response over 100000 chars, hosts truncate large tool results")
    return True


# ---------------------------------------------------------------- stdio
def run_stdio(args):
    env = dict(os.environ)
    for kv in args.env or []:
        if "=" in kv:
            k, v = kv.split("=", 1)
            env[k] = v
    cmd = shlex.split(args.stdio)
    try:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, env=env)
    except FileNotFoundError:
        print("FAIL: command not found on PATH: %s" % cmd[0])
        return 1
    except Exception as e:  # noqa: BLE001
        print("FAIL: cannot start process: %s" % e)
        return 1

    out_q = queue.Queue()
    err_lines = []

    def pump_out():
        for line in iter(proc.stdout.readline, b""):
            out_q.put(line)
        out_q.put(None)

    def pump_err():
        for line in iter(proc.stderr.readline, b""):
            err_lines.append(line.decode("utf-8", "replace").rstrip())

    threading.Thread(target=pump_out, daemon=True).start()
    threading.Thread(target=pump_err, daemon=True).start()
    junk = []

    def send(obj):
        proc.stdin.write((json.dumps(obj) + "\n").encode())
        proc.stdin.flush()

    def recv(want_id, timeout):
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                line = out_q.get(timeout=max(0.05, deadline - time.time()))
            except queue.Empty:
                continue
            if line is None:
                return None, 0
            text = line.decode("utf-8", "replace").strip()
            if not text:
                continue
            try:
                msg = json.loads(text)
            except ValueError:
                junk.append(text[:120])
                continue
            if isinstance(msg, dict) and msg.get("id") == want_id:
                return msg, len(text)
        return None, 0

    ok = True
    try:
        send(init_msg())
        resp, n = recv(1, args.timeout)
        if not report_result("initialize", resp, n):
            ok = False
        else:
            info = resp["result"].get("serverInfo", {})
            print("  server: %s %s, protocol %s" % (info.get("name"), info.get("version"),
                                                   resp["result"].get("protocolVersion")))
            send({"jsonrpc": "2.0", "method": "notifications/initialized"})
            send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
            resp2, n2 = recv(2, args.timeout)
            if report_result("tools/list", resp2, n2):
                summarize_tools(resp2)
            else:
                ok = False
            if ok and args.call:
                send({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                      "params": {"name": args.call, "arguments": json.loads(args.args or "{}")}})
                resp3, n3 = recv(3, args.timeout)
                if not report_result("tools/call " + args.call, resp3, n3):
                    ok = False
                elif (resp3.get("result") or {}).get("isError"):
                    print("  tool returned isError=true")
    finally:
        try:
            proc.stdin.close()
        except Exception:  # noqa: BLE001
            pass
        try:
            proc.terminate()
            proc.wait(timeout=3)
        except Exception:  # noqa: BLE001
            proc.kill()

    if junk:
        print("FRAMING: %d non-JSON stdout line(s); stdout must carry only JSON-RPC. First: %r"
              % (len(junk), junk[0]))
        ok = False
    if err_lines:
        print("stderr tail:")
        for line in err_lines[-8:]:
            print("  " + line)
    print("RESULT: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


# ----------------------------------------------------------------- http
def parse_body(body, ctype):
    text = body.decode("utf-8", "replace")
    if "text/event-stream" in (ctype or ""):
        for line in text.splitlines():
            if line.startswith("data:"):
                try:
                    return json.loads(line[5:].strip())
                except ValueError:
                    continue
        return None
    try:
        return json.loads(text)
    except ValueError:
        return None


def http_post(url, payload, headers, timeout):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), method="POST")
    for k, v in headers.items():
        req.add_header(k, v)
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()
    except Exception as e:  # noqa: BLE001
        return 0, {}, str(e).encode()


def run_http(args):
    headers = {"Content-Type": "application/json",
               "Accept": "application/json, text/event-stream",
               "MCP-Protocol-Version": PROTOCOL, "User-Agent": UA}
    if args.token_env:
        tok = os.environ.get(args.token_env)
        if not tok:
            print("FAIL: environment variable %s is not set" % args.token_env)
            return 1
        headers["Authorization"] = "Bearer " + tok
    status, hdrs, body = http_post(args.http, init_msg(), headers, args.timeout)
    lower = {k.lower(): v for k, v in hdrs.items()}
    print("initialize: HTTP %s" % status)
    if status == 0:
        print("FAIL: connection error: " + body.decode()[:200])
        return 1
    if status in (401, 403):
        print("  www-authenticate: " + (lower.get("www-authenticate") or "(none)"))
        print("  hint: 401 with resource_metadata means OAuth discovery applies; "
              "bare 401 means a static token or other auth is expected")
        print("RESULT: FAIL (auth)")
        return 1
    resp = parse_body(body, lower.get("content-type"))
    if status != 200 or not report_result("initialize", resp, len(body)):
        print("  body: " + body[:300].decode("utf-8", "replace"))
        print("RESULT: FAIL")
        return 1
    info = resp["result"].get("serverInfo", {})
    print("  server: %s %s, protocol %s" % (info.get("name"), info.get("version"),
                                           resp["result"].get("protocolVersion")))
    sid = lower.get("mcp-session-id")
    if sid:
        headers["Mcp-Session-Id"] = sid
    http_post(args.http, {"jsonrpc": "2.0", "method": "notifications/initialized"},
              headers, args.timeout)
    s2, h2, b2 = http_post(args.http, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                           headers, args.timeout)
    l2 = {k.lower(): v for k, v in h2.items()}
    r2 = parse_body(b2, l2.get("content-type"))
    ok = report_result("tools/list", r2, len(b2))
    if ok:
        summarize_tools(r2)
    if ok and args.call:
        s3, h3, b3 = http_post(args.http, {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                                           "params": {"name": args.call,
                                                      "arguments": json.loads(args.args or "{}")}},
                               headers, args.timeout)
        r3 = parse_body(b3, {k.lower(): v for k, v in h3.items()}.get("content-type"))
        ok = report_result("tools/call " + args.call, r3, len(b3))
    print("RESULT: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--stdio", help="command line that starts a stdio server")
    g.add_argument("--http", help="streamable HTTP endpoint URL")
    ap.add_argument("--env", action="append", help="KEY=VAL for the stdio child (repeatable)")
    ap.add_argument("--token-env", help="name of an environment variable holding a bearer token (HTTP)")
    ap.add_argument("--call", help="tool name to call after tools/list (use a read-only tool)")
    ap.add_argument("--args", help="JSON arguments for --call")
    ap.add_argument("--timeout", type=float, default=20.0)
    args = ap.parse_args()
    sys.exit(run_stdio(args) if args.stdio else run_http(args))


if __name__ == "__main__":
    main()
