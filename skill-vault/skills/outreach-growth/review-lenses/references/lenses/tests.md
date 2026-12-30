# Lens: tests

Would the tests in this change fail if the new behavior broke? Judge behavioral coverage of the changed code, not line coverage, and stay pragmatic: tests that prevent real regressions, not completeness for its own sake.

## Steps

1. Map the new or changed behavior: functionality, branches, error paths, contracts.
2. Map the tests that come with the change (and existing tests that already cover it, including integration tests) to that behavior.
3. Find critical paths whose breakage would cause production problems and are not covered.
4. Check the quality of the tests that exist.

## Critical gaps to look for

- Error-handling paths that could fail silently.
- Boundary and edge cases: empty, one, many, maximum, invalid encodings, time zones.
- Business-logic branches added by the diff.
- Negative cases for validation: invalid input is rejected with the right error.
- Permission boundaries: an unauthorized caller gets 401 or 403, not data.
- Concurrency and async behavior where relevant. A concurrency fix needs a test that controls completion order and asserts on the surviving operation and the final shared state; a sequential happy-path test proves nothing about the race.
- A bug fix without a regression test that fails before the fix.

## Test quality problems

- **Implementation coupling:** the test asserts internal calls, private state or call shapes, and would break on a harmless refactor.
- **Circular oracle:** the expected value is computed with the same logic as the implementation. Expected values should come from the requirement, a worked example, a baseline or another independent source.
- **Wrong boundary:** a helper is tested directly while the caller-visible behavior that matters lives in another layer; test at the highest stable boundary that controls the result.
- **Only the happy path.**
- **Over-mocking:** everything mocked, so the test verifies the mocks. Mock external services; use real collaborators for critical paths.
- **Auth bypass in tests:** forced authentication that skips the auth logic the change touches.
- **Tests that silently do nothing:** missing database marker or fixture, skipped by a condition, assertions inside a callback that never runs.
- **Deleted or loosened assertion:** the change removes an assertion or weakens it (exact value to containment, a wider tolerance, a count turned into "at least"), so the test passes without the behavior.
- **Added skip, xfail or only:** the change disables a test, marks it as expected to fail or narrows the run to one test; without a stated reason and a tracked follow-up it hides the regression.
- **Special branch for test input:** production code checks for a test value, fixture name or test flag and returns the expected result, so the test passes while real input still fails.
- **Timing-based waits** (`sleep`) in async tests: flaky; wait for a condition instead.
- **Unclear tests:** names and arrangement do not say what behavior is expected (prefer descriptive, meaningful phrases over DRY cleverness in tests).

## Not a gap

- Trivial getters and setters without logic.
- Scenarios already covered by an existing integration test (cite it).
- Permutations no supported caller can produce.
- One small runnable check (an assert-based self-check or a single test file) is a valid minimum for non-trivial logic; it is not bloat.

## Criticality rating

Rate each suggested test 1-10 and name the concrete regression it would catch.

| Rating | Meaning |
|---|---|
| 9-10 | Data loss, security issue or system failure if broken |
| 7-8 | User-facing errors in important business logic |
| 5-6 | Edge cases that cause confusion or minor issues |
| 3-4 | Nice-to-have completeness |
| 1-2 | Optional |

## Output

1. **Summary:** one or two sentences on coverage quality.
2. **Critical gaps (8-10):** each with the test to add, what it verifies, the regression it catches.
3. **Important improvements (5-7).**
4. **Test quality issues:** brittle, circular or empty tests, with the fix.
5. **Well covered:** one line on what is tested well, so it is kept.
