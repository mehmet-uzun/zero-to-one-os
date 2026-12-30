---
name: architecture-decision-records
description: "Record or query hard-to-reverse architecture decisions in the repo: write a numbered ADR, supersede one, answer why X was chosen, list or lint ADRs for CI. ADR yaz, kararı kaydet, neden seçildi. Not a personal decision journal."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Architecture Decision Records

Manage the ADR lifecycle in one place: detect decision moments, write a numbered record next to the code, supersede it when the decision changes, answer "why did we choose X", and lint the set. A record answers "why is it like this?" a year later, when the alternatives are no longer obvious. If an entry would not survive that test, do not write it.

## When to use

- The user says "record this decision", "ADR this", "we decided to...", or asks "why did we choose X?".
- A real trade-off was just settled (datastore, framework, pattern, integration style, auth, deployment target).
- A previous decision is being replaced or revisited.
- Listing, auditing or CI-linting the ADR directory.

## When not to use

- Personal or business decision journals: ADRs live in the repository and describe the system.
- Easy-to-reverse or obvious choices, naming, formatting, minor upgrades.
- Deciding whether a change should exist: use `change-necessity-gate`. Producing the design that leads to decisions: use `system-design`.

## Modes

| Mode | Trigger | Writes files |
|---|---|---|
| Detect | Decision signals in the conversation | No: suggest only |
| Write | User approved the draft | Yes, after approval |
| Supersede | A recorded decision is being replaced | Yes: new record plus one status-line edit |
| Read | "Why did we choose X" | No |
| Inventory and lint | List, audit, CI | No: read-only |

## Mode 1: Detect

Offer an ADR only when all three hold:

1. Hard to reverse: changing your mind later costs real effort.
2. Surprising without context: a future reader will wonder "why on earth was it done this way?".
3. The result of a real trade-off: genuine alternatives existed and one was picked for specific reasons.

If any is missing, skip. Easy to reverse means you will just reverse it; not surprising means nobody asks; no alternative means nothing to record.

Worth recording: architectural shape (monorepo, event-sourced write model), integration between contexts (events versus synchronous calls), technologies carrying lock-in (database, bus, auth provider, deployment target), boundary and scope decisions (including explicit "no"), deliberate deviations from the obvious path (manual SQL instead of an ORM), constraints invisible in the code (compliance, partner contract latency), and non-obvious rejected alternatives.

Signals. Explicit: "let's go with X", "record this as an ADR", "the trade-off is worth it because". Implicit (suggest only, never auto-create): comparing two options and reaching a conclusion, a schema choice with stated rationale, monolith-versus-services, an auth strategy, deployment infrastructure chosen after evaluation. Never create a file or directory without approval.

A decision stated as a single row ("we use X") is an assumption, not a decision. Either find the alternative that was really weighed or record plainly that none was.

## Mode 2: Write

1. Locate the ADR directory: `docs/adr/`, `docs/decisions/`, `adr/`, `architecture/decisions/`, `doc/adr/`, or a file such as `docs/decisions.md`. If one exists, follow its format, numbering and index. If none exists, say so and ask before creating `docs/adr/`.
2. Number: scan existing records, take the highest 4-digit number plus one (`0007`). Numbers are never reused, even for rejected or deleted records.
3. Gather: title (the decision, not the problem), context, decision drivers, options with costs, decision, consequences, status, date, deciders. Ask for what is missing; do not invent.
4. Choose the size. Default is the short form: 1 to 3 sentences covering context, decision and why. Expand to the full template only when options and consequences are non-obvious. Templates: [references/sablonlar.md](references/sablonlar.md).
5. Full-template rules: at least two real options (include "do nothing" when it applies), each with a cost; at least one cost in Consequences (a decision with only upsides was not a decision); a re-evaluation trigger (the metric or event that reopens the decision).
6. Ground claims: verify factual statements in the draft against the repository (dependency versions, current architecture, related decisions) with search and reads. Fix the draft where the repo disagrees.
7. Supersession scan (mandatory for every new record): search existing ADRs for the same subsystem or concern. Classify each hit as full supersession, partial supersession, related, or unrelated. See Mode 3.
8. Optional requirement links: if the project tracks requirement ids, add `Serves:` ids in the record and a back reference in each requirement in the same change. If a named id does not exist, stop and report it instead of writing a dangling link.
9. Show the draft and the exact index edits. Wait for approval. Only then write `NNNN-<slug>.md`, kebab-case slug of three to five words. If declined, discard the draft.
10. Update the index (`README.md` table: number, title, status, date) if one exists.
11. Do not commit automatically.

