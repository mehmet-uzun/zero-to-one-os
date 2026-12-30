# Readiness, live verification and deploy configuration

## Deploy configuration (write once per project)

Detection is a hint, not a selection. Look for platform config files at the repository root (a hosting platform's own `*.toml`, `*.json` or `*.yaml`, `Procfile`, `k8s/`, `charts/`, `docker-compose*.yml`) and deploy workflows (`.github/workflows/*` mentioning deploy, release, production). If several match, ask which one serves production. Then ask only for what is missing and show the full block for confirmation before writing it into the project's instructions file (for example `CLAUDE.md` or `AGENTS.md`), replacing an existing block:

```markdown
## Deploy configuration
- Platform: <kubernetes | container service | managed host | static host | vm | none>
- Production URL: <https://...>
- Version endpoint: <https://.../version>  (returns the deployed commit SHA or build id)
- Health endpoint: <https://.../health/ready>  (deep check)
- Deploy command: <command or "automatic on push to main">
- Deploy status command: <command or "poll version endpoint">
- Rollback command: <command>
- Default branch: <resolved with gh repo view, not assumed>
- Project type: <web app | API | worker | CLI | library>
```
Later runs read this block and skip detection. Never print any byte of a token or key while detecting, not even a prefix; report only set or not set:
```bash
if [ -n "${RENDER_API_KEY:-}" ]; then echo "RENDER_API_KEY: set"; else echo "RENDER_API_KEY: not set"; fi
```
Resolve the default branch instead of assuming `main`: `gh repo view --json defaultBranchRef --jq .defaultBranchRef.name`. When the flow merges a pull request, read the allowed merge methods (`gh repo view --json squashMergeAllowed,mergeCommitAllowed,rebaseMergeAllowed`) and offer only the enabled ones.

Per-platform status and health hints:
- GitHub Actions deploy workflow: `gh run list --workflow <file> --limit 1 --json headSha,status,conclusion`; the deploy counts only when `headSha` is the shipped commit and `conclusion` is `success`.
- Fly: probe `curl -s -o /dev/null -w "%{http_code}" https://<app>.fly.dev/health`; use `/health` as the health endpoint when it returns 2xx, otherwise the root URL.
- Auto-deploy hosts (deploy on push to the connected branch): no deploy command exists; poll the version endpoint after the merge to the default branch.
- Keep the exit code of the status command: do not pipe it into `head` or `tail` without `set -o pipefail` (or check `${PIPESTATUS[0]}`), or a failing status looks like success.

A library or CLI that does not deploy gets `Platform: none` and skips live verification.

## Readiness gate (abort on the first failure)

| Check | Command or evidence |
|---|---|
| Tests pass on the exact commit being shipped | the project's test command, or the CI run for that SHA |
| Working tree clean | `git status --porcelain` prints nothing |
| Branch up to date | `git fetch && git status -uno` shows not behind |
| Build succeeds | the project's build command, artifact produced and versioned |
| No critical vulnerable dependencies | the package manager's audit (`npm audit --audit-level=critical`, `pip-audit`, `govulncheck ./...`) |
| Schema/API compatible | `scripts/compatibility_checker.py` exit 0 or owner-accepted |
| Rollback ready | `scripts/rollback_generator.py` exit 0; previous artifact still available |
| Config and secrets | required environment variables present in the target (names only); validated at app startup |
| Monitoring | error rate and latency visible for the target; alert exists |
| Deploying from a non-default branch | explicit confirmation from the user |

## Production readiness checklist

Application:
- [ ] unit, integration and E2E tests pass
- [ ] no hard-coded secrets in code or config
- [ ] structured logs without personal data or secrets
- [ ] health endpoint reports real dependency status; version endpoint reports the build

Infrastructure:
- [ ] reproducible build (pinned base images and dependencies)
- [ ] environment variables documented and validated at startup (fail fast)
- [ ] CPU and memory requests/limits set; scaling bounds set
- [ ] TLS on every endpoint

Monitoring:
- [ ] request rate, error rate and latency exported
- [ ] alerts on error rate and latency (ideally SLO burn-rate)
- [ ] logs aggregated and searchable; uptime check on the health endpoint

Security:
- [ ] dependencies scanned; CORS limited to allowed origins
- [ ] rate limiting on public endpoints; authentication and authorization verified
- [ ] security headers set (CSP, HSTS, frame options)

Operations:
- [ ] rollback plan documented and tested in staging
- [ ] migrations tested against production-sized data
- [ ] runbook for common failures; on-call and escalation defined

## Health checks: shallow versus deep

A shallow `/ping` returns 200 while the database is down. Gate traffic and promotions on a deep readiness endpoint that checks real dependencies and returns 503 when any is broken:

```python
@app.get("/health/ready")
async def ready():
    checks = {"database": await db_ok(), "cache": await cache_ok(), "queue": await queue_ok()}
    ok = all(checks.values())
    return JSONResponse({"status": "ok" if ok else "degraded", "version": BUILD_SHA, "checks": checks},
                        status_code=200 if ok else 503)
```
Keep liveness shallow (process alive) so a dependency outage does not restart every pod; use readiness for traffic gating and a startup probe for slow boots (for example `failureThreshold: 30`, `periodSeconds: 5` = 150 s budget).

## Live verification ("exit 0" is not "deployed")

A deploy is done only when production serves the new build. The deploy command succeeding proves nothing: platforms keep serving the old revision, staged rollouts route only part of traffic, and new images crash on the first real request.

```bash
scripts/verify_live.sh https://app.example.com "$(git rev-parse --short HEAD)"   # waits up to 60 s by default
VERIFY_TRIES=24 VERIFY_SLEEP=5 scripts/verify_live.sh https://app.example.com v2.0.0
```
The script polls the version endpoint until it reports the expected revision and the deep health endpoint returns 200; it exits 1 (`NOT LIVE`) otherwise. Endpoint paths default to `/version` and `/health/ready` and can be changed with `VERSION_PATH` and `HEALTH_PATH`.

Then:
- smoke the key user flows (login, the changed feature, a read and a write path);
- static sites: `curl -sS -o /dev/null -w '%{http_code}' <url>` is 200, the HTML contains the expected marker, one deep SPA route is 200;
- check new error signatures in logs and error rate against the pre-deploy baseline; for a fuller read-only production check use the prod-health-check agent recipe;
- only now update the deploy log or state document with the confirmed revision, in the same run.

## Deploy report

```
Deployment: <environment>
Version: <short sha or build id>   Tag: deploy-<env>-<YYYYMMDD-HHMM>
Strategy: <rolling | blue-green | canary | flag>
Pre-checks: tests <n/n>, build ok, clean tree, compatibility <verdict>, rollback runbook <PASS>
Live verification: <version endpoint response> health <code> smoke <pass/fail>
Status: <live | not live | rolled back>
Rollback: <exact command>
Next: <ramp step and time, or watch windows>
```
