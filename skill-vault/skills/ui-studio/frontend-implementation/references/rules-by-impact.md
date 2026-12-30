# Rules by impact

Eight categories, highest impact first. Rule ids use the category prefix so review findings can cite them (`async-parallel`, `server-auth-actions`). Examples are React and React-based meta-frameworks; the ideas carry over to other stacks.

## Contents

1. Eliminating waterfalls (`async-`): critical
2. Bundle size (`bundle-`): critical
3. Server-side (`server-`): high
4. Client-side data (`client-`): medium-high
5. Re-render (`rerender-`): medium
6. Rendering (`rendering-`): medium
7. JavaScript hot paths (`js-`): low-medium
8. Advanced (`advanced-`): low
9. Web Vitals mapping and memo compiler note

## 1. Eliminating waterfalls (critical)

Every sequential `await` adds a full round trip.

- `async-parallel`: independent operations run together.

  ```ts
  // Incorrect: 3 round trips
  const user = await fetchUser()
  const posts = await fetchPosts()
  // Correct: 1 round trip
  const [user, posts] = await Promise.all([fetchUser(), fetchPosts()])
  ```

- `async-dependencies`: partial dependencies; create every promise first, chain the dependent one, await at the end.

  ```ts
  const userP = fetchUser()
  const profileP = userP.then(u => fetchProfile(u.id))
  const [user, config, profile] = await Promise.all([userP, fetchConfig(), profileP])
  ```

- `async-api-routes`: in route handlers and server actions start `auth()` and config reads immediately, await them only where needed.
- `async-defer-await`: move `await` into the branch that uses it; an early-return branch must not wait for data it ignores.
- `async-cheap-condition-before-await`: `if (cheapSyncCondition) { const flag = await getFlag(); ... }`, not `const flag = await getFlag(); if (flag && cheapSyncCondition)`. Keep the original order only when the sync check is expensive or side-effect order matters.
- `async-suspense-boundaries`: an async component awaits its own data inside a Suspense boundary so the shell paints first; share one promise between siblings with `use(promise)`. Do not do this for data that decides layout, for above-the-fold SEO content, or when the content jump would hurt more than the wait (reserve space with a skeleton of the final size).

## 2. Bundle size (critical)

- `bundle-barrel-imports`: importing from a library entry that re-exports thousands of modules costs hundreds of milliseconds on cold start and slows builds. Use the framework's package-import optimizer (Next: `experimental.optimizePackageImports`) or direct paths (`@mui/material/Button`). Check the library ships types for deep paths before switching. Commonly affected: icon sets, component kits, `lodash`, `date-fns`, `rxjs`.
- `bundle-analyzable-paths`: give the bundler literal paths.

  ```ts
  // Incorrect: bundler cannot tell what may be imported
  const Page = await import(PAGES[name])
  // Correct: explicit map of loaders
  const PAGES = { home: () => import('./pages/home'), settings: () => import('./pages/settings') } as const
  const Page = await PAGES[name]()
  ```

  Same for file-system paths in server code: a variable segment widens output file tracing.
- `bundle-dynamic-imports`: heavy components not needed for first render (editors, charts, maps) load on demand (`next/dynamic`, `React.lazy`, `defineAsyncComponent`, `@defer`).
- `bundle-conditional`: load large data or modules only when the feature turns on; guard browser-only imports with `typeof window !== 'undefined'` so they stay out of the server bundle.
- `bundle-defer-third-party`: analytics, logging, chat widgets load after hydration (`next/script` `afterInteractive`/`lazyOnload`, or a dynamic import with `ssr: false`).
- `bundle-preload`: start `import()` on hover or focus of the control that opens the heavy view.

## 3. Server-side (high)

