# Typography

Good typography is mostly restraint: a sensible scale, comfortable spacing and enough contrast beat any effect. A label, a table cell, a headline and an article paragraph do not share one set of rules. Review by reading the page, not the code: squint to check the hierarchy, read one full paragraph for comfort, resize to catch bad wrapping. Choosing typefaces for a new direction belongs to `ui-design-system`; heading semantics to `accessibility.md`; truncation policy to `states.md`; contrast measurement to `color.md`. Express every fix in the project's styling system (the utility column below is for utility-first projects).

## Fonts and files

- Serve `.woff2` on the web; `.woff` only as a fallback for very old browsers; never raw `.ttf`/`.otf`.
- Load the weights and styles the design actually uses. Browsers synthesise missing bold and italic; set `font-synthesis: none` (or a specific longhand) only after verifying that every needed emphasis stays distinct across the whole fallback stack.
- Prefer CSS properties over raw tags: `font-weight: 650` not `font-variation-settings: "wght" 650`; `font-optical-sizing: auto` not `"opsz"`; `font-variant-numeric: tabular-nums` not `font-feature-settings: "tnum" 1`. Raw tags only for custom axes (`"GRAD" 80`) and features without a property (`"ss01" 1`). Properties keep working when a non-variable fallback renders.
- Rarely more than three families; pair for contrast, not similarity (two near-identical sans faces look like a mistake). Use the `Display` cut of a family for large sizes and the `Text` cut for small ones when both exist.
- Below 18 px stay at weight 400 or more; weights under 300 are display-only (28 px and up).
- Apply font smoothing once at the root on macOS: `-webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale` (utility: `antialiased`).
- Applying or reviewing typography never requires a new typeface; do not introduce a paid face to satisfy a checklist.

## Scale and hierarchy

A small set of sizes, deviated from as little as possible; on a team, name sizes by use (`text-body-sm`) rather than by size. A role-based starting point for product interfaces:

| Role | Size | Line height | Weight |
|---|---|---|---|
| Display | 2.25rem (36 px) | 1.1 | 600 |
| Title | 1.5rem (24 px) | 1.2 | 600 |
| Heading | 1.125rem (18 px) | 1.3 | 600 |
| Body | 1rem (16 px) | 1.5 | 400 |
| Caption | 0.8125rem (13 px) | 1.4 | 400 |

- Emphasis inside a role is one weight step (400 to 500), not a size change.
- Heading levels map to descending scale steps; a child heading never overpowers its parent; deep levels may share a size when weight or spacing keeps them distinct; a heading is not smaller than body text unless it is a deliberate overline.
- Pick the heading element from structure, then set the size in CSS.

## Line height and letter spacing

- Headings about 1.1, body 1.5 to 1.6, unitless so it scales with the font size.
- Anything that wraps to three or more lines needs at least 1.4, even in height-constrained cards and rows.
- Letter spacing changes with size: the ramp is in the next section.
- `text-box: trim-both cap alphabetic` trims the font's built-in space in badges and buttons (progressive enhancement; unsupported browsers keep default leading).
- Display italics with descenders (`y g j p q`) need a line height of at least 1.1 and a little bottom space, or the descenders clip.

## Optical sizing, tracking and leading

Type is drawn to change shape with size, and the settings around it must change too: a single tracking or leading value for every size is wrong somewhere.

- **Tracking is size-specific.** Large text reads too loose at default spacing and needs negative tracking; small text needs slightly positive tracking for legibility. Starting ramp, tuned against the render:

| Rendered size | Tracking |
|---|---|
| display, about 48 px and up | `-0.02em`, floor about `-0.04em` |
| title, about 24 to 40 px | `-0.01em` to `-0.02em` |
| body, about 14 to 20 px | `0` |
| captions under 13 px | `0` to `+0.01em` |
| small uppercase labels | about `+0.05em` |

