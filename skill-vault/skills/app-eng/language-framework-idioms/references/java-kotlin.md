# Java and Kotlin

Assumes Java 17+ (21 where available) and Kotlin 1.9+/2.x. Conventions are tagged **[SPRING]**, **[QUARKUS]** or **[KOTLIN]**; untagged rules apply to every JVM service.

## Detect

Read the build file before applying anything framework-specific:

- `pom.xml` or `build.gradle(.kts)` contains `spring-boot`: apply **[SPRING]**.
- Contains `quarkus`: apply **[QUARKUS]**.
- Kotlin plugin or `.kt` sources: also **[KOTLIN]**. Other frameworks (Micronaut, Ktor, plain Jakarta EE): shared rules only, plus that framework's documentation.
- Java level from `maven.compiler.release` or the Gradle toolchain; test stack from dependencies (JUnit 5, AssertJ, Mockito, Testcontainers).

## Idioms (shared)

- Immutable by default: `record` for DTOs and value objects, `final` fields, no setters on domain objects.
- Sealed interfaces plus pattern-matching `switch` (Java 21) for closed hierarchies.
- `Optional` only as a return type of `find*` methods; consume it with `map` / `orElseThrow`, never `get()`; never as a field or parameter.
- Streams for short transformations (`.toList()`); a loop when the pipeline gets nested or clever.
- Constructor injection; no field injection in new code ([QUARKUS] allows package-private field injection, see below).
- Bean Validation (`@NotNull`, `@NotBlank`, `@Valid`) on inputs; no raw types; bounded generics for reusable utilities.
- Naming: classes and records `PascalCase`, members `camelCase`, constants `UPPER_SNAKE_CASE`; one public top-level type per file; members ordered constants, fields, constructors, public, protected, private.
- Logging with placeholders, never string concatenation: `log.info("fetch_market slug={}", slug)`; pass the exception as the last argument.

## Concurrency

- Prefer the framework's executors over raw threads; on Java 21, virtual threads suit blocking I/O workloads (Spring Boot: `spring.threads.virtual.enabled=true`), but do not pin them with long `synchronized` blocks around I/O.
- `CompletableFuture` chains handle exceptions explicitly (`exceptionally`, `handle`); do not call `.join()` on request threads of a reactive stack.
- Keep transactions short and never wait on asynchronous work inside one.
- **[QUARKUS]** reactive code returns `Uni` / `Multi`; never block inside a pipeline (no blocking Panache call inside a `Uni` chain; mark the endpoint `@Blocking` or use the reactive client). A shared `Uni` subscribed twice runs twice: use `memoize()`.

## Errors

- Unchecked, domain-specific exceptions (`MarketNotFoundException`); wrap technical exceptions with context; no broad `catch (Exception e)` except at a central handler.
- **[SPRING]** one `@RestControllerAdvice`; enable RFC problem details with `spring.mvc.problemdetails.enabled=true` (Spring Boot 3+).
- **[QUARKUS]** `ExceptionMapper` or `@ServerExceptionMapper` (RESTEasy Reactive) mapping domain exceptions to statuses.
- Messaging and integration routes always have an error branch: dead-letter queue, error route or explicit handling, never silent drops. With Camel: `onException(ValidationException.class).handled(true).to("direct:validation-error")`.

## Framework notes

**[SPRING]**

- `@ConfigurationProperties` records for typed configuration; `@Transactional(readOnly = true)` on query methods; HikariCP pool sizes and timeouts set for the workload.
- Health probes for orchestrators: `management.endpoint.health.probes.enabled=true` exposes `/actuator/health/liveness` and `/actuator/health/readiness`; readiness includes the dependencies the service cannot work without.
- Observability: JSON logs, Micrometer metrics, Micrometer Tracing with OpenTelemetry.
- Tests: slices (`@WebMvcTest`, `@DataJpaTest`) for focused tests, `@SpringBootTest` only for full integration; replace beans with `@MockitoBean` (Spring Boot 3.4+, older versions `@MockBean`).

**[QUARKUS]**

- JAX-RS classes are `*Resource`, not `*Controller`.
- `@ApplicationScoped` for services; `@Singleton` is not proxied, so interception and lazy initialisation break.
- Package-private `@Inject` fields are acceptable (no reflection, no proxy issues); constructor injection is equally fine.
- Panache: choose active record or repository per bounded context, not both. Do not mix `quarkus-resteasy-reactive` and classic RESTEasy.
- Configuration with `@ConfigMapping` interfaces (validated at build time) or `@ConfigProperty`.
- Health: SmallRye Health with `@Readiness` checks for the database or broker and `@Liveness` for internal state (for example the integration context started).
- Tests: plain JUnit 5 and Mockito for units; `@QuarkusTest` with `@InjectMock` only for CDI integration; Dev Services for databases and brokers instead of hand-written container setup.

**[KOTLIN]**

- `val` over `var`; `data class` with `copy()` for immutable updates; sealed classes or interfaces for results and states with exhaustive `when`.
- No `!!`; use `?.`, `?:` and early returns.
- Value classes that validate on construction:

  ```kotlin
  @JvmInline
  value class Email(val value: String) {
      init { require('@' in value) { "Invalid email" } }
  }
  ```

- Type-safe builders mark their receiver types with a `@DslMarker` annotation so inner lambdas cannot call outer builders by accident.
- Coroutines: structured concurrency only (no `GlobalScope`); `coroutineScope { async {...}; async {...} }` for parallel work; `supervisorScope` when one child's failure must not cancel the others; `withContext(Dispatchers.IO)` for blocking I/O (JVM and Android only; in multiplatform code use `Dispatchers.Default` or inject the dispatcher); `ensureActive()` in long loops; cleanup in `finally`.
- Never swallow `CancellationException`: rethrow it, and remember that `runCatching` catches it too.
- Flow: cold `flow {}` for streams; `StateFlow` via `stateIn(scope, SharingStarted.WhileSubscribed(5_000), initial)` for state; `SharedFlow` for one-off events; `catch` and `retryWhen` with capped backoff; `flowOn` changes the upstream context only; update state with immutable copies (`_state.update { it.copy(...) }`).
- Tests: `runTest` with `advanceUntilIdle()`, Turbine for flows, fakes backed by `MutableStateFlow`.

## Anti-patterns

| Anti-pattern | Fix |
|---|---|
| `@Autowired` on fields | Constructor injection |
| `optional.get()` | `orElseThrow` / `map` |
| Entities returned from controllers | DTO records |
| Silent `catch` | Log and rethrow, or handle |
| Mutable `static` state | Injected, scoped beans |
| Blocking call inside `Uni` / `Multi` or a coroutine on `Dispatchers.Default` | Reactive client, `@Blocking`, or `Dispatchers.IO` |
| Double subscription to a shared `Uni` | `memoize()` |
| `GlobalScope.launch` | A lifecycle-bound scope |
| Catching `CancellationException` (including via `runCatching`) | Rethrow it |
| [QUARKUS] `@Singleton` where proxying is needed | `@ApplicationScoped` |

## Closing chain

```bash
./mvnw -q verify            # Maven: compile, tests, and configured checks (spotless, checkstyle, spotbugs)
./gradlew build             # Gradle: includes check (tests, ktlint/detekt when configured)
```

Migration state when the project uses them: `./mvnw flyway:validate` (or the Gradle Flyway task) or Liquibase `status`. Quarkus native builds are slow; run `-Dnative` only when native compatibility is the target of the change.
