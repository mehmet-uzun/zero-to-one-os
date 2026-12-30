# Product surfaces: dashboards, tables, forms, settings, app shells

Marketing UI lives on the first impression; product UI lives on the hundredth use, under real data, by someone doing a job. The failure mode is not a templated aesthetic but a prototype that dies on contact with real data. State handling, truncation, layering and forms at code level belong to `ui-craft-rules`; this file covers the direction-level decisions.

## Product read

1. **Surface type**, usually a composition of two or three: index/table, detail/record, dashboard/overview, form/settings, multi-step flow, console/observability, feed/messaging.
2. **Data shape and volume:** rows at the 95th percentile, row width, ragged or uniform cells, live or static, which fields can be empty, null or very long.
3. **Density need:** expert daily driver (compact, keyboard-first) or occasional consumer (comfortable, forgiving).
4. **Consequence:** informational, reversible, or destructive/irreversible/financial.
5. **Roles and plans:** read-only viewers, permission-gated actions, plan-locked features. Design these states now, not after the happy path.
6. **Existing system:** product UI is almost never greenfield. Match the host design system before importing taste.

State the product read in one line (see `direction.md`), set the three product dials, and ask at most one question, almost always about data volume or consequence.

## Rows, not cards

The fastest way to make a product screen look generated is to wrap every record in a card with a badge. Records the user scans, filters, sorts or selects belong in rows (a table for columnar data, a list for single-line items), edge to edge, with dividers and 32 to 40 px row height. A card is a widget container (KPI tile, chart panel, settings group, gallery entry), never a list-item wrapper.

| Archetype | Container policy |
|---|---|
| Tracker or work tool (issues, tickets, CRM) | rows only, grouped edge-to-edge lists |
| Console or observability | card grid for dashboard widgets, tables for everything else |
| Messaging or feed | rows and bubbles, no cards in the stream |
| Media or gallery | card grid, dense metadata rows in the detail view |
| Settings or forms | form sections; a card only to fence the danger zone or billing |

Banned: a card per list item, stacked full-width cards as page structure, nested cards, badges as decoration.

## Frame first

Budget the frame in pixels before writing content. Content-first layout (write sections, wrap each in a card) produces a padded scroll column that reads as a prototype.

| Region | Budget |
|---|---|
| Side navigation | 240-280 px |
| Icon rail (collapsed navigation) | 64-72 px |
| Detail or inspector panel | 340-420 px, resizable 320-480 |
| Filter or facet rail | 220-260 px |
| Row height | 32 compact, 40 standard, 48 comfortable |
| Header or top bar | 48-64 px |

Landmarks are distinct and never conflated: **Header** (full width, top), **Content** (primary, flexes), **Pane** (beside content, content-height, for an inspector), **Sidebar** (full-height navigation), **Footer** (status bar, pagination context).

Canonical layouts:

- **List-detail:** list on the leading side, selected record on the trailing side; below about 1024 px the detail overlays or becomes its own route.
- **Supporting pane:** primary content about two thirds, supporting pane one third.
- **Master-detail with inspector:** selecting a row opens a fixed-width resizable inspector instead of navigating away; it overlays below about 1024 px instead of compressing content.
- **Feed:** one scrolling stream of rows or bubbles.

Declare the responsive contract per region before filling it: which regions collapse, overlay or drop at which width. Navigation collapses to an icon rail or off-canvas, never shrinks in place.

Shell chrome marketing pages never have: a workspace switcher (a dropdown, not a modal, with search once there are eight or more workspaces), a command palette for keyboard-first tools, and a background-job tray with determinate progress, cancel, and a result link for long-running work.

## House system first

- Find what the host system actually ships (its documentation, CLI or type definitions) before writing UI: app shell, layout and panel pair, table with sort/select/pagination, sticky or frozen columns, toolbar and filter components, list and item, empty state, status indicator.
- Start from the closest page template it ships, then read the real props of every component used. Never invent props.
- Use the system's layout components instead of raw `<div>` so spacing stays on its scale; tokens for every value.
- Badges are for counts and enumerated states; status goes on a status indicator.
- One design system per app; never mix two systems in one tree.

## Data table contract

Depth depends on the data complexity dial.

- **Scroll ownership and sticky header:** one wrapper owns both axes with a bounded height; the page never scrolls sideways; the header is sticky inside that wrapper (mechanics in `ui-craft-rules`).
- **Frozen columns:** sticky with an explicit offset, a z-index above the scrolling body, a solid background token that also covers hover and selected states, and an inset shadow divider instead of a border. Inside a design system, use its sticky-column hook.
- **Virtualization** past roughly 100 to 200 rows: an outer viewport-height scroller and an inner full-height spacer; never size the table element to the virtual height.
- **Pagination vs infinite scroll:** paginate past about 50 items and always for search, comparison and "find this record" tasks; infinite scroll only for homogeneous exploratory feeds, with history state so Back restores position; "Load more" for finite but long lists.
- **Selection:** shift-click ranges, "select all N" distinguished from "select all on this page", selected IDs persisted across pages, sorting and filtering, a running "N selected" count.
- **Bulk toolbar:** at most five visible primary actions, the rest in an overflow menu; per-row actions disabled while a bulk operation runs.
- **Search and filter** are separate controls; active filters appear as removable chips with "Clear all".
- **Cells:** numbers right-aligned with tabular numerals; identifying cells never truncated.

## Density and motion

- Density is a mode, not a zoom: offer the presets the density dial calls for as a real switch that swaps row-height and padding tokens.
- Motion in product UI is feedback only: state transitions, focus movement, a row entering or leaving. No decorative scroll animation, marquees or parallax.
- One theme locked at the shell root; frozen-column backgrounds and overlays are theme tokens and are tested in both themes.

## Product tells

Card soup; a fixed-width table that scrolls the page sideways; truncated button labels; truncated identifying content with a hover-only tooltip; a disabled submit as the only validation on a form of five or more fields; one generic empty state for first run, filtered-empty and failure; "An error occurred" with no cause, action or code; a skeleton that never resolves; re-blanking cached data on refresh; transparent frozen columns; ad-hoc `z-index: 9999`; fixed-width badges and tabs that clip under translation; badges as decoration; fake step labels ("Stage 1"); placeholder data that cannot be told from real data.

## Redesigning a dense screen

Audit correctness before style, in this order: scroll ownership, truncation of primary content, missing state differentiation, frozen-column bleed-through, layering and stacking contexts, missing translation headroom, keyboard and accessibility gaps. Fix those first, then apply density, token and visual polish. Keep the host design system; swapping systems is not a redesign.
