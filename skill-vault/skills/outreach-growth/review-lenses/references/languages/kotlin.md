# Kotlin review notes

Load with `universal.md`. Only Kotlin, Android and Kotlin Multiplatform specifics are here.

## Before reviewing

- Check the module layout (`settings.gradle.kts`, `build.gradle.kts`): Android only, KMP or Compose Multiplatform. Apply only the matching sections.
- Use the project's Gradle checks (`./gradlew check`, lint, detekt or ktlint if configured).

## Risk signals

- `println`; `@Suppress` without a reason; `!!` used broadly.

## Security

- Room or SQLite queries built by string concatenation.
- Exported activities, services or receivers without guards; deep links and intent filters acting on unvalidated data.
- `WebView.loadUrl` with user URLs; JavaScript bridges; cleartext traffic or permissive trust settings.
- Credentials in plain `SharedPreferences`: use encrypted storage or the keystore. Homemade crypto.
- Tokens, credentials or personal data in logs.

## Coroutines and flows

- `GlobalScope.launch` / `async`: use a structured scope (`viewModelScope`, `coroutineScope`).
- `catch (e: Exception)` that swallows `CancellationException`: rethrow it (catch it first and `throw e`).
- `runCatching { }.getOrNull()` used broadly: swallows every exception, including cancellation.
- `runBlocking` outside tests and `main`.
- Network or database calls on `Dispatchers.Main`; `Dispatchers.IO` for CPU work (use `Default`); blocking APIs in `suspend` functions without `withContext(Dispatchers.IO)`.
- Long loops that ignore cancellation (check `isActive` or call `yield()`).
- Missing `supervisorScope` or exception handler where one child's failure should not cancel its siblings.
- `StateFlow` holding a mutable collection mutated in place (no emission): update with a copy.
- Flow collection started in `init {}`; `SharingStarted.Eagerly` where `WhileSubscribed` fits.

## Architecture

- Domain module importing Android, Room, Ktor or another framework.
- Entities or DTOs exposed to the UI layer instead of domain models.
- Complex business logic in ViewModels instead of use cases.
- Circular module dependencies.

## Compose

- Unstable (mutable) parameters causing needless recomposition; objects or lambdas allocated inline in parameters.
- Side effects (network, DB) outside `LaunchedEffect` or the ViewModel.
- `remember` with missing keys; `LazyColumn` items without stable keys.
- `NavController` passed deep into composables instead of callbacks.
- Flows collected without lifecycle awareness (`collectAsStateWithLifecycle`, `repeatOnLifecycle`).

## Resources and Android lifecycle

- `Closeable` not wrapped in `.use { }`.
- HTTP clients created per request.
- Receivers registered without unregistering; `Activity` or `Fragment` references held in singletons or ViewModels.
- Serialized classes missing keep rules for code shrinking.

## Idioms

- `!!`: prefer `?.`, `?:`, `requireNotNull(x) { "reason" }`.
- `var` where `val` works; public APIs returning `MutableList`.
- Exhaustive `when` over sealed types (no `else` hiding new subclasses).
- Java-style static utility classes and getters/setters instead of top-level functions and properties.
- `lateinit var` that can be read before initialization.
- Hardcoded user-facing strings instead of resources; versions hardcoded instead of the version catalog.
