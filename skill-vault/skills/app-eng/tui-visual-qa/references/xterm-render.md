# Render a raw terminal stream to PNG with xterm.js

Use when styling (truecolor, bold, contrast) matters. The measurement script covers geometry only.

1. Capture the raw stream with `tui_capture.py` (`terminal.ansi`), at the size you want to inspect.
2. In a scratch directory install the renderer and a headless browser (network needed once):
   ```bash
   mkdir -p qa/render && cd qa/render && npm init -y >/dev/null
   npm install xterm@5 playwright
   npx playwright install chromium
   ```
3. Write `page.html` that loads `node_modules/xterm/lib/xterm.js` and `node_modules/xterm/css/xterm.css`, creates `new Terminal({cols: C, rows: R, convertEol: false})`, opens it on a div, then writes the stream (embed the file content as a JSON string, or fetch it from a local file URL) with `term.write(data, () => { document.title = "done" })`.
4. Screenshot with a short Playwright script: open `file://.../page.html`, wait for the title to become `done`, `locator('.xterm').screenshot({ path: 'terminal.png' })`, close the browser.
5. Read the PNG and judge it with the checklist. Keep `terminal.png` next to `terminal.txt` and `metadata.json` for the same state.

Notes:
- Local files only; the page makes no network request after install.
- Pin versions in the project if the render becomes part of a regression suite; font differences change pixels, so compare images only on one machine, or compare `terminal.txt` instead.
- To compare two PNGs, use any image-diff tool the project already has; a nonzero diff is a prompt to look, not a failure.
