# Template: search, filters, empty state

Seed searchable records with unique names so results do not depend on other tests. Replace every `{{placeholder}}`.

## Basic search

```ts
import { test, expect, uniqueName } from '../fixtures';

test.describe('Search', () => {
  test('finds a seeded record and opens it', async ({ page, api, cleanup }) => {
    const name = uniqueName('searchable');
    const res = await api.post('/api/{{entities}}', { data: { name } });
    expect(res.ok()).toBeTruthy();
    const { id } = await res.json();
    cleanup(`{{entity}} ${id}`, () => api.delete(`/api/{{entities}}/${id}`));

    await page.goto('/');
    await page.getByRole('searchbox', { name: /search/i }).fill(name);
    await page.keyboard.press('Enter');
    await expect(page).toHaveURL(new RegExp(`[?&]q=${encodeURIComponent(name)}`));
    const hit = page.getByRole('list', { name: /results/i }).getByRole('listitem').filter({ hasText: name });
    await expect(hit).toHaveCount(1);
    await hit.getByRole('link').click();
    await expect(page).toHaveURL(`/{{entities}}/${id}`);
  });

  test('pre-fills the box from the URL', async ({ page }) => {
    await page.goto('/search?q={{searchQuery}}');
    await expect(page.getByRole('searchbox', { name: /search/i })).toHaveValue('{{searchQuery}}');
  });

  test('treats markup in the query as text', async ({ page }) => {
    let dialogOpened = false;
    page.on('dialog', d => { dialogOpened = true; void d.dismiss(); });
    await page.goto('/');
    await page.getByRole('searchbox', { name: /search/i }).fill('<img src=x onerror=alert(1)>');
    await page.keyboard.press('Enter');
    await expect(page.getByText(/no results/i)).toBeVisible();
    expect(dialogOpened).toBe(false);
  });
});
```

## Filters

```ts
test.describe('Filters', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/search?q={{searchQuery}}');
  });

  test('category filter updates URL and results', async ({ page }) => {
    await page.getByRole('checkbox', { name: '{{category}}' }).check();
    await expect(page).toHaveURL(/category={{category}}/);
    await expect(page.getByRole('listitem').first()).toContainText('{{category}}');
  });

  test('price range keeps every result in range', async ({ page }) => {
    await page.getByRole('spinbutton', { name: /min.*price/i }).fill('{{minPrice}}');
    await page.getByRole('spinbutton', { name: /max.*price/i }).fill('{{maxPrice}}');
    await page.getByRole('button', { name: /apply|filter/i }).click();
    await expect(page).toHaveURL(/max_price={{maxPrice}}/);
    const prices = page.getByTestId('item-price');
    await expect(prices.first()).toBeVisible();
    await expect.poll(async () =>
      (await prices.allTextContents()).every(t => parseFloat(t.replace(/[^0-9.]/g, '')) <= {{maxPrice}}),
    ).toBe(true);
  });

  test('chips show and remove active filters', async ({ page }) => {
    await page.getByRole('checkbox', { name: '{{category}}' }).check();
    await page.getByRole('button', { name: /remove {{category}}/i }).click();
    await expect(page.getByRole('checkbox', { name: '{{category}}' })).not.toBeChecked();
    await expect(page).not.toHaveURL(/category=/);
  });

  test('clear all resets filters', async ({ page }) => {
    await page.getByRole('checkbox', { name: '{{category}}' }).check();
    await page.getByRole('button', { name: /clear all filters/i }).click();
    await expect(page.getByRole('checkbox', { name: '{{category}}' })).not.toBeChecked();
  });
});
```

## Empty state

```ts
test.describe('Empty state', () => {
  test('no-match query shows guidance', async ({ page }) => {
    await page.goto(`/search?q=${uniqueName('no-match')}`);
    await expect(page.getByRole('heading', { name: /no results|nothing found/i })).toBeVisible();
    await expect(page.getByText(/try.*different|adjust/i)).toBeVisible();
  });

  test('filters with no results offer to clear them', async ({ page }) => {
    await page.goto('/search?q={{searchQuery}}&category={{emptyCategory}}');
    await page.getByRole('button', { name: /clear.*filter/i }).click();
    await expect(page.getByRole('listitem').first()).toBeVisible();
    await expect(page.getByText(/no results/i)).toBeHidden();
  });

  test('a failed search shows an error, not "no results"', async ({ page, apiErrors }) => {
    apiErrors.allow(/\/api\/search/);
    await page.route('**/api/search*', route => route.abort('failed'));
    await page.goto('/search?q={{searchQuery}}');
    await expect(page.getByText(/error|something went wrong/i)).toBeVisible();
    await expect(page.getByText(/no results/i)).toHaveCount(0);
  });
});
```

`page.route` is used here only to simulate the network failing; the app itself is not mocked.

## Pagination and sorting (outline)

- Seed one more record than the page size; assert the second page shows exactly the overflow record by name.
- Sort: seed two records whose order you know, sort, assert their relative order with `toHaveText([...])` on the list items.

## Variants

| Variant | Proves |
|---|---|
| Seeded hit | search, URL state and navigation to the detail page |
| URL pre-fill | deep links work |
| Markup in query | input is not executed |
| Category, price, chips, clear all | filters change URL and results consistently |
| No match, clear filters | empty state guides the user |
| Network failure | error state is distinct from empty state |
