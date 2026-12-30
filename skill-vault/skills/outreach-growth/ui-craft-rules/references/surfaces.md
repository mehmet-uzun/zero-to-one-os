# Surfaces

The small details that compound into an interface that feels built rather than assembled. Preserve the project's component library, tokens and density. Animation values (press scale, icon swaps, enter and exit) belong to `ui-motion`.

## Concentric radius

When rounded surfaces nest with a visible, even inset, `outer radius = inner radius + padding`. Equal radii on parent and child make the inner surface look pinched.

```css
.card       { border-radius: 20px; padding: 8px; }  /* 12 + 8 */
.card-inner { border-radius: 12px; }
```

When the inset is larger than about 24 px, treat the layers as separate surfaces and choose each radius independently. Keep one radius system per page, or a written rule ("buttons pill, cards 16 px, inputs 8 px") followed everywhere.

## Optical alignment

When geometric centring looks wrong, align optically:

- Text plus icon buttons: the icon side gets slightly less padding (start with `icon side = text side - 2px`).
- Play triangles shift slightly toward their point (about 2 px).
- Asymmetric icons (stars, arrows, carets): fix the SVG's viewBox or path so the component needs no extra offset; a 1 px translate is the fallback.

## Shadows and borders

- Use transparent, layered shadows for elevation on buttons, cards and containers: they adapt to any background, solid borders do not.

```css
:root {
  --shadow-border:
    0 0 0 1px oklch(0 0 0 / 0.06),
    0 1px 2px -1px oklch(0 0 0 / 0.06),
    0 2px 4px 0 oklch(0 0 0 / 0.04);
  --shadow-border-hover:
    0 0 0 1px oklch(0 0 0 / 0.08),
    0 1px 2px -1px oklch(0 0 0 / 0.08),
    0 2px 4px 0 oklch(0 0 0 / 0.06);
}
/* dark appearance: one light ring, layered depth is invisible on dark */
--shadow-border: 0 0 0 1px oklch(1 0 0 / 0.08);
```

- Keep borders for structure and state: dividers between list items, table cells, form input outlines, hairline separators in dense UI, selected and focus states.
- Depth has an offset and a soft blur; a zero-offset coloured halo is decoration. Shadows on light backgrounds are tinted toward the background hue rather than pure black.

## Materials and depth

Translucent materials are a floating functional layer that adds structure without stealing focus. They are a specific effect for chrome over moving content, never decoration on every card.

- **Build floating chrome as a translucent layer** (navigation bars, toolbars, sheets) with content scrolling underneath, instead of an opaque bar that consumes a fixed strip:

```css
.toolbar {
  background: oklch(1 0 0 / 0.6);
  backdrop-filter: blur(20px) saturate(180%);
  border-top: 1px solid oklch(1 0 0 / 0.4);   /* bright top edge: light catching the material */
}
```

- **Material weight encodes hierarchy:** darker, heavier materials separate structural regions (sidebars); lighter materials draw attention to interactive elements. Never stack a light translucent surface on another one: legibility collapses.
- **Bigger surfaces read as thicker:** a stronger blur and a deeper shadow than small chips. Shadow follows context: heavier over busy or text content for separation, lighter over plain backgrounds.
- **Dim to focus, offset to keep flow.** A modal task pairs the surface with a dimming scrim and pushes the background back. A parallel, non-blocking panel uses translucency and offset with no scrim, so the flow is not broken. Stacked sheets progressively dim and push back each parent layer.
- **Text over a material** keeps legibility as the background changes: never flat grey text; use higher contrast, a slightly heavier weight and a small tracking increase, and put colour on a solid layer rather than the translucent foreground. Measure against the lightest and darkest content that can pass underneath (`color.md`).
- **Scroll edge effects instead of hard dividers:** where content meets floating chrome, fade a small blur or gradient mask in place of a 1 px border under the sticky header, and only where floating UI actually overlaps content.
- **Edge light and overlap sell depth cheaply:** a 1 px top highlight reads as a raised lip; one element crossing another's boundary establishes depth more strongly than any shadow. Things further away are smaller, softer and lower in contrast. Keep three elevation steps at most; if everything is elevated, nothing is. On a flat dark ground, a grain overlay at about 4 to 5 % opacity stops banding on real displays (fixed, `pointer-events: none`, see below).
- **Honour the preferences:** under `prefers-reduced-transparency: reduce` raise the background opacity and drop the blur (frosted becomes solid); under `prefers-contrast: more` use a near-solid background with a defined, contrasting border.

