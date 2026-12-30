# Carousel and multi-card posts

Swipeable knowledge-card posts and multi-platform sets built from one design.

## Card count from content density

- One core idea per card. Count the ideas first, then add the cover and the summary card.
- Short content: 3-6 cards in total. Long content: more, up to the platform's per-post limit (commonly 10-20 images; one card-heavy platform caps at 18), but 9 or fewer usually performs best.
- If the ideas do not fill a card each, merge them; never pad with filler cards.

## Card roles

| Card | Content |
|---|---|
| Cover (1) | Very large title, one-line subtitle, one hook tag ("Save this", "Read before you start") |
| Content (2 .. N-1) | One point per card: number, short heading, 1-3 short sentences, 1-2 concrete examples; an icon or emoji is optional |
| Summary (N) | Recap of the points plus one call to action (save / follow / comment / visit) |

## Visual rules

- Size: 1080 x 1440 (3:4) for tall knowledge cards, or 1080 x 1350 (4:5) for standard feeds; one size per post.
- Mobile first: large type (headings 72 px+, body 40 px at 1080 wide), wide line height (1.4-1.6), strong contrast.
- Soft, low-saturation or brand palette; rounded elements; generous white space.
- Same margins, type scale and accent on every card so the set reads as one piece.
- Optional small signature (author or date) in the same corner of every card, outside the critical area.

## Layout for capture

Stack the cards in one column with no gaps (`templates/carousel.html`). One capture of width x (card height x N) can then be sliced into exact cards, and each card also has an `id` for per-element capture by a browser tool:

```bash
python3 scripts/export_png.py carousel.html --size 1080x7200 --split-height 1440 --out exports/topic.png
# -> exports/topic.png (full stack) and topic-01.png ... topic-05.png
```

Check one card with the guard (default central 80%); `guardBoxes(document.getElementById("card-01"))` in the page prints that card's boxes in card-relative pixels:

```bash
python3 scripts/graphic_guard.py final --image exports/topic-01.png --expected-width 1080 --expected-height 1440 \
  --safe-box 'title:120,420,960,900'
```

## One design, many platforms

1. Agree 3-5 concepts with the user before building (vary composition, color and type approach).
2. For each approved concept and each target size, write one HTML file: `idea-1-instagram-post-1080x1080.html`, `idea-1-story-1080x1920.html`, ... Re-compose per ratio; do not just scale.
3. Independent sizes can be built and exported in parallel (one subagent per size or per concept).
4. Export each at its exact size, open the PNGs, fix overflow, missing fonts, clipped text and safe-zone breaks, re-export.
5. Report per file: size, platform, concept, design decisions (palette, type, layout, brand alignment) and test suggestions.

Per-platform tone: visual-first with little text for photo-led feeds; more informative copy for link-share feeds; bold, theme-safe headlines for fast text feeds; clean, data-led visuals for professional networks; vertical how-to cards for pin boards; face close-ups and bright color for video thumbnails.
