# Java review notes

Load with `universal.md`. Only Java specifics are here.

## Before reviewing

- Detect the framework from `pom.xml` / `build.gradle(.kts)`: Spring Boot, Quarkus, or plain Java. Apply only the matching sections; if both appear, flag it.
- Examples: `./mvnw verify -q` or `./gradlew check`; static analysis the project already runs (Checkstyle, SpotBugs, dependency check).

## Risk signals

- `System.out.println`, `e.printStackTrace()`; `@SuppressWarnings` without a reason; raw types in new code.

## Security

- String concatenation in JPQL, HQL, native SQL, `@Query`, `JdbcTemplate`: use bind parameters.
- `Runtime.exec` / `ProcessBuilder` with user input; `ScriptEngine.eval` on user input.
- `new File(userInput)`, `Paths.get(userInput)` without `getCanonicalPath()` / normalization plus a prefix check.
- `ObjectInputStream.readObject()` on untrusted data.
- Request bodies without Bean Validation (`@Valid`).
- State-changing endpoints without an explicit HTTP method; CSRF disabled without a stated reason (stateless token APIs may omit it).
- Passwords or tokens in log statements near auth code.

## Errors

- Empty `catch`, `catch (Exception e) {}`; checked exceptions swallowed.
- `InterruptedException` caught without `Thread.currentThread().interrupt()`.
- `throw new RuntimeException(e)` without a message.
- `Optional.get()` without a presence check: `orElseThrow()`.
- No central exception mapping (Spring `@RestControllerAdvice`, Quarkus `ExceptionMapper`), wrong status codes (200 with null body instead of 404, missing 201).
- Catching `NullPointerException` instead of fixing the cause.

## Concurrency

- `ExecutorService.submit()` result ignored (exceptions vanish); `CompletableFuture` chains with no `exceptionally`/`handle`.
- `@Async` or `CompletableFuture` on the default executor (unbounded threads); use a managed executor.
- `synchronized` on a non-final field; `HashMap` shared across threads.
- Mutable non-final fields in singleton beans (`@Service`, `@Component`, `@ApplicationScoped`).
- Long-running `@Scheduled` methods blocking the scheduler.
- `Thread.sleep` as synchronization.

## Resources

- `InputStream`, `Connection`, `ResultSet`, `PreparedStatement` outside try-with-resources.
- `ObjectMapper` / `Gson` / HTTP clients created per request.

## Persistence

- N+1: `FetchType.EAGER` on collections or lazy loads in loops; use `JOIN FETCH` or entity graphs.
- List endpoints returning `List<T>` without paging.
- Mutating `@Query` without `@Modifying` and a transaction.
- `CascadeType.ALL` with `orphanRemoval = true`: confirm the intent.
- Entities returned directly from controllers: use DTOs or records.
- `@Transactional` on controllers or repositories instead of the service layer; Spring read-only service methods without `readOnly = true`; Quarkus Panache writes outside a transaction.
- Document stores: schema changes without a versioned migration, unbounded `listAll()`, queries on unindexed fields, data without TTL that should expire.

## Workflow and state machines

- Idempotency key checked after the state change instead of before.
- Illegal transitions not guarded (`CANCELLED → PROCESSING`).
- Compensation logic that can partially succeed.
- Exponential backoff without jitter; failed async events with no dead-letter path.

## Framework structure

- Spring: field `@Autowired` instead of constructor injection; business logic in controllers.
- Quarkus: `@Singleton` where `@ApplicationScoped` (proxied) is needed; blocking JDBC or file I/O on a reactive or `@NonBlocking` path; `Uni`/`Multi` pipelines subscribed twice or sharing mutable state.

## Idioms and performance

- `==` on `String` or boxed values; raw generics; unchecked-cast suppressions without explanation.
- `instanceof` followed by a cast: pattern matching (16+); records for data carriers; `switch` expressions where a value is returned.
- String concatenation in loops; `.collect(Collectors.toList())` where `.toList()` suffices.
- Tests: `@SpringBootTest` / `@QuarkusTest` for plain unit tests; `Thread.sleep` in tests (use an await-until helper); vague test names.
