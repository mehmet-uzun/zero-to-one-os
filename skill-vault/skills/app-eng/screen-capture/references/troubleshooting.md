# Troubleshooting and settings

| Symptom | Cause | Fix |
|---|---|---|
| "Cannot find Chrome debugging port" | Remote debugging not enabled | Enable it at `chrome://inspect/#remote-debugging`; the script reads the profile's `DevToolsActivePort` file, then probes ports 9222, 9229, 9333 |
| WebSocket connection timeout | Another client holds the browser socket | Close it, or use `html_shot.py` with its own throwaway browser |
| Blank screenshot | Not loaded yet | Raise `--wait` |
| Truncated at the bottom | Inner scroll container not expanded | Use the CDP script; it expands containers and the parent chain |
| Out of memory | Very tall page with high DPR | `--dpr 1`, smaller `--width`, or `--max-pixels` in `html_shot.py` |
| "Pillow not available for stitching" | Tiles of a 16000 px+ page cannot be joined | `pip3 install Pillow`, or accept the first tile only (the script says so) |
| Headless Chrome exits at start | A sandbox forbids creating its profile directory | Run where Chrome may create a temp profile; this is an environment limit, not a page problem |
| macOS "could not create image from display" or no permission | Screen Recording not granted to the terminal | Run `ensure_macos_permissions.sh`, enable the terminal in System Settings, retry |
| No matching window on macOS | Window hidden or minimized | `--list-windows --app NAME`; the window must be on screen; then `--window-id` |
| Linux region or window capture fails | Tool missing | `command -v scrot gnome-screenshot import`; region needs scrot or import |

## Settings that matter

- `html_shot.py`: `--width`, `--height` (viewport), `--scale` (2 for small text), `--wait-ms`, `--full-page`, `--max-pixels`. Full-page keeps the viewport fixed and scrolls, so `vh` units stay correct.
- `full_page_screenshot.mjs`: `--width` (default 1200), `--dpr` (default 1), `--wait` (default 15000), `--css` (inject CSS, for example to hide a sticky banner before the shot).
- `take_screenshot.py`: `--mode temp` for your own inspection, `--path` for the user's file, one file per display or window with `-d<N>` and `-w<ID>` suffixes on macOS; Linux and Windows full-screen capture covers the virtual desktop in one image (use `--region` to isolate a monitor).

## Responsive loop

375 (phone), 768 (tablet), 1440 (desktop): `bash scripts/responsive_shots.sh SRC outdir`. Smaller files: a lower-quality JPEG is enough for review, a PNG for pixel comparison.

## Responsive and element shots with a browser tool

If the browser automation tool exposes viewport emulation and element screenshots, use them: set the width, wait for stable, capture, repeat. The result still has to be opened and looked at.
