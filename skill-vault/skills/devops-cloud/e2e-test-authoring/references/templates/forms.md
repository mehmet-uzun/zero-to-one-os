# Template: forms

Validation, multi-step wizards and file upload. Replace every `{{placeholder}}`; paths are relative to `baseURL`.

## Validation

```ts
import { test, expect } from '../fixtures';

test.describe('Form validation', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/{{formPath}}');
  });

  test('errors clear once valid data is entered', async ({ page }) => {
    await page.getByRole('button', { name: /submit/i }).click();
    await expect(page.getByText(/{{requiredField}} is required/i)).toBeVisible();
    await page.getByRole('textbox', { name: /{{requiredField}}/i }).fill('{{validValue}}');
    await page.getByRole('button', { name: /submit/i }).click();
    await expect(page.getByText(/{{requiredField}} is required/i)).toBeHidden();
  });

  test('invalid email is flagged on blur', async ({ page }) => {
    const email = page.getByRole('textbox', { name: /email/i });
    await email.fill('bad@');
    await email.blur();
    await expect(page.getByText(/valid email/i)).toBeVisible();
  });

  test('password must be long enough and confirmed', async ({ page }) => {
    const password = page.getByRole('textbox', { name: /^password$/i });
    await password.fill('abc');
    await password.blur();
    await expect(page.getByText(/at least \d+ characters/i)).toBeVisible();

    await password.fill('{{validPassword}}');
    await page.getByRole('textbox', { name: /confirm password/i }).fill('different');
    await page.getByRole('textbox', { name: /confirm password/i }).blur();
    await expect(page.getByText(/passwords do not match/i)).toBeVisible();
  });

  test('errors are announced and tied to their field', async ({ page }) => {
    await page.getByRole('button', { name: /submit/i }).click();
    const email = page.getByRole('textbox', { name: /email/i });
    await expect(email).toHaveAttribute('aria-invalid', 'true');
    await expect(email).toHaveAccessibleDescription(/required|valid email/i);
  });

  test('over-long input is rejected', async ({ page }) => {
    const field = page.getByRole('textbox', { name: /{{field}}/i });
    await field.fill('A'.repeat({{maxLength}} + 1));
    await field.blur();
    await expect(page.getByText(/too long|max/i)).toBeVisible();
  });
});
```

`toHaveAccessibleDescription` checks the `aria-describedby` link from the user's point of view, without reading attributes by hand.

## Multi-step wizard

```ts
import type { Page } from '@playwright/test';

async function completeStep1(page: Page) {
  await page.getByRole('textbox', { name: /first name/i }).fill('{{firstName}}');
  await page.getByRole('textbox', { name: /last name/i }).fill('{{lastName}}');
  await page.getByRole('textbox', { name: /email/i }).fill('{{email}}');
  await page.getByRole('button', { name: /next/i }).click();
}

async function completeStep2(page: Page) {
  await page.getByRole('combobox', { name: /{{step2Field}}/i }).selectOption('{{step2Value}}');
  await page.getByRole('button', { name: /next/i }).click();
}

test.describe('Wizard', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/{{wizardPath}}');
  });

  test('completes all steps and submits', async ({ page }) => {
    await test.step('step 1: personal details', () => completeStep1(page));
    await test.step('step 2: details', () => completeStep2(page));
    await test.step('review and submit', async () => {
      await expect(page.getByText('{{firstName}}')).toBeVisible();
      await page.getByRole('button', { name: /submit|finish/i }).click();
      await expect(page).toHaveURL(/\/{{successPath}}/);
    });
  });

  test('indicator marks the current step', async ({ page }) => {
    await expect(page.getByRole('listitem', { name: /step 1/i })).toHaveAttribute('aria-current', 'step');
    await completeStep1(page);
    await expect(page.getByRole('listitem', { name: /step 2/i })).toHaveAttribute('aria-current', 'step');
  });

  test('back keeps entered data', async ({ page }) => {
    await completeStep1(page);
    await page.getByRole('button', { name: /back|previous/i }).click();
    await expect(page.getByRole('textbox', { name: /first name/i })).toHaveValue('{{firstName}}');
  });

  test('browser back keeps entered data', async ({ page }) => {
    await completeStep1(page);
    await page.goBack();
    await expect(page.getByRole('textbox', { name: /first name/i })).toHaveValue('{{firstName}}');
  });

  test('required fields block the next step', async ({ page }) => {
    await page.getByRole('button', { name: /next/i }).click();
    await expect(page.getByText(/first name.*required/i)).toBeVisible();
    await expect(page.getByRole('listitem', { name: /step 1/i })).toHaveAttribute('aria-current', 'step');
  });

  test('later steps are locked until earlier ones are done', async ({ page }) => {
    await expect(page.getByRole('button', { name: /step 3/i })).toBeDisabled();
  });
});
```

## File upload

```ts
import path from 'node:path';

const validFile = path.resolve('e2e/test-data/{{validFileName}}');

test.describe('File upload', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/{{uploadPath}}');
  });

  test('uploads one file', async ({ page }) => {
    await page.getByLabel(/choose file|upload/i).setInputFiles(validFile);
    await expect(page.getByText('{{validFileName}}')).toBeVisible();
    const uploaded = page.waitForResponse(r => r.url().includes('/api/{{uploadEndpoint}}') && r.ok());
    await page.getByRole('button', { name: /upload/i }).click();
    await uploaded;
    await expect(page.getByRole('status')).toContainText(/uploaded/i);
  });

  test('uploads several files', async ({ page }) => {
    await page.getByLabel(/choose file|upload/i).setInputFiles([validFile, validFile]);
    await expect(page.getByRole('listitem').filter({ hasText: '{{validFileName}}' })).toHaveCount(2);
  });

  test('removes a queued file', async ({ page }) => {
    await page.getByLabel(/choose file|upload/i).setInputFiles(validFile);
    await page.getByRole('button', { name: /remove {{validFileName}}/i }).click();
    await expect(page.getByText('{{validFileName}}')).toHaveCount(0);
  });

  test('rejects an oversized file', async ({ page }) => {
    await page.getByLabel(/choose file|upload/i).setInputFiles({
      name: 'big.bin',
      mimeType: '{{acceptedMimeType}}',
      buffer: Buffer.alloc(({{maxFileSizeMb}} + 1) * 1024 * 1024),
    });
    await expect(page.getByText(/too large|max.*size/i)).toBeVisible();
  });

  test('rejects an unsupported type', async ({ page }) => {
    await page.getByLabel(/choose file|upload/i).setInputFiles({
      name: 'test.exe', mimeType: 'application/octet-stream', buffer: Buffer.from('data'),
    });
    await expect(page.getByText(/unsupported|not allowed/i)).toBeVisible();
  });
});
```

For a drop zone that wraps a hidden `<input type="file">`, call `setInputFiles` on that input; Playwright cannot synthesize an OS-level drag of a real file.

## Variants

| Variant | Proves |
|---|---|
| Required, format, length, confirmation | each rule shows its message |
| Blur validation | errors appear before submit |
| Accessible errors | `aria-invalid` and description reach assistive tech |
| Wizard happy path, indicator, back, browser back | data survives navigation |
| Locked steps | no skipping ahead |
| Upload one, many, remove | queue behavior |
| Oversized, wrong type | client-side limits enforced |
