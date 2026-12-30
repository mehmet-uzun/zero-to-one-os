# Accessibility

Accessibility is the floor of interface craft, and most of it is free when you use the platform. Walk the interface as a keyboard-only user first (every flow must complete without a mouse), then as a screen-reader user (does each control announce a name, a role and its state?). When unsure, prefer the platform default over a custom rebuild and remove ARIA rather than add it. Contrast measurement lives in `color.md`, text sizing in `typography.md`, motion preferences in `ui-motion`.

## Semantics and ARIA

The rules of ARIA:

1. If a native element with the semantics and behaviour exists, use it.
2. Do not change native semantics unless you must.
3. Every interactive ARIA control is keyboard-operable; a role promises the full keyboard model, states and behaviour.
4. Never put `role="presentation"` or `aria-hidden="true"` on a focusable element or its ancestor.
5. Every interactive element has an accessible name.

| Element | Use for | Why |
|---|---|---|
| `<a href>` | anything that goes somewhere or changes the URL | Cmd/Ctrl/middle-click, copy link, Enter activation |
| `<button>` | actions: submit, toggle, open, delete | focus, Enter and Space, form semantics |
| `<div onclick>` | nothing | no role, no focus, no keyboard |

If it looks clickable it must be clickable, and anything clickable must be a real control; a "button" that navigates is a styled link. The full polyfill for a non-native button is `role="button"`, `tabindex="0"` and Enter plus Space handlers, which is why the native element is always less code.

**Landmarks and headings:** one visible primary `<main>`; `<header>`, `<nav>`, `<aside>`, `<footer>`; several landmarks of one type get distinguishing labels (`<nav aria-label="Primary">`). Headings describe their sections and form a coherent outline; one page-level `<h1>` with nested levels is the recommended default. Pick heading elements by structure and size them with CSS. `<title>` is most specific first: `Billing · Settings · Acme`. When repeated navigation precedes the main content, a "Skip to content" link is the first focusable element; anchored headings get `scroll-margin-top`.

**Accessible names:** precedence `aria-labelledby` > `aria-label` > native label (`<label>`, text content, `alt`) > `title`. Prefer visible text. Icon-only buttons get `aria-label` with the icon `aria-hidden="true"`. The visible label must appear inside the accessible name (a button showing "Send" with `aria-label="Submit message"` breaks voice control). `aria-label` on a plain `<div>` or `<span>` is ignored; `aria-labelledby` pointing at a missing ID silently produces nothing. `role="menu"` is for application menus, not site navigation. Add `translate="no"` to brand names, code tokens and identifiers.

**Disabled states:** native `disabled` removes the control from the tab order, suppresses activation, applies `:disabled` and excludes it from submission; use it when a native control is genuinely unavailable. `aria-disabled="true"` only announces the state: use it when keeping the control discoverable in the tab order is intentional (menu and tab items), then block pointer, keyboard and form behaviour in code, style the state explicitly (including forced colours) and explain nearby why it is unavailable. Never set both on one element. Disabled controls are exempt from contrast minimums but should stay legible.

## Focus and keyboard

- Style `:focus-visible`, not bare `:focus`. Prefer the browser's indicator, adding only `outline-offset: 2px`. A custom ring uses a project focus token, at least a 2 px solid perimeter, and is checked against every colour it crosses (component fills, page surfaces, images, hover and selected states); `currentColor` is acceptable only after that check. In `forced-colors: active`, keep system colours (`Highlight`); never freeze authored colours with `forced-color-adjust: none` unless the control stays perceivable. Never animate the ring's appearance.
- `:focus-within` lights up a wrapper (a search box with an icon inside the border).
- `tabindex="0"` joins the tab order (custom controls only), `tabindex="-1"` allows programmatic focus (headings you move focus to, dialogs, roving members); positive values never, fix the DOM order instead.
- Composite widgets (tabs, menus, toolbars, radio groups, listboxes) are one tab stop with roving tabindex: the active item is `0`, the rest `-1`, arrow keys move both focus and the `0`.

| Widget | Keys |
|---|---|
| Dialog | Tab and Shift+Tab cycle inside; Escape closes |
| Tabs | arrows move (wrapping); Home/End first/last; Tab exits to the panel; automatic activation when panels render instantly, manual (Enter/Space) when switching is expensive |
| Menu button | Enter, Space or ArrowDown opens and focuses the first item; ArrowUp opens on the last; Escape closes and refocuses the button |
| Disclosure, accordion | header is a `<button aria-expanded>`; Enter and Space toggle |
| Combobox | ArrowDown opens or moves into the list; Enter accepts; Escape closes and returns to the input; typing filters |
| Listbox, radio group | arrows move selection; one tab stop for the group |
| Data grid (custom) | one cell `tabindex="0"`; arrows move with clamping at edges; Home/End within the row; Ctrl+Home/End to the first/last cell; Page Up/Down in scrollable grids |

Escape dismisses whatever opened last (tooltip, then menu, then dialog). Enter submits the focused input's form; in a `<textarea>` Cmd/Ctrl+Enter submits.

**Dialogs:** prefer native `<dialog>` with `showModal()` (trap, inert background and Escape for free). A custom overlay needs `role="dialog"`, `aria-modal="true"`, an accessible name via `aria-labelledby`, `inert` on the background, focus moved to the first focusable element on open (the least destructive action for destructive confirmations, which use `role="alertdialog"` and `aria-describedby` on the warning), focus returned to the trigger on close (or the nearest logical container if the trigger is gone), and `overscroll-behavior: contain`. Title and description are never omitted, even when visually hidden. Overlay click closes only non-destructive dialogs.

