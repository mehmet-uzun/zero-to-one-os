# Browser and component UI tests

Test what the user sees and does, not implementation. A component test renders with the providers it has in production, interacts through accessible queries and `userEvent`, and asserts visible output and observable side effects (callback fired, request sent).

It must not inspect component state, props passed to children or which hooks ran, mock the UI framework itself, or assert on render counts or DOM structure beyond what users perceive.

## Runner choice

| Runner | When |
|---|---|
| Vitest | Vite-based and modern setups: fast, native ESM, Jest-compatible API |
| Jest | Next.js and established repos |
| Playwright or Cypress component testing | A real browser engine is needed (JSDOM lacks the feature) |

Pick one lane per repo. Detect at runtime: `vitest.config.*` or `vite.config.*` means Vitest; `"jest"` in `package.json` means Jest. Respect the existing setup.

## Query priority (React Testing Library)

1. Accessible to everyone: `getByRole` (with `name`), `getByLabelText`, `getByPlaceholderText`, `getByText`, `getByDisplayValue`.
2. Semantic: `getByAltText`, `getByTitle`.
3. `getByTestId` as the escape hatch only.

`getBy*` throws when missing; `queryBy*` returns null (use for absence); `findBy*` is async (use for elements that appear after async work). Never query by CSS class or `container.querySelector`.

```tsx
screen.getByRole("button", { name: /save/i });   // best
screen.getByLabelText("Email");                  // fine for inputs
screen.getByTestId("save-btn");                  // last resort
```

## Interaction and async

```tsx
const user = userEvent.setup();               // once per test
await user.type(screen.getByLabelText("Email"), "user@example.com");
await user.click(screen.getByRole("button", { name: /save/i }));
expect(onSubmit).toHaveBeenCalledWith({ email: "user@example.com" });
```

- Always `await` userEvent calls; prefer it over `fireEvent` (a real event sequence, not one synthetic event). Exception: a submit button outside the form linked by the `form` attribute may need `fireEvent.click` under jsdom.
- Appearing elements: `await screen.findByText("Loaded")`. Side effects: `await waitFor(() => expect(spy).toHaveBeenCalled())`. Disappearing: `waitForElementToBeRemoved`.
- Never `setTimeout` plus assertion. For debounce and timers use fake timers (`vi.useFakeTimers()` with `userEvent.setup({ advanceTimers: vi.advanceTimersByTime })`) and restore real timers.
- Wrap state updates in `act()` when testing stores or hooks; `act()` warnings signal real bugs (update after unmount, missing async wrapping), do not ignore them.

## Network mocking

Mock at the network layer (MSW), not the module layer. The component, the hooks and the fetch library behave as in production; renamed query keys, changed payloads and React Query caching and invalidation paths are all exercised. Module mocks of data hooks hide those bugs and drift from the API types.

```ts
export const server = setupServer(
  http.get("/api/users/:id", ({ params }) => HttpResponse.json({ id: params.id, name: "Alice" })),
);
beforeAll(() => server.listen({ onUnhandledRequest: "error" }));  // unmocked request fails loudly
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

// per-test override
server.use(http.get("/api/users/:id", () => new HttpResponse(null, { status: 500 })));
```

- Mock every endpoint the rendered subtree fires (cards and lists often trigger nested queries); read what children do first.
- Use the JSON response helper with an explicit generic of the API body type (`HttpResponse.json<UserResponse>(...)`): contract drift becomes a compile error. A raw empty response with no content-type can hang some fetch clients and silently skip `onSuccess`.
- Path parameters follow the mock library's format (`:id`), not the OpenAPI `{id}` form; never put query strings in the handler path, read them from `new URL(request.url).searchParams` inside the resolver.
- Prefer asserting on UI state ("Saved" appears, dialog closes). Capture the request body only when the body is the contract and the response does not reflect it (for example a bulk create returning an empty 201); then assert the captured array.
- Mock responses at the boundary use the raw API shape, not the frontend-extended shape the query layer adds.
- Generated mock handlers from the API schema (when the project has them) beat hand-built objects.

## Providers and hooks

Wrap providers once in a `renderWithProviders` helper (query client with `retry: false`, theme, router). Create the query client once per test outside the wrapper; creating it inside the wrapper closure resets cache on every render and flakes. Profile or auth gated queries need the context passed explicitly.

Hooks: `renderHook` plus `act`, through the public API, with a `wrapper` for context. A hook that only supports one component is tested through the component.

## Accessibility

Run an axe assertion (`jest-axe` or `vitest-axe`) in component tests for interactive components: missing labels, invalid ARIA, missing alt text, heading order. JSDOM has no layout engine, so real contrast and layout checks belong to a real browser.

## What goes where

| Test | Use for |
|---|---|
| Pure function unit test | formatting, parsing, permutation logic extracted from components |
| Page or feature integration (RTL plus network mock) | page behavior with mocked API; start at page level, one `main` test file split as it grows |
| Component test | complex interaction sequences, conditional rendering from user actions |
| Real-browser component test or E2E | layout, scrolling, drag and drop, clipboard, iframes, downloads, cross-origin, full multi-page journeys (auth, payment) |

Priority: pages and features highest (integration), complex organisms high, utilities high (unit), simple atoms low.

## Mocks

- Do not mock the UI framework. Do not mock child components by default (mock only a child with heavy side effects, such as a code editor). Check the project's global test setup before adding a mock; many modules are already stubbed there. Do not mock base UI primitives; render them.
- Spy cleanup: restore spies (`mockRestore`) in `finally` or `afterEach` so they do not leak and hide real errors elsewhere (for example the error spy used while testing an error boundary).

## Snapshots

Snapshots of rendered output break on every styling change and get rubber-stamped. Acceptable only for serialization (a formatter output string) or generated config. If one is used: strip unstable fields (timestamps, random ids) with a serializer, keep inline snapshots (`toMatchInlineSnapshot`) under about 20 lines, and add a comment saying what it verifies. Never snapshot whole page trees. Visual regression belongs to a real-browser screenshot tool.

## Order and size of work

For a directory: pure utilities, constants, custom hooks, presentational components, stateful components, store-connected components, async or API components, composed integrations. In a file: default render, prop variations, interactions, async, error states, store integration, unmount. For each source file: read it fully, test every exported unit and branch, run, check coverage of that file, move on.

Coverage hints (signal, not target): pure utilities 90%, hooks 85%, presentational 80% (behavior, not lines), containers 70% (golden paths and error states), pages by smoke test plus E2E. Enforce thresholds in the runner config or CI, not by hand.

## Commands

```bash
vitest run path/to/file.test.tsx        vitest run --coverage
jest path/to/file.test.tsx              jest --coverage
CI=true vitest run --coverage           # CI mode
```

E2E specs: import `test` and `expect` from the project's fixture module if it wraps coverage collection, otherwise from the runner; keep page objects and helpers in a dedicated directory.
