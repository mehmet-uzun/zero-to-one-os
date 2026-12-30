# Compose patterns

Referenced from `SKILL.md` step 7. File name `compose.yaml` (the older `docker-compose.yml` still works). The top-level `version:` key is obsolete; omit it.

## Production-like stack: app, database, cache

```yaml
services:
  app:
    build:
      context: .
      target: runtime
    image: registry.example.com/acme/app:${APP_VERSION:?set APP_VERSION}
    ports:
      - "3000:3000"
    env_file: [.env]                       # untracked; .env.example is committed
    depends_on:
      db:
        condition: service_healthy
      cache:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "wget", "-qO-", "http://127.0.0.1:3000/health"]
      interval: 30s
      timeout: 3s
      retries: 3
      start_period: 10s
    restart: unless-stopped
    read_only: true
    tmpfs: [/tmp]
    cap_drop: [ALL]
    security_opt: ["no-new-privileges:true"]
    deploy:
      resources:
        limits: {cpus: "1.0", memory: 512M}
    logging:
      driver: json-file
      options: {max-size: "10m", max-file: "3"}
    networks: [frontend, backend]

  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_PASSWORD_FILE: /run/secrets/db_password
    secrets: [db_password]
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 10s
      timeout: 5s
      retries: 5
    restart: unless-stopped
    security_opt: ["no-new-privileges:true"]   # cap_drop ALL breaks the image's own user switch
    deploy:
      resources:
        limits: {memory: 512M}
    networks: [backend]

  cache:
    image: redis:7-alpine
    command: ["redis-server", "--maxmemory", "64mb", "--maxmemory-policy", "allkeys-lru"]
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 3s
      retries: 3
    restart: unless-stopped
    security_opt: ["no-new-privileges:true"]
    deploy:
      resources:
        limits: {memory: 128M}                 # above --maxmemory to leave room for overhead
    networks: [backend]

volumes:
  pgdata:

networks:
  frontend:
  backend:
    internal: true          # no route to the outside world

secrets:
  db_password:
    file: ./secrets/db_password.txt   # untracked file
```

Key points: healthcheck on every service so `depends_on` can wait for readiness; named volumes for data; the data tier on an internal network with no published ports; secrets as files; limits, restart policy and log rotation everywhere. The default `json-file` driver has no size limit; unrotated logs fill the disk.

## Development override (auto-loaded)

`compose.override.yaml` is merged automatically by `docker compose up`; keep only dev conveniences in it.

```yaml
services:
  app:
    build:
      target: dev
    volumes:
      - .:/app                 # hot reload
      - /app/node_modules      # keep the container's dependencies
    environment:
      NODE_ENV: development
      LOG_LEVEL: debug
    ports:
      - "127.0.0.1:9229:9229"  # debugger, local only
    read_only: false
    restart: "no"
  db:
    ports:
      - "127.0.0.1:5432:5432"  # local tools only, never 0.0.0.0
  mail:
    image: <smtp-capture-image>:<version>   # local SMTP catcher so dev mail never reaches real inboxes
    ports: ["127.0.0.1:8025:8025"]
```

```bash
docker compose up                                        # base + override (dev)
docker compose -f compose.yaml -f compose.prod.yaml up -d  # explicit files, no override (prod)
docker compose --profile tools up                        # optional services marked with profiles: [tools]
```

## Production override

```yaml
# compose.prod.yaml
services:
  app:
    image: registry.example.com/acme/app:1.4.2@sha256:<digest>
    build: !reset null
    restart: always
    deploy:
      resources:
        limits: {cpus: "2.0", memory: 1G}
```

Compose on a single host has no rescheduling across machines; for multi-node workloads use an orchestrator (see `container-orchestration`).

## Network isolation

```yaml
services:
  proxy:
    image: nginx:1.27-alpine
    ports: ["80:80", "443:443"]
    networks: [frontend]
  app:
    networks: [frontend, backend]
  db:
    networks: [backend]
networks:
  frontend:
  backend:
    internal: true
```

Only the proxy is reachable from outside; the database and cache are reachable only from the app, which limits lateral movement if one container is compromised. Services resolve each other by service name on a shared network.

## Worker and queue

```yaml
services:
  api:
    build: {context: ., target: runtime}
    command: ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
    depends_on: {broker: {condition: service_healthy}}
  worker:
    build: {context: ., target: runtime}
    command: ["celery", "-A", "tasks", "worker", "--loglevel=info"]
    depends_on: {broker: {condition: service_healthy}}
    stop_grace_period: 60s     # let in-flight jobs finish
  broker:
    image: rabbitmq:3.13-alpine
    healthcheck:
      test: ["CMD", "rabbitmq-diagnostics", "-q", "check_running"]
      interval: 10s
      timeout: 5s
      retries: 5
```

One process per container; reuse the same image with a different `command` for API, worker and scheduler.

## Environment and secrets

`.env.example` (committed, no real values):

```env
# Application
APP_VERSION=1.4.2
LOG_LEVEL=info
# Database (password lives in ./secrets/db_password.txt, not here)
DATABASE_URL=postgres://app@db:5432/app
# Optional external services
# SMTP_HOST=
# SMTP_PORT=587
```

- `.env` and `secrets/` in `.gitignore`.
- `${VAR:-default}` for optional values, `${VAR:?message}` to fail fast when a required value is missing.
- `environment: [API_KEY]` (no value) passes the variable through from the shell running compose.
- Prefer `*_FILE` variables and compose `secrets:` when the image supports them; environment variables show up in `docker inspect` and crash dumps.

## Ports

| Form | Exposure |
|---|---|
| `"8080:8080"` | All host interfaces, reachable from the network (and may bypass host firewall rules) |
| `"127.0.0.1:8080:8080"` | Host only |
| no `ports:` | Only other containers on the same network |

Data stores (5432, 3306, 6379, 27017, 9200) should never be published on all interfaces.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Container exits immediately | Command crashed or a required env var is missing | `docker compose logs <svc>`; run `docker compose run --rm --entrypoint sh <svc>` |
| Port already in use | Another service or host process | `docker compose ps`, `lsof -i :<port>`, change the host port |
| Volume permission denied | Container UID does not own the bind-mounted path | Named volume, or match numeric UID/GID |
| Cache never hits | `COPY . .` before dependency install | Copy manifests first |
| `depends_on` does not wait | No healthcheck or short syntax | Healthcheck plus `condition: service_healthy` |
| OOM killed | No or too low memory limit | Set a limit from observed usage plus headroom |
| Services cannot reach each other | Different networks or wrong host name | Use the service name; `docker compose exec app nslookup db` |
| Config looks different than expected | Override merged silently | `docker compose config` shows the resolved model |

Debug commands:

```bash
docker compose config                       # resolved configuration
docker compose ps                           # state and health
docker compose logs -f --tail=50 app
docker compose exec app sh
docker compose exec app wget -qO- http://api:3000/health
docker network inspect <project>_backend
```
