# DESIGN.md contract

`DESIGN.md` at the project root is the visual-identity contract agents read before any UI change. It combines machine-readable tokens (YAML front matter, the normative values) with a prose body that explains why the values exist and how to apply them. The format follows the open DESIGN.md token-spec convention, extended here with a mandatory Known Gaps section and an Iteration Guide.

## Anatomy

```md
---
version: alpha
name: Acme Console
description: Quiet operational surface; ink on daylight paper, one signal colour.
colors:
  primary: "#1F4E79"
  on-primary: "#FFFFFF"
  surface: "#F7F7F5"
  text: "#1A1C1E"
  text-muted: "#5B6168"
  danger: "#B42318"
typography:
  display:
    fontFamily: "Acme Grotesk"
    fontSize: 2.25rem
    fontWeight: 600
    lineHeight: 1.1
    letterSpacing: "-0.02em"
  body:
    fontFamily: "Acme Grotesk"
    fontSize: 1rem
    lineHeight: 1.5
rounded:
  sm: 4px
  md: 8px
spacing:
  sm: 8px
  md: 16px
  lg: 24px
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.md}"
    padding: 12px
  button-primary-hover:
    backgroundColor: "#173B5C"
---

## Overview
...
```

Always include `name` and `colors`; the other groups are optional but expected for a real system.

## Token types

| Type | Format | Example |
|---|---|---|
| Colour | any CSS colour: hex, `rgb()`, `hsl()`, `oklch()`, named | `"#1A1C1E"`, `"oklch(62% 0.18 250)"` |
| Dimension | number plus `px`, `rem` or `em` | `48px`, `"-0.02em"` |
| Token reference | `"{group.token}"`, dotted path from the root | `"{colors.primary}"` |
| Typography | object with `fontFamily`, `fontSize`, `fontWeight`, `lineHeight`, `letterSpacing`, `fontFeature`, `fontVariation` | see above |

Component properties: `backgroundColor`, `textColor`, `typography`, `rounded`, `padding`, `size`, `height`, `width`. Anything else is a warning.

## Canonical section order

Sections are optional, but present ones appear in this order; duplicates are rejected by consumers.

1. Overview (alias: Brand & Style)
2. Colors
3. Typography
4. Layout (alias: Layout & Spacing)
5. Elevation & Depth (alias: Elevation)
6. Shapes
7. Components
8. Motion
9. Responsive
10. Do's and Don'ts
11. Iteration Guide
12. Decisions Log
13. Known Gaps (mandatory, always last)

Unknown sections are preserved; place them before Iteration Guide.

What each section carries:

- **Overview:** the north star in one sentence (aesthetic and why it fits these users), product context, the success mode per surface, 3 to 5 first-impression characteristics, reference sites if research was done.
- **Colors:** strategy tier (restrained, committed, full palette, drenched) and why; light or dark decided by the use scene; which tokens signal interaction or emphasis; how neutrals derive from the palette; how dark surfaces preserve hierarchy instead of merely inverting lightness.
- **Typography:** the faces' source world, roles and display boundaries, loading strategy, scale rationale, any justified use of an overused face.
- **Layout:** breakpoints and grids, max width, density, large and small spacing rhythm, the intentional grid break.
- **Elevation & Depth:** shadows with offset and soft blur, tints, borders; no zero-offset glow.
- **Shapes:** radius hierarchy and uses; nested inner radius = outer radius minus the gap.
- **Components:** per component, hover, focus-visible, active and disabled treatment, invariants and allowed adaptations.
- **Motion:** approach (minimal-functional, intentional, expressive), named easings and durations, the one authored moment (values come from `ui-motion`).
- **Do's and Don'ts:** 3 to 5 checkable rules each way, including the category's tempting defaults.
- **Decisions Log:** `| Date | Decision | Rationale |` rows; every override of a recommendation is logged here.

## Variants are siblings

Hover, active, pressed, focus and disabled variants are separate component entries with related names (`button-primary-hover`), never nested keys (`button-primary.hover`). Document a state only when the build actually has it and it changes a token; do not invent states to fill the file.

