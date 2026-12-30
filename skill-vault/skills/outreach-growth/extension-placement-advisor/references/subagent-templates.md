# Subagent templates

Subagents run in their own context with their own tool access. Use them for focused review, analysis or generation, especially in parallel. Place them in `.claude/agents/<name>.md`.

| Signal | Subagent | Tools | Model |
|---|---|---|---|
| Large codebase (over 500 files), active development | code-reviewer | Read, Grep, Glob, Bash | balanced |
| Auth, payments, user data, env-based secrets in code | security-reviewer | Read, Grep, Glob (read-only) | balanced |
| Few tests relative to source, a runner configured | test-writer | Read, Write, Grep, Glob | balanced |
| REST routes, GraphQL schema, OpenAPI present or missing | api-documenter | Read, Write, Grep, Glob | balanced |
| ORM or raw SQL, hot paths, slowness reports | performance-analyzer | Read, Grep, Glob, Bash | balanced |
| Frontend framework, components directory | ui-reviewer | Read, Grep, Glob | balanced |
| Outdated or vulnerable dependencies | dependency-updater | Read, Write, Bash, Grep | balanced |
| Very old framework version, planned migration | migration-helper | Read, Write, Grep, Glob, Bash | strongest |

## Model guide
- Fast and cheap: simple repetitive checks.
- Balanced: most review and analysis (default).
- Strongest: complex migrations and architecture.

## Tool access guide
- Read-only (Read, Grep, Glob): reviews and analysis.
- Writing (+ Write): generation of code or docs.
- Full (+ Bash): migrations and test runs.

Give each subagent one task, a read-only toolset unless it must write, and a defined output format.
