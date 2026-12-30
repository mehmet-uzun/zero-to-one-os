# Performance and troubleshooting (p5.js)

## Contents

- [Targets](#targets)
- [First three steps](#first-three-steps)
- [Diagnosis](#diagnosis)
- [Fixes](#fixes)
- [Per-pixel budgets](#per-pixel-budgets)
- [Common mistakes](#common-mistakes)
- [Browser differences](#browser-differences)
- [Memory leaks](#memory-leaks)
- [Debugging](#debugging)

## Targets

| Metric | Target |
|---|---|
| interactive sketch | 60 fps (30 acceptable) |
| ambient animation | 30 fps (20 acceptable) |
| export render | any speed: headless capture is offline |
| mobile | 30 fps, canvas 720p or smaller |
| particles drawn as shapes | 5,000-10,000 at 60 fps |
| particles written to the pixel buffer | 50,000-100,000 at 60 fps |
| canvas | up to 3840x2160 for export, 1920x1080 interactive |
| HTML file | under 100 KB without CDN libraries; first frame under 2 s |

## First three steps

1. `p5.disableFriendlyErrors = true;` after the p5 script loads (the friendly error system can cost up to 10x; the minified build already strips most of it).
2. `pixelDensity(1)` before `createCanvas()`: HiDPI screens otherwise render 4-9x the pixels.
3. In hot loops use `Math.sin`, `Math.sqrt`, `Math.min`, plain arithmetic instead of the p5 wrappers; compare squared distances (`dx*dx + dy*dy`, `magSq()`) instead of `dist()`/`mag()`. Keep `random()` for anything visual: `Math.random()` breaks reproducibility.

## Diagnosis

Record in the browser's performance panel while the sketch runs. Usual causes, in order:

1. friendly error system on;
2. pixel density above 1;
3. thousands of individual `ellipse()`/`rect()` calls per frame;
4. `loadPixels()`/`updatePixels()` on a large canvas;
5. all-pairs neighbor checks (O(n^2));
6. objects created every frame;
7. `createShader()` in `draw()`;
8. `console.log()` in `draw()`;
9. DOM reads or writes in `draw()` (layout thrashing).

## Fixes

Fewer draw calls:

```javascript
beginShape(POINTS); for (const p of particles) vertex(p.x, p.y); endShape();     // one call instead of n
loadPixels();                                                                       // fastest for huge counts
for (const p of particles) { const i = 4 * ((p.y | 0) * width + (p.x | 0)); pixels[i] = p.r; pixels[i + 1] = p.g; pixels[i + 2] = p.b; pixels[i + 3] = 255; }
updatePixels();
```

Spatial hash for neighbor queries:

```javascript
class SpatialHash {
  constructor(cell) { this.cell = cell; this.cells = new Map(); }
  clear() { this.cells.clear(); }
  key(x, y) { return `${Math.floor(x / this.cell)},${Math.floor(y / this.cell)}`; }
  insert(o) { const k = this.key(o.pos.x, o.pos.y); (this.cells.get(k) || this.cells.set(k, []).get(k)).push(o); }
  query(x, y, r) {
    const out = [], r2 = r * r;
    for (let cx = Math.floor((x - r) / this.cell); cx <= Math.floor((x + r) / this.cell); cx++)
      for (let cy = Math.floor((y - r) / this.cell); cy <= Math.floor((y + r) / this.cell); cy++)
        for (const o of this.cells.get(`${cx},${cy}`) || []) { const dx = o.pos.x - x, dy = o.pos.y - y; if (dx * dx + dy * dy <= r2) out.push(o); }
    return out;
  }
}
```

Object pool: preallocate particles, move dead ones back to the pool instead of allocating.
Throttle: update heavy fields every N frames (`if (frameCount % 5 === 0) field.update(...)`), bloom every second frame.

## Per-pixel budgets

| Canvas | Pixels | 1 noise call | 4-octave fBM | 3-layer domain warp |
|---|---|---|---|---|
| 540x540 | 291K | about 5 ms | about 20 ms | about 80 ms |
| 1080x1080 | 1.17M | about 20 ms | about 80 ms | 300 ms+ |
| 1920x1080 | 2.07M | about 35 ms | about 140 ms | 500 ms+ |
| 3840x2160 | 8.3M | about 140 ms | about 560 ms | may crash the tab |

Headless browsers are 2-5x slower for pixel work. Real time at 1080p: one noise call per pixel is fine at 30 fps, fBM is borderline, domain warp only for `noLoop()` stills or offline export. Cheaper: compute every `step` pixels and fill `step x step` blocks (step 2 = 4x faster, step 3 = 9x; visible on stills, hidden by motion in video).

## Common mistakes

| Mistake | Fix |
|---|---|
| `blendMode(ADD)` never reset | `blendMode(BLEND)` after every special pass |
| `loadFont`/`loadImage` in `draw()` | load in `preload()` (1.x) or `await` in `async setup()` (2.x) |
| transforms accumulate | wrap every transform in `push()`/`pop()` |
| blurry 1 px lines | draw on half-pixel coordinates (`x + 0.5`) |
| pixel index wrong on HiDPI | `pixelDensity(1)`, or include density in the index |
| `fill(255)` is purple | in HSB white is `fill(0, 0, 100)` |
| WEBGL shape off-center | WEBGL origin is the center; `translate(-width / 2, -height / 2)` |
| new buffer per frame | create `createGraphics()` once; `remove()` buffers you discard |
| `noise()` treated as -1..1 | it returns 0..1: `noise(x) * 2 - 1` |
| `saveCanvas()` in `draw()` | save on a key, or once followed by `noLoop()` |
| frames differ on re-render | repaint every pixel each frame and set every style used; frame 1 starts from defaults |
| a partial background (gradient lines that stop short of the edge) | start the frame with `background()` or a full-size `fillRect` |
| local font/image fails to load | serve the folder (`bash scripts/serve.sh`), file:// blocks it |

## Browser differences

- Safari: shaders need `precision mediump float;`; audio needs a user gesture; some blend modes differ.
- Firefox: `textToPoints()` point counts and WebGL extensions can differ; color profiles can shift colors.
- Mobile: return `false` from touch handlers to stop scrolling; device pixel ratio 2-3, so `pixelDensity(1)`; smaller canvas.

## Memory leaks

Symptoms: frame rate falls over minutes, tab memory grows. Causes: arrays that only grow (cap them), p5 objects or vectors allocated per frame (reuse), graphics buffers never removed (`g.remove()`), event listeners added repeatedly (use p5's `windowResized()` and friends). Test long-running pieces for 10 minutes.

## Debugging

- Log once (`frameCount === 1`) or periodically (`frameCount % 60 === 0`), never every frame.
- Debug overlay on `d`: fps, frame, seed, particle count (both templates have one).
- Isolate slow layers by commenting out render passes one at a time.
