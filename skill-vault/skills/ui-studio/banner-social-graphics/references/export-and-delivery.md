# Export and delivery

## Capture at the exact size

`scripts/export_png.py` uses Playwright for Python when installed, otherwise a local Chrome or Chromium in headless mode. It waits for load and web fonts (`--wait`, default 3 s), captures exactly `--size` design pixels, verifies the PNG dimensions, and can slice a vertical stack into cards.

```bash
python3 scripts/export_png.py designs/minimalist-1500x500.html --size 1500x500 --out exports/minimalist-1500x500.png
python3 scripts/export_png.py designs/hero.html --size 1200x630 --scale 2 --out exports/hero-1200x630@2x.png
CHROME_BIN=/path/to/chromium python3 scripts/export_png.py ...      # explicit browser binary
```

Exit codes: 0 ok, 1 capture or size check failed, 2 bad arguments, 3 no capture backend. With 3, deliver the HTML and state "PNG export pending"; do not name a tool that is not installed.

Headless Chrome needs to create a socket directory; inside a restrictive command sandbox it can fail with "Failed to create socket directory". Run the export where the browser is allowed to start, or use Playwright. Some Chrome builds keep running after writing the screenshot; the script detects the finished file and closes the browser itself.

Other capture routes, if the host offers them: a browser automation tool or MCP server (set the viewport to the exact size, wait 3-5 s for fonts, screenshot the `.canvas` element), or a Playwright/Puppeteer script in Node. Use a 2x device-scale factor for retina-quality exports and keep design pixels for the checks.

## Verify before presenting

1. Dimensions match the spec (the script checks; `graphic_guard.py final` re-checks with safe boxes).
2. Fonts actually loaded (no fallback system font), no overflow or clipped text, no scrollbar artifacts.
3. Critical boxes inside the safe zone: `python3 scripts/graphic_guard.py final ...`.
4. Text contrast >= 4.5:1: `python3 scripts/graphic_guard.py contrast --fg '#FFFFFF' --bg '#2563EB'`.
5. Readable at the size it is seen: open the PNG at 50% (feed) or 320 x 180 (video thumbnail).
6. File weight within the platform limit; otherwise compress or convert (below) within the spec.

## Optimize for the web

| Format | Use |
|---|---|
| WebP | Default for photos and graphics on the web |
| AVIF | Smallest files where supported |
| PNG | Transparency, flat graphics with text, platforms that require it |
| JPEG | Fallback and platforms that reject WebP |
| SVG | Logos and icons only |

```bash
cwebp -q 80 hero.png -o hero.webp                                   # libwebp
python3 -c "from PIL import Image; Image.open('hero.png').save('hero.webp', quality=82)"
```

Targets: hero images under about 200 KB, thumbnails under about 100 KB, display ads within the network cap (often 150 KB). Serve WebP with a JPEG/PNG fallback, set explicit `width`/`height` attributes to avoid layout shift, lazy-load below-the-fold images.

## Share-image metadata

```html
<meta property="og:image" content="https://example.com/og/page-name.webp">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Descriptive alt text">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="https://example.com/og/page-name.webp">
```

If a target platform's link preview does not render WebP, use PNG or JPEG for that share image. Write descriptive alt text (what the image shows and says, not keyword lists) and suggest an `ImageObject` with `url`, `width`, `height` and `caption` when the page uses structured data. For many pages with dynamic titles, render share images from one HTML template plus page data (same `export_png.py` loop, or an edge image-rendering library in the site's framework).

## Naming and folders

```text
assets/banners/{campaign}/
├── designs/minimalist-1500x500.html
├── exports/minimalist-1500x500.png
├── exports/gradient-1500x500.png
├── exports/minimalist-1080x1080.png
└── manifest.md
```

- `{style}-{width}x{height}.{ext}` in kebab-case; for time-bound campaigns prefix a date (`{YYMMDD}-{style}-{size}.png`); for published web images use descriptive names (`spring-sale-hero-1200x630.webp`).
- New rounds are new files (`-v002`); never overwrite an export the user has seen.
- `manifest.md` lists each current file, size, platform, style, sources of every image used (generated, licensed stock with license, supplied), and guard output.

## Present

Show all options side by side. For each: art-direction name, the PNG (or HTML preview when capture is pending), the design rationale in 1-2 lines, path and dimensions. Iterate on feedback; do not publish or upload anywhere without explicit approval.
