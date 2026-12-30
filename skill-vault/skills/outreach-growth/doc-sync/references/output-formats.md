# Output formats

## Change summary

```
Since <cursor sha> (<date>), <N> commits scanned, <K> notable:
- FEATURE: <what a user can now do> (<sha>)
- BREAKING: <what was removed or renamed> (<sha>)
- STRUCTURAL: <new directory, config or command> (<sha>)
Ignored: <n> maintenance, <n> docs-only, <n> fixes without documented behavior change
```

## Audit findings

```markdown
# Docs sync: <range>

## Change summary
<block above>

## Coverage map
| Item | Reference | How-to | Tutorial | Explanation |
|---|---|---|---|---|
| `--json` flag | README (outdated) | - | - | - |
| `OrderExporter` | - | - | - | - |   <- critical gap, route to docs-from-code

## Doc-first findings
- <doc file:line>: <missing or wrong content> -> evidence <code file:symbol> -> suggested insertion point

## Code-first gaps
- <feature> (<code file:symbol>) -> suggested page and section, or "no page"

## Incorrect or outdated
| Doc location | Says | Code says | Evidence |
|---|---|---|---|
| docs/cli.md:42 | default port 8080 | default port 3000 | src/server/config.py:PORT |

## Diagram drift (advisory)
- <doc file:line> diagram node `<old name>` -> renamed to `<new name>` in <sha>

## Structural suggestions (optional, no action in this pass)

## Proposed edits
- <doc file>: <one-line summary of the change>

## Snippet verification
<table from snippet-verification.md>

## Follow-ups
- <new page or section needed, larger rewrite, product bug, unverifiable value for the author>

## Open decisions
<only what needs the user: release timing, ambiguous behavior, removal of a documented feature>

Totals: <N> commits scanned, <K> notable changes, <E> edits proposed in <F> files, <U> follow-ups. Cursor: <moved to sha | not moved>.
```

## Approval package (before commit, push or PR)

```markdown
**What**: align docs with <range>: <E> factual fixes in <F> files, cursor moved to <sha>.
**Files**: <list>
**Diff stat**: <git diff --stat output>
**Commit message**: <below>
**Not included**: <follow-ups>
**Rollback**: before commit `git restore --staged <files> && git restore <files>`; after commit `git revert <sha>`
Proceed with commit? Push and PR are separate approvals.
```

## Commit message

```
docs: align <area> with <range or PR>

- docs/cli.md: remove --json (dropped in 3f2a1c9, src/cli/args.py:parse_args)
- README.md quickstart: default port 8080 -> 3000 (src/server/config.py:PORT)
- docs/configuration.md: regenerate env table (LOG_FORMAT added)
- .doc-review-cursor: <old> -> <new>
```

Say what changed and why; never just "update docs".

## Periodic run log

Append one entry per run to the project's doc-sync log (never overwrite earlier entries):

```markdown
---

## <YYYY-MM-DD> <range>

| # | Priority | Type | Action | Status |
|---|---|---|---|---|
| 1 | HIGH | Removed flag | Remove `--json` from docs/cli.md | NEW |
| 2 | MED | Default | Update port in quickstart | RECURRING (first seen <date>) |
| 3 | LOW | Link | Fix link to contributing guide | RESOLVED |
```

- `NEW`: first time seen. `RECURRING (first seen <date>)`: still open from an earlier run. `RESOLVED`: open last run, fixed now.
- List items resolved since the last run in their own section.
- Broken links and removed-but-documented features are HIGH.

## Verification checklist rules (periodic mode)

The project keeps an append-only checklist of drift rules that runs on every pass, like a regression suite.

| # | Category | What to check | Depth | Compared against | Added | Origin |
|---|---|---|---|---|---|---|
| 1 | CLI flags | every flag in docs/cli.md exists | field-level | `--help` output and src/cli/args.py | <date> | drift missed in <run> |

- Add a rule only when a new kind of drift slipped through and can recur; not for one-off issues.
- Never remove or weaken a rule; only add rules or raise their depth.
- Include a verification log in each run: rule number, category, depth, PASS or FAIL, notes.

## Release-note rules

Only when the docs already keep release notes; generating a full changelog from commits belongs to `changelog-release`.

- One sentence per item. Two sentences usually means two items.
- User impact first, internal cause second: "Faster cold start (no full bundle download on first run)" beats "Refactor bootstrap loader".
- Group as Added, Changed, Fixed, Deprecated, Removed. Drift fixed in this pass goes under Fixed.
- Link the PR for engineering readers and the docs section for users.
- Breaking changes start with `Breaking:` and include migration steps inline or by link.
- Never delete, replace or regenerate existing entries; polish wording only, with targeted edits.
