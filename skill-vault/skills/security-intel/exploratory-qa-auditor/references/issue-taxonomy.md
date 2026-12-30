# Issue taxonomy

Every finding gets one severity and one primary category. The health score in [health-score.md](health-score.md) uses the same definitions, so classify before scoring.

## Severity

Use the highest level that applies and write down the impact and any workaround.

| Severity | Definition | Examples |
|---|---|---|
| Critical | Data loss, security or privacy exposure, or a core feature unusable for all users | Blank page or crash; form submit loses data; nobody can sign in; payment charged without an order; credentials or tokens printed in the console; XSS through an input |
| High | A core or major task is blocked and there is no workaround | Key button does nothing; search returns nothing for valid queries; valid input rejected; navigation link leads to 404 or the wrong page; uncaught exception on a core page; auth redirect loop; upload silently fails |
| Medium | The task is impaired but a workaround exists | Layout broken on mobile only; images fail to load; visible delay above 3 s with no feedback; missing validation message (submit still works); console warnings about deprecated or misconfigured features; inconsistent styling between similar pages |
| Low | Cosmetic, copy or friction issue; nobody loses task completion | Typo; 1-2 px misalignment; placeholder text ("Lorem ipsum") in production; missing favicon; debug logs left in the console; hover state inconsistent |

A finding on a critical path that blocks the path is at least High. Severity does not depend on how many pages repeat the same root cause: deduplicate first, then mention every affected page in one finding.

## Primary category

Pick the first category that applies, in this order, so no defect is counted twice:

1. **Links**: navigation targets that are broken: 4xx/5xx, missing routes or anchors, timeouts, SPA "not found" views. Expected auth redirects and API or asset requests do not count here.
2. **Accessibility**: access barriers: unlabeled inputs, missing alt text on meaningful images, keyboard-unreachable controls, focus traps, invisible or obscured focus, missing landmarks or ARIA, contrast failures, touch targets under 24x24 CSS px.
3. **Functional**: behavior is wrong: dead buttons, forms that do not submit or submit wrong data, validation missing, wrong or bypassable, wrong redirects, state lost on refresh or back, race conditions (double submit, stale data), wrong search results.
4. **Performance**: slow loads (over 3 s), layout shifts, janky scrolling, more than 50 requests on one page, large unoptimized images, blocking scripts, regressions against the baseline.
5. **Visual**: layout breaks (overlap, clipping, horizontal scrollbar), broken images, z-index problems, font or color inconsistencies, animation glitches, dark mode or theme issues, responsive failures.
6. **Content**: typos, outdated or wrong text, placeholder text, truncated text without an ellipsis or "more", wrong button or field labels, missing or unhelpful empty states, dead external links.
7. **UX**: works but frustrates: confusing navigation and dead ends, no loading indicator, no feedback after an action (over 500 ms with nothing visible), vague errors ("Something went wrong"), no confirmation before a destructive action, inconsistent interaction patterns.
8. **Console**: remaining errors not already scored elsewhere: uncaught exceptions, unhandled promise rejections, CORS errors, mixed content, CSP violations, deprecation warnings, excessive debug output.

## Per-page checklist

For each page in scope (Quick mode stops after items 1, 6 and the link check):

1. **Visual scan**: screenshot; look for layout breaks, broken images, alignment.
2. **Interactive elements**: click every button, link and control in scope; does each do what its label says?
3. **Forms**: valid, empty and invalid submissions, edge-case input (long text, special characters, emoji, right-to-left text, leading spaces), double submit. Submitting on a non-local target needs approval.
4. **Navigation**: every path in and out, breadcrumbs, back and forward, deep links, mobile menu, refresh on a deep route.
5. **States**: empty, loading, error, full or overflowing lists.
6. **Console and network**: new errors or failed requests after each interaction.
7. **Responsiveness**: phone, tablet and desktop widths when the page is in scope for them.
8. **Auth boundaries**: never sign out or switch accounts in a shared session; ask the user to switch when another role's view matters.

## Responsive checklist

- Devices: 375 px phone, 768 px tablet, 1440 px desktop; portrait and landscape for phone and tablet. Extra widths when the layout has breakpoints near them: 390, 414, 640, 1024, 1280, 1920.
- No horizontal scrolling and no content hidden or unreachable at any width.
- Touch targets at least 24x24 CSS px (44x44 is the comfortable target).
- Fixed and sticky elements do not cover content or the focused element.
- Text stays readable without zooming; images scale without distortion or bad cropping.
- Dropdowns, modals and tooltips open, fit and close at each size.
- 200% zoom: a 640 px CSS viewport for a 1280 px window; reflow at 320 px.
- Use device emulation, not only a resized desktop window.

## Framework hints

- **Next.js**: hydration errors ("Hydration failed", "Text content did not match"), `_next/data` 404s, client-side link navigation (not only direct loads), layout shift from dynamic content.
- **Rails**: CSRF token on forms, Turbo or Stimulus transitions, flash messages appearing and dismissing, N+1 warnings in development logs.
- **WordPress**: plugin script conflicts, admin bar when signed in, `/wp-json/` exposure, mixed content.
- **Single-page apps**: snapshot-driven navigation, stale state when returning to a view, back and forward history, console signs of leaks after long use.

Detection: `__next` or `_next/data` means Next.js; a `csrf-token` meta tag means Rails; `wp-content` means WordPress; navigation without full reloads means an SPA.
