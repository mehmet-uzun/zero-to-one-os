---
name: graphql-api
description: "Use for GraphQL work: schema design, thin resolvers, N+1 and dataloader batching, depth/complexity/alias limits, persisted queries, federation, subscriptions. TR: GraphQL şema tasarımı, resolver, N+1 sorunu, sorgu karmaşıklık sınırı, federasyon."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# GraphQL API

Design the GraphQL schema from the client's perspective, keep resolvers thin and free of N+1 queries, bound what a single operation may cost, and scale federation and subscriptions, then prove it with schema checks, code generation and measured batch sizes.

## When to use

- Designing a new GraphQL schema or evolving an existing one (types, nullability, pagination, mutations, deprecations).
- Writing or reviewing resolvers, loaders, context setup or error handling.
- A GraphQL endpoint is slow, issues many database queries per request, or can be abused with deep, wide or aliased queries.
- Adding persisted queries or trusted documents, response caching, federation subgraphs, or subscriptions.

## When not to use

- Choosing between REST, gRPC, events and GraphQL, or designing a REST, gRPC or AsyncAPI contract: use `api-contract-design`.
- Transport-level realtime concerns that are not GraphQL-specific (heartbeat, reconnect, backpressure, fan-out infrastructure): use `realtime-connections`; this skill covers the subscription schema and resolvers.
- The authentication and authorization model itself (tokens, roles, tenant isolation): use `backend-access-control`; this skill covers where GraphQL enforces it.
- Database index or query-plan tuning surfaced by resolver analysis: use the database skills.

## Steps

1. **Discover the current setup; repo conventions win.** Find the schema source (`*.graphql` SDL files or code-first types), the server library and its plugins, the context factory, existing loaders, codegen config, limit or cost plugins, the persisted-operations manifest, federation config and subscription transport. Follow what exists; note deviations as decisions.
2. **Design from client jobs, not tables.** List the screens or integrations and the exact data each needs; shape queries around those jobs. The schema is a contract: schema changes follow the change protocol in `api-contract-design` (propose, review the diff with consumers, regenerate, verify).
3. **Apply the type rules.**
   - Name types as domain nouns (`User`, `Order`); no `Get` prefixes or `Type` suffixes. camelCase fields and arguments, PascalCase types, SCREAMING_SNAKE_CASE enum values.
   - Entities implement `interface Node { id: ID! }` with globally unique, opaque IDs.
   - Enums for fixed sets; custom scalars (`DateTime`, `Email`, `URL`) that validate in their parse functions.
   - A dedicated input type for every mutation; unions for polymorphic results (`union SearchResult = User | Product`).
   - Relay connections (`edges`, `node`, `cursor`, `pageInfo`) for every list that can grow, with a maximum `first`/`last`; plain lists only for small bounded sets.
   - Nullability: non-null when the domain guarantees a value (IDs, required attributes). Keep nullable any field resolved from another service, subgraph or slow source that can fail on its own: a null in a non-null field propagates up to the nearest nullable parent and wipes sibling data. Output nullable to non-null is a safe change, non-null to nullable is breaking; for arguments and input fields it is the reverse.
   - Split the schema into domain modules (`extend type Query` per module), not one monolithic file. Patterns: [references/schema-design.md](references/schema-design.md).
4. **Design mutations and errors.** Pick one style per schema:
   - Payload with errors: `createUser(input: CreateUserInput!): CreateUserPayload!` where the payload holds the result and `errors: [UserError!]!` (`field`, `message`, `code`). Best when several field errors return together.
   - Result union: `union CreateUserResult = CreateUserSuccess | ValidationError | ConflictError`, clients switch on `__typename`. Best when outcomes are mutually exclusive.

   Expected business failures live in the payload or union. Unexpected failures go to the top-level `errors` array with a machine-readable `extensions.code` (`FORBIDDEN`, `NOT_FOUND`, `BAD_USER_INPUT`, `INTERNAL_SERVER_ERROR`), never stack traces or internal details. Log resolver errors with a correlation ID.
5. **Keep resolvers thin.** A resolver extracts arguments, calls a service function and returns the result; services return domain objects and own business rules. Add field resolvers only for computed values or a separate data source. Authenticate once in the context factory (verify the token, attach the principal); check object-level permissions in services or loaders against that principal, so every path that reads an object enforces them.

   ```text
   Query.user(_, {id}, ctx)        -> ctx.services.user.findById(ctx.principal, id)
   User.orders(user, args, ctx)    -> ctx.loaders.ordersByUserId.load({userId: user.id, first: args.first, after: args.after})
   ```

6. **Remove N+1 with request-scoped batching.** Every relationship field goes through a loader (DataLoader in JavaScript, its equivalents elsewhere):
   - Create loaders per request in the context factory, never at module scope; a shared loader caches one user's data for another.
   - The batch function makes one query for all keys and returns results in key order with the same length; a missing key yields null or an error at its index.
   - Normalize keys (`cacheKeyFn`, for example lower-cased emails); include pagination arguments in the key for paginated relations.
   - Fetch only requested columns using a resolve-info parser that understands fragments and aliases.
   - Track resolver timings: a resolver above about 100 ms at p95 needs batching, projection or caching. When one slow part holds back a large response, use incremental delivery (`@defer`, `@stream`) if the server library and every client support it.
   Details and instrumentation: [references/performance.md](references/performance.md).
