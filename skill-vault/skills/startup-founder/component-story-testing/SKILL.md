---
name: component-story-testing
description: "Test UI components in isolation inside the app's own dev server: story gallery, mount fixture, prop updates, callback checks, component screenshots, no separate component runtime. Bileşen testi, story galerisi, izole bileşen, mount, bileşen ekran görüntüsü."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Component story testing

Test UI components with ordinary Playwright tests against a small **story gallery** page served by the app's own dev server, through the built-in `mount` fixture of `@playwright/test`: no extra test runner, bundler integration or component-testing package.

## When to use

- Testing React or Vue components in isolation: states, props, callbacks, prop transitions, network-dependent rendering.
- Component-level screenshots for visual comparison.
- Migrating off `@playwright/experimental-ct-react` / `-vue` ([references/migration.md](references/migration.md)).

## When not to use

- Full user journeys across pages, auth and backend: use `e2e-test-authoring`.
- Pure logic with no rendering: use the project's unit test runner.
- Exploring or debugging a running page by hand: use `browser-cli-driver`.

## Requirements

- `@playwright/test` 1.62 or later (the `mount` fixture and the stories model arrived in 1.62; typed story ids through the `Stories` registry in 1.63).
- React 18+ (`createRoot`) or Vue 3.
- An app on Vite serves the gallery with its existing dev server. Anything else (Next.js, webpack, no dev server) needs `vite` and the framework plugin as devDependencies for a small standalone server; installing them needs the user's approval.
- No paid service.

## Concept

- A **story** is a tiny wrapper component that embeds the component under test in one specific scenario: hard-coded props, mock data, providers, recorded callbacks. Stories live next to the component in `*.story.tsx` (or `.ts` / `.jsx` / `.js` / `.vue`) files; each named export is one story.
- The **gallery** is one page you implement to [references/gallery-spec.md](references/gallery-spec.md): it exposes `window.mount(params)` / `window.unmount()` that render a story, resolved from your story files (for example with `import.meta.glob`), into `#root`. It is framework-specific and yours to own; there is no template to copy for it.
- Tests are plain Playwright tests. The built-in **`mount(storyId, props?)` fixture** drives the gallery's `window.mount` and returns a `Locator` for the gallery root (`#root`). Scope queries from there: `component.getByRole('button').click()`, not `component.click()`. Nothing to scaffold for it.

Everything the component needs is set up *inside the story* (it runs in the browser); everything the test asserts must be observable *through the page* (DOM, URL, network). Where the component takes callbacks, the story creates the state, provides the callbacks and records the state into a hidden form for the test to assert on. `mount(id, props)` passes plain serializable `props` to the story.

## Steps

1. **Detect the framework and bundler.** React or Vue decides which framework notes and example story to follow.
   - **App runs on Vite** (has `vite.config.*`): the existing dev server serves the gallery at `/playwright/gallery/index.html`. Vite serves any `.html` under the project root, the app's plugins, aliases and CSS apply automatically, and `vite build` ignores it. No extra server.
   - **Anything else**: run a small standalone dev server (for example Vite) for the gallery page and point `baseURL` at it.
2. **Implement the gallery** to [references/gallery-spec.md](references/gallery-spec.md): a page under `<project>/playwright/gallery/` that renders the requested story into `#root`. Start from the worked example there and the framework notes in [references/react.md](references/react.md) or [references/vue.md](references/vue.md). Keep story discovery (`import.meta.glob`) and the framework mount in this one file; it is the only framework-specific glue, so keep it small. Import the app's global CSS the way the app's own entry does.
3. **Configure Playwright.** Add to `playwright.config.ts` (merge into existing `projects` / `webServer` instead of replacing them):

   ```ts
   projects: [
     {
       name: 'components',
       testDir: './tests/components',
       use: { ...devices['Desktop Chrome'], baseURL: 'http://localhost:5173/playwright/gallery/index.html', serviceWorkers: 'block', reuseContext: true },
     },
   ],
   webServer: {
     command: 'npm run dev',                                       // or: npx vite --config playwright/vite.config.ts
     url: 'http://localhost:5173/playwright/gallery/index.html',   // standalone server: http://localhost:3100/playwright/gallery/index.html
     reuseExistingServer: !process.env.CI,
   },
   ```

   Match the port to the dev server. `mount` navigates to `baseURL`, so `baseURL` is the gallery URL. `serviceWorkers: 'block'` stops the app's own service worker from serving cached responses that would shadow `page.route()` mocks. `reuseContext: true` reuses the browser context across tests in a worker, as the old component-testing runtime did, which speeds up component suites considerably.
4. **Write a first story** next to an existing component, modeled on [templates/react/Button.story.tsx](templates/react/Button.story.tsx) or [templates/vue/Button.story.ts](templates/vue/Button.story.ts).
5. **Write a first spec**, modeled on [templates/react/button.spec.ts](templates/react/button.spec.ts), importing `test` / `expect` from `@playwright/test`.
6. **Run** `npx playwright test --project=components`. Open `http://localhost:5173/playwright/gallery/index.html` in a browser to eyeball the stories.

## Conventions

- Story id: path under `src/` without the `.story.*` extension, plus the export name. `src/components/Button.story.tsx` export `Primary` → `components/Button/Primary`. Any unique suffix works too: `mount('Button/Primary')`. A `.story.vue` single-file component is one story, addressed by its path alone (its `default` export). With gallery types ([references/typing.md](references/typing.md)) ids are prefixed with the package name: `acme-ui/components/Button/Primary`.
- One export per scenario. Prefer a new story export over parameterizing an existing one: stories are greppable, reviewable documentation of component states.

