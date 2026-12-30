# Template: accessibility

Keyboard behavior, names and live regions, and automated contrast and WCAG scans. Automated scans find only part of the problems; keep the explicit keyboard and naming tests. Replace every `{{placeholder}}`. The axe tests need `@axe-core/playwright` (open source); for scans inside existing journeys use the fixture in [../a11y-fixture.md](../a11y-fixture.md).

## Keyboard

```ts
import { test, expect } from '../fixtures';

test.describe('Keyboard', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/{{pagePath}}');
  });

  test('first Tab reaches the skip link, which moves focus to main', async ({ page }) => {
    await page.keyboard.press('Tab');
    const skip = page.getByRole('link', { name: /skip to (main )?content/i });
    await expect(skip).toBeFocused();
    await page.keyboard.press('Enter');
    await expect(page.getByRole('main')).toBeFocused();
  });

  test('focused controls show a visible indicator', async ({ page }) => {
    const button = page.getByRole('button', { name: /{{buttonName}}/i });
    await button.focus();
    const indicator = await button.evaluate(el => {
      const s = getComputedStyle(el);
      return { outline: s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0, ring: s.boxShadow !== 'none' };
    });
    expect(indicator.outline || indicator.ring).toBe(true);
  });

  test('dialog traps focus and returns it on Escape', async ({ page }) => {
    const trigger = page.getByRole('button', { name: /{{dialogTrigger}}/i });
    await trigger.click();
    const dialog = page.getByRole('dialog');
    await expect(dialog).toBeVisible();
    for (let i = 0; i < 10; i++) {
      await page.keyboard.press('Tab');
      await expect(dialog.locator(':focus')).toHaveCount(1);   // focus never leaves the dialog
    }
    await page.keyboard.press('Escape');
    await expect(dialog).toBeHidden();
    await expect(trigger).toBeFocused();
  });

  test('arrow keys move between tabs', async ({ page }) => {
    await page.getByRole('tab').first().focus();
    await page.keyboard.press('ArrowRight');
    await expect(page.getByRole('tab').nth(1)).toBeFocused();
  });

  test('shortcut {{shortcutKey}} opens {{shortcutTarget}}', async ({ page }) => {
    await page.keyboard.press('{{shortcutKey}}');
    await expect(page.getByRole('{{shortcutTargetRole}}', { name: /{{shortcutTarget}}/i })).toBeVisible();
  });
});
```

## Names, landmarks, live regions

```ts
test.describe('Screen reader semantics', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/{{pagePath}}');
  });

  test('page has a meaningful title and exactly one main landmark', async ({ page }) => {
    await expect(page).toHaveTitle(/{{expectedTitle}}/i);
    await expect(page.getByRole('main')).toHaveCount(1);
  });

  test('landmarks and controls expose their structure', async ({ page }) => {
    // Partial aria snapshot: only what matters, regex for unstable parts.
    await expect(page.getByRole('navigation', { name: /main/i })).toMatchAriaSnapshot(`
      - link "Home"
      - link /Settings/
    `);
  });

  test('every button and form field has an accessible name', async ({ page }) => {
    for (const control of await page.getByRole('button').all())
      await expect(control).toHaveAccessibleName(/\S/);
    for (const field of await page.getByRole('textbox').all())
      await expect(field).toHaveAccessibleName(/\S/);
  });

  test('async updates are announced through a live region', async ({ page }) => {
    await page.getByRole('button', { name: /{{asyncTrigger}}/i }).click();
    await expect(page.getByRole('status')).toHaveText(/{{expectedAnnouncement}}/i);
  });

  test('disclosure state is exposed', async ({ page }) => {
    const toggle = page.getByRole('button', { name: /{{accordionItem}}/i });
    await expect(toggle).toHaveAttribute('aria-expanded', 'false');
    await toggle.click();
    await expect(toggle).toHaveAttribute('aria-expanded', 'true');
  });
});
```

## Automated scans

```ts
import AxeBuilder from '@axe-core/playwright';

test.describe('WCAG scans', () => {
  test('no color contrast violations', async ({ page }) => {
    await page.goto('/{{pagePath}}');
    await expect(page.getByRole('main')).toBeVisible();
    const results = await new AxeBuilder({ page }).withRules(['color-contrast']).analyze();
    expect(results.violations).toEqual([]);
  });

  test('validation errors keep sufficient contrast', async ({ page }) => {
    await page.goto('/{{formPath}}');
    await page.getByRole('button', { name: /submit/i }).click();
    await expect(page.getByRole('alert').first()).toBeVisible();
    const results = await new AxeBuilder({ page })
      .withRules(['color-contrast'])
      .include('[role="alert"]')
      .analyze();
    expect(results.violations).toEqual([]);
  });

  test('page passes WCAG 2.1 AA rules', async ({ page }) => {
    await page.goto('/{{pagePath}}');
    await expect(page.getByRole('main')).toBeVisible();
    const results = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
      .exclude('{{knownThirdPartyWidget}}')          // document every exclusion with a reason
      .analyze();
    const summary = results.violations.map(v => `${v.id} (${v.impact}): ${v.nodes.map(n => n.target.join(' ')).join(', ')}`);
    expect(summary).toEqual([]);
  });
});
```

## Variants

| Variant | Proves |
|---|---|
| Skip link, tab order | keyboard users reach content first |
| Focus indicator | focus is visible |
| Focus trap and return | dialogs are usable without a mouse |
| Arrow keys, shortcuts | composite widgets follow keyboard conventions |
| Title, one main landmark, aria snapshot | structure is exposed |
| Accessible names | no unlabeled controls |
| Live region, `aria-expanded` | dynamic state is announced |
| Contrast, WCAG AA scan | automated rules pass (with documented exclusions) |
