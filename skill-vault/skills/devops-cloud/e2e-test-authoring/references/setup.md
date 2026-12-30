# Suite setup

Implementation order for mode A of the skill: config, auth setup, fixtures, page objects, tests, visual tests (if chosen), CI, `.gitignore`, scripts, then a verifying run. Merge into existing files instead of replacing them; the project's conventions win.

## 1. Detect the stack

| Signal | Use |
|---|---|
| `tsconfig.json` | TypeScript specs (`*.spec.ts`); otherwise JavaScript (`*.spec.js`, `require`) |
| Next.js, Nuxt, plain Node app | `npm run dev`, usually port 3000 |
| Vite (React, Vue, Svelte) | `npm run dev`, port 5173 |
| Angular | `npm run start`, port 4200 |
| No dev server, or tests target a deployed URL | omit `webServer`; `baseURL` from `BASE_URL` |
| `@playwright/test` in `package.json` | already installed: extend the existing config |
| `cypress/`, `selenium-webdriver`, `webdriverio` | migration context, see [migration.md](migration.md) |

Confirm the port by reading the dev script or the framework config; do not guess.

## 2. Install (with the user's approval)

```bash
npm init playwright@latest -- --quiet
# or manually:
npm install -D @playwright/test
npx playwright install --with-deps chromium    # add firefox / webkit when the config has those projects
```

## 3. Config

```ts
// playwright.config.ts
import { defineConfig, devices } from '@playwright/test';

const baseURL = process.env.BASE_URL ?? 'http://localhost:3000';
const authFile = 'e2e/.auth/user.json';

export default defineConfig({
  testDir: './e2e',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  timeout: 30_000,                       // per test; mark genuinely slow tests with test.slow()
  reporter: process.env.CI
    ? [['html', { open: 'never' }], ['github'], ['list']]
    : [['html', { open: 'never' }], ['list']],
  use: {
    baseURL,
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
  },
  projects: [
    { name: 'setup', testMatch: /.*\.setup\.ts/ },
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'], storageState: authFile },
      dependencies: ['setup'],
    },
    {
      name: 'firefox',
      use: { ...devices['Desktop Firefox'], storageState: authFile },
      dependencies: ['setup'],
    },
    {
      name: 'mobile',
      use: { ...devices['iPhone 14'], storageState: authFile },
      dependencies: ['setup'],
    },
  ],
  // Start the app only when tests run against the local dev server.
  webServer: process.env.BASE_URL
    ? undefined
    : {
        command: 'npm run dev',
        url: baseURL,
        reuseExistingServer: !process.env.CI,
        timeout: 120_000,
      },
});
```

Adjust the port and command per section 1. Keep the browser list to what the product supports; one browser locally is fine. Device presets bring their engine with them (`iPhone 14` is WebKit, `Pixel 7` is Chromium), so install every engine the projects use, locally and in CI.

### Optional: remote browsers

A remote grid (self-hosted or a paid service) is added only when its endpoint is set, so the suite runs unchanged without it. Keep the endpoint, which may embed credentials, in a CI secret:

```ts
const remoteEndpoint = process.env.REMOTE_BROWSER_WS_ENDPOINT;

projects: [
  // ...local projects as above...
  ...(remoteEndpoint
    ? [{
        name: 'remote-chromium',
        use: { connectOptions: { wsEndpoint: remoteEndpoint }, storageState: authFile },
        dependencies: ['setup'],
      }]
    : []),
],
```

## 4. Auth setup project

Log in once, save the state, reuse it in every test project.

```ts
// e2e/auth.setup.ts
import { test as setup, expect } from '@playwright/test';

const authFile = 'e2e/.auth/user.json';

setup('authenticate', async ({ page }) => {
  const email = process.env.E2E_USER_EMAIL;
  const password = process.env.E2E_USER_PASSWORD;
  if (!email || !password) throw new Error('Set E2E_USER_EMAIL and E2E_USER_PASSWORD (test account only).');

  await page.goto('/login');
  await page.getByLabel('Email').fill(email);
  await page.getByLabel('Password').fill(password);
  await page.getByRole('button', { name: 'Sign in' }).click();

  // Assert the state the tests need, not just the URL.
  await page.waitForURL('/dashboard');
  await expect(page.getByRole('navigation')).toBeVisible();

  await page.context().storageState({ path: authFile });
});
```

