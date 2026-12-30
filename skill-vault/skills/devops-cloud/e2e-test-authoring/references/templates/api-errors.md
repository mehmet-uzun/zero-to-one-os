# Template: API error responses

Two layers: the API returns the right status and error shape (tests through the `request` fixture, no browser), and the UI handles failures gracefully (tests that make the network fail with `page.route`). Replace every `{{placeholder}}`; tokens come from environment variables.

## API contract

```ts
import { test, expect } from '@playwright/test';

const auth = { Authorization: `Bearer ${process.env.E2E_API_TOKEN}` };
const memberAuth = { Authorization: `Bearer ${process.env.E2E_MEMBER_API_TOKEN}` };

test.describe('API errors', () => {
  test('400 for an invalid body, with field details', async ({ request }) => {
    const res = await request.post('/api/{{entities}}', { headers: auth, data: { name: '' } });
    expect(res.status()).toBe(400);
    const body = await res.json();
    expect(body.errors ?? body.details).toBeDefined();
  });

  test('401 without a token', async ({ request }) => {
    const res = await request.get('/api/{{entities}}');
    expect(res.status()).toBe(401);
  });

  test('403 for a role without permission', async ({ request }) => {
    const res = await request.get('/api/admin/users', { headers: memberAuth });
    expect(res.status()).toBe(403);
  });

  test('404 for a missing resource', async ({ request }) => {
    const res = await request.get('/api/{{entities}}/{{nonExistentId}}', { headers: auth });
    expect(res.status()).toBe(404);
  });

  test('422 (or 400) for a missing required field', async ({ request }) => {
    const res = await request.post('/api/{{entities}}', { headers: auth, data: { description: 'no name' } });
    expect([400, 422]).toContain(res.status());
  });

  test('every error has the same JSON shape', async ({ request }) => {
    const responses = [
      await request.get('/api/{{entities}}/{{nonExistentId}}', { headers: auth }),
      await request.get('/api/{{entities}}'),
    ];
    for (const res of responses) {
      expect(res.status()).toBeGreaterThanOrEqual(400);
      expect(res.headers()['content-type']).toContain('application/json');
      const body = await res.json();
      expect(body.error ?? body.message ?? body.errors).toBeDefined();
    }
  });
});
```

`baseURL` in the config also applies to the `request` fixture. Rate-limit tests (429 with `Retry-After`) hammer a shared environment: run them only against an isolated instance and tag them so default runs skip them.

## UI handling of failures

`page.route` intercepts only requests the page makes; it cannot change what `page.request` or the `request` fixture receive. Use it to see how the UI reacts:

```ts
import { test, expect } from '../fixtures';

test.describe('UI on API failure', () => {
  test('500 shows a retryable error', async ({ page, apiErrors }) => {
    apiErrors.allow(/\/api\/{{entities}}/);
    await page.route('**/api/{{entities}}*', route =>
      route.fulfill({ status: 500, json: { error: 'Internal Server Error' } }));
    await page.goto('/{{entities}}');
    await expect(page.getByRole('alert')).toContainText(/something went wrong|try again/i);
    await expect(page.getByRole('button', { name: /retry|try again/i })).toBeVisible();
  });

  test('retry recovers once the API is back', async ({ page, apiErrors }) => {
    apiErrors.allow(/\/api\/{{entities}}/);
    let fail = true;
    await page.route('**/api/{{entities}}*', route =>
      fail ? route.fulfill({ status: 503, json: { error: 'Unavailable' } }) : route.continue());
    await page.goto('/{{entities}}');
    await expect(page.getByRole('alert')).toBeVisible();
    fail = false;
    await page.getByRole('button', { name: /retry|try again/i }).click();
    await expect(page.getByRole('alert')).toBeHidden();
  });

  test('401 mid-session sends the user to login', async ({ page, apiErrors }) => {
    apiErrors.allow(/\/api\//);
    await page.route('**/api/{{entities}}*', route => route.fulfill({ status: 401, json: { error: 'Unauthorized' } }));
    await page.goto('/{{entities}}');
    await expect(page).toHaveURL(/\/login/);
  });

  test('offline shows a network error, not empty data', async ({ page }) => {
    await page.route('**/api/{{entities}}*', route => route.abort('internetdisconnected'));
    await page.goto('/{{entities}}');
    await expect(page.getByText(/offline|network|connection/i)).toBeVisible();
    await expect(page.getByText(/no {{entities}}/i)).toHaveCount(0);
  });
});
```

Simulating failures of the app's own API with `page.route` tests the UI's error handling only; keep the real API covered by the contract tests above and by normal journeys.

## Variants

| Variant | Proves |
|---|---|
| 400, 401, 403, 404, 422 | the API rejects with the right status |
| Consistent shape | clients can parse every error |
| 500 with retry | users see a recoverable error |
| Recovery | retry works once the API returns |
| 401 mid-session | expired sessions lead to login |
| Offline | network errors differ from empty results |
