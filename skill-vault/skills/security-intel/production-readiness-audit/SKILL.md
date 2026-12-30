---
name: production-readiness-audit
description: "Audit whether an app or service is production-ready, before deploy or after merge: authz, leaked secrets, migrations, webhooks, env, rollback, leftover mocks; readiness score and ship verdict. TR: uygulama prod'a hazır mı, deploy öncesi uygulama denetimi, canlıda ne bozulur"
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Production readiness audit

Decide from local, user-authorized evidence whether an application is ready to ship, what will break in production, and what must be fixed first; end with a capped readiness score and a DO NOT SHIP / SHIP WITH CAUTION / CLEAR TO SHIP verdict.

Green CI answers "do the tests pass?". This answers "what breaks when real users, real data and real failures arrive?".

## When to use

- "Is this production-ready?", "what would break in prod?", "what did we miss before launch?", "can this app go live?".
- A feature was merged and needs a pre-deploy or post-merge risk pass.
- A public launch, demo, customer rollout or migration window is close.
- CI is green but the user wants production risk, not test status.
- The user states deploy intent ("ship it", "push to production", "go live") and no audit has run since the code last changed: offer this once, then hand the deploy itself to `safe-deploy`.

## When not to use

- Writing code with security in mind, or one security question about a snippet: `secure-coding`. A systematic security scan of a repo or diff: `security-scan`.
- Reviewing a diff for defects: `change-review`.
- Go/no-go on a release candidate and the semver bump: `release-gate`.
- Running the deploy, canary, rollback or feature flags: `safe-deploy`.
- Writing or reviewing a migration in depth: `safe-schema-migrations`.
- Pure libraries, templates or docs-only repos, unless the user wants packaging readiness.
- Formal compliance certification: this is engineering triage, not a legal, financial, medical or regulatory audit.
- There is only an idea: no repo, deployment, CI or runtime surface to collect evidence from.

## Requirements

- `git`, and the project's own build, test, lint and migration tools. The audit wraps them; it never replaces their result with its own reading.
- `python3` 3.8+ standard library for `scripts/readiness_scan.py`. It reads files only: no network, no subprocess, no writes.
- Optional: a deployed URL. Only GET and HEAD requests, no logged-in actions unless the user supplies a safe test account.
- No external scanning service. Do not upload source, secrets, customer data or private topology to a third party, and do not run unpinned remote code (`npx <pkg>@latest`, piped install scripts) unless the user approves that specific tool and data flow. Dependency audits that send the dependency list to an advisory service need a yes first ([references/catilar.md](references/catilar.md)).

## Steps

Set `S` to this skill's `scripts` directory in each shell block:

```bash
S=<directory containing this SKILL.md>/scripts
```

1. **Establish the release surface and the baseline.** Fill in the project specifics from git instead of asking, and ask only for what git cannot tell:
   ```bash
   ROOT=$(git rev-parse --show-toplevel)
   git status --short --branch
   git log --oneline --decorate -20
   LAST=$(git describe --tags --abbrev=0 2>/dev/null)     # or the deployed branch or commit the user names
   git diff --stat "$LAST"..HEAD && git diff --name-only "$LAST"..HEAD
   ```
   If there is no reliable last-deployed ref, ask once; otherwise use the merge base with the main branch and say so in the report. Then map what actually exists: entry points, API routes, webhooks, auth middleware, background workers and cron jobs, migrations, deploy manifests and release scripts, CI workflows, env documentation and startup checks, health checks, observability hooks, rollback and backfill instructions, E2E coverage of the paths that matter.

2. **Run the project's own checks** in gate order (environment, build, static analysis, tests and coverage, dependency audit, migration dry run, deploy settings) using its configured commands, falling back to [references/catilar.md](references/catilar.md). Record each checker's exit code before any parser runs. Fill the readiness table:
   ```text
   READINESS CHECKS (since <ref>)
   Build:       PASS | FAIL | SKIPPED (<reason>) | ERROR
   Types:       PASS | FAIL (<n> errors)
   Lint:        PASS | FAIL (<n> warnings)
   Tests:       PASS | FAIL (<x>/<y> passed, <z>% coverage)
   Migrations:  PASS | FAIL (dry run: <result>)
   Secrets:     PASS | FAIL (<n> hits)
   Static scan: <verdict> (<n> critical, <n> high)
   Diff:        <n> files changed since <ref>
   Overall:     READY | NOT READY
   ```
   A missing tool is `SKIPPED` with a reason, an executed tool that fails (including exit 127) is `FAIL`, a capture failure is `ERROR`. `NOT READY` if any line is FAIL or ERROR.

