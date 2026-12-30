# Python anti-pattern checklist

Run through this before finalising a change or while reviewing one. Each line is a defect class; cite the line and the fix.

## Infrastructure

- [ ] **Scattered timeout and retry logic.** Fix: one client wrapper or decorator owns timeouts and retries.
- [ ] **Double retry** (application retries a client that already retries). Fix: retry at one layer; know the client's and the platform's behaviour.
- [ ] **Hard-coded configuration or secrets.** Fix: typed settings from the environment ([configuration.md](configuration.md)).
- [ ] **Network call without a timeout.** Fix: explicit timeout on every client.

## Architecture

- [ ] **Internal types leak** (ORM model or protobuf returned from an API handler). Fix: response schema or DTO.
- [ ] **I/O mixed into business logic** (SQL inside a pricing function). Fix: repository fetches, pure function decides.
- [ ] **Layer violation** (service imports from the API package). Fix: move shared types down.

## Errors

- [ ] **`except Exception: pass`** or bare `except:`. Fix: catch specific types; log with traceback; re-raise or convert.
- [ ] **Lost cause** (`raise NewError(...)` without `from exc`). Fix: chain it.
- [ ] **Batch aborts on the first bad item.** Fix: collect successes and failures, report both.
- [ ] **No validation at the boundary** (`User(**data)` on raw input). Fix: `Model.model_validate(data)` or explicit checks before any work.
- [ ] **Swallowed cancellation** (`except asyncio.CancelledError` without re-raise). Fix: clean up and re-raise.

## Resources and async

- [ ] **Unclosed resources** (file, connection, client opened without `with`). Fix: context manager.
- [ ] **Blocking call inside `async def`** (`time.sleep`, `requests`, sync DB driver). Fix: async-native library or `asyncio.to_thread`.
- [ ] **New HTTP client per request.** Fix: one shared client with a connection pool.
- [ ] **Fire-and-forget task without a reference.** Fix: TaskGroup or keep and await the task.

## Types and language

- [ ] **Untyped public function** or bare `list` / `dict` return types. Fix: full annotations with type parameters.
- [ ] **Mutable default argument** (`def f(items=[])`). Fix: `None` default and create inside.
- [ ] **`Any` spreading through the code.** Fix: precise types, `Protocol`, generics; `Any` only at untyped third-party edges.
- [ ] **String concatenation in a loop.** Fix: list and `join`.

## Tests

- [ ] **Only the happy path is tested.** Fix: invalid input, duplicates, timeouts, permission errors.
- [ ] **Everything mocked** so the test proves nothing. Fix: mock external services only; integration tests for critical paths.
- [ ] **Time- or order-dependent tests.** Fix: inject or freeze the clock; isolate state.

## Quick fixes

| Anti-pattern | Fix |
|---|---|
| Scattered retries | Central decorator or client wrapper |
| Hard-coded config | Environment variables plus typed settings |
| ORM model in API response | Response schema |
| SQL in business logic | Repository plus pure function |
| Bare except | Specific exceptions, logged, re-raised |
| Batch stops on first error | Result object with successes and failures |
| No input validation | Pydantic model at the boundary |
| Unclosed resources | Context managers |
| Blocking in async | Async-native libraries or `to_thread` |
| Missing types | Annotate all public APIs |
| Happy-path-only tests | Error and edge-case tests |
