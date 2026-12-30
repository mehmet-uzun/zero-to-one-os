# Go review notes

Load with `universal.md`. Only Go specifics are here.

## Before reviewing

Examples (prefer the project's own make targets): `go vet ./...`, `staticcheck ./...`, `golangci-lint run`, `go test -race ./...`, `govulncheck ./...`.

## Risk signals

- `fmt.Println` / `log.Println` debugging left in; `//nolint` without a reason; `unsafe` imports.

## Security

- `database/sql` queries built with `fmt.Sprintf` or `+`: use `?` / `$N` placeholders.
- `os/exec` with user-controlled arguments.
- User paths without `filepath.Clean` plus a prefix check.
- `text/template` used for HTML output instead of `html/template`.
- `InsecureSkipVerify: true` in TLS config.

## Errors

- Errors discarded with `_` without a comment saying why it is safe.
- `return err` without context: wrap with `fmt.Errorf("doing X: %w", err)`.
- Comparing errors with `==` or by string: use `errors.Is` / `errors.As`.
- `panic` for expected runtime errors; reserve it for programming errors and unrecoverable init failures.
- `recover()` that swallows a panic without logging.
- Error strings starting with a capital letter or ending in punctuation (convention).

## Concurrency

- Goroutines without an owner, a lifetime or a cancellation path: pass `context.Context`.
- Goroutine leaks: sending on a channel nobody receives from, no `select` on `ctx.Done()`.
- `sync.WaitGroup.Add` called inside the goroutine it tracks (race).
- `sync.Mutex` copied by value; lock without `defer mu.Unlock()` on a path that can return early.
- `time.Sleep` used for synchronization.
- `context.Context` not first parameter, or not passed down to I/O calls.
- Shared maps written from several goroutines without a lock.

## Resources

- `resp.Body` not closed on every path (`defer resp.Body.Close()` right after the error check).
- `rows.Close()` missing after `Query` (leaks the connection); `rows.Err()` not checked after iteration.
- Cancel function from `context.WithCancel` / `WithTimeout` never called.
- `defer` inside a loop: resources pile up until the function returns.

## Performance

- `append` in hot loops without preallocating (`make([]T, 0, n)`).
- `fmt.Sprintf` for simple concatenation; string `+=` in loops instead of `strings.Builder`.
- A goroutine per request for CPU-bound work instead of a worker pool.

## Idioms

- Early returns over `if/else` pyramids.
- `interface{}` / `any` where a concrete type or generics fit; interfaces defined before a second implementation exists.
- Mutable package-level variables.
- Prefer `errgroup` or `WaitGroup` over ad hoc channel coordination.
- Table-driven tests for functions with many cases.
