# Swift review notes

Load with `universal.md`. Only Swift specifics are here.

## Before reviewing

Prerequisite gate (prefer the project's own scheme or package commands): `swift build`, `swift test`, `swiftlint lint --quiet` if installed. Report failures first.

## Risk signals

- `print()` in production code; `// swiftlint:disable` without a reason.
- Force unwrap `!`, force try `try!`, force cast `as!` outside tests and constants.

## Safety and security

- Force unwrap, `try!` and `as!` without a guaranteed-safe reason: use `guard let`, `do/catch`, `as?`.
- Secrets in source or in `UserDefaults`: use the Keychain.
- App Transport Security exceptions or plain HTTP without justification.
- `WKWebView` loading arbitrary user URLs; URL scheme and deep link handlers acting without validation.
- Decoding untrusted data without validation or size limits; interpolated SQL or shell strings.

## Errors

- Empty `catch {}`; `try?` discarding an error the caller needs.
- `assert` for a required invariant: removed in release builds; use `precondition` when it must hold in release, or `throw` at a public API boundary.
- `precondition` / `fatalError` in library code for recoverable conditions (both crash in release).
- Error types with no context; throwing functions that also call `fatalError` as a fallback.

## Concurrency

- Shared mutable state without an actor or synchronization; non-`Sendable` types crossing isolation boundaries.
- Actor reentrancy: assuming state is unchanged across an `await` inside an actor.
- UI updates off the main actor; blocking calls or `Thread.sleep` on `@MainActor`.
- Unstructured `Task {}` without a stored handle or cancellation where `async let` or a task group fits.
- `DispatchQueue.main.sync` from the main thread (deadlock); mixing `async/await` and dispatch queues for one operation.

## Memory and lifecycle

- Escaping closures capturing `self` strongly in long-lived contexts: `[weak self]`; `unowned` only when the lifetime is guaranteed.
- Delegates not declared `weak`.
- Observers, location managers, capture sessions or data tasks not stopped or cancelled when their owner goes away.

## Design and idioms

- `default:` on enums that can gain cases: `@unknown default` for evolving enums, exhaustive cases for your own.
- Class inheritance where protocols with extensions suffice; `Any` / `AnyObject` instead of constrained generics; `any Protocol` where `some Protocol` works.
- `class` where `struct` fits; `var` where `let` works; missing access control (defaults to `internal`).
- Implicitly unwrapped optionals outside outlets.
- Stringly typed APIs and magic values: enums or dedicated types.

## Performance

- Arrays used for frequent membership tests (use `Set`); growing arrays without `reserveCapacity` when the size is known.
- Repeated image loading without caching; synchronous network calls on the main thread.