## Testing patterns

Examples are React; Vue differs only in story syntax.

### Callbacks and events

The story owns the state and provides the callbacks; it records the state into a hidden form next to the component. Tests perform operations and assert on the recorded values:

```tsx
export const Stateful = () => {
  const [expanded, setExpanded] = useState(false);
  return <>
    <Expandable expanded={expanded} setExpanded={setExpanded} title="Title">Details</Expandable>
    <form hidden><input data-testid="expanded" readOnly value={String(expanded)} /></form>
  </>;
};
```

```ts
test('click should expand', async ({ mount }) => {
  const component = await mount('components/Expandable/Stateful');
  await component.getByRole('button').click();
  await expect(component.getByTestId('expanded')).toHaveValue('true');
});
```

The whole scenario stays in the browser: no callback marshalling, the story doubles as documentation, and the recorded state is visible when eyeballing the gallery. Record each observed value in its own `data-testid` input (`String(...)`, or `JSON.stringify(...)` for payloads) and assert with `toHaveValue()`, a web-first assertion that retries until the state lands. The negative direction works the same way: perform the operation, then assert the value did **not** change.

### Per-test props

When a scenario is genuinely parametric (for example a boundary-value sweep), pass props as the second argument; the gallery hands them to the story. Keep them plain serializable data; callbacks belong inside the story.

```tsx
export const WithTitle = ({ title = 'Default' }: { title?: string }) =>
  <Button title={title} />;
```

```ts
const component = await mount('components/Button/WithTitle', { title: 'Hello' });
```

Props can be type-checked in two optional ways ([references/typing.md](references/typing.md)): pass the story type as a template argument (`mount<typeof WithTitle>('components/Button/WithTitle', { title: 'Hello' })`, no setup), or generate gallery types with a small Vite plugin so the id itself is typed, with autocomplete and rename safety. Vue stories must also declare the props at runtime (`Typed props` in [references/vue.md](references/vue.md)).

### Prop transitions with `update()`

To test how a component reacts to a prop change **without remounting** (state preserved), call `component.update(newProps)`; it re-renders the same story with new props on the existing root:

```ts
const component = await mount('components/Counter/Default', { value: 1 });
await expect(component.getByTestId('value')).toHaveText('1');
await component.update({ value: 2 });
await expect(component.getByTestId('value')).toHaveText('2');
```

This requires the gallery to reuse its root or instance ([references/gallery-spec.md](references/gallery-spec.md)); state survives as long as the story stays the same.

### Several states in one test

Each `mount()` navigates fresh, so tests stay isolated and mounting several stories in one test is cheap:

```ts
await expect(await mount('Button/Primary')).toHaveScreenshot('primary.png');
await expect(await mount('Button/Disabled')).toHaveScreenshot('disabled.png');
```

For visual comparison, screenshot the returned root locator (as above), not the page, so browser chrome and surrounding layout are not part of the assertion.

### Network mocking

Use `page.route()` as usual and register routes **before** `mount()`, since mounting navigates. `serviceWorkers: 'block'` keeps the app's service worker from shadowing the routes. Teams with MSW handler libraries can start the worker inside a story or decorator instead.

### Debugging stories

Open the gallery URL (`baseURL`) in a browser and call `await window.mount({ story: 'components/Button/Primary' })` from the devtools console; that is exactly what the `mount` fixture does. An unknown story rejects `window.mount`, which surfaces as the test's `mount()` throwing with a real stack. For browsing without the console, give the gallery an optional index page.

## Decision points

- **Monorepos and non-`src` layouts:** change the glob and the id derivation in the gallery to match, and prefix ids with the package name ([references/typing.md](references/typing.md)).
- **Global providers** (theme, i18n, store, router): create a shared decorator helper and wrap components in stories; see [references/react.md](references/react.md) or [references/vue.md](references/vue.md). Keep the decorator out of the gallery so wrapping stays visible per story.

## Verification

- `npx playwright test --project=components` passes, and a deliberately broken expectation (for example the wrong recorded value) fails, proving the assertion reaches the story.
- `mount('<unknown id>')` throws with "Unknown story", proving the gallery rejects instead of rendering nothing.
- An `update()` test keeps component-internal state (the gallery reuses its root).
- The gallery URL renders the stories in a normal browser.

## Pitfalls

- Recreating the root on every `window.mount` call (or navigating) resets state and breaks `update()`.
- A render error swallowed by the framework makes `mount()` succeed on a blank root; flush synchronously (React `flushSync`) so errors reject the promise.
- Routes registered after `mount()` miss the requests made during mounting.
- Story ids are strings: renaming or moving a story breaks specs at runtime, and suffix matching can silently pick another story after a rename. Gallery types turn registered ids into a compile-time check.
- Importing a story module into the spec at runtime pulls React or Vue and CSS into the Node test process; use `import type` only.
- Tailwind or other path-based CSS scanning must include `*.story.*` files, or story-only classes are missing.

## References

- [references/gallery-spec.md](references/gallery-spec.md): the gallery contract to implement (start here).
- [references/typing.md](references/typing.md): optional typing for `mount`, explicit story types or generated gallery types with the Vite plugin.
- [references/react.md](references/react.md): React notes: providers, StrictMode, CSS, data fetching.
- [references/vue.md](references/vue.md): Vue notes: render-function and single-file-component stories, plugins.
- [references/migration.md](references/migration.md): migrating off `@playwright/experimental-ct-react` / `-vue`.
- `templates/react/`, `templates/vue/`: example story and spec files.
