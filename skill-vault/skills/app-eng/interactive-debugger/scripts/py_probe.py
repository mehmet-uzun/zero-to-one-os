#!/usr/bin/env python3
"""Scripted breakpoints for Python without a TTY.

Runs a script or module under the stdlib debugger core (bdb). At every hit of a
breakpoint it records the location, a short call stack, the local variables and
any requested expressions as one JSON line, then continues. Nothing waits for
keyboard input, so it works from an agent shell, CI or a pipe.

Usage:
  py_probe.py [options] -- path/to/script.py [args...]
  py_probe.py [options] -m package.module [args...]

Options:
  --break FILE:LINE[:COND]   breakpoint, repeatable; COND is a Python expression
  --eval EXPR                expression evaluated in the paused frame, repeatable
  --max-hits N               stop recording after N hits, then run to the end (default 5)
  --depth N                  stack frames to record, innermost first (default 8)
  --maxlen N                 truncate each value repr to N characters (default 200)
  --post-mortem              on an uncaught exception, record locals of the failing frames
  --out PATH                 write JSON lines to PATH instead of stderr

Exit code: the target's exit code; 2 for usage errors.
Standard library only (Python 3.8+).
"""
import argparse
import bdb
import json
import os
import re
import reprlib
import runpy
import sys
import types

BREAK_RE = re.compile(r"^(?P<file>.+?):(?P<line>\d+)(?::(?P<cond>.+))?$")
RUNNER = "<py_probe>"
INTERNAL = {os.path.abspath(__file__), bdb.__file__, runpy.__file__, RUNNER}


class Probe(bdb.Bdb):
    def __init__(self, opts, out):
        super().__init__()
        self.opts = opts
        self.out = out
        self.hits = 0
        self.started = False
        self.done = False
        self.rep = reprlib.Repr()
        self.rep.maxstring = opts.maxlen
        self.rep.maxother = opts.maxlen
        self.rep.maxlevel = 3
        self.rep.maxlist = self.rep.maxtuple = self.rep.maxset = self.rep.maxdict = 20

    def emit(self, event):
        self.out.write(json.dumps(event, default=str) + "\n")
        self.out.flush()

    def show(self, value):
        try:
            text = self.rep.repr(value)
        except Exception as exc:  # broken __repr__ in user code
            return "<repr failed: %s>" % type(exc).__name__
        limit = self.opts.maxlen
        return text if len(text) <= limit else text[:max(limit - 3, 1)] + "..."

    @staticmethod
    def internal(frame):
        name = frame.f_code.co_filename
        return name in INTERNAL or name.startswith("<frozen runpy")

    def frame_locals(self, frame):
        result = {}
        module_level = frame.f_code.co_name == "<module>"
        for name, value in frame.f_locals.items():
            if name.startswith("__") and name.endswith("__"):
                continue
            if module_level and isinstance(value, (types.ModuleType, types.FunctionType, type)):
                continue
            result[name] = self.show(value)
        return result

    def stack(self, frame):
        frames = []
        while frame is not None and frame is not self.botframe and len(frames) < self.opts.depth:
            if not self.internal(frame):
                frames.append({"file": frame.f_code.co_filename, "line": frame.f_lineno,
                               "function": frame.f_code.co_name})
            frame = frame.f_back
        return frames

    def evaluate(self, frame):
        values = {}
        for expr in self.opts.eval:
            try:
                values[expr] = self.show(eval(expr, frame.f_globals, frame.f_locals))
            except Exception as exc:
                values[expr] = "<error: %s: %s>" % (type(exc).__name__, exc)
        return values

    def user_line(self, frame):
        if not self.started:
            # bdb stops on the first line of the target; only record it if a breakpoint is there.
            self.started = True
            if not self.break_here(frame):
                self.set_continue()
                return
        if self.done:
            self.set_continue()
            return
        self.hits += 1
        self.emit({"event": "break", "hit": self.hits,
                   "file": frame.f_code.co_filename, "line": frame.f_lineno,
                   "function": frame.f_code.co_name,
                   "stack": self.stack(frame), "locals": self.frame_locals(frame),
                   "eval": self.evaluate(frame)})
        if self.hits >= self.opts.max_hits:
            self.done = True
            self.clear_all_breaks()
        self.set_continue()

    def post_mortem(self, tb):
        frames = []
        while tb is not None:
            if not self.internal(tb.tb_frame):
                frames.append(tb.tb_frame)
            tb = tb.tb_next
        record = []
        for frame in reversed(frames[-self.opts.depth:]):
            record.append({"file": frame.f_code.co_filename, "line": frame.f_lineno,
                           "function": frame.f_code.co_name, "locals": self.frame_locals(frame)})
        return record


