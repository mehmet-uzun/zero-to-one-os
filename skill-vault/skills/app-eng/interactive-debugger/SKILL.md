---
name: interactive-debugger
description: "Use to drive a real debugger from a non-TTY agent shell: set breakpoints, step through, attach to a running process or inspect locals post-mortem. breakpoint, attach debugger, pdb, debugpy, node inspect, lldb, gdb; debugger bağla, adım adım çalıştır"
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Interactive Debugger

Get real breakpoints, stack and local-variable state out of Python, Node.js or native programs from an agent shell that has no terminal, by choosing a scripted, socket or pane mode instead of an interactive prompt that hangs.

## When to use

- You need intermediate state a log line cannot reach cheaply: a closure variable, a deep object, the value at the Nth loop iteration, the frame right before a crash.
- You need the call path into a function, or the frame where an async chain hangs.
- A long-lived process (server, daemon, worker) misbehaves and cannot be restarted cleanly: attach to it.
- Post-mortem: an exception or crash happened and you want locals at the failing frame, or a core dump needs a backtrace.
- You want state at many breakpoints across one run without stopping (scripted probes, tracepoints).
- A Node CPU profile or heap snapshot must be captured without DevTools open.

## When not to use

- A print or log, or `pytest -vv --tb=long --showlocals`, answers the question in under a minute.
- The root-cause workflow itself (repro loop, hypotheses, regression test): `debug-root-cause`. It sends you here when a breakpoint beats ten log lines.
- Slowness, memory growth or CPU diagnosis: `perf-investigator` (this skill only captures the Node profile or snapshot it asks for).
- Driving some other interactive CLI or REPL: `terminal-session-control`.
- Page JavaScript inside a browser: use browser developer tools or the browser automation methods.

## Requirements

- Python: `pdb` and `bdb` from the standard library; [scripts/py_probe.py](scripts/py_probe.py) needs nothing else.
- Node.js: `node inspect` is built in; [scripts/cdp_probe.mjs](scripts/cdp_probe.mjs) needs Node 22+ (built-in `WebSocket` and `fetch`), no npm packages.
- Optional: `debugpy`, `remote-pdb` (Python) and `chrome-remote-interface` (Node). Install them into a throwaway directory outside the repository, never as a project dependency unless the project already declares them. See the references.
- Native: `lldb` (Xcode command line tools on macOS, LLVM on Linux) or `gdb`. Programs need debug symbols (`-g`, ideally `-O0`).
- DAP mode: Node 22+ for [scripts/dap_probe.mjs](scripts/dap_probe.mjs) and the adapter for your runtime (debugpy, dlv, lldb-dap, ...), installed by you outside the repository.
- Network: only `127.0.0.1`.

## The non-TTY problem

Agent shells run commands without a terminal. Interactive prompts (`(Pdb)`, `debug>`, `(lldb)`) either wait forever for input or read end-of-file and quit. Pick one of three modes, in this order of preference:

| Mode | How | Use when |
|---|---|---|
| Scripted, one-shot | Give every command up front and collect output: `py_probe.py`, `cdp_probe.mjs`, `lldb --batch`, `gdb -batch`, pdb with piped commands | You know where to stop and what to read |
| Socket | Target listens on `127.0.0.1:<port>`; send commands per request (`printf ... \| nc`, CDP, DAP) | Attaching to a running process, or several probe rounds on one live target |
| Structured (DAP) | `scripts/dap_probe.mjs` drives any Debug Adapter Protocol debugger (debugpy, dlv, lldb-dap, js-debug) with bounded TSV output and classified errors | An adapter exists and you need several break, step, inspect rounds without scraping a prompt |
| Pane | Run the debugger in a terminal multiplexer pane via `terminal-session-control` | You must decide each step from what you just saw |

Piping commands into `node inspect` is unreliable: input read before the inspector connects is dropped. Use `cdp_probe.mjs` or a pane for Node.

