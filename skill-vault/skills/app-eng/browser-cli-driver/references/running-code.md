# Running custom Playwright code

Use `run-code` for scenarios the CLI commands do not cover. Prefer a plain command whenever one exists; never use `run-code` to bypass stale snapshot refs.

## Syntax

```bash
playwright-cli run-code "async page => {
  // Playwright code; page.context() gives the browser context
}"

playwright-cli run-code --filename=./my-script.js
```

The code must be a single function expression; it is wrapped in `(...)` and evaluated. `import`, `export` and `require` are not supported.

It runs in an isolated context, not a full Node.js environment: `require`, `process` and Node modules are unavailable. Timers (`setTimeout`, `setInterval`), `fetch`, `URL`, `Buffer`, `crypto`, `AbortController`, `TextEncoder` and `TextDecoder` are available.

## Geolocation and permissions

```bash
playwright-cli run-code "async page => {
  await page.context().grantPermissions(['geolocation']);
  await page.context().setGeolocation({ latitude: 51.5074, longitude: -0.1278 });
}"

playwright-cli run-code "async page => {
  await page.context().grantPermissions(['geolocation', 'notifications', 'camera', 'microphone']);
}"

playwright-cli run-code "async page => {
  await page.context().grantPermissions(['clipboard-read'], { origin: 'https://example.com' });
}"

playwright-cli run-code "async page => {
  await page.context().clearPermissions();
}"
```

## Media emulation

The `set-color-scheme`, `set-reduced-motion`, `set-forced-colors`, `set-contrast` and `set-media` commands cover most cases. The programmatic form:

```bash
playwright-cli run-code "async page => {
  await page.emulateMedia({ colorScheme: 'dark', reducedMotion: 'reduce' });
}"
```

## Waiting for a specific condition

Wait for the state the next step needs, never for a fixed time or for network silence:

```bash
# element hidden
playwright-cli run-code "async page => {
  await page.locator('.loading').waitFor({ state: 'hidden' });
}"

# app signals readiness
playwright-cli run-code "async page => {
  await page.waitForFunction(() => window.appReady === true);
}"

# a specific response, registered before the action that triggers it
playwright-cli run-code "async page => {
  const response = page.waitForResponse('**/api/data');
  await page.getByRole('button', { name: 'Load' }).click();
  return (await response).status();
}"
```

## Frames

```bash
playwright-cli run-code "async page => {
  const frame = page.locator('iframe#my-iframe').contentFrame();
  await frame.getByRole('button', { name: 'Accept' }).click();
}"

playwright-cli run-code "async page => {
  return page.frames().map(f => f.url());
}"
```

## Downloads

```bash
playwright-cli run-code "async page => {
  const downloadPromise = page.waitForEvent('download');
  await page.getByRole('link', { name: 'Download' }).click();
  const download = await downloadPromise;
  await download.saveAs('./downloaded-file.pdf');
  return download.suggestedFilename();
}"
```

## Clipboard

```bash
playwright-cli run-code "async page => {
  await page.context().grantPermissions(['clipboard-read']);
  return await page.evaluate(() => navigator.clipboard.readText());
}"

playwright-cli run-code "async page => {
  await page.evaluate(text => navigator.clipboard.writeText(text), 'Hello clipboard!');
}"
```

## Page information and evaluation

```bash
playwright-cli run-code "async page => ({ title: await page.title(), url: page.url(), viewport: page.viewportSize() })"

playwright-cli run-code "async page => {
  return await page.evaluate(() => ({
    userAgent: navigator.userAgent,
    language: navigator.language,
  }));
}"

# pass arguments into the page
playwright-cli run-code "async page => {
  const multiplier = 5;
  return await page.evaluate(m => document.querySelectorAll('li').length * m, multiplier);
}"
```

## Error handling

```bash
playwright-cli run-code "async page => {
  try {
    await page.getByRole('button', { name: 'Submit' }).click({ timeout: 1000 });
    return 'clicked';
  } catch (e) {
    return 'element not found';
  }
}"
```

## Multi-step flows

```bash
# log in with a test account and save the state (delete auth.json afterwards)
playwright-cli run-code "async page => {
  await page.goto('https://app.example.com/login');
  await page.getByRole('textbox', { name: 'Email' }).fill('qa-user@example.com');
  await page.getByRole('textbox', { name: 'Password' }).fill('test-only-password');
  await page.getByRole('button', { name: 'Sign in' }).click();
  await page.waitForURL('**/dashboard');
  await page.context().storageState({ path: 'auth.json' });
  return 'Login successful';
}"

# collect values from several pages of the app under test
playwright-cli run-code "async page => {
  const results = [];
  for (let i = 1; i <= 3; i++) {
    await page.goto(\`https://app.example.com/items?page=\${i}\`);
    results.push(...await page.locator('.item').allTextContents());
  }
  return results;
}"
```

`process.env` is not available inside `run-code`; for a real test account, fill the fields with `playwright-cli fill <ref> "$TEST_USER_EMAIL"` from the shell instead of embedding values in the code.
