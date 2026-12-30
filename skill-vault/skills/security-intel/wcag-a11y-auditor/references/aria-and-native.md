# ARIA hygiene, patterns and native platforms

## 1. Rules for remediation advice

1. Native first: `<button>` for actions, `<a href>` for navigation (it keeps middle-click and open-in-new-tab), `<input type="checkbox">` before `role="checkbox"`. No ARIA is better than wrong ARIA.
2. Remove before adding: redundant roles (`role="button"` on `<button>`, `role="navigation"` on `<nav>`) and ARIA that contradicts native semantics come out.
3. Every interactive element has an accessible name; the visible label text is part of that name.
4. `aria-labelledby`, `aria-describedby`, `aria-controls` and `aria-errormessage` point at ids that exist once in the rendered document.
5. `aria-hidden="true"` never sits on a focusable element or on a container with focusable descendants; use `inert` for hidden regions such as the page behind a modal.
6. Each role carries its required properties and states (checkbox: `aria-checked`; tab: `aria-selected` plus `aria-controls`; tabpanel: `aria-labelledby`; slider: `aria-valuenow`, `aria-valuemin`, `aria-valuemax`), and states change with the UI.
7. `disabled` when a native control is unavailable; `aria-disabled="true"` only when it must stay focusable or discoverable, and then pointer, keyboard and form behaviour are blocked in code and styled explicitly.
8. Only `tabindex="0"` and `tabindex="-1"`; composite widgets use roving tabindex (active item 0, others -1).
9. Decorative icons get `aria-hidden="true"`; informative SVGs get `role="img"` and a name.
10. Focus rings: style `:focus-visible`; never `outline: none` without a verified replacement of at least 2 px that keeps 3:1 against adjacent colours and survives `forced-colors: active`.
11. `aria-describedby` carries supplementary text (hints, inline errors), never the only name; the name comes from the label.
12. Forms: submit stays enabled until the request starts (then busy, keeping its label); validate on submit, set `aria-invalid="true"` on failing fields, link each inline error with `aria-describedby`, and move focus to the first invalid field. Never block paste. Label and control share one hit target.

## 2. Widget patterns to verify

| Widget | Markup | Keyboard |
|---|---|---|
| Dialog | `role="dialog"` (or `<dialog>`), `aria-modal="true"`, `aria-labelledby` the title; background `inert` | focus moves in on open, Tab cycles inside, Escape closes, focus returns to the trigger |
| Disclosure | button with `aria-expanded` and `aria-controls` | Enter and Space toggle |
| Tabs | `tablist` with `tab` items (`aria-selected`, `aria-controls`), `tabpanel` with `aria-labelledby` | arrows move between tabs, Tab moves into the panel |
| Menu button | button with `aria-haspopup` and `aria-expanded`; `menu` with `menuitem` | arrows within, Escape closes and returns focus |
| Combobox | input `role="combobox"`, `aria-expanded`, `aria-controls` the listbox, `aria-activedescendant` on the active option; options `role="option"` with `aria-selected` | arrows move the active option, Enter selects, Escape closes |
| Landmarks | one `<main>`; `<nav>` with `aria-label` when there are several; `<header>`, `<footer>`, `<aside>` without redundant roles | skip link to main |
| Live regions | `role="status"` (polite) for results counts, saved messages, toasts; `role="alert"` (assertive) only for urgent errors not tied to a field; field errors through `aria-describedby` | the region exists, empty, before its text changes |

Toasts that carry an action or an error stay until dismissed. Autoplaying media has a visible pause control.

## 3. Web to native bridge

| Concept | Web | iOS (UIKit / SwiftUI) | Android (Views / Compose) |
|---|---|---|---|
| Name | `aria-label`, `<label>`, text content | `accessibilityLabel` / `.accessibilityLabel()` | `contentDescription`, `labelFor` / `Modifier.semantics { contentDescription }` |
| Extra description | `aria-describedby` | `accessibilityHint` / `.accessibilityHint()` | `tooltipText`, `stateDescription` / `semantics { stateDescription }` |
| Role | native element or `role` | `accessibilityTraits` (`.button`, `.header`, `.link`, `.selected`) / `.accessibilityAddTraits()` | `className` or `AccessibilityDelegate` / `semantics { role = Role.Button }`, `heading()` |
| Hidden from AT | `aria-hidden="true"`, `inert` | `accessibilityElementsHidden`, `isAccessibilityElement = false` / `.accessibilityHidden(true)` | `importantForAccessibility="no"` / `Modifier.clearAndSetSemantics {}` |
| Live announcement | `role="status"`, `aria-live` | `UIAccessibility.post(notification: .announcement, ...)` / `AccessibilityNotification.Announcement` | `accessibilityLiveRegion` / `semantics { liveRegion = LiveRegionMode.Polite }` |
| Grouping | container with a name | `shouldGroupAccessibilityChildren` / `.accessibilityElement(children: .combine)` | `focusable` container / `Modifier.semantics(mergeDescendants = true)` |
| Focus order | DOM order, `tabindex` 0 and -1 | `accessibilityElements` order / `.accessibilitySortPriority()` | `accessibilityTraversalBefore/After` / `traversalIndex` |
| Target size | 24x24 CSS px minimum (44 advised for touch) | 44x44 pt | 48x48 dp |
| Text scaling | rem units, 200 % zoom | Dynamic Type text styles | sp units, font scale 200 % |
| Reduced motion | `prefers-reduced-motion` | `UIAccessibility.isReduceMotionEnabled` / `accessibilityReduceMotion` environment value | `Settings.Global.ANIMATOR_DURATION_SCALE` (0 means animations off) |

Label native findings with a confidence: `tool-verified` (measured by a script or tool), `needs device test` (VoiceOver, TalkBack, Dynamic Type, Reduce Transparency, real touch), `assumed` (inferred from code or a mock).

## 4. Per-component output (when the user asks how to build it right)

For a component or screen, give three parts:
1. The corrected code (semantic HTML and ARIA, or the native equivalent).
2. The accessibility tree: what a screen reader announces, in order, for its states (collapsed, expanded, error).
3. The criteria it satisfies, as a list of WCAG numbers and names.

## 5. Accessibility decision record

Use for a choice that affects many screens (target sizes, focus style, dialog strategy).

```markdown
# ADR-ACC-NNN: <title>

Status: proposed | accepted | superseded by ADR-ACC-MMM
Platform: web | iOS | Android | cross-platform
Criteria: <for example 2.5.8 Target Size (Minimum)>

## Context
The barrier today, who it affects, where it appears.

## Decision
The rule adopted, with numbers (for example: 44x44 pt touch targets on mobile, 24x24 CSS px minimum on web with 4 px spacing).

## Implementation
Tokens, components or code that carry the decision.

## Verification
The check that proves each screen follows it.
```
