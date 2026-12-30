# Build, verify and clean up

Referenced from `SKILL.md` steps 8-10. Every claim about an image (size, speed, security) comes from a command run in this session; otherwise mark it "not verified".

## Build and tag

```bash
export DOCKER_BUILDKIT=1                               # default on current engines
docker build -t app:candidate --build-arg VERSION=1.4.2 .
docker build --target runtime -t app:candidate .       # one stage of a multi-stage file
docker build --no-cache -t app:candidate .             # clean rebuild when the cache is suspect

SHA=$(git rev-parse --short HEAD)
docker tag app:candidate registry.example.com/acme/app:1.4.2     # release
docker tag app:candidate registry.example.com/acme/app:$SHA      # CI build
```

Pushing to a registry publishes the image: confirm the target registry and tag with the user before `docker push`.

## Measure

```bash
docker image ls app:candidate --format '{{.Repository}}:{{.Tag}} {{.Size}}'
docker history --no-trunc --format '{{.Size}}\t{{.CreatedBy}}' app:candidate | head -20   # which step adds weight
docker image inspect app:candidate --format '{{.Config.User}} {{json .Config.Entrypoint}} {{json .Config.Cmd}}'
docker buildx imagetools inspect app-base:tag          # digest and platforms of a base image
```

Compare against the baseline taken before the change and report both.

## Smoke test

```bash
docker run --rm -d --name app-smoke -p 127.0.0.1:8080:8080 app:candidate
sleep 3; docker ps --filter name=app-smoke --format '{{.Status}}'   # "Up", or "(healthy)" once the healthcheck passes
curl -fsS http://127.0.0.1:8080/health
docker logs --tail 20 app-smoke                        # no errors or stack traces
time docker stop app-smoke                             # should stop well under the 10 s grace period
```

For a CLI image: `docker run --rm app:candidate --version` and one representative command. For a worker: start it against the compose stack and check it consumes one job.

## Vulnerability scan (optional, open source)

```bash
trivy image --severity HIGH,CRITICAL --ignore-unfixed app:candidate
grype app:candidate --fail-on high
```

Report the scanner name and version with the counts. Fix by rebuilding on a patched base first; then upgrade application dependencies. Record accepted risks with a reason and an expiry date instead of silencing them.

## Check after every engine operation

| Operation | Confirm with |
|---|---|
| Container started | `docker ps` status is `Up` (and `healthy` when a healthcheck exists) |
| Logs clean | `docker logs --tail 20 <name>` |
| Port reachable | `curl -s http://127.0.0.1:<port>` or `docker port <name>` |
| Image built | `docker image ls <name>` |
| Compose stack healthy | `docker compose ps` (all `running` or `healthy`) |
| Disk freed | `docker system df` before and after |

## Safe cleanup

Diagnose first, then remove only what is identified:

```bash
docker system df            # summary
docker system df -v         # per image, container, volume
docker container prune      # stopped containers
docker image prune          # dangling images only
docker builder prune --filter until=168h   # old build cache
```

`docker image prune -a`, `docker volume prune`, `docker system prune -a --volumes` and `docker compose down -v` delete images or named volumes that may hold data. Run them only after listing exactly what will be removed and getting explicit confirmation.

## Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| Container exits immediately | Main process crashed or finished | `docker logs <name>`; `docker run -it --entrypoint sh <image>` (not on distroless) |
| "port is already allocated" | Host port in use | `docker ps`, `lsof -i :<port>`, pick another host port |
| "no space left on device" | Engine storage full | `docker system df`, then targeted prune |
| Connection refused through published port | App listens on 127.0.0.1 in the container | Bind 0.0.0.0 inside; restrict on the host side |
| Permission denied on volume | UID/GID mismatch | Named volume, `--user <uid>:<gid>`, or `chown` in the image |
| Build cache never hits | Source copied before dependencies | Reorder; check `.dockerignore` |
| Image too large | Single stage, SDK runtime, missing `.dockerignore` | Multi-stage, slim or distroless runtime |
| Stop takes 10 s | Shell form CMD or no SIGTERM handler | Exec form, init process, handle SIGTERM |
