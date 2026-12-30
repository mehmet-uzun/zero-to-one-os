# SSR meta-framework: Next.js App Router

Load after [react-components.md](react-components.md) and [rules-by-impact.md](rules-by-impact.md). Check the installed `next` major version first; several APIs changed between 14, 15 and 16.

## Contents

1. Defaults and file conventions
2. Rendering strategy per route
3. Streaming and re-triggering Suspense on search changes
4. Server actions
5. Parallel and intercepting routes (modal pattern)
6. Caching and revalidation
7. Version notes (15, 16)
8. Checklist

## 1. Defaults and file conventions

- Components are server components by default. Add `'use client'` at the top of a file only for hooks, event handlers or browser APIs, and push it as far down the tree as possible.
- Never import a server component from a client file; pass it as `children` or a prop.
- No hooks in server components; no data fetching in client components when a server component or the query cache can do it.

```
app/
  layout.tsx        shared shell (fonts via next/font, metadata)
  page.tsx          route UI
  loading.tsx       Suspense fallback for the segment
  error.tsx         error boundary for the segment ('use client')
  not-found.tsx     404 UI
  route.ts          HTTP endpoint for external callers
  template.tsx      layout that remounts on navigation
  default.tsx       fallback for parallel route slots
```

## 2. Rendering strategy per route

| Data | Strategy |
|---|---|
| Changes less than about once an hour, same for everyone | Static generation (`generateStaticParams`) |
| Changes periodically | Time-based or on-demand revalidation |
| Personalized or must be fresh per request | Dynamic rendering (SSR) |
| Real-time (chat, live dashboards) | Client-side subscription inside a client component |
| Mixed page | Static shell + dynamic holes behind Suspense (partial prerendering where enabled) |

## 3. Streaming

Push slow data behind Suspense so the shell streams first:

```tsx
export default async function ProductPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  const product = await getProduct(id)                 // needed for the header
  return (
    <>
      <ProductHeader product={product} />
      <Suspense fallback={<ReviewsSkeleton />}><Reviews productId={id} /></Suspense>
    </>
  )
}
```

When filters live in search params, key the Suspense boundary by them so a filter change shows the fallback and streams again instead of keeping stale content:

```tsx
const sp = await searchParams
<Suspense key={JSON.stringify(sp)} fallback={<ListSkeleton />}>
  <ProductList category={sp.category} page={Number(sp.page) || 1} />
</Suspense>
```

## 4. Server actions

- Use for mutations from your own UI (progressive enhancement with `<form action>`). Use `route.ts` for endpoints that external clients call.
- Every action: parse input with a schema, authenticate, authorize, then mutate, then revalidate or redirect. See `server-auth-actions` in [rules-by-impact.md](rules-by-impact.md).
- Return a typed result (`{ ok: true } | { error: string }`) for expected failures; throw only for unexpected ones.
- `redirect()` throws by design; call it outside `try/catch` or rethrow.

```ts
'use server'
const Input = z.object({ productId: z.string().uuid() })
export async function addToCart(raw: unknown) {
  const { productId } = Input.parse(raw)
  const session = await getSession()
  if (!session) redirect('/login')
  await db.cart.upsert({ /* scoped to session.userId */ })
  revalidateTag('cart')   // see version notes for the signature in your version
  return { ok: true as const }
}
```

## 5. Parallel and intercepting routes

- Parallel slots (`@analytics`, `@team`) render independent sections with their own `loading.tsx`.
- Modal pattern: an intercepting route shows the detail as a modal during in-app navigation, while the same URL opened directly renders the full page.

```
app/
  @modal/(.)photos/[id]/page.tsx   modal version (intercepts in-app navigation)
  @modal/default.tsx               returns null
  photos/[id]/page.tsx             full page for direct visits and reloads
  layout.tsx                       renders {children}{modal}
```

## 6. Caching and revalidation

- `fetch` options: `cache: 'no-store'` (always fresh), `next: { revalidate: 60 }` (time-based), `next: { tags: ['products'] }` (on-demand by tag).
- Invalidate after mutations with tag- or path-based revalidation from the server action.
- Request memoization dedupes identical `fetch` calls within one render; wrap non-fetch reads (DB, auth) in `React.cache`.
- With component-level caching enabled (`'use cache'` and the matching config flag in 16), cache static subtrees and keep personalized parts dynamic behind Suspense.

## 7. Version notes

- **15+**: `params`, `searchParams`, `cookies()`, `headers()` are async; always `await` them. 16 removed the synchronous compatibility path.
- **16**: Turbopack is the default bundler. The request interception file is `proxy.ts` (export `proxy`) instead of `middleware.ts`. Do not flag `proxy.ts` as misnamed and do not suggest renaming it back, which breaks interception. On 15 and earlier, `middleware.ts` is correct.
- **16**: Component caching via `'use cache'`, cache APIs `updateTag()` (read-your-writes inside a server action), `refresh()`, and `revalidateTag()` with a cache-life profile argument; check the installed version's docs for exact signatures before writing them.
- **16**: the automatic memoization compiler is a stable config option; when it is on, follow the compiler note in [rules-by-impact.md](rules-by-impact.md).
- **16**: run ESLint directly; the framework's own lint command was removed.
- Image component defaults and the above-the-fold priority/preload flag changed across versions; read the installed docs.

## 8. Checklist

- [ ] `'use client'` only where needed, at the leaves.
- [ ] Every server action validates, authenticates, authorizes.
- [ ] No mutable module-level request state.
- [ ] Slow data behind Suspense with a correctly sized fallback; `error.tsx` per risky segment.
- [ ] Only needed fields cross the server/client boundary.
- [ ] Metadata via the Metadata API (`generateMetadata` for dynamic pages).
- [ ] Fonts via `next/font` in the root layout; LCP image flagged as priority.
- [ ] `tsc --noEmit`, lint, tests, `next build` pass.
