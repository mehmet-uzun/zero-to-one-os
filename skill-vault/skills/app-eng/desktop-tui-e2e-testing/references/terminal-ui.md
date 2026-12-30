# Terminal UI E2E through a PTY

Drive and test interactive terminal apps (full-screen TUIs, REPLs, prompts, long-lived dev servers) through a pseudo-terminal backed by a terminal emulator, so assertions run against the screen the user actually sees.

## 1. Pick a driver

| Driver | What it gives | Use when |
|---|---|---|
| A PTY session CLI with a terminal emulator (for example tuistory, installed as a project devDependency) | Named background sessions, `wait` on text or regex, `snapshot` of the visible screen, styled PNG screenshot, a library API for tests | Default: JS/TS projects, agents working headless |
| tmux | `send-keys`, `capture-pane -p` of the visible screen | Nothing can be installed; quick manual checks |
| Python `pexpect` + `pyte` | PTY plus an in-process VT100 screen | Python projects and pytest suites |

All three need no display (`DISPLAY`); they work fully headless.

## 2. Rules (any driver)

- **Isolated environment.** Launch with a fresh `HOME` and the app's own data or config dir pointing at temp dirs, so the run never reads or writes the real user config. Disable telemetry and update checks through the app's own env vars.
- **Fixed size.** Set columns and rows explicitly; TUI layout and therefore assertions are width-sensitive.
- **Observe, act, observe.** Snapshot after every action. TUIs are stateful; dialogs and errors can render over the view you expect.
- **Assert the visible screen, not the stream.** A snapshot reflects what the user sees (overwritten or occluded text does not count). Grepping the raw output stream cannot prove that stale UI is gone; a screen assertion can (`not.toContain`).
- **Wait, never sleep.** Wait for a text or regex with an explicit timeout; use an idle wait only when you do not know what comes next.
- **Keys land instantly.** A queued second key can leak into the next view (one Enter can both accept a completion and submit). Wait for the intermediate screen between keys that change views.
- **Sessions are shared.** Humans and other agents may attach to a named session. Never close a session you did not start; inspect with read, wait and snapshot.
- **No real credentials.** If the UI needs a key just to render, pass a dummy value; for flows that call a remote service, use the app's record and playback fixtures. Real turns need real credentials and belong outside the default suite.

## 3. PTY session CLI (example: tuistory)

`npx tuistory --help` is the source of truth for commands and options. Options go before `--`; everything after the first `--` is passed verbatim to the child.

```bash
HOME_DIR=$(mktemp -d); DATA_DIR=$(mktemp -d)
npx tuistory -s app --cols 120 --rows 36 \
  --env HOME="$HOME_DIR" --env MYAPP_DATA_DIR="$DATA_DIR" \
  -- node dist/cli.js

npx tuistory -s app wait "Ready" --timeout 30000     # reactive, no sleep
npx tuistory -s app type "/settings"
npx tuistory -s app snapshot --trim                  # visible screen as text
npx tuistory -s app press enter
npx tuistory -s app snapshot --trim
npx tuistory -s app screenshot                       # styled PNG, prints its path (--pixel-ratio 2 for sharper)
npx tuistory read -s app --all                       # full raw output stream
npx tuistory -s app wait "/saved|error/i" --timeout 10000
npx tuistory -s app wait-idle --timeout 5000

# Tear down only a session you started (many TUIs exit on a double Ctrl+C)
npx tuistory -s app press ctrl c
npx tuistory -s app press ctrl c
npx tuistory -s app close
```

Watching or helping: a human can `npx tuistory attach -s app` to the same session.

Long-lived processes instead of tmux:

```bash
npx tuistory -s dev -- npm run dev                   # returns immediately
npx tuistory -s dev wait "/listening|ready/i" --timeout 30000
npx tuistory read -s dev                             # new output since last read
npx tuistory -s dev restart                          # after code changes
```

Text waits are case-sensitive by default; use `/regex/i` for case-insensitive.

## 4. Tests with the library API

The library runs in-process (no daemon). Keep one session per test and close it in teardown.

```ts
import { launchTerminal } from "tuistory";
import { test, expect, afterEach } from "vitest";   // or the project's runner
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

let session: Awaited<ReturnType<typeof launchTerminal>> | undefined;
afterEach(() => session?.close());

test("settings opens and replaces the home view", async () => {
  const home = mkdtempSync(join(tmpdir(), "e2e-home-"));
  session = await launchTerminal({
    command: "node",
    args: ["dist/cli.js"],
    cwd: process.cwd(),
    env: { ...process.env, HOME: home, MYAPP_DATA_DIR: join(home, "data") },
    cols: 120,
    rows: 36,
    waitForDataTimeout: 30_000,     // cold starts can be slow
  });

  await session.waitForText("Ready", { timeout: 30_000 });
  await session.type("/settings");
  await session.press("enter");
  await session.waitForText("Settings", { timeout: 10_000 });

  const screen = await session.text({ trimEnd: true });   // emulated visible screen
  expect(screen).toContain("Settings");
  expect(screen).not.toContain("Ready");                   // stale UI is gone
});
```

`session.text({ only: { bold: true } })` filters the screen by style; `session.read()` returns the raw stream since the last read.

## 5. tmux fallback

```bash
HOME_DIR=$(mktemp -d)
tmux new-session -d -s app -x 120 -y 36 "env HOME=$HOME_DIR node dist/cli.js"

wait_for() {   # session, extended regex, timeout seconds: polls the visible screen with a deadline
  local end=$((SECONDS + $3))
  until tmux capture-pane -t "$1" -p | grep -Eq "$2"; do
    [ "$SECONDS" -ge "$end" ] && { echo "timeout waiting for: $2" >&2; tmux capture-pane -t "$1" -p >&2; return 1; }
    sleep 0.2
  done
}

wait_for app "Ready" 30
tmux send-keys -t app "/settings" Enter
wait_for app "Settings" 10
tmux capture-pane -t app -p          # visible screen as text
tmux kill-session -t app             # only a session you started
```

## 6. Python: pexpect + pyte

```python
import os, re, tempfile, time
import pexpect, pyte

ROWS, COLS = 36, 120
screen = pyte.Screen(COLS, ROWS)
stream = pyte.ByteStream(screen)
env = dict(os.environ, HOME=tempfile.mkdtemp(prefix="e2e-home-"))
child = pexpect.spawn("node", ["dist/cli.js"], env=env, dimensions=(ROWS, COLS))

def visible():
    return "\n".join(line.rstrip() for line in screen.display)

def wait_for(pattern, timeout=10.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            stream.feed(child.read_nonblocking(65536, timeout=0.1))
        except pexpect.TIMEOUT:
            pass
        except pexpect.EOF:
            break
        if re.search(pattern, visible()):
            return visible()
    raise TimeoutError("not on screen: %s\n%s" % (pattern, visible()))

wait_for(r"Ready", 30)
child.send("/settings\r")
assert "Ready" not in wait_for(r"Settings")
child.terminate(force=True)
```

## 7. Evidence

Attach the final snapshot text (and a PNG screenshot when the driver offers one) to every failing test. For a flaky TUI test, keep the raw stream (`read --all`) next to the snapshot: the stream shows what was drawn, the snapshot what remained visible.
