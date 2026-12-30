# Redesign audit checklist

Work through the areas in order on the rendered pages. Each row is a tell (what generic or unfinished looks like), the fix, and how to check it. `scan:` names a `redesign_scan.py` rule, `preflight:` a `page_preflight.py` rule; everything else needs eyes on a screenshot.

## 1. Typography

| Tell | Fix | Check |
|---|---|---|
| Browser default or the usual default sans everywhere | One family with character, or a display face for headings and a text face for body; keep fallbacks | scan: `default-font` |
| Headings no bigger or heavier than body | Larger display size, slightly tighter tracking and line height on big headings | screenshot |
| Paragraphs run edge to edge | Measure about 60-70 characters (`max-width: 65ch`), body line height about 1.5 | screenshot at 1440 |
| Only 400 and 700 weights | Add a 500 or 600 step for quiet hierarchy | scan: `weights-400-700-only` |
| Figures in tables or prices jump in width | `font-variant-numeric: tabular-nums` | screenshot of data rows |
| Uppercase labels and Title Case headings everywhere | Sentence case; reserve caps for short labels with positive tracking | scan: `title-case-heading` |
| One word alone on the last line of a heading | `text-wrap: balance` on headings, `pretty` on short paragraphs | screenshot at 375 |

## 2. Color and surfaces

| Tell | Fix | Check |
|---|---|---|
| Pure black page or section background | Off-black or a dark tinted with the brand hue | scan: `pure-black-bg` |
| Several competing accents, oversaturated accent | One accent; lower saturation so it sits with the neutrals | screenshot, list of color tokens |
| Warm and cool grays mixed | One gray family tinted with one hue | token list |
| Purple-to-blue gradient as the main look | Neutral base and one considered accent | scan: `ai-gradient` |
| Gray-black shadows on colored surfaces | Shadows tinted toward the surface hue, one light direction | screenshot |
| One dark section dropped into a light page (or the reverse) | Commit to one mode, or use a shade of the same palette for contrast | full-page screenshot |
| Flat, empty sections | Real imagery, a subtle pattern or tone change, or more whitespace; not decoration for its own sake | screenshot |

## 3. Layout

| Tell | Fix | Check |
|---|---|---|
| Everything centered and symmetric | Left-aligned headings over content, offset or asymmetric grids where content allows | screenshot |
| Three equal feature cards as the default row | Zig-zag, 2+1, list with visuals, or keep three only when they are true peers | scan: `equal-three-columns` |
| Full-height sections with `100vh` | `min-height: 100dvh` | scan: `vh-unit`, preflight: `viewport-height` |
| No max-width container on wide screens | Container about 1200-1440 px with side gutters | screenshot at 1920 |
| Same radius on everything | Smaller radius inside, larger on containers (inner = outer minus padding) | screenshot |
| Identical top and bottom section padding that looks bottom-light | Adjust optically, usually a bit more at the bottom | screenshot |
| Card CTAs at random heights, pricing feature lists starting at different heights | Pin CTAs to the card bottom, align shared rows across columns | screenshot |
| Mathematically centered icons or play glyphs that look off | 1-2 px optical nudge | zoomed screenshot |
| Dense marketing page | More space between groups than inside them | screenshot |
| Collapsing sidebar that disappears or becomes unlabeled icons | Keep labels by default; optional icon rail about 56-72 px with tooltips, drawer below tablet width | screenshot at 768 and 1440 |

## 4. Interactivity and states

| Tell | Fix | Check |
|---|---|---|
| No hover or pressed feedback | Background or position shift on hover, slight press offset or scale, 150-300 ms | manual hover |
| Focus ring removed | Visible `:focus-visible` ring with enough contrast | preflight: `focus-removed`, keyboard pass |
| Spinner as the only loading state | Skeletons shaped like the content | throttled reload |
| Empty lists or dashboards show nothing | Composed empty state: what it is, what to do next | empty account |
| Errors via `alert()` or nowhere | Inline messages next to the field or region | scan: `window-alert` |
| Links to `#` | Real destination or a visibly disabled control | scan: `dead-link` |
| No current-page indicator in navigation | Distinct active style plus `aria-current="page"` | screenshot |
| Icon-only navigation without names | Text label in the DOM (visually hidden if needed), tooltip on hover and focus, targets at least 44 x 44 px | accessibility tree |
| Animating `top`, `left`, `width`, `height` | `transform` and `opacity` only | scan: `animated-layout-property` |