Style: specific ("Use Prisma ORM", not "use an ORM"), present tense, rationale over description, readable in two minutes, context under about ten lines. Backfilled decisions carry their original date and say they were recorded later.

## Mode 3: Supersede

Accepted records are history. Never rewrite them.

1. Write a new record with the next number and `Supersedes: NNNN`.
2. The only permitted edit to the old record is its status line: `superseded by NNNN` (and `superseded_by` in front matter when used). Its context, options and decision stay untouched, so the history of what was believed survives.
3. Partial supersession: the new record replaces only part of the old one. Leave the old record `accepted`, cross-link both ways (`Amends` and `Amended by`), and say which part changed.
4. Move requirement links to the new record when the project uses them.
5. Archived or frozen records are history, not current authority; do not update them and do not treat them as the current answer.

Lifecycle: `proposed -> accepted -> deprecated | superseded by NNNN`, or `rejected`. Deprecation (feature removed, decision no longer relevant) is not supersession (a newer decision replaces it).

## Mode 4: Read

When asked "why did we choose X":

1. Find the ADR directory. If absent: "No ADRs found in this project. Want to start recording decisions?"
2. Read the index, then the matching records. Present Context and Decision; follow supersession chains to the current record and say which one is current.
3. If nothing matches: "No ADR for that decision. Want to record one now?"
4. Answer from the records only; mark anything inferred as inference.

## Mode 5: Inventory and lint

Read-only listing: group by status, show supersede chains, list proposed records that need review, flag missing or malformed metadata, report a missing or empty directory.

Run the bundled script (Python 3 standard library, no network, never edits files):

```bash
python3 <skill-dir>/scripts/adr_lint.py [DIR] --list      # grouped inventory plus checks
python3 <skill-dir>/scripts/adr_lint.py [DIR] --strict    # CI gate: exit 1 on any issue
python3 <skill-dir>/scripts/adr_lint.py [DIR] --json      # machine-readable
```

Checks: duplicate numbers, missing or non-standard status, dangling references (`supersedes`, `superseded_by`, `amends`, `depends-on`), supersede cycles, supersession status mismatches, files without a number or title. Without a DIR it tries the common ADR directories. It understands front matter (`status:`, `supersedes:`), `**Status**:` lines, and a `## Status` heading. Treat ADRs as a graph with `supersedes`, `amends` and `depends-on` edges; the script checks that graph, not the prose.

Self-test: `python3 -m py_compile scripts/adr_lint.py`, then run it on a temporary directory with two records where one supersedes the other (expect no issues) and with a deliberate duplicate number (expect exit 1 under `--strict`).

## Requirements

- Python 3 (standard library only) for the lint script. No external ADR tool, network or database is needed.
- Optional: a project convention file for ADR format; it wins over the templates here.

## Verification

- [ ] The three-condition gate was passed (or the user explicitly asked for the record)
- [ ] Number is the next free 4-digit number; file name is `NNNN-slug.md`
- [ ] At least two options with costs in the full form; at least one cost in Consequences
- [ ] Factual claims in the draft were checked against the repository
- [ ] Supersession scan done; old record changed only on its status line; partial supersession cross-linked
- [ ] Draft shown and approved before any write; index updated; no automatic commit
- [ ] `adr_lint.py --strict` reports no issues after the change

## Pitfalls

- Recording trivial or reversible choices; the set becomes noise nobody reads.
- Essays: a long context hides the decision. Keep it short.
- Editing an accepted record instead of superseding it.
- Single-line option tables: that is an assumption, not a decision.
- Upsides only in Consequences.
- Writing files, creating directories, or committing without approval.
- Forgetting the re-evaluation trigger, so the decision never gets reopened when its premise expires.
- Reusing a number, or letting superseded records stay marked `accepted`.
- Treating archived records as current.