## Token hierarchy

1. **Primitive** tokens hold raw values (`blue-500`, `space-4`).
2. **Semantic** tokens hold meaning and reference primitives (`text-primary`, `surface-elevated`, `interactive-primary`).
3. **Component** tokens hold specific usage and reference semantics (`button-bg`, `card-border`).

Name tokens by purpose, not appearance. Never duplicate a primitive's raw value in the semantic layer; reference it. Watch for token sprawl (no hierarchy), mixed naming conventions, circular references and tokens that do not adapt to the dark theme.

**Multi-brand or multi-mode theming:** keep one primitive set per brand and one semantic layer; brands and modes (light, dark, increased contrast) swap semantic values, components never change. Test every theme against every component.

**Versioning:** treat token changes as API changes with semantic versioning. Renaming or removing a token is a major change: ship the new name, keep the old one as a deprecated alias that references it, announce the removal release, then remove. Run `scripts/design_md.py diff` as the gate.

## Page overrides

Large products may need page-level exceptions. Keep them in `design/pages/<page>.md` with the same anatomy, containing only what differs. Rules: read the root file first, then the page file; the page file wins for that page only; never create a page override for something that should change the root; never overwrite either file without reading it.

## Iteration Guide (write this section into every DESIGN.md)

- Use `{token.refs}` everywhere; no inline hex, rgb or px outside the token block.
- Work on one component at a time; lint after each change.
- Variants are sibling component keys.
- A new value becomes a named token first, then gets referenced.
- Do not document states the build does not have.
- Token rename or removal follows the deprecation rule above.

## Known Gaps (mandatory)

List everything that could not be decided, extracted or verified, so the next agent does not invent it:

- licensed fonts not available locally, or fonts `pending verification`;
- animations and timings that could not be extracted;
- states not observed (form errors, empty, loading, disabled);
- themes not verified (dark, increased contrast);
- defects found in the build and deliberately not canonized.

When nothing is open: `None known (<date>)`.

## YAML pitfalls

- Hex colours must be quoted: an unquoted `#` starts a YAML comment and the value silently disappears.
- Token references must be quoted: an unquoted `{colors.primary}` parses as a mapping, not a string.
- Quote values that start with `-` and contain letters (`"-0.02em"`) to keep every parser on the same side.
- Typography sub-property typos (`fontwight`) are silently dropped by some tools; check names against the list above.
- References resolve by full dotted path: `{colors.primary}` works, `{primary}` does not.
- `scripts/design_md.py lint` reports all of these.

## CLAUDE.md pointer

Propose this block for the project `CLAUDE.md` (show it, write it after approval):

```markdown
## Design system
Read DESIGN.md (and design/pages/<page>.md when it exists) before any visual or UI change.
Use only its tokens; add a token before using a new value.
Do not deviate from it without explicit approval; record approved deviations in its Decisions Log.
During review, flag UI code that does not match DESIGN.md.
```

Alternatively a single `@DESIGN.md` import line loads the whole file into every session; prefer the pointer when the file is long.

## Optional upstream CLI

An open-source DESIGN.md CLI (`@google/design.md` on npm, Apache-2.0) offers lint, diff and export. Pin the exact version you verified; never run an unpinned or `@latest` package:

```bash
npx -y @google/design.md@<pinned-version> lint DESIGN.md          # structure, refs, contrast; exit 1 on errors
npx -y @google/design.md@<pinned-version> diff DESIGN.md DESIGN-v2.md   # exit 1 on regression
npx -y @google/design.md@<pinned-version> export --format dtcg DESIGN.md > tokens.json
```

Its rule set as of CLI 0.3.0: `broken-ref` (error), `contrast-ratio`, `missing-primary`, `missing-typography`, `orphaned-tokens`, `section-order`, `unknown-key` (warnings), `token-summary`, `missing-sections` (info). It does not know the Known Gaps requirement; keep `scripts/design_md.py lint` as the gate. On Windows the `design.md` binary name can collide with the `.md` file association; use the dot-free alias the package documents.