3. **Look for leaked secrets in git, not only in the tree.**
   ```bash
   git ls-files | grep -E '(^|/)\.env($|\.)' | grep -vE '\.(example|sample|template)$'
   git log --all --diff-filter=A --name-only --format= | grep -E '(^|/)\.env($|\.)' | sort -u
   ```
   A secret that was ever committed is exposed even if it is gone now: rotation is the fix, deleting the file is not.

4. **Run the static scan** and read [references/scan-checks.md](references/scan-checks.md):
   ```bash
   python3 "$S/readiness_scan.py" "$ROOT" --json > "$TMPDIR/readiness.json"; echo "exit=$?"
   ```
   Open every reported line before it becomes a finding; known false positives are listed in the reference. Manual items stay open until the user confirms them in step 6.

5. **Walk every section below.** For each one write `checked`, `not applicable (<reason>)` or `evidence missing (<what>)`. Every finding quotes the line (`path:line` plus the code) and names its severity: blocker, high or advisory. Never assume; read the code.

6. **Ask for the manual confirmations** the repository cannot prove: backups and a tested restore, rollback plan, production env vars set, TLS, staging run, alerting and uptime monitoring, server-side session invalidation. Unconfirmed means evidence missing, not pass. Record what the user confirmed:
   ```bash
   python3 "$S/readiness_scan.py" "$ROOT" --confirm DB-01,DB-02,DEPLOY-05 --json > "$TMPDIR/readiness.json"
   ```

7. **Check the deployed URL, if one is in scope** (GET and HEAD only):
   ```bash
   curl -sS -D- -o /dev/null https://acme.example/            # status, redirects, security and cache headers
   curl -sS -o /dev/null -w '%{http_code}\n' https://acme.example/healthz
   curl -sS -o /dev/null -w '%{http_code}\n' https://acme.example/does-not-exist   # expect 404, no stack trace
   ```

8. **Score and decide** (rules below), then **report** in the output format.

## Sections to walk

1. **Correctness.** Off-by-one (`>` vs `>=`); null and undefined both handled; condition polarity inside compound expressions; only valid state transitions allowed; falsy traps (`0`, `""`); dates in the right timezone and unit (ms vs s).
2. **Atomicity and races.** Read-compute-write outside a transaction is a race; create-if-absent with a plain insert lets two callers both create; two workers able to claim the same job.
3. **Error handling.** Every call that can throw is caught or deliberately propagated; background jobs log and continue past one bad record instead of crashing; no empty catch; partial failures leave state consistent.
4. **Security and authorization.** Public, API and admin routes clearly separated; authorization enforced server-side on every privileged path, including object-level ownership; secrets out of client bundles, logs, example output and committed files; rate limits, CSRF, CORS and upload validation where the app needs them; input validated before it reaches a query, a shell or the filesystem; parameterized queries only. If the app has an AI or agent surface: prompt injection defenses, tool calls scoped and approved, untrusted content never crossing into privileged actions.
5. **Data integrity.** Migrations run forward cleanly and have a rollback or recovery plan; destructive migrations, backfills and imports staged (expand, migrate, contract); database policies, grants and service-role boundaries match the tenancy model; retries idempotent for writes, jobs and webhook handlers; cache and key-value keys namespaced with TTLs where growth is unbounded; no unbounded full scans on a hot path.
6. **Payments, webhooks and external side effects.** Webhook signatures verified before any payload field is trusted; each payment, subscription or fulfillment event idempotent; duplicate, replayed and out-of-order delivery handled; test-mode and live-mode credentials separated; every external side effect (email, charge, webhook out) idempotent; every consumer checked after an API change.
7. **Type and null safety.** No unchecked casts hiding a real shape mismatch; optional fields handled at every read site.
8. **Tests and critical paths.** New logic has tests whose assertions express intended behavior; at least one failure path exercised; the launch-critical user paths covered end to end (desktop and mobile where relevant).
9. **Performance.** No N+1 queries or accidental quadratic loops; new external calls have timeouts; list endpoints paginated; connection pooling configured.
10. **Operations.** Clean checkout starts with the documented commands; required env vars named, validated at startup and fail fast; a health check that proves dependencies are reachable; deploy, rollback and incident-owner paths written down; logs useful (request ids) without leaking secrets or personal data; error reporting wired.
11. **Critical user flows.** Forms usable on mobile (no input zoom, overlap or blocked submit); loading, empty, error and permission-denied states tell the user what happened; a support or recovery path when a critical operation fails.
12. **Leftovers.** No mock, fake or stub implementations, `not implemented` paths, hard-coded test data, debug prints or debugger statements, and no TODO/FIXME on a critical path in production code:
    ```bash
    grep -rnE '\b(mock|fake|stub)[A-Z]\w*|not implemented|NotImplementedError|TODO.*implement' \
      --exclude-dir={node_modules,dist,build,.git,tests,test,__tests__} --exclude='*.test.*' --exclude='*.spec.*' .
    ```

