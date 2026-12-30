# Extraction recipes by diagram type

Each recipe lists the signals to search for, what counts as evidence for a node or an edge, and the shape the diagram takes. Patterns are starting points for `Grep`; confirm every hit by reading the surrounding lines before it becomes a claim. Record `path:line` or `path:start-end` while reading.

## Quick discovery (any type)

Use this to locate a slice, not to draw from.

| Signal | Where to look |
|---|---|
| Entry points | `main.*`, `index.*`, `server.*`, `app.*`, `cmd/*/main.go`, `manage.py`, `bin/*`, `package.json` `scripts`, `pyproject.toml` `[project.scripts]`, `Dockerfile` `CMD`/`ENTRYPOINT`, `Procfile`, CI deploy steps |
| HTTP surface | route files, `routes/`, `api/`, `controllers/`, `handlers/`, framework decorators (below) |
| Data stores | client constructors and connection strings: `postgres`, `mysql`, `sqlite`, `redis`, `mongodb`, `s3`, ORM config, `DATABASE_URL`-style variables (names only, never values) |
| External services | HTTP client calls with base URLs, SDK client constructors, webhook handlers, queue producers and consumers |
| Internal modules | top-level folders under `src/`, `app/`, `lib/`, `pkg/`, `internal/`, `packages/*` |
| Deployment units | `docker-compose*.yml` services, Kubernetes manifests, serverless configs, workspace manifests (`pnpm-workspace.yaml`, `go.work`, Cargo workspaces) |

For a quick overview, read at most 3-5 key files (entry, router, main service, data layer) to confirm how the pieces connect. A name in a folder or package description is a lead, not evidence.

## Dependency graph (module imports)

- **Run first:** `python3 <skill-dir>/scripts/code_evidence.py imports --root <repo> --depth <N> --format tsv` for Python, JavaScript/TypeScript and Go. `--depth 0` gives one node per file (Go: per package directory); `--depth 2` usually gives a readable module map. `--paths` narrows to a slice, `--external` adds third-party packages as dashed `ext:` nodes, `--format mermaid --max-nodes 20` drafts the diagram.
- **Evidence:** each edge carries the importing `path:line`. Unresolved relative imports are listed in `--format json` under `unresolved`; report them as unknowns, do not guess.
- **Other languages:** Grep for `^import `, `^using `, `^#include "`, `^require_relative`, `^use crate::`, `^mod ` and resolve against the tree by hand.
- **Not covered by imports:** dependency injection containers, plugin registries, reflection, string-based dynamic imports, runtime HTTP calls between services. Find them by searching registration sites (`register(`, `provide(`, `@Injectable`, `entry_points`, config files) and mark those edges with their registration evidence.
- **Shape:** `graph LR`, one node per module, edge label only when it adds meaning (count or kind). Cycles are findings: keep them visible and mention them.

## Sequence (request or call flow)

- **Start at the route registration** for the requested endpoint or command:

| Stack | Registration patterns |
|---|---|
| Express, Koa, Fastify, Hono | `app.get(`, `router.post(`, `fastify.route(`, `app.use(` |
| Next.js, Remix, SvelteKit | file routes: `app/**/route.ts`, `pages/api/**`, `+server.ts`, loaders and actions |
| FastAPI, Flask | `@app.get(`, `@router.post(`, `@app.route(`, `@bp.route(` |
| Django | `urls.py` `path(`/`re_path(`, class-based views |
| Spring | `@GetMapping`, `@PostMapping`, `@RequestMapping` |
| Go | `http.HandleFunc(`, `mux.Handle(`, `r.Get(` (chi), `e.GET(` (echo), `gin` `router.GET(` |
| Rails | `config/routes.rb` `get`, `resources` |
| Queues, cron | consumer registration, `@task`, `schedule(`, cron specs |

- **Follow the call chain** handler, middleware, service, repository, store or external client. Each message in the diagram is one call site with its `path:line`. Include middleware only when it changes behavior (auth, validation, rate limit).
- **Branches and errors:** model real `if`/`try` branches with `alt`/`opt` only when the source shows them; keep retries, fallbacks and early returns that change the outcome.
- **Async:** a publish to a queue or an event emit is an async message (`-)`); the consumer starts a new activation with its own evidence.
- **Shape:** participants ordered left to right in call order; returns as dashed arrows; no participant without a call site.

## ERD (data model)

| Source | Entities | Relationships |
|---|---|---|
| SQL DDL, migrations | `CREATE TABLE`, `ALTER TABLE ... ADD COLUMN` | `REFERENCES`, `FOREIGN KEY`, junction tables |
| Prisma | `model X {` | `@relation`, list fields (`Post[]`) |
| Django | `class X(models.Model)` | `ForeignKey`, `OneToOneField`, `ManyToManyField` |
| SQLAlchemy | `class X(Base)`, `Table(` | `ForeignKey(`, `relationship(` |
| TypeORM, Sequelize | `@Entity`, `sequelize.define` | `@ManyToOne`, `@OneToMany`, `belongsTo`, `hasMany` |
| Go ORMs | struct tags `gorm:"foreignKey:..."` | foreign key fields, association tags |
| Rails | `db/schema.rb`, models | `belongs_to`, `has_many`, `has_and_belongs_to_many` |

- **Latest state wins:** with migrations, the current schema is the result of applying them in order; prefer a generated schema file (`schema.rb`, `schema.prisma`, a dump) when one exists and say which you used.
- **Cardinality** comes from constraints (`NOT NULL`, `UNIQUE`, list fields), not from naming. Unknown optionality is drawn as the weaker claim and listed as an unknown.
- **Shape:** `erDiagram`, entity names as single identifiers, a few key attributes only (primary key, foreign keys, fields the question is about).

## Class hierarchy

- **Signals:** `class X(Base)`, `class X extends Y`, `implements`, `interface`, `trait`, `abstract class`, `protocol`, Go interface satisfaction (methods match; say "satisfies, inferred from method set").
- **Evidence:** the declaration line for inheritance; the field or constructor parameter for composition; the call site for usage.
- **Shape:** `classDiagram`, only members that explain the relationship in question.

## State machine (lifecycle)

- **Signals:** an enum or constant set of statuses (`status`, `state`, `phase`), assignments to that field, transition functions, guards before assignments, state-machine libraries (`createMachine`, `transitions`, `AASM`).
- **Each transition** is an assignment site with its `path:line` and the condition that guards it. A status that is defined but never assigned is listed as unreachable, not drawn as a normal state.
- **Terminal and failure states** need their own transitions; a recoverable failure needs a real transition back.
- **Shape:** `stateDiagram-v2`, transitions labeled with the triggering event or condition.

## Architecture view (containers and boundaries)

- **Runtime units** from deployment evidence: compose services, manifests, serverless functions, separate entry points. A package is not a container unless something runs it separately.
- **Edges** from call sites with protocol (HTTP route, gRPC client, SQL query, queue publish, file write). A configured provider, an injected adapter, a local stub and a durable service are different claims: label the one the source supports.
- **Ownership:** the code that reads or writes a store owns that edge; a controller that asks another runtime to execute is a separate edge from the runtime that performs the write.
- **Boundaries** only for real isolation: network, trust, process, persistence. Do not infer a boundary from a folder name.
- **Shape:** overview first (users, the system, external systems), then one container view, then a component view only where internals matter to the question. Each level is materially narrower than its parent; skip a level that would be empty or repeat its parent.

## Size and splitting

There is no node or edge count to hit. For readability keep one picture near 20 nodes or fewer; beyond that, group related nodes into subgraphs or split into an overview plus detail views, and say how the views relate. Use the naming the codebase uses for nodes.