- `server-auth-actions`: a server action (`'use server'`) is a public endpoint. Validate input with a schema, then authenticate, then authorize, inside the action. Middleware, layout guards and hidden buttons are not protection.

  ```ts
  'use server'
  export async function updateProfile(data: unknown) {
    const input = ProfileSchema.parse(data)          // validate
    const session = await verifySession()            // authenticate
    if (!session) throw new Error('Unauthorized')
    if (session.user.id !== input.userId) throw new Error('Forbidden') // authorize
    await db.user.update({ where: { id: input.userId }, data: { name: input.name } })
  }
  ```

- `server-no-shared-module-state`: module scope on the server is process-wide memory shared by concurrent renders. A `let currentUser` at module level leaks one user's data into another response. Pass request data down as props or use request-scoped APIs. Safe at module level: immutable config, static assets, deliberately keyed caches.
- `server-serialization`: everything passed from a server component to a client component is serialized into the HTML. Pass `name`, not the 50-field `user`.
- `server-dedup-props`: serialization dedupes by reference; `items` and `items.toSorted()` are sent twice. Transform on the client unless the transform is expensive.
- `server-cache-react`: `React.cache()` dedupes within one request; use primitive arguments (inline objects always miss). `fetch` is already memoized per request in Next; DB, auth and file reads are not.
- `server-cache-lru`: cross-request caching needs an explicit cache with a TTL and correct keys; in isolated serverless invocations use an external cache.
- `server-hoist-static-io`: fonts, logos, templates read once at module load, not per request. Not for per-user or runtime-changing data.
- `server-parallel-fetching`: in a server component tree a parent `await` blocks its children; split fetches into sibling components so they run in parallel.
- `server-parallel-nested-fetching`: chain per item, `ids.map(id => getChat(id).then(c => getUser(c.author)))`, so one slow item does not block the rest.
- `server-after-nonblocking`: logging, analytics and cache warming after the response (`after()` in Next).

## 4. Client-side data (medium-high)

- `client-swr-dedup`: a server-state cache (TanStack Query, SWR) dedupes requests, caches, revalidates; fetch-in-effect does none of this and races. See [server-state.md](server-state.md).
- `client-event-listeners`: N hook instances must not add N global listeners; keep one listener and a registry of callbacks.
- `client-passive-event-listeners`: `{ passive: true }` on `touchstart`, `touchmove`, `wheel` unless the handler calls `preventDefault()` (custom swipe or zoom).
- `client-localstorage-schema`: versioned keys (`prefs:v2`), only the fields the UI needs (never tokens or PII), every `getItem`/`setItem` in `try/catch` (throws in private mode, quota, disabled storage), migrate or drop old versions.

## 5. Re-render (medium)

- `rerender-derived-state-no-effect`: compute from props and state during render.

  ```tsx
  // Incorrect: extra render, can drift
  const [full, setFull] = useState('')
  useEffect(() => setFull(first + ' ' + last), [first, last])
  // Correct
  const full = first + ' ' + last
  ```

- `rerender-move-effect-to-event`: a side effect caused by a click or submit runs in that handler, not as `setSubmitted(true)` plus an effect.
- `rerender-dependencies`: primitive dependencies (`[user.id]`, not `[user]`); compute a boolean outside the effect when only a threshold matters (`const isMobile = width < 768`).
- `rerender-derived-state`: subscribe to the derived boolean (`useMediaQuery('(max-width: 767px)')`, `useStore(s => s.cart.length > 0)`), not the continuous value.
- `rerender-defer-reads`: do not subscribe to search params or a store value used only inside a callback; read it at call time.
- `rerender-functional-setstate`: `setItems(curr => [...curr, x])` gives stable callbacks and no stale closures.
- `rerender-lazy-state-init`: `useState(() => buildIndex(items))` for expensive initial values.
- `rerender-no-inline-components`: a component defined inside another remounts every render (inputs lose focus, effects re-run, scroll resets). Define it outside and pass props.
- `rerender-memo`: move expensive work into a memoized child so an early return skips it; hoist non-primitive default props to constants (`const NOOP = () => {}`) or `memo` never hits.
- `rerender-simple-expression-in-memo`: no `useMemo` around `a || b`.
- `rerender-split-combined-hooks`: one `useMemo`/`useEffect` per independent dependency set.
- `rerender-transitions` / `rerender-use-deferred-value`: non-urgent updates in `startTransition`; expensive results from user input via `useDeferredValue` plus `useMemo` on the deferred value.
- `rerender-use-ref-transient-values`: pointer positions, timers and other high-frequency values that do not change the UI go in a ref.
- Split contexts by update frequency so a theme change does not re-render auth consumers.

