# Template: authentication

Login, logout and role-based access. Replace every `{{placeholder}}`; paths are relative to `baseURL`. Signed-out tests clear `storageState` at `describe` level; role tests use one saved state per role from the setup project ([../setup.md](../setup.md)). Credentials come from environment variables only.

## Login

```ts
import { test, expect } from '../fixtures';

const user = { email: process.env.E2E_USER_EMAIL!, password: process.env.E2E_USER_PASSWORD! };

test.describe('Login', () => {
  test.use({ storageState: { cookies: [], origins: [] } });

  test.beforeEach(async ({ page }) => {
    await page.goto('/login');
  });

  test('logs in with valid credentials', async ({ page }) => {
    await page.getByRole('textbox', { name: /email/i }).fill(user.email);
    await page.getByRole('textbox', { name: /password/i }).fill(user.password);
    await page.getByRole('button', { name: /sign in/i }).click();
    await expect(page).toHaveURL('/dashboard');
    await expect(page.getByRole('heading', { name: /dashboard/i })).toBeVisible();
  });

  test('remember me sets a long-lived session cookie', async ({ page, context }) => {
    await page.getByRole('textbox', { name: /email/i }).fill(user.email);
    await page.getByRole('textbox', { name: /password/i }).fill(user.password);
    await page.getByRole('checkbox', { name: /remember me/i }).check();
    await page.getByRole('button', { name: /sign in/i }).click();
    await expect(page).toHaveURL('/dashboard');
    const session = (await context.cookies()).find(c => c.name === '{{sessionCookieName}}');
    expect(session?.expires).toBeGreaterThan(Date.now() / 1000 + 86_400);
  });

  test('social login redirects to the provider', async ({ page }) => {
    // Assert the redirect only; never automate a real third-party login.
    const request = page.waitForRequest(/{{oauthProviderHost}}/);
    await page.getByRole('button', { name: /continue with {{providerName}}/i }).click();
    expect((await request).url()).toContain('{{oauthClientIdParam}}');
  });

  test('wrong password shows an error and stays on login', async ({ page, apiErrors }) => {
    apiErrors.allow(/\/api\/{{loginEndpoint}}/);       // 401 is expected here
    await page.getByRole('textbox', { name: /email/i }).fill(user.email);
    await page.getByRole('textbox', { name: /password/i }).fill('wrong-password');
    await page.getByRole('button', { name: /sign in/i }).click();
    await expect(page.getByRole('alert')).toContainText(/invalid.*credentials/i);
    await expect(page).toHaveURL('/login');
  });

  test('empty submission shows field validation', async ({ page }) => {
    await page.getByRole('button', { name: /sign in/i }).click();
    await expect(page.getByRole('textbox', { name: /email/i })).toBeFocused();
    await expect(page.getByText(/email is required/i)).toBeVisible();
  });
});
```

Account lockout after N failures changes the account: run it only against a disposable user created through the API in that test.

## Logout

```ts
test.describe('Logout', () => {
  test('signs out from the user menu', async ({ page }) => {
    await page.goto('/dashboard');
    await page.getByRole('button', { name: /user menu/i }).click();
    await page.getByRole('menuitem', { name: /sign out/i }).click();
    await expect(page).toHaveURL('/login');
  });

  test('protected pages redirect to login after logout', async ({ page, context }) => {
    await page.goto('/dashboard');
    await page.getByRole('button', { name: /user menu/i }).click();
    await page.getByRole('menuitem', { name: /sign out/i }).click();
    await expect(page).toHaveURL('/login');
    const session = (await context.cookies()).find(c => c.name === '{{sessionCookieName}}');
    expect(session).toBeUndefined();
    await page.goto('/dashboard');
    await expect(page).toHaveURL(/\/login/);
  });

  test('logout invalidates other tabs', async ({ page, context }) => {
    const second = await context.newPage();
    await page.goto('/dashboard');
    await second.goto('/dashboard');
    await page.getByRole('button', { name: /user menu/i }).click();
    await page.getByRole('menuitem', { name: /sign out/i }).click();
    await second.reload();
    await expect(second).toHaveURL(/\/login/);
  });
});
```

Logging out may revoke the server session behind the shared `storageState`. If it does, give logout tests their own login (a disposable user or a fresh UI login) so later tests keep a valid session.

## Role-based access

```ts
test.describe('Admin', () => {
  test.use({ storageState: 'e2e/.auth/admin.json' });

  test('admin reaches the admin panel', async ({ page }) => {
    await page.goto('/admin');
    await expect(page.getByRole('heading', { name: /admin/i })).toBeVisible();
  });

  test('admin sees user management', async ({ page }) => {
    await page.goto('/dashboard');
    await expect(page.getByRole('link', { name: /user management/i })).toBeVisible();
  });
});

test.describe('Member', () => {
  test.use({ storageState: 'e2e/.auth/member.json' });

  test('member is refused the admin panel', async ({ page, apiErrors }) => {
    apiErrors.allow(/\/api\/admin\//);
    await page.goto('/admin');
    await expect(page.getByRole('heading', { name: /403|forbidden|not authorized/i })).toBeVisible();
  });

  test('member does not see admin navigation', async ({ page }) => {
    await page.goto('/dashboard');
    await expect(page.getByRole('link', { name: /user management/i })).toHaveCount(0);
  });

  test('admin API rejects the member role', async ({ page }) => {
    const res = await page.request.get('/api/admin/users');   // uses the member's cookies
    expect(res.status()).toBe(403);
  });
});
```

## Variants

| Variant | Proves |
|---|---|
| Valid login | redirect to the dashboard |
| Remember me | long-lived session cookie |
| Social login | redirect to the provider with the right client id |
| Wrong password | alert, stays on login |
| Empty form | inline validation, focus on the first field |
| Logout | session cookie gone, protected pages redirect, other tabs signed out |
| Admin / member | UI and API both enforce the role |
