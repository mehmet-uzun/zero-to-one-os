---
name: ui-craft-rules
description: "Craft rules while writing or editing UI components: focus, hit areas, spacing, alignment, type scale, tracking, contrast, surfaces and glass, state layout (not the wording), worst-case content test. TR: arayüz zanaat kuralları, boşluk ve hizalama, kontrast, odak halkası, durum ekranı yapısı"
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# UI Craft Rules

A measurable quality floor to apply while writing or editing UI code, organised so every rule has exactly one owning domain and is stated once.

## When to use

- Writing or editing a component, page section, form, table or dialog.
- Something "feels off": misaligned edges, cramped controls, invisible focus, clipped labels, low contrast, loose display type, a muddy translucent bar, a missing loading or error state.
- Stress-testing a component with worst-case content (long names, unbreakable emails, huge counts, missing fields, translated labels) behind a dev-only toggle, before it ships.
- Before handing UI to review, as the build-time checklist the reviewer will measure against.

## When not to use

- Choosing a visual direction, palette, font pairing or writing `DESIGN.md`: `ui-design-system`.
- Any motion (transitions, easing, durations, reduced motion, scroll effects): `ui-motion`.
- The words themselves (button labels, error messages, empty-state text, tooltips): `ux-microcopy-plain-language`.
- A formal WCAG conformance audit with a scorecard: `wcag-a11y-auditor`.
- Reviewing a running UI with screenshots and a verdict: `ui-design-reviewer`.
- Framework idioms, state management, SSR: `frontend-implementation`. Native mobile screens: `mobile-app-ui`. Page-speed budgets: `web-performance-budget`.

## Ownership

| # | Domain | Owns | Reference |
|---|---|---|---|
| 1 | Accessibility | semantics and ARIA, focus and keyboard, form behaviour, screen-reader announcements, hit areas, zoom and reflow | [references/accessibility.md](references/accessibility.md) |
| 2 | Layout | grouping, alignment, logical properties, reading order, disclosure affordances, spacing between targets, breakpoints, scroll ownership, growth and clipping | [references/layout.md](references/layout.md) |
| 3 | Typography | font loading, type scale, line height, size-specific tracking and optical sizing, measure, wrapping, numerals, underlines, text size floors | [references/typography.md](references/typography.md) |
| 4 | Colour | notation, semantic tokens, contrast measurement, palettes, gamut, light/dark/increased contrast | [references/color.md](references/color.md) |
| 5 | Surfaces | radius, optical alignment, shadows and borders, translucent materials and depth, image outlines, icons, browser surfaces, transition scope | [references/surfaces.md](references/surfaces.md) |
| 6 | States and edge cases | eight interactive states, data-region states, loading thresholds, empty and error states, partial/stale/offline, permission and plan states, truncation, content edge cases, layering, AI output states; the worst-case data stress test | [references/states.md](references/states.md), [references/worst-case-data.md](references/worst-case-data.md) |

Delegated: interface wording to `ux-microcopy-plain-language`, motion to `ui-motion`, direction and tokens to `ui-design-system`. When an issue seems to belong to two domains, it belongs to the domain that owns the underlying mechanism; mention the side effect elsewhere, never restate the rule.

## Steps

