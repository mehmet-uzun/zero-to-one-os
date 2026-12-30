# QA checklist

Use with mode `qa` (and as the visual evidence list in `critique`). DESIGN.md wins over every default here: a value the project's tokens define is never a finding, and a finding that departs from a token names the token.

## 1. Classify the surface first

The class is what the visitor's win looks like on this surface, not what the product is.

| Class | Visitor's win | Judge by |
|---|---|---|
| Persuade (landing, pricing, campaign) | decide and act | first viewport reads as one composition; brand, then headline, body, action; one job per section; one strong visual anchor |
| Operate (dashboard, admin, settings, editor, console) | finish a task | calm surfaces, dense but readable, few colours, one accent, utility copy (orientation, status, action), cards only when the card is the interaction |
| Read (docs, articles, changelog) | understand | 65-75 character measure, one reading column, headings closer to what follows, wayfinding (where am I, what is next, search) |
| Experience (portfolio, gallery, showcase) | be inside the work | the work owns the first viewport, chrome earns every pixel, never crop the work to fit a template |
| Hybrid | per section | classify each section separately |

A hero plus three equal cards is correct only on Persuade. Reaching for it on a dashboard or settings page is the root cause of most generic-looking UI.

## 2. First impression (desktop, before analysis)

Write four lines from the first full-page screenshot:
- What the page communicates at a glance.
- One specific observation (element, position, visual weight).
- The first three things the eye goes to. If they are not the three things that matter, the hierarchy is wrong.
- One word for the whole.

Page area test: point at each clearly bounded area and name its purpose. An area you cannot name within two seconds is poorly defined; list it.

## 3. Context test (every navigation page)

Cover everything but the navigation and answer:
1. What site is this?
2. What page am I on?
3. What are the major sections?
4. What are my options at this level?
5. Where am I in the structure (current-section indicator, breadcrumbs)?
6. How can I search?

PASS: all six clear. PARTIAL: 4-5. FAIL: 3 or fewer, reported as HIGH.

## 4. Area checklist

Each finding gets an area and a severity (HIGH, MEDIUM, LOW).

**Hierarchy and composition**
- One focal point and one primary action per view; secondary actions look secondary.
- Above-the-fold content says what the page is for within about three seconds.
- Squint test: hierarchy survives a blur. Nothing overlaps unexpectedly.
- White space is intentional, not leftover; related items closer together than distinct sections.
- Clickable things look clickable without hover (shape, colour, underline).

**Typography**
- At most 3 families; at least 2 weights used for hierarchy.
- A consistent scale (for example a 1.2-1.333 ratio); no skipped heading levels.
- Body 16 px or larger, captions and labels 12 px or larger; body line height about 1.5, headings 1.1-1.25.
- Measure 45-75 characters for running text.
- Headings balanced or pretty-wrapped where supported; no orphaned one-word lines in key headings.
- Tabular numerals in number columns; the ellipsis character in loading labels.

**Colour and contrast**
- A coherent palette (flag more than about 12 distinct non-grey colours); one accent by default.
- Text contrast 4.5:1 (3:1 for 18.66 px bold or 24 px and larger); UI parts and focus indicators 3:1.
- Meaning never carried by colour alone; no red/green-only pairs.
- Semantic colours used consistently (success, warning, error).
- Dark theme: elevation through lighter surfaces, off-white text rather than pure white, `color-scheme: dark` set.
- Secondary text on a coloured surface is tinted from that hue, not neutral grey.

**Spacing and layout**
- Spacing comes from a scale (4 or 8 px base); flag arbitrary values the probes find.
- Alignment holds to a grid at every breakpoint; max content width set for text.
- Radius hierarchy instead of one large radius on everything; nested radius = outer radius minus the gap.
- More space above a heading than below it (read the computed values).
- No horizontal scroll at any width; safe-area insets on notched devices.
- State that belongs in the URL (filters, tabs, pagination) is in the URL.

