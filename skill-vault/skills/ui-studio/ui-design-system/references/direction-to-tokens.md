# From a dealt direction to tokens

How a direction chosen in the design direction hub (sibling method `design-direction-hub`, dealer `scripts/draw_directions.py`, data in its `assets/`) becomes the token block of `DESIGN.md`. The dealt sheet is a candidate; this file decides what survives. Mode A steps 4 to 6 still apply: the commit sheet, the similar-brief revision and font verification run on the mapped values.

## Precedence

1. The brief, pinned brand assets and an existing `DESIGN.md` (a section of an established surface inherits; never re-deal it).
2. Platform rules for native screens (`mobile-app-ui`).
3. The dealt direction: its idea, composition and where the one accent goes.
4. The dealt type system and palette.
5. Hero and section blueprints (geometry only: columns, proportions, what sits where).

When the hub ran with `--keep palette,type`, the sheet carries composition only: map the brand's colours and faces onto the same roles below.

## Get the sheet as data

```bash
python3 "<hub>/scripts/draw_directions.py" <the chosen command, with --direction <id> and the recorded --seed> --json > .design/direction-sheet.json
```

`<hub>` is the `design-direction-hub` folder next to this method. The JSON holds `direction`, `hero`, `type`, `palette`, `motion`, `sections` and a ready `tokens.css` block; record the direction id and seed in the Decisions Log.

## Colour

The library's palettes use six roles plus optional section fields. Map them one to one; do not add greys between roles.

| Sheet role | DESIGN.md token | Rule |
|---|---|---|
| `bg` | `colors.surface` | The ground: 70 to 90% of the page |
| `surface` | `colors.surface-raised` | One tone step (2 to 6 lightness points) from the ground: panels, inputs, tiles |
| `ink` | `colors.text` | All running text at full strength; headlines are ink |
| `muted` | `colors.text-muted` | Secondary text; must still reach 4.5:1 on the ground |
| `accent` | `colors.primary` | The action and at most one other recurring thing; under 5% of any screen |
| `accentInk` | `colors.on-primary` | Text on the accent |
| `fields[n].bg` and `.ink` | `colors.field-<n>` and `colors.on-field-<n>` | A section that changes the whole ground; each field has its own ink, never `text-muted` |
| (none) | `colors.focus` | Default to the accent; check 3:1 against every ground it sits on (lint checks text pairs only) |
| (none) | `colors.border` | Only for tables, form fields and real interface fragments; the house style separates surfaces by tone |
| (none) | `colors.success`, `warning`, `danger` | Not dealt for pages. Take them from the app style when one was dealt (`positive`, `warning`, `negative`), otherwise choose and contrast-check, or list them under Known Gaps |

App styles (`--app`) deal a fuller set: `ground`, `surface`, `raised`, `border`, `rule`, `control`, `text`, `muted`, `accent`, `positive`, `negative`, `warning`, `chart` (series colours), `pills` (status pairs). Map them to the same semantic names (`ground` to `surface`, `surface` to `surface-raised`, `raised` and `control` as their own tokens) and keep the style's colour budget sentence in the Colors section.

Check the palette against the subject before writing it: if its colours fight the subject's own material, redraw the palette once (hub, redraw rules); if the subject has unmistakable colours of its own, keep the dealt proportions and take the values from the subject. Record either choice in the Decisions Log.

## Typography

The type system gives `display` and `text` faces (family, weights, settings line) and four clamp steps; the display size comes from the hero blueprint.

| Sheet value | DESIGN.md role | Rule |
|---|---|---|
| hero blueprint display size | `typography.display.fontSize` | Write it as one `clamp()`; it is the direction's size, not a default |
| `scale.step-head` | `typography.title.fontSize` | Section headings |
| `scale.step-lead` | `typography.lead.fontSize` | Supporting line under the headline |
| `scale.step-body` | `typography.body.fontSize` | 16 px or more |
| `scale.step-small` | `typography.caption.fontSize` | 13 px or more; captions, legal |
| `display.settings`: weight, tracking, leading | `fontWeight`, `letterSpacing` (quoted, for example `"-0.035em"`), `lineHeight` on display and title | Tracking tightens as size grows; set it per role |
| `text.settings` | body, lead and caption `fontWeight`, `lineHeight` | Body leading 1.45 to 1.6 |
| `display.family`, `text.family` | every role's `fontFamily` | Two families at most, often one |

