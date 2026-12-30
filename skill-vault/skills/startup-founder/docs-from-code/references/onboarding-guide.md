# Onboarding guide

Goal: a developer with general experience but no knowledge of this project can set it up, find their way around and make a first change. The guide should be scannable in about two minutes; detail lives in the code and in linked docs.

Generating or restructuring CLAUDE.md or AGENTS.md is out of scope here (`context-file-architect`).

## 1. Reconnaissance without reading everything

Use glob and grep; read files only where a signal is ambiguous. Run these checks together:

1. Package manifests: `package.json`, `go.mod`, `Cargo.toml`, `pyproject.toml`, `pom.xml`, `build.gradle`, `Gemfile`, `composer.json`, `mix.exs`, `pubspec.yaml`.
2. Framework fingerprints: framework config files (`next.config.*`, `vite.config.*`, `angular.json`, settings modules, app factories).
3. Entry points: `main.*`, `index.*`, `app.*`, `server.*`, `cmd/`, `src/main/`.
4. Directory snapshot: top two levels, ignoring `node_modules`, `vendor`, `.git`, `dist`, `build`, caches.
5. Tooling: linters and formatters, `tsconfig.json`, `Makefile`, `Dockerfile`, compose files, CI workflows, env example files.
6. Tests: `tests/`, `test/`, `__tests__/`, `*_test.go`, `*.spec.ts`, test runner config.

## 2. Architecture mapping

- Tech stack: languages and version constraints, frameworks and major libraries, databases and ORMs, build tools, CI platform.
- Pattern: monolith, monorepo, microservices or serverless; frontend/backend split; API style (REST, GraphQL, gRPC).
- Key directories mapped to purpose (skip self-explanatory ones such as `src/`).
- Request lifecycle: trace one request from entry (router, handler) through validation (middleware, schemas) and business logic (services) to storage (ORM, repositories) and back.

## 3. Convention detection

- Naming: files, classes or components, tests.
- Code patterns: error handling, dependency injection or direct imports, state management, async style.
- Git: branch naming and commit style from recent history, PR workflow. With no or shallow history, write "Git history unavailable or too shallow to detect conventions".

Trust the code over config: if config suggests one framework and the code uses another, document the code. If a convention cannot be determined, say so ("Could not determine the test runner") instead of guessing.

## 4. Template

```markdown
# Developer onboarding: <project>

## Overview
<2-3 sentences: what the project does and who it serves.>

## Prerequisites
- [ ] <tool> <version>
- [ ] <access to X (who grants it)>

## Setup
1. Clone the repository: `<command>`
2. Install dependencies: `<exact command>`
3. Configure the environment: `cp <env example> <env file>`; fill <variables> (where to obtain each)
4. Start services: `<exact command>`
5. Check it works: `<command>` should print <expected output>

## Tech stack
| Layer | Technology | Version |
|---|---|---|

## Architecture
<Diagram or short description of how the parts connect.>

## Key entry points
- <area>: `<path>` <what it is>

## Directory map
<Directory to purpose.>

## Request lifecycle
<One request traced from entry to response.>

## Conventions
<Naming, error handling, testing, git workflow.>

## Common tasks
- Run the dev server: `<command>`
- Run tests: `<command>`
- Lint: `<command>`
- Migrate the database: `<command>`
- Build: `<command>`

## Where to look
| I want to... | Look at... |
|---|---|
| Add an API endpoint | `<path>` |
| Add a test | `<path pattern>` |

## Troubleshooting
<Symptom, cause, fix for setup problems you hit or found in issues.>

## Further reading
<Links to existing docs; do not copy them.>
```

## 5. Rules

- Execute every setup command in a clean checkout and record what it printed; fix the guide where reality differs.
- Exact commands only; never "install the dependencies".
- Prerequisites as a checkbox list with versions.
- Link to the README and existing docs instead of repeating them; the guide adds structural insight the README lacks.
- List only the dependencies that shape how you write code, not every package.
- Default location `docs/onboarding.md`, unless the project has a convention or the user names one.
- End with troubleshooting.
