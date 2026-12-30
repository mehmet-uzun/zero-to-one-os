# Test generation from the live app (plan, generate, heal)

Every `playwright-cli` action prints the equivalent Playwright TypeScript; that generated code is the raw material for every test. The sections can be used independently:

- **0. How generation works:** actions become TypeScript; how to add assertions.
- **1. Plan:** explore the app and write a spec file of scenarios.
- **2. Generate:** turn spec scenarios into test files; update the spec when it is vague or stale.
- **3. Heal:** diagnose failing tests, fix them, reconcile the spec with reality.

Plan, generate and heal all use the same mechanic: run `npx playwright test --debug=cli` in the background, then `playwright-cli attach tw-XXXX` to drive the paused page ([running-tests.md](running-tests.md)). For suite structure, fixtures, locator rules and review, use the `e2e-test-authoring` skill; for whole-feature coverage, the `e2e-coverage-generation` workflow; for failing tests, `e2e-test-healer`.

---

## 0. How generation works

```bash
playwright-cli open https://example.com/login
playwright-cli snapshot
# e1 [textbox "Email"], e2 [textbox "Password"], e3 [button "Sign In"]

playwright-cli fill e1 "user@example.com"
# Ran Playwright code:
# await page.getByRole('textbox', { name: 'Email' }).fill('user@example.com');

playwright-cli fill e2 "test-only-password"
# await page.getByRole('textbox', { name: 'Password' }).fill('test-only-password');

playwright-cli click e3
# await page.getByRole('button', { name: 'Sign In' }).click();
```

Collect the code into a test:

```typescript
import { test, expect } from '@playwright/test';

test('login flow', async ({ page }) => {
  await page.goto('/login');
  await page.getByRole('textbox', { name: 'Email' }).fill(process.env.TEST_USER_EMAIL!);
  await page.getByRole('textbox', { name: 'Password' }).fill(process.env.TEST_USER_PASSWORD!);
  await page.getByRole('button', { name: 'Sign In' }).click();

  await expect(page).toHaveURL(/.*dashboard/);
});
```

The generated code uses role-based locators where possible; keep them rather than rewriting to CSS (`page.locator('#submit-btn')` breaks on refactors). Snapshot before acting so you understand the page structure.

### Adding assertions

Generated code captures actions, not assertions. Add them with the recommended matchers:

- `toBeVisible()`: element rendered and visible
- `toHaveText(text)`: text content matches
- `toHaveValue(value)` / `toBeEmpty()`: input or select value
- `toBeChecked()` / `toBeUnchecked()`: checkbox state
- `toMatchAriaSnapshot(snapshot)`: page or locator matches a partial accessibility snapshot

Use `generate-locator` for the assertion's locator and snapshot or `eval` for the expected value.

When asserting text, make sure the locator does not itself contain that text (a text-based locator always "has" its own text). `getByTestId()` or `getByLabel()` work well for `toHaveText`; for a text-based locator assert `toBeVisible()` instead.

An aria snapshot only needs what the assertion is about; use regular expressions for unstable values.

```bash
playwright-cli --raw generate-locator e5          # getByRole('button', { name: 'Submit' })
playwright-cli --raw eval "el => el.textContent" e5
playwright-cli --raw eval "el => el.value" e5
playwright-cli --raw snapshot                     # whole page
playwright-cli --raw snapshot e5                  # one region
```

```typescript
await page.getByRole('button', { name: 'Submit' }).click();

await expect(page.getByRole('alert', { name: 'Success' })).toBeVisible();
await expect(page.getByTestId('main-header')).toHaveText('Welcome, user');
await expect(page.getByRole('textbox', { name: 'Email' })).toHaveValue('user@example.com');
await expect(page.getByRole('checkbox', { name: 'Enable notifications' })).toBeChecked();

await expect(page).toMatchAriaSnapshot(`
  - heading "Welcome, user"
  - link /\\d+ new messages?/
  - button "Sign out"
`);

await expect(page.getByRole('navigation')).toMatchAriaSnapshot(`
  - link "Home"
  - link /\\d+ new messages?/
  - link "Profile"
`);
```

---

## 1. Plan

