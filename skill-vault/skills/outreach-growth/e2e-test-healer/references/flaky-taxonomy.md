# E2E failure taxonomy and targeted fixes

Classify before you fix. A fix chosen for the wrong category either does nothing or hides the bug.

## 1. Failure mode first

| Run evidence (retries off) | Mode | Go to |
|---|---|---|
| Fails on every run, same error | Consistent failure | Section 3 (drift or defect) |
| Mixed final verdicts across runs (`flaky` in the report script) | Flaky | Section 2 |
| Passes only because a retry rescued it (`retry-rescued`) | Flaky, hidden by retries | Section 2 |
| Passes in every mode you ran | Not reproduced | Ask for the CI trace or CI settings; do not edit the test |

A run's final verdict is the status of its last retry. Tests marked `test.fail()` are expected to fail and are not failures.

## 2. Flaky decision tree

```
Test is flaky
|
+-- Fails locally with --repeat-each=10 (or 20)?
|   +-- YES -> TIMING / ASYNC
|   |   +-- Missing await?            -> add await
|   |   +-- waitForTimeout / sleep?   -> replace with a web-first assertion
|   |   +-- Race with a response?     -> register waitForResponse before the trigger
|   |   +-- Animation or transition?  -> assert the end state, or reduce motion
|   +-- NO -> continue
|
+-- Passes alone (--workers=1, --grep), fails in the full suite?
|   +-- YES -> TEST ISOLATION
|   |   +-- Shared variable between tests?   -> make it per-test
|   |   +-- Server-side data shared?         -> seed per test via API fixture, unique names
|   |   +-- Shared storageState file mutated? -> read-only auth state, per-test data
|   |   +-- Serial mode / shared page?       -> fresh context per test
|   +-- NO -> continue
|
+-- Fails in CI, passes locally?
|   +-- YES -> ENVIRONMENT
|   |   +-- Viewport?   -> set an explicit viewport
|   |   +-- Fonts?      -> run locally in the same container image as CI
|   |   +-- Timezone?   -> set timezoneId and locale, or assert timezone-free formats
|   |   +-- Network?    -> mock third-party services (never your own app)
|   +-- NO -> INFRASTRUCTURE
|       +-- Browser crash / OOM? -> fewer workers
|       +-- Browsers missing?    -> npx playwright install --with-deps
|       +-- DNS / port errors?   -> check the webServer and base URL
|       +-- File system race?    -> unique temp dirs per worker
```

### Timing / async

Missing await:

```typescript
// BAD: the assertion runs before navigation finishes
page.goto('/dashboard');
expect(page.getByText('Welcome')).toBeVisible();

// GOOD
await page.goto('/dashboard');
await expect(page.getByText('Welcome')).toBeVisible();
```

Race with the network: start waiting before the action that triggers the request.

```typescript
// BAD: the response may arrive before waitForResponse is registered
await page.getByRole('button', { name: 'Load users' }).click();
await page.waitForResponse('**/api/users');

// GOOD
const users = page.waitForResponse('**/api/users');
await page.getByRole('button', { name: 'Load users' }).click();
await users;
await expect(page.getByRole('table')).toBeVisible();
```

Sleeps: `waitForTimeout(2000)` becomes a web-first assertion on the state the sleep was waiting for (`toBeVisible`, `toBeHidden`, `toHaveText`, `toHaveURL`). Non-retrying assertions such as `expect(await locator.textContent()).toBe(x)` become `await expect(locator).toHaveText(x)`.

Actionability: locator actions and web-first assertions auto-wait and retry. Element handles (`page.$`) and `force: true` skip those checks; replace them instead of adding waits around them.

Animations: assert the end state of the transition (overlay hidden, class applied), or emulate reduced motion for the test (`use: { reducedMotion: 'reduce' }`) when the app honors it.

### Test isolation

```typescript
// BAD: the second test depends on the first
let userId: string;
test('create', async () => { userId = '123'; });
test('read', async () => { /* uses userId */ });

// GOOD: each test creates what it reads
test('read user', async ({ request }) => {
  const res = await request.post('/api/users', { data: { name: `user-${test.info().testId}` } });
  const { id } = await res.json();
  // use id inside this test only, clean it up in a fixture
});
```