**Single-page route changes:** update `document.title`, move focus to the new view's `<h1>` (with `tabindex="-1"`) or `<main>`, restore scroll on back/forward and go to the top on forward navigation.

## Forms

- Every control has `<label for>` or a wrapping `<label>`; label and control share one hit target with no dead zone. Required fields use native `required` plus a visible indicator explained once per form. Labels sit above inputs by default (fastest to scan, best for translation and mobile).
- A placeholder only shows the expected format (`name@example.com`) in addition to a label.
- `autocomplete` with a meaningful name is required for fields about the user: `name`, `given-name`, `family-name`, `email`, `tel`, `street-address`, `postal-code`, `country`, `cc-number`, `cc-exp`, `cc-csc`, `username`, `current-password`, `new-password`, `one-time-code`; prefix sections (`shipping street-address`).
- Keyboard type: `type="email|url|tel"`; OTP, PIN and card numbers `type="text" inputmode="numeric"`; money `inputmode="decimal"`; true quantities `type="number"`. `spellcheck="false"` on emails, codes and usernames.
- Never block paste; stay compatible with password managers (real `<form>`, real inputs).
- Validation: let incomplete forms submit so validation can surface; validate on submit and on blur for touched fields, not on every keystroke (live positive helpers like password strength are the exception). On failure: `aria-invalid="true"` on each failing field, `aria-describedby` to its inline error, an error summary at the top for long forms, focus on the first invalid field. Errors render next to the field with text or an icon, never a red border alone. Accept free text and validate after; trim before validating.
- Submit stays enabled until the request starts, then shows progress while keeping its label ("Save" plus spinner). Never make a disabled submit the only signal on a form of five or more fields. Preserve input after a failed submit; warn on unsaved changes before navigation; a re-render never loses typed input or focus.

## Screen readers

- Visually hidden text uses the `.sr-only` pattern (absolute, 1x1 px, `clip-path: inset(50%)`, `white-space: nowrap`); never `display: none` or `visibility: hidden` for content that must be announced.
- Choosing how to announce a change, first match wins: (1) focus moves there anyway (opened dialog, first invalid field); (2) tied to a control (field error, character count): `aria-describedby`; (3) non-urgent and not tied to a control (toast, "Saved", result count, loading): a polite `role="status"` region; (4) urgent and not tied to a control (form-level failure, session expiring): `role="alert"`.
- Render the status region empty from the start and change its text later; regions inserted together with their content are announced inconsistently. Default to polite; overusing `assertive` is the most common mistake. Keep messages short. Do not move focus to a toast.
- Loading: `aria-busy="true"` on the updating region, a polite "Loading", then the outcome ("Loaded, 12 results").
- Alt text by purpose: decorative or redundant `alt=""`; informative describes the meaning; functional describes the action (`alt="Search"`, not "magnifying glass"); images of text carry the exact text; charts get a short `alt` plus the data nearby. A missing `alt` is worse than an empty one.
- SVG: decorative `aria-hidden="true" focusable="false"`; meaningful inline SVG `role="img"` with `aria-label` or a `<title>`.
- Prerecorded video needs captions, audio needs a transcript; never autoplay with sound.

## Hit areas

| Standard | Minimum |
|---|---|
| WCAG 2.5.8 (AA) | 24x24 CSS px, or a defined exception |
| WCAG 2.5.5 (AAA) | 44x44 CSS px |
| Touch platform guidance | 44x44 pt to 48x48 dp |

- Smaller targets are not automatically failures: check the spacing exception (a 24 px circle centred on each undersized target must not intersect another target or circle; 20 px targets need about a 4 px gap), the equivalent-control, inline, user-agent and essential exceptions.
- The visible element can stay small; extend the hit area with a pseudo-element on the wrapping `<label>` or `<button>` (replaced elements like `<input>` do not render pseudo-elements reliably), or give the box real `min-width`/`min-height` when it can afford it.
- Expanded hit areas never overlap; shrink the pseudo-element until they do not.
- `touch-action: manipulation` on interactive elements; set `-webkit-tap-highlight-color` to match the design.

## Zoom, reflow and timed content

- All content and functions survive 200 % text zoom (WCAG 1.4.4); never `user-scalable=no` or `maximum-scale=1`.
- At 320 CSS px width the page works with vertical scrolling only (WCAG 1.4.10); genuinely two-dimensional content (tables, maps, code) scrolls inside its own container.
- Fixed heights break under zoom: `min-height` on anything with text.
- Match the codebase's units; where you choose, `rem` for font sizes, text-container max widths, breakpoints and spacing that should scale with text, `px` for borders, focus outlines and shadows.
- Anything that moves, blinks or auto-updates for more than 5 s has a visible pause control (WCAG 2.2.2), muted looping hero video included. Auto-dismissing toasts only for low-stakes confirmations, 5 s minimum, paused on hover and focus; anything with an action, an error or needed information stays until dismissed, and an undo is never only inside a vanishing toast.

## WCAG 2.2 additions to check

- **Focus not obscured (2.4.11):** a focused element is never fully hidden by sticky headers, cookie banners or chat widgets; tab through while scrolled.
- **Dragging movements (2.5.7):** every drag interaction (reorder, resize, swipe) has a non-drag alternative (buttons, inputs).
- **Redundant entry (3.3.7):** information entered earlier in a multi-step flow is pre-filled later, never re-asked.
- **Accessible authentication (3.3.8):** no cognitive-function test without an alternative; paste and password managers work.
