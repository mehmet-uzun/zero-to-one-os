# Python: pdb, scripted probes, debugpy, remote-pdb

## Choose the smallest debugger that reaches the bad frame

| Tool | When |
|---|---|
| `scripts/py_probe.py` | Agent shell, no TTY: record locals and expressions at breakpoints or on a crash, keep running |
| `breakpoint()` + pdb | Local, source edits fine, you can interact (pane) |
| `python3 -m pdb` | Launch an existing script under pdb without editing it |
| `python3 -m pdb -c continue` | Run normally, stop at the frame of an unhandled exception |
| `debugpy` | Headless or remote process, already running PID, IDE attach, thread-aware debugging |
| `remote-pdb` | A pdb prompt over a TCP socket; the most terminal-friendly way to trap a running service at one line |

## pdb commands

| Command | Action |
|---|---|
| `h` / `h cmd` | help |
| `n` | next line (step over) |
| `s` | step into |
| `r` | run until the current function returns |
| `c` | continue |
| `unt N` | continue until line N |
| `j N` | jump to line N (same function only) |
| `l` / `ll` | source around the current line / the whole function |
| `w` | stack trace (where) |
| `u` / `d` | move up / down the stack |
| `a` | arguments of the current function |
| `p expr` / `pp expr` | print / pretty-print |
| `display expr` | print expr at every stop |
| `b file:line` / `b func` | set a breakpoint |
| `b file:line, cond` | conditional breakpoint |
| `tbreak file:line` | one-shot breakpoint |
| `cl N` / `clear` | clear breakpoint N / all |
| `!stmt` | run any statement, including assignments (`!x = 42`) |
| `interact` | full Python REPL in the current scope (Ctrl+D returns) |
| `q` | quit (raises `BdbQuit` in the program) |

## Recipes

### Scripted probe (no TTY)

```bash
python3 "$SKILL_DIR/scripts/py_probe.py" --break 'pkg/orders.py:88:order.total < 0' \
  --eval 'order.items' --eval 'len(cache)' --max-hits 5 -- scripts/run_import.py data.csv
python3 "$SKILL_DIR/scripts/py_probe.py" --post-mortem --depth 4 -m pkg.cli sync --dry-run
python3 "$SKILL_DIR/scripts/py_probe.py" --break 'pkg/orders.py:88' -m pytest -q -p no:xdist tests/test_orders.py
```

Each hit is one JSON line: `event`, `hit`, `file`, `line`, `function`, `stack` (innermost first), `locals`, `eval`. A final `exit` line carries the target's status and hit count. Values are `repr` output truncated to `--maxlen`.

### pdb with piped commands

```bash
printf 'b pkg/orders.py:88\nc\np order.total\nw\nclear\ny\nc\n' | python3 -m pdb scripts/run_import.py data.csv
```

pdb reads commands from a non-TTY stdin line by line. End-of-file means quit, so clear breakpoints and finish with `c`; otherwise the next hit reads EOF and stops the program with `BdbQuit`. After the program ends, `python3 -m pdb` restarts it and quits on EOF; that is harmless.

### `breakpoint()` in source

```python
def compute(x, y):
    result = helper(x)
    breakpoint()   # pdb prompt here, locals available
    return result + y
```

Only useful when you can interact (a pane). Remove it before committing.

### Post-mortem

```bash
python3 -m pdb -c continue path/to/script.py      # stops in the frame that raised
PYTHONFAULTHANDLER=1 python3 path/to/script.py    # C-level crash or hang: dump Python stacks
```

```python
import pdb, sys
try:
    run()
except Exception:
    pdb.post_mortem(sys.exc_info()[2])
    raise
```

Global hook for a REPL or notebook:

```python
import sys
def hook(etype, value, tb):
    import pdb; pdb.post_mortem(tb)
sys.excepthook = hook
```

### pytest

Start without a debugger: `python3 -m pytest path/test_x.py::test_y -x -vv --tb=long --showlocals`. For an interactive prompt run a single test with capture and parallel workers off: `python3 -m pytest path/test_x.py::test_y -x -s -p no:xdist --pdb` (in a pane). Test wrappers that isolate the environment (clean `HOME`, stripped variables, per-file subprocesses) may hide the bug or swallow the prompt: reproduce with plain pytest first, then confirm under the wrapper. "Passes alone, fails in the suite": run the suite with `-x --pdb` so it stops at the first failure after state has accumulated.

## debugpy

Install outside the project, matching the target's Python version:

```bash
python3 -m pip install --target "$TMPDIR/dbgtools" debugpy remote-pdb
export PYTHONPATH="$TMPDIR/dbgtools${PYTHONPATH:+:$PYTHONPATH}"
python3 -c "import debugpy; print(debugpy.__version__, debugpy.__file__)"
```

Do not add it to a production environment or to the project's dependencies unless the project already wants it.

Pattern A, launch and wait (no source edit):

```bash
python3 -m debugpy --listen 127.0.0.1:5678 --wait-for-client path/to/script.py arg1
python3 -m debugpy --listen 127.0.0.1:5678 --wait-for-client -m package.module
```

Pattern B, source edit:

```python
import debugpy
debugpy.listen(("127.0.0.1", 5678))
debugpy.wait_for_client()   # without this, execution races ahead of the client
debugpy.breakpoint()        # optional: pause as soon as the client attaches
```

