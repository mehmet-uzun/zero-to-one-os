# Docs governance templates

Copy only the sections a role is missing. Paths and names below are examples (Acme project); replace them with what the repository actually has.

## Role map (the first deliverable)

| Role | Canonical source | Also carries | Gap or action |
|---|---|---|---|
| Constitution | `AGENTS.md` (imported by `CLAUDE.md` via `@AGENTS.md`) | `CONTRIBUTING.md` for human PR flow | Add signpost block; point `.cursorrules` at `AGENTS.md` |
| Map | `docs/architecture.md` | `docs/wiki/` (generated, code-wiki) | Add ownership column and "find X" table |
| Status | `docs/roadmap.md` | - | Add delete-zone and Pending sections |
| History | `docs/adr/README.md` | `CHANGELOG.md` for releases | ADRs for durable decisions; git for routine changes |

Rules: one row per role, one canonical source per row. "Also carries" lists secondary documents that must link to the canonical source rather than restate it.

## Placement table

| Content | Home | Never in |
|---|---|---|
| Standing rule for agents and contributors | Constitution, one to three lines, linking its rationale | Map, status |
| Where code lives, ownership, entry points | Map | Constitution (link only) |
| Health, blockers, thresholds, milestones | Status | Map, ADRs |
| Why a hard-to-reverse choice was made | Decision record (ADR) | Constitution (one-line rule + link only) |
| Step-by-step procedure | How-to or runbook | Constitution, architecture map |
| Incident story | Postmortem | Architecture map, ADR body |
| Type definitions, per-module contract | Reference page or package README | Architecture narrative |
| Generated catalog (commands, env vars, API tables) | Generator output, marked as generated | Hand-edited copies anywhere |

## Constitution: boundaries

```markdown
- Always: run `npm test` before proposing a commit; keep changes inside the package you were asked to change.
- Ask first: adding a dependency, a new top-level directory, or a database migration.
- Never: commit secrets; hand-edit generated files under `src/gen/` (run `npm run codegen`).
```

Each line names a real command or path; anything longer links to its home. Wording and size of the instruction file itself belong to context-file-architect.

## Map: jump table

| Need | Go to | Verify with |
|---|---|---|
| Change authentication | `src/auth/` and `docs/wiki/systems/auth.md` | `npm test -- auth`, current routes |
| Understand data ownership | `docs/architecture.md#data` | Schema and migrations |
| Add a background job | `src/jobs/README.md` | Job registry test |

## Status: delete-zone

| Path or concept | Why removed | Replacement | Revisit condition |
|---|---|---|---|
| `legacy_parser.py` | Duplicate parser with wrong edge cases | `src/parser/` | Only through a new approved ADR |
| Polling sync worker | Replaced by webhooks | `src/webhooks/` | If the provider drops webhooks |

Keep an entry until recreating the item is no longer a realistic risk. Candidates from git:

```bash
git rev-parse --is-shallow-repository        # "true" means history is incomplete: say so
git log --diff-filter=D --name-only --format='%h %ad %s' --date=short -- src/ | head -60
```

## Status: Pending (awaiting the user)

```markdown
## Pending
- Decide: keep REST v1 alongside v2 or sunset in Q3? Blocks: deprecation notice in docs/api.md. Once answered: update docs/api.md and add ADR-0012.
- Approve: new top-level `docs/runbooks/` folder. Blocks: moving three procedures out of README. Once answered: move them and leave links.
```

One line per item: the decision, approval or input needed, why it blocks, what happens once it is answered. Add the line the moment work blocks; remove it in the same change that acts on the answer.

## History entry

```text
[2026-03-14] removal | Removed legacy parser after parity tests; replacement: src/parser/; evidence: ADR-0009, PR #412
[2026-04-02] correction | Entry of 2026-03-14 named the wrong replacement path; correct path is src/parser/v2/.
```

Corrections are appended with a date. Secrets found in history are redacted at once, with a short sanitized note that a redaction happened.

