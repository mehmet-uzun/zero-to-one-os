# Migrating Cypress or Selenium tests to Playwright

File-by-file migration with a read-only plan first, the old suite kept until parity is proven, and every converted file run before the next.

## 1. Detect the source framework (read-only)

| Framework | Indicators |
|---|---|
| Cypress | `cypress/`, `cypress.config.ts` / `.js`, `cypress` or `@cypress/*` packages, `*.cy.ts` / `*.cy.js` |
| Selenium / WebDriver | `selenium-webdriver`, `webdriverio` / `wdio`, `chromedriver` / `geckodriver` in dependencies; files importing `selenium-webdriver`; Python files importing `selenium` |

## 2. Inventory and dependency map (read-only)

List every test file:

```markdown
| # | File | Tests | Depends on | Complexity |
|---|---|---|---|---|
| 1 | cypress/e2e/login.cy.ts | 5 | login command | simple |
| 2 | cypress/e2e/checkout.cy.ts | 12 | api helpers, fixtures | complex |
| 3 | cypress/e2e/search.cy.ts | 8 | none | medium |
```

Map the shared resources and their Playwright target:

| Source | Target |
|---|---|
| Custom commands (`cypress/support/commands.ts`) | fixtures (`test.extend`), helper functions or page-object methods |
| Fixture data (`cypress/fixtures/`) | `test-data/` files, imported or loaded by fixtures |
| Plugins (`cypress/plugins/`, `setupNodeEvents`) | config options or fixtures |
| Support files (global hooks) | `playwright.config` or automatic fixtures |
| Selenium page objects | Playwright page objects: keep the structure, change the API |

Flag risks that need manual work: `cy.origin()`, `cy.session()`, complex `cy.intercept()` chains, tests that rely on Cypress retry-ability of non-assertion commands, plugins without an equivalent, Selenium `executeScript` with app internals, implicit-wait timing assumptions.

## 3. Strategy and order

