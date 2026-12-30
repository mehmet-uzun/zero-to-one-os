# Colour

How colour is written, named, applied and measured in code. Picking a palette for a new direction belongs to `ui-design-system`.

## Notation

- **Respect the existing system.** A consistent hex or RGB token system beats a second notation introduced for one fix. Convert notation only when the task is a colour-system migration.
- **OKLCH for new systems:** perceptually uniform lightness (equal L steps look equally bright), stable hue across lightness (HSL blues drift toward purple), chroma independent of lightness, and an explicit gamut.

| Channel | Range | Meaning |
|---|---|---|
| L | 0 to 1 | lightness, perceptually uniform |
| C | 0 to about 0.4 | chroma; the maximum depends on L and H |
| H | 0 to 360 | hue angle |
| alpha | 0 to 1 | after a slash: `oklch(0.8 0.05 200 / 0.5)` |

Write three decimals for L and C and up to three for H; drop trailing zeros. When converting, convert colour values only: leave `currentColor`, `inherit`, `transparent`, gradient interpolation methods and third-party configs that expect hex untouched.

## Semantic tokens and meaning

- Name tokens by role (`--color-text-secondary`, `--color-separator`) and use them only in that role; never borrow a token because its value looks right today (a separator token as caption text, a text token as a tag background). A role with no token gets a new token.
- **One colour, one meaning.** If the brand hue means "interactive", that hue (within about 15 degrees) on non-interactive text tells users to click something that is not clickable; headings stay neutral.
- **One filled primary action per decision context;** peer actions stay neutral. Colour goes on the background of the primary, not only on the label (blue text on a neutral button reads as a link). Selected states may use the accent on glyph and label: that is state, not emphasis. Several coloured fills are fine when they encode distinct states or categories rather than competing actions.
- **Any rule that sets a background also sets its text colour,** in the same rule. Surface-flipping classes (an inverted section) that rely on inherited text colour produce ink on ink.
- **Filled accents use an on-accent token** (`--color-on-accent`) verified against the accent; a hard-coded white fails the day the accent gets lighter.
- **Focus rings** need their own token with 3:1 against both the element and the page; a focus colour equal to the accent vanishes on accent buttons.
- Colour meaning is not universal (red means gains in some financial locales); make load-bearing status colours per-locale tokens when the product ships to such markets.

## Measuring contrast

Contrast is always a rendered foreground against the background it actually sits on (usually the nearest painted ancestor). **Report, do not repaint:** when a pair fails, report the pair, the measured value and the threshold, and leave the colours unless the user asks for a fix.

**WCAG 2 (required for conformance claims)**

| Content | AA | AAA |
|---|---|---|
| normal text (under 24 px, or under 18.5 px bold) | 4.5:1 | 7:1 |
| large text | 3:1 | 4.5:1 |
| UI components, graphical objects, focus indicators | 3:1 | |

**APCA (perceptual check; Lc is signed, compare the absolute value)**

| Content | Minimum | Preferred |
|---|---|---|
| body text in blocks | Lc 75 | Lc 90 |
| non-body text (labels, headlines) | Lc 60 | Lc 75 |
| large text (36 px and up) | Lc 45 | Lc 60 |
| UI components, placeholders, disabled text | Lc 30 | |

Quick guides (always confirm with a real calculation):

- A background is "light" above OKLCH L 0.73: dark text on it; at or below 0.73, light text scores higher, even in the 0.6 to 0.73 band that already looks light.
- Body text on a light background (L above 0.9) wants foreground L below 0.35; on a dark background (L below 0.25), foreground L above 0.9.
- Mid-lightness backgrounds cap contrast: on L 0.75 even black text reaches only about Lc 60, too little for body text.
- Muted text on a tinted surface and placeholders on near-white forms are the most common failures; secondary text on a coloured surface is tinted from that hue or the foreground, never a flat grey.
- Translucent surfaces (blurred headers, overlays) shift with whatever scrolls behind; test over the lightest and darkest possible content or make the surface opaque enough.

**Fixing on request:** adjust L first and keep C and H where possible, then remeasure the rendered pair; reduce C if the new colour leaves the gamut.

## Palettes

- Scale labels 50 to 950: 5 steps (100, 300, 500, 700, 900), 9 steps (50, 100, 200, 300, 500, 700, 800, 900, 950) or 11 steps (adds 400 and 600).
- Generate from a base: lightness bounds `minL = max(0.05, baseL - 0.4)`, `maxL = min(0.95, baseL + 0.4)`, distribute L evenly, then clamp chroma per step to `chromaPercent x maxChroma(L, H)` so every step stays in gamut (ends get less chroma, which is correct).
- Multi-hue palettes share L and the same chroma percentage, not the same absolute chroma: hues have different maxima, so equal C looks unequally vivid.
- Hue drift: convert an existing ramp to OKLCH; a spread of more than 10 degrees across steps is visible drift; rebuild with a constant hue.

## Gamut

- Every sRGB colour exists in Display P3, not the reverse. Maximum chroma varies with L and H (cyan has the lowest maximum, purple and magenta among the highest); a value past the maximum clips. Fix by reducing C at constant L and H.
- Wide-gamut colours get an sRGB fallback first, then `@media (color-gamut: p3)`; very old browsers get a hex fallback before `@supports (color: oklch(0 0 0))`.
- In utility-first CSS v4 the `@theme` block defines `--color-<name>-<step>` scales in OKLCH; opacity modifiers (`bg-brand-500/50`) compile to the slash-alpha form.

## Light, dark and increased contrast

- Every custom colour has a light and a dark value. Start dark mode by swapping semantic roles (`--color-bg` to the dark end, `--color-text` to the light end), then tune chroma and lightness independently; never reverse the palette mechanically.
- Recheck every foreground/background pair in both appearances; palettes are not mirror images.
- Users who ask for more contrast get it: under `@media (prefers-contrast: more)` widen the foreground/background lightness gap by at least 0.15 L and recheck against the preferred APCA values.
- One theme per page or app, set once at the root; sections do not flip to the inverted theme unless that is the single deliberate device of the design.