Five sizes is the ceiling; a blueprint that names another size is mapped onto the nearest step. The `css` link lines in the sheet are starting points: run font verification (direction.md), prefer self-hosted `woff2` with `font-display: swap`, and mark anything not checked `pending verification` in Known Gaps. App styles give fixed pixel sizes (`title`, `section`, `kpi`, `body`, `small`) and weights; use them as given and add `fontFeature: "tnum"` to every role that sets numbers.

## Spacing

Page directions assume one grid with tight margins and large section gaps:

```yaml
spacing:
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 32px
  2xl: 64px
  margin: "clamp(1rem, 2.2vw, 2rem)"      # 16 to 32 px; one pair of page margins everywhere
  gutter: "clamp(0.75rem, 1.4vw, 1.5rem)"
  section: "clamp(7.5rem, 12vw, 15rem)"   # 120 to 240 px between sections on desktop
```

Keep every gap inside a section clearly smaller than `section`. A direction that calls for wide margins says so in its composition text; then widen `margin` and say why. App styles give measured values (`pad`, `gap`, `rowHeight`, `controlHeight`, `sidebarWidth`): copy them as tokens without rounding.

## Radius

One radius and one button shape for the whole page. The library's default is square media corners and a button that is either square or fully round (the soft 9 to 16 px radius is the weak default it avoids):

```yaml
rounded:
  none: 0px
  full: 9999px
```

Add a radius only when the direction or the brand names one, and keep nested radii as outer minus the gap. App styles carry `radius.card` and `radius.control`; map them to `rounded.card` and `rounded.control`.

## Motion

Motion values come from `ui-motion`; the sheet contributes the signature move (`motion.name`, `motion.description`) and the posture. Record the move in the Motion section as "the one authored moment" and keep the durations in a custom `motion` group (lint preserves it and the CSS export writes it):

```yaml
motion:
  ease-out: "cubic-bezier(0.23, 1, 0.32, 1)"
  ease-in-out: "cubic-bezier(0.77, 0, 0.175, 1)"
  dur-fast: 160ms
  dur-normal: 240ms
  dur-reveal: 800ms   # page reveals only (Persuade, Experience); interface moves stay at or under 300 ms
```

Every move gets a `prefers-reduced-motion` path that keeps the content. Scroll-driven and view-transition effects follow the availability notes in the hub's current-approaches reference.

## Components that make lint check contrast

`design_md.py lint` computes contrast for component `textColor` on `backgroundColor`. Add one entry per pair the page really uses so every pair is checked:

```yaml
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.none}"
    height: 48px
  body-text:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text}"
  muted-text:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text-muted}"
  panel:
    backgroundColor: "{colors.surface-raised}"
    textColor: "{colors.text}"
  field-section:
    backgroundColor: "{colors.field-1}"
    textColor: "{colors.on-field-1}"
```

## Worked example

Brief: a 38-seat fish restaurant on the Acme harbour. Dealt and chosen: direction `place-carries-it`, palette `green-mat-chocolate`, type system `work-sans-light`, hero with a two-line display at `clamp(140px, 13vw, 200px)`, leading 0.85. Mapped colours: `surface` `#e5e1d8`, `surface-raised` `#dad5ca`, `text` `#2a1d17`, `text-muted` `#6b5b51`, `primary` and `field-1` `#456f3a`, `on-primary` and `on-field-1` `#ffffff`. Type: Work Sans for every role, display `clamp(8.75rem, 13vw, 12.5rem)` at weight 300, tracking `"-0.035em"`; body at the dealt body step, leading 1.55; the face goes under Known Gaps as `pending verification` until its licence and files are checked. Spacing, radius, motion and components as in the blocks above. With these values `design_md.py lint` exits 0 (two info notes: the custom `motion` group, and `focus` and `border` not yet referenced by a component).

## Checks

- `python3 "$SKILL_DIR/scripts/design_md.py" lint DESIGN.md` exits 0.
- Focus colour reaches 3:1 against each ground (checked by hand or with the reviewer; lint does not check it).
- The Decisions Log has the direction id, seed and every redraw or brand override.
- Known Gaps lists unverified fonts, undecided status colours and anything the sheet left open.
- `python3 "$SKILL_DIR/scripts/design_md.py" export DESIGN.md --format dtcg` writes the community token format when another tool needs the tokens.