## Tool choice

| Need | Python | Node.js | Native (C, C++, Rust) |
|---|---|---|---|
| Values at a line, no source edit | `py_probe.py --break f.py:42 --eval expr -- f.py` | `node --inspect-brk=127.0.0.1:9229 app.js` + `cdp_probe.mjs --break 'app\.js$:42'` | `lldb --batch -o 'b f.c:42' -o run -o 'frame variable' -- ./prog` |
| Step and decide | `python3 -m pdb f.py` in a pane | `node inspect app.js` in a pane | `lldb ./prog` or `gdb ./prog` in a pane |
| Uncaught exception or crash | `py_probe.py --post-mortem`, `python3 -m pdb -c continue f.py` | `cdp_probe.mjs --pause-on-exceptions uncaught` | `lldb --batch -k 'thread backtrace all' ...`, core dump |
| Running process | `debugpy --pid`, or a pre-placed `remote_pdb.set_trace` | `kill -USR1 <pid>`, then `cdp_probe.mjs` or `node inspect -p <pid>` | `lldb --batch -p <pid> -o 'thread backtrace all' -o detach` |
| Hang | attach as above, then the stack of every thread | `node --inspect`, `pause`, `bt` | attach, `thread backtrace all` |
| Profile | (use `perf-investigator`) | `cdp_probe.mjs --cpu-profile`, `--heap-snapshot` | (use `perf-investigator`) |

Language-neutral alternative: when the runtime has a DAP adapter, [references/dap.md](references/dap.md) gives one client for all of them.

Language detail: [references/python.md](references/python.md), [references/node.md](references/node.md), [references/native.md](references/native.md).

## Steps

1. **Reproduce small first.** One script, one test file, one worker. Debugging a pool of workers or a whole suite wastes the session.
2. **Write the question down.** "What is `cfg.port` when `connect()` is called the second time?" Each probe answers one question; pick the line and expressions from it.
3. **Choose mode and tool** from the two tables above.
4. **Start the target bound to `127.0.0.1`, paused if setup must happen first:** `--inspect-brk`, `debugpy --wait-for-client`, `process launch --stop-at-entry` in lldb. One unique port per target.
5. **Verify the session before trusting output:** exactly one expected target (`curl -s http://127.0.0.1:9229/json/list`), the port is listening (`lsof -nP -iTCP:<port> -sTCP:LISTEN`), the first breakpoint actually hits, and the PID is the one you meant (`exec process.pid`, `p os.getpid()`).
6. **Capture state:** location, a short stack, locals and the expressions from step 2. Use conditional breakpoints in hot loops and a hit limit so output stays small. Bound every inspection: backtrace 10 frames, read 32 bytes of memory, one scope at a time, an expression that returns a field rather than the whole object.
7. **Leave cleanly:** resume before detaching (a detached target can stay paused and look frozen), kill debuggees you launched, close listening sockets.
8. **Remove instrumentation and rerun normally:** delete `breakpoint()`, `set_trace`, `debugpy.listen`, `debugger;` lines, then run the normal test or command without the debugger.
9. **Report evidence:** file:line, values, stack, and what they prove or disprove about the hypothesis.

## Scripted probes

```bash
SKILL_DIR=<directory containing this SKILL.md>

# Python: record locals and expressions at each hit (JSON lines on stderr), then keep running
python3 "$SKILL_DIR/scripts/py_probe.py" --break 'app/service.py:42:user is None' \
  --eval 'len(items)' --max-hits 3 -- app/main.py --flag
python3 "$SKILL_DIR/scripts/py_probe.py" --post-mortem --out "$TMPDIR/probe.jsonl" -m package.module

# Node: start paused on localhost, then attach the probe (JSON lines on stdout)
node --inspect-brk=127.0.0.1:9229 app.js &
node "$SKILL_DIR/scripts/cdp_probe.mjs" --port 9229 --break 'app\.js$:42:items.length > 10' \
  --eval 'JSON.stringify(state)' --max-hits 3 --timeout 30
```

