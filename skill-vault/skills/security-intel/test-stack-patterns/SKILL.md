---
name: test-stack-patterns
description: "Language and framework test idioms, runner and command detection, mocks, fixtures, data factories, table-driven, property-based, component and API integration tests. Test koşucusu, mock, fixture, veri fabrikası, dile özgü test deyimi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Test stack patterns

Single entry point for language and framework test idioms. This file is a short router: detect the stack, pick the test type, apply shared data rules, then open the one reference for the stack. The red-green loop itself lives in `test-driven-development`; which cases to write lives in `test-case-design`.

## When to use

- Writing unit, component or API integration tests in a specific language or framework.
- Finding the right test command, locating a test file for a source file, or choosing a runner.
- Setting up mocks, fixtures, data factories, table-driven or property-based tests.

## When not to use

- The red-green discipline, bug-fix regression proof: `test-driven-development`.
- Deriving cases and acceptance criteria: `test-case-design`.
- Flaky or failing CI runs: `test-reliability`, `test-failure-triage`.
- Load and performance tests: `performance-load-testing`.

## Steps

1. **Detect the runner.** Check the project's own test script first, then config and dependency signatures. First match wins; mention a second framework (for example unit runner plus browser E2E) and default to the unit runner. In monorepos use the nearest config file.

   | Signal | Framework | Command |
   |---|---|---|
   | `package.json` scripts.test | project script | `npm test` (or pnpm, yarn, `bun run test`) |
   | `vitest.config.*` or vitest in devDependencies | Vitest | `vitest run` |
   | `jest.config.*` or jest in devDependencies | Jest | `jest` |
   | `playwright.config.*` | Playwright | `playwright test` |
   | `cypress.config.*` | Cypress | `cypress run` |
   | `pytest.ini`, `conftest.py`, `[tool.pytest]` | pytest | `python -m pytest` |
   | `go.mod` | go test | `go test ./...` |
   | `Cargo.toml` | cargo | `cargo test` |
   | `CMakeLists.txt` with GoogleTest | CTest | `ctest --test-dir build --output-on-failure` |
   | `pom.xml`, `build.gradle(.kts)` | JUnit 5, Kotest | `mvn test`, `./gradlew test` |
   | `mix.exs` | ExUnit | `mix test` |
   | `Gemfile` with rspec | RSpec | `bundle exec rspec` |

   Package manager and test runner are different: `bun run test` runs the package script (which may call Jest or Vitest); `bun test` is Bun's native runner. Confirm which the project expects before the RED run.
   **Do not download a runner.** Prefer local installs (`npx --no-install`, the project's virtualenv). If nothing is installed, tell the user what is missing and ask; do not fetch it over the network on your own.
   Report the detected framework and command before running.
2. **Find the test file for a source file** (try in order): `__tests__/<name>.test.<ext>`; `<name>.test.<ext>` beside the source; `<name>.spec.<ext>`; `test/<name>_test.<ext>`; `tests/test_<name>.<ext>`; `<name>_test.go` in the same directory. Follow the naming convention already used in the repo. None found: create the file at the conventional location, matching existing tests.
3. **Choose the test type.**
   ```
   Pure transformation (parse, format, validate, compute)? -> extract to a pure function, unit test it exhaustively
   Needs a real browser or real backend (layout, clipboard, downloads, cross-page auth/payment flows)? -> E2E, few and critical
   Calls an API or has complex state? -> integration test: render the page or call the handler, mock at the network boundary
   Only visual appearance? -> visual/story tests, not DOM snapshots
   Otherwise -> unit or component test
   ```
   Push logic out of UI components into pure functions (args in, value out) and test those with every permutation: happy path, malformed, empty, edge values. Write component tests only for real interaction logic. A hook that exists only to support one component is tested through that component; direct hook tests are for shared hooks with standalone logic. Do not test third-party library internals, CSS details, trivial prop-passing or types.
4. **Apply shared test-data rules.**
   - Deterministic: seed any random generator and print the seed on failure; never hardcode ids that differ between environments.
   - Factories accept overrides, so each test sets only the fields it cares about.
   - Parent and child records keep referential integrity (child ids point at the created parent).
   - Include deliberately invalid records for validation tests.
   - Each test builds its own data; tests never depend on order or shared mutable state.
   - Mock responses mirror the full real structure; typed fixtures catch contract drift at compile time.
5. **Apply the test policy.**
   - Fake only what you do not own (payment, email, LLM, third-party APIs), and fake it at the network boundary. Do not patch your own modules; call the public entry point.
   - In the unit suite, block outbound traffic by default: an autouse guard that refuses any non-loopback socket and fails the test on a request no fake answered (see the Python reference for the pattern; other stacks use the equivalent hook).
   - Vendor or dialect variants (several payment providers, wire formats, backends): one table-driven contract test over all of them, the real client talking to a network fake. A new variant is a new table row, not a new test file.
   - Every contract has one owning test. A higher-level test that owns a user-facing promise is not repeated as a unit test.
   - Do not write tests that restate declarations: field lists, constants, export lists, prompt or message prose, source text. Keep an isolated test only when it catches a concrete failure nothing else covers.
   - A known product defect gets an expected-failure control that asserts the correct behavior in strict mode (pytest `xfail(strict=True, reason=...)`, `test.fails` in Vitest and Jest). It turns red when the defect is fixed, which is the signal to remove the marker.
   - A full run leaves a record: the command, inputs or fixtures, environment requirements and observed result (a log file via `tee` is enough). Run once, log, grep the log; do not rerun a suite just to filter its output.
6. **Open the stack reference** and apply it.

## Stack references

| Stack | File |
|---|---|
| Browser and component UI (React Testing Library, Vitest, Jest, MSW, accessibility, snapshots, Playwright boundary) | [references/browser-component-ui.md](references/browser-component-ui.md) |
| HTTP API and integration (route discovery, real code path, contract tests, containerized database) | [references/http-api-integration.md](references/http-api-integration.md) |
| JavaScript and TypeScript (Jest, Vitest, mocks, DI, factories) | [references/javascript-typescript.md](references/javascript-typescript.md) |
| Python (pytest, fixtures, mock, freezegun, Django) | [references/python.md](references/python.md) |
| Go | [references/go.md](references/go.md) |
| Rust | [references/rust.md](references/rust.md) |
| C and C++ (GoogleTest, CTest, sanitizers) | [references/c-cpp.md](references/c-cpp.md) |
| JVM (JUnit 5, Mockito, Spring Boot, Quarkus, Kotlin with Kotest and MockK) | [references/jvm.md](references/jvm.md) |

Stacks without a reference file (for example .NET, PHP, Swift, shell scripts, mobile UI): keep steps 1 to 4, then read the framework's own documentation (context7 or the project docs) and keep the same principles: test behavior through the public interface, mock only at system boundaries, deterministic data, one behavior per test.

## Verification

- The detected runner and the exact command were stated and actually run (not assumed).
- The new test failed for the right reason before the code, and the whole suite is green afterwards.
- Mocks sit at system boundaries; no assertion targets the mock itself; unhandled network requests fail loudly.
- Test data is deterministic and built per test.

## Pitfalls

- Assuming `npm test` without reading `package.json`.
- Running a runner through a package executor that downloads it.
- Snapshotting whole page trees, or snapshots with timestamps and random ids.
- Mocking your own modules instead of the network or system boundary.
- A plain `xfail` that stays green after the defect is fixed, so nobody notices the marker is stale.
- Unit tests that mirror the implementation (constants, field lists, prompt text) and break on every harmless edit.
- Coverage thresholds as the goal; coverage is a signal, the mutation check in `test-driven-development` matters more.
- Sleeping instead of awaiting a condition (`findBy`, `waitFor`, channels, latches, fake timers).
