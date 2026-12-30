# CI and review triage

Read when a snapshot reports `diagnose_ci_failure`, `investigate_missing_checks`, `process_review_comment` or a stop action.

## Check state table (current head SHA only)

| Kind | Success (terminal) | Pending | Failure |
|---|---|---|---|
| Check run | `SUCCESS`, `NEUTRAL`, `SKIPPED` | `QUEUED`, `PENDING`, `WAITING`, `REQUESTED`, `IN_PROGRESS` | `FAILURE`, `TIMED_OUT`, `CANCELLED`, `ACTION_REQUIRED`, `STARTUP_FAILURE`, `STALE` |
| Legacy status context | `SUCCESS` | `PENDING` | `FAILURE`, `ERROR` |

`gh pr checks` buckets: `pass`, `skipping` (terminal ok), `pending`, `fail`, `cancel` (failure). Ignore results from older SHAs; after every push refresh the head SHA and start over.

## Classify every failure before acting

Never decide from the check name. Read the failed job's log (fetch the job log as soon as that job fails, even while the run is still going).

**Branch-related** (fix on the branch):

- compile, typecheck, lint or format failures in touched files or modules
- deterministic unit or integration test failures in changed areas
- snapshot changes caused by this branch's UI or text changes
- static analysis findings introduced by the latest push
- build script or config changes in this PR causing a deterministic failure
- codegen drift: a CI step that runs a generator and then `git diff --exit-code`

**Likely transient or unrelated** (rerun within budget, never patch):

- DNS, network or registry timeouts while fetching dependencies
- runner provisioning or startup failures, CI service outages
- cloud or API rate limits and transient outages
- non-deterministic failures in unrelated tests with a known flake pattern

| Failure type | Action |
|---|---|
| Code or test regression | Reproduce locally, smallest fix, verify, commit, push |
| Lint, type or build mismatch | Run the exact command from the workflow file, fix, push |
| Transient infrastructure | Rerun failed jobs once for this SHA (`--retry-failed-now`) |
| External status app failure | Report with the details URL and the likely owner |
| Missing secret, permission or branch protection mismatch | Report immediately; it cannot be fixed from the branch |

Do not "fix" a flake by editing unrelated tests, build scripts, CI configuration, dependency pins or infrastructure code unless the log ties the failure to this branch. If classification is ambiguous, do one manual diagnosis pass before choosing a rerun.

## CI is the source of truth for local commands

Before reproducing locally, read `.github/workflows/` (or the CI config in use): the test command with its flags and feature sets, lint and format commands with non-default flags, codegen sync checks (`<generator> && git diff --exit-code`), and docs build commands. Cross-reference Makefile targets that CI calls. These override generic defaults.

## Checks that never appear

If the new head has no checks after about two minutes:

1. Read the workflow triggers: `on:` events, `paths` / `paths-ignore` filters, branch filters.
2. Compare required check names in branch protection or rulesets with the job names that actually run (a renamed job leaves a required check waiting forever).
3. Check whether workflows need approval for this author (first-time contributors, fork PRs).
4. If the missing check cannot be caused or fixed from the repository, report it as a blocker.

## Review feedback

Address a comment in code when all hold:

- it is technically correct (verify it against the code; reviewers and bots can be wrong)
- it is actionable on this branch and not already fixed by a later commit
- it does not conflict with the user's intent or explicit instructions
- it can be done without unrelated refactoring

Do not auto-fix when the comment is ambiguous, needs a product or design decision, conflicts with the user's instructions, or only needs a written answer. Propose the reply to the user instead.

Wait for code-analysis or review-bot checks that are still pending before collecting their comments; they often post more feedback when they finish. Bound that wait (60 minutes from the request) and report if nothing arrives.

## Stop and ask

- unrelated uncommitted changes in the worktree
- `gh` authentication or permission failure, or the branch cannot be pushed
- failures persist after the rerun budget, or the same failure survives three fix attempts
- feedback needs a product decision or cross-team coordination
- a human comment needs a written reply
- the branch is out of date and needs a rebase the user has not approved

## Blocker report format

```text
PR:            <url>  (head <branch> @ <sha>)
Failing/missing checks: <names>, <details URLs>
Tried:         <reruns, fixes, local reproductions>
Why blocked:   <one line>
Likely owner:  <team, service, or person role>
Next action:   <one concrete step>
```