| Size | Files | Approach |
|---|---|---|
| Small | 1-10 | convert one file at a time |
| Medium | 11-30 | groups of about 5 files, one subagent per group |
| Large | 31+ | parallel file-by-file conversion (subagents or the host's batch tool), shared foundation first |

Order:

1. **Foundation:** install Playwright if missing (with the user's approval; see [setup.md](setup.md)), convert custom commands to fixtures, copy fixture data to `test-data/`, convert page objects.
2. **Simple tests:** files with no or few dependencies.
3. **Complex tests:** many dependencies, custom commands, intercepts.

Present the inventory, risks and order to the user before converting.

## 4. Convert one file

- Map the API with the tables below.
- Upgrade locators while converting: `#id`, `.class`, XPath and `[data-cy]` become role, label or text locators; keep `getByTestId` where the id is a deliberate test contract.
- Custom commands become fixtures (`authenticatedPage`, `api`, seeded data), not global helpers with hidden state.
- Keep the test's intent: the new test name states the rule the old test proved (see Coverage parity).
- Run the converted file before starting the next one:

  ```bash
  npx playwright test <converted-file> --reporter=list
  ```

  Fix compile and runtime errors first; a behavior difference is investigated, not papered over.

## 5. Cypress → Playwright

### Commands

| Cypress | Playwright | Note |
|---|---|---|
| `cy.visit('/page')` | `await page.goto('/page')` | `baseURL` in config |
| `cy.get('.selector')` | `page.locator('.selector')` | prefer `getByRole()` |
| `cy.get('[data-cy=x]')` | `page.getByTestId('x')` | set `testIdAttribute: 'data-cy'` in config to keep the attribute |
| `cy.contains('text')` | `page.getByText('text')` | |
| `.find('.child')` | `parent.locator('.child')` | chain from the parent locator |
| `.first()` / `.last()` / `.eq(n)` | `locator.first()` / `.last()` / `.nth(n)` | only when position is the point of the test |
| `.parent()` | `locator.locator('..')` | better: restructure with a scoped locator |
| `.children()` | `locator.locator(':scope > *')` | |
| `.siblings()` | no direct equivalent | scope to the parent, then filter |

### Actions

| Cypress | Playwright |
|---|---|
| `.click()` | `await locator.click()` |
| `.dblclick()` | `await locator.dblclick()` |
| `.rightclick()` | `await locator.click({ button: 'right' })` |
| `.type('text')` | `await locator.fill('text')` (clears first) |
| `.type('text', { delay: 50 })` | `await locator.pressSequentially('text', { delay: 50 })` |
| `.clear()` | `await locator.clear()` |
| `.check()` / `.uncheck()` | `await locator.check()` / `.uncheck()` |
| `.select('value')` | `await locator.selectOption('value')` |
| `.scrollTo()` | `await locator.scrollIntoViewIfNeeded()` |
| `.trigger('event')` | `await locator.dispatchEvent('event')` |
| `.focus()` / `.blur()` | `await locator.focus()` / `.blur()` |

### Assertions

| Cypress | Playwright |
|---|---|
| `.should('be.visible')` | `await expect(locator).toBeVisible()` |
| `.should('not.exist')` | `await expect(locator).toHaveCount(0)` (`not.toBeVisible()` also passes for hidden elements) |
| `.should('have.text', 'x')` | `await expect(locator).toHaveText('x')` |
| `.should('contain', 'x')` | `await expect(locator).toContainText('x')` |
| `.should('have.value', 'x')` | `await expect(locator).toHaveValue('x')` |
| `.should('have.attr', 'x', 'y')` | `await expect(locator).toHaveAttribute('x', 'y')` |
| `.should('have.class', 'x')` | `await expect(locator).toHaveClass(/x/)` |
| `.should('be.disabled')` / `('be.checked')` | `toBeDisabled()` / `toBeChecked()` |
| `.should('have.length', n)` | `await expect(locator).toHaveCount(n)` |
| `cy.url().should('include', '/x')` | `await expect(page).toHaveURL(/\/x/)` |
| `cy.title().should('eq', 'x')` | `await expect(page).toHaveTitle('x')` |

### Network

| Cypress | Playwright |
|---|---|
| `cy.intercept('GET', '/api/*', { body: data })` | `await page.route('**/api/*', route => route.fulfill({ json: data }))` |
| `cy.intercept('POST', '/api/*').as('save')` + `cy.wait('@save')` | `const save = page.waitForResponse('**/api/*');` before the action, then `await save` |

### Fixtures, hooks and config

| Cypress | Playwright |
|---|---|
| `cy.fixture('data.json')` | `import data from './test-data/data.json'` |
| `Cypress.Commands.add('login', ...)` | `test.extend({ authenticatedPage: ... })` or the storageState setup project |
| `beforeEach(() => ...)` | `test.beforeEach(async ({ page }) => ...)` |
| `before(() => ...)` | `test.beforeAll(async () => ...)` (no `page`; prefer fixtures) |
| `baseUrl` | `use.baseURL` |
| `defaultCommandTimeout` | `use.actionTimeout` / `expect.timeout` |
| `video: true` | `use.video: 'on'` (or `'retain-on-failure'`) |
| `screenshotOnRunFailure` | `use.screenshot: 'only-on-failure'` |
| `retries: { runMode: 2 }` | `retries: 2` |

## 6. Selenium → Playwright

### Driver and navigation

| Selenium | Playwright |
|---|---|
| `new Builder().forBrowser('chrome').build()` / `driver.quit()` | none: the runner manages the browser per test |
| `driver.manage().setTimeouts(...)` | config `timeout`, `expect.timeout`, `use.actionTimeout` |
| `driver.get(url)` | `await page.goto(url)` |
| `navigate().back()` / `forward()` / `refresh()` | `page.goBack()` / `goForward()` / `reload()` |
| `getCurrentUrl()` / `getTitle()` | `page.url()` / `await page.title()`; in assertions `toHaveURL` / `toHaveTitle` |

### Locating elements

| Selenium | Direct | Preferred |
|---|---|---|
| `By.id('x')` | `page.locator('#x')` | role or label locator; `getByTestId` if the id is a test contract |
| `By.css('.x')` / `By.className('x')` | `page.locator('.x')` | `getByRole(...)` |
| `By.xpath('//div')` | `page.locator('xpath=//div')` | role-based |
| `By.name('x')` | `page.locator('[name=x]')` | `getByLabel(...)` |
| `By.linkText('x')` | `page.getByRole('link', { name: 'x' })` | same |
| `By.partialLinkText('x')` | `page.getByRole('link', { name: /x/ })` | same |
| `By.tagName('button')` | `page.getByRole('button')` | same, with a name |
| `findElement()` / `findElements()` | a locator (strict) / `locator.all()` or `toHaveCount()` | |

### Actions and reads

| Selenium | Playwright |
|---|---|
| `click()` | `await locator.click()` |
| `sendKeys('text')` | `await locator.fill('text')` |
| `sendKeys(Key.ENTER)` | `await locator.press('Enter')` |
| `clear()` | `await locator.clear()` |
| `submit()` | click the submit button or `press('Enter')` |
| `getText()` / `getAttribute('x')` | `textContent()` / `getAttribute('x')`; in assertions use `toHaveText` / `toHaveAttribute` |
| `isDisplayed()` / `isEnabled()` / `isSelected()` | in assertions: `toBeVisible()` / `toBeEnabled()` / `toBeChecked()` |

### Waits

| Selenium | Playwright |
|---|---|
| `wait.until(visibilityOf(el))` | `await expect(locator).toBeVisible()` |
| `wait.until(elementToBeClickable(el))` | `await locator.click()` (auto-waits for actionability) |
| `wait.until(presenceOf(el))` | `await expect(locator).toBeAttached()` |
| `wait.until(textToBe(el, 'x'))` | `await expect(locator).toHaveText('x')` |
| `Thread.sleep(3000)` | never; assert the awaited state |
| implicit waits | not needed |

### Advanced

| Selenium | Playwright |
|---|---|
| `Actions.moveToElement(el)` | `await locator.hover()` |
| `Actions.dragAndDrop(src, tgt)` | `await src.dragTo(tgt)` |
| `Actions.doubleClick(el)` / `contextClick(el)` | `dblclick()` / `click({ button: 'right' })` |
| `switchTo().frame(el)` / `defaultContent()` | `page.frameLocator('#frame')` / just use `page` |
| `switchTo().alert()` | `page.once('dialog', d => d.accept())`, registered before the action |
| `switchTo().window(handle)` | `const popup = page.waitForEvent('popup')` before the click, then `await popup` |
| `executeScript(js)` | `await page.evaluate(js)`; prefer locators and assertions |
| `takeScreenshot()` | `await page.screenshot({ path: 'x.png' })`; traces are richer for debugging |

### Structure

| Selenium (Jest / Mocha) | Playwright |
|---|---|
| `describe` / `it` | `test.describe` / `test('...', async ({ page }) => ...)` |
| `beforeAll` / `beforeEach` / `afterEach` | `test.beforeAll` / `test.beforeEach` / `test.afterEach`, or fixtures |

Key differences: no implicit waits (actions auto-wait), no driver management, built-in retrying assertions, parallel by default (tests must be isolated), traces instead of ad-hoc screenshots.

## 7. Coverage parity

A test name is a contract: the name declares the rule, the assertion proves it, everything else is flow.

For each old test:

1. Read its name: what rule did it claim?
2. Find the explicit assertion that proved it.
3. Check the new test has an equivalent proof.
4. No proof found: record it as an intentional drop or a gap in the migration report.

Legacy tests with unreadable names or assertions: favor clarity over strict parity, write down your best reading of the intent, and accept the short-term risk explicitly.

Run both suites against the same build before deleting anything, and compare: tests migrated, tests dropped (with reason), pass and fail per suite.

## 8. Clean up (with approval)

After all converted files pass and parity is reported, ask the user before:

- removing Cypress or Selenium dependencies from `package.json`;
- deleting old config files and directories;
- switching the CI workflow to Playwright;
- updating the README test commands.

## Report

- Files converted and tests migrated, per phase.
- Tests that need manual work, with the reason.
- Updated CI configuration.
- Before and after run results.
