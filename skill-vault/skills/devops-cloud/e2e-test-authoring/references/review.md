# Reviewing E2E tests

Systematic review of Playwright test files for anti-patterns, architecture drift and coverage gaps. The `e2e-spec-lint-hook` already flags the grep-able patterns at write time (`waitForTimeout`, `networkidle`, `test.only`, `expect(await ...)`, hard-coded localhost); this review covers everything else and confirms those.

## Scope

- A file path: that file, plus the page objects and fixtures it uses.
- A directory: every `*.spec.ts` / `*.spec.js` in it.
- Nothing given: the whole `testDir` from `playwright.config`.

## Steps

1. Read `playwright.config` (projects, `baseURL`, retries, `forbidOnly`, `webServer`) and list the files in scope.
2. Check each file against the anti-pattern list and the architecture rules below.
3. Score each file.
4. Write the report.
5. Large suites: review files in parallel with one subagent per file (up to about 5 at a time), each returning the report block below; then aggregate.
6. Offer fixes: show the corrected code for each critical finding and ask whether to apply it. Edit only after the user approves.

## Anti-patterns

### Critical (must fix)

| # | Pattern | Fix |
|---|---|---|
| 1 | `waitForTimeout()`, `setTimeout`, sleeps | wait for the element state, URL or response: `await expect(locator).toBeVisible()` |
| 2 | Non-web-first assertion: `expect(await locator.textContent()).toBe(...)`, `expect(await locator.isVisible()).toBe(true)` | `await expect(locator).toHaveText(...)` / `toBeVisible()` |
| 3 | Hard-coded host: `page.goto('http://localhost:3000/login')` | `page.goto('/login')` with `baseURL` in config |
| 4 | CSS or XPath where a role, label or text locator exists | climb the locator ladder |
| 5 | Missing `await` on a Playwright call | await every action and assertion |
| 6 | Shared mutable state between tests (module-level `let id`) | each test seeds its own data through a fixture or the API |
| 7 | Execution-order dependency (`describe.serial`, "step 1 / step 2" tests) | one test per flow, or seed the precondition through the API |
| 8 | `test.only` / `describe.only` left in, `page.pause()` | remove; `forbidOnly: !!process.env.CI` in config |
| 9 | Strictness error silenced with `.first()` / `.last()` / `.nth()` | make the locator unique by scoping or filtering |
| 10 | State-changing action retried in a loop or `toPass` block | retry only idempotent readiness checks; act once, assert once |
| 11 | Credentials, tokens or API keys as literals or fallbacks | environment variables or CI secrets only |

### Warning (should fix)

| # | Pattern | Fix |
|---|---|---|
| 12 | Test longer than about 50 lines | split into focused tests, move setup into fixtures |
| 13 | Magic strings repeated across tests | named constants or test-data files |
| 14 | Happy path only | add invalid input, empty state, network error, permission denied, loading state |
| 15 | `page.evaluate()` for what a locator or assertion can do | locator plus web-first assertion |
| 16 | `describe` nested more than 2 levels | flatten |
| 17 | Generic names ("should work", "test 1", "login test") | name the rule: "should redirect to dashboard after login" |
| 18 | Wait registered after the triggering action | create the `waitForResponse` / `waitForEvent` promise first |
| 19 | Navigation, response or visibility used as proof that async UI is ready | assert the exact state the next step needs |
| 20 | Short timeouts used as readiness probes; retries raised to hide flakes | default timeouts; hand flaky tests to `e2e-test-healer` |
| 21 | API call replaces the user action under test | the action under test happens in the browser; APIs only seed, poll, clean up |
| 22 | Created data without registered cleanup, or cleanup errors swallowed | register cleanup at creation (LIFO), attach failures to the report |
| 23 | `test.skip` without a reason or issue link | `test.fixme()` or `test.skip(condition, 'reason + link')` |

### Info (consider)

| # | Pattern | Suggestion |
|---|---|---|
| 24 | No page object for a page with 5+ locators | extract one |
| 25 | Inline structured test data | factory or fixture |
| 26 | No accessibility checks on key pages | role-based assertions or the scan fixture in [a11y-fixture.md](a11y-fixture.md) |
| 27 | No visual check on a UI-heavy page (when the project does visual testing) | locator screenshot with masks |
| 28 | Unexpected API errors or console errors not checked | the automatic `apiErrors` fixture from [setup.md](setup.md); `page.on('console')` for console errors |
| 29 | `networkidle` waits | wait for specific content instead |
| 30 | Related tests without a `describe` group | group them |
| 31 | Count assertions on data other tests share | assert by identity (name, id) |
| 32 | Test without a value card where the reason for it is unclear | ask what it protects and what would make it fail |

## Architecture rules

Layering, top to bottom; each layer uses only the one below it:

```text
Tests (*.spec.ts)
  → Flows / composables (multi-step business actions)
    → Page objects (UI interactions on one page)
      → Components (reusable widgets inside pages)
        → Playwright API
```

| Rule | Violation |
|---|---|
| Selector purity | raw locators (`page.getByTestId(...)`, `locator.locator(...)`) in tests or flows when a page object exists |
| No page in flows | a flow helper touching `page` directly instead of page objects |
| Boundary protection | a page object importing another page object |
| Scope lockdown | a component locator that escapes its container (unscoped `page.getByRole` inside a component) |
| Deduplication | the same selector defined in several files |
| Dead code | public page-object methods no test uses |
| Raw navigation | `page.goto()` to routes that need setup when the suite has entry helpers that await it |

### Existing violations: baseline

In a suite that already breaks these rules, record the current violations in a committed baseline file (one line per file, rule and count) and fail review or CI only on **new** violations. Lower the baseline in separate commits as violations are fixed; never raise it to make a change pass.

### Known failures: named allowlist

When a matrix of cases x targets (browsers, generators, platforms) cannot be all green yet, keep the known failures in one committed file, one entry per case and target (`[{"case": "checkout", "target": "webkit", "issue": "<tracker id>"}]`). The run fails only on a failure that is not listed (a regression); the target size of the list is zero. Remove an entry in the same change that fixes it, and report an allowlisted entry that now passes so it gets deleted. Never allowlist a flaky test to turn CI green: hand it to `e2e-test-healer`.

## Scoring

| Score | Meaning |
|---|---|
| 9-10 | Production-ready, follows all golden rules |
| 7-8 | Good, minor improvements possible |
| 5-6 | Works but has anti-patterns |
| 3-4 | Significant issues, likely flaky |
| 1-2 | Needs a rewrite |

Any critical finding caps the file at 6.

## Report format

Per file:

```markdown
## e2e/login.spec.ts: Score 5/10

### Critical
- Line 15: `waitForTimeout(2000)` → `await expect(page.getByRole('alert')).toBeVisible()`
- Line 28: CSS selector `.btn-submit` → `getByRole('button', { name: 'Submit' })`

### Warning
- Line 42: test name "test login" → "should redirect to dashboard after login"

### Suggestions
- Add the error case: invalid credentials show an alert and stay on /login.
```

Summary for the whole run: number of files, average score, critical count, the fix list ordered by severity, and coverage gaps (routes or features with no test).