Tests that must start signed out override the state at file or `describe` level:

```ts
test.describe('Authentication', () => {
  test.use({ storageState: { cookies: [], origins: [] } });
  // login form, invalid credentials, logout ...
});
```

Several roles: one setup test and one state file per role (`e2e/.auth/admin.json`, `e2e/.auth/member.json`), selected per `describe` with `test.use({ storageState: ... })`. When a test needs a user it will modify (password, roles, deletion), create a disposable user through the API in that test instead of touching the shared account.

## 5. Fixtures

```ts
// e2e/fixtures.ts
import { test as base, expect, type APIRequestContext } from '@playwright/test';
import { randomUUID } from 'node:crypto';
import { LoginPage } from './pages/login-page';
import { DashboardPage } from './pages/dashboard-page';

export const uniqueName = (prefix: string) => `E2E-${prefix}-${randomUUID().slice(0, 8)}`;

type Cleanup = (label: string, fn: () => Promise<unknown>) => void;
type ApiErrors = { allow: (url: RegExp) => void };

type Fixtures = {
  loginPage: LoginPage;
  dashboardPage: DashboardPage;
  api: APIRequestContext;
  cleanup: Cleanup;
  apiErrors: ApiErrors;
};

export const test = base.extend<Fixtures>({
  loginPage: async ({ page }, use) => {
    await use(new LoginPage(page));
  },

  dashboardPage: async ({ page }, use) => {
    await use(new DashboardPage(page));
  },

  // API client for seeding, polling and cleanup. Token from env only.
  api: async ({ playwright, baseURL }, use) => {
    const token = process.env.E2E_API_TOKEN;
    const ctx = await playwright.request.newContext({
      baseURL,
      extraHTTPHeaders: token ? { Authorization: `Bearer ${token}` } : {},
    });
    await use(ctx);
    await ctx.dispose();
  },

  // Register cleanup when a resource is created; runs last-in-first-out after the test.
  // Depends on `api` so the client outlives the cleanup callbacks.
  cleanup: async ({ api }, use, testInfo) => {
    const stack: { label: string; fn: () => Promise<unknown> }[] = [];
    await use((label, fn) => { stack.push({ label, fn }); });
    const failures: string[] = [];
    for (const { label, fn } of stack.reverse()) {
      try {
        await fn();
      } catch (error) {
        failures.push(`${label}: ${String(error)}`);
      }
    }
    if (failures.length)
      await testInfo.attach('cleanup-failures', { body: failures.join('\n'), contentType: 'text/plain' });
  },

  // Automatic: fails the test on any unexpected 4xx/5xx from the app's own API.
  apiErrors: [async ({ page }, use) => {
    const allowed: RegExp[] = [];
    const errors: string[] = [];
    page.on('response', response => {
      const url = response.url();
      if (response.status() < 400 || !new URL(url).pathname.startsWith('/api/')) return;
      if (allowed.some(pattern => pattern.test(url))) return;
      errors.push(`${response.request().method()} ${url} -> ${response.status()}`);
    });
    await use({ allow: pattern => { allowed.push(pattern); } });
    expect(errors, 'unexpected API errors during the test').toEqual([]);
  }, { auto: true }],
});

export { expect };
```

- Adapt the `/api/` prefix to the app's API path. Opt in to an expected error with `apiErrors.allow(/pattern/)` before the action that provokes it; never allow a whole class of errors globally.
- A cleanup callback that deletes a resource should tolerate "already gone" (404) but must not hide other failures.
- Generate names with `uniqueName()`; never derive ids from `Date.now()`.
- Tests import `test` and `expect` from `./fixtures`, not from `@playwright/test`, or the automatic fixtures do not run.

