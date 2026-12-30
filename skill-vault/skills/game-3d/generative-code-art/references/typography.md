# Typography in code art

Text in these pieces is a visual element: sparse, deliberate, never paragraphs. Most of the time thin and small; loud contexts (a club night, a protest piece) can take one large, heavy gesture.

## Contents

- [Bundled fonts](#bundled-fonts)
- [Poster type rules (path B)](#poster-type-rules-path-b)
- [p5 text basics (path A)](#p5-text-basics-path-a)
- [Text as particles](#text-as-particles)
- [Kinetic type](#kinetic-type)
- [Text as mask](#text-as-mask)

## Bundled fonts

`fonts/` holds 15 static TTF files under the SIL Open Font License 1.1 (each family's license text sits next to it as `<Family>-OFL.txt`; keep it with any copy of the font). Load by stem: `poster_kit.load_font("Jura-Light", 48)` in Python, `loadFont('fonts/Jura-Light.ttf')` in p5 (serve the folder; file:// blocks it).

| Stem | Character | Good for |
|---|---|---|
| CrimsonPro-Regular, CrimsonPro-Italic | text serif, classical | captions, quiet titles, italic figure labels |
| YoungSerif-Regular | soft heavy serif | warm display word |
| Gloock-Regular | high-contrast display serif | single dramatic word |
| InstrumentSans-Regular, InstrumentSans-Bold | neutral grotesque | labels, data-like annotations |
| BricolageGrotesque-Regular | quirky grotesque | contemporary, playful labels |
| Outfit-Regular | geometric sans | clean, modern labels |
| Jura-Light | thin technical sans | clinical labels, tracked uppercase |
| BigShoulders-Bold | condensed display | tall poster headlines |
| Boldonse-Regular | ultra-heavy wide display | one loud word |
| Tektur-Regular | squared techno display | sci-fi, instrument panels |
| DMMono-Regular | monospace | coordinates, seeds, indices, reference markers |
| Silkscreen-Regular, PixelifySans-Medium | pixel fonts | pixel-art posters and captions |

More families: any OFL font file can be added to `fonts/` together with its license file. Do not download fonts in a session without the user's go-ahead.

## Poster type rules (path B)

- At most 2-3 fonts, each with a role (for example: one serif for a title, one mono for markers, one thin sans for labels).
- Minimal words: a title of 1-6 words, a few labels, reference markers (plate numbers, indices, coordinates, a seed). Never explanatory paragraphs.
- Tracking: thin uppercase labels gain from +4 to +12 px tracking at 30-60 px sizes (`Poster.text(..., tracking=6)`).
- Integrate type into the composition (aligned to the grid, anchored to a corner or a structural line), not typeset on top as an afterthought.
- Everything inside the margin, nothing overlapping, clear separation (`check(gap=...)` enforces this for elements drawn through poster_kit).
- Italic overhang and descenders extend beyond the anchor point; trust the measured box from `check()`, not the anchor coordinates.
- Sizes at 300 dpi: 8 pt = 33 px, 10 pt = 42 px, 14 pt = 58 px, 24 pt = 100 px, 48 pt = 200 px.

## p5 text basics (path A)

```javascript
textFont('monospace');                    // system font, or a font from loadFont()
textSize(32); textAlign(CENTER, CENTER);  // horizontal LEFT|CENTER|RIGHT, vertical TOP|CENTER|BOTTOM|BASELINE
textLeading(40); textStyle(BOLD); textWrap(WORD);
text('Hello', width / 2, height / 2);
text(longText, x, y, maxWidth, maxHeight);       // wraps, then clips
const w = textWidth('Hello'), h = textAscent() + textDescent();
const b = font.textBounds('Hello', x, y, size);  // {x, y, w, h}, loaded fonts only
const responsive = base * (width / 1920);        // scale type with the canvas
```

CSS web fonts work for `text()` once the stylesheet has loaded, but not for `textToPoints()`; that needs `loadFont()` with a TTF/OTF file. For exports, prefer bundled files over remote fonts so renders do not depend on the network.

p5.js 2.x adds variable-font weight (`textWeight(700)`), `font.textToContours()` and `font.textToModel()` (3D extruded text).

## Text as particles

```javascript
let font, pts;
function preload() { font = loadFont('fonts/BigShoulders-Bold.ttf'); }
function setup() {
  createCanvas(1200, 600);
  pts = font.textToPoints('FIELD', 100, 420, 320, { sampleFactor: 0.12, simplifyThreshold: 0 });  // lower factor = fewer points
}
```

Steering particle: target = a point; `arrive()` slows within 100 px (`map(d, 0, 100, 0, maxSpeed)`), `flee(mouse, 80)` with double steering force; `maxSpeed` 10, `maxForce` 0.5. Particles that start scattered and arrive into letterforms make a strong reveal.

## Kinetic type

- Wave: per character `y + sin(frame * 0.05 + i * freq) * amp`, advance by `textWidth(char)`.
- Typewriter: characters visible = `floor((frame - start) / framesPerChar)`; blinking cursor every 15 frames.
- Per-character entrance: stagger starts by i * delay, scale with `easeOutElastic`, alpha with t.

## Text as mask

Render the word white on black into a `createGraphics()` buffer; draw the artwork; then copy the mask's red channel into the artwork's alpha in `pixels[]`, or test the mask per particle (spawn or draw only where the mask is white). Strong for type made of flow fields or particles.
