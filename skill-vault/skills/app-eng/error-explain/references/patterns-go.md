# Go error patterns

Explanations only; build failures go to `build-fixer`, fixes to `debug-root-cause`. In a panic, the goroutine marked `[running]` is the one that failed.

## Runtime panics and fatal errors

| Signature | Means | Likely causes | Where to look |
|---|---|---|---|
| `panic: runtime error: invalid memory address or nil pointer dereference` | method or field access on a nil pointer | constructor returned nil with an ignored error, uninitialised struct field, nil map or interface value | the first application frame; the error returned alongside the nil |
| `panic: runtime error: index out of range [{i}] with length {n}` | index beyond slice length | empty slice, off-by-one | the slice's length at that point |
| `panic: runtime error: slice bounds out of range [:{j}] with length {n}` | invalid slice expression | computed bounds not clamped | the start and end computation |
| `panic: assignment to entry in nil map` | write to a declared but unmade map | `var m map[K]V` without `make`, struct field never initialised | the constructor of the owning struct |
| `fatal error: all goroutines are asleep - deadlock!` | every goroutine is blocked | unbuffered send with no receiver, receive on a channel nobody closes, `WaitGroup` count mismatch | the other goroutine blocks in the dump (`[chan send]`, `[chan receive]`, `[semacquire]`) |
| `panic: send on closed channel` | send after close | a non-sender closed the channel, or it was closed twice | who closes the channel; only the sender should |
| `panic: interface conversion: interface {} is {T}, not {U}` / `is nil, not {U}` | unchecked type assertion failed | unexpected dynamic type or nil | the assertion; the comma-ok form (`v, ok := x.(T)`) tells you without panicking |
| `fatal error: concurrent map writes` | unsynchronised map access from goroutines | shared map without a mutex | all writers of that map; reproduce with `go test -race` |
| `WARNING: DATA RACE` (race detector) | two goroutines touch the same memory, at least one writes, no synchronisation | shared variable, captured loop variable | the two stacks the detector prints (write and previous read) |

A missing key in a map is **not** an error in Go: `m[k]` returns the zero value. Silent zero values are a common source of "wrong output" bugs; the comma-ok form `v, ok := m[k]` distinguishes them.

## Build and module errors

| Signature | Means | Where to look |
|---|---|---|
| `undefined: {Name}` | name not visible | missing import, typo, lowercase (unexported) name in another package |
| `"{pkg}" imported and not used` / `{x} declared and not used` | Go rejects unused imports and locals | remove or use; `_ = x` only when intentional |
| `cannot use {x} (variable of type {A}) as {B} value` | type mismatch, often pointer versus value | the declared types on both sides |
| `{T} does not implement {I} (missing method {M})` | method set incomplete | method name, signature and receiver (pointer receivers do not count for value types) |
| `import cycle not allowed` | two packages import each other | the cycle printed by the compiler |
| `cannot find package` / `no required module provides package` | dependency missing from `go.mod` | `go mod tidy`, the module path |
| `module declares its path as: {a} but was required as: {b}` | module path mismatch after a rename or fork | the `module` line of the dependency, `replace` directives |
| `verifying module: checksum mismatch` | downloaded module differs from `go.sum` | a republished tag or a proxy issue; investigate before overriding |

## Reading wrapped errors

`fmt.Errorf("...: %w", err)` builds a chain read left to right, outermost context first; the last segment is the original error. `errors.Is` and `errors.As` match anywhere in the chain, so a message that "looks different" can still be the same underlying sentinel error.