## 5. Content

| Tell | Fix | Check |
|---|---|---|
| Latin placeholder text | Real draft copy from the owner | scan: `lorem-ipsum` (FAIL) |
| Placeholder people and companies | Real names with permission, or remove the block | scan: `placeholder-name` |
| Generic marketing verbs and buzzwords | Say what the product does for whom | scan: `ai-cliche-copy` |
| "Oops" errors, exclamation marks on success | Plain statement of what happened and what to do | scan: `oops-copy` |
| Passive, vague error copy | Active voice, named cause, next step | read the copy |
| Same date on every post, same avatar for every person | Real dates and distinct images | screenshot |

Never fabricate testimonials, statistics or client logos for a real site. Wording beyond removing placeholders goes through the owner (or `ux-microcopy-plain-language`).

## 6. Component patterns

| Tell | Fix |
|---|---|
| Every card is border + shadow + white | Cards only where elevation means something; otherwise spacing or a tone change |
| Always one filled and one ghost button | Add a text-link tier; one primary action per view |
| Pill badges for "New" and "Beta" everywhere | Plain labels or square tags, used sparingly |
| Accordion FAQ by default | Two-column list or inline disclosure when answers are short |
| Three-card testimonial carousel with dots | One strong quote, a static grid, or real embedded posts |
| Pricing tiers that differ only by height | Emphasize the recommended tier with color and content, not size |
| Modals for every small action | Inline edit, slide-over panel or expanding row |
| Sun and moon toggle as the only theme control | Follow the system setting; put the override in settings or a menu |
| Four-column footer link farm | Main paths and required legal links only |

## 7. Icons and imagery

| Tell | Fix |
|---|---|
| Default icon set with clichéd metaphors (rocket for launch, shield for security) | A less expected metaphor or a different, consistent set |
| Mixed stroke widths | One stroke weight across the set |
| Missing favicon | Branded icon (scan: `missing-favicon`) |
| Stock "diverse team" photos | Real photos or one consistent illustration style |

## 8. Code quality

| Tell | Fix |
|---|---|
| `div` soup | `header`, `nav`, `main`, `section`, `article`, `aside`, `footer` |
| Inline styles next to classes | Move into the styling system |
| Fixed pixel widths on layout | Relative units and `max-width` |
| Images without meaningful alt | Describe content; `alt=""` only for decoration (preflight: `img-alt`) |
| `z-index: 9999` | A named z-index scale (scan: `z-index-extreme`) |
| Commented-out code and debug output | Remove before shipping |
| Imports that are not in the dependency file | Check the file; remove or add deliberately |
| Collapsed navigation hidden with `aria-hidden` only | Use `inert`, `hidden` or `display: none` for inactive content; keep the toggle reachable |

## 9. Omissions

Missing description meta, social preview image, favicon and skip link are scanned (`missing-*`). Check by hand: privacy and terms links, a way back from every page, a designed 404, client-side form validation, and whether a consent banner is legally required (the owner decides).

## Upgrade techniques and their cost

Use at most one or two per page, only where they serve the content.

| Technique | Cost to check |
|---|---|
| Staggered entry (short delays, small upward move plus fade) | Respect reduced motion; never delay the main content |
| Spring easing on interactive elements | Keep feedback under about 300 ms |
| Scroll-driven reveals, sticky stacking sections, split scroll | Scroll performance on low-end phones; content readable without the effect |
| Variable font weight or width on interaction | Font file size |
| Grain or noise overlay (fixed, `pointer-events: none`) | Paint cost on large screens, text contrast |
| Glass surfaces with an inner border and inner shadow | Text contrast against the busiest background behind it |
| Cursor-following border highlight | Pointer devices only; no information carried by it alone |
| Tinted, colored shadows | One light direction across the page |
