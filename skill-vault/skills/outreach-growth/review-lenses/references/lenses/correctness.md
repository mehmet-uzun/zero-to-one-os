# Lens: correctness

Does the changed code do what its name, comment, caller and spec expect, on every supported path? Walk every changed function yourself; this lens runs on every review.

**Finding threshold:** report a defect only when you can state the triggering scenario and the caller-visible consequence (wrong result, crash, corruption, compatibility break, leaked state). Omit it when no such consequence can be established.

## Logic and boundaries

- Off-by-one: loop bounds, slice indices, ranges, `>` versus `>=`, inclusive versus exclusive ends.
- Condition polarity: negations inside compound conditions, inverted early returns.
- Falsy traps: `0`, `""`, empty collections treated as "missing"; `null` versus `undefined` handled inconsistently.
- Date and time: time zones, local versus UTC, milliseconds versus seconds, DST, end-of-month arithmetic.
- Numeric: integer overflow, float equality, rounding of money, division by zero on an empty set.
- Logic that contradicts the function name, comment or docstring: one of them is wrong; flag the inconsistency.

## Missing data

- A missing key, row, record or `null` silently coerced to `0`, `""`, `[]` or a default object in normal (non-error) code: `dict.get(k, 0)`, `?? 0`, `.unwrap_or_default()`, `getOrDefault`. Ask whether the caller can tell "absent" from "zero". (Fallbacks inside error handlers belong to the silent-failures lens.)
- A lookup by id that assumes the record exists without handling absence.

## State and lifecycle

- State that leaks across requests or users: module-level mutables, mutable default arguments, singleton caches holding user data, class-level fields in request-scoped code.
- State transitions: only valid transitions are allowed (for example `CANCELLED → PROCESSING` must be rejected).
- Shared state mutated across an `await`, callback, retry, reconnect, cancellation, cleanup or rollback boundary: can stale or failing work overwrite, revert or dispose state that surviving work owns? Name the interleaving and the missing invariant (ownership, generation number, identity check, transaction, revalidation, serialization).
- A new validation or failure path that runs after resources or observable state were acquired: is cleanup explicit, and is the primary error preserved rather than replaced by a cleanup error?

## Atomicity and races

- Read-modify-write (read, compute, write) outside a transaction or lock.
- Create-if-absent with a plain insert where two callers can both create; use a unique constraint plus upsert, or a lock.
- Claim races: can two workers claim the same job or item?
- External side effects (emails, payments, webhooks, queue messages) not idempotent under retry; idempotency key checked only after state was already changed.
- Time-of-check to time-of-use on files, permissions or balances.

## Contracts and consumers

- Every added or changed public field, config value, event, serialized value or wire value: follow it through all construction, forwarding, adapter and consumption paths. Flag paths that silently drop, reshape or reject it (default path, missing-value path, error path, specialized path).
- After an API, schema or signature change, every consumer is updated, including generated clients, exports and public import paths.
- Parity between sync and async, streaming and non-streaming, initial and resumed paths only where the requirement or existing contract covers both. Symmetry alone is not a requirement.
- Order of parameters and fields in exported APIs is a compatibility contract: new optional ones go at the end.
- Persisted, resumed, provider-supplied or manifest data treated as authority for a security, identity or cleanup decision without validation.

## API reality

- Calls, imports or options that may not exist in the installed version: confirm in the lockfile, vendored source or docs. Mark uncertainty as "verify `<api>` exists in `<package>` `<version>`" rather than asserting either way.
- Twin APIs from a sibling framework (one web framework's helper used in another, another language's stdlib name).
- Deprecated APIs introduced in new code.

## Not this lens

- Error swallowing and fallbacks on failure: silent-failures lens.
- Injection, authz, secrets: security lens.
- Unnecessary indirection or missing abstraction: simplicity and standards lenses.
- Preferring another valid design is not a correctness finding.
