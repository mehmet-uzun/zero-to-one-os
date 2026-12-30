# Export pipeline (path A)

## Contents

- [Format decision table](#format-decision-table)
- [PNG](#png)
- [Headless deterministic capture](#headless-deterministic-capture)
- [MP4 and ffmpeg recipes](#mp4-and-ffmpeg-recipes)
- [GIF](#gif)
- [Video gotchas](#video-gotchas)
- [Multi-scene video: one clip per scene](#multi-scene-video-one-clip-per-scene)
- [In-browser capture: saveFrames and CCapture](#in-browser-capture-saveframes-and-ccapture)
- [SVG](#svg)
- [Ultra-high resolution: tiling](#ultra-high-resolution-tiling)
- [Hash-seeded platforms](#hash-seeded-platforms)

## Format decision table

| Need | Format | Method |
|---|---|---|
| single still | PNG | `s` key or viewer Download (`saveCanvas`) |
| print-quality still | PNG at target size | `node scripts/export-frames.js piece.html --frames 1 --query capture=1` with the canvas at the print size, or a scaled buffer |
| seed series | PNG set | batch loop or one headless run per `--query seed=N` |
| short loop | GIF | `g` key (`saveGif`), or MP4 frames -> ffmpeg palette GIF |
| video | MP4 | `bash scripts/render.sh piece.html out.mp4 --duration 10 --fps 30` |
| vector, plotter | SVG | p5.js-svg renderer |
| interactive delivery | HTML | the single self-contained file |

## PNG

```javascript
function keyPressed() { if (key === 's' || key === 'S') saveCanvas('piece-seed-' + CONFIG.seed, 'png'); }
```

Static piece saved once (never call `saveCanvas` every frame):

```javascript
function setup() { pixelDensity(1); createCanvas(3840, 2160); randomSeed(CONFIG.seed); noiseSeed(CONFIG.seed); noLoop(); }
function draw() { renderScene(); saveCanvas('output-seed-' + CONFIG.seed, 'png'); }
```

Higher resolution than the screen: render into `createGraphics(width * k, height * k)` after `buffer.scale(k)` with a `renderScene(g)` that draws into the buffer, then `buffer.save('hi.png')`. Use `pixelDensity(1)` and the exact target size; never rely on device scaling for final output.

Batch seeds:

```javascript
function exportBatch(start, count) {
  for (let i = 0; i < count; i++) {
    CONFIG.seed = start + i; randomSeed(CONFIG.seed); noiseSeed(CONFIG.seed);
    renderScene();                                // must repaint fully
    saveCanvas('seed-' + nf(CONFIG.seed, 5), 'png');
  }
}
```

Browsers may block many downloads in a row; for large batches run headless captures with `--query seed=N` instead.

## Headless deterministic capture

`scripts/export-frames.js` (Node 18+, `npm install puppeteer`):

- serves the sketch's folder on 127.0.0.1 so local fonts and images load;
- waits for `window._p5Ready === true` (set it in `setup()` together with `noLoop()`);
- frame 1 is what `setup()` drew; each further frame is one `redraw()`, so frame N corresponds exactly to the sketch's frame N;
- reads pixels with `canvas.toDataURL()` (exact canvas size regardless of CSS scaling); `--method screenshot` captures the element instead;
- without `_p5Ready` it falls back to timed capture and warns (frames may drop or repeat).

```bash
node scripts/export-frames.js piece.html --frames 1 --query "capture=1&seed=42" --output out/
node scripts/export-frames.js piece.html --frames 300 --width 1920 --height 1080 --output frames/
node scripts/export-frames.js piece.html --frames 1 --gl swiftshader      # blank WEBGL canvas in headless
```

Sketch requirements for capture: `noLoop()` and `window._p5Ready = true` in setup; time from the frame index; a frame repaints everything and sets every style it uses; no `millis()`, no live audio, no mouse. Both templates switch to this mode with `?capture=1`.

Reproducibility check: capture the same frame twice and compare `shasum -a 256 frames*/frame-0000.png`.

## MP4 and ffmpeg recipes

`scripts/render.sh` = capture + encode (pads odd sizes to even for yuv420p, cleans its temp folder, optional `--gif`, `--keep-frames DIR`, `--frames-only`):

```bash
bash scripts/render.sh piece.html out.mp4 --duration 30 --fps 30 --query "capture=1&seed=7"
bash scripts/render.sh piece.html out.mp4 --width 3840 --height 2160 --quality 16
```

Manual encoding:

```bash
ffmpeg -framerate 30 -i frame-%04d.png -c:v libx264 -pix_fmt yuv420p out.mp4                   # basic
ffmpeg -framerate 30 -i frame-%04d.png -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p out.mp4  # high quality
ffmpeg -framerate 30 -i frame-%04d.png -i audio.mp3 -c:v libx264 -c:a aac -shortest out.mp4      # with audio
ffmpeg -stream_loop 2 -i out.mp4 -c copy out-x3.mp4                                              # repeat a loop 3 times
ffmpeg -i out.mp4 -vf "select=eq(n\,100)" -vframes 1 check.png                                   # pull frame 100 to compare
```

## GIF

`saveGif('name', seconds)` (options `{ delay, units: 'seconds' | 'frames' }`) is fine for short loops. GIF is 256 colors: gradients band. Keep GIFs small (640x360 or less, 10-15 fps). Better quality from frames:

```bash
ffmpeg -i frame-%04d.png -vf "fps=15,palettegen=max_colors=256" palette.png
ffmpeg -i frame-%04d.png -i palette.png -lavfi "fps=15 [x]; [x][1:v] paletteuse=dither=bayer:bayer_scale=3" out.gif
```

## Video gotchas

- H.264 yuv420p rounds dark values: content below about RGB(8, 8, 8) turns black. Keep visible detail at RGB 10 or above; compare a decoded frame with its PNG.
- yuv420p needs even width and height (render.sh pads).
- A static image in a video reads as a freeze: add progressive reveal, slow parameter drift, camera drift or an ambient overlay (motion-and-interaction.md).
- Hard cuts between different scenes are jarring: fade envelopes on every scene.

## Multi-scene video: one clip per scene

```
project/
  scenes/00-intro.html  01-field.html  02-outro.html     # each self-contained, capture-ready
  clips/00-intro.mp4 ...  concat.txt
```

```bash
bash scripts/render.sh scenes/01-field.html clips/01-field.mp4 --duration 5 --fps 30 --query capture=1
printf "file '00-intro.mp4'\nfile '01-field.mp4'\nfile '02-outro.mp4'\n" > clips/concat.txt
ffmpeg -f concat -safe 0 -i clips/concat.txt -c copy final.mp4     # same codec, size and fps in every clip
```

Re-render one scene without touching the rest; reorder by editing `concat.txt`. Each scene uses frame-based timing and its own fades.

## In-browser capture: saveFrames and CCapture

`saveFrames('frame', 'png', seconds, fps)` downloads individual files (browsers may block bulk downloads, memory grows). A manual alternative saves `frame-NNNN.png` per frame while a `recording` flag is on.

CCapture.js (`https://cdn.jsdelivr.net/npm/ccapture.js-npmfixed/build/CCapture.all.min.js`) hooks `Date.now`, `setTimeout`, `requestAnimationFrame` and `performance.now` so slow frames still record at a constant step:

```javascript
const capturer = new CCapture({ format: 'webm', framerate: 30, quality: 99 });   // also 'gif', 'png', 'jpg'; timeLimit, motionBlurFrames
// start: capturer.start(); per frame after drawing: capturer.capture(document.querySelector('canvas')); stop: capturer.stop(); capturer.save();
```

WebM output is browser-dependent; audio does not stay in sync (audio runs in real time). The headless pipeline above is the more reliable route.

## SVG

```html
<script src="https://unpkg.com/p5.js-svg@1.6.0"></script>   <!-- p5 1.x only -->
```

```javascript
function setup() { createCanvas(1920, 1080, SVG); noLoop(); }
function draw() { stroke(0); noFill(); /* vector operations only */ save('out.svg'); }
```

No `loadPixels`, `filter`, `blendMode`, WEBGL or pixel effects. Call `clear()` each frame in animated SVG sketches, otherwise the SVG DOM keeps growing. Ideal for line art, geometric patterns and pen plotters. Hybrid: raster background as PNG, crisp vector layer as SVG on top.

## Ultra-high resolution: tiling

For sizes beyond a single canvas (for example 10000x10000 for print):

```javascript
function renderTiled(totalW, totalH, tile) {
  for (let ty = 0; ty < ceil(totalH / tile); ty++) for (let tx = 0; tx < ceil(totalW / tile); tx++) {
    const g = createGraphics(tile, tile);
    g.push(); g.translate(-tx * tile, -ty * tile); renderScene(g, totalW, totalH); g.pop();
    g.save(`tile-${tx}-${ty}.png`); g.remove();
  }
}
```

The scene must be a pure function of coordinates and seed (reseed before each tile). Stitch the tiles in Python with Pillow (`Image.new` + `paste` at `(tx * tile, ty * tile)`) or any montage tool.

## Hash-seeded platforms

Platforms that mint generative pieces inject a per-token hash string and expect every random decision to come from it. Derive one deterministic stream from the hash and seed p5 from it:

```javascript
function mulberry32(a) {                       // small public-domain PRNG
  return function () { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
}
const HASH = new URLSearchParams(location.search).get('hash') || '0x3f9a5c...';   // or the platform's global
const rng = mulberry32(parseInt(HASH.slice(2, 10), 16));
function setup() { const s = Math.floor(rng() * 2 ** 31); randomSeed(s); noiseSeed(s); }
// use random()/noise() afterwards (seeded), or rng() directly; declare the piece's features from the same values
```

Follow the platform's own documentation for the variable names it injects and how features or parameters are declared.
