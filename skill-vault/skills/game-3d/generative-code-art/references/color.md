# Color for code art

Every piece gets a designed palette of 3-7 colors defined once (a PALETTE object or hex list) and varied procedurally. Never raw primaries like `fill(255, 0, 0)`, never a flat `background(0)` or `background(255)`.

## Contents

- [Color modes](#color-modes)
- [Interpolation and gradients](#interpolation-and-gradients)
- [Procedural harmonies](#procedural-harmonies)
- [Starter palettes](#starter-palettes)
- [Blend modes](#blend-modes)
- [Background treatments](#background-treatments)
- [Checks](#checks)

## Color modes

HSB is the easiest space for generative work:

```javascript
colorMode(HSB, 360, 100, 100, 100);
fill(200, 80, 90);            // hue, saturation, brightness
fill(200, 80, 90, 50);        // 50% alpha
fill((base + 180) % 360, 70, 80);   // complementary
fill(h, s * 0.3, b);          // desaturate; fill(h, s, b * 0.5) darkens
fill(0, 0, 100);              // white. fill(255) in HSB is a vivid purple, not white.
```

HSL (`colorMode(HSL, 360, 100, 100, 100)`) is handier for tints (L > 50) and shades (L < 50). RGB is the default; use it for channel work on `pixels[]`.

p5.js 2.x adds `OKLCH` (L 0-1, C 0-0.4, H 0-360) and `OKLAB`: perceptually uniform, better gradients; and `HWB`.

Color objects: `color('#e8d5b7')`, `color('#e8d5b7cc')` (alpha), getters `hue() saturation() brightness() red() green() blue() alpha()`, setters `c.setAlpha(a)` (in the current mode's alpha range), `c.setRed()`.

## Interpolation and gradients

```javascript
lerpColor(c1, c2, 0.5);                       // two stops, in the current color mode
paletteLerp([color('#2E0854'), color('#850E35'), color('#EE6C4D'), color('#F5E663')], t);  // p5 1.11+

function multiLerp(colors, t) {               // any number of stops
  t = constrain(t, 0, 1);
  const seg = t * (colors.length - 1), i = min(floor(seg), colors.length - 2);
  return lerpColor(colors[i], colors[i + 1], seg - i);
}
```

Fast gradients use the canvas API directly (outside p5's fill state, so frames stay consistent):

```javascript
const g = drawingContext.createLinearGradient(0, 0, 0, height);   // or createRadialGradient(cx, cy, 0, cx, cy, r)
g.addColorStop(0, '#16202b'); g.addColorStop(1, '#0b0d12');
drawingContext.save(); drawingContext.fillStyle = g; drawingContext.fillRect(0, 0, width, height); drawingContext.restore();
```

Noise gradient: per pixel `multiLerp(colors, noise(x * s, y * s, t))` written into `pixels[]` (expensive; see the per-pixel budget in performance.md).

## Procedural harmonies

| Harmony | Hues |
|---|---|
| complementary | h, h + 180 |
| analogous | h - 30, h, h + 30 |
| triadic | h, h + 120, h + 240 |
| split complementary | h, h + 150, h + 210 |
| tetradic | h, h + 60, h + 180, h + 240 |
| monochromatic | fixed h; S from 20 to 90, B from 95 to 40 |

A reliable structure: one dominant hue for most of the area, one secondary, one small accent (the only saturated color), plus a dark and a light neutral derived from the dominant hue (low saturation), not pure black or white.

## Starter palettes

Starting points only: shift them toward the manifesto's mood rather than using them verbatim.

```javascript
// warm
const SUNSET = ['#2E0854', '#850E35', '#EE6C4D', '#F5E663'];
const EMBER  = ['#1a0000', '#4a0000', '#8b2500', '#cd5c00', '#ffd700'];
const COPPER = ['#1c1108', '#3d2b1f', '#7b4b2a', '#b87333', '#daa06d'];
// cool
const OCEAN    = ['#0a0e27', '#1a1b4b', '#2a4a7f', '#3d7cb8', '#87ceeb'];
const ARCTIC   = ['#0d1b2a', '#1b263b', '#415a77', '#778da9', '#e0e1dd'];
const DEEP_SEA = ['#000814', '#001d3d', '#003566', '#006d77', '#83c5be'];
// neutral
const GRAPHITE = ['#1a1a1a', '#333333', '#555555', '#888888', '#cccccc'];
const CREAM    = ['#f4f0e8', '#e8dcc8', '#c9b99a', '#a89070', '#7a6450'];
// vivid
const VAPOR = ['#ff71ce', '#01cdfe', '#05ffa1', '#b967ff', '#fffb96'];
const CYBER = ['#0f0f0f', '#00ff41', '#ff0090', '#00d4ff', '#ffd000'];
// earth
const TERRA = ['#2c1810', '#5c3a2a', '#8b6b4a', '#c4a672', '#e8d5b7'];
const MOSS  = ['#1a1f16', '#3d4a2e', '#6b7c4f', '#9aab7a', '#c8d4a9'];
```

## Blend modes

`blendMode(BLEND | ADD | MULTIPLY | SCREEN | OVERLAY | DIFFERENCE | EXCLUSION | REPLACE | REMOVE | LIGHTEST | DARKEST | BURN | DODGE | SOFT_LIGHT | HARD_LIGHT)`. Reset with `blendMode(BLEND)` after every special pass; everything drawn later inherits the mode.

| Effect | Mode | Use |
|---|---|---|
| additive glow | ADD | light beams, fire, particles |
| shadow, texture | MULTIPLY | vignette, paper texture |
| soft light | SCREEN | fog, mist, backlight |
| contrast | OVERLAY | dramatic compositing |
| color negative | DIFFERENCE | glitch, psychedelic |
| layering | BLEND | standard alpha compositing |

The SVG renderer does not implement blend modes.

## Background treatments

Textured base (per-pixel noise around a base color):

```javascript
function texturedBackground(base, scale, amount) {
  loadPixels();
  const r = red(base), g = green(base), b = blue(base);
  for (let i = 0; i < pixels.length; i += 4) {
    const x = (i / 4) % width, y = floor(i / 4 / width);
    const n = (noise(x * scale, y * scale) - 0.5) * amount;
    pixels[i] = constrain(r + n, 0, 255); pixels[i + 1] = constrain(g + n, 0, 255); pixels[i + 2] = constrain(b + n, 0, 255); pixels[i + 3] = 255;
  }
  updatePixels();
}
```

Vignette: per pixel factor `1 - smoothstep(constrain((d - radius) / (1 - radius), 0, 1)) * strength` with `d` the normalized distance from center (radius 0.7, strength 0.5).

Film grain: add `random(-amount, amount)` (amount about 30) to each channel; seeded `random()` keeps it reproducible, so reseed per frame (`randomSeed(seed * 7919 + frame)`) if the grain must be identical when a frame is re-rendered.

Gradient plus grain plus a faint large-scale noise field is a dependable default; textured paper tones read better than pure white.

## Checks

- Does the palette match the manifesto's temperature and mood?
- Is the accent used sparingly (under about 10% of the area)?
- View on a dark and a light screen; check the thumbnail-size read.
- For video, keep visible content above about RGB(10, 10, 10): H.264 crushes darker values (export.md).