## 6. Page objects

Locators as readonly fields, built along the locator ladder; methods are user intentions; assertions that belong to the page can live here too.

```ts
// e2e/pages/login-page.ts
import { type Page, type Locator, expect } from '@playwright/test';

export class LoginPage {
  readonly emailInput: Locator;
  readonly passwordInput: Locator;
  readonly submitButton: Locator;
  readonly errorMessage: Locator;

  constructor(private readonly page: Page) {
    this.emailInput = page.getByLabel('Email');
    this.passwordInput = page.getByLabel('Password');
    this.submitButton = page.getByRole('button', { name: 'Sign in' });
    this.errorMessage = page.getByRole('alert');
  }

  async goto() {
    await this.page.goto('/login');
  }

  async login(email: string, password: string) {
    await this.emailInput.fill(email);
    await this.passwordInput.fill(password);
    await this.submitButton.click();
  }

  async expectError(message: string | RegExp) {
    await expect(this.errorMessage).toContainText(message);
  }
}
```

```ts
// e2e/pages/dashboard-page.ts
import { type Page, type Locator, expect } from '@playwright/test';

export class DashboardPage {
  readonly heading: Locator;
  readonly createButton: Locator;
  readonly searchInput: Locator;
  readonly resourceList: Locator;

  constructor(private readonly page: Page) {
    this.heading = page.getByRole('heading', { level: 1 });
    this.createButton = page.getByRole('button', { name: 'Create' });
    this.searchInput = page.getByRole('searchbox', { name: 'Search' });
    this.resourceList = page.getByRole('list', { name: 'Resources' });
  }

  async goto() {
    await this.page.goto('/dashboard');
  }

  async createResource(name: string) {
    await this.createButton.click();
    await this.page.getByLabel('Name').fill(name);
    await this.page.getByRole('button', { name: 'Save' }).click();
  }

  async search(query: string) {
    // Register the wait before the action that triggers the request.
    const results = this.page.waitForResponse(r => r.url().includes('/api/resources') && r.ok());
    await this.searchInput.fill(query);
    await results;
  }

  async expectResourceVisible(name: string) {
    await expect(this.resourceList.getByRole('listitem').filter({ hasText: name })).toBeVisible();
  }
}
```

Page objects do not import other page objects; multi-page journeys live in small flow helpers or in the test (see the layering rule in [review.md](review.md)).

## 7. Tests

```ts
// e2e/dashboard.spec.ts
import { test, expect, uniqueName } from './fixtures';

test.describe('Dashboard', () => {
  test('search shows only matching resources', { tag: '@e2e' }, async ({ dashboardPage, api, cleanup }) => {
    const alpha = uniqueName('alpha');
    const beta = uniqueName('beta');
    for (const name of [alpha, beta]) {
      const res = await api.post('/api/resources', { data: { name } });
      expect(res.ok()).toBeTruthy();
      const { id } = await res.json();
      cleanup(`resource ${id}`, () => api.delete(`/api/resources/${id}`));
    }

    await test.step('search for the first resource', async () => {
      await dashboardPage.goto();
      await dashboardPage.search(alpha);
    });

    await test.step('only the match is listed', async () => {
      await dashboardPage.expectResourceVisible(alpha);
      await expect(dashboardPage.resourceList.getByText(beta)).toHaveCount(0);
    });
  });

  test('shows the empty state when nothing matches', { tag: '@e2e' }, async ({ dashboardPage, page }) => {
    await dashboardPage.goto();
    await dashboardPage.search(uniqueName('no-match'));
    await expect(page.getByText('No results found')).toBeVisible();
  });
});
```

A first smoke test for a fresh setup:

```ts
// e2e/smoke.spec.ts
import { test, expect } from './fixtures';

test('home page renders its main landmark', { tag: '@e2e' }, async ({ page }) => {
  await page.goto('/');
  await expect(page).toHaveTitle(/.+/);
  await expect(page.getByRole('main')).toBeVisible();
});
```

### Visual tests (only if chosen)

