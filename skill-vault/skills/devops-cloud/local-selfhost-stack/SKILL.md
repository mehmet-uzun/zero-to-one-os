---
name: local-selfhost-stack
description: "Run and troubleshoot a local stack of self-hosted Docker Compose services (search, tracing, crawling, automation): start, stop, status, logs, health endpoints, loopback-only ports, generated secrets, memory. Yerel self-host servisleri: başlat, durdur, sağlık ucu, port denetimi. Not production servers."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Local self-hosted service stack

Operate a set of Docker Compose services that run on the user's own machine and serve only that machine: one directory per service, every port on loopback, secrets generated into a private env file, health proven by a real request before anything is called "running".

Bundled files (`references/...`, `scripts/...`) are relative to the directory that contains this SKILL.md, not to the project being worked on. Run bundled scripts with that directory as prefix.

## When to use

- "Is the search / tracing / crawl service up?", "start it", "stop it", "show its logs".
- A skill or MCP server cannot reach a local service on `127.0.0.1:<port>`.
- Adding a new compose service to the stack, or upgrading an image of one.
- The container runtime, the docker context or memory is the suspected cause.

## When not to use

- Production or staging servers, reverse proxies, TLS: `server-administration`.
- Development dependencies of one repository (a database for tests): `dev-environment-setup`.
- Writing Dockerfiles or images for deployment: `container-images`. Kubernetes: `container-orchestration`.
- An MCP server that fails for reasons other than its local backing service: `mcp-troubleshooter`.

## Settings

Read the profile once and keep the values for this task (environment variables win):

```bash
python3 <this directory>/../../../scripts/profile.py --get selfhost --raw   # the z2o-os profile reader
```

| Key | Use | Missing |
|---|---|---|
| `selfhost.dir` (`SELFHOST_DIR`) | the stack directory, one subdirectory per service | every CLI command but `doctor` and `help` exits 2 with `needs-input: selfhost.dir`; ask the user for the directory, do not guess |
| `selfhost.cli` | the user's own wrapper for the CLI | use the bundled `scripts/selfhost.sh` |
| `selfhost.runtime`, `selfhost.docker_context` (`SELFHOST_DOCKER_CONTEXT`) | docker context; `runtime: colima` implies context `colima` | the current docker context |
| `selfhost.forwarders` (`SELFHOST_FORWARDERS`) | process names the listener audit checks | darwin `ssh limactl` or `com.docker.backend ssh limactl`, linux `docker-proxy rootlesskit` |
| `selfhost.services[]` | `{name, url, health_path, expect, always_on, used_by[], egress, client_env{}}` | `selfhost_probe.py status` returns `needs-input`; offer to list the stack directory instead |
| `isolated_dirs[]` | directories where no data may leave the machine | none |

`<cli>` below means `selfhost.cli` when set, else `bash <this directory>/scripts/selfhost.sh`. The CLI reads `selfhost.dir`, the context and the forwarders from the profile by itself when python3 is available.

## Steps

1. **Status first (read-only).** `python3 scripts/selfhost_probe.py status` probes each service's health endpoint (`url` + `health_path`; `expect: "200"` means a 2xx or a redirect, `"<500"` means any answer below 500). Then `<cli> status [service]` for the container view. Report both; a running container with a failing health endpoint is not "running".
2. **Not up: environment.** `<cli> doctor` checks the docker CLI, the compose plugin, the context, the runtime (Colima only when the context is `colima`), the env file modes and the listener audit. Start the runtime with the platform's own method ([references/troubleshooting.md](references/troubleshooting.md)), then `<cli> up <service>`. `SELFHOST_WAIT=1 <cli> up <service>` waits until compose health checks pass.
3. **Up but unhealthy.** `<cli> logs <service> --tail=100`; find the last error line and name the root cause.
4. **Refused to start.** `up` and `check` refuse a port published on `0.0.0.0` or `network_mode: host`. The fix is a compose edit (`"127.0.0.1:<host>:<container>"`); that is persistent configuration: show the diff and get approval first (`approval_gates.G4_persistent_config`).
5. **Restart loops.** Memory or disk: `docker stats --no-stream` (add `--context <ctx>` when a context is set), the runtime's own VM status, then the host memory ([references/troubleshooting.md](references/troubleshooting.md)).
6. **Port conflict or exposure.** `python3 scripts/selfhost_probe.py ports` lists every TCP listener off loopback (lsof, else `ss`, else `/proc/net/tcp`); check before adding a port.
7. **Stop what is not needed.** `<cli> down <service>` keeps the named volumes. Services with `always_on: true` stay up; stop on-demand ones when the task ends or before heavy local work.
8. **Clients.** Point each client at loopback through its URL variable (`selfhost.services[].client_env`, for example `<TOOL>_API_URL=http://127.0.0.1:<port>`); a client without it silently falls back to its cloud default.

Adding a service or upgrading an image follows [references/compose-hardening.md](references/compose-hardening.md): loopback ports, placeholders instead of secrets, a pinned image, upgrade as its own change.

## Gates and data

- Compose files, env files, image versions and runtime resources are persistent configuration: approval package first (what, where, diff, rollback).
- `docker compose down -v`, `docker volume rm` and deleting the runtime VM destroy data irreversibly: only after a backup and an explicit yes (`z2o-os:irreversible-action-approval`). The CLI never passes `-v`.
- Activating an automation workflow or scheduling a post through a local service has an outside effect: the publish gate applies (`approval_gates.G1_publish`).
- Do not read or print env files; the CLI reports secret keys by name only.
- A local service can still send data out (`selfhost.services[].egress`: search engines, target sites, social platforms, connected APIs). If third-party or customer data would leave that way, print the external-data notice line first. Inside an isolated directory do not use services that have an `egress`; the probe skips them there.

## Verification

- [ ] `selfhost_probe.py status` shows `up` for the service in question, and `<cli> status` shows its containers running.
- [ ] The listener audit line says every forwarder listener is on loopback (or the exposure is reported with the fix).
- [ ] Nothing was changed in compose or env files without an approved diff.

Script checks:

```bash
bash -n scripts/selfhost.sh && bash scripts/selfhost.sh help
python3 scripts/selfhost_probe.py --self-test
```

## Pitfalls

- Calling a service "running" from `docker ps` alone; the health endpoint decides.
- Inside an agent sandbox the docker CLI config may be unreadable: `docker compose` then looks missing although it is installed. The CLI names this case; run the command outside the sandbox or use the HTTP probe.
- A sandbox network allowlist can block loopback ports: HTTP 000 from inside the sandbox may be the allowlist, not the service.
- Upstream compose files often publish ports on all interfaces or ship `# CHANGEME` default secrets.
- `:latest` images change silently; pin and upgrade on purpose.
- Several on-demand services at once can exhaust the runtime VM's memory.

## References

- [references/compose-hardening.md](references/compose-hardening.md): ports, secrets and placeholders, image pinning and upgrades, destructive commands, client binding, self-hosted crawler search.
- [references/troubleshooting.md](references/troubleshooting.md): troubleshooting order, platform table, memory policy, sandbox notes.
- `scripts/selfhost.sh`: `up | down | status | logs | secrets | check | list | doctor | help` (bash 3.2+, macOS and Linux).
- `scripts/selfhost_probe.py`: `status`, `ports`, `--self-test` (Python 3.8+ standard library).
