# Native code: lldb and gdb without a TTY

Both debuggers run non-interactively: pass every command on the command line or in a command file, let the debugger execute them and exit. That is the agent-friendly default; keep an interactive session in a terminal multiplexer pane (`terminal-session-control`) for genuine step-by-step work.

Build with symbols and without optimization when you can: `-g -O0` (C, C++), `cargo build` debug profile (Rust). Optimized builds show `<optimized out>` values and jumpy stepping. Rust ships `rust-lldb` and `rust-gdb` wrappers with pretty printers. Go is better served by Delve (`dlv`) than by lldb or gdb.

## Launch, stop at a line, dump state

```bash
lldb --batch \
  -o 'breakpoint set --file main.c --line 42' \
  -o 'run' \
  -o 'thread backtrace' \
  -o 'frame variable' \
  -k 'thread backtrace all' \
  -- ./prog arg1 arg2

gdb -q -batch \
  -ex 'break main.c:42' \
  -ex 'run' \
  -ex 'bt' \
  -ex 'info locals' \
  --args ./prog arg1 arg2
```

`-o` / `-ex` run in order. lldb's `-k` (`--one-line-on-crash`) commands run only if the target crashes, so the same command line also captures a crash. Use `-s cmds.lldb` / `-x cmds.gdb` for longer, repeatable scripts.

## Conditional breakpoints

```text
lldb: breakpoint set --file main.c --line 42 --condition 'i == 2'
gdb:  break main.c:42 if i == 2
```

## Collect without stopping (tracepoint style)

Log state at a line and continue automatically; useful for timing-sensitive bugs and loops:

```text
lldb: breakpoint set --file main.c --line 42 --command 'frame variable i total' --auto-continue true
gdb:  dprintf main.c:42,"i=%d total=%d\n",i,total
```

A pending breakpoint for a library that loads later: lldb resolves it when the module loads (it reports `locations = 0` until then); in gdb run `set breakpoint pending on` first.

## Stop rules: silence noise

Programs that use signals or debugger-unfriendly runtimes stop on events you do not care about. Tell the debugger to pass them through:

```text
lldb: process handle SIGPIPE --stop false --notify false --pass true
gdb:  handle SIGPIPE nostop noprint pass
```

Decide per target which stops matter (your breakpoints, crashes) and which to pass (SIGPIPE, SIGALRM, runtime-internal traps); keep those rules in the command file for that program.

## Attach to a running process

```bash
lldb --batch -p <pid> -o 'thread backtrace all' -o 'detach'
gdb -q -batch -p <pid> -ex 'thread apply all bt' -ex 'detach'
```

Confirm the PID first; attaching pauses the process until detach. Always end with `detach`, never leave it stopped. Attach can be refused: macOS requires developer-tools permission and refuses hardened or system binaries; Linux restricts ptrace (`/proc/sys/kernel/yama/ptrace_scope`); containers need `SYS_PTRACE`. Report a refusal to the user and launch the program under the debugger instead; do not change system security settings.

## Core dumps

```bash
lldb --batch -c /path/to/core ./prog -o 'thread backtrace all' -o 'frame variable'
gdb -q -batch ./prog /path/to/core -ex 'thread apply all bt full'
```

Core files must be enabled before the crash (`ulimit -c unlimited` in the shell that runs the program; on Linux `coredumpctl list` / `coredumpctl debug` when systemd collects them). Use the exact binary that produced the core.

## Useful inspection commands

| Purpose | lldb | gdb |
|---|---|---|
| Backtrace, all threads | `thread backtrace all` | `thread apply all bt` |
| Select frame | `frame select 2` | `frame 2` |
| Locals | `frame variable` | `info locals` |
| Arguments | `frame variable --no-locals` | `info args` |
| Evaluate | `expression -- expr` (`p expr`) | `print expr` |
| Memory | `memory read --size 1 --count 64 <addr>` | `x/64xb <addr>` |
| Step over / into / out | `next` / `step` / `finish` | `next` / `step` / `finish` |
| Watchpoint | `watchpoint set variable total` | `watch total` |
| Loaded modules | `image list` | `info sharedlibrary` |

## Pitfalls

- A launch that never returns usually means the debugger is waiting for permission or input. Bound every batch run; macOS has no `timeout` command, so use `perl -e 'alarm shift; exec @ARGV' 60 lldb --batch ...` (or `timeout 60` on Linux).
- Without `-k` (lldb) a crash in batch mode just stops; add crash commands so you get the backtrace.
- Breakpoint by file name matches the basename; with duplicate names use the full path.
- Watchpoints are limited by hardware (a handful per process).
- The debugger changes timing; for races prefer auto-continue logging over stopping.