Each Playwright test already gets a fresh browser context; leaks usually come from server-side data, a mutated shared storageState file, module-level variables, or `test.describe.serial` / `beforeAll` pages.

### Environment

```typescript
test.use({ viewport: { width: 1280, height: 720 }, timezoneId: 'UTC', locale: 'en-US' });
```

```typescript
// BAD: depends on the machine's timezone and locale
expect(dateText).toBe('March 5, 2026');
// GOOD: pin timezoneId/locale above, or assert the shape
expect(dateText).toMatch(/\d{1,2}\/\d{1,2}\/\d{4}/);
```

### Infrastructure

Reduce workers when browsers crash or run out of memory; install browser dependencies; give each worker its own temp dir. A larger per-test timeout (`test.setTimeout(60_000)`) is acceptable only when a measured, legitimate step is slow on the CI runner, never to cover a race.

CI settings such as `retries: process.env.CI ? 2 : 0` with `trace: 'on-first-retry'` are detection and evidence settings. They are not a fix: a test that needs a retry to pass is still reported as flaky.

## 3. Consistent failures: drift or defect

| Category | Typical evidence | Fix |
|---|---|---|
| Selector drift | Locator times out or resolves to 0 elements; snapshot shows a renamed label, new role or wrapper | Regenerate the locator from the live snapshot (`generate-locator`); prefer role and label locators |
| Ambiguous locator | Strict mode violation, locator resolves to N elements | Narrow the locator (scope to a region, exact name); do not silence it with `.first()` |
| Assertion drift | Expected/received differ; the new value is the intended UI text or count | Update the assertion; reconcile the spec (intentional change) |
| Flow drift | A new step, dialog or reorder blocks the old path | Rehearse the new flow live, update the steps, reconcile the spec |
| Dynamic data | Values differ on every run (ids, dates, counters) | Regular expressions in locators and assertions, or seed known data |
| Data dependency | Missing seed record, leftover data from earlier runs | Seed and clean up in a fixture; unique names per test |
| Setup / environment | `net::ERR_CONNECTION_REFUSED`, expired auth state, missing env var | Fix the setup (webServer, auth setup project, env names); the test is not the problem |
| Application defect | Uncaught page error, 5xx on the path, crash, lost data | Do not change the test to match; quarantine rules apply |

First hypothesis from the error text:

| Error pattern | First hypothesis |
|---|---|
| `Timeout ... waiting for locator` / `exceeded` | Selector drift or element never rendered; check the snapshot before the action |
| `strict mode violation` | Ambiguous locator |
| `Expected ... Received ...` | Assertion drift or regression; compare with the spec and the app |
| `net::ERR_` / `ECONNREFUSED` | Server not running or wrong base URL |
| `Target page, context or browser has been closed` | Missing await, test ended early, or browser crash |

### 3b. Two classes for every consistent failure

Record a failed check in exactly one of two shapes, so the caller can act without re-reading the trace:

| Class | When | Fields |
|---|---|---|
| Application defect | The app malfunctions on the tested path (page error, 5xx, crash, lost data) | title, expected result, actual result, severity (critical, high, medium, low) |
| Misalignment | The app works, but the test and the interface no longer agree | fault (`test`: stale locator, step or assertion; `app`: the interface changed in a way the author did not expect; `unclear`: the evidence cannot separate them), then one direct sentence telling the test author what happened and how to adjust the test |

Rules: an unclear fault goes under "Decision needed", never a guess. A defect needs the evidence listed in the quarantine rule. Natural-language checks that are read from screenshots add a third cause to fault `app` versus `test`: the tool misread the screen; say so and prefer a deterministic assertion for that check.

## 4. Prevention (put in the report, do not apply unasked)

- Keep `trace: 'on-first-retry'` and `retries` > 0 only in CI, and fail the build on flaky tests where the team wants that (`--fail-on-flaky-tests`).
- Add the fix pattern to the project's test conventions.
- A test that needs selector repair again after one repair is a re-plan signal: its scenario should be planned and generated again from the live app instead of patched.
