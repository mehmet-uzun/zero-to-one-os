# Go

Assumes Go 1.22 or later; notes mark older behaviour. Read the `go` directive in `go.mod` first.

## Detect

- `go.mod` (module path, `go` and `toolchain` directives), `go.work` for multi-module workspaces.
- HTTP: standard `net/http` (1.22+ `ServeMux` patterns such as `"GET /items/{id}"`), or chi, gin, echo, fiber. RPC: `google.golang.org/grpc`. Data: `database/sql`, pgx, sqlc, gorm.
- Lint config: `.golangci.yml` / `.golangci.yaml`; build entry points under `cmd/`.

## Idioms

- Clear beats clever: return early, keep the happy path unindented, no nested closures to save a line.
- **Accept interfaces, return concrete types.** Define the interface in the package that consumes it, keep it to one to three methods, and do not add one until there is a second implementation or a test seam that needs it.

  ```go
  package service

  // UserStore is what this service needs; the concrete store lives elsewhere.
  type UserStore interface {
      GetUser(ctx context.Context, id string) (*User, error)
  }
  ```

- **Make the zero value useful** (`sync.Mutex`, `bytes.Buffer` work uninitialised). A nil map panics on write, so initialise maps in the constructor.
- **Functional options** for constructors with several optional settings:

  ```go
  type Option func(*Server)

  func WithTimeout(d time.Duration) Option { return func(s *Server) { s.timeout = d } }

  func NewServer(addr string, opts ...Option) *Server {
      s := &Server{addr: addr, timeout: 30 * time.Second}
      for _, opt := range opts {
          opt(s)
      }
      return s
  }
  ```

- `context.Context` is the first parameter of anything that does I/O or may block; never store it in a struct.
- No package-level mutable state and no `init()` that opens connections; inject dependencies (`NewServer(db *sql.DB)`).
- Package names are short, lowercase, singular and do not stutter (`user.Service`, not `userservice.UserService`).
- Layout: `cmd/<binary>/main.go` for entry points, `internal/` for code other modules must not import, `pkg/` only for genuinely public library code; group by domain (`internal/auth/` holds its handler, service and store), not by layer.
- Use one receiver kind per type (all pointer or all value receivers).
- Preallocate when the length is known (`make([]T, 0, len(in))`); build strings with `strings.Builder` or `strings.Join`; reach for `sync.Pool` only after a profile shows allocation pressure.
- Check the standard library (`net/http`, `encoding/json`, `database/sql`, `log/slog`, `slices`, `maps`) before adding a dependency.

## Concurrency

- Every goroutine needs an exit path: tie it to `ctx.Done()` or to a channel the owner closes. Only the sender closes a channel.
- Fan-out that can fail: `errgroup.WithContext` (`golang.org/x/sync/errgroup`); bound it with `g.SetLimit(n)`.

  ```go
  g, ctx := errgroup.WithContext(ctx)
  g.SetLimit(8)
  results := make([][]byte, len(urls))
  for i, url := range urls {
      g.Go(func() error {
          data, err := fetch(ctx, url)
          if err != nil {
              return fmt.Errorf("fetch %s: %w", url, err)
          }
          results[i] = data
          return nil
      })
  }
  if err := g.Wait(); err != nil {
      return nil, err
  }
  ```

- Since Go 1.22 each loop iteration has its own variable; the old `i, url := i, url` copy is needed only in modules whose `go` directive is below 1.22.
- A goroutine that hands back one result must not block forever if nobody receives: buffered channel of size 1 plus a `select` on cancellation.

  ```go
  ch := make(chan []byte, 1)
  go func() {
      data, err := fetch(ctx, url)
      if err != nil {
          return
      }
      select {
      case ch <- data:
      case <-ctx.Done():
      }
  }()
  ```

- Keep `sync.Mutex` critical sections small; `sync.Once` for one-time initialisation; `sync.Map` only for cache-like, mostly-read keys.
- Graceful shutdown: `ctx, stop := signal.NotifyContext(ctx, os.Interrupt, syscall.SIGTERM)`, then `server.Shutdown` with a timeout context.
- Run tests with `-race`; data races are bugs even when tests pass.

## Errors

- Return the error last and check it immediately.
- Wrap with context and `%w` so callers can inspect: `fmt.Errorf("load config %s: %w", path, err)`. Use `%v` only when you deliberately hide the cause.
- Sentinel errors (`var ErrNotFound = errors.New("not found")`) for conditions callers branch on; a custom error type only when callers need structured fields. Inspect with `errors.Is` and `errors.As`, never by comparing strings. `errors.Join` combines several errors.
- Handle an error once: either log it or return it, not both at every layer.
- No `panic` for control flow; panic only on programmer errors such as impossible states at start-up.
- Ignoring an error is explicit and explained: `_ = conn.Close() // best effort, already failing`. For files you wrote, check the `Close` error.

## HTTP

- Never use `http.DefaultClient` or `http.Get` in production code: create a client with `Timeout`. Servers set `ReadHeaderTimeout`, `ReadTimeout`, `WriteTimeout` and `IdleTimeout`.
- Middleware is `func(http.Handler) http.Handler`; request-scoped values (user ID, trace ID) travel in the context.
- Always `defer resp.Body.Close()`; cap request bodies with `http.MaxBytesReader`.
- Decode JSON into tagged structs and validate before use.

## Testing

- Table-driven tests with `t.Run` subtests; `t.Parallel()` where no state is shared; `t.Helper()` in helpers; `t.Cleanup()` for teardown.
- `httptest.NewRecorder` for handlers, `httptest.NewServer` for code that calls HTTP.
- Fakes through small interfaces instead of reflection-heavy mocking.
- Benchmarks (`func BenchmarkX(b *testing.B)`) for hot paths; fuzz tests (`func FuzzX(f *testing.F)`) for parsers.
- `go test -count=1` bypasses the test cache when you need a fresh run.

## Anti-patterns

| Anti-pattern | Fix |
|---|---|
| `result, _ := doSomething()` | Handle the error or document why ignoring it is safe |
| `panic(err)` on a lookup failure | Return the error |
| Context stored in a struct field | Pass `ctx` as the first parameter |
| Naked `return` in a long function with named results | Return values explicitly |
| Interface defined next to its only implementation | Define it at the consumer, or drop it |
| Fire-and-forget goroutine | Give it a cancellation path and an owner that waits |
| Global `db` opened in `init()` | Construct in `main`, inject |
| `http.DefaultClient` without timeout | Dedicated client with `Timeout` |
| Mixed value and pointer receivers on one type | Pick one |
| String concatenation in a loop | `strings.Builder` or `strings.Join` |

## Closing chain

```bash
test -z "$(gofmt -l .)"          # or: test -z "$(goimports -l .)"
go build ./...
go vet ./...
golangci-lint run                 # when .golangci.yml exists; otherwise staticcheck ./... if installed
go test -race ./...
go mod tidy && git diff --exit-code go.mod go.sum
```

The last line must leave no diff: a dirty `go.mod` or `go.sum` means the module files were not tidied.
