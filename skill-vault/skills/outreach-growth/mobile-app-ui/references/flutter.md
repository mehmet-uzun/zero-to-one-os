# Flutter and Dart

## Widgets

- `StatelessWidget` unless the widget owns ephemeral state (animation, text editing, scroll controllers).
- Split a `build` method that passes about 80 lines into widget classes, not helper methods returning widgets (classes get their own element, can be `const`, and rebuild independently).
- `const` constructors and `const` subtrees everywhere possible; they stop rebuild propagation.
- Scope rebuilds: watch providers or listen to notifiers in the smallest widget that needs the value (`ValueListenableBuilder`, `ref.watch(provider.select(...))`, a dedicated `ConsumerWidget`), pass expensive static children through the builder's `child`.
- `Key`s on items in reorderable or dynamic lists.

## Lists and rendering

- `ListView.builder`, `GridView.builder`, slivers for long or dynamic data; never `ListView(children: list.map(...).toList())`.
- `RepaintBoundary` around frequently repainting regions (tickers, charts) to isolate them.
- Cache network images and decode them at display size (`cacheWidth`/`cacheHeight`).
- CPU-heavy work (large JSON parsing, image processing, crypto) in `Isolate.run`.
- Watch the performance overlay and DevTools for frames above the 16 ms budget in profile mode.

## State

- Model async and screen states with sealed classes and exhaustive `switch`, so impossible states cannot exist:

  ```dart
  sealed class UserState {}
  final class UserLoading extends UserState {}
  final class UserLoaded extends UserState { UserLoaded(this.user); final User user; }
  final class UserError extends UserState { UserError(this.message); final String message; }

  Widget buildFrom(UserState s) => switch (s) {
    UserLoading() => const CircularProgressIndicator(),
    UserLoaded(:final user) => UserCard(user: user),
    UserError(:final message) => ErrorText(message),
  };
  ```

- Riverpod (notifiers, derived providers, auto-dispose) or BLoC/Cubit when the team wants explicit events and transitions; match what the project uses.
- UI-only state (scroll position, selected tab) stays local, not in global state.
- Immutable models (`freezed` or hand-written `copyWith`); avoid `!` and gratuitous `late`; prefer `?.`, `??` and pattern matching.

## Async safety

```dart
Future<void> _submit() async {
  setState(() => _loading = true);
  try {
    await auth.login(_email, _password);
    if (!mounted) return;                 // guard before using context after await
    context.go('/home');
  } on AuthException catch (e) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.message)));
  } finally {
    if (mounted) setState(() => _loading = false);
  }
}
```

Run independent futures concurrently (`final (a, b) = await (f1(), f2()).wait;`). Dispose controllers and cancel subscriptions in `dispose()`.

## Navigation

- `go_router` with route constants, `ShellRoute`/`StatefulShellRoute` for persistent bottom navigation with per-tab stacks, `redirect` plus `refreshListenable` for reactive auth guards.
- Deep links map to routes; validate path parameters before use.
- Respect Android back, iOS swipe back and browser history on web.

## Networking

- One configured HTTP client with timeouts and interceptors; auth token from secure storage.
- On 401, refresh the token once and retry the request once (mark the retried request, for example in `extra`), otherwise log out; never loop.
- Base URLs through `--dart-define`, not hard-coded; no secret keys in the app.

## Platform integration

- Pigeon for type-safe platform channels instead of hand-written `MethodChannel` code; `EventChannel` for streams; `dart:ffi` for C libraries when performance requires it.

## Text scaling and accessibility

- Respect `MediaQuery.textScalerOf(context)`; never force `TextScaler.noScaling` app-wide.
- `Semantics` labels for icon-only buttons; tap targets at least 48 dp (`MaterialTapTargetSize.padded`).

## Errors

Global capture in `main()` (`FlutterError.onError`, `PlatformDispatcher.instance.onError`) forwarding to the crash reporter, and a production `ErrorWidget.builder`.

## Finish checks

`flutter analyze`, `flutter test` (unit, widget tests with provider overrides, BLoC tests), `dart format --set-exit-if-changed .`, and `flutter build` for each target platform. Integration tests on a real device for critical flows.
