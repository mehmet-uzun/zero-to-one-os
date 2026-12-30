# Direction: brief, surface, dials, commit sheet

Everything in Mode A before code is written. The aim is to make real decisions on paper so that defaults cannot make them for you.

## Brief vocabulary

Map free-form requests ("clean, minimal, dark, no flashy animation") onto eight closed dimensions before deciding anything. Resolve each dimension independently; when a phrase maps to several dimensions, set each one.

| # | Dimension | Typical values |
|---|---|---|
| 1 | Palette posture | light, dark, mid-tone, drenched in one hue |
| 2 | Accent | none, one committed hue, semantic set only |
| 3 | Body type | sans, serif, mono-for-data, system stack (only when asked) |
| 4 | Display type | same as body, contrasting serif, contrasting sans, mono |
| 5 | Layout model | single column, two column, asymmetric, grid-disciplined, editorial |
| 6 | Mood | restrained, playful, editorial, utilitarian, brutalist, luxurious |
| 7 | Density | airy, balanced, compact |
| 8 | Exclusions | no motion, no gradients, no stock photos, no carousel |

Rules:

- A value that does not map to the vocabulary gets a question, never a guess ("I don't recognise 'ocean energy' as a palette posture: closer to a cool light palette or a drenched blue?").
- After resolving, list every dimension that fell back to a default and the reason it did. Silent assumptions propagate into the final design.
- The defaults themselves are not neutral. A default that lands on a cluster from `anti-defaults.md` still goes through the revision pass.

## Success modes

The mode names what success looks like for the visitor on this surface. Pick it from the requested surface, not the product: a developer tool's landing page is Persuade, a fashion house's documentation is Read.

| Mode | Visitor | Priorities |
|---|---|---|
| Persuade | decides and acts | earn attention and the one action; real imagery when the brief needs it |
| Operate | completes a task | scanability, consistency, native expectations, the real usage scene; brand lives in precise details |
| Read | understands something | structure for comprehension, then make reading worth staying for |
| Experience | is inside the work | the artifact leads from the first viewport; the interface recedes |

## Seven surface archetypes

Most generic UI is compositional, not cosmetic: a centred hero plus three equal cards reached for on every surface, then decorated. Commit to one archetype before choosing any colour.

| Archetype | The user is | Composition |
|---|---|---|
| Monitor | watching state change (dashboards, status, observability) | density, glanceable hierarchy, no marketing framing |
| Operate | acting on things (consoles, admin, queues, inboxes) | action affordances and selection state dominate |
| Compare | weighing options (pricing, plans, spec tables, search results) | aligned columns, parity of structure, one differentiator emphasised |
| Configure | setting things up (settings, forms, wizards, onboarding) | progressive disclosure, clear save and validation states, low decoration |
| Decide / Learn | being convinced or taught (landing pages, docs, marketing) | one idea lands per section; the only archetype where a hero is usually right |
| Explore | browsing an open space (galleries, maps, catalogues) | filters, result grids, zoom and peek |
| Command / Inspect | driving by keyboard or drilling into one object | speed and focus over breadth |

If a screen spans two archetypes, name the primary one and treat the other as secondary; never average them.

## Design read and dials

State one line before generating anything:

`Reading this as: <page kind> for <audience>, with a <vibe> language, leaning toward <design system or aesthetic family>.`

Product surfaces use the product read instead:

`Reading this as: a <surface type> for <user> at <density>, <data volume>, consequence <level>, built on <house system | tokens | none>.`

Then set three dials, each with a reason taken from the brief, never silently at baseline.

**Expressive surfaces (Persuade, Read, Experience)**, 1 to 10:

| Signal | Variance | Motion | Density |
|---|---|---|---|
| minimal, calm, editorial | 5-6 | 3-4 | 2-3 |
| premium consumer, luxury, brand | 7-8 | 5-7 | 3-4 |
| playful, experimental, agency | 9-10 | 8-10 | 3-4 |
| landing or portfolio, no other signal | 7-9 | 6-8 | 3-5 |
| trust-first, public sector, regulated, accessibility-critical | 3-4 | 2-3 | 4-5 |
| redesign, preserve | match existing | +1 | match existing |
| redesign, overhaul | +2 | +2 | match existing |

- Variance 1-3: symmetric grid, equal paddings. 4-7: offsets, mixed aspect ratios, left-aligned headers over centred data. 8-10: asymmetric grids and large empty zones. Above 4, every multi-column layout declares its single-column collapse below 768 px.
- Motion 1-3: hover and active states only. 4-7: purposeful entrances and state transitions. 8-10: scroll choreography. A dial that claims motion must ship working motion; if it cannot, drop the dial and ship a clean static page. Motion details belong to `ui-motion`.
- Density 1-3: generous section gaps. 4-7: standard app spacing. 8-10: tight paddings, rules instead of boxes, tabular numerals.

**Product surfaces (Operate)**, 1 to 3:

| Dial | 1 | 2 | 3 |
|---|---|---|---|
| Density | comfortable, consumer | standard | compact, expert daily driver |
| Data complexity | simple list | sortable, filterable, selectable table | enterprise grid (frozen columns, virtualization, live data) |
| Consequence | read only | reversible mutations | destructive, irreversible or financial |

Consequence drives confirmation defaults, autosave eligibility, error tone and how loud unsaved changes get. See `product-ui.md`.

## Commit sheet

Fill every field with a specific answer before code. "Modern, clean look" means the decision has not been made.

