---
name: tui-visual-qa
description: "Visual QA of a terminal UI: run it in a real pty at fixed sizes, capture the true screen, measure overflow, border alignment and wide (CJK, emoji) columns. Terminal arayüzü görsel kontrol, TUI taşma, kenarlık hizası, geniş karakter."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# TUI visual QA

Check whether a terminal UI looks right: nothing runs past the terminal width, box borders stay aligned, wide characters take two columns, and the layout survives a resize. Evidence is a real-pty capture plus a JSON measurement, never a text diff alone.

## When to use

- A TUI or full-screen CLI was built or changed and the layout must be checked: overflow, clipped panes, broken box-drawing borders.
- Text with CJK, emoji or accented characters may drift columns or break frames.
- A terminal layout must hold at several sizes (80x24, 120x36, narrow).
- A visual regression check against a saved golden capture is wanted.

## When not to use

- Driving a TUI to test behavior (keys, state, flows): use desktop-tui-e2e-testing; this skill reuses its PTY driver for captures and adds layout measurement.
- Web or native GUI visual review: use exploratory-qa-auditor for a running web app, or a design review skill.
- Non-interactive CLI output (stdout and exit code): plain subprocess tests.
- Unit tests of rendering code with no terminal: ordinary unit tests.

## Steps

1. Pick the size matrix: at least 80x24 and one wide size (for example 120x36); add a narrow one (60x20) when the TUI claims to reflow. Pick the states to capture (start screen, one dialog, an error or empty state, a screen with long and wide-character content).
2. Capture each state in a real pty at fixed size with an isolated HOME. Do not use `tmux capture-pane` for this check: it drops truecolor and misreports wide glyphs.
   ```bash
   python3 <skill>/scripts/tui_capture.py --out qa/tui/start-80 --cols 80 --rows 24 --wait 2 -- ./my-tui
   python3 <skill>/scripts/tui_capture.py --out qa/tui/menu-80 --cols 80 --rows 24 --input '{Down}' --input '{Enter}' -- ./my-tui
   ```
   Alternative: a named PTY session from desktop-tui-e2e-testing (`snapshot`). Replay a saved raw stream by rendering `terminal.ansi` in a terminal emulator.
3. Measure each captured screen:
   ```bash
   python3 <skill>/scripts/tui_grid_check.py qa/tui/start-80/terminal.txt --cols 80 --rows 24
   ```
   One JSON object: `maxWidth`, `overflowLines[]` (line and display width), `borderMisaligned` and `frameWidths`, `wideCharColumns[]`, `rowsOverflow`, `ok`. Exit 0 is clean, 1 a problem, 2 bad usage.
4. Look at the pixels when styling matters (color, contrast, truecolor): render the raw stream in xterm.js and screenshot it, see [references/xterm-render.md](references/xterm-render.md). The JSON proves geometry, not that the screen looks good.
5. Judge with the checklist in [references/checklist.md](references/checklist.md): each item PASS, FAIL or N/A with the capture path that proves it. The JSON aims the review; it is not the verdict.
6. Optional golden: keep an approved `terminal.txt` per state and size under version control; compare with `diff -u golden.txt new.txt`. A diff is a prompt to look, not a failure by itself.
7. Fix in the rendering code (width calculation, wrapping, frame drawing), recapture, and rerun the measurement for the same states.

## Verification

- Every state and size in the matrix has a capture, a JSON result and a checklist line.
- `ok` is true for every capture, or each remaining overflow or misaligned frame is listed as a finding with its capture path.
- The wide-character state was captured (a string with CJK or emoji in a bordered pane) and `borderMisaligned` is false.
- Captures were taken with a fixed size and a temporary HOME; no real user config was read or written.
- The measurement script's own tests pass: `python3 -m unittest discover -s tests -v` from this folder.

## Pitfalls

- **Measuring characters instead of columns.** Wide characters count two columns; `len()` on a line hides drift. Always measure by display width.
- **Judging from the raw stream.** Overwritten and cleared text is still in the stream; assert on the rendered screen.
- **One size only.** Overflow shows at the smaller size; frames break at the larger one.
- **Ambiguous-width glyphs.** Some symbols and emoji are one or two columns depending on the terminal; note the terminal used and recheck there if borders drift only for them.
- **Treating a clean JSON as a pass.** Color, contrast, truncation quality and empty states need eyes on the render.
- **Colors in plain-text captures.** `terminal.txt` has none; use the raw stream and the xterm render for styling questions.

## Requirements

- Python 3 (standard library). For an exact screen render, `pip install pyte` (optional); without it `terminal.txt` is an ANSI-stripped approximation and `metadata.json` says so.
- A pty is needed for captures; some sandboxes deny it. Then capture from an ordinary terminal session or a PTY session CLI.
- Optional, for the PNG render: Node.js with `xterm` and Playwright. No paid service.

## References

- [references/checklist.md](references/checklist.md): per-item TUI visual checklist.
- [references/xterm-render.md](references/xterm-render.md): raw stream to PNG through xterm.js.
- `scripts/tui_capture.py`, `scripts/tui_grid_check.py`, `tests/test_tui_grid_check.py`.
