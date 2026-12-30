# Change mode: living spec and deltas

Use this mode once a capability has shipped and its behavior must stay written down while it keeps changing. Tests, reviews and maintenance read the living spec, so it must describe the product as it is now, not as it was first planned.

Pattern source: the propose, apply, archive cycle of OpenSpec (github.com/Fission-AI/OpenSpec, MIT). Only the pattern is used; the tool is not installed and no text is copied.

## Layout

```
docs/specs/<capability>/
  spec.md                    living spec: the source of truth for current behavior
  changes/<id>/
    proposal.md              why and what, out of scope, links to issue or plan
    delta.md                 ADDED / MODIFIED / REMOVED requirements
  changes/archive/<id>/      merged changes, kept for history
```

- `<capability>` is one cohesive behavior area (export, billing-webhooks, login), not a ticket. One spec per capability.
- `<id>` is a short kebab-case verb phrase (`add-row-limit`, `drop-legacy-header`). It never reuses an archived id.
- A first spec for a capability is written in write or mine mode, then saved as `spec.md`.

## spec.md shape

Same content as a Full Brief, with requirements as headed blocks so a delta can address them:

```
## Requirements

### REQ-001: Tenant isolation
The system MUST export only rows of the caller tenant.

#### AC-001 (REQ-001): Export excludes other tenants
- Statement: WHEN ... THEN the system SHALL ...
- Scenario: ...
- Expected: ...
- Verification: ...
- Priority: Required
```

A requirement block runs from its `### REQ-NNN:` heading to the next heading of level 1 to 3, so its acceptance criteria (`####`) travel with it.

## delta.md shape

```
## ADDED Requirements

### REQ-003: Row limit
The export MUST stop at 50000 rows and report the cut.

#### AC-003 (REQ-003): Large view is cut with a notice
- ...

## MODIFIED Requirements

### REQ-002: Header row
<the full new text of REQ-002 and all of its AC>

## REMOVED Requirements

### REQ-004: Legacy column
Reason: consumers read the schema file instead.
Migration: <what callers do now>
```

Rules:

1. ADDED takes a new id (next free number in spec.md). Never reuse a removed id.
2. MODIFIED repeats the whole requirement block, AC included. A partial block would silently drop the criteria it leaves out.
3. REMOVED names the id and gives `Reason:` (and `Migration:` when callers are affected). Its AC go with it.
4. One id appears at most once per delta. Rename and change together is one MODIFIED.
5. Two pending changes must not touch the same id. Merge them, or land one, archive it and rebase the other on the new spec.

## Cycle

1. **Propose.** Read spec.md, write `changes/<id>/proposal.md` (goal, in and out of scope, assumptions) and `delta.md`. The usual operating rules apply: at most 3 blocking questions, business constraints only from the user or an authoritative artifact.
2. **Check.** `python3 scripts/spec_check.py --change docs/specs/<capability>/changes/<id>` validates the delta against spec.md, applies it in memory and runs the structural check on the result. `--capability docs/specs/<capability>` checks spec.md, every pending change and conflicts between them.
3. **Implement.** Hand REQ and AC ids to `implementation-plan`; tests reference the AC ids.
4. **Archive after merge.** Once the code change is merged, `spec_check.py --change <dir> --archive` writes the merged spec.md and moves the change to `changes/archive/<id>/`. It writes nothing when the delta is red. Commit the spec update with or right after the merge.

## What the checker reports red (exit 2)

- ADDED id already in spec.md; MODIFIED or REMOVED id not in spec.md.
- The same id twice in one delta, or a delta with no requirement under the three sections.
- The applied spec fails the structural check (duplicate AC id, AC without REQ link or required field) or has an AC that links a requirement that no longer exists.
- Two pending changes touch the same id (`--capability`).

Warnings (exit 1): REMOVED without `Reason:`, missing proposal.md, unknown delta section, and the usual write-mode warnings on the applied spec.

## Pitfalls

- Editing spec.md by hand for a behavior change: the history and the review step are lost. Hand edits are for typos only.
- Archiving before merge: the spec then describes behavior that is not live.
- A delta written against an old spec.md after another change was archived: rerun the check; it fails on a vanished or renumbered id instead of merging wrong text.