VALUE_OPTS = {"--break", "--eval", "--max-hits", "--depth", "--maxlen", "--out"}


def split_target(argv):
    """Split probe options from the target so target flags (pytest -q, ...) pass through."""
    i = 0
    while i < len(argv):
        token = argv[i]
        if token == "--":
            return argv[:i], None, argv[i + 1:]
        if token == "-m":
            if i + 1 >= len(argv):
                return argv, None, []
            return argv[:i], argv[i + 1], argv[i + 2:]
        i += 2 if token in VALUE_OPTS else 1
    return argv, None, []


def parse(argv):
    own, module, target = split_target(argv)
    parser = argparse.ArgumentParser(
        prog="py_probe.py", description="Scripted Python breakpoints",
        usage="py_probe.py [options] -- script.py [args...] | py_probe.py [options] -m module [args...]")
    parser.add_argument("--break", dest="breaks", action="append", default=[], metavar="FILE:LINE[:COND]")
    parser.add_argument("--eval", action="append", default=[], metavar="EXPR")
    parser.add_argument("--max-hits", type=int, default=5)
    parser.add_argument("--depth", type=int, default=8)
    parser.add_argument("--maxlen", type=int, default=200)
    parser.add_argument("--post-mortem", action="store_true")
    parser.add_argument("--out", metavar="PATH")
    opts = parser.parse_args(own)
    opts.module, opts.target = module, target
    if not opts.module and not opts.target:
        parser.error("give a script after -- or a module with -m")
    if not opts.breaks and not opts.post_mortem:
        parser.error("give at least one --break or --post-mortem")
    return opts


def main(argv=None):
    opts = parse(sys.argv[1:] if argv is None else argv)
    out = open(opts.out, "a", encoding="utf-8") if opts.out else sys.stderr
    probe = Probe(opts, out)

    if opts.module:
        sys.argv = [opts.module] + opts.target
        sys.path.insert(0, os.getcwd())
        code = compile("import runpy as _r; _r.run_module(%r, run_name='__main__', alter_sys=True)"
                       % opts.module, RUNNER, "exec")
        env = {"__name__": "__probe__", "__builtins__": __builtins__}
    else:
        script = os.path.abspath(opts.target[0])
        if not os.path.isfile(script):
            print("py_probe: no such script: %s" % script, file=sys.stderr)
            return 2
        sys.argv = [script] + opts.target[1:]
        sys.path[0] = os.path.dirname(script)
        with open(script, "rb") as handle:
            code = compile(handle.read(), script, "exec")
        env = {"__name__": "__main__", "__file__": script, "__builtins__": __builtins__}

    for spec in opts.breaks:
        match = BREAK_RE.match(spec)
        if not match:
            print("py_probe: bad --break %r (want FILE:LINE[:COND])" % spec, file=sys.stderr)
            return 2
        filename = os.path.abspath(match.group("file"))
        error = probe.set_break(filename, int(match.group("line")), cond=match.group("cond"))
        if error:
            print("py_probe: %s" % error, file=sys.stderr)
            return 2

    status = 0
    try:
        probe.run(code, env, env)
    except SystemExit as exc:
        status = exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)
    except bdb.BdbQuit:
        status = 1
    except BaseException as exc:  # the target crashed
        status = 1
        event = {"event": "exception", "type": type(exc).__name__, "message": str(exc)}
        if opts.post_mortem:
            event["frames"] = probe.post_mortem(exc.__traceback__)
        probe.emit(event)
    finally:
        sys.settrace(None)
    probe.emit({"event": "exit", "status": status, "hits": probe.hits})
    if opts.out:
        out.close()
    return status


if __name__ == "__main__":
    sys.exit(main())
