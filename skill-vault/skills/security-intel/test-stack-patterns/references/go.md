# Go

## RED with a compiling skeleton

Define the signature with `panic("not implemented")` so the test compiles and fails for the right reason, then implement:
```go
func Add(a, b int) int { panic("not implemented") }   // RED: go test panics, not a compile error
```

## Table-driven tests (the standard shape)

Literal `want` values, a `name` per case, `t.Run` per row, and error rows (`wantErr bool`):
```go
tests := []struct{ name string; input string; want *Config; wantErr bool }{
    {"valid config", `{"host":"localhost","port":8080}`, &Config{Host: "localhost", Port: 8080}, false},
    {"invalid JSON", `{invalid}`, nil, true},
    {"empty input", "", nil, true},
}
for _, tt := range tests {
    t.Run(tt.name, func(t *testing.T) {
        got, err := ParseConfig(tt.input)
        if tt.wantErr { if err == nil { t.Error("expected error") }; return }
        if err != nil { t.Fatalf("unexpected error: %v", err) }
        if !reflect.DeepEqual(got, tt.want) { t.Errorf("got %+v; want %+v", got, tt.want) }
    })
}
```
Parallel subtests: `t.Parallel()` inside `t.Run` (capture the loop variable on Go versions before 1.22).

## Helpers and cleanup

`t.Helper()` in helper functions, `t.Cleanup(...)` for teardown, `t.TempDir()` for files, generics for tiny assert helpers (`assertEqual[T comparable]`). No `time.Sleep`; use channels or conditions.

## Golden files

Expected output in `testdata/<name>.golden`; an `-update` flag (`var update = flag.Bool("update", false, ...)`) rewrites them. Review the golden diff by eye before committing it: an unreviewed update turns the test into a mirror.

## Mocks via interfaces

Define a small interface at the consumer, hand-write a struct with function fields (`GetUserFunc func(id string) (*User, error)`), and return per-case behavior. Prefer an integration test when mocking everything starts to dominate.

## HTTP handlers

`httptest.NewRequest` plus `httptest.NewRecorder`, call `handler.ServeHTTP`, assert `w.Code` and body; a table over method, path, body, `wantStatus`.

## Fuzzing and benchmarks

`func FuzzParse(f *testing.F)` with `f.Add` seed corpus and a property inside (parse then re-encode must not fail); `go test -fuzz=FuzzParse -fuzztime=30s`. Benchmarks `go test -bench=. -benchmem ./...`.

## Commands and coverage

```bash
go test ./...                 go test -run "TestUser/Create" ./...
go test -race ./...           go test -count=10 ./...     # flake detection
go test -short ./...          go test -timeout 30s ./...
go test -race -coverprofile=coverage.out ./... && go tool cover -func=coverage.out
```
CI coverage step: fail below the threshold by parsing the `total` line of `go tool cover -func`. Hints: critical logic 100%, public API 90%+, general 80%+, exclude generated code.

Do not test private functions directly; test through the exported API.
