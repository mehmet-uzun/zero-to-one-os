# Deployment strategies

Pick by the risk of the change, not by habit. All zero-downtime strategies run old and new versions side by side for a while, so the change must be backward compatible (see [rollback-and-migrations.md](rollback-and-migrations.md)).

## Choose

| Change | Strategy | Why |
|---|---|---|
| Backward-compatible application code, low risk | Rolling | Default; no extra infrastructure |
| Atomic cutover needed: major version, runtime or infrastructure change, long warm-up | Blue-green | Instant switch and instant switch-back |
| High risk with real traffic as the only good test, enough traffic for statistics | Canary | Small blast radius, metric-driven promotion |
| Feature needs exposure control independent of deploys, long-running work, kill switch wanted | Feature flag | Deploy dark, release gradually, turn off without a deploy |
| Dev, test or batch jobs where downtime is acceptable | Recreate | Simplest |

| Strategy | Downtime | Rollback speed | Cost |
|---|---|---|---|
| Rolling | none | minutes (roll back the rollout) | none |
| Blue-green | none | seconds (switch back) | 2x capacity during the switch |
| Canary | none | seconds (route 0% to canary) | small; needs traffic splitting and metrics |
| Feature flag | none | seconds (flag to 0%) | flag hygiene; code paths to test |
| Recreate | yes | redeploy previous | none |

## Rolling

```yaml
spec:
  replicas: 10
  minReadySeconds: 20            # a pod must stay ready this long before the next one is replaced
  progressDeadlineSeconds: 600   # mark the rollout failed if it stalls
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 0          # never fewer serving pods than desired
      maxSurge: 25%
```
- Readiness probes gate traffic: a new pod receives requests only after it reports ready (deep check, see readiness reference).
- Graceful shutdown: on SIGTERM stop accepting new requests, finish in-flight ones, exit before the termination grace period; add a short pre-stop delay so the load balancer drops the pod first.
- Watch: `kubectl rollout status deployment/<name> --timeout=10m`; undo: `kubectl rollout undo deployment/<name>` (see `kubectl rollout history` for revisions).

## Blue-green

1. Deploy the new version to the idle color (green) while blue serves traffic.
2. Smoke test green directly, before any user traffic:
   ```bash
   kubectl port-forward svc/<app>-green 8080:80 &
   curl -fsS localhost:8080/health/ready && curl -fsS localhost:8080/version
   ```
3. Switch atomically by patching the live service selector (or the load balancer target group):
   ```bash
   kubectl patch service <app> -p '{"spec":{"selector":{"slot":"green"}}}'
   ```
4. Verify live (version endpoint shows the new revision), then keep blue running and untouched for a bake period (30 minutes minimum) as the rollback target.
5. Roll back by patching the selector back to blue. Decommission blue only after the bake period.

Database: both colors share it, so migrations must be expand-only until blue is gone.

## Canary

- Start at 1% (or a header-routed internal cohort), then 5, 10, 25, 50, 100% with a minimum bake per step (15 minutes or longer for low traffic). `scripts/rollout_planner.py --strategy canary` prints the schedule.
- Promote only when canary versus stable stays within: 5xx rate difference < 0.1 percentage point, p99 latency difference < 10%, business metric not below stable. Compare canary to stable at the same time, not to yesterday.
- Automate the analysis and rollback where the platform supports it. If the metric query returns no data (renamed metric, missing labels), the analysis is inconclusive: set an inconclusive limit (for example 2) so the rollout fails instead of hanging or promoting.
- Low traffic makes canary statistics meaningless; use longer bakes, synthetic traffic, or a flag-based cohort instead.
- For non-idempotent writes that must not be duplicated, validate with shadow (mirrored) traffic whose responses are discarded.

## Feature flags

Deploying code and releasing behavior become separate steps: code ships dark at 0%, the flag ramps by plan, and the kill switch is a flag flip. Details in [feature-flags.md](feature-flags.md); ramp schedules and abort criteria in [rollout-and-abort.md](rollout-and-abort.md).

## Static sites and SPAs

- Version before deploy: every deploy comes from a commit and a tag; rollback is redeploying the previous tag (or the host's per-deploy history).
- Publish the build output directory, never the source; confirm it contains `index.html`.
- Verify the live URL, not the deploy log (see readiness reference): status 200, expected content, one deep SPA route returns 200.
- SPA deep links 404 on hosts without rewrites: add the host's fallback (`404.html` copy of `index.html`, or a `/* /index.html 200` rewrite).
- Project sites served under a sub-path break absolute asset URLs; set the build tool's base path.
- Hosts are case-sensitive; `Logo.PNG` vs `logo.png` works locally on macOS and 404s live.
- First deploys and new custom domains can take minutes (DNS, CDN); poll before declaring failure, and check the default host URL separately from the custom domain.
