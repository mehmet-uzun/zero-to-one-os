---
name: e2e-test-authoring
description: "Set up a Playwright E2E suite or write, refactor and review tests: page objects, fixtures, storageState auth, locators, migration from another E2E framework. E2E test paketi kur, test yaz, page object ve fixture tasarla, testleri incele, Playwright'a göç et."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# E2E test authoring

Build end-to-end browser tests that prove user-visible behavior with isolated data, role-first locators and auto-retrying assertions, so they stay green for the right reasons; Playwright Test is the reference implementation, and the core rules apply to any E2E framework.

## When to use

- Adding an E2E suite to a project: config, dev server, auth state, fixtures, page objects, CI.
- Writing a test for a user story, URL, page, component path or feature; refactoring tests into page objects and fixtures.
- Turning recorded or CLI-generated code into a maintainable test.
- Reviewing E2E tests for anti-patterns, architecture drift and coverage gaps.
- Migrating Cypress, Selenium or WebDriver tests to Playwright.

## When not to use

- A failing or flaky E2E test: use `e2e-test-healer`.
- Full coverage for a feature or a list of acceptance criteria, planned from live exploration: use the `e2e-coverage-generation` workflow (it applies this skill per scenario).
- One UI component in isolation: use `component-story-testing`.
- Exploring or debugging a page by hand: use `browser-cli-driver`.
- QA of a running app without writing tests: use `exploratory-qa-auditor`.
- Desktop GUI or terminal UI apps: use `desktop-tui-e2e-testing`.
- Logic or API contracts that need no browser: use the project's unit or API test runner.

## Requirements

- Node.js and `@playwright/test` in the project. Installing packages or browsers needs the user's approval.
- Test credentials and API tokens only from environment variables or CI secrets; never literals or fallbacks in code.
- Optional: `browser-cli-driver` (`playwright-cli`) to read real locators and expected values from the live app.
- Optional: an open-source accessibility engine (`@axe-core/playwright`) for the scan fixture in [references/a11y-fixture.md](references/a11y-fixture.md).
- Optional: a remote browser grid; it may be a paid service, so its project exists only when its endpoint variable is set ([references/setup.md](references/setup.md)).

## Core rules

These hold for any E2E framework; the Playwright form is shown.

### Golden rules

1. Role-based locators over CSS or XPath: they survive markup changes and mirror how users and assistive technology see the page.
2. Never wait for a fixed time (`waitForTimeout`, `setTimeout`, sleeps): wait for the element state, URL, request or response the next step needs.
3. Web-first assertions: `await expect(locator).toHaveText(...)` retries; `expect(await locator.textContent())` checks once.
4. Isolate every test: no shared mutable state, no order dependencies; tests run in parallel.
5. `baseURL` in config; no hard-coded hosts in tests (`page.goto('/login')`).
6. Retries 2 in CI and 0 locally, to surface flakiness; fix a flaky test instead of relying on retries.
7. Traces `on-first-retry`: debugging artifacts without slowing every run.
8. Fixtures over globals: share setup through `test.extend()`, not module-level variables.
9. One behavior per test; several related assertions are fine.
10. Mock only external services (payment, email, third-party APIs), never your own app's normal responses; forcing a failure of your own API (500, offline) to test the UI's error handling is the one exception.

### Locator ladder

Use the first rung that works:

| # | Locator | For |
|---|---|---|
| 1 | `getByRole('button', { name: 'Submit' })` | buttons, links, headings, form controls, landmarks |
| 2 | `getByLabel('Email address')` | form fields with a label |
| 3 | `getByText('Welcome back')` | non-interactive text |
| 4 | `getByPlaceholder('Search...')` | inputs with only a placeholder |
| 5 | `getByAltText('Company logo')` | images |
| 6 | `getByTitle('Close dialog')` | elements with a title attribute |
| 7 | `getByTestId('checkout-summary')` | no semantic option; the test id is an explicit test contract |
| 8 | `page.locator('.legacy-widget')` | CSS or XPath, last resort |

Scope and filter instead of reaching for indexes: `page.getByRole('navigation').getByRole('link', { name: 'Settings' })`, `page.getByRole('listitem').filter({ hasText: 'Product A' })`. If a locator matches several elements, make it unique; do not silence the strictness error with `.first()` or `.last()`.

