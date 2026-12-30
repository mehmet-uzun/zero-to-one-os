# Repair mode: a CI job fails

Goal: find why a hosted CI job failed, fix the root cause with the smallest change, and prove it with a green re-run. Evidence first, plan second, edit only after the user approves the plan.

## 1. Locate the failing checks

The platform CLI must already be authenticated by the user (`gh auth status`). If it is not, ask the user to run `gh auth login` themselves; never ask for or paste tokens.

```bash
gh pr view --json number,url                      # PR of the current branch
gh pr checks <pr> --json name,state,link,workflow  # if a field is rejected, rerun with the fields the CLI lists
gh run list --branch <branch> --limit 5            # when there is no PR
```

A check whose link is not a run on this CI platform (an external CI or a third-party status) is out of scope: report its name and URL and stop there for that check.

## 2. Pull only the failing logs

```bash
gh run view <run-id> --json name,workflowName,conclusion,event,headBranch,headSha,url
gh run view <run-id> --log-failed            # failed steps only
gh run view <run-id> --job <job-id> --log    # one job, also works while the run is in progress
gh api repos/<owner>/<repo>/actions/jobs/<job-id>/logs > job.log   # fallback for large or in-progress logs
```

## 3. Summarize before touching anything

For each failing check: name, run URL, the failing step, and a 20-40 line excerpt around the first real error (not the last line; the first error usually causes the rest). Say plainly when a log is missing or truncated.

## 4. Classify and pick the fix path

| Class | Typical log signal | Fix path |
|---|---|---|
| Dependency / lockfile | `npm ci` lockfile mismatch, resolver conflict, 404 on a package | Regenerate the lockfile with the same tool version used in CI, commit it; pin the runtime version; never switch `npm ci` to `npm install` to get past it |
| Test failure | assertion errors, failing test names | The workflow is not the problem: hand off to the test failure triage method. Do not change test expectations, add retries or skip tests to turn CI green |
| Flaky / intermittent | passes on re-run, timing or order dependent | Hand off to the test reliability method; record the run IDs |
| Build / image | compiler error, Dockerfile step fails, missing build arg | Reproduce locally with the same command and runtime version; fix the code or Dockerfile |
| Credentials / permissions | 401/403, `Resource not accessible by integration`, OIDC `sub` mismatch | Check the secret name and scope, environment-scoped secret availability, job `permissions:`, cloud trust policy subject; expired secrets are rotated by the owner |
| Config / syntax | workflow does not start, `Invalid workflow file`, unknown input | Validate YAML and run `scripts/workflow_lint.py`; check action input names against the pinned version |
| Runner / resources | `The job was canceled because it exceeded the maximum execution time`, exit 137, disk full | Raise `timeout-minutes` only with a reason; split the job; free disk; use a larger runner deliberately |
| Cache | corrupted or stale restore, wrong key | Change the cache key (include the lockfile hash and tool version); do not disable caching wholesale |
| Platform outage | many unrelated repos failing, status page incident | Re-run later; no code change |

## 5. Plan and ask

Write a short plan: root cause, the minimal change (file and lines), how it will be verified. Wait for explicit approval before editing workflow files.

## 6. Apply and prove

- Keep the change minimal: do not refactor the pipeline while fixing it; preserve working cache strategies.
- Add a YAML comment only where the fix is non-obvious.
- Validate config syntax before committing (`scripts/workflow_lint.py`, YAML parse, `actionlint` if available).
- Push to a feature branch, never straight to the default branch.
- Re-run and watch:

```bash
gh run rerun <run-id> --failed
gh pr checks <pr> --watch
```

Done means: the previously failing check is green, no other check regressed, and test expectations are unchanged. Report the fix, the evidence (run URL and conclusion), and anything left open.

## Optional: run locally before pushing

A local workflow runner executes jobs in containers and shortens the loop for config errors:

```bash
act --list                                   # jobs and events act sees
act pull_request -W .github/workflows/ci.yml -j test --dryrun
act pull_request -W .github/workflows/ci.yml -j test --secret-file .secrets.ci   # throwaway test values only, file gitignored
```
Local runner images differ from hosted runners; a local pass is a hint, not proof. Never feed production secrets to a local run.
