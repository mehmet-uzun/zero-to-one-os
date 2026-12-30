#!/usr/bin/env python3
"""Run a terminal program in a real pty at a fixed size and save the capture.

Usage: tui_capture.py --out DIR [--cols 100] [--rows 30] [--wait 2.0]
                      [--input KEY]... -- <command> [args...]
Exit 0 on success, 2 on bad usage, 3 when no pty can be opened (some sandboxes).
--input accepts literal text plus {Enter} {Esc} {Tab} {Up} {Down} {Left} {Right} {CtrlC}.
The command runs as an argument list (no shell) with a temporary HOME.
Writes DIR/terminal.ansi (raw stream), DIR/terminal.txt (visible screen) and
DIR/metadata.json. The screen is rendered with the optional `pyte` package;
without it terminal.txt is an ANSI-stripped approximation and metadata says so.
Standard library otherwise. Offline.
"""
import json
import os
import pty
import select
import signal
import struct
import sys
import tempfile
import termios
import fcntl
import time

KEYS = {"{Enter}": "\r", "{Esc}": "\x1b", "{Tab}": "\t", "{Up}": "\x1b[A", "{Down}": "\x1b[B",
        "{Right}": "\x1b[C", "{Left}": "\x1b[D", "{CtrlC}": "\x03"}


def parse(argv):
    opts = {"out": None, "cols": 100, "rows": 30, "wait": 2.0, "inputs": [], "cmd": []}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--":
            opts["cmd"] = argv[i + 1:]
            break
        if a in ("--out", "--cols", "--rows", "--wait", "--input") and i + 1 < len(argv):
            v = argv[i + 1]
            if a == "--input":
                opts["inputs"].append(v)
            elif a == "--out":
                opts["out"] = v
            elif a == "--wait":
                opts["wait"] = float(v)
            else:
                opts[a[2:]] = int(v)
            i += 2
            continue
        raise ValueError(a)
    if not opts["out"] or not opts["cmd"]:
        raise ValueError("--out and a command are required")
    return opts


def drain(fd, buf, seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        r, _, _ = select.select([fd], [], [], 0.05)
        if r:
            try:
                data = os.read(fd, 65536)
            except OSError:
                return False
            if not data:
                return False
            buf.extend(data)
    return True


def render(raw, cols, rows):
    try:
        import pyte
    except ImportError:
        from tui_grid_check import strip_ansi
        return strip_ansi(raw.decode("utf-8", "replace")), "approximate (pyte not installed)"
    screen = pyte.Screen(cols, rows)
    stream = pyte.Stream(screen)
    stream.feed(raw.decode("utf-8", "replace"))
    return "\n".join(l.rstrip() for l in screen.display).rstrip("\n") + "\n", "pyte"


def main(argv):
    try:
        o = parse(argv)
    except (ValueError, IndexError) as e:
        sys.stderr.write(f"usage error: {e}\n")
        return 2
    os.makedirs(o["out"], exist_ok=True)
    home = tempfile.mkdtemp(prefix="tui-qa-home-")
    env = dict(os.environ, HOME=home, TERM="xterm-256color", COLUMNS=str(o["cols"]), LINES=str(o["rows"]))
    try:
        pid, fd = pty.fork()
    except OSError as e:
        sys.stderr.write(f"pty unavailable: {e}\n")
        return 3
    if pid == 0:
        try:
            os.execvpe(o["cmd"][0], o["cmd"], env)
        finally:
            os._exit(127)
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", o["rows"], o["cols"], 0, 0))
    raw = bytearray()
    alive = drain(fd, raw, o["wait"])
    for item in o["inputs"]:
        if not alive:
            break
        os.write(fd, KEYS.get(item, item).encode())
        alive = drain(fd, raw, o["wait"])
    if alive:
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    deadline = time.monotonic() + 2.0
    try:
        while os.waitpid(pid, os.WNOHANG) == (0, 0):
            if time.monotonic() > deadline:
                os.kill(pid, signal.SIGKILL)
                os.waitpid(pid, 0)
                break
            time.sleep(0.05)
    except (ChildProcessError, ProcessLookupError):
        pass
    text, how = render(bytes(raw), o["cols"], o["rows"])
    base = o["out"]
    with open(os.path.join(base, "terminal.ansi"), "wb") as f:
        f.write(raw)
    with open(os.path.join(base, "terminal.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    meta = {"command": o["cmd"], "cols": o["cols"], "rows": o["rows"], "inputs": o["inputs"],
            "renderer": how, "bytes": len(raw), "exitedBeforeInputsDone": not alive}
    with open(os.path.join(base, "metadata.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print(json.dumps(meta))
    return 0


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.exit(main(sys.argv[1:]))
