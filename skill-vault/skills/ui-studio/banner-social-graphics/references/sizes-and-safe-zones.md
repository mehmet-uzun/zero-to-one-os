# Sizes and safe zones

Platform specs change; when a placement matters (paid ads, store listings), confirm the current spec in the platform's own help pages and note the check date in the manifest.

## Use case → size

| Use case | Final size (px) | Ratio | Background to generate (closest ratio, then cover-crop) | Notes |
|---|---|---|---|---|
| Link share / OG image | 1200 x 630 | 1.91:1 | 16:9, about 1K wide | Also works as blog hero; keep text large, it shows small |
| Blog / article hero | 1200 x 630 or 1920 x 1080 | 1.91:1 / 16:9 | 16:9, about 2K | Text-free backgrounds; headline in HTML |
| Website full-width hero | 1920 x 600-1080 | ~3:1 to 16:9 | 16:9 or 21:9, 2K | Design for crops at 1280 and 390 wide |
| Section banner | 1200 x 400 | 3:1 | 21:9 then crop | |
| Email header | 600 x 200 (export 2x) | 3:1 | 21:9 then crop | Many clients block images; never put the only CTA in the image |
| Square social post | 1080 x 1080 | 1:1 | 1:1, 1K | |
| Portrait social post / carousel card | 1080 x 1350 | 4:5 | 4:5 | Strongest feed footprint |
| Tall knowledge card | 1080 x 1440 | 3:4 | 3:4 | Card carousels |
| Story / reel cover / vertical video cover | 1080 x 1920 | 9:16 | 9:16 | Platform UI covers the top and bottom bands; keep text out of them |
| Vertical pin | 1000 x 1500 | 2:3 | 2:3, 2K | |
| Video thumbnail | 1280 x 720 | 16:9 | 16:9 | Thumbnail mode: [video-thumbnail-mode.md](video-thumbnail-mode.md) |
| Tall infographic | 1080 x 1620 or larger | 2:3 | 2:3 | Data visuals belong to the article and chart methods |
| Favicon / app icon | 512 x 512 source | 1:1 | - | Use `logo-icon-identity` |

## Social platforms

| Platform | Type | Size (px) | Ratio |
|---|---|---|---|
| Facebook | Cover (desktop) | 820 x 312 | ~2.6:1 |
| Facebook | Cover (mobile view) | 640 x 360 | ~16:9 |
| Facebook | Event cover | 1920 x 1080 | 16:9 |
| Facebook | Link share / post | 1200 x 630 | 1.91:1 |
| X (Twitter) | Header | 1500 x 500 | 3:1 (avatar covers lower left) |
| X (Twitter) | In-feed image | 1200 x 675 | 16:9 |
| X (Twitter) | Ad / card | 800 x 418 | ~1.91:1 |
| LinkedIn | Personal banner | 1584 x 396 | 4:1 |
| LinkedIn | Company cover | 1128 x 191 | ~5.9:1 (larger uploads accepted at the same ratio) |
| LinkedIn | Feed image | 1200 x 627 | 1.91:1 |
| YouTube | Channel art | 2560 x 1440 | 16:9; safe area 1546 x 423 centered |
| YouTube | Thumbnail | 1280 x 720 | 16:9 |
| Instagram | Post | 1080 x 1080 or 1080 x 1350 | 1:1 / 4:5 |
| Instagram | Story / Reel | 1080 x 1920 | 9:16 |
| TikTok | Cover | 1080 x 1920 | 9:16 |
| Threads | Post | 1080 x 1080 | 1:1 |
| Pinterest | Pin | 1000 x 1500 | 2:3 |

## Profiles, listings and repositories

| Placement | Size (px) | Notes |
|---|---|---|
| Code repository social preview | 1280 x 640 | 2:1, shown in link cards |
| Mobile store feature graphic (Android) | 1024 x 500 | Required for the listing; store screenshots belong to the ASO methods |
| Product directory gallery | 1270 x 760 or 1280 x 720 | Real product screenshots outperform abstract art here |

## Display ads (standard IAB units)

| Name | Size (px) |
|---|---|
| Medium rectangle | 300 x 250 |
| Large rectangle | 336 x 280 |
| Leaderboard | 728 x 90 |
| Billboard | 970 x 250 |
| Wide skyscraper | 160 x 600 |
| Half page | 300 x 600 |
| Mobile banner | 320 x 50 |
| Large mobile banner | 320 x 100 |

Ad networks cap file weight (often 150 KB) and some limit text area; check the network's spec before export.

## Print

| Type | Size |
|---|---|
| Roll-up | 850 x 2000 mm |
| Step-and-repeat | 8 x 8 ft |
| Outdoor vinyl | 6 x 3 ft |
| Trade-show panel | 33 x 78 in |

Print specs: 300 DPI at final size (150 DPI acceptable for large format viewed from distance), 3-5 mm bleed on every side, CMYK, headline size by viewing distance (70 pt+ headlines for 3-5 m). HTML export is RGB and has no bleed: build the canvas at final size plus bleed, keep critical content inside the trim minus a safety margin, and hand the PNG to a print-capable tool (or the printer) for CMYK conversion. Say this explicitly in the delivery.

## Safe zones

- Critical content (logo, headline, CTA, product mark) inside the central 70-80% of the canvas; nothing critical within 50-100 px of an edge.
- Feed and story UI: keep critical content in the central 80%; on 9:16 the top and bottom bands (roughly 250 px each, more at the bottom on some apps) sit under app UI.
- Covers with avatars or profile photos (X header, LinkedIn banner, channel art): keep the avatar overlap area empty.
- Channel art: everything critical inside the centered 1546 x 423 safe area of the 2560 x 1440 canvas.
- Video thumbnails: numeric margins and the duration-badge corner in [video-thumbnail-mode.md](video-thumbnail-mode.md).

Check numerically after export:

```bash
python3 scripts/graphic_guard.py final --image exports/x-header-1500x500.png --expected-width 1500 --expected-height 500 \
  --safe-box 'headline:300,110,1200,330' --safe-box 'cta:1080,360,1260,420'      # default: central 80%
python3 scripts/graphic_guard.py final --image exports/og-1200x630.png --expected-width 1200 --expected-height 630 \
  --safe-fraction 0.7 --safe-box 'logo:200,110,360,170'
```

Box coordinates are inclusive design pixels (`x2` is the last pixel inside the box, i.e. right edge - 1). Run `guardBoxes()` in a template page to print them for every `[data-guard]` element, or measure the PNG. Add `--scale 2` for a 2x export.
