# React components

Component-based UI library patterns for React 18/19 and the frameworks built on it.

## Contents

1. Core principles
2. Effect-free patterns (five replacements and smell tests)
3. State location decision tree
4. Composition: compound components, injected state, explicit variants
5. React 19 APIs and version notes
6. Suspense and error boundaries
7. Data fetching decision matrix
8. When memo actually helps
9. Accessibility floor and testing rules

## 1. Core principles

- Render is a pure function of props and state. Effects, mutations, network calls and subscriptions live in event handlers or effects, never in the render body.
- Compose with `children`, slots and hooks; React has no component inheritance.
- Props are the component's API: minimal, typed, documented. A custom hook is extracted only when the same hook sequence appears in two or more components.
- Do not optimize before measuring (React DevTools Profiler).

## 2. Effect-free patterns

Most effects in application code are unnecessary. Before writing `useEffect`, match the intent:

| Instead of an effect for | Use | Smell test |
|---|---|---|
| Deriving state from props or state | Inline computation in render (`useMemo` only if expensive) | `useEffect(() => setX(f(y)), [y])`, or state that mirrors other state |
| Fetching data | A server-state library or the framework loader | The effect does `fetch` then `setState`; you are re-implementing caching, retries, cancellation |
| Responding to a user action | The event handler | State used as a flag so an effect can do the real work ("set flag, effect runs, reset flag") |
| One-time sync with an external system on mount | A named mount-only hook (below), mounted only when preconditions hold | Setup on mount, cleanup on unmount, stable dependencies |
| Resetting state when an id changes | `key={id}` on the child | An effect whose only job is to reset local state when a prop changes |

Escape hatch with explicit intent:

```tsx
export function useMountEffect(effect: () => void | (() => void)) {
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(effect, [])
}

function VideoPlayerWrapper({ isLoading, videoId }: Props) {
  if (isLoading) return <LoadingScreen />
  return <VideoPlayer key={videoId} videoId={videoId} />   // remount per video
}
function VideoPlayer({ videoId }: { videoId: string }) {
  useMountEffect(() => loadVideo(videoId))
}
```

Optional: a project can ban direct `useEffect` with a `no-restricted-syntax` lint rule and allow only the named escape hatch. Adopt it only if the team agrees; otherwise apply the table in review.

Valid effects remain: subscriptions to browser or third-party APIs, imperative widget lifecycles, focus and scroll management. Every one returns a cleanup.

## 3. State location decision tree

```
Used by one component?                                  -> useState in it
Used by a parent and a few descendants?                 -> lift to the nearest common ancestor
Distant branches, low-frequency reads (theme, auth, locale)? -> context (split per concern)
High-frequency updates shared across the tree?          -> external store (Zustand, Jotai, Redux Toolkit) via useSyncExternalStore-based bindings
Comes from a server?                                    -> server-state library or server components
Should survive reload or be shareable (filters, page, tab)? -> URL search params
Form input?                                             -> form library or uncontrolled inputs + form action
```

`useReducer` for several related values with explicit transitions. Never store derived state. Most pages need neither context nor a global store.

## 4. Composition

**Avoid boolean prop proliferation.** `<Composer isThread isEditing={false} showAttachments />` doubles its states with every flag. Build explicit variants from shared parts instead:

```tsx
function ThreadComposer({ channelId }: { channelId: string }) {
  return (
    <ThreadProvider channelId={channelId}>
      <Composer.Frame>
        <Composer.Input />
        <AlsoSendToChannelField channelId={channelId} />
        <Composer.Footer><Composer.Formatting /><Composer.Submit /></Composer.Footer>
      </Composer.Frame>
    </ThreadProvider>
  )
}
```

**Compound components with an injected state interface.** The context value has three parts, so any provider can implement it and the UI does not know where state lives:

```tsx
interface ComposerContextValue {
  state: { input: string; attachments: Attachment[]; isSubmitting: boolean }
  actions: { update: (fn: (s: ComposerState) => ComposerState) => void; submit: () => void }
  meta: { inputRef: React.RefObject<HTMLTextAreaElement | null> }
}
const ComposerContext = createContext<ComposerContextValue | null>(null)

function ComposerInput() {
  const { state, actions: { update }, meta } = use(ComposerContext)!
  return <textarea ref={meta.inputRef} value={state.input}
    onChange={e => update(s => ({ ...s, input: e.target.value }))} />
}
```

- Only the provider knows whether state is `useState`, a store or a synced server object; swap the provider, keep the UI.
- Lift state into the provider when siblings outside the visual frame (a preview, a dialog's submit button) need it. Do not sync state upward with an effect or read it from a ref on submit.
- Prefer `children` over `renderX` props for static structure; keep render props for passing data back (`renderItem`).

## 5. React 19 APIs and version notes

- `ref` is a regular prop for function components; `forwardRef` is unnecessary in new code.
- `use(Context)` replaces `useContext` and may be called conditionally; `use(promise)` unwraps a promise inside Suspense.
- Form actions: `<form action={fn}>`, `useActionState(action, initial)` returns `[state, formAction, pending]` (an earlier canary exposed this as `useFormState` from `react-dom`; rename when upgrading), `useFormStatus` in a child of the form, `useOptimistic` for instant feedback.
- 19.2: `<Activity>`, `useEffectEvent` (never a dependency).
- Skip all of the above on React 18; check `react` in `package.json` first.

## 6. Suspense and error boundaries

```tsx
<ErrorBoundary fallback={<ErrorView />}>
  <Suspense fallback={<UserSkeleton />}>
    <UserDetail id={id} />
  </Suspense>
</ErrorBoundary>
```

- Place boundaries close to the data; reveal content progressively; size fallbacks like the final content to avoid layout shift.
- Error boundaries catch render-time errors only, not errors in event handlers or async code; handle those explicitly.

## 7. Data fetching decision matrix

| Need | Tool |
|---|---|
| Per-request data with server components | `await` in the server component (framework fetch caching) |
| Client cache, mutations, invalidation | TanStack Query (see [server-state.md](server-state.md)) |
| Lightweight client cache with revalidation | SWR |
| Real-time | Server-sent events, WebSocket, or the library's subscription API |
| One-off fire-and-forget | `fetch` in the event handler |

Never `useEffect` + `fetch` for application data: races, no cache, no retry, no Suspense.

## 8. When memo actually helps

`React.memo` only when the component re-renders frequently, its props are usually equal between renders, and its render is measurably expensive. Otherwise the equality check is overhead. Stable references matter only for memoized children and effect dependencies. With an automatic memo compiler, do not add manual memoization.

Lists: stable `key` from data (never the array index for reorderable lists); virtualize long lists.

## 9. Accessibility floor and testing rules

- Semantic elements before ARIA roles; every interactive element keyboard reachable; labels for inputs (`<label htmlFor>` or `aria-label` for icon-only controls); manage focus on route change and dialog open/close.
- Tests query by role, label or text (React Testing Library); test IDs only when no accessible selector exists. Test behavior, not implementation. Mock the network at the boundary (MSW), hooks with `renderHook`. Run `axe` in component tests where the project already uses it.