The reference files use the same `$SKILL_DIR` variable.

`py_probe.py` exits with the target's exit code (2 for usage errors). `cdp_probe.mjs` ends with an `end` event listing `unresolvedBreakpoints` (a regex or line that never matched loaded code) and exits 0, 2 (usage or target selection) or 3 (timeout; it removes its breakpoints and resumes the target before detaching).

## Verification

- The first breakpoint hit is confirmed in the output; an empty run or an unresolved breakpoint is reported as such, not as "the code never reaches here" without checking the path, source maps and timing.
- The session targeted the intended process (target list, PID check).
- Nothing is left listening: `lsof -nP -iTCP -sTCP:LISTEN | grep -E ':(4444|5678|9229) '` returns nothing you started.
- No debug leftovers in the diff (the `debug-leftover-guard` hook, when installed, repeats this check at session end):
  ```bash
  git diff -U0 | grep -nE '^\+.*(breakpoint\(\)|set_trace\(|debugpy\.(listen|wait_for_client)|remote_pdb|debugger;?[[:space:]]*$)'
  ```
- The normal test or command passes without the debugger attached.

## Pitfalls

- A debugger under an output-capturing or parallel test runner hangs silently. Disable capture and parallelism for the debug run (`pytest -s -p no:xdist`, `vitest --no-file-parallelism`, `jest --runInBand`).
- `breakpoint()` left in code hangs CI and any non-TTY run. `PYTHONBREAKPOINT=0` disables every `breakpoint()`; check it when one does not fire.
- `--inspect` does not pause; the program can run past your line before you attach. `debugpy.listen()` without `wait_for_client()` has the same race.
- Inspector, debugpy and remote-pdb ports allow arbitrary code execution. Bind to `127.0.0.1`; `0.0.0.0` only on an isolated network.
- Port collisions: default 9229 (Node), 5678 (debugpy). Use `--inspect=0` or explicit unique ports and read the real URL from `/json/list`.
- Child processes are not inspected by default. `NODE_OPTIONS=--inspect-brk` propagates to children (each needs its own port); pdb does not follow `fork` or `multiprocessing`.
- TypeScript and bundled code: breakpoints bind to emitted JavaScript. Break in the built file or use a client that honors source maps; `node inspect` does not.
- Attach refused (Linux `ptrace_scope`, macOS hardened runtime or missing developer-tools permission, containers without `SYS_PTRACE`): report it to the user and launch under the debugger instead. Do not change system security settings.
- A debugger changes timing; races can disappear while paused. For timing bugs use auto-continue breakpoints or tracepoints that log and keep running.
- In piped pdb sessions end-of-file means quit, which raises `BdbQuit` inside the target. End the command list with `c` after clearing breakpoints.

## References

- [references/python.md](references/python.md): pdb commands, piped and post-mortem recipes, pytest, debugpy launch and attach, remote-pdb over `nc`, minimal DAP client, Python pitfalls.
- [references/node.md](references/node.md): `node inspect` commands, inspector flags, TypeScript, attaching by PID, `chrome-remote-interface` driver, test runners, profiles, one-shot recipes.
- [references/native.md](references/native.md): lldb and gdb batch mode, conditional and auto-continue breakpoints, signal noise, attach, core dumps.
- [references/dap.md](references/dap.md): DAP REPL commands, output contract and error classes, adapter matrix, quirks, smoke test.
- [scripts/py_probe.py](scripts/py_probe.py), [scripts/cdp_probe.mjs](scripts/cdp_probe.mjs), [scripts/dap_probe.mjs](scripts/dap_probe.mjs): run with `--help` for options. [scripts/dap_fixture.mjs](scripts/dap_fixture.mjs) is a fake adapter for the DAP smoke test.
