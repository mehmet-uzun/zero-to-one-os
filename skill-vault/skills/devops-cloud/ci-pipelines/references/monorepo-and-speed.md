# Monorepo builds and pipeline speed

## Affected-only CI

Running every package on every change makes a monorepo slower than separate repos. Build and test only what the change can affect, and always run package-level tasks, not a root task that rebuilds everything.

Workspace tools already compute the affected graph:

```bash
pnpm --filter "...[origin/main]" run test      # changed packages and their dependents
turbo run test --filter="...[origin/main]"
nx affected -t lint test build --base=origin/main --head=HEAD
```
CI needs the base ref: `actions/checkout` with `fetch-depth: 0` (or fetch the base branch explicitly).

Without a workspace tool, a `changes` job turns path changes into outputs:

```yaml
jobs:
  changes:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    outputs:
      frontend: ${{ steps.diff.outputs.frontend }}
      backend: ${{ steps.diff.outputs.backend }}
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - id: diff
        env:
          BASE: ${{ github.event.pull_request.base.sha || github.event.before }}
        run: |
          if [ -z "$BASE" ] || [ "$BASE" = "0000000000000000000000000000000000000000" ]; then
            files=$(git ls-files)                 # first push: treat everything as changed
          else
            files=$(git diff --name-only "$BASE" "$GITHUB_SHA")
          fi
          for pkg in frontend backend; do
            if printf '%s\n' "$files" | grep -qE "^packages/($pkg|shared)/"; then v=true; else v=false; fi
            echo "$pkg=$v" >> "$GITHUB_OUTPUT"
          done

  frontend:
    needs: changes
    if: needs.changes.outputs.frontend == 'true'
    runs-on: ubuntu-latest
    timeout-minutes: 15
    defaults:
      run:
        working-directory: packages/frontend
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 22
          cache: npm
          cache-dependency-path: packages/frontend/package-lock.json
      - run: npm ci
      - run: npm test
```

Rules:
- Shared packages appear in every dependent filter (above: `packages/shared/`).
- Required status checks and skipped jobs: a required job that is skipped by `if:` can block merging on some platforms; add a final `ci-ok` job that `needs:` all package jobs and fails only if one of them failed, and make that the required check.
- Remote build cache tokens go in secrets, never in config files; verify cache hits with the tool's summary output.
- Exclude docs and config-only paths from cache inputs so unrelated edits do not invalidate builds.

## Speed budget

- Target under 10 minutes from push to result for the PR pipeline. Measure first: list the slowest jobs and steps from the last 10 runs.
- Order by cost: lint and typecheck (fast) before integration and E2E (slow); independent jobs in parallel; `needs:` only for real dependencies.
- Split any job over 10 minutes (sharding tests, separate integration job).
- Matrix only where compatibility truly requires it; run the full matrix on the default branch or nightly, a single version on PRs.
- Cache dependencies keyed by lockfile hash plus tool version; add `restore-keys` for partial hits; cache container layers (`cache-from/cache-to`). In Dockerfiles copy dependency manifests and install before `COPY . .`, otherwise every source change busts the dependency layer.
- Build once, upload the artifact, reuse it in later jobs and environments.
- Keep deploy workflows separate from CI so CI feedback stays fast.
- Track pipeline duration and flaky-failure rate as metrics; regressions in either are bugs.

## Optional performance budget gate

Only add one when performance is a product requirement and the runner is stable enough to measure on.

1. Record a baseline on the default branch: same benchmark, same runner class, results stored as an artifact or in a branch.
2. Warm up until steady state, then run at least 10 iterations; report median and p95/p99 with confidence intervals, not a single number.
3. Compare PR against baseline with a statistical test and an effect size; fail only when the regression is both significant and above the budget (for example p95 worse by more than 10%).
4. Measurement overhead must stay below 5% of the measured quantity, otherwise the numbers describe the profiler.
5. Prove the gate works: inject a synthetic 10% slowdown once and confirm the gate fails.
6. Shared hosted runners are noisy; prefer a dedicated runner for benchmarks or widen the budget accordingly, and document the environment (runner type, runtime version, flags).
