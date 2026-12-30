# DAP client (`dap_probe.mjs`)

Debuggers that speak the Debug Adapter Protocol (DAP) return structured stops, variables and errors as JSON. Driving that is more reliable than scraping a `(Pdb)` or `(lldb)` prompt, and one client covers many languages. Use it when an adapter exists for your runtime and you need several rounds of breakpoint, step, inspect. For a one-shot read of a value, `py_probe.py`, `cdp_probe.mjs` or `lldb --batch` is simpler.

Requirements: Node 22+, no npm packages. The adapter for your runtime must be installed (table below); install it into a throwaway location, not as a project dependency. If the adapter is missing, install it or fall back to the scripted or pane modes; do not scrape a prompt.

## Session

`dap_probe.mjs` is a REPL: start it as a background shell session, write one command per line to its stdin, read its stdout. Commands run strictly in order.

```text
launch <adapter> [adapter-args...] -- <program> [program-args...]
attach 127.0.0.1:<port>          # localhost only, e.g. a debugpy or dlv server you started
break FILE:LINE | rmbreak FILE:LINE
continue | next | stepin | stepout | pause
stack [N] | scopes | vars REF | eval EXPR | threads
terminate | quit
```

Worked example (Python, `$SKILL_DIR` as in SKILL.md):

```text
launch python3 -m debugpy.adapter -- /abs/path/myscript.py
break /abs/path/myscript.py:12
continue
STOP: stopped reason=breakpoint threadId=1 compute at /abs/path/myscript.py:12:1
stack 10
scopes
vars 6          # the REF that scopes printed for Locals; refs are valid only while stopped
eval total
terminate
quit
```

Use absolute file paths in `break`. `vars` needs a fresh `scopes` after every stop because references do not survive a resume.

## Output contract

- Tables are TSV with a header row, capped at 100 rows and 32 KB. Overflow prints `TRUNCATED: rows dropped=N bytes dropped=M`; narrow the question (`stack 10`, a specific `eval`) instead of raising the cap.
- Every `continue`, `next`, `stepin`, `stepout`, `pause` ends with one line: `STOP: stopped reason=<why> threadId=<id> <function> at <file>:<line>:<col>`, or `EXIT: terminated`. Watch for that prefix instead of polling.
- Errors are one line, `ERR: <class>`:

| Class | Meaning | Recovery |
|---|---|---|
| `invalid-args` | bad command or non-local attach host | fix the command |
| `no-session` | nothing launched or attached yet | `launch` or `attach` first |
| `adapter-failed` | adapter missing, crashed or closed the pipe | check the install and path, rerun with `DAP_DEBUG=1` |
| `adapter-error` | adapter rejected a request | read the trace; often a wrong path or unsupported request |
| `unverified-breakpoint` | the adapter could not bind the line | wrong file path, line has no code, or the code is not loaded yet |
| `timeout` | no answer within `DAP_TIMEOUT_MS` (default 15000) | the target is running or wedged; `pause`, or relaunch |
| `terminated` | the debuggee exited | start a new session |

Set `DAP_DEBUG=1` to trace raw protocol messages on stderr when an adapter misbehaves.

## Adapter matrix

| Runtime | Adapter | Install | Start (as `<adapter> [args]` in `launch`) |
|---|---|---|---|
| Python | debugpy | `pip install debugpy` | `python3 -m debugpy.adapter` |
| Go | dlv | `go install github.com/go-delve/delve/cmd/dlv@latest` | `dlv dap` |
| C, C++, Rust, Swift, Zig | lldb-dap | ships with Xcode command line tools or LLVM | `lldb-dap` |
| JavaScript, TypeScript | js-debug | npm package `@vscode/js-debug` | its DAP server entry |
| .NET | netcoredbg | release binary | `netcoredbg --interpreter=vscode` |
| Ruby | rdbg | `gem install debug` | `rdbg` in DAP mode |
| Java, Kotlin, PHP, Bash, Dart, Elixir | language-specific adapter | per project docs | per adapter docs |

Adapters differ in how they take `launch` arguments; `dap_probe.mjs` sends `program`, `args`, `console: internalConsole`, `justMyCode: false` and `stopOnEntry: true`, which debugpy and lldb-dap accept. For anything else, read the adapter's documentation and, if needed, attach to a server the adapter already started.

## Adapter quirks the client handles

- debugpy needs `console: "internalConsole"` in launch, withholds `initialized` for unknown adapter IDs, and flushes `initialized` lazily: the client sends `launch` first and awaits the event afterwards.
- lldb-dap can report `success: false` on launch although the process started, and `threadId: 0` on the entry stop; the events are the real signal.

## Safety

- The adapter is started from an argument list, never through a shell. Run only adapters you installed yourself.
- `attach` accepts `127.0.0.1`, `localhost` or `::1` only. A DAP server executes code on behalf of whoever connects; never expose it on another interface.
- Cleanup: `terminate` the debuggee, `quit` the REPL (it kills the adapter it spawned), then verify nothing is left listening (see Verification in SKILL.md).

## Output budget for every debugger

Bound what you ask for, whatever the tool: backtraces to 10 frames (`bt 10`, `thread backtrace -c 10`, `stack 10`), memory reads to 32 bytes (`memory read -c 32`, `x/32xb`), scopes one at a time, expressions that return a field, not a whole object. A flood of output costs context and hides the one value you needed.

## Smoke test without a real debugger

```bash
printf 'launch node scripts/dap_fixture.mjs -- /tmp/program.py\nbreak /tmp/program.py:12\ncontinue\nstack\nterminate\nquit\n' | node scripts/dap_probe.mjs
```

Expected: `READY: launch`, `BREAK:`, a `STOP:` line for `main` at line 12, a one-row stack table, `EXIT: terminated`. Run it from this skill's directory.
