# Template: account settings

Settings tests change the account they run as. Run them as a **disposable user** created for the test through the API and signed in through its own storage state, never as the shared account from the setup project. Replace every `{{placeholder}}`.

## Disposable user fixture

```ts
// e2e/fixtures/temp-user.ts
import { randomUUID } from 'node:crypto';
import type { Page } from '@playwright/test';
import { test as appTest, expect, uniqueName } from '../fixtures';

type TempUser = { email: string; password: string };

export const test = appTest.extend<{ tempUser: TempUser; tempUserPage: Page }>({
  tempUser: async ({ api, cleanup }, use) => {
    const user = { email: `${uniqueName('user')}@example.test`, password: `Pw-${randomUUID()}` };
    const res = await api.post('/api/{{usersEndpoint}}', { data: user });
    expect(res.ok()).toBeTruthy();
    const { id } = await res.json();
    cleanup(`user ${id}`, () => api.delete(`/api/{{usersEndpoint}}/${id}`));
    await use(user);
  },

  tempUserPage: async ({ browser, baseURL, tempUser }, use) => {
    const context = await browser.newContext({ baseURL, storageState: { cookies: [], origins: [] } });
    const page = await context.newPage();
    await page.goto('/login');
    await page.getByLabel('Email').fill(tempUser.email);
    await page.getByLabel('Password').fill(tempUser.password);
    await page.getByRole('button', { name: 'Sign in' }).click();
    await expect(page).toHaveURL('/dashboard');
    await use(page);
    await context.close();
  },
});

export { expect };
```

`example.test` is a reserved domain, so no real mailbox ever receives mail for these users.

## Profile

```ts
import { randomUUID } from 'node:crypto';
import { test, expect } from '../fixtures/temp-user';
import { uniqueName } from '../fixtures';

test.describe('Profile', () => {
  test.beforeEach(async ({ tempUserPage: page }) => {
    await page.goto('/settings/profile');
  });

  test('updates the display name everywhere', async ({ tempUserPage: page }) => {
    const name = uniqueName('Name');
    await page.getByRole('textbox', { name: /display name|full name/i }).fill(name);
    await page.getByRole('button', { name: /save|update/i }).click();
    await expect(page.getByRole('status')).toContainText(/saved|updated/i);
    await expect(page.getByRole('navigation').getByText(name)).toBeVisible();
    await page.reload();
    await expect(page.getByRole('textbox', { name: /display name|full name/i })).toHaveValue(name);
  });

  test('rejects an invalid email', async ({ tempUserPage: page }) => {
    await page.getByRole('textbox', { name: /email/i }).fill('bad-email');
    await page.getByRole('button', { name: /save|update/i }).click();
    await expect(page.getByText(/valid email/i)).toBeVisible();
  });

  test('rejects an email that is already in use', async ({ tempUserPage: page, apiErrors }) => {
    apiErrors.allow(/\/api\/{{profileEndpoint}}/);
    await page.getByRole('textbox', { name: /email/i }).fill(process.env.E2E_USER_EMAIL!);
    await page.getByRole('button', { name: /save|update/i }).click();
    await expect(page.getByRole('alert')).toContainText(/already in use|taken/i);
  });

  test('uploads an avatar', async ({ tempUserPage: page }) => {
    await page.getByLabel(/avatar|photo/i).setInputFiles('e2e/test-data/{{avatarFile}}');
    await expect(page.getByRole('img', { name: /avatar preview/i })).toBeVisible();
    await page.getByRole('button', { name: /save|apply/i }).click();
    await expect(page.getByRole('status')).toContainText(/avatar updated|saved/i);
  });
});
```

## Password change

```ts
test.describe('Password change', () => {
  test.beforeEach(async ({ tempUserPage: page }) => {
    await page.goto('/settings/security');
  });

  test('new password works on the next login', async ({ tempUserPage: page, tempUser }) => {
    const next = `Pw-${randomUUID()}`;
    await page.getByRole('textbox', { name: /current password/i }).fill(tempUser.password);
    await page.getByRole('textbox', { name: /^new password$/i }).fill(next);
    await page.getByRole('textbox', { name: /confirm.*password/i }).fill(next);
    await page.getByRole('button', { name: /change password|update password/i }).click();
    await expect(page.getByRole('status')).toContainText(/password.*(changed|updated)/i);

    await page.getByRole('button', { name: /user menu/i }).click();
    await page.getByRole('menuitem', { name: /sign out/i }).click();
    await page.getByLabel('Email').fill(tempUser.email);
    await page.getByLabel('Password').fill(next);
    await page.getByRole('button', { name: 'Sign in' }).click();
    await expect(page).toHaveURL('/dashboard');
  });

  test('wrong current password is refused', async ({ tempUserPage: page, apiErrors }) => {
    apiErrors.allow(/\/api\/{{passwordEndpoint}}/);
    await page.getByRole('textbox', { name: /current password/i }).fill('wrong-password');
    await page.getByRole('textbox', { name: /^new password$/i }).fill('{{strongPassword}}');
    await page.getByRole('textbox', { name: /confirm.*password/i }).fill('{{strongPassword}}');
    await page.getByRole('button', { name: /change password/i }).click();
    await expect(page.getByRole('alert')).toContainText(/current password.*incorrect|wrong password/i);
  });

  test('confirmation must match and weak passwords are rejected', async ({ tempUserPage: page }) => {
    const next = page.getByRole('textbox', { name: /^new password$/i });
    await next.fill('123');
    await next.blur();
    await expect(page.getByText(/too weak|at least \d+ characters/i)).toBeVisible();
    await next.fill('{{strongPassword}}');
    await page.getByRole('textbox', { name: /confirm.*password/i }).fill('mismatch');
    await page.getByRole('button', { name: /change password/i }).click();
    await expect(page.getByText(/passwords do not match/i)).toBeVisible();
  });

  test('strength meter reacts to input', async ({ tempUserPage: page }) => {
    const next = page.getByRole('textbox', { name: /^new password$/i });
    const meter = page.getByRole('meter', { name: /strength/i });
    await next.fill('weak');
    await expect(meter).toHaveAttribute('aria-valuenow', '{{weakScore}}');
    await next.fill('{{strongPassword}}');
    await expect(meter).toHaveAttribute('aria-valuenow', '{{strongScore}}');
  });
});
```

## Variants

| Variant | Proves |
|---|---|
| Name update | saved, shown in navigation, survives reload |
| Invalid or taken email | client and server validation |
| Avatar | upload, preview, save |
| Password change | new password works; old flow verified end to end |
| Wrong current, mismatch, weak | each rule enforced |
| Strength meter | feedback exposed to assistive tech |