Goal: a spec file (for example `specs/<feature>.plan.md`) listing the scenarios to test. Always write the spec to a file.

### 1.1 Workspace

```bash
test -f playwright.config.ts || test -f playwright.config.js
npx --no-install playwright --version
```

Without a Playwright install, bootstrap one with `npm init playwright@latest` after the user agrees, and let them pick the defaults.

### 1.2 Seed test

A seed test lands the page in the state every scenario starts from: navigation, login, feature flags. Scenarios assume a fresh start after the seed, and `--debug=cli` pauses inside it, so every planning and generation session begins here.

Minimum:

```ts
// tests/seed.spec.ts
import { test } from '@playwright/test';

test('seed', async ({ page }) => {
  await page.goto('/');
});
```

Preferred: put the navigation in a fixture so scenario tests reuse it.

```ts
// tests/fixtures.ts
import { test as baseTest } from '@playwright/test';
export { expect } from '@playwright/test';

export const test = baseTest.extend({
  page: async ({ page }, use) => {
    await page.goto('/');
    await use(page);
  },
});
```

```ts
// tests/seed.spec.ts
import { test } from './fixtures';

test('seed', async ({ page }) => {
  // The fixture navigates. This empty body marks where sessions start.
});
```

If no seed exists, create one that at least navigates to the app.

### 1.3 Explore

```bash
PLAYWRIGHT_HTML_OPEN=never npx playwright test tests/seed.spec.ts --debug=cli   # background
# wait for "Debugging Instructions" and the session name tw-XXXX
playwright-cli attach tw-XXXX
playwright-cli resume                   # let the seed run fully
playwright-cli snapshot                 # inventory of interactive elements
playwright-cli click e5                 # follow a flow
playwright-cli eval "location.href"     # read URL or state
playwright-cli show --annotate          # ask the user to point at something
```

Map:

- interactive surfaces (forms, buttons, lists, filters, modals);
- primary user journeys end to end;
- edge cases: empty states, validation errors, very long input, boundary values;
- persistence: reload, local and session storage, URL fragments;
- navigation: which controls change the URL, back and forward behavior.

Go through the seed test, not the bare app URL, so custom setup applies. Stop the background test when exploration is done.

### 1.4 Spec file format

```markdown
# <Feature> Test Plan

## Application Overview

<One paragraph: what the feature does and why it matters.>

## Test Scenarios

### 1. <Group Name>

**Seed:** `tests/seed.spec.ts`

#### 1.1. <kebab-case-scenario-name>

**File:** `tests/<group>/<kebab-case-scenario-name>.spec.ts`

**Steps:**
  1. <Concrete user step>
    - expect: <observable outcome>
    - expect: <another observable outcome>
  2. <Next step>
    - expect: <outcome>

#### 1.2. <next-scenario>
...
```

Rules:

- Each scenario is independent and starts from the seed's fresh state; never chain scenarios.
- Scenario names are kebab-case and match the file name (`should-add-single-todo` → `should-add-single-todo.spec.ts`).
- Cover the happy path, edge cases, validation, negative flows and persistence.
- Write steps at user level ("Type 'Buy milk' into the input"), not API level ("call `fill`").
- Each `- expect:` bullet becomes an assertion during generation.

---

## 2. Generate

Goal: test files from a spec; update the spec when it has drifted.

### 2.1 Inputs

- Spec file, for example `specs/basic-operations.plan.md`.
- Target: one scenario (`1.2`), one group (`1`) or all.
- Seed file, from the `**Seed:**` line of the scenario's group.

### 2.2 One scenario

Scenarios run one at a time, never in parallel: they share the seed session.

```bash
PLAYWRIGHT_HTML_OPEN=never npx playwright test <seed-file> --debug=cli   # background
playwright-cli attach tw-XXXX
playwright-cli resume
```

Walk the scenario's steps with `playwright-cli`, treating the spec as the plan and the live app as the source of truth. If a step is vague ("click the button": which one?), points at an element that no longer exists, or contradicts what the app does, update the spec to match the real behavior and continue; editing the spec mid-generation is expected.