## Scoring and verdict

Use the score to force prioritization, not to imply precision.

| Band | Score | Meaning |
|---|---|---|
| Blocked | 0-49 | Do not ship until the top risks are fixed |
| Risky | 50-69 | At most an internal beta or a small flagged rollout |
| Launchable with caveats | 70-84 | Ship if the owners accept the listed risks |
| Strong | 85-100 | No obvious launch blockers in the available evidence |

Hard caps:
- **Cap at 69** if any is true: authentication or authorization missing on sensitive data; payment or fulfillment webhooks not idempotent; required migrations cannot run safely; secrets exposed in client bundles, logs or committed files; no rollback path for a high-impact release.
- **Cap at 84** if CI is not green or the launch-critical path was not tested end to end.

Verdict:

| Verdict | When |
|---|---|
| DO NOT SHIP | Any blocker open, or score below 70 |
| SHIP WITH CAUTION | No blocker, score 70-84; the owners must accept each listed risk |
| CLEAR TO SHIP | Score 85+, no blocker, every section walked, no `ERROR` or `NOT READY` line |

Never issue CLEAR TO SHIP without having walked all twelve sections. "Evidence missing" on a section that matters for this app lowers confidence; say what would raise it.

## Output format

Lead with one sentence, then the lists:

```text
Production readiness: 76/100, SHIP WITH CAUTION: webhook idempotency and the missing rollback note are the two risks to fix before public launch.

Blockers:            must-fix items before deploy, each with path:line, quoted code and the fix
High-value fixes:    the next fixes that raise the score most
Sections walked:     12/12 (not applicable: payments, no payment code)
Readiness checks:    the table from step 2
Evidence checked:    files, commands with exit codes, CI run, deployed URL
Evidence missing:    what would change confidence if provided
Next action:         one concrete fix or verification step
```

Keep strengths to one line: the user asked about remaining risk.

## CI gate

The static scan can run as a pipeline gate on the automated checks only:

```yaml
- name: Readiness scan
  run: python3 tools/readiness_scan.py . --auto-only --json > readiness.json
  # exit 1 = critical items (fail the job), 2 = high items only, 3 = a check crashed, 0 = clear
```

To gate on a count instead of the exit code: `jq '.summary.critical' readiness.json`. Read the script before adding it to CI, and pin the copied version in the repository rather than fetching it at build time.

## Verification

- Every section has a status line; every blocker quotes a real line that `grep -n` finds in the working tree.
- The readiness table lists each command with its real exit code, and no FAIL or ERROR was dropped.
- `python3 "$S/readiness_scan.py" --help` runs; the saved JSON shows `summary.verdict` and the confirmed manual ids the user actually confirmed.
- The score respects both caps; the verdict matches the verdict table.

## Pitfalls

- Treating green CI, or a CLEAR scan, as production readiness. Both cover only what they check.
- A score without the evidence list behind it.
- Counting a crashed or skipped check as a pass.
- Marking a manual item confirmed because it "probably" exists; ask, and record what the user said.
- Uploading the repo to an external scanner, or running remote code, because it is the quickest way to a report.
- Deleting a committed secret instead of rotating it.
- Fixing issues during the audit. Report, then fix only what the user picks, starting with the next action.
- Ending with a generic "let me know what you want to do" instead of one concrete next action.
