# Graphic card mode

Timed designed cards over an existing talking-head, interview or podcast clip: titles, lower thirds, data cards, quotes, side panels, picture-in-picture. The clip plays in full and untouched; cards are synced to the transcript.

This mode needs an HTML-to-video composition engine (see `html-video-composition`). Without one, deliver a card plan and static card images and say the render is pending; do not imitate the engine with ad hoc scripts when the brief calls for motion.

## 1. Work files

`metadata.json` (duration, width, height, fps), `audio.mp3`, `transcript.json` (flat list of `{text, start, end}`), `storyboard.json` (card outline), `cards/card-XX.html` (one fragment each), `index.html` (assembled composition), `output.mp4`.

Transcribe locally (Whisper-class model, no key needed). Fix obvious ASR errors by editing `text` only and keep `start` and `end`. Group words into sentences yourself. Clamp every card end and the composition duration to the media duration (ASR can overshoot the last word and leave a black tail).

## 2. How many cards

Pick a base pace from the video length, multiply by an information-density factor, floor at 5 cards, no upper limit.

| Duration | Base seconds per card |
|---|---|
| under 60 s | 6-8 |
| 60 s to 3 min | 8-12 |
| 3-10 min | 12-20 |
| 10-30 min | 20-35 |
| over 30 min | 30-60 |

| Density signal | Multiplier |
|---|---|
| High: many numbers and distinct claims, a new idea every 1-2 sentences | 0.7 |
| Medium: mixed data and narrative | 1.0 |
| Low: one extended story or argument, slow reflective pace | 1.5 |

`cardCount = max(5, round(duration / (basePace * multiplier)))`. Examples: 121 s with rich data, 10 x 0.7 = 7 s per card, 17 cards; 5 min mixed, 16 s per card, 19 cards; 60 s reflective, 15 s per card, 4, raised to the floor of 5. A user choice scales it: fewer = max(5, round(auto x 0.6)), more = round(auto x 1.5), or an explicit integer (min 5). A card held longer than about 15 s needs a richer layout (multi-step reveal, several sub-points); past about 8 s a static one-liner is dull. For very long pieces chunk the timeline into one sub-composition per chapter.

## 3. Five zones

| Zone | Bounds | Use |
|---|---|---|
| fullscreen | whole canvas | hero moments, big numbers, mantras |
| whiteboard | inset 40 px (or 45 percent of height in portrait) | dense data or annotated content |
| lower-third | bottom 30 percent band | annotation over visible video |
| side-panel | right 42 percent (landscape) or bottom 40 percent (portrait) | data on one side, video on the other |
| video-overlay | whole canvas, mostly transparent card | annotation over full-bleed video |

Layouts (how video and card share the canvas): split (50/50), stack (video on top about 52 percent, card below), pip (card fills the canvas, video in a rounded corner inset), overlay (video full-bleed, translucent card floating at the bottom). The storyboard records only `card.zone`; there is no per-card `layout` field, and layout is a motion recipe authored in the composition. The style group is the user's choice, but within it the style, layout and frame may vary per card as long as transitions read smoothly. Video bounds are set once for the composition; to make the video move between cards, tween the video wrapper, never the video element's own size. Use `object-fit: cover` inside the wrapper; if no cropping is acceptable (portrait source on landscape canvas) aim the tween at a rectangle with the source aspect ratio and fill the rest.

Output ratio: recommend 16:9 when source width/height is at least 1.5, 9:16 at 0.7 or less, 4:5 between. Mobile portrait needs larger type than the 1920x1080 references.

## 4. Decide visual direction (ask once)

Ask in one message: output ratio, layout, style group (warm paper and editorial, clinical and minimal, experimental and dark), and card density (auto, fewer, more, or a number). Show the computed recommendation and auto count. Use the host question tool when available; otherwise a plain numbered text message of four questions. Skip the questions and state the choices in one sentence when the user said to use defaults or decide for them: recommended ratio, `stack` layout, a neutral style matching the transcript tone, auto count. Auto-pick the video frame: polaroid or hairline for split and stack, plain for pip and overlay.

Palette: one accent per theme from five, vary the accent index across cards, reuse the same index within a narrative beat, 2-3 motion patterns repeated for coherence.

## 5. Storyboard and card contract

Storyboard fields per card: `id`, `intent`, `startSec`, `endSec`, `accentIndex`, `zone`, `contentHints` (kicker, title, detail, data, quote), optional `transition` (cut, fade, slide, wipe). Cards emerge from what is said; no fixed archetype list or narrative arc. Card times stay inside the composition and do not overlap unless intended (use track index for z-order).

Card HTML rules:

- One root element per card, scoped styles (every rule prefixed with the card id selector), no script tags, no external URLs, no inline event handlers, assets by relative path.
- Colors through CSS variables so a theme change is portable.
- Animations are declared with data attributes and compiled into one paused master timeline; deterministic only (no random, no wall-clock, no async setup). `repeat: -1` is allowed only under a finite root `data-duration`; for a loop that must end earlier, compute a finite repeat count from the video duration.
- Cards that share the canvas with the video (overlay, pip, lower-third, video-overlay) must have a transparent root; only fullscreen cards paint an opaque background.
- Prefer transform and opacity for motion. Do not animate the same property of one element from two timelines.
- Concrete font names in the body font stack, not a CSS variable the resolver cannot expand; bundle the font files.
- Build each card's static hero frame first (fully visible and readable), then animate into it.

## 6. Source preparation

Sources with a sparse keyframe interval (over about 1 s) freeze on seek in the renderer, leaving a frozen frame under the overlays. Re-encode the staged input with a keyframe every frame-rate worth of frames:

```bash
ffmpeg -y -i in.mp4 -c:v libx264 -crf 18 -g 30 -keyint_min 30 -pix_fmt yuv420p -movflags +faststart -c:a aac staged.mp4
```

Set `-g` and `-keyint_min` to the composition fps (24, 25, 30, 60). Keep the source program audio on the background video clip itself: set `data-has-audio="true"`, do not add `muted`, and do not add a separate audio element for the same file. The render then preserves the sound without a manual remux, and a cut or trim of the clip cuts its sound too. Keep the original file; the re-encode is a staging copy.

## 7. Check before the full render

- Single frames at chosen timestamps for each card type and each layout change.
- Video, cards, captions and diagrams do not unintentionally overlap; hidden video areas are clipped by the frame.
- Card text readable at 360 px wide; at least 0.5 s of hold per text change.
- If captions also run, graphic cards must yield: captions move around lower thirds and graphics, claim qualifiers take priority.
- Render once previews pass; inspect the finished file with the `video-inspector` recipe (black frames, freezes, loudness, first/middle/last frames).
