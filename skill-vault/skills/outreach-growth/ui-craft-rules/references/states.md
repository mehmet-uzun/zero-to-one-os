# States and edge cases

Generated UI styles two states (default and hover) and one dataset (the demo's "3 items"). Real interfaces break in the other states and at the edges of real data. Design the full matrix at three granularities: page, region and field. The words inside these states (error text, empty-state copy, button labels) belong to `ux-microcopy-plain-language`; their structure belongs here.

## Eight interactive states

Every production interactive element ships all eight; if one is missing, the element is not finished.

| State | When | Treatment |
|---|---|---|
| Default | at rest | base styling |
| Hover | pointer over, only inside `@media (hover: hover)` so touch users do not get stuck states | small shift: background or colour, never layout |
| Focus | keyboard or programmatic focus | `:focus-visible` ring, shown instantly, never animated (`accessibility.md`) |
| Active | during press | pressed-in treatment (press scale values in `ui-motion`) |
| Disabled | not available | native `disabled` or a deliberate `aria-disabled` (`accessibility.md`), reduced emphasis plus `cursor: not-allowed`, and a reason nearby |
| Loading | processing | inline progress that keeps the label readable ("Save" plus spinner) |
| Error | failed | message plus icon, `aria-invalid` on fields, never colour alone |
| Success | completed | quiet confirmation; success does not need a celebration unless it was hard |

### Input fields without layout shift

- Border width is constant across every state; state changes go to `background-color`, `outline` or `box-shadow`, never `border-width`, `padding` or `height`.
- Reserve the focus slot: `outline: 2px solid transparent; outline-offset: 1px` at rest, so the ring appears without geometry change.
- Hover shifts the background a few percent, not the border; focus shows the outline; typing adds no extra state; filled looks like default; error swaps the border colour and replaces helper text with the error (never both, so nothing jumps); validating shows an inline spinner while the field stays editable.
- Input height equals adjacent button height (44 px is the touch floor); vertical padding is `(height - line-height) / 2`.
- Reserve a right-edge slot (about 24 px) for clear buttons, error glyphs or spinners so icons never reflow the text.
- The helper line keeps a one-line minimum height (`min-height: 1lh`) so an error does not push the page down.
- Textareas `resize: vertical` with a sensible `min-height`; a custom select only if native keyboard and screen-reader behaviour is fully replicated; checkboxes and radios via `accent-color` unless the design demands custom; a switch is a checkbox with the same contract; slider focus goes on the thumb, whose hit area is at least 44 px.

### State preview page

For each new interactive component, render one throwaway preview page that shows all eight states stacked and labelled, so they are verified together. Give the component's CSS a forced-state class next to each pseudo-class:

```css
.btn:hover, .btn.is-hover { background: var(--color-surface-hover); }
.btn:focus-visible, .btn.is-focus { outline: 2px solid var(--color-focus); outline-offset: 2px; }
.btn:active, .btn.is-active { background: var(--color-surface-pressed); }
```

```html
<button class="btn">Save</button>
<button class="btn is-hover">Save</button>
<button class="btn is-focus">Save</button>
<button class="btn is-active">Save</button>
<button class="btn" disabled>Save</button>
<button class="btn" data-state="loading" aria-busy="true">Save</button>
<button class="btn" data-state="error">Save</button>
<button class="btn" data-state="success">Saved</button>
```

The preview is not production code; delete it after review. Data regions get the same treatment with their four states.

## Data regions

Design ideal, loading, empty and error together for every region that loads data.

**Loading thresholds**

- Under 1 s: show nothing; a skeleton that flashes and vanishes is worse than a beat of stillness.
- 1 to 10 s for a page or region: a skeleton that mirrors the real layout shape (the rows and fields it will become), reserving their real dimensions so nothing shifts; never a frame-only grey box or a spinner for structured content. Inline spinners are for in-button state.
- Over 10 s or unknown length (uploads, exports, deploys): a determinate progress bar; for multi-minute work let the user leave and notify on completion.
- Background refresh of data already on screen: keep it visible with a subtle indicator; never re-blank cached content.

**Three empty states, never one component reused**

1. **First run:** what this place is in one line, plus the single first action; the action creates value in three steps or fewer.
2. **Filtered or searched to nothing:** name the query and offer a clear-filters action; the data exists, the filter is the cause.
3. **Zero as a win:** inbox zero, no alerts; positive, no guilt action.

Tiny tiles and side panels may use a centred text-only empty state. Sample data is allowed only when clearly labelled and removable in one click.

**Errors are never empty states.** A load failure is an error state with a specific cause, the next action and an error code or ID for support, routed through one shared error component. "An error occurred" is not an error state.

**Partial, stale, offline**

- One failed widget fails in place with its own retry; it never blanks the whole page.
- Stale or cached data shows "last updated" and a non-blocking "couldn't refresh, showing data from <time>" notice on refresh failure.
- Offline: detect it, show a persistent non-modal banner, disable or queue mutations, reconcile on reconnect; never let a user type into a form that silently cannot save.
- An optimistic update must have a rollback path: restore the prior value and show a clear error if the write fails.

**Permission and plan states**

- Hide an action the user can never have; disable (with the reason on hover and focus) an action a role change would unlock; never show a dead control without explanation.
- Read-only mode renders values as static text with a clear read-only marker, not greyed-out inputs that look broken.
- A plan-locked feature is its own visible state with an upgrade path, not a disabled button.

## Field states, autosave and confirmation

- Async field validation is debounced and cancels superseded requests (an `AbortSignal`), so a slow old response cannot overwrite a newer result.
- Autosave per logical field group, triggered on blur and about 3 s after the last keystroke, showing "Saving" then "Saved <relative time>"; a failed autosave shows a persistent message with retry. Never autosave passwords, visibility or permission settings, or anything with financial impact: those need explicit confirmation.
- Reversible actions: skip the confirmation dialog, do it, and offer Undo. The Undo stays at least 5 to 10 s, pauses while hovered or focused, and is never the only recovery path: the item also stays recoverable from a trash, history or archive view (`accessibility.md`, timed content).
- Destructive or irreversible actions keep the confirmation; for high-consequence deletes, typing the resource name enables the destructive button (focus and dialog semantics in `accessibility.md`).
- Multi-step flows: the step indicator maps to the real steps, completed steps are clickable, branching flows show a map; reduce abandonment by cutting fields, not by adding steps.

## Truncation

Truncation is a scalpel, not a default.

- **Never truncate primary or identifying content:** titles, entity names, unique IDs, error and validation messages, page headers, button labels. Wrap them, give them more space, or use middle truncation that keeps both ends of paths and IDs.
- **Button labels:** size the button to its content with a minimum width; for long or translated labels wrap to at most two lines, then fix the copy; never "Save chang...". Icon-only buttons get a name and a tooltip.
- **Every truncation keeps a full-text path** reachable by keyboard and touch: focus as well as hover, an expandable inline view, or the detail view. A hover-only `title` is not a fallback.
- **Single line:** `overflow: hidden; text-overflow: ellipsis; white-space: nowrap;` plus `min-width: 0` on every flex ancestor up to the row (`layout.md`), or the CSS does nothing.
- **Multi-line clamp:** `display: -webkit-box; -webkit-line-clamp: N; -webkit-box-orient: vertical; overflow: hidden;` all four together; never put padding on the clamped element (move it to a wrapper).
- **Chrome overflow:** column headers wrap to two lines, then truncate with the full header available; breadcrumbs keep the first and last items and collapse the middle into a menu; toolbars and tab bars use priority-plus overflow (a declared priority order, a minimum visible count, the rest in "More").
- Long free text gets "Show more"; long lists get "Load more" or pagination.

## Content edge cases

To prove these hold, run the worst-case data stress test ([worst-case-data.md](worst-case-data.md)): realistic extreme values behind a dev-only toggle, with the failure signatures and fixes.

- **0, 1 and N:** every count is formatted through a plural-aware formatter (some languages have six plural forms), never string concatenation; the zero case usually routes to an empty state rather than "0 items" in a full layout.
- **Large numbers:** abbreviate for scanning (1.2k, 3.4M) with the exact value reachable on hover, focus and in the detail view; never abbreviate a number the user acts on precisely (an invoice total, a balance); locale-aware grouping and decimal separators; tabular numerals in compared columns; unambiguous dates (never `01/02/2025` without locale formatting).
- **Missing data:** a null field renders a consistent quiet placeholder ("Not set", "-") distinct from an empty string and from zero. Decide per field whether null means "not set yet" (invite input), "not applicable" (explain briefly) or "hidden by permission"; three placeholders, never one blank that reads as a render bug.
- **Long unbroken tokens** (URLs, hashes, paths): middle truncation or `overflow-wrap: anywhere`; never let one blow out its column.

## Layering

- **One tiered z-index scale defined once as tokens,** with wide gaps, for example: base 0, sticky 100, dropdown 1000, sticky header 1050, overlay or drawer 1100, modal 1200, popover 1300, toast 1400, tooltip 1500. Change a value against the whole scale, never in isolation; `9999` is a tell.
- **Stacking-context triggers** to enumerate before debugging a layering bug: `position: fixed` or `sticky` with a z-index, `opacity` below 1, `transform`, `filter` or `will-change` naming such a property, `contain`, `container-type`, `isolation: isolate`, top-layer elements.
- Nested stacking contexts are atomic: a huge z-index deep inside cannot out-rank a shallow ancestor's sibling; fix the ancestor context.
- Overlays layer by open order (the last opened wins). Prefer the platform top layer: `<dialog>` for modals, the `popover` attribute for menus and popovers (light dismiss, Escape and stacking for free), CSS anchor positioning where available with a `position: fixed` plus measured fallback. Never put a dropdown inside an `overflow: hidden` container without an escape; flip it near viewport edges.
- Toasts: about 5 s by default, paused on hover and focus, dismissible, swipe threshold around 50 px; never a destructive confirmation inside a toast.

## AI output states

Products that show generated content add states of their own:

- Stream results progressively; never a blank region while generating.
- Skeletons shaped like the expected output (paragraph lines for text, cards for structured data); 5 to 30 s waits get named progress phases ("Searching", "Writing") rather than a bare spinner.
- Label generated content as generated and give it an edit path; treat it as a draft, never final.
- Offer refinement without restarting (presets for length or tone, acting on a selection) and show uncertainty when confidence is low.
- Add a review step before high-stakes actions taken on generated content (sending, publishing, paying).
