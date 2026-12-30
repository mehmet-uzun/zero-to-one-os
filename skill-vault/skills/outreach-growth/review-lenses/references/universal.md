# Universal rules: all languages

Load for every review, together with one language file. Language files do not repeat these rules.

## Risk signals in a diff

Look closer at each of these; they are not findings by themselves.

- Debug output left in production code (`print`, `console.log`, `println`, `var_dump`, debugger statements).
- New analyzer or lint suppressions (`eslint-disable`, `noqa`, `type: ignore`, `@SuppressWarnings`, `#[allow]`, `//nolint`, `@Suppress`, `#pragma warning disable`, `// ignore:`): each needs a reason in a comment. A config change that weakens strictness is an explicit finding.
- `TODO` or `FIXME` next to memory, ownership, auth, concurrency or migration code.
- Credentials, tokens, connection strings or private keys in source or committed config.
- Escape hatches: `unsafe`, `any` or `dynamic`, force unwraps and casts, `eval`.

## Size signals

Signals to look closer, never findings by themselves (see the simplicity and standards lenses):

| Signal | Look closer above |
|---|---|
| Function length | 50 lines |
| File length | 500 lines |
| Methods on one class | 20 |
| Parameters | 5 |
| Nesting depth | 4 levels |
| Branches in one function | 10 |

## Security

- String interpolation or concatenation that builds SQL, shell, LDAP or template input: require parameters or a safe API.
- Hardcoded credentials, API keys, tokens or secrets: require environment variables or a secret manager.
- User-controlled input reaching file system paths, process execution, outbound URLs or redirects without validation.
- Overly broad CORS or CSP policies.

## Async and concurrency

- Shared mutable state accessed from several threads, coroutines or tasks without synchronization.
- Fire-and-forget async work with no error path.
- Network or I/O calls without a timeout.
- Unbounded queues or thread pools with no backpressure.

## Resource management

- A file, socket, DB connection or HTTP connection acquired without a guaranteed release on every path, including errors.
- Pooled connections not returned on every path.
- Collections that grow without eviction (memory leak).
- Resources held longer than the operation they serve.

## Exception handling

- Empty catch or except blocks.
- Catching the broadest type (`Exception`, `Throwable`, `error`) where a specific type fits.
- Exceptions used for ordinary control flow ("not found"): return a value or an optional instead.
- Error context lost when re-throwing: wrap with the original cause.

## Performance

- N+1 queries: a collection loaded, then one query per item.
- Queries or API calls with no pagination or limit.
- Synchronous I/O on a thread or event loop that serves concurrent requests.
- Large objects serialized or deserialized repeatedly when they could be cached.
- String concatenation in tight loops: use a builder or join.

Performance findings need a realistic size or frequency; "could be slow" without one is LOW at most.