**Interaction states**
- Hover, `:focus-visible`, active and disabled exist and differ; never `outline: none` without a replacement.
- Disabled controls explain why on hover or focus.
- Loading shapes match the real content; empty states have a message, a next action and context; error messages say what happened and what to do; success confirms without celebrating trivial actions.
- Touch targets 44x44 px on phone widths (24x24 px is the WCAG 2.2 minimum).
- Every decision point is an obvious choice; a click that needs thought about what happens next is HIGH.
- Destructive actions have a confirmation or an undo window.
- Browser surfaces themed from the palette: selection, caret, scrollbars, focus ring, link underline offset.

**Responsive**
- The phone layout makes design sense, not just stacked desktop columns.
- Navigation collapses to a usable pattern; fixed and sticky elements do not cover content on small screens.
- Images reflow or crop deliberately (`srcset`, `sizes`, object-fit) and never distort.
- Forms use the right input types; no `user-scalable=no` or `maximum-scale=1`.
- 200 % zoom keeps everything reachable.

**Motion**
- Every animation communicates state, attention or spatial relation; one authored moment per page at most.
- Ease-out to enter, ease-in to exit; 50-700 ms except page transitions.
- Only `transform` and `opacity` (and `clip-path` for wipes) animate; no `transition: all`.
- `prefers-reduced-motion: reduce` removes or shortens non-essential motion; content never waits behind animation timing.

**Content and copy** (wording rules belong to `ux-microcopy-plain-language`; here only what the eye sees)
- No placeholder or lorem text, no invented statistics or testimonials, no fake data filling space.
- Labels are visible outside the field; placeholder is not the only label.
- Long text truncates or wraps deliberately; visited and unvisited links differ in body text.
- Introductory filler and instructions longer than one sentence usually compensate for an unclear interaction: flag both.

**Performance as design**
- No visible layout shift during load (CLS under 0.1); no flash of unstyled or swapped fonts on critical text.
- Images have width and height; skeletons match final layout.
- Detailed budgets belong to `web-performance-budget`.

## 5. Generic-pattern tells

Note which fired; they feed the finding table (usually MEDIUM) and, in critique, the separate score.

1. Glossy blue-to-violet gradient backgrounds or gradient text.
2. Indigo or violet accent picked by default rather than by the brand.
3. Feature-tile grid: icon, heading, one sentence, three times at equal weight.
4. Coloured left stripe on cards as decoration.
5. Frosted-glass panels with no real elevation system behind them.
6. Monument statistics: oversized numbers filling space that should carry product story.
7. Rounded icon tile centred above every heading; a kicker or eyebrow label above every heading.
8. Everything centred because no composition was chosen.
9. A default system or overused face used as the display voice without a decision.
10. Wrong surface: the composition does not match the surface class (a hero on an Operate surface).

Also watch for: the same rounded card with a drop shadow as the container for everything, zero-offset coloured glow used as a shadow, emoji as structure, a generic stock-photo or placeholder hero, "Get started" and "Learn more" as the only actions, a palette that anyone could guess from the product category alone (cream ground with serif and terracotta accent; near-black with one neon accent; hairline broadsheet with italic serif and tiny mono labels). Light or dark should follow the use scene (who, where, under what light), not the category.

Tells 3, 8 and 10 are composition problems: the fix is re-layout, not recolour. Tells 1, 2 and 9 are palette and type problems. Tells 4-7 are decoration: remove it and let scale, weight and spacing carry the hierarchy.

## 6. Robustness cases

- Text: a 47-character name, a 300-character description, a word with no break points, right-to-left text if the product supports it.
- Data: zero items, one item, a very large list, a missing image, a slow request (delay the main request by 3 s), a failed request.
- Input: invalid formats, pasted content with surrounding spaces, maximum length.
- Permissions: a control the current role cannot use (disabled with reason, or hidden).

## 7. Cross-page consistency (full depth)

Navigation, footer, button styles, spacing rhythm and tone match across pages; the same component looks the same everywhere it appears.