Pattern C, attach to a running PID (confirm the PID first):

```bash
python3 -m debugpy --listen 127.0.0.1:5678 --pid <pid>
```

Injection uses ptrace on Linux. If it is refused (`/proc/sys/kernel/yama/ptrace_scope` is 1 or higher, a container without `SYS_PTRACE`), tell the user and restart the target under Pattern A instead. Do not change kernel security settings.

### Clients

- IDE attach configuration (`launch.json` style):
  ```json
  {"name": "Attach", "type": "debugpy", "request": "attach",
   "connect": {"host": "127.0.0.1", "port": 5678}, "justMyCode": false,
   "pathMappings": [{"localRoot": "${workspaceFolder}", "remoteRoot": "/srv/app"}]}
  ```
- Minimal DAP client over the socket. A sketch for one-off automation (not exercised in this repository's checks): attach, set one breakpoint, wait for the stop, print the top frame's locals, continue.
  ```python
  import itertools, json, socket, sys

  sock = socket.create_connection(("127.0.0.1", 5678))
  reader = sock.makefile("rb")
  seq = itertools.count(1)
  backlog = []

  def send(command, arguments=None):
      n = next(seq)
      body = json.dumps({"seq": n, "type": "request", "command": command,
                         "arguments": arguments or {}}).encode()
      sock.sendall(b"Content-Length: %d\r\n\r\n" % len(body) + body)
      return n

  def read():
      length = 0
      while True:
          line = reader.readline().strip()
          if not line:
              break
          if line.lower().startswith(b"content-length:"):
              length = int(line.split(b":", 1)[1])
      return json.loads(reader.read(length))

  def request(command, arguments=None):
      n = send(command, arguments)
      while True:
          msg = read()
          if msg.get("type") == "response" and msg.get("request_seq") == n:
              if not msg.get("success"):
                  raise RuntimeError(msg.get("message"))
              return msg.get("body", {})
          backlog.append(msg)

  def wait_event(name):
      for i, msg in enumerate(backlog):
          if msg.get("event") == name:
              return backlog.pop(i)
      while True:
          msg = read()
          if msg.get("event") == name:
              return msg
          backlog.append(msg)

  path, line = sys.argv[1], int(sys.argv[2])
  request("initialize", {"adapterID": "python", "clientID": "probe"})
  send("attach", {})                      # the attach response may arrive only after configurationDone
  wait_event("initialized")
  request("setBreakpoints", {"source": {"path": path}, "breakpoints": [{"line": line}]})
  request("configurationDone")
  thread = wait_event("stopped")["body"]["threadId"]
  frame = request("stackTrace", {"threadId": thread, "levels": 5})["stackFrames"][0]
  scope = request("scopes", {"frameId": frame["id"]})["scopes"][0]
  for var in request("variables", {"variablesReference": scope["variablesReference"]})["variables"]:
      print(var["name"], "=", var["value"])
  request("continue", {"threadId": thread})
  request("disconnect", {})
  ```
  For repeated terminal work, remote-pdb is simpler.

## remote-pdb over a socket

```python
from remote_pdb import set_trace
set_trace(host="127.0.0.1", port=4444)   # blocks until a client connects
```

```bash
nc 127.0.0.1 4444                                           # interactive, in a pane
printf 'w\npp locals()\nc\n' | nc 127.0.0.1 4444            # scripted round
```

Trigger the code path (request, command, job), then connect. A persistent worker blocks only on the first trigger after each re-arm. End scripted rounds with `c`; closing the connection without it can quit the debugger inside the target.

## Python pitfalls

1. pdb under a capturing or parallel runner (pytest-xdist, per-file subprocess wrappers) shows no prompt and the test hangs.
2. `breakpoint()` in CI or any non-TTY context hangs the process. Never commit it.
3. `PYTHONBREAKPOINT=0` disables all `breakpoint()` calls; `echo $PYTHONBREAKPOINT` when one does not fire.
4. `debugpy.listen()` blocks only together with `wait_for_client()`.
5. Threads: pdb debugs the current thread only. Use debugpy (thread-aware) or `threading.settrace()` per thread.
6. asyncio: older Python versions cannot `await` at the pdb prompt; inspect pending work with `!import asyncio; asyncio.all_tasks()` from inside a running coroutine frame, or use `interact`.
7. `fork` and `multiprocessing`: pdb does not follow children. Each child needs its own trap (`remote-pdb` with a distinct port is easiest). Debug one process at a time.
8. A bug that depends on user config or credentials may not reproduce under a hermetic test wrapper.

## Verification checklist

- Debug tooling importable in the interpreter that runs the target (`python3 -c "import debugpy"`).
- Remote port listening: `lsof -nP -iTCP:5678 -sTCP:LISTEN` (or `ss -tlnp | grep 5678` on Linux).
- First breakpoint hits. If not: `PYTHONBREAKPOINT=0`, a capturing or parallel runner, wrong file path (symlinks, installed copy vs source tree), or execution finished before attach.
- `w` shows the expected stack.
- Cleanup: `rg -n 'breakpoint\(\)|set_trace\(|debugpy\.(listen|wait_for_client)|remote_pdb' --type py` finds nothing you added; the normal test run passes without a debugger.