1. **Recon the project's conventions.** Identify the framework, the styling system (utility classes, plain CSS, CSS modules, CSS-in-JS), the token source and the component library; read `DESIGN.md` when it exists. Express every change in that system. Never introduce a second styling approach, a second colour notation or a different unit system to apply one fix.
2. **Use tokens only.** Values come from `DESIGN.md` or the project's token files; a missing value becomes a token first (`ui-design-system` contract).
3. **Apply the domains in order, foundations first,** so polish never hides a broken floor: accessibility, layout, typography, colour, surfaces, states. Load a domain's reference when you touch that domain; the core rules below are the minimum.
4. **Build the state preview** for every interactive component: one throwaway page showing all eight states at once ([references/states.md](references/states.md#state-preview-page)).
5. **Verify** with the checks below, fix in one batch, re-check once.

### Core rules

**1. Accessibility**
- Native elements first: `<button>` for actions, `<a href>` for navigation, never `<div onclick>`. No ARIA is better than bad ARIA.
- Style `:focus-visible`, at least a 2 px solid perimeter verified against every colour it crosses; never `outline: none` without a replacement; keep forced-colours mode working.
- Every pointer path has a keyboard path: Escape closes the newest overlay, arrows move inside composite widgets (roving tabindex), Tab moves between widgets; only `tabindex` 0 and -1.
- Modals: native `<dialog>` or `inert` background, focus moves in on open and returns to the trigger on close; destructive confirmations focus the safe action.
- Hit area at least 24x24 CSS px (WCAG 2.5.8 AA), aim for 44x44 on touch and 40x40 on desktop when density allows; expand with a pseudo-element, never overlapping another target.
- Every control has a programmatic label; a placeholder is never the label; correct `type`, `inputmode` and `autocomplete`; never block paste.
- Submit stays enabled until the request starts; validate on submit (and on blur for touched fields), set `aria-invalid` plus `aria-describedby` to an inline error, focus the first invalid field.
- Icon-only controls have an accessible name that contains any visible label; colour is never the only cue; the page works at 200 % zoom and reflows at 320 px; zoom is never blocked.

**2. Layout**
- The gap between groups is at least twice the gap inside a group; reach for space before separator lines.
- Few shared alignment edges, one spacing step per level of hierarchy, logical properties (`margin-inline-start`) for anything direction-dependent.
- Exactly one wrapper owns each scroll axis; the page body never scrolls sideways; flex and grid children that hold truncating text get `min-width: 0`.
- Breakpoints come from the content; components rendered in more than one width use container queries; collapse late.
- No fixed widths or heights on text containers; buttons size from their label; plan for translated strings to grow.
- Hidden or scrollable content shows an affordance (the next item peeks 16 to 32 px, a labelled disclosure).

**3. Typography**
- A small type scale with role names; heading levels map to descending steps.
- Line height by role (headings about 1.1, body 1.5 to 1.6, at least 1.4 for anything wrapping to three lines), unitless.
- Long-form measure 60 to 75 characters.
- `text-wrap: balance` on headings, `pretty` on short descriptions, neither on long prose.
- Tracking and leading change with size: negative tracking and tight leading on display, near zero and 1.5 on body; light text on dark gets slightly more leading, tracking and weight; optical sizing stays on.
- `font-variant-numeric: tabular-nums` on changing or compared numbers.
- Body starts near 16 px, UI text near 14 px, rarely below 12 px; weight 400 or more below 18 px; inputs 16 px on mobile.

**4. Colour**
- Keep the project's notation; OKLCH for new colour systems.
- Semantic tokens named by role and used only in that role; one colour, one meaning.
- Measure every rendered foreground/background pair: WCAG 4.5:1 for normal text, 3:1 for large text and UI parts; APCA Lc 75 body / 60 other text as the perceptual check. Report failures; change colours only when asked (lightness first).
- A rule that sets a background also sets its text colour; filled accents use an on-accent token, never a hard-coded white.
- One filled primary action per decision context; every pair rechecked in light and dark.

**5. Surfaces**
- Concentric radius: outer = inner + padding (when the inset is 24 px or less).
- Shadows for elevation, borders for structure and state; transparent layered shadows over varied backgrounds.
- Optical alignment beats geometric centring for icon buttons, play triangles and arrows.
- One icon library, stroke matched to adjacent text weight, `currentColor` for states, outline by default and fill for active.
- Never `transition: all`; list the properties. Theme the browser surfaces (selection, caret, scrollbars, focus ring, underline offset) from the palette.
- Translucent materials only for floating chrome over moving content: never stacked on each other, heavier for structure and lighter for interaction, solid under `prefers-reduced-transparency`, near-solid with a border under `prefers-contrast: more`.
- Loaded symbols stay out of decoration: a subject's world (history, military, sport, heritage) does not license emblems tied to militarism, supremacy or hate movements as motifs, badges or ornament, such as the rays of the Rising Sun flag, the Confederate battle flag or Nazi-era insignia and their stylised variants; use that world's neutral forms instead. Content that documents such a symbol as fact (an educational or historical page) stays as it is.

**6. States and edge cases**
- Every interactive element has eight states: default, hover (inside `@media (hover: hover)`), focus-visible, active, disabled, loading, error, success.
- Every data region designs ideal, loading, empty and error together.
- Loading: under 1 s show nothing; 1 to 10 s a skeleton that mirrors the real layout; over 10 s determinate progress; a background refresh never re-blanks shown data.
- Three distinct empty states (first run, filtered to nothing, zero as a win); a load failure is an error state, never an empty one.
- Never truncate identifying content, error messages or button labels; any truncation keeps a focus-reachable full-text path.
- Counts handle 0, 1 and N through a plural-aware formatter; null renders a consistent placeholder distinct from zero and empty.
- z-index values come from one tiered token scale; layering bugs are fixed at the stacking context, not with a bigger number.
- Before sign-off, render the component with a realistic worst-case dataset (and empty, one and 1,000-row variants) through the data boundary, never by editing markup ([references/worst-case-data.md](references/worst-case-data.md)).

## Verification

- Project lint and type checks pass for the touched files.
- Keyboard pass: every flow completes without a mouse, focus is always visible, focus returns after overlays close.
- Changed foreground/background pairs measured (ratio or Lc written down), in light and dark.
- Screenshots or a live check at 375 px and 1440 px, plus 200 % zoom: no horizontal scroll, no clipped labels. If rendering is unavailable, write "Not verified" and what remains.
- The state preview page shows all eight states for each new interactive component, and each data region shows its four states.
- For components that render user data: the worst-case toggle (Demo, Worst case, Empty, One, 1,000 rows) viewed at the real container width, 320 px and 200 % zoom; every break listed with severity and fix.
- `grep -rn "transition: all\|transition-all\|outline: none" <changed files>` returns nothing unexplained.
- Optional mechanical floor for built HTML/CSS: `page_preflight.py` (`ui-design-system`) and, when a pinned engine is available, the impeccable detector, merged into one table by `ui-design-reviewer`'s `scripts/impeccable_merge.py`. Treat each row as a lead to check on the page, not as a rule that overrides the domains above; a skipped detector is fine, an unexplained HIGH row is not.

## Pitfalls

- Fixing a symptom in one leaf component when the token or shared component is the cause; fix the shared layer.
- Adding a separator line and a large gap together; the gap already did the job.
- `aria-disabled` without blocking activation in code, or both `disabled` and `aria-disabled` on one element.
- A custom focus colour that vanishes on an accent-filled button.
- Converting one value to OKLCH in a hex codebase; consistency beats notation.
- One grey "No data" box reused for first run, filtered results and failure.
- A hover-only `title` as the only way to read truncated text.
- Lifting a loaded emblem into a badge, pattern or hero ornament because the theme "calls for it"; swap in a neutral form of the same world (typography, colour, geometry).
- Treating these numbers as overrides of an established, usable product density; preserve the system when it survives zoom, translation and target-size checks.

## References

- [references/accessibility.md](references/accessibility.md)
- [references/layout.md](references/layout.md)
- [references/typography.md](references/typography.md)
- [references/color.md](references/color.md)
- [references/surfaces.md](references/surfaces.md)
- [references/states.md](references/states.md)
- [references/worst-case-data.md](references/worst-case-data.md)
