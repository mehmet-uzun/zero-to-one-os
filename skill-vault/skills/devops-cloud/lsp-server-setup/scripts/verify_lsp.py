#!/usr/bin/env python3
"""Real LSP roundtrip: start the server, open one file, wait for diagnostics, shut down.

Usage:
  python3 verify_lsp.py <file> [--timeout SECONDS]            server chosen from lsp_servers.json by extension
  python3 verify_lsp.py <file> --cmd <binary> [args...]       explicit server command (argument list, no shell)

Exit codes: 0 OK (server initialized and the file was opened; diagnostics count printed),
            1 FAIL (started but did not answer or crashed), 2 usage error or server not installed.
The server runs in the file's project directory (nearest parent with a marker file, else the file's directory).
Nothing is written. First start of some servers (jdtls, julia, elixir-ls) can take minutes: raise --timeout.
"""
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MARKERS = (".git", "package.json", "pyproject.toml", "go.mod", "Cargo.toml", "pom.xml", "build.gradle",
           "Package.swift", "compile_commands.json", "mix.exs", "Gemfile", "composer.json", "pubspec.yaml")


def pick_server(path):
    ext = os.path.splitext(path)[1].lower()
    with open(os.path.join(HERE, "lsp_servers.json"), encoding="utf-8") as fh:
        for s in json.load(fh)["servers"]:
            if s["role"] == "primary" and ext in s["extensions"]:
                return [s["command"]] + s["args"], s["extensions"][ext], s.get("env") or {}
    return None, None, {}


def project_root(path):
    cur = os.path.dirname(os.path.abspath(path))
    start = cur
    while True:
        if any(os.path.exists(os.path.join(cur, m)) for m in MARKERS):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            return start
        cur = parent


def send(proc, msg):
    body = json.dumps(msg).encode("utf-8")
    proc.stdin.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
    proc.stdin.flush()


def reader(stream, out):
    try:
        while True:
            length = None
            while True:
                line = stream.readline()
                if not line:
                    out.put(None)
                    return
                line = line.strip()
                if not line:
                    break
                if line.lower().startswith(b"content-length:"):
                    length = int(line.split(b":")[1])
            if length is None:
                continue
            out.put(json.loads(stream.read(length).decode("utf-8")))
    except Exception:
        out.put(None)


def verify(cmd, language_id, file_path, timeout, env_extra=None):
    root = project_root(file_path)
    env = dict(os.environ)
    env.update(env_extra or {})
    proc = subprocess.Popen(cmd, cwd=root, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL)
    inbox = queue.Queue()
    threading.Thread(target=reader, args=(proc.stdout, inbox), daemon=True).start()
    uri = "file://" + os.path.abspath(file_path)
    with open(file_path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    deadline = time.time() + timeout
    state = {"init": False, "diag": None}

    def pump(until):
        while time.time() < deadline and not until():
            try:
                msg = inbox.get(timeout=0.2)
            except queue.Empty:
                continue
            if msg is None:
                return False
            if "method" in msg and "id" in msg:  # server request: answer minimally
                if msg["method"] == "workspace/configuration":
                    result = [None] * len(msg.get("params", {}).get("items", []))
                else:
                    result = None
                send(proc, {"jsonrpc": "2.0", "id": msg["id"], "result": result})
            elif msg.get("id") == 1:
                state["init"] = "error" not in msg
                if not state["init"]:
                    return False
            elif msg.get("method") == "textDocument/publishDiagnostics" and msg["params"].get("uri") == uri:
                state["diag"] = len(msg["params"].get("diagnostics", []))
        return True

    try:
        send(proc, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "processId": os.getpid(), "rootUri": "file://" + root, "capabilities": {},
            "workspaceFolders": [{"uri": "file://" + root, "name": os.path.basename(root)}]}})
        alive = pump(lambda: state["init"])
        if not state["init"]:
            return 1, "FAIL: no initialize answer within %ds%s" % (timeout, "" if alive else " (server exited)")
        send(proc, {"jsonrpc": "2.0", "method": "initialized", "params": {}})
        send(proc, {"jsonrpc": "2.0", "method": "textDocument/didOpen", "params": {"textDocument": {
            "uri": uri, "languageId": language_id, "version": 1, "text": text}}})
        pump(lambda: state["diag"] is not None)
        if state["diag"] is None:
            return 0, "OK: initialized and opened %s; no diagnostics message before timeout (some servers publish only on change)" % file_path
        return 0, "OK: initialized, opened %s, %d diagnostics" % (file_path, state["diag"])
    except (BrokenPipeError, OSError) as exc:
        return 1, "FAIL: %s" % exc
    finally:
        try:
            send(proc, {"jsonrpc": "2.0", "id": 99, "method": "shutdown", "params": None})
            send(proc, {"jsonrpc": "2.0", "method": "exit"})
        except Exception:
            pass
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()


def main(argv):
    timeout = 60
    if "--timeout" in argv:
        i = argv.index("--timeout")
        try:
            timeout = int(argv[i + 1])
        except (IndexError, ValueError):
            print(__doc__)
            return 2
        argv = argv[:i] + argv[i + 2:]
    explicit = None
    if "--cmd" in argv:
        i = argv.index("--cmd")
        explicit = argv[i + 1:]
        argv = argv[:i]
    if len(argv) != 1 or not os.path.isfile(argv[0]) or (explicit is not None and not explicit):
        print(__doc__)
        return 2
    path = argv[0]
    env_extra = {}
    if explicit:
        cmd, lang = explicit, os.path.splitext(path)[1].lstrip(".") or "plaintext"
    else:
        cmd, lang, env_extra = pick_server(path)
        if cmd is None:
            print("no known server for %s; pass --cmd" % path)
            return 2
    if shutil.which(cmd[0]) is None:
        print("language server not installed: %s (see references/servers.md)" % cmd[0])
        return 2
    code, message = verify(cmd, lang, path, timeout, env_extra)
    print(message)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
