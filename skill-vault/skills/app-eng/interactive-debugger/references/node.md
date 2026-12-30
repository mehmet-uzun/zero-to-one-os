# Node.js: inspector, node inspect, CDP

Node ships a V8 inspector. Two ways to drive it:

- `node inspect`: built-in CLI REPL, zero install, best for quick stepping in a pane.
- Chrome DevTools Protocol (CDP) from a script: automate breakpoints, collect state across runs, profile. `scripts/cdp_probe.mjs` does this with no npm packages; `chrome-remote-interface` is the library alternative.

From an agent shell without a TTY prefer `cdp_probe.mjs`. Piping commands into `node inspect` drops input that arrives before the debugger connects.

## Starting the inspector

```bash
node --inspect app.js                  # listen on 127.0.0.1:9229, keep running
node --inspect-brk app.js              # listen and pause before the first line
node --inspect=127.0.0.1:9230 app.js   # explicit host and port
node --inspect=0 app.js                # random free port; read it from /json/list or stderr
node inspect app.js                    # start paused with the CLI client attached
```

`--inspect` does not pause, so code can run past your line before you attach; use `--inspect-brk` when breakpoints must be in place first.

TypeScript:

```bash
node --inspect-brk --import tsx app.ts         # current tsx
node --inspect-brk -r tsx/cjs app.ts           # older tsx
node --enable-source-maps --inspect-brk dist/app.js
```

Breakpoints bind to emitted JavaScript. Either break in the built file (`dist/*.js`) or use a CDP client that follows source maps; `node inspect` does not.

## Attaching to a running process

```bash
kill -USR1 <pid>                        # enables the inspector; Node prints "Debugger listening on ws://127.0.0.1:9229/<id>"
curl -s http://127.0.0.1:9229/json/list | jq -r '.[] | "\(.webSocketDebuggerUrl)  \(.title)"'
node inspect -p <pid>                   # CLI client (pane)
node "$SKILL_DIR/scripts/cdp_probe.mjs" --port 9229 --break 'server\.js$:120' --max-hits 3
```

Windows has no `SIGUSR1`; `node -e "process._debugProcess(<pid>)"` enables the inspector there. Confirm with `/json/list` that exactly the expected target is listed before attaching.

## `node inspect` commands

| Command | Action |
|---|---|
| `c`, `cont` | continue |
| `n`, `next` | step over |
| `s`, `step` | step into |
| `o`, `out` | step out |
| `pause` | pause running code |
| `sb('file.js', 42)` | breakpoint at file.js line 42 |
| `sb(42)` | breakpoint at line 42 of the current file |
| `sb('functionName')` | break when the function is called |
| `cb('file.js', 42)` | clear a breakpoint |
| `breakpoints` | list breakpoints |
| `bt` | backtrace |
| `list(5)` | 5 lines of source around the current position |
| `watch('expr')` / `watchers` | evaluate expr at every pause / list watches |
| `exec expr` | evaluate once |
| `repl` | REPL in the current scope, locals and closures visible; Ctrl+C returns to `debug>` |
| `restart`, `kill` | restart or kill the script |
| `.exit` | quit the debugger |

Quitting while the target is paused leaves it paused. `cont` first if it should keep running, otherwise `kill`.

## Scripted CDP with `cdp_probe.mjs`

```bash
node --inspect-brk=127.0.0.1:9229 app.js &
node "$SKILL_DIR/scripts/cdp_probe.mjs" --port 9229 \
  --break 'app\.js$:42' --break 'lib/cache\.js$:17:key === "user:7"' \
  --eval 'JSON.stringify(state)' --max-hits 5 --timeout 30
node "$SKILL_DIR/scripts/cdp_probe.mjs" --port 9229 --pause-on-exceptions uncaught --eval 'input'
```

- `--break REGEX:LINE[:COND]`: URL regex (scripts are `file:///...` URLs), 1-based line, optional JavaScript condition.
- Each hit prints one JSON line: `url`, `line`, `function`, `stack` (Node internals filtered), `locals` (local, closure, block and catch scopes with short previews), `eval` (JSON when serializable, otherwise a preview).
- The run ends at `--max-hits`, when the script finishes, when the target closes, or at `--timeout` (exit 3). On every path the probe removes its breakpoints and resumes before detaching.
- Several targets on one port: `--match <part of url or title>` or `--ws <webSocketDebuggerUrl>`.

## `chrome-remote-interface` alternative

Install outside the repository unless the project already depends on it:

```bash
mkdir -p "$TMPDIR/cdp-tools" && npm --prefix "$TMPDIR/cdp-tools" i chrome-remote-interface
NODE_PATH="$TMPDIR/cdp-tools/node_modules" node "$TMPDIR/cdp-debug.cjs"
```

