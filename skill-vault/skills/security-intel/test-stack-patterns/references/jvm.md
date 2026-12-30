# JVM: Java, Spring Boot, Quarkus, Kotlin

## Java with JUnit 5, Mockito, AssertJ

- Unit tests: `@ExtendWith(MockitoExtension.class)`, `@Mock`, `@InjectMocks`; explicit stubbing, avoid partial mocks; `@ParameterizedTest` for variants; AssertJ `assertThat` and `assertThatThrownBy`.
- Organize with `@Nested` per method under test and `@DisplayName`; name `givenX_whenY_thenZ`; arrange, act, assert.
- Verify interactions where they are the contract, `verify(mock, never())` in error paths, `InOrder` when order matters, `argThat` for complex matching.
- Test data builders (`MarketBuilder().withName(...).build()`) instead of repeated setup.
- Coverage with JaCoCo (`prepare-agent`, `report` at `verify`, `check` with limits, for example 80% line and 70% branch); commands `mvn verify` or `./gradlew test jacocoTestReport`.

## Spring Boot: choose the narrowest slice

| Layer | Annotation | Notes |
|---|---|---|
| Unit | `@ExtendWith(MockitoExtension.class)` | no Spring context |
| Web | `@WebMvcTest(Controller.class)` with `@MockBean` service, `MockMvc`, `jsonPath` | status, body, validation |
| Persistence | `@DataJpaTest` with `@AutoConfigureTestDatabase(replace = NONE)` and a container | real database engine |
| Full | `@SpringBootTest @AutoConfigureMockMvc @ActiveProfiles("test")` | few tests, critical flows |

Containers: reusable Postgres or Redis test containers mirror production; inject their URLs through `@DynamicPropertySource`.

## Quarkus

- `@QuarkusTest` for integration, `@InjectMock` (not `@MockBean`), REST Assured for resource tests, `@TestProfile` for config variants, dev services for local databases, `mvn quarkus:test` for continuous testing.
- Integration routes (Camel): replace real endpoints with mock endpoints (`AdviceWith` replacing the `from` with `direct:` and the broker `to` with `mock:`), send a body through a `ProducerTemplate`, assert with `MockEndpoint` (count, body, headers); test error-handling and dead-letter routes separately.
- Async (`CompletableFuture`): make the executor run synchronously with a stub (`doAnswer(inv -> { ((Runnable) inv.getArgument(0)).run(); return null; }).when(executor).execute(any())`), call `.join()`, and assert exception propagation (`CompletionException` with the cause) and propagation of any context object.
- Line and branch thresholds in JaCoCo `check` (80% line, 70% branch).

## Kotlin with Kotest, MockK, coroutines, Kover

- RED with a placeholder body (`TODO("not implemented")`). Spec styles: `StringSpec` (simplest), `FunSpec` (JUnit-like), `BehaviorSpec` (given-when-then), `DescribeSpec`. Data-driven cases with `withData`. Property tests with `Arb` and `checkAll`, serialization round-trips.
- MockK: `every`/`coEvery` for stubs, `verify`/`coVerify`, argument capture with slots, spies sparingly.
- Coroutines and flows: `runTest`, `StandardTestDispatcher`, `advanceTimeBy` and `advanceUntilIdle` (virtual time, never real delays); collect flows with `take(n).toList()`; test debounce by emitting rapidly and advancing time; cancel launched jobs.
- Ktor: `testApplication { application { ... } }` and the test client.
- Kover (`./gradlew koverHtmlReport`, `koverVerify`, `koverXmlReport`): lower bound rule at 80, exclude generated and config classes. Hints: critical logic 100%, public API 90%+, general 80%+.
- Gradle commands: `./gradlew test --tests "pkg.ClassTest"`, add `detekt` and `ktlintCheck` to the verification run when the project has them.
