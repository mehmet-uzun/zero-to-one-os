# Error model

## Principles

1. Fail fast and loudly at the boundary where the problem is detected.
2. Errors are typed values with a stable `code`, not free-form strings.
3. User messages differ from developer messages: users get a safe sentence, logs get the full context.
4. Never swallow an error: every catch handles it, re-throws it (wrapped with context), or records it as a reported partial failure.
5. Error codes are part of the API contract; document every code a client can receive.

## Categories

| Category | Examples | Handling |
|---|---|---|
| Expected, caller's fault | Validation, not found, conflict, forbidden | Typed error or result value, 4xx, log at info |
| Expected, transient | Timeout, connection reset, 503, rate limited | Retry policy (one layer), then typed dependency error, 503/504 |
| Unexpected | Null dereference, invariant broken, unknown exception | Generic 500, log at error with stack and correlation ID, alert on rate |
| Unrecoverable | Out of memory, corrupted state, missing required config at boot | Crash and let the supervisor restart; validate config at startup |

## Hierarchy and status mapping

| Class | `code` | Status | `retryable` | Log level |
|---|---|---|---|---|
| `ValidationError` | `VALIDATION_ERROR` | 422 (or 400, per contract) | no | info |
| `UnauthorizedError` | `UNAUTHORIZED` | 401 | no | info |
| `ForbiddenError` | `FORBIDDEN` | 403 | no | warn |
| `NotFoundError` | `NOT_FOUND` | 404 | no | info |
| `ConflictError` | `CONFLICT` | 409 | no | info |
| `RateLimitError` | `RATE_LIMITED` | 429 + `Retry-After` | after the delay | info |
| `DependencyUnavailableError` | `DEPENDENCY_UNAVAILABLE` | 503 | yes | warn |
| `DependencyTimeoutError` | `UPSTREAM_TIMEOUT` | 504 | yes | warn |
| anything else | `INTERNAL_ERROR` | 500 | no | error |

TypeScript:

```typescript
export class AppError extends Error {
  constructor(
    message: string,
    public readonly code: string,
    public readonly status = 500,
    public readonly details?: unknown,
    public readonly retryable = false,
    options?: { cause?: unknown },
  ) {
    super(message, options);
    this.name = new.target.name;
    Object.setPrototypeOf(this, new.target.prototype); // keeps instanceof working when transpiled to ES5
  }
}
export class NotFoundError extends AppError {
  constructor(resource: string, id: string) { super(`${resource} not found: ${id}`, "NOT_FOUND", 404); }
}
export class ValidationError extends AppError {
  constructor(message: string, details: { field: string; message: string }[]) {
    super(message, "VALIDATION_ERROR", 422, details);
  }
}
export class RateLimitError extends AppError {
  constructor(public readonly retryAfterMs: number) { super("Rate limit exceeded", "RATE_LIMITED", 429); }
}
export class DependencyUnavailableError extends AppError {
  constructor(dependency: string, cause?: unknown) {
    super(`${dependency} unavailable`, "DEPENDENCY_UNAVAILABLE", 503, undefined, true, { cause });
  }
}
```

Python:

```python
class AppError(Exception):
    code, status, retryable = "INTERNAL_ERROR", 500, False

    def __init__(self, message: str, *, details: list[dict] | None = None):
        super().__init__(message)
        self.details = details or []

class NotFoundError(AppError):
    code, status = "NOT_FOUND", 404

class ValidationError(AppError):
    code, status = "VALIDATION_ERROR", 422

class DependencyUnavailableError(AppError):
    code, status, retryable = "DEPENDENCY_UNAVAILABLE", 503, True

# Wrap foreign errors with context, keep the cause:
try:
    receipt = payments.charge(order.total)
except PaymentTimeout as exc:
    raise DependencyUnavailableError("payment service") from exc
```

Go, sentinel errors and wrapping:

```go
var (
    ErrNotFound     = errors.New("not found")
    ErrConflict     = errors.New("conflict")
    ErrUnavailable  = errors.New("dependency unavailable")
)

func (r *UserRepo) FindByID(ctx context.Context, id string) (*User, error) {
    u, err := r.query(ctx, id)
    if errors.Is(err, sql.ErrNoRows) {
        return nil, fmt.Errorf("user %s: %w", id, ErrNotFound)
    }
    if err != nil {
        return nil, fmt.Errorf("querying user %s: %w", id, err)
    }
    return u, nil
}
// The handler maps with errors.Is / errors.As; unknown errors become 500.
```