```bash
playwright-cli snapshot                         # find refs
playwright-cli fill e3 "John Doe"               # -> page.getByRole('textbox', {...}).fill(...)
playwright-cli press Enter
playwright-cli click e7
```

Add an explicit assertion for every `- expect:` bullet (section 0), then write the file at the path from the spec:

```ts
// spec: specs/basic-operations.plan.md
// seed: tests/seed.spec.ts
import { test, expect } from './fixtures';   // or '@playwright/test' without a fixtures file

test.describe('Signing in and out', () => {
  test('should sign in', async ({ page }) => {
    // 1. Navigate to the application
    // (handled by the seed fixture)

    // 2. Type 'John Doe' into the username field
    await page.getByRole('textbox', { name: 'username' }).fill('John Doe');

    // 3. Type password
    await page.getByRole('textbox', { name: 'password' }).fill('test-only-password');

    // 4. Press Enter to submit
    await page.getByRole('textbox', { name: 'password' }).press('Enter');

    await expect(page.getByRole('heading')).toContainText('Welcome, John Doe!');
  });
});
```

Rules:

- One test per file. File path, describe name and test name come verbatim from the spec (without the ordinal).
- Put a `// N. <step text>` comment before each step's actions.
- Import from `./fixtures` when the project has one, otherwise from `@playwright/test`.
- Close the CLI session and stop the background run before the next scenario.

### 2.3 Several scenarios

Repeat 2.2 one scenario at a time, restarting the seed between them so every test starts from a clean page.

### 2.4 Run the new tests

```bash
PLAYWRIGHT_HTML_OPEN=never npx playwright test tests/<group>/<scenario>.spec.ts
```

Failures go to section 3.

---

## 3. Heal

Goal: fix failing tests and update the spec when the app's intended behavior changed.

### 3.1 Find failures

```bash
PLAYWRIGHT_HTML_OPEN=never npx playwright test
```

Record the failing `<file>:<line>` entries and handle them one at a time; shared state and the single CLI session make parallel fixes fragile.

### 3.2 Debug one failure

```bash
PLAYWRIGHT_HTML_OPEN=never npx playwright test tests/<group>/<scenario>.spec.ts:<line> --debug=cli   # background
playwright-cli attach tw-XXXX
```

Step forward or run to just before the failing action or assertion, then diagnose:

```bash
playwright-cli snapshot                # did the element change, move or get renamed?
playwright-cli console                 # app-side errors?
playwright-cli requests                # failed request, wrong payload?
playwright-cli show --annotate         # ask the user to point somewhere
```

Common causes: selector drift, a new wrapper element, a label or ARIA rename, timing (transition, async load), assertion text changed in the app, test data leaking between runs.

Rehearse the corrected interaction with `playwright-cli`; paste the printed code back into the test.

### 3.3 Apply the fix

Update the locator, assertion, step order or inputs. Stop the background debug run. Rerun the single test until it is green.

Never skip hooks or add sleeps as a fix. Never use `networkidle`.

### 3.4 Reconcile with the spec

Open the spec named in the test's `// spec:` header and find the matching scenario.

- **Purely technical fix** (locator drift, better assertion shape) and the user-level behavior still matches: leave the spec alone.
- **User-visible steps, inputs, order or expected outcomes changed:** update the spec to match reality. Keep the scenario id and file path; change only step and expect lines.
- **Unclear whether the app change is intentional (stale spec) or a regression (test right, app wrong):** stop and ask the user, with the scenario id (for example `2.3`), the spec lines that no longer match, and the observed behavior (a snapshot excerpt or concrete outcome).

Only after the answer, either update the spec (intentional change) or flag the test as covering a bug (regression).

### 3.5 Iterating and giving up

- Fix failures one at a time and rerun after each.
- If you are confident the test is right and the app is wrong, and the user has confirmed it is a bug, mark the test `test.fixme(...)` with a comment pointing at that decision or the issue link. Never skip silently.

---

## Cross-references

| For | See |
|---|---|
| `--debug=cli` and attach mechanics | [running-tests.md](running-tests.md) |
| Mocking requests while exploring or generating | [request-mocking.md](request-mocking.md) |
| Managing the CLI browser session | [session-management.md](session-management.md) |