### Test hygiene

- Register event and response waits **before** the action that triggers them.
- Do not retry state-changing actions. Retry only idempotent readiness checks, then perform the action once and assert its outcome.
- Navigation, a network response, DOM attachment or visibility alone is not proof that async UI is ready; assert the state the next action needs.
- Do not use short timeouts as readiness probes or rely on retries to hide flakes; keep action and assertion timeouts at their defaults unless a step is genuinely slow.
- Assert exact outcomes and identities (names, ids), so stale state, duplicate rendering or the wrong element cannot pass. Prefer named-element assertions over counts when other tests share the data.
- Test names declare the rule, not the clicks: `should allow sharee to edit shared workflow`, not `should open W1 as U2`.

### Browser and API boundary

- The action under test always happens in the browser. APIs may prepare fixtures, poll persistence and clean up; they never replace the user's action.
- Prefer a user-observable result in the browser; assert persisted backend state only when that is the contract.
- Set up data through the API (fast, reliable); keep UI steps for the behavior under test.

### Test data and cleanup

- Each test creates the data it needs with unique names (`E2E-<random>`; not `Date.now()`, which collides in parallel workers).
- Register cleanup for every resource the test creates, at creation time; run it last-in-first-out so children go before their owners; attach cleanup failures to the report instead of swallowing them.
- Shared long-lived fixtures come from a seed step, not from other tests.
- Tests that call real external services (paid APIs, email, models) carry an opt-in tag such as `@external` and are excluded from default runs.

### Earn each test

Before writing a test, fill a value card: `protects=<behavior>; fails_when=<the change that turns it red>; why_new=<why existing tests miss it>; seam=none`. If an existing test, table or fixture covers the boundary, add a row there instead of a near-duplicate. Never add a production seam (export, flag, hook) that only the test needs; test at the real boundary.

## Steps

Pick the mode that matches the request; every mode ends with the Verification section.

### A. Set up a suite

