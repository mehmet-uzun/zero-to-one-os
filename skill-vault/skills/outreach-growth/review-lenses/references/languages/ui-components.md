# Component UI overlay: React and Vue

Load in addition to `typescript.md` when the diff touches `.tsx`, `.jsx` or `.vue` files, or code importing React or Vue. Apply only the section for the framework in the manifest.

## Lane ownership

| Concern | Owner |
|---|---|
| `any`, `as` casts, strict-null violations, general type safety | `typescript.md` |
| Promise and async correctness, floating promises, unhandled rejections | `typescript.md` |
| Node.js sync I/O, env validation, `innerHTML` in plain DOM code | `typescript.md` |
| Hook or reactivity rules, effect and watcher cleanup | This file |
| Raw-HTML sinks (`dangerouslySetInnerHTML`, `v-html`), unsafe URL bindings | This file |
| Keys, state mutation, derived state | This file |
| Server/client component boundary, SSR safety | This file |
| Accessibility, forms, render performance | This file |
| Server actions and server routes input validation, public env-var leaks | This file |

A pure `.ts` change with no framework imports needs only `typescript.md`.

## Before reviewing

- If the PR's checks are red or it has merge conflicts, say the review should wait for a green, mergeable state, or state why you review anyway.
- The project's lint should include the framework plugin (`eslint-plugin-react-hooks` with `rules-of-hooks` and `exhaustive-deps`; `eslint-plugin-vue`; accessibility rules such as `jsx-a11y`). A missing hooks plugin in a React project is a HIGH config finding; every `exhaustive-deps` disable needs a reason.
- Type-check with the framework's checker (`tsc --noEmit -p <config>`, `vue-tsc --noEmit`).

## Shared: security

- Raw HTML from user input without an allowlist sanitizer (DOMPurify or equivalent) at the same call site: CRITICAL.
- `href` / `src` / `:href` / `:src` bound to user URLs without scheme validation (`javascript:` and `data:` execute).
- Secrets in client-exposed env vars (`NEXT_PUBLIC_*`, `VITE_*`, `REACT_APP_*`, public runtime config): everything with a public prefix ships to the browser.
- Session tokens in `localStorage` / `sessionStorage`: readable by any XSS; use `httpOnly` cookies.
- `target="_blank"` without `rel="noopener noreferrer"`.

## React

**Hooks (CRITICAL / HIGH)**
- Hook called conditionally, in a loop, after an early return, or outside a component or custom hook.
- Custom hook not prefixed `use` (lint cannot see it).
- Missing dependencies in `useEffect` / `useMemo` / `useCallback`.
- Effect without cleanup: subscriptions, intervals, listeners, `fetch` without `AbortController`.
- Stale closure: async handler or interval captures an old value; use a functional updater or a ref.

**State and rendering**
- Mutating state (`state.push(x)`, mutating an object then `setObj(obj)`): no re-render, breaks memoized children.
- Derived state stored via an effect (`useEffect(() => setX(f(props.y)), [props.y])`): compute during render.
- Effect chains: effect sets state that triggers another effect.
- Duplicated state (the same data in two `useState`s, or state plus a computed copy).
- State initialized from a prop without a `key` on the parent: does not reset when the prop changes.
- `key={index}` in lists that reorder, insert or delete: state attaches to the wrong row.

**Server and client boundary (App Router / RSC)**
- A `"use client"` file importing server-only modules (DB clients, secret-bearing SDKs).
- `"use client"` placed high, turning a whole subtree into client code unnecessarily.
- A server component passing a full record (password hashes, tokens) as props to a client component.
- Server actions (`"use server"`) without input schema validation or an authorization check: treat them as public endpoints.

**Performance (MEDIUM)**
- Memoization without a measured or structural reason; inline objects or functions passed to memoized children (defeats the memo).
- Heavy synchronous work in render (parsing, sorting, regex compile).
- A single Suspense boundary at the route root instead of near the data.
- Long lists (50+ non-trivial rows) without virtualization; high-frequency values in context re-rendering every consumer.

**Composition (MEDIUM)**
- Prop drilling beyond about 3 levels; components over about 200 lines; new class components.

## Vue

**Reactivity (CRITICAL)**
- Destructuring `defineProps()` in Vue below 3.5 loses reactivity: use `toRefs()` or `props.x`. In 3.5+ destructuring is reactive, but a destructured prop must be watched through a getter: `watch(() => count, ...)`.
- `ref` read without `.value` inside `<script>` (templates auto-unwrap).
- `reactive()` on a primitive; replacing a whole `reactive()` object (`state = newState`) instead of mutating it.
- `watch(() => myRef, ...)` watches the ref object, not its value: `watch(() => myRef.value, ...)`.

**Composables (HIGH)**
- Side effects at module scope (timers, subscriptions, state) shared across component instances.
- Missing teardown for watchers, listeners, intervals and requests (`onUnmounted` or the returned stop function).
- Reading `.value` once from a passed ref and storing the snapshot; returning plain values that should be reactive.
- Not prefixed `use`.

**Templates and components (HIGH)**
- `v-for` without `:key`, or with the index as key on mutable lists.
- `v-if` and `v-for` on the same element: use a computed filtered list or `<template v-for>`.
- `v-model` on a computed without a setter: input silently ignored.
- `v-bind="$attrs"` without `inheritAttrs: false`: attributes land twice.
- Mutating props; props without type and required/default; raw DOM queries instead of template refs.

**Router, store and SSR (HIGH)**
- Route guards returning `false` with no redirect or message; `useRoute().params` destructured once at setup (stale on in-component navigation).
- Pinia: multi-field business mutations scattered outside actions or `$patch`; non-serializable state; async actions that leave state inconsistent on failure.
- Nuxt: browser-only APIs without a client guard or `onMounted`; `useAsyncData` / `useFetch` without a key; `<ClientOnly>` around SEO content; server routes without input validation.

**Performance (MEDIUM)**
- `ref` deep reactivity on large replaced-as-a-whole structures (`shallowRef`); `<KeepAlive>` without `max`; `v-once` on content that changes; `v-show` versus `v-if` chosen against the toggle frequency.

## Shared: accessibility (HIGH)

- Clickable `div` or `span` instead of `button` / `a`: not keyboard reachable.
- Inputs without a label (`<label for>`, `aria-label`, `aria-labelledby`).
- Images without `alt` (decorative ones need `alt=""`).
- ARIA misuse: roles overriding native semantics, disclosure widgets without `aria-expanded` / `aria-controls`.
- Skipped heading levels; color as the only error indicator.

## Shared: forms (MEDIUM)

- No real `<form>` element (loses Enter-to-submit, autofill, accessibility tree); inputs without `name`.
- Submit handlers that let the page navigate unintentionally.
- Hand-rolled validation in a non-trivial form where the project already uses a form library.