1. **Peak.** The one element a visitor would describe to a friend, in one sentence. If you cannot name it, you are not ready to build.
2. **Colour.** Primary as a value (OKLCH preferred) plus commitment tier: restrained (one accent plus neutrals), committed (one hue owns the page, neutrals derive from it), full palette (primary, secondary, semantic), drenched (colour is the main design tool). Add the background lightness as a number (target mean L) and one line on why the page lives at that level. "Dark because premium" is not a reason.
3. **Type.** Display and text faces on a contrast axis (serif with grotesque, geometric with humanist, mono with serif) and one line on why not the face you reach for on every project.
4. **Grid break.** The one concrete departure from the symmetric default: an overlap with a measured offset, an asymmetric split, a full-bleed interruption. Name it precisely.
5. **Motion budget.** How many scroll or entrance pattern families (three at most) and which ones; or "none" with the reason.
6. **Reflex check.** (a) What a generated design does for this category; (b) what a generated design that avoids (a) does, because the obvious opposite is also a default; (c) your deviation from both, argued from the brief.
7. **Own tics broken.** Two of your own recurring choices you will not repeat this time (near-black backgrounds, mono service labels in corners, amber or acid accents, the wordmark as the hero, glow standing in for lighting) and what replaces each.

This sheet is checked again during inspection.

## SAFE and RISK

Coherence alone looks generic. Present the proposal as:

```
AESTHETIC: <direction> - <one-line rationale>
DECORATION: minimal | intentional | expressive - <why it pairs>
LAYOUT: grid-disciplined | creative-editorial | hybrid - <why it fits the surface>
COLOR: restrained | committed | full palette | drenched + values - <rationale>
TYPOGRAPHY: display, body, label, mono roles - <why these faces>
SPACING: base unit + density - <rationale>
MOTION: minimal-functional | intentional | expressive - <rationale>

SAFE CHOICES (category baseline users expect)
- 2 or 3 decisions, each with the reason to play safe
RISKS (where the product gets its own face)
- at least 2: what it is, why it works, what it gains, what it costs
```

Coherence check after any override: brutalist or minimal with expressive motion, drenched colour with minimal decoration, editorial layout with dense data. Flag the mismatch, offer an alternative, accept the final choice and record it in the Decisions Log.

## Font verification

1. Name the audience's world (publication, notation, signage, object) and the success mode, and match its tone.
2. Shortlist up to three faces per role (display, body, label, mono). Apply role exclusions: faces that appear on every generated page are not the display voice of a surface that owns its look; several of them remain fine as body or UI text on an Operate or Read surface when the proposal says so.
3. Check each family's official listing or the local font files: exact name, required weights and styles, licence, loading URL or self-host path.
4. Specify the loading strategy (self-hosted `woff2`, `font-display: swap`, preload for the display face only).
5. Offline or unverifiable: describe roles, weights and proportions, mark the font `pending verification` in Known Gaps, keep working on palette and layout, defer any preview that depends on the face.

When the user names a face on any exclusion list, use it and state the trade-off once.

## Variety log

Consecutive generated surfaces drift back to the same shape unless the previous choices are visible. When no `DESIGN.md` locks the system, keep `.design/variety-log.json` at the project root (respect the project's `.gitignore` choice):

```json
[
  {"date": "YYYY-MM-DD", "surface": "pricing page", "macro_structure": "comparison grid",
   "paper_band": "light", "display_style": "roman serif", "accent_hue": "cool",
   "nav": "floating pill", "footer": "single statement", "brief": "one line"}
]
```

- Newest first, trimmed to 20 entries.
- Paper band: dark (L < 0.30), mid (0.30 to 0.85), light (> 0.85). Display style: italic serif, roman serif, geometric sans, grotesque, mono, condensed display, system. Accent hue: warm (10-60 degrees), cool (200-300), neutral (no chromatic accent), other.
- A new surface must not repeat the last entry's macro-structure, must differ from it on at least one of paper band, display style and accent hue, and must not reuse its nav or footer archetype.
- State the rotation before picking: "Last 3: comparison grid (light, roman serif, cool), long document (...). Picking a split hero this time; differs on display style and accent hue."
- With `DESIGN.md` present, the rule inverts: every page shares the system and the log is not used.

## Local candidate generator

The skill bundles a small searchable data set under `data/` (84 styles, 161 palettes with accessibility-tuned accents, 73 font pairings, 161 product-type reasoning rows with anti-patterns, 99 UX guidelines; MIT, see `data/NOTICE.md`) and a stdlib BM25 lookup. Its output is a candidate list, never a decision:

```bash
python3 "$SKILL_DIR/scripts/design_lookup.py" "fintech dashboard dense" --domain reasoning -n 3
python3 "$SKILL_DIR/scripts/design_lookup.py" "wellness booking calm" --domain color --json
```

Domains: `reasoning` (product type to pattern, style priority, colour and type mood, anti-patterns), `style`, `color`, `typography`, `ux`. The script only reads CSV and prints; it writes nothing. A different data directory can be passed with `--data-dir`.

- One dominant intent per query, 2 to 5 meaningful terms, one constraint (product, platform or interaction): `"fintech dashboard dense"`, not a paragraph.
- Verify the returned category and top result against the product before using it; palettes carry `Notes` about adjusted accents, check the contrast yourself with `design_md.py lint`.
- Exit code 1 and "No verified match": retry once with a narrower query or another domain. If the retry fails, say no verified match was found and label any general guidance as a fallback. Never present a zero-result search as data.
- Do not persist unverified output, and do not put private project data in queries.
- Product-type to style rows are suggestions, not dogma. Every candidate still passes the revision pass and the anti-default check; the data sets encode the category defaults this skill exists to question. The brief wins over any row.
- An external design-data tool that writes a master file plus page overrides is allowed only if you read an existing master first and never force-overwrite without explicit approval.
