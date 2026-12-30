# When the symptom is a failing test or a failing CI job

Use this when the bug surfaces as one failing test or one failing CI step. A whole red suite or many failures after a refactor go to the `test-failure-triage` agent first; harness-level flakiness goes to `test-reliability`; CI workflow YAML changes go to `ci-pipelines`.

## Classify the failing test before touching it

Read the failing test and the code under test side by side, then put the failure in exactly one category:

| Category | Signal | Right action |
|---|---|---|
| Stale snapshot | Output changed on purpose; the snapshot diff matches an intended change | Update the snapshot, and say which change made it intended |
| Intended behavior change | Source changed deliberately, the test still asserts the old behavior | Update the assertion, citing the change |
| Real bug | The test caught a regression | Fix the **source**, not the test; this skill's phases apply |
| Environment | Missing env var, port conflict, missing service, timing on a slow runner | Fix the environment or the setup; do not weaken the assertion |
| Flaky (harness) | Passes and fails on the same commit; order or timing dependent | Hand to `test-reliability`; never "fix" it with a retry or a longer timeout |
| Dependency update | A library changed behavior or its interface | Update mocks or call sites to the new contract; check the changelog |

Rules:
- Never delete or skip a failing test you do not understand.
- If the failure reveals a real bug, the test is right. Change the code.
- Distinguish an intentional change from a regression by evidence (commit message, linked issue, author intent), not by which side is easier to edit.
- Re-run only the fixed test first, then the full suite, to catch cascading failures.

## CI-specific checks

When the failure happens in CI:

1. Identify the exact failing step, command and line; extract the error message and stack trace from the full log of that step, not from the summary.
2. Classify: build error, test failure, lint error, deployment error, infrastructure issue.
3. **Flaky or real?** Look at the recent run history of the same job on the same branch. A job that fails on one commit and passes on a re-run of the same commit is a flakiness signal.
4. **What changed in the pipeline?** Check recent changes to the CI configuration files; for a pipeline change, read the full diff, not a summary.
5. **Secrets and credentials:** an expired or rotated secret, token or certificate is a common cause of sudden failures with no code change. Check expiry and scope; **never print a secret value** in logs, reports or chat.
6. **Local versus CI environment:** runtime and tool versions, OS, CPU architecture, available memory, timezone and locale, network access, file system case sensitivity, parallelism.
7. **Cache:** inconsistent failures across re-runs of the same commit suggest a stale or corrupted dependency or build cache. Clearing the cache is a test of the hypothesis, not the fix; find what poisoned it.
8. **Root cause over symptom:** a test timeout may be a resource leak, a hung external call or exhausted runner memory.
9. If the fix is a pipeline configuration change, show the exact diff and route it through the `ci-pipelines` method.
10. State a confidence level for the diagnosis (high, medium, low) and what evidence would raise it.
