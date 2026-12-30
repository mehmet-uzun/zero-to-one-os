# Docker and container error patterns

Explanations only. Container exit codes are explained in the main skill's exit-code table (137 is usually an out-of-memory kill).

## Daemon and image

| Signature | Means | Typical causes | Look at |
|---|---|---|---|
| `Cannot connect to the Docker daemon at unix:///var/run/docker.sock` | client cannot reach the daemon | daemon or desktop app not running, wrong context or socket | `docker info`, `docker context ls` |
| `permission denied while trying to connect to the Docker daemon socket` | user lacks access to the socket | user not in the group that owns the socket | socket ownership; group membership needs a new login session |
| `Unable to find image '{image}' locally` then `pull access denied` | image not found or not authorised | typo, private image without login, wrong registry prefix | full image reference, registry login state |
| `manifest for {image}:{tag} not found` / `no matching manifest for linux/{arch}` | tag missing, or no build for this CPU architecture | tag not published, arm64 versus amd64 | `docker manifest inspect {image}:{tag}` |
| `no space left on device` | disk or the Docker data volume is full | old images, build cache, volumes | `docker system df` (pruning deletes data: confirm first) |

## Build

| Signature | Means | Typical causes |
|---|---|---|
| `failed to solve: dockerfile parse error` | invalid Dockerfile syntax | missing instruction argument, bad line continuation |
| `COPY failed: file not found in build context` / `"/{path}": not found` | the file is not inside the build context | path relative to the Dockerfile instead of the context directory, file excluded by `.dockerignore` |
| `process "/bin/sh -c {cmd}" did not complete successfully: exit code {n}` | a `RUN` step failed | read the step's own output (`docker build --progress=plain --no-cache`); missing build tools for native modules, network access during build |

## Runtime

| Signature | Means | Typical causes | Look at |
|---|---|---|---|
| container exits immediately (code 0) | the main process finished | command backgrounded or not a long-running process | `docker logs {c}`, the image's `CMD`/`ENTRYPOINT` |
| container exits immediately (code 1 or other) | the main process failed at start | missing env var, config file, unreachable dependency | `docker logs {c}`, `docker inspect {c} --format '{{.State.ExitCode}}'` |
| `OOMKilled: true`, exit 137 | killed by the memory limit | limit too low for the workload, or a leak | `docker inspect {c} --format '{{.State.OOMKilled}}'`, memory limit |
| `Bind for 0.0.0.0:{port} failed: port is already allocated` | host port in use | another container or local process | `docker ps --format '{{.Names}} {{.Ports}}'`, `lsof -i :{port}` |
| `permission denied` on a mounted path | container user cannot access the host directory | UID mismatch between host and container user, SELinux labels | `ls -ln` on the host path versus the container user ID; never fix with world-writable permissions |
| `ECONNREFUSED 127.0.0.1:{port}` from inside a container | `localhost` is the container itself | connecting to another service by `localhost` | use the service or container name on a shared network |
| connection refused right after start, works later | dependency not ready yet | `depends_on` waits for start, not readiness | a healthcheck plus `condition: service_healthy` |
| `network {name} not found` / `No such volume` | referenced network or volume missing | created by another compose project, or removed | `docker network ls`, `docker volume ls` |