```ts
// e2e/visual.spec.ts
import { test, expect } from './fixtures';

test.describe('Visual: signed out', () => {
  test.use({ storageState: { cookies: [], origins: [] } });   // file or describe level only

  test('login form', { tag: '@visual' }, async ({ loginPage, page }) => {
    await loginPage.goto();
    await expect(loginPage.submitButton).toBeVisible();
    await expect(page.getByRole('main')).toHaveScreenshot('login-form.png', { maxDiffPixelRatio: 0.01 });
  });
});

test('navigation', { tag: '@visual' }, async ({ dashboardPage, page }) => {
  await dashboardPage.goto();
  await expect(dashboardPage.heading).toBeVisible();
  await expect(page.getByRole('navigation')).toHaveScreenshot('navigation.png', {
    mask: [page.getByTestId('current-time')],
  });
});
```

## 8. Layout

```text
e2e/
├── .auth/                  # saved auth state (gitignored)
├── fixtures.ts             # fixtures, API client, cleanup, API error watch
├── pages/                  # page objects (*-page.ts)
├── test-data/              # JSON or factory files
├── auth.setup.ts           # runs once before the test projects
├── auth.spec.ts
├── dashboard.spec.ts
└── visual.spec.ts          # only with visual testing
playwright.config.ts
```

## 9. `.gitignore` and scripts

```gitignore
# Playwright
e2e/.auth/
test-results/
playwright-report/
blob-report/
playwright/.cache/
```

```json
{
  "scripts": {
    "test:e2e": "playwright test",
    "test:e2e:ui": "playwright test --ui",
    "test:e2e:debug": "playwright test --debug"
  }
}
```

## 10. CI (GitHub Actions example)

```yaml
# .github/workflows/e2e.yml
name: E2E

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  e2e:
    timeout-minutes: 30
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        shard: [1/4, 2/4, 3/4, 4/4]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 20
          cache: npm
      - run: npm ci
      - name: Install browsers          # exactly the engines the projects use ('iPhone 14' runs on WebKit)
        run: npx playwright install --with-deps chromium firefox webkit
      - name: Run E2E shard
        run: npx playwright test --shard=${{ matrix.shard }} --grep-invert @external
        env:
          E2E_USER_EMAIL: ${{ secrets.E2E_USER_EMAIL }}
          E2E_USER_PASSWORD: ${{ secrets.E2E_USER_PASSWORD }}
          E2E_API_TOKEN: ${{ secrets.E2E_API_TOKEN }}
      - name: Upload report
        if: ${{ !cancelled() }}
        uses: actions/upload-artifact@v4
        with:
          name: playwright-report-${{ strategy.job-index }}
          path: playwright-report/
          retention-days: 14
      - name: Upload test results
        if: ${{ !cancelled() }}
        uses: actions/upload-artifact@v4
        with:
          name: test-results-${{ strategy.job-index }}
          path: test-results/
          retention-days: 7
```

Snapshot update proposal (only when visual or snapshot tests exist): a job that runs when the test job fails, executes the update command (`npx playwright test --update-snapshots`) and uploads the changed snapshot directory as an artifact, so a reviewer can download, inspect and commit it. It never commits or pushes by itself.

```yaml
  snapshot-proposal:
    if: ${{ always() && needs.e2e.result == 'failure' }}
    needs: [e2e]
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 20, cache: npm }
      - run: npm ci && npx playwright install --with-deps chromium
      - run: npx playwright test --update-snapshots
        continue-on-error: true
      - uses: actions/upload-artifact@v4
        with:
          name: snapshot-updates
          path: tests/**/*-snapshots/
          retention-days: 30
```

Other CI systems follow the same shape: install dependencies and browsers, run shards in parallel, keep reports and `test-results` as artifacts even on failure, pass credentials as secrets. Run visual tests in the same container image that produced their baselines.

## 11. Verify

```bash
npx playwright test --reporter=list
```

Report: config path and key settings, test directory and files created, CI workflow, scripts added, and the run result. If it fails, diagnose and fix before finishing.
