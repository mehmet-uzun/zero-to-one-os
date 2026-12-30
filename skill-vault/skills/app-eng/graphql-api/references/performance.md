# GraphQL performance and abuse limits

Code is pseudocode; map it to the server library in the repo. Measure before and after every change and keep data consistency intact.

## 1. Measure first

Track per operation:

| Metric | Why |
|---|---|
| Execution time (p50, p95) | Find slow operations |
| Resolver calls per request | Over-resolution, missing projection |
| Database or service queries per request | N+1 detection |
| Loader batch sizes | Proof that batching works |
| Cache hit rate | Value of each cache layer |
| Outbound round trips | Chatty downstream calls |

Wrap each loader's batch function in a trace span that records the batch size; a size of 1 on every call means N+1:

```text
loader = createLoader(batchFn = keys ->
  span = tracer.start("loader.batch", attributes = {loader: "ordersByUserId", batch_size: len(keys)})
  try: return fetchOrdersFor(keys)
  finally: span.end())
```

Resolver-level tracing from the GraphQL instrumentation of your tracing SDK adds a few percent of overhead; sample it in production and never record variable values or results that may hold personal data. A zero-dependency fallback: log operation name, duration and error count for any request slower than a threshold (for example 1 s).

## 2. Request-scoped loaders

```text
contextFactory(request):
  principal = authenticate(request)              # once per request
  return {
    principal,
    loaders: {
      userById:       createLoader(ids    -> orderedByKey(ids,    db.users.findByIds(ids))),
      usersByEmail:   createLoader(emails -> orderedByKey(emails, db.users.findByEmails(emails)),
                                   cacheKey = email -> lowercase(email)),
      ordersByUserId: createLoader(keys   -> groupByKey(keys,     db.orders.findByUserIds(keys.userIds))),
    }
  }

orderedByKey(keys, rows):   # same length and order as keys; missing -> null or an error
  index = map(row.id -> row for row in rows)
  return [index.get(key) or null for key in keys]
```

- Never create loaders at module scope.
- For paginated relations, put pagination arguments in the key, or fetch the first page per parent with a window query.

## 3. Projection

Select only requested columns. Use a resolve-info parser that resolves fragments, inline fragments and aliases; walking only the top-level selection set silently drops fragment fields.

```text
Query.users(_, args, ctx, info):
  fields = requestedFields(info, returnType = User)     # fragment and alias aware
  return db.users.findMany(select = columnsFor(fields), take = clamp(args.first, max = 100), after = args.after)
```

## 4. Limits

| Limit | Guards against | Starting point |
|---|---|---|
| Depth | Deeply nested cycles (`user.posts.author.posts...`) | 7 to 10 |
| Cost / complexity | Wide or list-multiplied queries; list fields cost `first` (or an assumed size) times child cost | Measured p99 of real operations plus headroom; 1000 is a common start |
| Aliases | Alias floods of one expensive field | Low tens |
| Directives | Directive floods | Low tens |
| Tokens | Huge documents that are expensive to parse | A few thousand |
| Page size | Unbounded `first` / `last` | 100 |
| Execution timeout | Runaway resolvers | Below the HTTP timeout |

- Apply all of them; each covers a gap the others leave. Prefer one maintained bundle for the server library over separately wired validators.
- Give expensive fields explicit weights; derive list multipliers from slicing arguments, with an assumed size when they are absent.
- Federated graphs: demand-control directives on subgraph schemas (`@cost(weight: 50)` on expensive fields, `@listSize(slicingArguments: ["first"], assumedSize: 10)` on lists) let the router reject operations before they reach subgraphs.
- Collect real operation costs for a while, then set budgets from data.

## 5. Persisted operations

Automatic persisted queries: the client first sends only the operation's SHA-256 hash; on a "not found" reply it retries once with the full document and the server stores the mapping in a shared store (all instances see it). Enables short, CDN-cacheable GET requests for queries. Arbitrary operations remain possible, so every limit stays on.

Trusted documents: a build step extracts every operation from client code into a manifest `{hash: document}`; the server executes only manifest entries and rejects everything else. Strongest posture when you own all clients; it ends arbitrary third-party access, so it is wrong for public APIs.

## 6. Query compilation

Compiling hot operations into functions can raise throughput substantially, but compile only operations from the allowlist or manifest, key the cache by `operationName + document`, and bound it (LRU by entry count). Compiled code is harder to debug and may need explicit resolvers where default property resolution was relied on.

## 7. Connections and counts

`totalCount` computed as `COUNT(*)` on every page re-adds a full scan. Options, combinable:

- Make it opt-in: compute only when the selection set contains it.
- Cache it with a short TTL (seconds) for large tables where a slightly stale count is acceptable.
- Return an approximate count from planner statistics when an order of magnitude is enough.

## 8. Caching

- Cache hints per type and field (`maxAge`, public or private scope); the response's max age is the minimum across resolved fields.
- Private responses are keyed by the authenticated principal from server-side context; never by a client-supplied header.
- Field-level cache for expensive computations: key `entity:<id>:<field>`, explicit TTL, invalidate on writes to the entity.
- CDN caching only for GET persisted queries returning public data.

## 9. Federation

- Size the router's query-plan cache for the number of distinct operations; never disable it.
- Each subgraph creates loaders per incoming request in its context factory.
- `__resolveReference` loads through a loader, collapsing N entity references from the router into one query.
- Choose entity keys that minimize cross-subgraph hops; avoid `@requires` chains on hot paths.

## 10. Subscriptions at scale

- Protocol: `graphql-ws` for WebSocket; SSE for read-only streams (no upgrade, works with HTTP/2 multiplexing, less infrastructure).
- More than one instance: publish through a shared pub/sub backend; in-memory pub/sub only works in a single process.
- Filter on the server: subscribe to a scoped topic (`ORDER_UPDATED:<orderId>`) or apply a filter predicate before sending, so irrelevant events never cross the wire.
- Connection health, reconnect, backpressure and fan-out limits: `realtime-connections`.

## 11. Client-side levers (same team owns both ends)

- HTTP-level batching coalesces operations into one request but is processed by a single instance and can sidestep per-request limits; cap batch size on the server. Persisted queries over HTTP/2 multiplexing is usually the better first step.
- Client caches need garbage collection in long-lived sessions; unbounded client stores are a common regression.

## 12. Load testing

Script a weighted mix of real operations with randomized variables (so caches do not hide cost), ramp load in stages, and set thresholds:

```text
stages: 2 min to 10 virtual users, 5 min at 50, 2 min down to 10
mix:    60% listUsers, 30% userDetails(id = random 1..1000), 10% search(q = random term)
check:  HTTP 200, body parses as JSON, no "errors" key
pass:   p95 latency < 500 ms, check success rate > 99%
```

k6 handles GraphQL over HTTP and WebSocket; lighter tools suit CI smoke tests.

## 13. Audit report template

```text
GRAPHQL PERFORMANCE AUDIT
Operations reviewed: <n>   Window: <dates>

Query analysis
- Slow operations (p95 > target): <list with p95>
- N+1 found: <field, batch sizes before -> after>
- Over-fetching or missing projection: <fields>
- Cache opportunities: <operation or field, expected hit rate>

Database impact
- Queries per request (median, p95): <before -> after>
- Index recommendations: <list>

Recommendations (highest impact first)
1. <change> | expected effect: <measured or estimated> | evidence: <test or trace>
```
