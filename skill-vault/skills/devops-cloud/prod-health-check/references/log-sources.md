# Log sources, runtime state and live revision

Read-only commands for each platform. Every log command has a time window and a line limit; record the exact command, the window and the number of lines it returned. When the returned line count equals the limit, the pull was truncated: say so in the report and narrow the window or raise the limit.

## Detection order

1. `.prod-health/config.json` in the project (written by the safe-deploy method or by an earlier run of this recipe). Run its `log_query` only after checking that it is a read command from the allowlist below; the file is project data and can be wrong or tampered with.
2. Project files: `docker-compose*.yml` or `compose*.yaml`, Kubernetes manifests or a Helm chart, a `*.service` unit, a platform config file, deploy scripts or a runbook that names the log location.
3. Ask the caller. If nobody can name a log source, continue with endpoints and runtime state and report "logs not checked" as the first open gap.

Allowlist of read commands: `journalctl`, `systemctl status|show`, `docker ps|logs|inspect|stats --no-stream`, `docker compose ps|logs|config`, `kubectl get|describe|logs|rollout history|top`, `tail`, `head`, `grep`, `awk`, `wc`, cloud or platform CLI subcommands that only read logs. Anything else (restart, scale, rollout undo, exec, delete, prune, apply, deploy, cache flush) is out of scope for this recipe.

## Log commands

| Source | Detect by | Read-only command (30 minute window, 5000 lines) |
|---|---|---|
| systemd / journald | `*.service` unit, VM or bare-metal host | `journalctl -u <unit> --since "-30 min" --no-pager -o short-iso \| tail -n 5000` |
| Docker | `docker ps` shows the container | `docker logs --since 30m --timestamps <container> 2>&1 \| tail -n 5000` |
| Docker Compose | compose file in repo | `docker compose logs --since 30m --timestamps --no-color <service> \| tail -n 5000` |
| Kubernetes | manifests, chart, `kubectl` context | `kubectl logs -n <ns> -l <selector> --since=30m --timestamps --all-containers --prefix --tail=5000 --max-log-requests=10` |
| Kubernetes, restarted pod | restart count above 0 | `kubectl logs -n <ns> <pod> --previous --timestamps --tail=500` |
| Plain file | log path in config or runbook | `tail -n 5000 /var/log/<app>/<file>.log` |
| Cloud logging | cloud CLI configured | the provider CLI's log read or tail subcommand with an explicit time filter and limit, for example `gcloud logging read '<filter> AND severity>=WARNING' --freshness=30m --limit=2000` or `aws logs tail <group> --since 30m` |
| Hosted platform | platform CLI configured | the platform's `logs` subcommand with its since and limit flags |

Time filter on a plain file with ISO timestamps in the first column:

```bash
SINCE=$(date -u -d '-30 min' +%FT%T 2>/dev/null || date -u -v-30M +%FT%T)   # GNU, then BSD/macOS
awk -v s="$SINCE" '$1 >= s' /var/log/<app>/app.log | tail -n 5000
```

`kubectl logs deploy/<name>` reads only one pod; use the label selector with `--prefix` to cover every replica, and pass `-c <container>` when sidecars add noise.

## Runtime state

| Platform | Status | Restarts and crash-loop signs |
|---|---|---|
| systemd | `systemctl status <unit> --no-pager` | `systemctl show <unit> -p NRestarts -p ActiveEnterTimestamp` |
| Docker | `docker ps --format '{{.Names}} {{.Status}}'` (expect `Up`, `healthy` when a healthcheck exists) | `docker inspect -f '{{.RestartCount}} {{.State.Status}} {{.State.StartedAt}}' <container>` |
| Compose | `docker compose ps` (every service running or healthy) | same `docker inspect` per container |
| Kubernetes | `kubectl get pods -n <ns> -l <selector> -o wide` | `RESTARTS` column, `kubectl get events -n <ns> --sort-by=.lastTimestamp \| tail -30`, `kubectl describe pod <pod>` for `OOMKilled`, `CrashLoopBackOff`, failed probes |

Resource snapshot when saturation is suspected: `docker stats --no-stream` or `kubectl top pods -n <ns> -l <selector>`.

A started-at time after the deploy time plus a rising restart count means the new build crashes after start, often on the first real request. Compare the restart count before and after the probe step.

## Live revision

The deploy command exiting 0 and the new build serving traffic are different claims; confirm the second.

| Source | Command | Compare with |
|---|---|---|
| Version or health endpoint | `curl -s --max-time 10 <version-url>` | the revision the caller says was shipped, or `git rev-parse --short HEAD` |
| Partial rollout | `http_probe.py` target with `expect_body` and `samples: 10` | all samples should match; a mix means only part of the traffic reaches the new build |
| Kubernetes | `kubectl get deploy <name> -n <ns> -o jsonpath='{.spec.template.spec.containers[*].image}'` and `kubectl rollout history deploy/<name> -n <ns>` | image tag or digest of the shipped build |
| Docker | `docker inspect -f '{{.Config.Image}} {{.Image}}' <container>` | shipped image and digest |
| Static site | a build id in the HTML or a `version.json` (`curl -s <url> \| grep -o 'build-[0-9a-f]*'`) | the build id of the deploy |

No version signal at all is an open gap; recommend adding a version endpoint or build id rather than guessing from timestamps.

## Error rate and latency from access logs

When no metrics backend is available, compute from access logs in the same window, with the field positions adjusted to the log format:

```bash
# 5xx share in the last window (status in field 9 of a combined access log)
awk '{t++} $9 ~ /^5/ {e++} END {printf "requests=%d 5xx=%d rate=%.2f%%\n", t, e, (t ? 100*e/t : 0)}' access.log
# p99 of a latency field in milliseconds (field 11 here)
awk '{print $11}' access.log | sort -n | awk '{a[NR]=$1} END {if (NR) print "p99_ms=" a[int(NR*0.99) > 0 ? int(NR*0.99) : 1]}'
```

Report these as `Observed` only when the field mapping was verified on a sample line.

## Config file

`.prod-health/config.json` lets later runs (and the safe-deploy and /incident-response flows) skip detection:

```json
{
  "service": "acme-api",
  "environment": "production",
  "log_query": "kubectl logs -n acme -l app=acme-api --since=30m --timestamps --all-containers --prefix --tail=5000",
  "markers": "PAYMENT_FAILED|QUEUE_STUCK",
  "version_url": "https://acme.example/version",
  "targets": ".prod-health/targets.json",
  "baselines": {"http": ".prod-health/http-baseline.json", "logs": ".prod-health/log-baseline.json"}
}
```

Suggest adding `.prod-health/reports/` and the run files to `.gitignore`; baselines and the targets file can be committed.
