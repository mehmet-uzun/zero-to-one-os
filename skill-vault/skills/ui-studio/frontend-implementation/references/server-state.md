# Server state

Server state (data owned by an API) belongs in a cache library, not in component state or a client store. Examples use TanStack Query v5; SWR and framework loaders follow the same ideas.

## Rules

- Never `useEffect` + `fetch` for data when a cache library is in the stack.
- Wrap every `useQuery` / `useMutation` in a custom hook (`useUser(id)`, `useCreatePost()`); views never build keys or fetchers inline.
- Query keys are arrays, order matters, and come from a key factory so `['users']` vs `['user']` typos cannot happen.
- Do not copy query data into local state or a store (`useEffect(() => setLocal(data), [data])`); derive from `data` during render.
- Every fetching component renders loading, error and empty states.
- Validate responses at the boundary (Zod or similar) and infer types from the schema when the API is not typed end to end.

## Key factory

```ts
export const issueKeys = {
  all: ['issues'] as const,
  lists: () => [...issueKeys.all, 'list'] as const,
  list: (filters: IssueFilters) => [...issueKeys.lists(), filters] as const,
  details: () => [...issueKeys.all, 'detail'] as const,
  detail: (id: number) => [...issueKeys.details(), id] as const,
}

export const useIssue = (id: number) =>
  useQuery({ queryKey: issueKeys.detail(id), queryFn: () => fetchIssue(id), enabled: id > 0 })
```

## Freshness: staleTime vs gcTime

- `staleTime` decides when a background refetch may run. Default `0` means every mount refetches; set a global default (for example 60 s) when data does not change every second.
- `gcTime` (formerly `cacheTime`) decides how long unused data stays in memory after the last observer unmounts.
- If `gcTime` is shorter than `staleTime`, data is thrown away before it ever becomes stale: keep `gcTime >= staleTime`.
- Turn off `refetchOnWindowFocus` only for data that truly does not change while the user is away.
- Debugging an infinite fetch loop: set `retry: false`, check the `queryFn` throws properly, and that the key is not rebuilt from an unstable object.

## Mutations

```ts
export const useCreatePost = () => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: createPost,
    onSuccess: () => qc.invalidateQueries({ queryKey: postKeys.lists() }),
  })
}
```

Prefer invalidation over `setQueryData`; write the cache directly only for optimistic updates or when the mutation returns the full new entity.

## Optimistic update with rollback

```ts
useMutation({
  mutationFn: updateTodo,
  onMutate: async (next) => {
    await qc.cancelQueries({ queryKey: todoKeys.all })            // stop in-flight refetches
    const previous = qc.getQueryData<Todo[]>(todoKeys.all)        // snapshot
    qc.setQueryData<Todo[]>(todoKeys.all, old => old?.map(t => (t.id === next.id ? { ...t, ...next } : t)))
    return { previous }
  },
  onError: (_err, _next, ctx) => qc.setQueryData(todoKeys.all, ctx?.previous),   // roll back
  onSettled: () => qc.invalidateQueries({ queryKey: todoKeys.all }),             // resync
})
```

## Server prefetch and hydration (SSR frameworks)

Prefetch on the server and hand the cache to the client so the first client render does not hit the network:

```tsx
// server component
export default async function PostsPage() {
  const qc = new QueryClient()
  await qc.prefetchQuery({ queryKey: postKeys.lists(), queryFn: fetchPostsOnServer })
  return (
    <HydrationBoundary state={dehydrate(qc)}>
      <PostsList />   {/* client component calling useQuery with the same key */}
    </HydrationBoundary>
  )
}
```

- Create the browser `QueryClient` once per app (`useState(() => new QueryClient(...))` in a client provider), never at module level on the server (shared across requests).
- The client must use the exact same key; a different key refetches.
- Set a non-zero `staleTime` on the client or the hydrated data refetches immediately on mount.

## Prefetch on intent

`queryClient.prefetchQuery(...)` on hover or focus of a link to the next view; pair with the route's code-split chunk preload.
