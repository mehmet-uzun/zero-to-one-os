# C and C++ (GoogleTest, CTest)

Layout: `tests/unit`, `tests/integration`, `tests/testdata`. Prefer dependency injection and fakes over global state.

## RED with an interface skeleton

Declare the function or class first (header with the signature, body throwing or returning a wrong default) so the test compiles and fails for the intended reason; then implement. A compile error alone is not RED unless the test newly references the missing symbol on purpose.

## Mocks versus fakes

Mock (gmock) to check interactions, fake for stateful behavior. Do not over-mock simple value objects.
```cpp
class MockNotifier : public Notifier { public: MOCK_METHOD(void, Send, (const std::string&), (override)); };
TEST(ServiceTest, SendsNotifications) { MockNotifier n; Service s(n); EXPECT_CALL(n, Send("hello")).Times(1); s.Publish("hello"); }
```
Use fixtures (`TEST_F`) for shared setup; `ASSERT_*` for preconditions (stops), `EXPECT_*` for multiple checks (continues).

## CMake and CTest

```cmake
enable_testing()
include(GoogleTest)
target_link_libraries(example_tests GTest::gtest GTest::gmock GTest::gtest_main)
gtest_discover_tests(example_tests)
```
Fetch GoogleTest with the project's own dependency mechanism and a pinned version; do not add a network download the project did not already have. Run:
```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug && cmake --build build -j
ctest --test-dir build --output-on-failure
ctest --test-dir build -R "UserStoreTest.*" --output-on-failure
./build/example_tests --gtest_filter=UserStoreTest.FindsExistingUser     # one test while debugging
```

## Coverage and sanitizers

Set coverage per target, not globally (`--coverage` for GCC with gcov and lcov; `-fprofile-instr-generate -fcoverage-mapping` for Clang with llvm-cov). Sanitizers are separate build configurations: AddressSanitizer, UndefinedBehaviorSanitizer and ThreadSanitizer (do not combine address and thread). Run them in CI.
Coverage hints by code type: critical logic 100%, public API 90%+, general 80%+, exclude generated code. Run the single failing test first, add scoped logging, re-run with sanitizers, then the full suite.

## Flaky guardrails

No `sleep` for synchronization (condition variables, latches, bounded waits); unique temp directories per test, always cleaned; no real clock, network or filesystem in unit tests (inject a clock); deterministic seeds for random inputs; reset global state in fixtures.

## Optional

libFuzzer harness (`LLVMFuzzerTestOneInput`) for pure parsers and RapidCheck for properties, only if the project already supports them. Alternatives to GoogleTest (Catch2, doctest) when the project uses them.
