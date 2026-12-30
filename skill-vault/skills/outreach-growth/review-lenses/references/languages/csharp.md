# C# and .NET review notes

Load with `universal.md`. Only C# specifics are here. F# files use `fsharp.md`.

## Before reviewing

Examples (prefer the project's own scripts): `dotnet build`, `dotnet format --verify-no-changes`, `dotnet test`.

## Risk signals

- `#pragma warning disable` and `[SuppressMessage]` without a reason.
- `unsafe` blocks; `dynamic` outside interop; broad use of the null-forgiving `!`.
- Nullable reference types disabled in the project file.

## Security

- Interpolated SQL strings: parameterized commands or EF Core.
- `Process.Start` or file APIs with user input; user paths without `Path.GetFullPath` plus a prefix check.
- Insecure deserialization: `BinaryFormatter`, JSON settings with `TypeNameHandling.All` or other polymorphic type handling on untrusted data.
- Missing anti-forgery validation on state-changing form actions; unencoded output in Razor.
- `[AllowAnonymous]` on endpoints that should be protected; connection strings in source.

## Async

- `async void` outside event handlers: cannot be awaited, exceptions crash the process.
- `.Result`, `.Wait()`, `.GetAwaiter().GetResult()`: sync-over-async, deadlocks in some contexts.
- Public async APIs without a `CancellationToken`, or tokens not passed down.
- Library code without `ConfigureAwait(false)`.
- `Task.Run` wrapping synchronous work inside request handlers; `await` in a loop where `Task.WhenAll` fits.

## Errors

- `catch { }`, `catch (Exception) { }`, `catch { return null; }`.
- `throw e;` resets the stack trace: `throw;`.
- Exception filters (`when`) with side effects that suppress the exception.
- Exceptions for control flow in hot paths: `Try*` methods.

## Resources

- `IDisposable` / `IAsyncDisposable` without `using` / `await using`.
- `new HttpClient()` per call (socket exhaustion): `IHttpClientFactory` or a shared instance.
- `DbContext` registered as a singleton (must be scoped); unbounded caches without eviction.

## Types and idioms

- Unsafe casts `(T)obj` without a type check: `is T t` or `as`.
- Magic strings for config keys and routes: constants or `nameof`.
- `record` for immutable data carriers; `sealed` on classes not designed for inheritance; `switch` expressions where a value is returned; pattern matching over casts.
- `First()` where absence is possible (`FirstOrDefault` plus handling); `IEnumerable` enumerated several times.
- Static mutable fields as shared state; services created with `new` instead of injected.

## Performance and EF Core

- `.ToList()` / `.ToArray()` on `IQueryable` before filtering (loads everything); `Count()` where `Any()` answers the question.
- N+1 through lazy loading in loops: `Include` / `ThenInclude`; read-only queries without `AsNoTracking`.
- String concatenation in loops; LINQ allocations in very hot paths.

## Framework checks

- ASP.NET Core: model validation, authorization policies, middleware order, options binding.
- Minimal APIs: route groups, endpoint filters, typed results.
- Blazor: component lifecycle, `StateHasChanged` usage, JS interop disposal.