7. **Bound every operation before execution.** Enforce together: maximum depth (7 to 10), a cost or complexity budget where list fields multiply by `first`/`last`, maximum aliases, maximum directives, maximum tokens, and a page-size cap. Prefer one maintained limits bundle for the server library over hand-wired validators; in a federated graph also use router-level demand control (`@cost`, `@listSize`). Derive budgets from the measured cost of real operations plus headroom; rejections return a clear `extensions.code` before any resolver runs.
8. **Choose persisted operations deliberately.**

   | Clients | Choose | Effect |
   |---|---|---|
   | You build every client and can extract operations at build time | Trusted documents (build-time allowlist) | Only known operations run; strongest posture; limits become a backstop |
   | Your own clients, but no build-time extraction | Automatic persisted queries | Smaller requests and cacheable GETs; arbitrary queries still allowed, so keep all limits |
   | Third-party or unknown clients | Neither | Rely on runtime limits, rate limiting and cost accounting |

9. **Harden for production.** Disable introspection in production (publish the SDL as documentation if third parties need it); it is not a security boundary, so limits and authorization still apply. Accept mutations only over POST; GET only for queries. Cap operations per batched HTTP request or disable batching. Never expose stack traces. Keep variable values and results out of traces and logs when they may contain personal data.
10. **Evolve without breaking.** Deprecate with `@deprecated(reason: "Use X; removal after <date>")` and keep at least one deprecation cycle; check field usage before removal. Run a schema diff against the base branch in CI with the repo's pinned tool and treat breaking results like REST breaking changes.
11. **Federation, when used.** Each subgraph owns its entities and declares `@key(fields: "id")`; `__resolveReference` goes through a loader so references resolve in one batched query; use `@shareable`, `@external`, `@requires`, `@provides` deliberately; pin the federation spec version in `@link` across subgraphs; keep the router a thin composition layer with its query-plan cache sized for the operation count; run the subgraph composition check before every deploy.
12. **Subscriptions, when used.** Use the maintained `graphql-ws` protocol (not the deprecated `subscriptions-transport-ws`) or SSE for read-only streams. Publish through a shared pub/sub backend when more than one instance runs; scope topics per entity (`ORDER_UPDATED:<id>`) and filter on the server so clients receive only their events; authorize on subscribe and again per event for sensitive data. Connection lifecycle rules come from `realtime-connections`.
13. **Cache with the right key.** Use per-type and per-field cache hints; key private responses by the authenticated principal taken from server-side context, never by a client-supplied header. CDN caching only for GET persisted queries over public data. `totalCount` is opt-in, cached briefly or approximate on large tables.
14. **Generate types.** Generate resolver signatures and client types or typed documents from the schema with the repo's pinned codegen; never hand-write resolver types. Run codegen in CI to catch drift between server and clients.

## Verification

- The schema builds and validates with the repo's pinned tooling (server startup or schema check; `rover subgraph check` or the equivalent composition check for federation).
- A schema diff against the base branch shows no breaking changes, or each one went through deprecation and consumer review.
- Codegen succeeds and the generated diff contains only the intended changes.
- N+1 evidence from an integration test against a test server: query a list of at least 10 parents with a relationship field and record database queries per request and loader batch sizes. Query count stays constant as N grows, and no batch of the relationship loader has size 1 for N > 1. Quote the numbers.
- Limit evidence: tests send an over-deep query, an over-budget query and an alias-flood query; each is rejected with the configured `extensions.code` before resolvers run.
- Production config: introspection off, GET mutations rejected, unknown persisted-operation hashes rejected when trusted documents are enforced.
- Subscriptions: with two instances, an event published on one reaches a subscriber on the other; a subscriber for entity A never receives entity B's events.

## Pitfalls

- **Module-scope loaders** cache data across users and requests; always per request.
- **Batch results in database order** instead of key order silently attach data to the wrong parent.
- **Naive `totalCount`** runs `COUNT(*)` on every page and undoes cursor pagination.
- **Complexity limit without an alias limit**: one expensive field aliased hundreds of times still exhausts the server.
- **Response cache keyed by a client header** (`user-id`) lets any client read another user's cached data.
- **Non-null everywhere** on fields from other services turns one failing dependency into an empty response.
- **Offset pagination on large lists** degrades with depth and repeats or skips rows under concurrent writes.
- **Database schema as GraphQL schema** couples clients to storage and leaks internals.
- **In-memory pub/sub** with several instances drops events for clients connected elsewhere.
- **Compiling or caching arbitrary operations**: query compilation caches must be bounded and gated by the operation allowlist, or clients can force unbounded CPU work.
- **Large HTTP batches** bypass per-request rate limits and pin work to one instance; cap batch size or prefer persisted queries over HTTP/2.
- **Directive-based auth** (`@auth`) that a new field forgets is an open field; make the default deny and test it.

## Requirements

- No dependency is mandatory. Optional and pinned in the repo: schema validation or composition CLI, GraphQL code generator, a limits plugin bundle for the server library, a shared pub/sub backend for multi-instance subscriptions, a load-testing tool.

## References

- [references/schema-design.md](references/schema-design.md): modular schema, nullability, interfaces, unions, inputs, Relay connections, mutation payloads, arguments, scalars, directives, evolution.
- [references/performance.md](references/performance.md): measurement, loaders, projection, limits, persisted operations, caching, federation and subscription scaling, load testing, audit template.