- **Leading runs inverse to size:** tight on large headings (about 0.95 to 1.1), comfortable on body (1.5 to 1.6). Wider lines need more leading; scripts with tall ascenders and descenders need more; dense information UI may tighten.
- **Optical sizing stays on.** `font-optical-sizing: auto` is the default for variable fonts with an `opsz` axis; never switch it off to "match" a mock. When a family ships separate optical cuts, choose the cut by rendered size (Display for large, Text for small).
- **Hierarchy is weight, size and leading as one set,** not size alone. Emphasis through weight adds presence without taking space.
- **Light text on a dark ground needs compensation on three axes:** slightly more line height, a touch more tracking (about `+0.01em`) and one weight step more. Dark-mode type set with light-mode metrics looks thin and blurry. Text over translucent materials follows the same idea (`surfaces.md`).
- **Step display sizes down on phones.** A desktop `clamp()` floor that suits 1440 px can wrap a hero headline to five or six lines at 390 px; below about 700 px, drop the hero one step on the scale.
- **Extreme display sizes** (a word across most of the viewport) magnify every defect: default tracking becomes visible, and one bad kerning pair is the whole composition. Check pairs at the rendered size.
- Spacing that should grow with the user's text size uses `rem` (units rule in `accessibility.md`).

## Measure, alignment and wrapping

- Cap long-form text at about 60 to 75 characters per line (`max-width: 65ch`, or roughly 560 to 680 px at a 16 px body).
- `text-align: start`; justified text only in specific editorial layouts.

| Property | Use |
|---|---|
| `text-wrap: balance` | headings and short titles (browsers ignore it past a few lines) |
| `text-wrap: pretty` | short to medium descriptions, captions, list items; avoids a lone last word |
| neither | long prose, code, preformatted content |
| `overflow-wrap: break-word` / `anywhere` | long words, links and IDs that would escape the container |
| `white-space: nowrap` | labels and badges where a break looks broken |

Display headings that could hold a long unbroken word also get `min-width: 0` on their flex or grid item.

## Numbers

- `font-variant-numeric: tabular-nums` on any value that changes (timers, counters, prices) or is compared in a column; proportional digits in a metrics column are a tell.
- `slashed-zero` where `0` and `O` must be told apart (IDs, codes).
- Real small caps with `font-variant-caps`, real super- and subscripts with `font-variant-position`, both only when the font has the glyphs.

## Case and punctuation

- Store copy in natural case and present it with `text-transform`, so a redesign never rewrites copy.
- Typographic quotes in prose and straight quotes in code; the single ellipsis character; a non-breaking space to keep values together (`16&nbsp;px`); `&shy;` to mark where long words may break. Dash usage follows the product's style guide (`ux-microcopy-plain-language`).

## Underlines, selection and fields

- Underlines from the font: `text-underline-position: from-font; text-decoration-thickness: from-font`, or tune `text-decoration-thickness`, `text-underline-offset` and `text-decoration-skip-ink: auto`. A dotted underline hints at extra information (abbreviations, defined terms). Only colour animates reliably on a real underline; build anything else as a separate element.
- Keep text selectable by default; `user-select: none` only on a specific drag or gesture surface where selection demonstrably interferes. `::selection` may carry the brand when the pair stays legible.
- `::placeholder` styles the empty-field hint; `caret-color` tints the insertion bar.
- Input text is 16 px on mobile viewports (utility: `text-base sm:text-sm`); smaller text makes iOS Safari zoom the page. Never block zoom to stop it.

## Size floors

| Text | Starting point |
|---|---|
| long-form body | around 16 px, judged in the real face and measure |
| inputs and menus | around 14 px (16 px on mobile inputs) |
| captions | 13 px |
| floor | rarely below 12 px |

## Language and direction

- Set `lang` so browsers choose quotes, hyphenation and pronunciation.
- Set `dir` at the document or content boundary where direction changes; a paragraph of three or more lines aligns to its own script's direction; isolate mixed-direction values with `<bdi>`; never reverse digits.

## Cheat sheet (declaration to utility)

| Declaration | Utility |
|---|---|
| `font-variant-numeric: tabular-nums` | `tabular-nums` |
| `text-wrap: balance` / `pretty` | `text-balance` / `text-pretty` |
| `text-overflow: ellipsis` + `overflow: hidden` + `white-space: nowrap` | `truncate` |
| `line-clamp: N` | `line-clamp-N` |
| `overflow-wrap: break-word` | `break-words` |
| `max-width: 65ch` | `max-w-[65ch]` |
| `letter-spacing` / `line-height` | `tracking-*` / `leading-*` |
| `text-underline-offset` | `underline-offset-*` |
| `text-decoration-thickness: from-font` | `decoration-from-font` |
| `caret-color` | `caret-*` |
| `font-synthesis: none` | `[font-synthesis:none]` |
