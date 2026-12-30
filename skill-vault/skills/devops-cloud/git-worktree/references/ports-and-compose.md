# Ports and containers for parallel worktrees

Read this only when two or more checkouts of the same project will run servers, databases or containers at the same time. A worktree that only edits and tests code needs none of it.

## Slot formula

`port = base + slot * stride`, one slot per worktree. Slot 0 is the main checkout on the default ports; `worktree_ports.py` starts at slot 1.

| Slot | app (3000) | db (5432) | redis (6379) |
|---|---|---|---|
| 0 (main checkout) | 3000 | 5432 | 6379 |
| 1 | 3010 | 5442 | 6389 |
| 2 | 3020 | 5452 | 6399 |

Rules:
- Pick bases from the project's real configuration (compose file, `.env.example`, framework default), not from the table above.
- Keep the stride larger than the number of extra ports a service might grow into; 10 is enough for most stacks.
- If local infrastructure outside the repository uses the same ports, shift the bases rather than the stride.
- A slot is free only when none of its ports is recorded by another worktree, repeated inside the slot, or bound on 127.0.0.1. The script checks all three.

## Map file

`<worktree>/.worktree-ports.json`, flat and machine-readable:

```json
{
  "app": 3010,
  "db": 5442
}
```

It must be ignored (`.gitignore` or the local exclude file from `git rev-parse --git-path info/exclude`). Check duplicates across all worktrees with `worktree_ports.py list`.

## Wiring the ports in

Pattern 1, environment-driven compose file (preferred when the compose file already uses variables):

```yaml
services:
  app:
    ports: ["${APP_PORT:-3000}:3000"]
  db:
    ports: ["${DB_PORT:-5432}:5432"]
```

Put the worktree's values in its ignored local env file (for example `.env.local`): `APP_PORT=3010`, `DB_PORT=5442`.

Pattern 2, per-worktree override file kept out of version control:

```yaml
# docker-compose.worktree.yml
services:
  app:
    ports: ["3010:3000"]
  db:
    ports: ["5442:5432"]
```

```bash
docker compose -f docker-compose.yml -f docker-compose.worktree.yml up -d
```

Pattern 3, isolate container, network and volume names with a project name per worktree:

```bash
docker compose -p acme_wt_auth up -d
```

## Common mistakes

- Two worktrees on the default database port at the same time.
- One database volume shared by branches with incompatible migrations; give each worktree its own compose project name or database name.
- Forgetting the project name, so a second `up` recreates the first worktree's containers.
- Removing a worktree while its containers still run; stop them first (`docker compose -p <name> down`).
