# Template: create, update, delete

Each test seeds the entity it needs through the API and registers cleanup ([../setup.md](../setup.md)). Replace `{{entities}}` (route segment, plural) and the field names.

## Shared helper

```ts
import { test, expect, uniqueName } from '../fixtures';
import type { APIRequestContext } from '@playwright/test';

async function seedEntity(api: APIRequestContext, cleanup: (l: string, f: () => Promise<unknown>) => void, data = {}) {
  const res = await api.post('/api/{{entities}}', { data: { name: uniqueName('{{entity}}'), ...data } });
  expect(res.ok()).toBeTruthy();
  const entity = await res.json();
  cleanup(`{{entity}} ${entity.id}`, () => api.delete(`/api/{{entities}}/${entity.id}`));
  return entity as { id: string; name: string };
}
```

## Create

```ts
test.describe('Create {{entity}}', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/{{entities}}/new');
  });

  test('creates with valid data', async ({ page, api, cleanup }) => {
    const name = uniqueName('{{entity}}');
    await page.getByRole('textbox', { name: /name/i }).fill(name);
    await page.getByRole('textbox', { name: /description/i }).fill('{{description}}');
    await page.getByRole('combobox', { name: /category/i }).selectOption('{{category}}');
    const created = page.waitForResponse(r => r.url().endsWith('/api/{{entities}}') && r.request().method() === 'POST');
    await page.getByRole('button', { name: /create|save/i }).click();
    const { id } = await (await created).json();
    cleanup(`{{entity}} ${id}`, () => api.delete(`/api/{{entities}}/${id}`));

    await expect(page).toHaveURL(`/{{entities}}/${id}`);
    await expect(page.getByRole('heading', { name })).toBeVisible();
    await expect(page.getByRole('status')).toContainText(/created/i);
  });

  test('requires a name', async ({ page }) => {
    await page.getByRole('button', { name: /create|save/i }).click();
    await expect(page.getByText(/name is required/i)).toBeVisible();
    await expect(page).toHaveURL('/{{entities}}/new');
  });

  test('rejects a duplicate name', async ({ page, api, cleanup, apiErrors }) => {
    const existing = await seedEntity(api, cleanup);
    apiErrors.allow(/\/api\/{{entities}}$/);            // 409/422 expected
    await page.getByRole('textbox', { name: /name/i }).fill(existing.name);
    await page.getByRole('button', { name: /create|save/i }).click();
    await expect(page.getByRole('alert')).toContainText(/already exists|duplicate/i);
  });

  test('enforces the maximum name length', async ({ page }) => {
    const max = {{maxNameLength}};
    const field = page.getByRole('textbox', { name: /name/i });
    await field.fill('A'.repeat(max + 1));
    await expect(field).toHaveValue(new RegExp(`^A{0,${max}}$`));
  });

  test('cancel creates nothing', async ({ page }) => {
    const name = uniqueName('not-saved');
    await page.getByRole('textbox', { name: /name/i }).fill(name);
    await page.getByRole('button', { name: /cancel/i }).click();
    await expect(page).toHaveURL('/{{entities}}');
    await expect(page.getByRole('cell', { name })).toHaveCount(0);
  });
});
```

## Update

