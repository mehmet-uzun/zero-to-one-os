# SFC framework: Vue 3 and Nuxt

Vue 3 with `<script setup>` and the Composition API; Nuxt-specific rules in the second half. Check `vue` and `nuxt` versions first (3.4 `defineModel`, 3.5 reactive props destructure and `useTemplateRef`, Nuxt 4 directory layout).

## Contents

1. Component structure and props
2. Composables
3. State management
4. Router
5. Templates and performance
6. Vue 3.5+ APIs
7. Nuxt: hydration safety
8. Nuxt: data fetching
9. Nuxt: route rules and lazy loading
10. Anti-pattern table
11. Testing

## 1. Component structure and props

Order inside `<script setup lang="ts">`: imports, props/emits/slots, composables, local state, computed, functions, watchers, lifecycle hooks. Then `<template>`, then `<style scoped>`.

```ts
interface Props { label: string; variant?: 'primary' | 'secondary'; items: Item[] }
const props = withDefaults(defineProps<Props>(), { variant: 'primary' })
const emit = defineEmits<{ select: [id: string]; 'update:modelValue': [value: string] }>()
const model = defineModel<string>()   // 3.4+
```

- Never mutate props; emit or use `v-model`.
- Container components own fetching and stores; presentational components take props and emit events.
- Multi-word `PascalCase.vue` component names; composables `useX.ts`.

## 2. Composables

- Prefix `use`, return refs or computed (not plain values), accept `MaybeRef` inputs and read them with `toValue()`.
- Clean up timers, listeners and requests (`onUnmounted`, watcher `onCleanup` or `onWatcherCleanup`).
- No side effects at module scope; module state is shared by every instance (and every request in SSR).
- Composables replace mixins entirely.

## 3. State management

| Need | Use |
|---|---|
| Local | `ref()` (use `reactive()` only for objects never replaced wholesale) |
| Parent-child | props + emits |
| Theme, config, plugin API | provide / inject |
| Shared app state | Pinia setup store |
| Server data | `useFetch`/`useAsyncData` in Nuxt, a query library in plain Vue |

Pinia: prefer setup stores (`defineStore('cart', () => { ... })`); every async action handles loading, success and error; `$patch` for grouped updates.

## 4. Router

- Lazy route components: `component: () => import('@/pages/UserDetail.vue')`.
- Guards return a location (`return { name: 'login', query: { redirect: to.fullPath } }`), not `next()` callbacks.
- A component that stays mounted while params change watches a computed of the param.

## 5. Templates and performance

- Never `v-if` and `v-for` on the same element; iterate a computed filtered list.
- `:key` from stable ids, never the index for reorderable lists.
- `v-show` for frequent toggles, `v-if` for rarely shown content.
- `shallowRef` for large data replaced wholesale; `v-memo` for rarely changing list rows; `v-once` for static content; `<KeepAlive :max="10">` for cached views; async components with Suspense.
- `v-html` only with sanitized content (DOMPurify); user content through `v-html` is XSS.

## 6. Vue 3.5+ APIs

- Destructured `defineProps()` values are reactive; watch them through a getter: `watch(() => count, ...)`.
- `useTemplateRef<HTMLInputElement>('input')` instead of name-matched refs.
- `onWatcherCleanup(() => controller.abort())`, called synchronously inside the watcher.
- `useId()` for SSR-stable ids.
- `<Teleport defer>` for targets rendered in the same tick.
- Lazy hydration: `defineAsyncComponent({ loader, hydrate: hydrateOnVisible() })`.

## 7. Nuxt: hydration safety

- The first render must be deterministic: no `Date.now()`, `Math.random()`, storage reads or browser APIs in SSR-rendered state.
- Move browser-only logic behind `onMounted`, `import.meta.client`, `<ClientOnly>` or a `.client.vue` component.
- Use Nuxt's `useRoute()`, not `vue-router`'s. Never drive SSR markup from `route.fullPath` or the hash: URL fragments exist only on the client.
- `ssr: false` is an escape hatch for genuinely browser-only areas, not a fix for mismatches.

## 8. Nuxt: data fetching

- `await useFetch()` for SSR-safe reads in pages and components: the server result travels in the payload and is not fetched again on hydration.
- `useAsyncData(key, handler)` when the fetcher is more than one `$fetch`, composes sources or needs a custom key. Keys are stable and unique (``() => `article:${route.params.slug}` ``); handlers are side-effect free (they run on server and during hydration).
- `$fetch` for user-triggered writes and client-only actions, never for top-level page data.
- Non-critical data: `lazy: true` (or `useLazyFetch`) and render `status === 'pending'`; `server: false` only for data not needed for SEO or first paint.
- Shrink payloads with `pick` and shallow refs.
- Runtime config: secrets in `runtimeConfig` (server only); only public values under `runtimeConfig.public`.

## 9. Nuxt: route rules and lazy loading

```ts
export default defineNuxtConfig({
  routeRules: {
    '/': { prerender: true },
    '/products/**': { swr: 3600 },
    '/blog/**': { isr: true },
    '/admin/**': { ssr: false },
    '/api/**': { cache: { maxAge: 3600 } },
  },
})
```

- Choose rules per route group (marketing, catalog, dashboard, API), not globally.
- Pages are code-split by route already. `Lazy` prefix plus `v-if` keeps a component's chunk unloaded until needed; `hydrate-on-visible` (or `defineLazyHydrationComponent`) for below-the-fold interactive islands. Passing new props to a lazily hydrated component hydrates it immediately.
- `NuxtLink` for internal navigation so routes and payloads prefetch.
- Server routes validate params and bodies (`getValidatedRouterParams`, `readValidatedBody` with a schema).

## 10. Anti-pattern table

| Anti-pattern | Why | Fix |
|---|---|---|
| Destructuring `defineProps()` before 3.5 | Loses reactivity | `props.x` or `toRefs` |
| Watching a destructured prop directly (3.5+) | Not watchable | Getter: `watch(() => x, ...)` |
| `v-if` + `v-for` on one element | Ambiguous precedence | Computed filtered list |
| Index as key | Broken state on reorder | Stable id |
| Mutating props | Breaks one-way flow | Emit or `v-model` |
| `v-html` with user content | XSS | Sanitize |
| `reactive()` for replaceable state | Replacement loses reactivity | `ref()` |
| Watcher without cleanup | Leaks, races | `onCleanup` / `onWatcherCleanup` |
| Options API or mixins in new code | Opaque data flow | `<script setup>`, composables |
| Top-level `$fetch` for page data in Nuxt | Double fetch, no payload | `useFetch` / `useAsyncData` |

## 11. Testing

Vitest + Vue Test Utils (`mount`, `trigger`, `emitted()`), `@pinia/testing` or a fresh `createPinia()` per test, Playwright for end-to-end. Type-check with `vue-tsc --noEmit`.
