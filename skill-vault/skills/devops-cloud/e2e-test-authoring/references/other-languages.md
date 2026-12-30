# Playwright in other languages: Java

The core rules of the skill (locator ladder, web-first assertions, isolation, API seeding) apply unchanged. This page covers what differs on the JVM: there is no Playwright Test runner, so the test framework (JUnit 5 here) and your base class own the browser lifecycle, parallelism and artifacts. Java 17+.

## Parallel-safe lifecycle

Each test builds its own `Playwright → Browser → BrowserContext → Page` chain in thread-local fields and closes it afterwards; never share a `Page` across threads. Start a trace per test and save it under the test's name.

```java
public abstract class BaseTest {
    private static final ThreadLocal<Playwright> PLAYWRIGHT = new ThreadLocal<>();
    private static final ThreadLocal<Browser> BROWSER = new ThreadLocal<>();
    private static final ThreadLocal<BrowserContext> CONTEXT = new ThreadLocal<>();
    private static final ThreadLocal<Page> PAGE = new ThreadLocal<>();

    protected Page page() { return PAGE.get(); }

    @BeforeEach
    void setUp() {
        Playwright playwright = Playwright.create();
        PLAYWRIGHT.set(playwright);
        Browser browser = browserType(playwright).launch(
            new BrowserType.LaunchOptions().setHeadless(Config.headless()));
        BROWSER.set(browser);

        BrowserContext context = browser.newContext(new Browser.NewContextOptions()
            .setBaseURL(Config.baseUrl())              // never hard-code hosts in tests
            .setViewportSize(1280, 720)
            .setLocale("en-US"));
        context.tracing().start(new Tracing.StartOptions().setScreenshots(true).setSnapshots(true));
        CONTEXT.set(context);
        PAGE.set(context.newPage());
    }

    @AfterEach
    void tearDown(TestInfo testInfo) {
        String name = testInfo.getDisplayName().replaceAll("[^a-zA-Z0-9]", "_");
        CONTEXT.get().tracing().stop(new Tracing.StopOptions()
            .setPath(Paths.get("target/traces/" + name + ".zip")));
        CONTEXT.get().close();
        BROWSER.get().close();
        PLAYWRIGHT.get().close();
    }

    private static BrowserType browserType(Playwright pw) {
        return switch (System.getProperty("browser", "chromium").toLowerCase()) {
            case "firefox" -> pw.firefox();
            case "webkit" -> pw.webkit();
            default -> pw.chromium();
        };
    }
}
```

Stop tracing in `@AfterEach`, not `@AfterAll`, or traces come out empty. Inspect them with `npx playwright trace open target/traces/<name>.zip` (see `browser-cli-driver`).

```properties
# src/test/resources/junit-platform.properties
junit.jupiter.execution.parallel.enabled=true
junit.jupiter.execution.parallel.mode.default=concurrent
junit.jupiter.execution.parallel.config.strategy=fixed
junit.jupiter.execution.parallel.config.fixed.parallelism=4
```

Choose the browser per run (`mvn test -Dbrowser=firefox`) or per CI matrix entry; do not switch it inside a test, because the browser already started in `@BeforeEach`.

## Fluent page objects

Declare all locators as fields; navigation methods return the next page object, so tests read as a journey.

```java
public class LoginPage {
    private final Page page;
    private final Locator email;
    private final Locator password;
    private final Locator submit;
    private final Locator error;

    public LoginPage(Page page) {
        this.page = page;
        email = page.getByLabel("Email address");
        password = page.getByLabel("Password");
        submit = page.getByRole(AriaRole.BUTTON, new Page.GetByRoleOptions().setName("Sign in"));
        error = page.getByRole(AriaRole.ALERT);
    }

    public LoginPage open() { page.navigate("/login"); return this; }

    public DashboardPage loginAs(String user, String pass) {
        email.fill(user);
        password.fill(pass);
        submit.click();
        return new DashboardPage(page);
    }

    public LoginPage loginExpectingError(String user, String pass) {
        email.fill(user);
        password.fill(pass);
        submit.click();
        return this;
    }

    public Locator error() { return error; }
}
```

```java
import static com.microsoft.playwright.assertions.PlaywrightAssertions.assertThat;

class LoginTest extends BaseTest {
    @Test
    void validCredentialsOpenTheDashboard() {
        DashboardPage dashboard = new LoginPage(page()).open()
            .loginAs(System.getenv("E2E_USER_EMAIL"), System.getenv("E2E_USER_PASSWORD"));
        assertThat(page()).hasURL(Pattern.compile(".*/dashboard"));
        assertThat(dashboard.welcomeBanner()).containsText("Welcome");
    }

    @ParameterizedTest
    @MethodSource("invalidCredentials")
    void invalidCredentialsShowAnError(String user, String pass, String expected) {
        LoginPage login = new LoginPage(page()).open().loginExpectingError(user, pass);
        assertThat(login.error()).containsText(expected);     // retries until timeout
    }

    static Stream<Arguments> invalidCredentials() {
        return Stream.of(
            Arguments.of("", "pass", "Email is required"),
            Arguments.of("qa@example.com", "", "Password is required"),
            Arguments.of("not-an-email", "pass", "Invalid email format"));
    }
}
```

Use `PlaywrightAssertions.assertThat` on locators and pages (they retry); never assert on `textContent()` results or replace waits with `Thread.sleep()`.

## API and UI hybrid

Seed through the context's request client, then verify in the UI:

```java
@Test
void newOrderAppearsInTheList() {
    APIResponse response = page().context().request().post("/api/orders",
        RequestOptions.create()
            .setHeader("Authorization", "Bearer " + System.getenv("E2E_API_TOKEN"))
            .setData(Map.of("productId", "SKU-001", "quantity", 2)));
    assertThat(response).isOK();
    String orderId = JsonParser.parseString(response.text()).getAsJsonObject().get("id").getAsString();

    page().navigate("/orders");
    assertThat(page().getByRole(AriaRole.ROW, new Page.GetByRoleOptions().setName(orderId))).isVisible();
}
```

Register the matching delete in `@AfterEach` (last created, first deleted) so the order does not leak into other tests.

## Mocking an external service

```java
page().route("**/api/recommendations", route -> route.fulfill(new Route.FulfillOptions()
    .setStatus(503)
    .setContentType("application/json")
    .setBody("{\"error\":\"Service Unavailable\"}")));
```

## CI

```yaml
- name: Install Playwright browsers
  run: mvn exec:java -e -Dexec.mainClass=com.microsoft.playwright.CLI -Dexec.args="install --with-deps"
- name: Run tests
  run: mvn test -Dbrowser=${{ matrix.browser }} -Dheadless=true
- name: Upload traces on failure
  if: failure()
  uses: actions/upload-artifact@v4
  with:
    name: playwright-traces-${{ matrix.browser }}
    path: target/traces/
```
