# Swift language rules for app code

Language-level rules for the Swift beneath iOS screens: modelling, data-race safety in the Swift 6 model, ownership, errors and Swift Testing. SwiftUI view code, modern SwiftUI API choice and SwiftUI code review belong to the separately installed `swiftui-pro` skill when it is available (it already covers Foundation idioms, the GCD ban, `Task.sleep(for:)` and flagging unprotected shared state, so those are not repeated here); app-level platform guidance is [platform-ios.md](platform-ios.md).

**Check the toolchain first** (`swift --version`, the project's Swift language mode and build settings). The concurrency rules below assume the Swift 6.2 model; on 6.1 or earlier the `async` and `@concurrent` behaviour in section 2 does not apply. Use a feature only when the project's toolchain has it.

The through-line: start with the simplest, most static, most single-threaded thing that works, and buy dynamism (concurrency, reference semantics, existentials, unsafe pointers) only where you can state the reason.

| Need | Reach for | Move down only when |
|---|---|---|
| data | `struct`, `enum` | you need identity, sharing or inheritance |
| polymorphism | `some P` | you must store mixed types: `any P` |
| execution | main actor, synchronous | profiling shows a hang: `async`, then `@concurrent`, then an `actor` |
| memory | `Array`, `String` | profiling shows the cost: `InlineArray`, `Span` |
| safety | safe APIs | C interop or a measured hot path: `Unsafe*` |

## 1. Model with values

- `struct` and `enum` by default; `class` only for identity, shared mutable state, inheritance or resource lifetime. `let` by default, `var` only when you mutate.
- A struct holding a mutable class instance is neither a value nor a reference: copies share it. Keep the referenced type immutable, forward through computed properties, or use copy-on-write (`isKnownUniquelyReferenced(&storage)` before mutating).
- Replace a pile of optional flags (`isSharing`, `selectedRows`, `shareTarget`) with one `enum State` so invalid combinations cannot be represented and state changes are atomic.
- **Noncopyable types** (`~Copyable`) express unique ownership: a file handle, a transfer, an open resource. Suppressing the copy turns "must not happen twice" from an assertion into a compile error and makes `deinit` on a struct meaningful. Mark the finishing method `consuming` so the compiler proves it is the last use. Parameter ownership is explicit: `borrowing` (read-only, the default), `consuming` (takes it), `inout` and `mutating` (temporary write access).

## 2. Concurrency: stay single-threaded until profiling says otherwise

The model changed in Swift 6.2, and generated code gets it wrong most often.

**Progression, without skipping steps:**

1. Single-threaded on the main actor. Enough for most apps.
2. `async`/`await` to hide latency (network, disk); system APIs offload for you.
3. `@concurrent` to move your own expensive work off the main thread, only after the profiler shows a hang.
4. An `actor` to move state off the main actor, only when main-actor state forces constant hopping.

**Build settings first:** enable Approachable Concurrency in every project; set Default Actor Isolation to `MainActor` for app and UI modules (in a package: `swiftSettings: [.defaultIsolation(MainActor.self)]`); never main-actor-by-default for a general-purpose library, which ships `nonisolated` APIs and lets callers decide.

**The rule that changed:** marking a function `async` does not move it off the current actor; it runs where it was called from.

- `@concurrent` always switches to the concurrent pool: use it on your CPU-heavy work.
- `nonisolated` runs wherever it is called from: the right default for library APIs. `nonisolated` on a type applies to all its members.
- Neither: it stays on the caller's actor.

```swift
nonisolated struct PhotoProcessor {
  @concurrent
  func process(_ data: Data) async -> ProcessedPhoto {
    async let sticker = extractSticker(data)   // two independent jobs in parallel
    async let colors = extractColors(data)
    return await ProcessedPhoto(sticker: sticker, colors: colors)
  }
}
```

- Profile before offloading; make the code faster without concurrency first. Do not spawn a task for trivial work. One task per end-to-end operation: ordered work in one task, independent work in separate tasks.
- `await` is a suspension point that breaks atomicity: state can change and you may resume elsewhere. Re-check assumptions after every `await`; never hold a lock or rely on thread-local storage across one.
- **Actor reentrancy:** actors guarantee mutual exclusion, not transactions. Mutate actor state in synchronous methods (they run to completion), keep async actor methods thin and consistent at every `await`. The classic bug is check cache, `await` download, write cache: two tasks both miss and the second clobbers the first; re-check after the `await` or deduplicate the in-flight work. Actors are not FIFO (highest priority first); for ordering use one task or an `AsyncStream`.

## 3. Sendable and sharing

- Value types are `Sendable` when their storage is (inferred for non-public types); public types must declare it, because it is a promise to clients. Actors and `@MainActor` classes are implicitly `Sendable`.
- Most model classes should be neither `@MainActor` nor `Sendable`: keeping them non-`Sendable` stops half the model being mutated on the main thread while the other half changes in the background. If they must leave the main actor, make them `nonisolated`.
- A non-`Sendable` value can still be sent across domains if the sender stops using it: finish every mutation before the hand-off.
- Mark a closure `@Sendable` only if it really crosses domains. `@unchecked Sendable` and `nonisolated(unsafe)` are promises the compiler cannot check: only for types with real internal synchronization, never as a warning silencer.

**When a data-race error appears, work down this list:** (1) do not share it: give each concurrent job its own local instance (most real fixes); (2) make it a `Sendable` value type; (3) isolate it to an actor, the main actor or your own; (4) only then `Mutex` or `Atomic` from the Synchronization module (stored in `let` properties), or `@unchecked Sendable`.

- Globals and statics are the most common source: prefer `let`, then `@MainActor`, then a `Mutex`, and `nonisolated(unsafe)` last.
- Bridging callback APIs: annotate delegate protocols you own with `@MainActor`; for ones you do not, mark the method `nonisolated` and use `MainActor.assumeIsolated { }`, which traps loudly instead of racing silently (`@preconcurrency` on the conformance is the shorthand). `@preconcurrency import` temporarily silences warnings from an unmigrated module.

## 4. Structured concurrency

- `async let` for a fixed number of children; `withTaskGroup` for a dynamic number (iterate results as they land); `withDiscardingTaskGroup` when children return nothing (frees each child immediately, cancels siblings on the first error). Bound the fan-out: start N children and add one as each finishes.
- `Task { }` only when the lifetime does not fit a scope (a delegate callback, a button tap, a view appearing); it inherits isolation and priority, and cancellation is yours to manage. `Task.detached` almost never: it inherits nothing.
- Cancellation is cooperative: check `Task.isCancelled` or `try Task.checkCancellation()` before expensive work. `withTaskCancellationHandler` runs its handler immediately and concurrently with the body, so the state it touches needs real synchronization.
- `@TaskLocal` values carry context (a request ID, a trace span) down the task tree; make them optional so unbound reads have a default.
- Continuations (`withCheckedContinuation`, `withCheckedThrowingContinuation`) resume exactly once on every path: never resuming hangs the caller, resuming twice is fatal. For delegate APIs that fire later, store the continuation and clear it when you resume.
- Adapt handler- or delegate-based APIs with `AsyncStream` and `AsyncThrowingStream`: build the source inside the closure, `yield` from the handler, clean up in `onTermination`.

**At the SwiftUI seam:** views and their `@State` are main-actor isolated, so explicit `@MainActor` on views is rarely needed. APIs whose closures are `@Sendable` (visual effects, `Shape.path(in:)`, `Layout`, geometry change callbacks) may run off the main thread: copy the one value you need into the capture list instead of capturing `self`. Action callbacks are synchronous on purpose: start the animation state change there, and open a `Task` only for the long-running work that follows.

## 5. Errors and optionals

- Recoverable failure: `throw`. Programmer mistake: `precondition` or `fatalError` with a message, before the bug becomes a security issue.
- Enums with associated values make the best error types (`case duplicateFriend(String)`): the context is the point.
- `guard` for error conditions (it forces the exit path); `if let` for ordinary unwraps.
- Typed throws (`throws(MyError)`) for internal functions, error-forwarding generic code and constrained environments; untyped `throws` for public API, so the error type can change later.

## 6. Protocols, generics and lifetime

- Write concrete types first; extract a protocol when repeated code appears across types. A protocol with no per-type customisation should be a constrained extension. A protocol requirement is a customisation point (dynamically dispatched); a method only in an extension is statically dispatched and is shadowed, not overridden.
- `some P` by default, `any P` only for heterogeneous storage. You cannot call a method taking an associated type on `any P`; pass the existential into a function taking `some P` to open it.
- `weak` and `unowned` only break reference cycles; better, restructure so there is no cycle. An object's guaranteed lifetime ends at its last use, not at the closing brace: code that depends on when `deinit` runs is a latent bug, so keep `deinit` side effects local.
- Performance: do the algorithmic work first (`removeAll(where:)` instead of `remove(at:)` in a loop), then profile a test in Instruments; `final` on classes not meant for subclassing; homogeneous `[Model]` over `[any Model]`; batch main-actor hops instead of hopping per item.
- Logging: `Logger` from `os`, not `print`; non-numeric interpolations are redacted by default, opt in with `privacy: .public` only for data that is genuinely not personal.

## 7. Swift Testing by default

New tests use Swift Testing. XCTest remains for UI automation, performance metrics and tests that must be written in Objective-C.

- `@Test` on any function (global, static or instance; `async`, `throws` and actor-isolated all work). `#expect(...)` takes ordinary expressions and shows subexpression values on failure; `try #require(...)` stops the test and unwraps optionals safely.
- Suites are `struct`s: a fresh instance per test, setup in `init`; a `class` or `actor` only when `deinit` teardown is needed.
- Parameterise instead of looping: `@Test(arguments: [...])` runs each case independently and names the failing argument; two collections give the cross product, `zip()` gives matched pairs.
- Traits carry intent: `.enabled(if:)`, `.disabled("reason")` (never comment a test out), `.bug(url)`, `.tags(...)`, `.timeLimit`, `.serialized` only when a test truly cannot run in parallel. `withKnownIssue { }` for a failure outside your control: it keeps running and tells you when it is fixed.
- `confirmation` for callbacks that fire N times. Tests run in parallel and in random order by default: refactor hidden inter-test dependencies instead of serialising.
- Both frameworks coexist in one target: migrate incrementally and write new tests in Swift Testing.

## 8. Migrating a codebase to Swift 6

1. Build with the new compiler in the Swift 5 language mode.
2. Per target, enable complete concurrency checking, starting with the app and UI layer (much of it is already main-actor annotated by the SDK).
3. Fix warnings cheapest first: hundreds of warnings usually come from a few root causes (`var` globals that should be `let`, free functions that belong on the main actor, one public struct missing `: Sendable`).
4. Switch the target to the Swift 6 language mode to lock the work in, then move to the next target.
5. Refactor afterwards, separately: never combine a large refactor with enabling data-race safety.

Enable Approachable Concurrency and, for app modules, main-actor-by-default before starting; both cut the error count sharply.

## Quick reference

| Need | Reach for | Not |
|---|---|---|
| move work off the main thread | `@concurrent func ... async` | `Task.detached` |
| a library API's isolation | `nonisolated` | `@MainActor`, `@concurrent` |
| fixed number of parallel jobs | `async let` | several unstructured `Task`s |
| dynamic number of parallel jobs | a bounded `withTaskGroup` | one task per element, unbounded |
| fixing a data race | stop sharing the object | `@unchecked Sendable` |
| a blocking primitive across `await` | restructure | semaphores, conditions |
| unique ownership of a resource | a `~Copyable` type with a `consuming` finish | a class plus a "used" flag |
| a new test | `@Test` and `#expect` | `XCTestCase` and `XCTAssertEqual` |
| the same test over many inputs | `@Test(arguments:)` | a loop, or copy-paste |
| a temporarily broken test | `withKnownIssue` | commenting it out |