```javascript
// cdp-debug.cjs
const CDP = require('chrome-remote-interface');

(async () => {
  const client = await CDP({ host: '127.0.0.1', port: 9229 });
  const { Debugger, Runtime } = client;

  Debugger.paused(async ({ callFrames, reason }) => {
    const top = callFrames[0];
    console.log(`PAUSED ${reason} line ${top.location.lineNumber + 1}`);
    for (const scope of top.scopeChain) {
      if (scope.type !== 'local' && scope.type !== 'closure') continue;
      const { result } = await Runtime.getProperties({ objectId: scope.object.objectId, ownProperties: true });
      for (const p of result) console.log(`  ${scope.type}.${p.name} =`, p.value?.value ?? p.value?.description);
    }
    const { result } = await Debugger.evaluateOnCallFrame({
      callFrameId: top.callFrameId,
      expression: 'typeof state !== "undefined" ? JSON.stringify(state) : "n/a"',
    });
    console.log('state =', result.value ?? result.description);
    await Debugger.resume();
  });

  await Runtime.enable();
  await Debugger.enable();
  await Debugger.setBreakpointByUrl({ urlRegex: '.*app\\.js$', lineNumber: 41, columnNumber: 0 }); // 0-based line
  await Runtime.runIfWaitingForDebugger();
})();
```

With `--inspect-brk` the first pause is the break on start (no `hitBreakpoints`); resume it rather than treating it as your breakpoint.

## Test runners

Run one file with one worker:

```bash
npx vitest run --inspect-brk=127.0.0.1:9229 --no-file-parallelism src/foo.test.ts   # vitest passes the flag to its worker
node --inspect-brk ./node_modules/jest/bin/jest.js --runInBand src/foo.test.js     # jest in-process
node --inspect-brk test/foo.test.mjs                                               # node:test files run directly
```

Then attach (`node inspect -p <pid>` in a pane, or `cdp_probe.mjs`). If the runner still spawns workers, the breakpoint is in another process: see child processes below.

## Child processes

`--inspect` on a parent does not inspect its children. `NODE_OPTIONS='--inspect-brk=0' node parent.js` propagates to every child with a random port each; list them with `/json/list` on each port Node prints, or attach to the one child you need by PID with `kill -USR1`.

## Profiles without DevTools

```bash
node --inspect=127.0.0.1:9229 server.js &
node "$SKILL_DIR/scripts/cdp_probe.mjs" --port 9229 --cpu-profile "$TMPDIR/cpu.cpuprofile" --duration 10
node "$SKILL_DIR/scripts/cdp_probe.mjs" --port 9229 --heap-snapshot "$TMPDIR/heap.heapsnapshot"
```

Open `.cpuprofile` in the Performance panel and `.heapsnapshot` in the Memory panel of Chrome DevTools, or analyze them with a script. Generate load during the CPU window. For leaks take two snapshots under the same load and compare. Interpreting results is `perf-investigator`'s job.

## Node pitfalls

1. `--inspect` vs `--inspect-brk`: without `-brk` the script races past early breakpoints.
2. Port collisions: default 9229. Use explicit ports or `--inspect=0` and read the real URL.
3. `--inspect=0.0.0.0` exposes arbitrary code execution to the network. Bind to `127.0.0.1` unless the network is isolated.
4. Source maps: wrong line numbers mean you broke in `.ts` while V8 runs emitted `.js`.
5. Detaching while paused leaves the process frozen. Resume first.
6. A breakpoint that never fires: confirm the URL regex matches the loaded script (the probe reports `unresolvedBreakpoints`), the line has executable code, and execution had not already passed it.

## Verification checklist

- `curl -s http://127.0.0.1:9229/json/list` lists exactly the target you expect.
- The first breakpoint actually hits; if not, you likely missed `--inspect-brk` or attached after the code ran.
- The source shown at the pause is the right file (a mismatch means a source map issue).
- `exec process.pid` (or the probe's `--eval process.pid`) returns the PID you meant.
- No `debugger;` statements left in the diff; the normal test run passes without the inspector.

## One-shot recipes

Why is this variable undefined at line X?

```bash
node --inspect-brk=127.0.0.1:9229 app.js &
node "$SKILL_DIR/scripts/cdp_probe.mjs" --port 9229 --break 'app\.js$:X' --eval 'myVariable' --eval 'Object.keys(this ?? {})' --max-hits 1
```

What is the call path into this function? Break on its first line; the `stack` field of the hit is the path.

Where does this async chain hang? Start with `--inspect` (no `-brk`), let it reach the hang, then in a pane run `node inspect -p <pid>`, `pause`, `bt`.
