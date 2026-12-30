# Mobile navigation

## Choose the pattern

```
3-5 top-level sections of equal importance      -> tab bar / bottom navigation
Deep hierarchy (drill down)                      -> stack
More than 5 top-level destinations               -> drawer or navigation rail + "More"
Single linear flow (onboarding, checkout)        -> stack only, no tab bar
Tablet, foldable, expanded width                 -> navigation rail or sidebar + list-detail
```

Question the default: a tab bar is not right for every app, and 5 tabs are not mandatory.

## Tab bar

- 3 to 5 items, always with labels (icons alone are ambiguous for screen readers and new users).
- iOS tab bar about 49 pt tall plus the home-indicator inset; Android bottom navigation about 80 dp with a pill indicator on the active item.
- **Each tab keeps its own stack.** Home → item → cart, switch to Profile, switch back: the user lands on cart, not on Home's root. Never reset a tab's stack on switch; tapping the active tab again may pop it to root.
- Prefer the platform's native tab implementation where the framework offers one.

## Stack and back

- Push for drilling into hierarchy; the back action always pops one level.
- Keep nesting to 3 or 4 levels; deeper needs a different structure.
- iOS: edge swipe must keep working (do not disable the gesture on custom headers).
- Android: handle system back by popping the stack; support predictive back (Android 14+) by using the framework's back handling instead of intercepting key events; confirm only when unsaved data would be lost.

## Modal vs push

| Push | Modal |
|---|---|
| part of the hierarchy | a separate, self-contained task |
| back returns | close / dismiss returns |
| same navigation context | its own context |

Use modals for creating content, quick settings, a transaction, a short self-contained flow. Do not use modals for primary navigation. Allow dismissal by close button, swipe down (sheets), scrim tap for non-critical sheets, and system back; block dismissal only for unsaved data.

| Type | iOS | Android |
|---|---|---|
| Quick task | sheet (with detents for half-height) | bottom sheet |
| Complex form | full-screen cover | full-screen dialog or new screen |
| Confirmation | alert | dialog |
| Choose from options | action sheet / menu | menu or bottom sheet |

## Deep links

Plan them from day one: notifications, sharing, widgets, search and marketing all depend on them.

- URL path mirrors the navigation path: `app://home/product/123/reviews`, plus verified universal or app links over HTTPS.
- **Full stack construction**: a link to product 123 builds Home underneath, so back returns to Home.
- **Authentication**: save the intended destination, send the user to login, continue to the destination afterwards.
- **Invalid targets**: fall back to a safe screen with a message; never a crash or a blank screen.
- **During an active session**: push on top of the current stack, or ask before discarding work.
- **Treat parameters as untrusted input**: validate type and format with a schema before using them in queries or navigation; reject and redirect on failure.

## State restoration

Persist the navigation path and per-screen UI state (scroll position, selected tab, form drafts) so the app returns to the same place after process death. Examples: SwiftUI `@SceneStorage` holding an encoded `NavigationPath`; Compose `rememberSaveable` and the navigation back stack; React Navigation state persistence; Flutter `RestorationMixin`.

## Transitions

Use the platform's default push, modal and tab transitions; custom transitions only when they communicate something (shared element from list to detail). Respect reduced motion.

## Anti-patterns

| Anti-pattern | Fix |
|---|---|
| Inconsistent back behavior | Back always pops |
| Hidden navigation (gesture-only, unlabeled) | Visible tabs or menu trigger |
| Deep nesting | 3-4 levels max, restructure |
| Broken swipe back on iOS | Never disable the gesture |
| Deep links added late | Define routes and URLs at the start |
| Tab stack reset on switch | Preserve per-tab stacks |
| Modal used for a primary flow | Use a stack |
