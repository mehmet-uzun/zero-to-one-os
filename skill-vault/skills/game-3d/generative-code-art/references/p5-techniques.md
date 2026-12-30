# p5.js technique catalog

A starting vocabulary for path A. Combine and modify; never ship a technique in its textbook form. All snippets use p5.js 1.x global mode and seeded `random()` / `noise()` so results are reproducible.

## Contents

- [Sketch skeleton](#sketch-skeleton)
- [Noise](#noise)
- [Flow fields](#flow-fields)
- [Particles, attractors, flocking](#particles-attractors-flocking)
- [Generative structures](#generative-structures)
- [Shapes and geometry](#shapes-and-geometry)
- [Texture](#texture)
- [Feedback, trails, bloom](#feedback-trails-bloom)
- [Pixels](#pixels)
- [Composition patterns](#composition-patterns)
- [Addon libraries](#addon-libraries)

## Sketch skeleton

```javascript
p5.disableFriendlyErrors = true;          // after the p5 script tag, before setup runs
const CONFIG = { seed: 42 };              // parameters
const PALETTE = { bg: '#0a0a0f', primary: '#e8d5b7' };
let particles = [];                        // mutable state

function preload() { /* fonts, images, data */ }
function setup() {
  pixelDensity(1);
  createCanvas(1920, 1080);                // or (w, h, WEBGL)
  randomSeed(CONFIG.seed); noiseSeed(CONFIG.seed);
  colorMode(HSB, 360, 100, 100, 100);
}
function draw() { /* render frame */ }
class Particle { update() {} display() {} }
function keyPressed() { /* s, g, space, r, d */ }
```

Order inside the file: CONFIG, PALETTE, state, preload, setup, draw, helpers, classes, event handlers. Instance mode (`new p5((p) => { p.setup = ...; p.draw = ...; }, 'container')`) is required when several sketches share a page or the sketch lives inside a framework; expose the instance as `window._p5Instance` for headless export.

## Noise

`noise()` returns 0..1, biased toward 0.5. The coordinate scale sets feature size:

| Scale | Character |
|---|---|
| 0.001 | very smooth, large features |
| 0.005 | smooth, medium features |
| 0.01 | standard generative scale |
| 0.05 | detailed, small features |
| 0.1 | near random, grainy |

`noiseDetail(octaves, falloff)` changes p5's built-in octaves (default 4, 0.5). For a -1..1 range use `noise(x) * 2 - 1`. Animate a 2D field with the third dimension: `noise(x * s, y * s, t)`.

Fractal Brownian motion (raw noise looks like blobs; layer octaves):

```javascript
function fbm(x, y, octaves = 6, lacunarity = 2.0, gain = 0.5) {
  let value = 0, amplitude = 1, frequency = 1, max = 0;
  for (let i = 0; i < octaves; i++) {
    value += noise(x * frequency, y * frequency) * amplitude;
    max += amplitude; amplitude *= gain; frequency *= lacunarity;
  }
  return value / max;
}
```

Domain warping (feed noise back into its own coordinates for flowing organic distortion):

```javascript
function domainWarp(x, y, strength, time) {
  const qx = fbm(x, y), qy = fbm(x + 5.2, y + 1.3);
  const rx = fbm(x + strength * qx + 1.7, y + strength * qy + 9.2, 4);
  const ry = fbm(x + strength * qx + 8.3, y + strength * qy + 2.8, 4);
  return fbm(x + strength * rx + time, y + strength * ry + time);
}
```

Curl noise (divergence-free: particles swirl, never bunch up or thin out):

```javascript
function curlNoise(x, y, scale, time) {
  const e = 0.001;
  const dx = (noise(x * scale + e, y * scale, time) - noise(x * scale - e, y * scale, time)) / (2 * e);
  const dy = (noise(x * scale, y * scale + e, time) - noise(x * scale, y * scale - e, time)) / (2 * e);
  return createVector(dy, -dx);
}
```

Looping noise for seamless animation: walk a circle through noise space, `noise(x * s + cos(TWO_PI * t) * r, y * s + sin(TWO_PI * t) * r)` with `t` in 0..1 (see `templates/sketch.html`).

## Flow fields

The foundational technique: a grid of angles steers particles.

```javascript
class FlowField {
  constructor(res, scale) {
    this.res = res; this.scale = scale;
    this.cols = ceil(width / res); this.rows = ceil(height / res);
    this.field = new Array(this.cols * this.rows);
  }
  update(time) {
    for (let i = 0; i < this.cols; i++)
      for (let j = 0; j < this.rows; j++)
        this.field[i + j * this.cols] = p5.Vector.fromAngle(noise(i * this.scale, j * this.scale, time) * TWO_PI * 2);
  }
  lookup(x, y) {
    const c = constrain(floor(x / this.res), 0, this.cols - 1), r = constrain(floor(y / this.res), 0, this.rows - 1);
    return this.field[c + r * this.cols].copy();
  }
}

class FlowParticle {
  constructor(x, y) { this.pos = createVector(x, y); this.vel = createVector(); this.acc = createVector(); this.prev = this.pos.copy(); this.maxSpeed = 2; }
  follow(f) { this.acc.add(f.lookup(this.pos.x, this.pos.y).mult(0.5)); }
  update() { this.prev = this.pos.copy(); this.vel.add(this.acc).limit(this.maxSpeed); this.pos.add(this.vel); this.acc.mult(0); }
  edges() {   // wrap, and reset prev so no line is drawn across the canvas
    if (this.pos.x > width) this.pos.x = 0; if (this.pos.x < 0) this.pos.x = width;
    if (this.pos.y > height) this.pos.y = 0; if (this.pos.y < 0) this.pos.y = height;
    this.prev = this.pos.copy();
  }
  display(g) { g.stroke(255, 100); g.strokeWeight(0.5); g.line(this.prev.x, this.prev.y, this.pos.x, this.pos.y); }
}
```

Variations: angle from fbm or domain warp; several fields blended by distance; particles that die at equilibrium; color from velocity or heading; a field computed only every N frames for performance.

## Particles, attractors, flocking

```javascript
class Particle {
  constructor(x, y) { this.pos = createVector(x, y); this.vel = p5.Vector.random2D().mult(random(1, 3));
    this.acc = createVector(); this.life = 255; this.decay = random(1, 5); this.size = random(3, 8); }
  applyForce(f) { this.acc.add(f); }
  update() { this.vel.add(this.acc); this.pos.add(this.vel); this.acc.mult(0); this.life -= this.decay; }
  isDead() { return this.life <= 0; }
}

class Attractor {   // inverse-square pull, clamped to avoid singularities
  constructor(x, y, strength) { this.pos = createVector(x, y); this.strength = strength; }
  attract(p) { const f = p5.Vector.sub(this.pos, p.pos); const d = constrain(f.mag(), 5, 200);
    p.applyForce(f.normalize().mult(this.strength / (d * d))); }
}
```

Boids: for each neighbor within `perceptionRadius` (50) accumulate alignment (velocities), cohesion (positions) and separation (`(pos - other) / d^2`); average, `setMag(maxSpeed)`, subtract velocity, `limit(maxForce)`. Typical weights: alignment 1.0, cohesion 1.0, separation 1.5; `maxSpeed` 4, `maxForce` 0.2. Use a spatial hash for more than about 500 agents (see performance.md).

Mouse repulsion: within 150 px, push away with `map(d, 0, 150, 5, 0)`.

## Generative structures

L-system (grammar growth):

```javascript
class LSystem {
  constructor(axiom, rules) { this.sentence = axiom; this.rules = rules; }
  generate(n) { for (let i = 0; i < n; i++) this.sentence = [...this.sentence].map(c => this.rules[c] || c).join(''); }
  draw(len, angle) {
    for (const c of this.sentence) {
      if (c === 'F') { line(0, 0, 0, -len); translate(0, -len); }
      else if (c === '+') rotate(angle); else if (c === '-') rotate(-angle);
      else if (c === '[') push(); else if (c === ']') pop();
    }
  }
}
// plant: new LSystem('X', { X: 'F+[[X]-X]-F[-FX]+X', F: 'FF' }), generate(5), translate(width/2, height), draw(4, radians(25))
```

Circle packing: each step try up to 100 random positions not inside an existing circle (+2 px gap), add a circle of r = 1; grow every growing circle by 0.5 until it touches an edge or another circle (`d < r1 + r2 + 2`).

Poisson disk sampling (even, natural spacing; use `random()` so it stays seeded):

```javascript
function poissonDisk(r, k = 30) {
  const cell = r / Math.SQRT2, cols = Math.ceil(width / cell), rows = Math.ceil(height / cell);
  const grid = new Array(cols * rows).fill(-1), pts = [], active = [];
  const gi = (x, y) => Math.floor(x / cell) + Math.floor(y / cell) * cols;
  const p0 = createVector(random(width), random(height)); pts.push(p0); active.push(p0); grid[gi(p0.x, p0.y)] = 0;
  while (active.length) {
    const idx = floor(random(active.length)), pos = active[idx]; let found = false;
    for (let n = 0; n < k && !found; n++) {
      const a = random(TWO_PI), m = r + random(r);
      const s = createVector(pos.x + Math.cos(a) * m, pos.y + Math.sin(a) * m);
      if (s.x < 0 || s.x >= width || s.y < 0 || s.y >= height) continue;
      const c = Math.floor(s.x / cell), rr = Math.floor(s.y / cell); let ok = true;
      for (let dy = -2; dy <= 2 && ok; dy++) for (let dx = -2; dx <= 2 && ok; dx++) {
        const nc = c + dx, nr = rr + dy;
        if (nc >= 0 && nc < cols && nr >= 0 && nr < rows) { const g = grid[nc + nr * cols]; if (g !== -1 && pts[g].dist(s) < r) ok = false; }
      }
      if (ok) { pts.push(s); active.push(s); grid[gi(s.x, s.y)] = pts.length - 1; found = true; }
    }
    if (!found) active.splice(idx, 1);
  }
  return pts;
}
```

Voronoi (brute force, small point counts): per pixel find the nearest point by squared distance and write its color into `pixels[]`.

Fractal tree: recurse with `len * (0.67 + noise(x * 0.01, y * 0.01) * 0.15)`, branch angle about PI/6, `strokeWeight(map(depth, 0, 10, 0.5, 4))`, stop at depth 0 or len < 2.

Strange attractors (plot 10^5-10^6 iterations with `beginShape(POINTS)`):

```javascript
// Clifford: x' = sin(a*y) + c*cos(a*x), y' = sin(b*x) + d*cos(b*y)   map from [-3, 3]
// De Jong:  x' = sin(a*y) - cos(b*x),   y' = sin(c*x) - cos(d*y)     map from [-2.5, 2.5]
```

Reaction-diffusion (Gray-Scott) on Float32Arrays A and B: `A' = A + dA*lap(A) - A*B*B + feed*(1-A)`, `B' = B + dB*lap(B) + A*B*B - (kill+feed)*B`, with dA 1.0, dB 0.5, feed 0.055, kill 0.062, 4-neighbor Laplacian, swap buffers each step, seed B = 1 in small discs. Run many steps per frame; render B as brightness.

## Shapes and geometry

- Primitives: `point, line, rect(x, y, w, h, r), square, ellipse, circle (diameter), triangle, quad, arc(x, y, w, h, a0, a1, OPEN|CHORD|PIE)`; `rectMode(CENTER|CORNERS)`, `ellipseMode`.
- Stroke: `strokeCap(ROUND|SQUARE|PROJECT)`, `strokeJoin(ROUND|MITER|BEVEL)`.
- Vertex shapes: `beginShape(); vertex(); endShape(CLOSE)`; modes `POINTS, LINES, TRIANGLES, TRIANGLE_FAN, TRIANGLE_STRIP, QUADS, QUAD_STRIP`; holes with `beginContour()/endContour()` (reverse winding).
- Curves: `bezier`, `bezierVertex`, `quadraticVertex`, `bezierPoint/bezierTangent` for positions along a curve; Catmull-Rom with `curveVertex` (1.x: repeat first and last point; 2.x: `splineVertex`, no repeats); `curveTightness(0)`.
- p5.Vector: `add, sub, mult, div, normalize, limit, setMag, mag, magSq, heading, dist, dot, cross, angleBetween, copy`; static `p5.Vector.fromAngle, random2D, lerp`.
- Clipping: `beginClip(); circle(...); endClip();` or `clip(() => ...)`; `erase(); ... noErase();` cuts transparency.

Blob (noise-deformed closed shape):

```javascript
function blob(cx, cy, r0, ns, off, detail = 64) {
  beginShape();
  for (let i = 0; i < detail; i++) {
    const a = TWO_PI * i / detail;
    const r = r0 + noise(cos(a) * ns + off, sin(a) * ns + off) * r0 * 0.4;
    vertex(cx + cos(a) * r, cy + sin(a) * r);
  }
  endShape(CLOSE);
}
```

2D signed distance fields (negative inside): circle `dist(p, c) - r`; box `length(max(d, 0)) + min(max(dx, dy), 0)` with `d = abs(p - c) - halfSize`; smooth union `h = constrain(0.5 + 0.5 * (d2 - d1) / k, 0, 1); lerp(d2, d1, h) - k * h * (1 - h)`; glow `exp(-abs(d) * 0.02)`.

## Texture

- Stippling: sample a source buffer; darker areas get more and larger dots (`map(brightness, 0, 255, maxSize, minSize)`, acceptance probability `map(brightness, 0, 255, 0.8, 0.1)`).
- Halftone: grid with spacing s, dot diameter `map(brightness, 0, 255, maxDot, 0)`.
- Cross-hatching: number of rotated line layers `floor(map(value, 0, 1, 4, 0))` at angles PI/4, -PI/4, 0, PI/2, spacing growing per layer.
- Pixel noise texture, textured background, vignette, film grain: see color.md.

## Feedback, trails, bloom

Trails: draw into a persistent `createGraphics()` buffer and fade it with a translucent rect each frame. The fade alpha sets both trail length and brightness:

| Fade alpha (0-255) | Trails |
|---|---|
| 5 | very long, very dim (50% after about 35 frames) |
| 10 | long, dim |
| 20 | medium |
| 40 | short, bright |
| 80 | very short, crisp |

Trap: low fade plus low stroke alpha is invisible. With fade 5, use stroke alpha 80-150 or additive blending.

Frame feedback (echo): copy the buffer, draw it back slightly scaled (1.005) and rotated (0.002) with `tint(255, 245)`, then draw new content on top.

Bloom: render the scene to a buffer; draw it into a second buffer at 1/4 size; `filter(BLUR, 6)`; composite the scene, then `blendMode(ADD); tint(255, 80)` the upscaled blur; `noTint(); blendMode(BLEND)`. Tune downsample (1/2 tight, 1/8 soft), blur 4-8, tint 40-120; update every second frame to save time.

## Pixels

```javascript
loadPixels();                              // pixelDensity(1) keeps indices simple
for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
  const i = 4 * (y * width + x);
  pixels[i] = 255 - pixels[i];             // r, g, b, a at i..i+3
}
updatePixels();
```

Filters: `filter(BLUR, r) | THRESHOLD, t | INVERT | POSTERIZE, n | GRAY | ERODE | DILATE | OPAQUE`.

Pixel sorting: per row, find spans whose brightness exceeds a threshold and sort the pixels inside each span by brightness (or hue); vertical variant swaps axes.

## Composition patterns

```javascript
// margin-aware mapping of normalized coordinates
const MARGIN = 80; const mapX = t => MARGIN + t * (width - 2 * MARGIN); const mapY = t => MARGIN + t * (height - 2 * MARGIN);
// radial: angle = TWO_PI * i / n; x = cx + cos(angle) * r
// golden spiral (phyllotaxis): angle = i * TWO_PI / (phi * phi), r = sqrt(i) * 10, phi = (1 + sqrt(5)) / 2
// rotate around a point: push(); translate(cx, cy); rotate(a); translate(-cx, -cy); ... pop();
```

Grid cells (`cellW = width / cols`, center at `cellW * (i + 0.5)`), rule of thirds, organic scatter (Poisson), tiling. Always keep a visual hierarchy: a dominant mass, secondary structure, ambient detail.

## Addon libraries

| Library | Use | Notes |
|---|---|---|
| p5.sound (cdnjs addon for 1.11.3) | FFT, amplitude, mic, playback | needs a user gesture (`userStartAudio()`) |
| p5.js-svg 1.6.0 | vector output | p5 1.x only, see export.md |
| p5.brush | watercolor, charcoal, pen, marker brushes; vector fields | requires p5 2.x and WEBGL; call `brush.scaleBrushes(3)` and `translate(-width/2, -height/2)` |
| p5.grain 0.7.0 | film grain, texture overlays | `applyMonochromaticGrain(42)` after drawing |
| CCapture.js | constant-timestep capture to WebM/GIF/PNG | see export.md |