## 6. Rendering (medium)

- `rendering-conditional-render`: `{count > 0 ? <Badge/> : null}`; `{count && <Badge/>}` renders `0` on the web and crashes React Native.
- `rendering-content-visibility`: `content-visibility: auto; contain-intrinsic-size: auto 80px;` for long lists; virtualize (TanStack Virtual, react-window) above roughly 50 non-trivial rows.
- `rendering-hydration-no-flicker`: values that only the client knows (theme, locale from storage) are applied by a tiny inline script before hydration, not by an effect after it.
- `rendering-hydration-suppress-warning`: only on a leaf whose value is expected to differ (a localized timestamp); never on a subtree.
- `rendering-activity`: keep expensive, frequently toggled panels mounted but hidden with `<Activity mode="hidden">` (React 19.2).
- `rendering-usetransition-loading`: `useTransition` for pending state instead of manual `isLoading` flags.
- `rendering-resource-hints`: `preconnect`, `prefetchDNS`, `preload`, `preinit` from `react-dom` for critical third-party origins, fonts and styles.
- `rendering-script-defer-async`: `defer` for DOM-dependent scripts, `async` for independent ones; in Next use `next/script` with a strategy.
- `rendering-hoist-jsx`, `rendering-animate-svg-wrapper`, `rendering-svg-precision`: hoist large static JSX, animate a wrapper `div` instead of the `svg`, reduce SVG coordinate precision (`npx svgo --precision=1`).

## 7. JavaScript hot paths (low-medium)

Apply in loops, render paths and event handlers that run often: batch DOM writes then read once (no layout thrashing); `Map` index for repeated lookups; `Set` for membership; one pass instead of chained `filter().map()` (`flatMap`); length check before deep comparison; single loop for min/max instead of `sort`; hoist `RegExp` (and remember global regexes keep `lastIndex`); cache storage reads; `toSorted()` instead of mutating props; `requestIdleCallback` for analytics and other non-urgent work.

## 8. Advanced (low)

- `advanced-effect-event-deps`: the function returned by `useEffectEvent` changes identity every render by design; never put it in a dependency array.
- `advanced-event-handler-refs` / `advanced-use-latest`: to subscribe once but call the latest handler, use `useEffectEvent` (React 19.2+) or a ref updated in an effect.
- `advanced-init-once`: app-wide initialization runs once per app load (module-level guard or entry module), not in a component's mount effect, which re-runs on remount and twice in development Strict Mode.

## 9. Web Vitals mapping

Use this to pick rules from a measured problem (measurement lives in `web-performance-budget`):

| Metric | Start with |
|---|---|
| LCP | async-*, bundle-*, server-*, rendering-resource-hints, image priority |
| INP | rerender-*, rendering-*, js-*, bundle-defer-third-party |
| CLS | Suspense fallback sizing, image dimensions, rendering-hydration-no-flicker |
| TBT (lab) | bundle-*, js-*, third-party deferral |

**Automatic memoization compiler.** When the project enables it, manual `memo`, `useMemo`, `useCallback` and hoisting rules (`rerender-memo`, `rendering-hoist-jsx`, part of `rerender-split-combined-hooks`) drop to review-only: do not add them, do not demand them, remove them only as a separate cleanup. Functional setState and the no-effect rules still apply for correctness.
