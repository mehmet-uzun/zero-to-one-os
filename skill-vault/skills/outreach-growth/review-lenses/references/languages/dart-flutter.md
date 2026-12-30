# Dart and Flutter review notes

Load with `universal.md`. Only Dart and Flutter specifics are here.

## Before reviewing

- Read `pubspec.yaml`, `analysis_options.yaml` and the project's instruction file. Identify the state-management approach (BLoC, Riverpod, Provider, GetX, MobX, Signals or built-in), the routing approach and the dependency-injection approach, and judge against that choice. Do not flag idiomatic use of the chosen solution.
- Use the project's checks (`flutter analyze` or `dart analyze`, `flutter test`).

## Noise control

- Report only what you are confident about; consolidate repeats ("5 widgets missing `const` constructors" is one finding).
- Skip stylistic preferences unless they break a project convention or cause a functional problem.
- Flag unchanged code only for critical security issues.

## Security

- Secrets in Dart source or `pubspec.yaml`: use build-time defines or a secrets mechanism, and remember anything shipped in the app can be extracted.
- Sensitive data in plain `SharedPreferences`: platform secure storage.
- Cleartext HTTP; certificate validation disabled; missing network security config.
- Tokens or personal data in `print` / `debugPrint`.
- Deep link and URL-scheme handlers acting without validating the URL; `WebView` loading arbitrary URLs; user input in `dart:io` paths.
- Android components exported or iOS URL schemes registered without guards.

## Architecture

- Business logic in widgets or `build()`; direct API or database calls from widgets.
- Layer boundaries broken: a pure-Dart domain layer importing Flutter, DTOs leaking past the mapping boundary, private `src/` imports across packages, circular package dependencies.
- State managers constructing their own dependencies instead of receiving them.

## State management

- **Boolean flag soup** (`isLoading`, `isError`, `hasData`): impossible combinations; use sealed classes or the solution's async-state type and handle every variant exhaustively.
- Missing loading, error or empty states for an async operation.
- Immutable-state solutions: state mutated in place instead of `copyWith`; state classes without value equality.
- Reactive-mutation solutions: mutations outside the solution's action or observable API; derived values stored instead of computed.
- `.listen()` inside `build()`; subscriptions not cancelled.
- Several state-management approaches mixed in one feature; BLoCs depending directly on other BLoCs instead of a shared repository.

## Lifecycle and resources

- Controllers (`AnimationController`, `TextEditingController`, `ScrollController`, `FocusNode`), `StreamController`s, `Timer`s and subscriptions created in `initState` but not disposed in `dispose()`.
- `BuildContext` used after an `await` without checking `context.mounted` (or `mounted` in a State); `setState` after dispose.
- `BuildContext` stored in long-lived objects or statics.
- Listeners on `ChangeNotifier` / `ValueNotifier` without `removeListener`.

## Async and errors

- Futures neither awaited nor marked `unawaited()`; `async` functions that never await.
- Heavy computation on the main isolate: `compute()` or `Isolate.run()`.
- Empty `catch`; `catch (e)` without an `on` clause where the type is known; catching `Error` subtypes (they signal bugs).
- Missing global error capture (`FlutterError.onError` and `PlatformDispatcher.instance.onError`); release builds showing the default red error screen; raw exceptions shown to users instead of localized messages.

## Widgets and performance

- `build()` over about 80 lines; `_buildX()` helper methods instead of widget classes (lose rebuild granularity).
- Missing `const` constructors and `const` instances; `StatefulWidget` without mutable local state.
- Expensive work in `build()` (sorting, filtering, regex, I/O).
- Consumers or `setState` scoped too wide: narrow them or use selectors.
- Long lists built eagerly instead of with `ListView.builder` / `GridView.builder`; list items without stable keys.
- Images without caching or size hints; `Opacity` in animations instead of `FadeTransition`; `IntrinsicHeight` in scrollable lists.
- `MediaQuery.of(context)` where a specific accessor (`MediaQuery.sizeOf`) avoids extra rebuilds.

## Dart idioms

- `dynamic` and implicit `dynamic` (enable strict casts, inference and raw types in the analyzer).
- `!` overuse: `?.`, `??`, `if (x case final v?)`.
- `late` without a guaranteed initialization; `var` where `final` works.
- Relative imports where the project uses `package:` imports; mutable collections exposed from public APIs.
- Switch expressions and patterns over `is` chains; sealed classes for domain variants.

## Platform, accessibility and localization

- Missing `SafeArea`; broken back navigation; required permissions not declared; fixed layouts that break on tablets or landscape; text overflow.
- Images without semantic labels, icons without tooltips, tap targets under 48x48, color-only indicators, ignored text scaling.
- Hardcoded user-facing strings; string concatenation for localized text; locale-unaware number and date formatting.

## Tests

- State manager changes without unit tests; changed widgets without widget tests; all state transitions (loading → success, loading → error, retry, empty) covered.
- Async tests that rely on timing instead of `pump`/`pumpAndSettle`.
