# ADR templates

Pick the smallest that fits. A project's existing format always wins. File: `docs/adr/NNNN-slug.md`.

## 1. Short (default)

```md
# NNNN. <Decision title>

<1-3 sentences: context, what was decided, and why. Present tense.>
```

Optional extras, only when they add value: `Status` front matter (`proposed | accepted | deprecated | superseded by NNNN`), `Considered options` when the rejection is non-obvious, `Consequences` when downstream effects are not obvious.

Optional for any template, when a check enforces the decision: one `Enforced by: <rule name>` line under the decision, naming the rule in the boundary config or `ratchet-rules.json` (for example `AD-1-layers`).

## 2. Full

```md
---
status: proposed | accepted | rejected | deprecated | superseded
date: YYYY-MM-DD
deciders: <roles or names>
supersedes: <NNNN or empty>
superseded_by: <NNNN or empty>
serves: <requirement ids, optional>
---

# NNNN. <Decision title>

## Context
<2-5 sentences: the problem, constraints, forces. Facts only.>

## Decision drivers
- <3-5 single-line drivers, kept separate from the narrative; they explain why some options weighed more>

## Options
| Option | Cost | Why / why not |
|---|---|---|
| A: <name> | <build, run, risk> | <reason> |
| B: <name> | | |
| Do nothing | | |

## Decision
<One sentence, active voice: "We use X for Y.">

## Consequences
- Positive: <what gets easier>
- Negative: <at least one real cost>
- Risks: <risk and mitigation>

## Re-evaluation trigger
<The metric, threshold or event at which this is reopened.>

## References
<Related ADRs by number, external docs, benchmarks.>
```

Optional coded bullets (`DRV-001`, `POS-001`, `NEG-001`, `ALT-001`, `IMP-001`, `REF-001`) are useful only when records are machine-parsed. One `ALT-NNN` per alternative, reused for its description and rejection reason.

## 3. Y-statement

```md
# NNNN. <Title>

In the context of <situation>, facing <concern>, we decided for <option> and against <other options>, to achieve <goal>, accepting that <cost>.
```

## 4. Deprecation or replacement (with migration phases)

```md
# NNNN. Deprecate <old> in favor of <new>

Status: accepted. Supersedes NNNN.

## Context
<What the old decision assumed and what changed since: list the observed changes.>

## Decision
<Deprecate and migrate.>

## Migration plan
1. Phase 1: <create target, dual-write enabled>
2. Phase 2: <backfill and validate consistency>
3. Phase 3: <switch reads, monitor>
4. Phase 4: <stop old writes, decommission>
Rollback: <how to go back at each phase>

## Consequences
Positive, negative (migration effort, risk during migration, lost flexibility).

## Lessons learned
<What the old decision over- or underestimated.>
```

## 5. RFC style (large proposals before the decision)

Sections: Summary, Motivation (numbered current problems), Detailed design, Drawbacks, Alternatives, Unresolved questions (checkbox list), Implementation plan, References. When accepted, record the outcome as a short ADR that links to the RFC.

## Review checklist (three stages)

Before submission:
- [ ] Context explains the problem without opinion
- [ ] All viable options considered, pros and cons balanced
- [ ] Consequences include negative ones; related ADRs linked

During review:
- [ ] At least two senior reviewers; affected teams consulted
- [ ] Security, cost and reversibility assessed

After acceptance:
- [ ] Index updated; team notified
- [ ] Implementation tickets created; related docs updated
- [ ] Supersession scan done and old records updated on their status line only

## Index (README.md)

```md
# Architecture Decision Records

| ADR | Title | Status | Date |
|---|---|---|---|
| [0001](0001-slug.md) | <title> | accepted | YYYY-MM-DD |
```

Status meanings: proposed (under discussion), accepted (in effect), rejected (considered, not adopted), deprecated (no longer relevant), superseded (replaced; always link the replacement).
