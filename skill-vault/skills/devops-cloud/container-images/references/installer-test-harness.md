# Installer test harness

Use throwaway containers to test install, setup or migration scripts against a disposable copy of a project, without letting the test touch the real checkout or the host.

## Platform boundary

- Containers share the host's Linux kernel. Use them for Linux distributions (Debian, Ubuntu, Alpine, Fedora).
- macOS cannot run in a container. Run the same test entry point natively on a macOS machine or CI runner.
- Windows containers need a Windows host engine. Run platform-independent logic on a native Windows runner.
- Keep a native Linux, macOS and Windows CI matrix for host paths, shims, quoting and filesystem behavior. Never claim that a Linux container validated macOS or Windows.

## Isolation contract

- Pin base images by digest and pin the versions of every tool installed in the image.
- Run as a non-root numeric UID/GID (account names differ between distributions).
- Mount the repository and the source project read-only.
- Copy the project into a writable `tmpfs` workspace (for example `/workspace`, `mode=0700`, owned by the test UID) before any mutation; mount it `noexec` unless the test must execute from it.
- Put tool caches that need to execute (package manager caches) on an executable `/tmp` tmpfs with an explicit size.
- `read_only: true`, `security_opt: ["no-new-privileges:true"]`, `cap_drop: [ALL]`, a finite `pids_limit`.
- Default `network_mode: none`. Network access only through a separately named, opt-in service or profile, never through an environment variable that silently flips the default.
- Never mount host credential directories or pass host credentials by default.
- Default to a dry run. Accept only an allowlist of modes (for example `dry-run`, `install`, `shell`) and reject anything else.
- Invoke tools with argument arrays (`subprocess.run([...], shell=False)`, `spawnSync(cmd, args, {shell: false})`); never interpolate project paths into shell strings.

## Example compose service

```yaml
services:
  installer-test:
    build:
      context: .
      dockerfile: test/installer/Dockerfile      # base pinned by digest inside
    user: "1000:1000"
    read_only: true
    network_mode: none
    cap_drop: [ALL]
    security_opt: ["no-new-privileges:true"]
    pids_limit: 256
    volumes:
      - type: bind
        source: .
        target: /src
        read_only: true
    tmpfs:
      - /workspace:rw,noexec,nosuid,size=512m,uid=1000,gid=1000,mode=0700
      - /tmp:rw,exec,nosuid,size=2g
    environment:
      NPM_CONFIG_CACHE: /tmp/npm-cache
    command: ["dry-run"]

  installer-test-networked:          # visible opt-in, only for steps that truly need the network
    extends: installer-test
    network_mode: bridge
    profiles: [networked]
```

## Run

```bash
docker compose -f test/installer/compose.yaml config --quiet                 # validate the model
docker compose -f test/installer/compose.yaml build installer-test
docker compose -p installer-debian -f test/installer/compose.yaml run --rm -T installer-test dry-run
docker compose -p installer-debian -f test/installer/compose.yaml run --rm -T installer-test install
```

What the harness should assert:

- the dry run produces a non-empty plan and writes nothing (target directory absent afterwards);
- every planned write stays inside the expected target directory;
- `install` applied twice gives the same result (idempotent), and the tool's own `doctor` or status command passes;
- package lifecycle scripts are disabled when packing local artifacts (`npm pack --ignore-scripts` or equivalent).

## Interactive debugging session

```bash
docker compose -p installer-session -f test/installer/compose.yaml run -d --name installer-shell installer-test shell
docker exec -it -w /workspace installer-shell sh     # reconnect with the same command
docker rm --force installer-shell                    # remove the exact named container
docker compose -p installer-session -f test/installer/compose.yaml down --remove-orphans
```

Clean up by project name and container name only; do not prune unrelated images or volumes. If a CI run must inherit a host credential, pass it explicitly at invocation, remember it is readable for the container's lifetime, and remove the container immediately after.
