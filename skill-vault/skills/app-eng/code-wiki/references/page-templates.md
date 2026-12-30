# Code wiki page templates

Every page except `index.md` and `log.md` opens with the header block. Replace the Acme examples with what the code actually contains; delete sections that have nothing true to say. Outer fences here use four backticks so the inner Mermaid fences stay intact.

## Header block

```markdown
# Authentication

> Fingerprint: git:5b237fa1c0de
> Monitored: src/auth/, src/middleware/session.ts, package.json
> Status: Current
> Raw: [ADR-0007](../../adr/0007-jwt.md)
```

- `Fingerprint`: `git:` plus `git rev-parse --short=12 HEAD` at the time the code was read.
- `Monitored`: comma-separated, repo-relative files, directories (trailing `/`) or globs (`src/**/routes.ts`). The same list drives `wiki_check.py` and the doc-drift-hook.
- `Status`: `Current`, `Outdated` (monitored code moved on, not yet rewritten), `Disputed` (a newer source contradicts the page) or `Archived`. Anything other than `Current` needs a `Reason:` line.
- `Raw` (optional): non-code sources the page used (ADRs, design notes); omit when the code is the only source.

## Overview (`README.md`)

````markdown
# Acme Billing

> Fingerprint: git:5b237fa1c0de
> Monitored: README.md, package.json, src/server.ts
> Status: Current

Acme Billing generates monthly invoices and reconciles card payments (`src/server.ts:1-40`).
One paragraph, self-contained: do not assume the reader has the project README.

## Key concepts
- **Invoice run**: nightly batch that closes the billing period (`src/jobs/invoice-run.ts:12-58`).
- **Ledger**: append-only payment record, never updated in place (`src/ledger/store.ts#append`).

## Entry points
- `src/server.ts:20-35`: HTTP server start-up and route registration.
- `src/cli.ts#main`: operator CLI.

## Systems
| Page | Covers |
|---|---|
| [Request handling](systems/request-handling.md) | Routing, validation, error mapping |
| [Invoicing](systems/invoicing.md) | Invoice run, PDF rendering |

See [architecture.md](architecture.md) and [getting-started.md](getting-started.md).
````

## Architecture (`architecture.md`)

````markdown
# Architecture

> Fingerprint: git:5b237fa1c0de
> Monitored: src/server.ts, src/jobs/, src/ledger/, docker-compose.yml
> Status: Current

Two or three paragraphs: what talks to what, where data enters and leaves, where state lives.

## System diagram

```mermaid
flowchart TD
    Client([Client]) --> API[HTTP API]
    API --> Billing[Billing service]
    Billing --> Ledger[(Ledger DB)]
    Billing -.-> Queue{{Job queue}}
    Queue -.-> Worker[Invoice worker]
```

## Components
- **HTTP API**: request parsing and routing (`src/server.ts:20-35`). See [request handling](systems/request-handling.md).

## Data flow
1. **Request arrives**: `src/server.ts:28`
2. **Validated**: `src/http/validate.ts#validateBody`

## Key design decisions
- Ledger rows are immutable; corrections are new rows (`src/ledger/store.ts:40-62`).
````

Mermaid conventions: `[]` component, `[()]` storage, `{{}}` external service, `(())` or `([])` entry or terminal, `-->` sync call, `-.->` async or event. At most about 20 nodes per diagram; split larger ones. Quote labels with special characters: `A["Tool / Agent"]`; `<br>` for line breaks; generics as `List~Tool~`. No `%%{init}%%` block: GitHub renders with a fixed theme.

## System or workflow page (`systems/<name>.md`)

````markdown
# Invoicing

> Fingerprint: git:5b237fa1c0de
> Monitored: src/jobs/invoice-run.ts, src/invoice/
> Status: Current

The invoice run closes the period and renders one PDF per account (`src/jobs/invoice-run.ts:12-58`).

## Responsibility and ownership
## Entry points
## How it works (control and data flow)
## State, persistence, ordering, lifecycle
## Invariants and failure behaviour
## Configuration, security and operations
## Extension points
## Tests that pin the behaviour
- `test/invoice-run.test.ts:30-80`: period boundary cases.

## Used by / uses
- Used by: [scheduler](scheduler.md)
- Uses: [ledger](ledger.md), PDF renderer library
````

Use the subset of sections the code supports; do not pad. Do not turn the page into a symbol inventory: explain the mechanism, then cite it.

## Class diagram (`diagrams/classes.md`)

````markdown
# Core types

> Fingerprint: git:5b237fa1c0de
> Monitored: src/invoice/model.ts, src/ledger/model.ts
> Status: Current

```mermaid
classDiagram
    class Invoice {
        +string id
        +List~LineItem~ items
        +total() Money
    }
    class LineItem
    Invoice --> LineItem : contains
```

