# Layout

Layout communicates before a word is read: position, spacing and alignment carry hierarchy on their own. A good layout also survives stress: resize it, translate it, mirror it for right-to-left, zoom it. The numbers below are starting points for interfaces without an established spacing system; preserve deliberate platform chrome, compact professional tools and project tokens when they still pass hit-area, zoom, localisation and viewport checks. Hit areas live in `accessibility.md`, line length in `typography.md`, radius and shadows in `surfaces.md`.

## Group with space, not lines

1. **Negative space** is the default grouping tool: related items close, unrelated items far apart.
2. **Background shapes** second, when a group must read as one unit (a selectable row, a draggable card).
3. **Separator lines** last, for dense data where space would cost too much (tables, long settings lists); keep them hairline and low contrast, and never combine a line with a large gap.

The structural rule: the gap between groups is at least twice the gap inside a group (8 px inside, 16 px or more between).

```css
.field-group { display: flex; flex-direction: column; gap: 8px; }
.form        { display: flex; flex-direction: column; gap: 24px; }
```

## Controls look like controls

Interactive elements carry a signal (background, border, underline, or a consistent control zone such as a toolbar); a control styled exactly like the adjacent text is invisible. The inverse holds too: a static badge shaped like the buttons beside it collects dead clicks.

## Shared edges and logical properties

- Choose a few alignment edges and put everything on them; an icon 2 px off the text edge reads as noise even when nobody can name it.
- One spacing step per level of subordination (16 px is a useful default); deeper nesting repeats the step.
- Numbers in tables align to the trailing edge, text to the leading edge.
- Direction-dependent positions use logical properties so layouts mirror under `dir="rtl"`: `margin-inline-start`, `padding-inline-end`, `inset-inline-start`, `text-align: start`, `border-inline-end` (utility equivalents `ms-*`, `pe-*`, `text-start`). Physical properties only for truly physical geometry (a device notch, a gesture direction).
- Sequences that encode progression (ratings, steps, progress bars) mirror in RTL; digit order inside numbers never reverses.

## Order by importance

The most important information sits near the top and the leading edge; within a row the identifying content leads and metadata and actions trail. Do not bury the one number the user came for under secondary detail. The first screenful is a table of contents: one primary action per view, secondary actions behind a menu once there are more than two or three.

## Disclosure needs an affordance

Every collapsed or off-screen piece of content has a visible hint. Use the product's established cue; otherwise:

- **Peeking items:** in a horizontal scroller, the next item shows 16 to 32 px past the edge; container padding creates the peek, snap points stay on the content edge.

```css
.scroller { display: flex; gap: 12px; overflow-x: auto; padding-inline: 24px;
            scroll-padding-inline: 24px; scroll-snap-type: x mandatory; }
.scroller > * { flex: 0 0 calc(100% - 48px - 24px); scroll-snap-align: start; }
```

- **Disclosure controls** state what is hidden ("Show 12 more results", not "More").
- More than about seven controls in one region is the trigger to group the primary three to five inline and move the rest behind a labelled control.

## Breathing room between targets

| Between | Starting point |
|---|---|
| adjacent bordered or filled controls | 12 px |
| around borderless text and icon controls | 24 px |
| unrelated control groups | 24 px or more (twice the intra-group gap) |

Compact tools may use less when hit areas stay distinct and never overlap.

## Edges, safe areas and layers

- In content layouts, buttons stay inside the layout margins (about 16 px inline on mobile) with a visible radius; edge-to-edge actions only when they deliberately are platform or app chrome and respect safe areas.
- Content bleeds, controls float: backgrounds, hero media and scroll lists may reach the viewport edges; text and controls stay inside margins and `env(safe-area-inset-*)`.

```css
.article { display: grid; grid-template-columns: 1fr min(65ch, calc(100% - 48px)) 1fr; }
.article > * { grid-column: 2; }
.article > .full-bleed { grid-column: 1 / -1; }
.fab { position: fixed; inset-inline-end: calc(16px + env(safe-area-inset-right));
       bottom: calc(16px + env(safe-area-inset-bottom)); }
```

## Scroll ownership

The most common product-UI layout bug:

- Exactly one wrapper owns each scroll axis (`overflow: auto`); if two nested elements scroll the same axis, that is a bug.
- The page body never scrolls horizontally; a wide table scrolls inside its own container.
- Sticky headers use `position: sticky` scoped to that wrapper, never `position: fixed` to the viewport, and every sticky element needs an ancestor with a bounded height or it silently does nothing.
- Flex and grid children default to `min-width: auto` and refuse to shrink below their content, so `text-overflow: ellipsis` silently fails and the row pushes the layout wider. Every flex ancestor between truncating text and its row needs `min-width: 0`.
- Image-bearing grid tracks use `minmax(0, 1fr)`, not bare `1fr`; on the root, prefer `overflow-x: clip` over `hidden` when you must contain stray overflow.

## Hold structure until it breaks

- Breakpoints come from the content (the sidebar squeezes the main column below its minimum measure, a card grid drops below a usable column width), not from device presets.
- Collapse late: keep the expanded layout as long as it genuinely fits.
- Components that render in regions of different widths respond to their own width with container queries (`container-type: inline-size` plus `@container`), not the viewport.
- Test the smallest and largest supported sizes first, then the sizes between.
- Navigation collapses to an icon rail or off-canvas with a persistent reopen control; never shrink a sidebar in place. Remember which panes were open across a resize.

## Plan for growth and clipping

- String length varies a lot by language: German often runs 30 to 40 % longer than English (up to about 70 %), Finnish up to double, CJK shorter. No fixed widths sized to English labels: use `max-width` plus wrapping; no fixed heights on text containers (`min-height` if a floor is needed); buttons size from their label (`padding-inline`), never a hard-coded width; badges, tabs and table headers hug their content.
- Pseudo-localisation (accented, padded strings) is a fast smoke test for expansion bugs.
- Never park a critical action where resizing, scrolling or an on-screen keyboard can clip it: keep it in stable chrome (a sticky footer with safe-area padding, or the top of the view). If a dialog's content scrolls, its action row does not.
- Right-to-left: layouts built with logical properties mirror automatically and the primary action lands at the reading end; which icons flip is owned by `surfaces.md`.
