# Scroll audit (capture and analyze)

A scroll-driven page has no single state: its failures live between the positions you happened to look at. These two scripts measure them instead of eyeballing a folder of frames. `scroll_audit_capture.mjs` walks the page and records numbers; `scroll_audit_analyze.py` turns the numbers into findings. The capture rules they automate are in capture-and-compare.md section 5.

## Requirements

- Node 18 or newer and `playwright-core` resolvable from the project folder (or point `SCROLL_AUDIT_PLAYWRIGHT` at an existing `playwright-core` folder). The script never installs it; adding it to a project (`npm i -D playwright-core`) needs the user's approval. Without it the capture exits 3 and the review falls back to manual six-position screenshots.
- An installed Chrome (found on the usual macOS, Linux and Windows paths, or set `SCROLL_AUDIT_CHROME`). A Playwright-managed Chromium lacks the H.264 decoder, so every `<video>` stays on its poster and video findings become meaningless; the report then carries a warning.
- `python3` 3.8+ for the analyzer (standard library). Pillow only for the optional contact sheet.
- The capture starts no server and opens no port (Playwright talks to the browser over a pipe). It only scrolls: no clicks, no typing, no navigation away from the target, so the browser safety rules in capture-and-compare.md section 7 hold. Point it at a local dev server or a built HTML file; a non-local URL is read-only but still a request to someone else's server.

## Run

Three runs per page: desktop, phone, reduced motion.

```bash
CAP=RECIPE_DIR/scripts/scroll_audit_capture.mjs
node "$CAP" --url http://localhost:3000/ --out OUT/scroll/desktop
node "$CAP" --url http://localhost:3000/ --out OUT/scroll/phone --width 390 --height 844 --mobile
node "$CAP" --url http://localhost:3000/ --out OUT/scroll/reduced --reduced-motion
python3 RECIPE_DIR/scripts/scroll_audit_analyze.py OUT/scroll/desktop OUT/scroll/phone OUT/scroll/reduced \
  --format md --json-out OUT/scroll/report.json --md-out OUT/scroll/report.md --sheet OUT/scroll/sheet.png
```

Useful capture options: `--sections "<css>"` when sections are not `<section>` or `[data-scroll-section]` elements (without a match it samples uniformly down the page, `--uniform-steps`); `--cues "<css>"` to mark authored scroll cues explicitly (any text whose opacity changes while on screen counts as a cue anyway); `--ready "<css>"` to wait for a hydration marker; `--per-section` for denser sampling; `--settle-ms` and `--timeout-ms` for slow scrubbed media; `--no-shots` to skip the step PNGs.

## What the capture records

Per section, six positions from the moment its top enters the bottom of the viewport to the moment its bottom leaves the top (nudged off the exact seams), so the same fractions of every section are sampled on every run and an edit elsewhere does not move them. A section that holds a sticky stage is sampled across its pinned travel, plus its slide-in and slide-out where the stage covers 60, 75 and 90 % of the viewport: that is where a clip mapped to pinned progress sits on its first or last frame.

At each position it waits until a visual signature stops changing (or the timeout passes; the step is then marked unsettled) and writes, in `samples.json`:

- every on-screen text element: effective opacity (the product of its own and every ancestor's), text colour and text fill colour, line boxes, and for each line the 5th percentile, 95th percentile and mean background colour under it, sampled from a second frame shot with the glyphs made transparent. That frame keeps every scrim, gradient, blend and video frame behind the line, which is the composited background a reader actually sees;
- what covers a line, if anything: a painting element on top of the line's centre. Content passing under fixed or sticky chrome is recorded as `under` and not graded for contrast;
- every on-screen video: `readyState`, `currentTime`, duration, paused, decoded width, how much of the viewport it covers;
- the visual-state signature (positions, opacity, transforms and clip paths of visible elements; boxes that span the whole viewport and playing clips are left out because their own movement is invisible) and a 32 x 18 luminance thumbnail;
- console errors and failed requests during the run. The URL is stored without its query string, a file target by its base name only.

## Findings

| Kind | Rule | Severity |
|---|---|---|
| `contrast-fail` | the text colour blended at its effective opacity over the darker and the lighter background extreme under the line, worst of the two, at the worst frame the line is ever shown on, below the WCAG AA need: 4.5:1, or 3:1 for text 24 px and larger or 18.66 px and larger at weight 700. Only text at 0.85 opacity or more is graded (`--min-opacity`), so a fade in progress is not judged at a passing frame; text that holds one faint opacity (0.15 or more, `--faint-min`) on every sample is its resting state and is graded at that opacity | HIGH below 3:1, else MEDIUM |
| `contrast-unmeasurable` | transparent fill (gradient or clipped text) | LOW; judge by eye |
| `dead-scroll` | two or more consecutive samples (`--dead-steps`) with the same signature and a still thumbnail (mean difference at most 1.5 of 255, `--still`), spanning at least a quarter viewport (`--dead-min-vh`) | HIGH from one viewport, else MEDIUM; LOW under reduced motion, where a still hold can be authored |
| `cue-never-peaks` | a scroll cue whose best sample stays below 0.8 opacity (`--cue-peak`), or below full opacity | MEDIUM, or LOW |
| `never-revealed` | text on screen in two or more samples that never becomes visible: a reveal that failed and left a blank band | HIGH (MEDIUM when pointer-events is none throughout: a closed menu or tooltip) |
| `text-covered` | another painting element on top of a visible line | HIGH for h1-h3, else MEDIUM |
| `video-undecoded` | a visible video that never decoded a frame (`readyState` below 2 or no video width): the visitor sees only the poster | HIGH; LOW under reduced motion |
| `video-stuck` | an autoplay video that never advanced while visible | MEDIUM |
| `video-frozen` | a driven (paused, scrubbed) video covering at least 30 % of the viewport whose time does not move while the page scrolls: on its first or last frame for 0.15 viewports or more, mid-clip for half a viewport or more (an intentional settle is shorter) | MEDIUM |
| `capture-invalid` | the page is taller than the viewport but the scroll position never moved (the page scrolls an inner container or virtualises the document) | HIGH; nothing else in that run is evidence: recapture |
| `capture-unsettled` | samples that never reached a still frame | LOW; read those samples against the frames |

Exit codes: capture 0 ok, 1 navigation or runtime failure, 2 bad input, 3 missing dependency; analyzer 0 no finding at or above `--fail-on` (default `high`), 1 otherwise, 2 bad input.

## Reading the result

- Each analyzer row becomes one finding row in the review with the step PNG (or the contact sheet, where flagged steps have a red border) as evidence and the measured value quoted. Open the frame for every HIGH before reporting it: the numbers point, the picture confirms.
- A `capture-invalid` or a run where most steps are unsettled is an `[evidence]` problem: fix the capture, not the product.
- Not measured, and said so in the report: gradient or clipped text, canvas and WebGL content beyond the thumbnail, overlays with `pointer-events: none`, text passing under fixed chrome, and anything that only a real phone shows (video decoding, autoplay policy, low-power mode, touch scrolling).

Ported from the analysis passes of scroll-craft's verification harness (MIT): per-section sampling with pinned slide-in and slide-out, settle before capture, contrast measured on the composited frame (graded here against both background extremes under the line), dead scroll, cues that never peak, frozen and poster-stuck clips. Its scroll engine, build workspace and paid generation were not taken.
