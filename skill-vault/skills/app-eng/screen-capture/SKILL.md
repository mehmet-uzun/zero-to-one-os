---
name: screen-capture
description: "Produce screenshot image files: full-page capture of long or lazy-loaded web pages, element, window, region, whole desktop, multi-monitor, responsive width sets, render local HTML to image. Not analysis or video. Ekran görüntüsü al, tam sayfa yakala, pencere, bölge, duyarlı genişlik."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Screen capture

Produce a correct screenshot file (and show it) for a web page, an HTML file, an app window, a region or the whole desktop, with the right tool for each case and a check that the file is what was asked for.

## When to use

- The user asks for a screenshot, a long or full-page capture, a window or region shot, one image per monitor, or the same page at several widths.
- A local HTML file or component must be rendered to an image for review.
- You need your own visual check of something you built.

## When not to use

- Reading, measuring or comparing an existing image: `screen-image-analysis`.
- Moving pictures (GIF, video): `ui-demo-recording`.
- Operating an app by clicking: `desktop-operator`.
- A browser or design tool that already has its own screenshot command: use that first (tool-specific capture beats an OS capture); come back here when it cannot reach the target.

## Requirements

- Web full page: Node 22+ and Chrome or Chromium with remote debugging enabled (`scripts/full_page_screenshot.mjs`). Optional Pillow to stitch pages taller than 16000 px.
- HTML file or URL without login: python3 and any Chrome, Chromium or Edge (`scripts/html_shot.py`, uses a throwaway profile).
- Desktop: python3; macOS needs Screen Recording permission and `swift` (Xcode command line tools); Linux needs one of `scrot`, `gnome-screenshot`, ImageMagick `import`; Windows uses PowerShell.
- No paid service is needed.

## Steps

1. **Pick the target and the tool.**

| Target | Tool |
|---|---|
| Local HTML, public URL, one or many widths | `python3 scripts/html_shot.py SRC -o out.png --width 1280 [--full-page] [--scale 2]`; set of widths: `bash scripts/responsive_shots.sh SRC outdir 375 768 1440` |
| Page in the user's open, logged-in tab, SPA with inner scroll containers, lazy images | `node scripts/full_page_screenshot.mjs --list`, then `node scripts/full_page_screenshot.mjs <targetId> out.png --width 1200 --dpr 1` |
| URL needing the user's browser session or heavy SPA | `node scripts/full_page_screenshot.mjs --url URL out.png --wait 15000` (opens a background tab and closes it) |
| Desktop, one app, one window, region, active window, every monitor | `python3 scripts/take_screenshot.py ...` (`--list-windows --app NAME`, `--window-id N`, `--region x,y,w,h`, `--active-window`); Windows: `take_screenshot.ps1` |
| One element | the browser tool's element screenshot; or capture the page and crop with `screen-image-analysis` |

2. **Decide where the file goes.** The user's path if given; otherwise the OS screenshot folder; when the capture is only for your own inspection, the temp directory. Always report the saved absolute path.
3. **Check permissions once.** macOS: `bash scripts/ensure_macos_permissions.sh` (combine with the capture in one command to avoid repeated prompts). Chrome remote debugging: `node scripts/full_page_screenshot.mjs --check`; if it fails, ask the user to enable remote debugging at `chrome://inspect/#remote-debugging`.
4. **Capture.** Full-page web: the script finds scroll containers and removes their height limits, scrolls to trigger lazy images, waits for the element count to stop changing and for images to load, then captures in one pass (tiles of 8000 px above 16000 px, stitched). Pick the width by content: about 1200 for articles, 1440 and up for dashboards, 375, 768 and 1440 for responsive sets. Use `--dpr 1` on tall pages.
5. **Verify the file.** Check dimensions (`python3 -c "from PIL import Image; print(Image.open('out.png').size)"`, or `sips -g pixelWidth -g pixelHeight` on macOS), then open the image yourself. An image nobody looked at is not evidence.
6. **Show it and review privacy before sharing.** See below.

## Privacy review before sharing

Look at the whole image: no secrets, tokens, personal data, unrelated tabs or notifications, no URL carrying credentials. Crop or mask when needed. Prefer a throwaway profile (`html_shot.py`) over attaching to the user's real browser; attach to an open tab only for the page the user named, and never list, read or capture other tabs.

## Verification

- Output file exists, has the expected width, and its height matches the page (a truncated bottom means a scroll container was missed).
- You opened the image and the intended content is visible and fully loaded (no blank sections, no spinners, no cookie banner covering it).
- The reported path is absolute and the capture settings (width, dpr, mode) are stated.

## Pitfalls

- Blank or white image: the page was not loaded; raise `--wait` (SPAs need 10000 to 15000 ms).
- Truncated bottom: a nested scroll container; use the CDP script rather than the plain Chrome CLI mode.
- Out of memory on tall pages: lower `--dpr` to 1, lower `--width`, or use `--max-pixels` with `html_shot.py`.
- Raising the viewport height to fit the page changes `vh` layout; keep the viewport and use `--full-page`.
- Login-protected pages through a new URL show the login wall: use the open tab (target id) instead.
- Never activate or raise apps to capture them. The window must already be visible; otherwise ask.
- Do not attach to a browser debugging port the user did not intend to expose. Report what is attached.

## References

- [Troubleshooting and settings](references/troubleshooting.md)
- Related: `screen-image-analysis`, `desktop-operator`, `ui-demo-recording`.