```ts
test.describe('Update {{entity}}', () => {
  test('edits through the form', async ({ page, api, cleanup }) => {
    const entity = await seedEntity(api, cleanup);
    const newName = uniqueName('renamed');
    await page.goto(`/{{entities}}/${entity.id}/edit`);
    await page.getByRole('textbox', { name: /name/i }).fill(newName);
    await page.getByRole('button', { name: /save|update/i }).click();
    await expect(page).toHaveURL(`/{{entities}}/${entity.id}`);
    await expect(page.getByRole('heading', { name: newName })).toBeVisible();
  });

  test('inline edit is cancelled with Escape', async ({ page, api, cleanup }) => {
    const entity = await seedEntity(api, cleanup);
    await page.goto(`/{{entities}}/${entity.id}`);
    await page.getByRole('button', { name: /edit name/i }).click();
    await page.getByRole('textbox', { name: /name/i }).fill('should-not-save');
    await page.keyboard.press('Escape');
    await expect(page.getByRole('heading', { name: entity.name })).toBeVisible();
  });

  test('warns before discarding unsaved changes', async ({ page, api, cleanup }) => {
    const entity = await seedEntity(api, cleanup);
    await page.goto(`/{{entities}}/${entity.id}/edit`);
    await page.getByRole('textbox', { name: /name/i }).fill('unsaved-change');
    await page.getByRole('link', { name: /cancel|back/i }).click();
    await expect(page.getByRole('dialog', { name: /unsaved changes/i })).toBeVisible();
    await page.getByRole('button', { name: /discard/i }).click();
    await expect(page.getByRole('heading', { name: entity.name })).toBeVisible();
  });

  test('reports a concurrent edit conflict', async ({ page, api, cleanup, apiErrors }) => {
    const entity = await seedEntity(api, cleanup);
    await page.goto(`/{{entities}}/${entity.id}/edit`);
    // Another user changes the record after the form loaded.
    const res = await api.put(`/api/{{entities}}/${entity.id}`, { data: { name: uniqueName('other') } });
    expect(res.ok()).toBeTruthy();
    apiErrors.allow(new RegExp(`/api/{{entities}}/${entity.id}$`));   // 409 expected
    await page.getByRole('textbox', { name: /name/i }).fill('my-change');
    await page.getByRole('button', { name: /save|update/i }).click();
    await expect(page.getByRole('alert')).toContainText(/conflict|modified by another/i);
  });
});
```

## Delete

```ts
test.describe('Delete {{entity}}', () => {
  test('deletes after confirmation', async ({ page, api, cleanup }) => {
    const entity = await seedEntity(api, cleanup);   // cleanup tolerates "already gone"
    await page.goto(`/{{entities}}/${entity.id}`);
    await page.getByRole('button', { name: /delete/i }).click();
    const dialog = page.getByRole('dialog', { name: /delete|confirm/i });
    await expect(dialog).toContainText(entity.name);
    await dialog.getByRole('button', { name: /delete|confirm/i }).click();
    await expect(page).toHaveURL('/{{entities}}');
    await expect(page.getByRole('link', { name: entity.name })).toHaveCount(0);
  });

  test('cancel keeps the entity', async ({ page, api, cleanup }) => {
    const entity = await seedEntity(api, cleanup);
    await page.goto(`/{{entities}}/${entity.id}`);
    await page.getByRole('button', { name: /delete/i }).click();
    await page.getByRole('dialog').getByRole('button', { name: /cancel/i }).click();
    await expect(page.getByRole('dialog')).toBeHidden();
    await expect(page.getByRole('heading', { name: entity.name })).toBeVisible();
  });

  test('type-to-confirm keeps the button disabled until the name matches', async ({ page, api, cleanup }) => {
    const entity = await seedEntity(api, cleanup);
    await page.goto(`/{{entities}}/${entity.id}`);
    await page.getByRole('button', { name: /delete/i }).click();
    const confirm = page.getByRole('dialog').getByRole('button', { name: /confirm|delete/i });
    await expect(confirm).toBeDisabled();
    await page.getByRole('textbox', { name: /type.*to confirm/i }).fill(entity.name);
    await expect(confirm).toBeEnabled();
  });
});
```

## Variants

| Variant | Proves |
|---|---|
| Valid create | entity exists, detail page shows it |
| Required, duplicate, max length | validation and server errors surface |
| Cancel | nothing persisted |
| Form and inline edit | change persisted; Escape restores |
| Unsaved changes | discard dialog protects edits |
| Conflict | concurrent change detected |
| Delete, cancel, type-to-confirm | deletion only after explicit confirmation |