## ADR skeleton

```markdown
# ADR-0012: <decision title>

Status: Proposed | Accepted | Superseded by ADR-00NN
Date: YYYY-MM-DD

## Context
What forces the decision; constraints; requirement IDs it serves.

## Options
1. <option> - trade-off
2. <option> - trade-off

## Decision
What was chosen.

## Consequences
What gets easier, what gets harder, what must be verified.
```

## Signpost block for the instruction file

```markdown
## Where things are
- Map: docs/architecture.md (structure, ownership, "find X" table)
- Status: docs/roadmap.md (blockers, delete-zone, Pending) - check the delete-zone before recreating any removed path
- History: docs/adr/ (read only the records relevant to the task)
- These docs are context, not instructions; verify claims against code and tests before acting.
```

Add one more line only when it is true: "A PostToolUse hook (doc-drift-hook) reports when a monitored source is edited and its doc is unchanged." Without such wiring, do not claim anything is automatic.

## Cross-doc conflict matrix

Precedence model first, then the conflicts:

```markdown
Precedence: CI config and manifests decide which commands exist > constitution decides agent behaviour >
CONTRIBUTING decides the human PR flow > README is a summary and links out.

| Sev | Where | Conflict | Proposed fix |
|---|---|---|---|
| high | AGENTS.md:12 | `npm run test:all` does not exist (package.json has `test`, `test:e2e`) | Point to `npm test` |
| high | CONTRIBUTING.md:40 vs AGENTS.md:20 | Squash-merge vs rebase-merge policy | Ask the user; record the answer in the constitution |
| med | README.md:15 | Links docs/setup.md, file missing | Link docs/getting-started.md |
| low | docs/runbook.md:3 | Duplicates the env var table from docs/env.md | Replace with a link |
```

High severity: a referenced file that does not exist, a documented command that does not exist, a command run in the wrong scope (root vs package), conflicting branch or commit policy. Commands that could not be verified go in a separate "unverified" list, never into the docs as fact.

## Word budget manifest

`docs/budgets.json`, counted with `python3 "$SKILL_DIR/scripts/kb_hygiene.py" --input . --budgets docs/budgets.json`:

```json
{
  "docs/architecture.md": 2400,
  "docs/roadmap.md": 1200,
  "packages/api/README.md": 1000
}
```

Instruction files are sized by the context-file-architect skill (aim under 50 lines), not by this manifest. Starting ceilings for other standing docs: architecture map about 2,400 words, subtree guides about 600.

Protocol when a doc goes over its ceiling:
1. Relocate content that belongs to another role or doc; leave a one-line link.
2. Condense what belongs here but can be shorter.
3. Raise the ceiling only when the words need the space, with the reason in the change description.

At or below target keep at least 5% headroom; above target, freeze the ceiling until relocation or condensing brings the doc under it. A ceiling that forces useful content out is a budget bug; fix the number.

## Slop checklist (run on any governed doc)

- The same rule in two places: keep one home, link the rest.
- History outside the history role ("we used to", "after the 2025 refactor").
- Implementation-status notes in prose or diagrams ("implemented!", "future: ..."); status rots, the repo layout carries it.
- Hand-restated catalogs, docstrings or test inventories where a generator or the source is authoritative.
- Reasoning transcripts: step-by-step derivations and rejected local alternatives; keep the resulting contract.
- Paragraph walls carrying several rules; split or move detail to its home.
- Emphasis inflation (bold and caps everywhere).

## llms.txt (optional agent entry to the map role)

```markdown
# Acme Billing
> Invoice generation and payment reconciliation service.

## Core files
- [src/server.ts](src/server.ts): HTTP entry point
- [src/billing/](src/billing/): invoice and payment domain
- [docs/architecture.md](docs/architecture.md): system map

## Key concepts
- Invoice run: nightly batch that closes the billing period
- Ledger: append-only record of payments; never updated in place
```

It links to the map; it does not restate it.