## Global handler

One place converts errors to the wire format defined by the API contract (a JSON envelope such as `{"error": {"code", "message", "details"}}` or RFC 9457 `application/problem+json`):

```typescript
export function toHttp(error: unknown, correlationId: string) {
  if (error instanceof AppError) {
    return { status: error.status, body: { error: {
      code: error.code, message: userMessage(error.code),
      ...(error.details ? { details: error.details } : {}), correlationId } } };
  }
  if (isSchemaValidationError(error)) {          // e.g. a schema library's error type
    return { status: 422, body: { error: { code: "VALIDATION_ERROR",
      message: userMessage("VALIDATION_ERROR"), details: fieldIssues(error), correlationId } } };
  }
  logger.error({ err: error, correlationId }, "unhandled error");   // full detail only in logs
  return { status: 500, body: { error: { code: "INTERNAL_ERROR",
    message: userMessage("INTERNAL_ERROR"), correlationId } } };
}
```

Rate-limit errors also set `Retry-After`; 401 sets `WWW-Authenticate` for bearer auth.

## User message catalog

```typescript
const USER_MESSAGES: Record<string, string> = {
  NOT_FOUND: "The requested item could not be found.",
  UNAUTHORIZED: "Please sign in to continue.",
  FORBIDDEN: "You don't have permission to do that.",
  VALIDATION_ERROR: "Please check your input and try again.",
  CONFLICT: "This item was changed or already exists. Refresh and try again.",
  RATE_LIMITED: "Too many requests. Please wait a moment and try again.",
  DEPENDENCY_UNAVAILABLE: "A service we depend on is unavailable. Please try again shortly.",
  INTERNAL_ERROR: "Something went wrong on our end. Please try again later.",
};
export const userMessage = (code: string) => USER_MESSAGES[code] ?? USER_MESSAGES.INTERNAL_ERROR;
```

Never put stack traces, SQL, file paths, hostnames or internal IDs in user-visible text.

## Exceptions or result values

| Use | When |
|---|---|
| Result type (`{ ok: true, value } \| { ok: false, error }`) | Failure is expected and common: parsing, validation, business rules, "not found" in a lookup |
| Exception | Failure is unexpected, or must unwind several layers |
| Crash | Programmer error at startup, invalid configuration |

```typescript
type Result<T, E = AppError> = { ok: true; value: T } | { ok: false; error: E };
const ok = <T>(value: T): Result<T> => ({ ok: true, value });
const err = <E>(error: E): Result<never, E> => ({ ok: false, error });
```

## Logging rules

- Log once, at the boundary that handles the error, with correlation ID, operation, principal and tenant IDs. Lower layers wrap and re-throw without logging.
- 4xx at info (or warn for authorization denials), 5xx at error, retries at warn with attempt number and delay.
- Never log secrets, tokens, passwords or full payment data.
- Async work surfaces errors: no fire-and-forget promises or tasks without an error handler.

## Validation errors

Collect all field errors in one pass and return them together (`details: [{field, message}]`) instead of failing on the first one.

## Partial failures in batches

```python
from dataclasses import dataclass, field

@dataclass
class BatchResult:
    succeeded: dict[int, object] = field(default_factory=dict)
    failed: dict[int, str] = field(default_factory=dict)      # index -> error code

def process_batch(items) -> BatchResult:
    result = BatchResult()
    for i, item in enumerate(items):
        try:
            result.succeeded[i] = process(item)
        except AppError as exc:
            result.failed[i] = exc.code
    return result
```

Report per-item outcomes to the caller (HTTP 207 or a 200 body with item statuses, per contract); retry only the failed items.

## Checklist

- [ ] Every catch handles, wraps and re-throws, or reports; none are empty.
- [ ] One global handler produces the contract's error format.
- [ ] Unknown errors return a generic 500; details only in logs.
- [ ] Every error class has a stable `code`, status and documented meaning.
- [ ] Retry logic consults `retryable`, never retries 4xx except 408 and 429.
- [ ] Error paths have tests, not only happy paths.
