# Self-verifying GUI repro

For a visual bug (colour, shape, position, rendering artifact), do not ask the user "is it visible now?". Make the application capture its own evidence, then look at it yourself.

## Steps

1. **Add a repro screen to the app's own sample, demo or dev harness** that matches the report as closely as possible: same template shape, same property values, same data. Do not simplify it until it has gone red once; an over-minimised repro can accidentally avoid the trigger.
2. **Add an environment-variable hook to the dev entry point**, if the app has none, that (a) opens directly on the repro screen and (b) after a short delay renders the main window to a PNG at a path from another variable, then exits. Rendering in-process through the framework's own render-to-bitmap call needs no external tool and cannot race a screenshot utility. Scale to physical pixels on high-DPI displays so the PNG matches the screen.
3. **Launch headlessly in a loop**: run the app with the variables set, wait for exit, then read the PNG. Capture `before` first, with the unmodified code.
4. **Look at it.** Describe what you see, compare with a control screen that is known good, and enlarge the repro if the defect is only a few pixels.
5. After the fix, capture `after` to a sibling path and compare both images. A passing test is necessary but not sufficient for visual bugs: the assertion may have been too narrow.
6. If the framework cannot render to a bitmap, fall back to an OS window-capture tool run by the user's own session, polling until the target window exists. If that is unavailable, ask the user **one** precisely framed question instead of a chain of them.

For state or data-flow bugs use targeted tagged logging (`[DEBUG-<id>]`) instead: run the app in the background without the capture variable, wait, stop it by the recorded PID, and grep the captured output.

## Keep out of the shared tree

- The screenshot directory and any repro-only entries in a shared index or registry stay uncommitted. A shared index that lists a screen existing for one platform only breaks every other platform that loads it.
- Record each such file in the debug journal ([debug-journal.md](debug-journal.md)) so the cleanup walk removes it.