```css
@media (prefers-reduced-transparency: reduce) { .toolbar { background: oklch(1 0 0); backdrop-filter: none; } }
@media (prefers-contrast: more) { .toolbar { background: oklch(1 0 0 / 0.96); border-color: oklch(0 0 0 / 0.5); } }
```

How a material enters and leaves (blur radius and scale animated together, so it arrives as a material rather than a flat fade) belongs to `ui-motion`; native glass APIs on phones belong to `mobile-app-ui`.

## Image outlines

A 1 px neutral outline inside the image edge gives consistent depth: pure black at 10 % in light mode, pure white at 10 % in dark mode. Never a tinted near-black from the palette or the accent; tinted outlines read as dirt on the edge.

```css
img { outline: 1px solid oklch(0 0 0 / 0.1); outline-offset: -1px; }
@media (prefers-color-scheme: dark) { img { outline-color: oklch(1 0 0 / 0.1); } }
```

`outline` never changes layout, and the negative offset hugs the corner radius.

## Icons

- One icon library per surface, drawn in one consistent stroke; never mix libraries with incompatible stroke conventions on one toolbar. Unicode glyphs and emoji are not an icon system.
- Match stroke to the adjacent text on a 24 px grid: about 1.5 px beside regular text (400), 2 px beside medium or semibold (500 to 600), 2.5 px beside bold or for an emphasised standalone icon. If the library has no stroke variants, keep its native stroke and use size or colour for emphasis.
- Inline icons are sized about 1em to 1.25em of the adjacent text so the pair scales together; use the set's native grid sizes (16, 20, 24) at render size, and test every icon at the smallest size it renders.
- One SVG per icon, drawn with `currentColor`; hover, selected and disabled come from CSS colour and opacity, never from separate assets. Strip hard-coded fills when importing.
- Outline variant by default, fill variant for the selected or active state.
- Right-to-left: flip direction-bound icons (back and forward arrows, navigation chevrons, text-alignment and list glyphs, send-style glyphs); never flip logos, checkmarks, physical objects (clocks, cups) or media playback controls. Analyse composite icons part by part.
- Icon-only buttons need an accessible name (`accessibility.md`).

## Browser surfaces

The parts you did not draw still carry the design, and they ship with browser defaults that belong to no system. Theme them from the palette:

- text selection (`::selection`, legible pair),
- the caret (`caret-color`),
- custom scrollbars where the design shows them (`scrollbar-color`, `scrollbar-width`),
- focus rings (`accessibility.md`),
- underline offset and thickness (`typography.md`),
- numerals in tabular data (`tabular-nums`).

This is the cheapest signal that a page was built, and the one most often skipped.

## Transition scope and compositing

- Never `transition: all` (or `transition-all`): it watches every property, animates things you did not intend (colour, padding, shadow) and blocks optimisations. Name the properties: `transition-property: scale, background-color`. Utility `transition-transform` already covers `transform, translate, scale, rotate`.
- `will-change` only on `transform`, `opacity` or `filter`, only on elements that actually animate, and only after you see first-frame stutter; never `will-change: all`. Each extra layer costs memory.
- Grain and noise overlays live on a fixed, `pointer-events: none` pseudo-element, never on a scrolling container.

## Checklist

- Nested rounded surfaces are concentric or deliberately independent.
- Icons are optically centred, from one library, stroke matched to the text.
- Shadows used for depth, borders for structure; no zero-offset glow.
- Translucent materials only on floating chrome, never stacked on each other, solid under reduced transparency, near-solid with a border under increased contrast.
- Images carry a neutral inset outline where edges blur into the surface.
- Selection, caret, scrollbars and focus ring are themed.
- No `transition: all` and no `will-change: all`.
