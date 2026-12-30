---
name: banner-social-graphics
description: "Platform-sized composite graphics laid out in HTML/CSS with editable text and CTA: hero banner, cover, social post image, carousel cards, OG share image, video thumbnail, safe zones. Banner tasarla, sosyal gönderi görseli, kapak, karusel, küçük resim."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Banner and social graphics

Design platform-sized composite graphics (banners, covers and headers, website heroes, social posts, carousel cards, link-share images, video thumbnails, display ads, print banners) as HTML/CSS at the exact pixel size, with headline, copy and CTA kept as live, editable text over a text-free visual, then export to PNG and verify size, safe zones and contrast numerically.

## When to use

- A banner, cover, header, hero, social post image, story, pin, display ad or print banner at a platform size.
- A link-share (OG) image or a set of share images from one template.
- A swipeable multi-card carousel post.
- Video thumbnails as A/B options that fit a channel's identity (thumbnail mode).
- One design adapted to several platform sizes.

## When not to use

- A single photo, illustration, texture or background with no layout or text: `image-generate-edit`.
- Logos, icon sets, favicons, brand identity boards: `logo-icon-identity`.
- Product photo sets and mockups: `product-image-set`. Article illustrations and infographics: `article-visuals`.
- Writing headlines and post copy, or post-publish analytics: the content and social methods. Full web pages or app UI: the frontend methods. Video editing.

## Requirements

- None mandatory: plain HTML/CSS and a browser.
- PNG export (optional): Playwright for Python or a local Chrome/Chromium for `scripts/export_png.py`. Without either, deliver the HTML and mark PNG export as pending.
- `python3`; Pillow for `graphic_guard.py final` and for slicing carousels (`python3 -m pip install Pillow`). `graphic_guard.py contrast` and `profile` need only the standard library.
- Generated backgrounds (optional): `image-generate-edit` with whatever backend is available; paid image APIs only with the user's approval.

## Steps

1. **Gather requirements** (ask only what is missing):
   1. Purpose: social cover, post, carousel, ad, website hero, link-share image, video thumbnail, print.
   2. Platform and size, or custom dimensions.
   3. Content: headline, subtext, one CTA, logo placement. For thumbnails: the source content and title.
   4. Brand: guidelines, logo files, colors, typefaces, imagery. Use only what is supplied or verified.
   5. Style preference; offer directions from [references/art-direction.md](references/art-direction.md) if unsure.
   6. Number of options (default 3) and deliverable (PNG, HTML, both).

   Route thumbnails to [references/video-thumbnail-mode.md](references/video-thumbnail-mode.md) and multi-card posts to [references/carousel-cards.md](references/carousel-cards.md); the remaining steps still apply.

2. **Fix the exact size and safe zone** from [references/sizes-and-safe-zones.md](references/sizes-and-safe-zones.md). Note avatar overlaps, feed UI bands, the channel-art safe area or print bleed. For several platforms, plan one HTML file per concept per size and re-compose per ratio instead of scaling.

3. **Choose 2-3 art directions** that suit the purpose and say in one line how each serves it. Optionally collect 3-5 composition references if browsing is allowed.

4. **Choose the visual source** per option: user-supplied or licensed assets first; CSS-built visuals (gradients, shapes, type) for a dependency-free result; real 2x screenshots for product UI (never generated UI); a generated background through `image-generate-edit` at the target ratio when a mood image is needed. Every generated background prompt says: "No text, letters, numbers, punctuation, labels or UI anywhere."

5. **Build the HTML** from [templates/banner.html](templates/banner.html) (or [templates/carousel.html](templates/carousel.html)): canvas at the exact CSS pixel size, critical content inside `.safe`, 3-zone hierarchy (top logo or value, middle message, bottom CTA). Rules:
   - At most 2 typefaces; headline >= 32 px (48 px at 1080 wide), body >= 16 px (24 px at 1080 wide).
   - One CTA with an action verb, >= 44 px tall, bottom-right by default.
   - Text contrast >= 4.5:1 (3:1 only for large text); text under about 20% of the area for ads.
   - Local or supplied font files where possible; any web-font link needs a fallback stack.
   - No tracking scripts, no remote images you have not checked; keep assets next to the HTML.
   Name files `{style}-{width}x{height}.html`.

6. **Export** each option at its exact size:

   ```bash
   python3 scripts/export_png.py designs/gradient-1200x630.html --size 1200x630 --out exports/gradient-1200x630.png
   ```

   Exit code 3 means no capture backend: deliver the HTML and say "PNG export pending". Details, retina export and other capture routes: [references/export-and-delivery.md](references/export-and-delivery.md).

