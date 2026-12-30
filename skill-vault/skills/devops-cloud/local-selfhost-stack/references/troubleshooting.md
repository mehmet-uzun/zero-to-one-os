# Troubleshooting a local stack

## Order

1. `python3 scripts/selfhost_probe.py status`: which services answer their health endpoint.
2. `<cli> status <service>`: containers and their state; `<cli> doctor` when the CLI itself fails.
3. Runtime down: start it (table below), then `<cli> up <service>`.
4. Up but unhealthy: `<cli> logs <service> --tail=100`, last error line, root cause.
5. Refused to start: `<cli> check <service>` prints the port or network finding; fix the compose file with an approved diff.
6. Restart loop: memory or disk (below).
7. Port conflict: `python3 scripts/selfhost_probe.py ports`.

## Platforms

| Platform | Runtime | Start | Docker context | Forwarders seen by the listener audit |
|---|---|---|---|---|
| macOS | Colima | `colima start` (resources: `colima start --cpu N --memory N`) | `colima` | `ssh`, `limactl` |
| macOS | Docker Desktop | open the app | `desktop-linux` or `default` | `com.docker.backend` |
| Linux | dockerd (root) | `sudo systemctl start docker` | `default` | `docker-proxy` (visible to `ss -ltnp` only as root) |
| Linux | rootless docker | `systemctl --user start docker` | `rootless` | `rootlesskit` |
| Windows | not supported in v1 | | | |

Set `selfhost.runtime` and, when the context name differs from the table, `selfhost.docker_context` in the profile. The compose plugin must be visible to the docker CLI: Docker Desktop and distribution packages ship it; a CLI installed from a package manager may need `cliPluginsExtraDirs` in the docker CLI config pointing at the plugin directory.

## Memory

- Measure, do not assume: `docker stats --no-stream` shows real use; compose `mem_limit` values are ceilings.
- Host pressure: macOS `memory_pressure -Q` (last line: free percentage) or `vm_stat`; Linux `free -m` or `/proc/meminfo`.
- Keep `always_on` services up; run on-demand services one or two at a time and stop them when done.
- Before heavy local work (large builds, video renders, big crawls) stop the on-demand services; stop the always-on ones last.
- A VM-based runtime has a fixed memory size: raising it is a runtime change (persistent configuration, approval first).

## Sandbox notes

- An agent sandbox may deny the docker CLI config file. The CLI then loses its plugin directories and reports `docker compose` as missing; `selfhost.sh` detects this and says so. Run the command outside the sandbox or rely on the HTTP probe.
- A sandbox network allowlist decides which loopback ports a command may reach. HTTP 000 from inside the sandbox can be the allowlist; the same probe outside the sandbox tells the difference.
- Some sandboxes deny every file named `.env`: the CLI then cannot fill or read env files from inside it. `SELFHOST_ENV_NAME` changes the file name (tests use it); for real stacks run `secrets` and `up` outside the sandbox.