Notes the diagram cannot express (lifecycle, threading).
````

For languages without classes, show struct relationships or skip this file and explain in prose.

## Sequence diagrams (`diagrams/sequences.md`)

````markdown
# Key workflows

> Fingerprint: git:5b237fa1c0de
> Monitored: src/server.ts, src/invoice/
> Status: Current

## Workflow: create invoice

Runs when the nightly job fires.

```mermaid
sequenceDiagram
    participant Job as Invoice job
    participant Svc as Billing service
    participant DB as Ledger
    Job->>Svc: run(period)
    Svc->>DB: read open charges
    DB-->>Svc: charges
    Svc->>DB: append invoice rows
```

### Walkthrough
1. **Job start**: `src/jobs/invoice-run.ts:12`
2. **Charge read**: `src/ledger/store.ts#openCharges`
````

Every participant is a real component the reader can find in the code.

## Getting started (`getting-started.md`)

````markdown
# Getting started

> Fingerprint: git:5b237fa1c0de
> Monitored: package.json, Makefile, .env.example, docker-compose.yml
> Status: Current

## Prerequisites
Versions only when pinned (`package.json:5-8`).

## Install and first run
```bash
npm ci
npm run dev
```

## Configuration
- `DATABASE_URL`: connection string (`.env.example:3`).
````

Only commands that exist in the manifests or CI; mark anything unverified.

## API reference (`api.md`, libraries and API servers only)

Public surface only (exports, route handlers, OpenAPI paths), grouped by area: signature, parameters, return type, one line each, with a reference. When an OpenAPI spec or a doc generator already produces this, link to it instead.

## index.md

```markdown
# Wiki index

| Page | Status | Fingerprint | Monitored |
|---|---|---|---|
| [Overview](README.md) | Current | git:5b237fa1c0de | README.md, package.json |
| [Invoicing](systems/invoicing.md) | Current | git:5b237fa1c0de | src/jobs/invoice-run.ts, src/invoice/ |
| [Session store](archive/session-store.md) | Archived | git:1a2b3c4d5e6f | src/auth/session.ts |
```

Every page appears here, archived ones included. `wiki_check.py` checks the relative path text.

## log.md (append-only, newest last)

```text
2026-09-01 compile systems/invoicing.md at git:5b237fa1c0de
2026-09-14 refresh systems/invoicing.md: invoice-run.ts changed; 2 claims revised, 1 retracted; now git:9f8e7d6c5b4a
2026-09-14 archive systems/session-store.md: src/auth/session.ts removed after git:5b237fa1c0de
```

## Archived page header

```markdown
> Fingerprint: git:5b237fa1c0de
> Monitored: src/auth/session.ts
> Status: Archived
> Reason: src/auth/session.ts removed after git:5b237fa1c0de; replaced by systems/auth.md (log.md 2026-09-14)
```

Move the file to `archive/`; never delete it.

## State file (`.codewiki-state.json`)

```json
{
  "repo_name": "acme-billing",
  "source_sha": "5b237fa1c0de4e0f9a8b7c6d5e4f3a2b1c0d9e8f",
  "generated_at": "2026-09-01T10:00:00Z",
  "mode": "wiki",
  "pages": {
    "systems/invoicing.md": ["src/jobs/invoice-run.ts", "src/invoice/"]
  }
}
```

Take `generated_at` from `date -u +%Y-%m-%dT%H:%M:%SZ`; never invent it.

## Codemap mode

`codemap/INDEX.md` lists the areas and links them; then one file per area that exists: `architecture.md`, `backend.md`, `frontend.md`, `data.md`, `dependencies.md`. Each file stays under about 1000 tokens (about 4000 characters): paths and signatures, never code bodies.

```markdown
# Backend codemap

> Fingerprint: git:5b237fa1c0de
> Monitored: src/routes/, src/services/, src/repos/
> Status: Current

## Routes
POST /api/users     -> UserController.create -> UserService.create -> UserRepo.insert
GET  /api/users/:id -> UserController.get    -> UserService.findById -> UserRepo.findById

## Key files
src/services/user.ts   business rules, 120 lines
src/repos/user.ts      database access, 80 lines

## Depends on
PostgreSQL (primary store), Redis (sessions, rate limits), payment provider API

## Related
[data](data.md), [dependencies](dependencies.md)
```

| File | Contents |
|---|---|
| `architecture.md` | Service boundaries, ASCII data flow |
| `backend.md` | Route -> controller -> service -> repository chains, middleware order |
| `frontend.md` | Page tree, component hierarchy, state management flow |
| `data.md` | Tables or collections, relations, where migrations live |
| `dependencies.md` | External services, integrations, shared libraries that shape the code |
