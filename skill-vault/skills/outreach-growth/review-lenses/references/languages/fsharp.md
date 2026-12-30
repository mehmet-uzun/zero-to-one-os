# F# review notes

Load with `universal.md`. Only F# specifics are here; .NET runtime concerns shared with C# (async blocking, disposal, EF Core) are summarized again briefly.

## Before reviewing

Examples (prefer the project's own scripts): `dotnet build`, `fantomas --check .`, `dotnet test`.

## Security

- Interpolated SQL; `Process.Start` with user input; user paths without `Path.GetFullPath` plus a prefix check.
- `BinaryFormatter` or unsafe polymorphic JSON settings on untrusted data.
- Missing anti-forgery tokens; unencoded output in views.

## Errors and resources

- `with _ -> ()` or `with _ -> None` swallowing every exception.
- `failwith` in library code for expected failures: return `Result` or `Option`.
- `IDisposable` without `use` / `use!`.
- Blocking on async: `.Result`, `.Wait()`, `Async.RunSynchronously` inside async code; use `let!` / `do!`.

## Types and domain modeling

- Primitive obsession: raw `string` / `int` for domain concepts; use single-case unions with smart constructors that validate at the boundary.
- Wildcard `_` in matches over domain unions: new cases are silently absorbed. Match exhaustively.
- Incomplete pattern matches (compiler warning ignored).
- `null` instead of `Option`; `obj` and downcasts (`:?>`) without a type test pattern (`:? T as t`).
- Missing `[<RequireQualifiedAccess>]` on unions or modules whose names collide.

## Functional idioms

- `mutable` or `ref` cells in domain logic where an immutable fold works.
- Imperative loops where `List.map` / `Seq.filter` / `Array.fold` are clearer; overlong pipelines without named intermediate values.
- Class-heavy design where modules, functions and records suffice.
- Nested computation expressions (`task { task { } }`) that should be flattened with `let!`.
- Functions over about 40 lines or nesting over 3 levels: consider `Result.bind` or a computation expression.

## Performance

- Lazy `seq` re-evaluated in hot paths: materialize with `Seq.toList` / `Seq.toArray`.
- Boxing value types through `obj`; string concatenation in loops; N+1 lazy loading with EF Core.

## Framework checks

- Giraffe or Saturn: model validation, auth policies, middleware order.
- Fable / Elmish: every message handled, view functions pure.
