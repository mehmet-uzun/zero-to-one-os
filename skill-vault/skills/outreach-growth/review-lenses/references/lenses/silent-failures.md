# Lens: silent failures

Can an error in the changed code happen without anyone knowing: no log a maintainer can use, no signal to the caller, no message the user can act on? Every error must be surfaced, logged with context, or deliberately and visibly handled.

## 1. Inventory the error handling in the diff

- Every `try`/`catch`/`except`/`rescue`, `Result`/`Either` handling, error callback and error event handler.
- Every branch that handles an error state, and every default value or fallback used on failure.
- Every place that logs an error and continues.
- Optional chaining or null coalescing that can skip a required operation (`obj?.save()`).
- Every ignored return value: `_ = f()`, `let _ = result`, `try?`, `runCatching { }.getOrNull()`, `.catch(() => {})`, unchecked C return codes.
- Retry loops and timeouts.

## 2. Question each handler

**Catch specificity**
- Does it catch only the expected error types?
- **List every unexpected error type this handler could hide** (for example: a catch around a JSON parse that also wraps the network call hides timeouts, auth failures and programming errors such as `TypeError`).
- Should it be several handlers for different failure modes?

**Logging**
- Logged at the right severity, with what failed and the identifiers needed to trace it (operation, entity id, request id)?
- Uses the project's own logger and error-reporting convention rather than `print` or a new ad hoc scheme?
- Would this log let someone debug the problem months from now? No secrets or personal data in the log.

**Caller and user feedback**
- Does the caller learn that the operation failed, or does it receive something that looks like success?
- Is a user-facing message specific and actionable (what went wrong, what to do), without leaking internals?

**Fallbacks**
- Was this fallback asked for or documented? Does it mask the underlying problem? Would a user be confused to see fallback behavior instead of an error?
- A fallback to a mock, stub, fake or sample data outside test code is a finding.

**Propagation**
- Should the error bubble up to a higher handler instead of being caught here?
- Does catching here skip cleanup or leave state half-written?

## 3. Hidden-failure patterns

- Empty catch blocks.
- Catch blocks that only log and continue while the caller assumes success.
- Returning `null`, `undefined`, `None`, an empty list or a default on error without logging.
- Fallback chains that try several approaches without recording why the first failed.
- Retries that exhaust silently; retries at two layers at once (application retry around a client that already retries) multiplying load and latency.
- Batch processing that aborts the whole batch on one bad item, or the opposite: drops failed items without reporting them. Prefer returning succeeded and failed items separately.
- Background jobs: one bad record should be logged and skipped, not crash the worker; but the failure count must be visible.
- Fire-and-forget async work whose rejection nobody observes.
- Cancellation swallowed by a broad catch (Kotlin `CancellationException`, Python `asyncio.CancelledError` caught by a bare `except:` or `except BaseException` and not re-raised, .NET `OperationCanceledException`): it breaks structured cancellation.
- Partial-failure paths that leave state inconsistent.

## Severity guide

| Case | Severity |
|---|---|
| Failure that reports success, loses or corrupts data, or hides a security error | CRITICAL |
| Broad catch on a main path, unjustified fallback, swallowed cancellation, mock fallback in production | HIGH |
| Poor or generic message, missing log context, catch broader than needed with low impact | MEDIUM |

## Extra fields per finding

- **Hidden errors:** the specific error types or situations this handler can hide.
- **User impact:** what the user or operator experiences, and how debugging is affected.

Note error handling that is done well when you see it; it is rare and worth keeping as a pattern.
