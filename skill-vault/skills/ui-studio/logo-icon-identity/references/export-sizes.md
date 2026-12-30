# Export sizes for icons, app icons and favicons

Export from the final SVG, or from a square master of at least 1024 px. Platform requirements change; check the current store and platform guidelines before a submission.

## Contents

- [Script presets](#script-presets)
- [Web and favicon](#web-and-favicon)
- [iOS and iPadOS](#ios-and-ipados)
- [Android](#android)
- [macOS](#macos)
- [Windows](#windows)
- [Density sets for UI icons](#density-sets-for-ui-icons)

## Script presets

```bash
python3 scripts/export_sizes.py favicon      --src symbol.svg --out exports/web [--bg "#FFFFFF"] [--maskable-scale 0.56]
python3 scripts/export_sizes.py app-icon     --src symbol.svg --out exports/app --bg "#0F766E" [--scale 0.7] [--adaptive-scale 0.44]
python3 scripts/export_sizes.py density      --src upload.svg --name upload --base 24 --out exports/icons [--platform apple|android|both]
python3 scripts/export_sizes.py macos-iconset --src symbol.svg --name AppIcon --out exports/mac [--bg "#0F766E" --scale 0.8]
python3 scripts/export_sizes.py custom       --src symbol.svg --name mark --sizes 16,24,32,48,64,256 --out exports/misc [--ico]
python3 scripts/export_sizes.py legibility   --src mark.svg --out review/ [--sizes 16,32,64]
```

- Input: PNG, JPEG or WebP (square master; upscaling prints a WARN) or SVG (rendered at each size by the first available rasterizer: `cairosvg`, `rsvg-convert`, `resvg`, `inkscape`, `magick`, then macOS `sips`, which may drop transparency). Exit code 3 means no SVG rasterizer was found: export a 1024 px PNG master another way and pass that.
- Every written file is printed as `OK <path> <width>x<height>`.
- `--scale` places a transparent symbol on the `--bg` color at that fraction of the canvas; use `--scale 1` when the source is already a full-bleed icon.
- `legibility` writes `legibility-sheet.png`: each size at 1:1 and enlarged with hard pixels, on light and dark backgrounds, plus a one-color silhouette. Look at it; this is the 32 px and 16 px test.

## Web and favicon

| File | Size | Notes |
|---|---|---|
| `favicon.ico` | 16, 32, 48 in one file | Legacy browsers and bookmarks |
| `favicon.svg` | vector | Modern browsers; copied when the source is SVG. Can carry a `prefers-color-scheme` media query |
| `favicon-16x16.png`, `favicon-32x32.png` | 16, 32 | Optional PNG fallbacks |
| `apple-touch-icon.png` | 180 | Opaque (flattened on `--bg`); home-screen icon on Apple devices |
| `icon-192.png`, `icon-512.png` | 192, 512 | Web app manifest, `purpose: any` |
| `icon-maskable-512.png` | 512 | `purpose: maskable`; artwork inside the central circle of 80% diameter. Default `--maskable-scale 0.56` keeps even square artwork inside it |

The script also writes `head-snippet.html` and `manifest-icons.json`:

```html
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
```

## iOS and iPadOS

| Asset | Size | Rules |
|---|---|---|
| App Store / app icon | 1024 x 1024 single size | Current build tools derive the smaller sizes. No transparency, square corners (the system applies the mask), no text that must be read |
| Optional appearance variants | 1024 x 1024 | Newer OS versions accept dark and tinted variants; check current guidance |

`app-icon` writes `ios/AppIcon-1024.png` flattened on `--bg` with no alpha channel.

## Android

| Asset | Size | Rules |
|---|---|---|
| Store listing icon | 512 x 512 PNG, at most 1 MB | Full square; the store applies its own mask and shadow |
| Adaptive launcher foreground | 108 x 108 dp (432 px at xxxhdpi) | Transparent; visible area about 72 dp; keep artwork inside the central 66 dp circle. Default `--adaptive-scale 0.44` fits square artwork; up to about 0.6 for round artwork |
| Adaptive launcher background | 108 x 108 dp | Solid color or simple pattern |
| Monochrome layer | 108 x 108 dp | Themed icons on newer versions; single-color silhouette |
| Legacy launcher (only for old minimum SDKs) | 48 dp: 48, 72, 96, 144, 192 px | Export with `custom --sizes 48,72,96,144,192` |

`app-icon` writes `android/play-store-512.png`, `android/ic_launcher_foreground.png`, `android/ic_launcher_background.png` and `android/ic_launcher_monochrome.png` (432 px each for the layers); reference them from an adaptive icon XML in `mipmap-anydpi-v26`.

## macOS

`.iconset` folder with `icon_16x16.png`, `icon_16x16@2x.png` (32), `icon_32x32.png`, `icon_32x32@2x.png` (64), `icon_128x128.png`, `icon_128x128@2x.png` (256), `icon_256x256.png`, `icon_256x256@2x.png` (512), `icon_512x512.png`, `icon_512x512@2x.png` (1024). Convert on macOS with `iconutil -c icns AppIcon.iconset`. macOS icons keep their own shape and shadow inside the canvas; leave about 10% margin (`--scale 0.8` when placing a symbol).

## Windows

ICO with 16, 24, 32, 48, 64 and 256 px: `custom --sizes 16,24,32,48,64,256 --ico`.

## Density sets for UI icons

| Platform | Scales | Output |
|---|---|---|
| Apple asset catalog | 1x, 2x, 3x of the base point size | `<name>.imageset/` with `<name>.png`, `<name>@2x.png`, `<name>@3x.png` and `Contents.json` |
| Android drawables | mdpi 1x, hdpi 1.5x, xhdpi 2x, xxhdpi 3x, xxxhdpi 4x of the base dp size | `drawable-<density>/<name>.png` (name lowercased, underscores) |

Prefer vector formats where the platform supports them (SVG on the web, vector drawables on Android, PDF or SVG assets in Apple catalogs with preserved vector data); export bitmaps only when the target needs them.