1. **Explore read-only.** Framework and dev server command and port; TypeScript or JavaScript (`tsconfig.json`); existing Playwright config, `@playwright/test` and test directories; other E2E frameworks (migration context, mode E); routes; login page, auth endpoints and token storage; existing test ids (`data-testid`, `data-test`, `data-cy`); API routes usable for seeding; test variables in env example files; CI config; container setup; preview or staging URL pattern.
2. **Interview in short rounds**, skipping what exploration answered (use the host's question tool if it has one, otherwise ask in chat). Recommended defaults in bold:
   - Scope: critical flows (auth, core CRUD, checkout or payments, dashboard or admin); app size (<10, 10-30, 30+ routes).
   - Auth: cookie session, token in storage, SSO, none. Test auth: **log in once in a setup project and reuse `storageState`**, API login per test, injected token, or exercise the login UI every time.
   - Data: **API seeding in fixtures**, direct database seeding, pre-populated shared environment, or mocked responses. Environment: **local dev server**, preview or staging URL, container stack.
   - CI: **GitHub Actions with sharding**, other CI, local only. Visual: **functional only**, page screenshots, component screenshots.
3. **Plan and get approval.** Directory layout, config (projects, `baseURL`, retries, workers, `webServer`), auth setup, page objects, fixtures, suites per flow, CI. Present the plan; write no files before the user approves it.
4. **Implement in order** with [references/setup.md](references/setup.md): config, auth setup, fixtures, page objects, tests, visual tests if chosen, CI, `.gitignore`, package scripts.
5. **Prove it runs:** `npx playwright test --reporter=list` passes locally; report what was created and how to run it.

### B. Write a test

1. **Pin down the target:** behavior from a user story, props and states from a component path, route and elements from a URL, app areas from a feature name.
2. **Read the conventions:** `testDir`, `baseURL` and projects in the config; existing tests, fixtures, page objects and auth setup; naming and file layout. The project's patterns win over this skill's examples.
3. **Fill the value card** (Core rules) and check for an existing test to extend.
4. **Start from a template** in [references/templates/](references/templates/) when one matches (auth, CRUD, forms, search, settings, accessibility, API errors); replace every `{{placeholder}}`.
5. **Get real locators and values** from the live app with `browser-cli-driver`: snapshot, `generate-locator`, `eval` for expected text or values. Without it, read the component source; never invent labels.
6. **Write the test:** Arrange, Act, Assert; `test.step()` for multi-step flows so the report reads as a story; at least one assertion per user step; error and edge cases next to the happy path (invalid input, empty state, network error, permission denied, loading state).
7. **Add supporting files only when earned:** a page object when the test touches 5 or more locators on one page, a fixture for shared setup (auth, data), a test-data file for structured inputs.
8. **Run it:** `npx playwright test <file> --reporter=list`. A failure caused by the test: fix the test. A failure caused by the app: stop and report it with evidence; do not change app code to make a test pass. Then run `--repeat-each=3` to catch timing problems early.

### C. Clean up recorded or generated code

Codegen (`npx playwright codegen <url>`) and `playwright-cli` output are raw material: delete redundant waits and duplicate navigations, upgrade locators along the ladder, add at least one assertion per step, move literal data into fixtures or env, use page objects where the project has them, and split flows longer than about 50 lines into separate tests.

### D. Review tests

Follow [references/review.md](references/review.md): check every file against the anti-pattern list and the architecture rules, score it, report with line numbers, and apply fixes only after the user approves them.

### E. Migrate from another framework

Follow [references/migration.md](references/migration.md): read-only inventory and dependency map first, shared helpers before simple tests before complex ones, run each converted file before the next, prove coverage parity before deleting the old suite.

## Patterns

### Assertions

```ts
await expect(page.getByRole('alert')).toHaveText('Saved');
await expect(page).toHaveURL(/\/dashboard/);
await expect(page.getByRole('textbox', { name: 'Email' })).toHaveValue('qa@example.com');
await expect(page.getByRole('checkbox', { name: 'Notify me' })).toBeChecked();
await expect(page.getByRole('navigation')).toMatchAriaSnapshot(`
  - link "Home"
  - link /\\d+ new messages?/
`);
await expect.soft(page.getByTestId('total')).toHaveText('$42.00');   // report all, keep going
```

- Get the locator with `playwright-cli --raw generate-locator e5` and the expected value with `--raw eval "el => el.textContent" e5`.
- A text-based locator always "contains" its own text, so `toHaveText` on it proves nothing; assert `toBeVisible()` on it, or use `getByTestId` / `getByLabel` for `toHaveText`.
- An aria snapshot needs only the part the assertion is about; use regular expressions for unstable values.

### Waiting for a response

```ts
const saved = page.waitForResponse(r => r.url().includes('/api/items') && r.request().method() === 'POST');
await page.getByRole('button', { name: 'Save' }).click();
expect((await saved).ok()).toBeTruthy();
await expect(page.getByRole('alert')).toHaveText(/saved/i);
```

### Seeding with LIFO cleanup and failing on unexpected API errors

Two fixtures from [references/setup.md](references/setup.md) carry most suites:

```ts
test('archives a project', async ({ page, api, cleanup, apiErrors }) => {
  const res = await api.post('/api/projects', { data: { name: uniqueName('project') } });
  expect(res.ok()).toBeTruthy();
  const project = await res.json();
  cleanup(`project ${project.id}`, () => api.delete(`/api/projects/${project.id}`));

  apiErrors.allow(/\/api\/projects\/\d+\/archive$/);    // only if the test provokes an error on purpose
  await page.goto(`/projects/${project.id}`);
  await page.getByRole('button', { name: 'Archive' }).click();
  await expect(page.getByRole('status')).toHaveText('Archived');
});
```

`cleanup` runs registered callbacks last-in-first-out after the test and attaches failures to the report; `apiErrors` is an automatic fixture that fails the test on any unexpected 4xx or 5xx from the app's API unless the test opted in.

### Tags and selection

```ts
test('checkout with saved card', { tag: ['@e2e', '@checkout'] }, async ({ page }) => { /* ... */ });
test('sends invoice email', { tag: ['@e2e', '@external'] }, async ({ page }) => { /* ... */ });
```

- Keep the allowed tags in one documented list and give every test the tag the CI run selects, so no test silently drops out of coverage.
- `npx playwright test --grep @checkout`, `--grep-invert @external`.
- An empty selection must fail: never pass `--pass-with-no-tests` in CI.

### Visual snapshots

Only when the user chose visual testing:

- Screenshot a component or region locator rather than the whole page.
- Wait for the final content with assertions first; never `networkidle`.
- Keep animations disabled (the default for `toHaveScreenshot`) and set `reducedMotion: 'reduce'`; mask dynamic regions: `mask: [page.getByTestId('clock')]`.
- Baselines are per browser and platform: generate them on the same OS and browser image as CI, and commit them.
- Update baselines (`--update-snapshots`) only after reviewing the diff and with the user's approval; an unexpected diff is a finding, not something to overwrite.
- In CI, propose snapshot updates instead of committing them: when the snapshot step fails, a follow-up job runs the update command and uploads the changed snapshots as an artifact (about 30 days); a person reviews the diff and commits. No automatic commit ([references/setup.md](references/setup.md), section 10).

### Special targets

- Canvas, WebGL and game-like apps: [references/canvas-apps.md](references/canvas-apps.md).
- JVM projects (Java): [references/other-languages.md](references/other-languages.md).
- Accessibility scans inside journeys: [references/a11y-fixture.md](references/a11y-fixture.md).

## Verification

Before calling the work done:

- [ ] `playwright.config` has `baseURL`, `forbidOnly: !!process.env.CI`, CI retries, `trace: 'on-first-retry'`, and a `webServer` that starts the app (unless tests target a deployed URL).
- [ ] Auth runs once in a setup project; test projects depend on it and load its `storageState`; the auth directory is in `.gitignore`.
- [ ] Locators follow the ladder; no `waitForTimeout`, `networkidle`, `page.$` or `expect(await ...)` patterns.
- [ ] Each test creates and cleans up its own data; no test depends on another.
- [ ] Every new test has a value card and at least one assertion per user step.
- [ ] Credentials come only from environment variables or CI secrets.
- [ ] CI shards the run and uploads the report and `test-results` even on failure.
- [ ] The new or changed tests pass locally with `--repeat-each=3`, and the full suite passes once (`npx playwright test --reporter=list`); report the command and its result.

## Pitfalls

- Calling `test.use()` inside a test body: it is only valid at file or `describe` level.
- Logging in through the UI in every test: slow and flaky; use the setup project and `storageState`, and test the login form only in auth tests (with an empty `storageState`).
- `test.describe.serial` or tests named "step 1, step 2": order dependency; put the flow in one test or seed state through the API.
- Changing the shared test user's password, roles or profile: create a disposable user for that test instead.
- A test that passes while the backend returned 500 because it only checked UI text: keep the `apiErrors` fixture on.
- Interacting with real third-party pages (OAuth providers, payment pages): assert the redirect or mock the provider; never automate a real third-party login.
- `--update-snapshots` as a fix for a visual failure.
- Retry counts raised to make CI green: hand the test to `e2e-test-healer` instead.
- Known failures hidden as skips or silent retries: keep them in a named allowlist (see [references/review.md](references/review.md)) so only regressions fail the run.

## References

- [references/setup.md](references/setup.md): framework detection, config, auth setup project, fixtures (API client, LIFO cleanup, API error watch), page objects, layout, scripts, CI with shards, optional remote browsers.
- [references/templates/](references/templates/): [auth.md](references/templates/auth.md), [crud.md](references/templates/crud.md), [forms.md](references/templates/forms.md), [search.md](references/templates/search.md), [settings.md](references/templates/settings.md), [accessibility.md](references/templates/accessibility.md), [api-errors.md](references/templates/api-errors.md).
- [references/review.md](references/review.md): anti-pattern list by severity, architecture rules and baselines, scoring and report format.
- [references/migration.md](references/migration.md): Cypress and Selenium inventory, phase order, mapping tables, coverage parity.
- [references/a11y-fixture.md](references/a11y-fixture.md): non-throwing accessibility scan fixture, impact-weighted score, violation budget.
- [references/canvas-apps.md](references/canvas-apps.md): test hooks for canvas and WebGL apps.
- [references/other-languages.md](references/other-languages.md): Playwright for Java, parallel-safe setup and hybrid tests.
