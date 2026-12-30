# Accessibility scan fixture

A fixture that runs an axe scan scoped to a named region of the current page and **never throws**: a scan that cannot run (region not on screen, engine error) adds an annotation and returns an empty list, so adding a check to an existing journey can never turn it red by itself. Callers decide what to assert. A violation budget from an environment variable can make the run fail once the team is ready.

Requirement: the open-source `@axe-core/playwright` package as a devDependency (install with the user's approval).

## Fixture

```ts
// e2e/fixtures/a11y.ts
import { test as base, type Page, type TestInfo } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

// Named scopes; adapt the selectors to the app's landmarks and containers.
export const A11Y_SCOPES = {
  page: undefined,                 // whole document
  main: 'main',
  navigation: 'nav',
  modal: '[role="dialog"]',
} as const;
export type A11yScope = keyof typeof A11Y_SCOPES;

export type A11yViolation = { id: string; impact: string | null; help: string; targets: string[] };
type CheckOptions = { tags?: string[]; disableRules?: string[] };

export type A11y = {
  check(scope: A11yScope, options?: CheckOptions): Promise<A11yViolation[]>;
  for(page: Page): A11y;           // scan another page (second user) into the same result list
};

const DEFAULT_TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'];

function createChecker(page: Page, testInfo: TestInfo, found: A11yViolation[]): A11y {
  return {
    async check(scope, options = {}) {
      try {
        const selector = A11Y_SCOPES[scope];
        if (selector && (await page.locator(selector).count()) === 0) {
          testInfo.annotations.push({ type: 'a11y-skipped', description: `${scope}: not on screen` });
          return [];
        }
        let builder = new AxeBuilder({ page }).withTags(options.tags ?? DEFAULT_TAGS);
        if (selector) builder = builder.include(selector);
        if (options.disableRules?.length) builder = builder.disableRules(options.disableRules);
        const results = await builder.analyze();
        const violations = results.violations.map(v => ({
          id: v.id,
          impact: v.impact ?? null,
          help: v.help,
          targets: v.nodes.map(n => n.target.join(' ')),
        }));
        await testInfo.attach(`a11y-${scope}.json`, {
          body: JSON.stringify(violations, null, 2),
          contentType: 'application/json',
        });
        found.push(...violations);
        return violations;
      } catch (error) {
        testInfo.annotations.push({ type: 'a11y-warning', description: `${scope}: scan failed: ${String(error)}` });
        return [];
      }
    },
    for(other) {
      return createChecker(other, testInfo, found);
    },
  };
}

export const test = base.extend<{ a11y: A11y }>({
  a11y: async ({ page }, use, testInfo) => {
    const found: A11yViolation[] = [];
    await use(createChecker(page, testInfo, found));

    // Unset, empty or malformed budget = report only. Not applied to a test that already failed.
    const budget = Number.parseInt(process.env.E2E_A11Y_MAX_VIOLATIONS ?? '', 10);
    const alreadyFailed = testInfo.status !== testInfo.expectedStatus;
    if (Number.isFinite(budget) && budget >= 0 && !alreadyFailed && found.length > budget)
      throw new Error(`a11y: ${found.length} violations exceed the budget of ${budget}`);
  },
});
```

Combine it with the suite's own fixtures:

```ts
// e2e/fixtures.ts (excerpt)
import { mergeTests } from '@playwright/test';
import { test as appTest } from './fixtures/app';
import { test as a11yTest } from './fixtures/a11y';

export const test = mergeTests(appTest, a11yTest);
export { expect } from '@playwright/test';
```

## Usage

```ts
test('settings page has no serious accessibility violations', { tag: '@a11y' }, async ({ page, a11y }) => {
  await page.goto('/settings');
  await expect(page.getByRole('heading', { name: 'Settings' })).toBeVisible();   // scan the settled page

  const violations = await a11y.check('main');
  expect(violations.filter(v => v.impact === 'critical' || v.impact === 'serious')).toEqual([]);
});

test('modal stays accessible for a second user', async ({ a11y, browser }) => {
  const context = await browser.newContext({ storageState: 'e2e/.auth/member.json' });
  const memberPage = await context.newPage();
  await memberPage.goto('/projects');
  await memberPage.getByRole('button', { name: 'New project' }).click();
  await a11y.for(memberPage).check('modal');     // reported into the same list and budget
  await context.close();
});
```

Structural rule axe cannot see on composed layouts: exactly one main landmark.

```ts
await expect(page.getByRole('main')).toHaveCount(1);
```

## Impact-weighted score

To track progress per region across a run, score the distinct violating elements by their worst impact (critical 10, serious 5, moderate 3, minor 1). An element counts once however many rules it breaks, so the score falls to zero as the region gets fixed.

```ts
const WEIGHT: Record<string, number> = { critical: 10, serious: 5, moderate: 3, minor: 1 };

export function a11yScore(violations: A11yViolation[]) {
  const worst = new Map<string, number>();
  for (const v of violations) {
    const weight = WEIGHT[v.impact ?? 'minor'] ?? 1;
    for (const target of v.targets) worst.set(target, Math.max(worst.get(target) ?? 0, weight));
  }
  let score = 0;
  for (const weight of worst.values()) score += weight;
  return { rules: new Set(violations.map(v => v.id)).size, elements: worst.size, score };
}
```

Log one line per scope (`[a11y] scope=main rules=3 elements=7 score=31`) from a custom reporter or an `afterAll`, worst first, to see where to start.

## Budget

```bash
# report only (default)
npx playwright test --grep @a11y

# fail any test that reports more than 5 violations
E2E_A11Y_MAX_VIOLATIONS=5 npx playwright test
```

Lower the budget step by step as violations are fixed; never raise it to let a change pass.

## Limits

Automated scans catch only part of accessibility problems. Keyboard order, focus management, names and live regions need explicit tests: see [templates/accessibility.md](templates/accessibility.md).