7. **Verify numerically**, then by eye:

   ```bash
   python3 scripts/graphic_guard.py final --image exports/gradient-1200x630.png --expected-width 1200 --expected-height 630 \
     --safe-box 'headline:150,120,1050,330' --safe-box 'cta:860,470,1050,530'
   python3 scripts/graphic_guard.py contrast --fg '#F8FAFC' --bg '#0F172A'
   ```

   Get the boxes from the page: mark each critical element with `data-guard="label"` (the templates already do) and run `guardBoxes()` in the browser console or a browser tool's script evaluation; it prints the `--safe-box` arguments in inclusive design pixels (x2 = right edge - 1; passing `right` itself fails an element that sits exactly on the safe-zone edge by 1 px). Then open the PNG at 50% size (or 320 x 180 for thumbnails): one focal point, nothing clipped, fonts loaded. Fix the HTML and re-export until every check passes. Print: HTML gives RGB without bleed; build at final size plus 3-5 mm bleed and state that CMYK conversion at 300 DPI happens in a print-capable tool.

8. **Present side by side**: style name, PNG (or HTML preview), 1-2 line rationale, path and dimensions. Iterate on feedback; save each round as new files (`-v002`), never overwriting a version the user has seen.

9. **Deliver**: files under `assets/banners/{campaign}/` (`designs/`, `exports/`, `manifest.md` with sizes, sources and licenses of every image, guard output). For share images add the OG meta tags and alt text; compress to the platform's weight limit. Never publish, upload or replace a live asset without explicit approval.

## Modes

- **Carousel cards** ([references/carousel-cards.md](references/carousel-cards.md)): card count from content density (3-18, usually 9 or fewer), cover plus one idea per content card plus a summary card with the CTA; cards stacked in one column so one capture slices into exact cards (`--split-height`).
- **Video thumbnail** ([references/video-thumbnail-mode.md](references/video-thumbnail-mode.md)): channel profile and approved references first; three promise lanes (verdict or tension, proof or outcome, decision utility); relationship encoded as geometry with the hero at 2-3x the area of each subordinate; copy-off test; at most 3 visual groups plus 1 text block; 64/36 px edge margins and a clear 154 x 72 duration-badge corner checked with `--preset video-thumbnail`; A/B review board grouped by headline with an `A / B / neither / combine` feedback line; versioned, non-overwriting revisions.

## Verification

- Every delivered PNG passes `graphic_guard.py final` at its exact size with the critical boxes listed (thumbnails with `--preset video-thumbnail`); output pasted in the manifest.
- Text colors pass `graphic_guard.py contrast` (worst background decides for text over images).
- Each option was viewed at its real display size; the reasoning for the recommended option is stated.
- No generated image contains text; all copy is live HTML or verbatim-checked in the render.
- If export was not possible, the delivery says "PNG export pending" and includes the HTML.
- Script self-test: `python3 -m unittest discover -s tests -v` from this folder.

## Pitfalls

| Pitfall | Instead |
|---|---|
| Generating the headline inside the image | Text-free background, live HTML text |
| Designing at one size and scaling to others | Re-compose per ratio, one HTML per size |
| Logo, CTA or text near the edge or under platform UI | Central 70-80%, numeric guard check |
| Several CTAs or 3+ typefaces | One CTA, max 2 typefaces |
| Contrast judged by eye over a photo | Sample lightest and darkest areas, add a scrim |
| Invented brand colors or a redrawn logo | Only supplied or verified brand assets |
| Generated product UI | Real screenshots |
| Thumbnail options that differ only cosmetically | Different promise lanes |
| Shrinking elements to fit a busy thumbnail | Remove or group to 3 visual groups |
| Overwriting a version the user already reviewed | New version file, keep the old one |
| Exporting before web fonts load | Let the export wait (default 3 s) and check the PNG |

## References

- [references/sizes-and-safe-zones.md](references/sizes-and-safe-zones.md): use-case to size table, platform sizes, display ads, print specs, safe zones.
- [references/art-direction.md](references/art-direction.md): 22 styles, 3-zone hierarchy, CTA and typography rules, visual-source decision.
- [references/carousel-cards.md](references/carousel-cards.md): card counts and roles, capture layout, one design across platforms.
- [references/video-thumbnail-mode.md](references/video-thumbnail-mode.md): channel profile, lanes, gates, scoring, mark verification, QA, review board.
- [references/export-and-delivery.md](references/export-and-delivery.md): capture, verification, web optimization, OG tags, naming.
- Templates: [banner.html](templates/banner.html), [carousel.html](templates/carousel.html), [channel-profile.md](templates/channel-profile.md), [review-board.md](templates/review-board.md).
