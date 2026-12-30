# Consistency pass, requirements catalog audit, report shapes

## Detection passes (consistency mode)

Limit to 50 findings; aggregate the rest in an overflow summary. Prefer instances over generic patterns.

| Pass | Look for |
|---|---|
| A. Duplication | Near-duplicate requirements; mark the weaker phrasing for consolidation |
| B. Ambiguity | Vague adjectives (fast, scalable, secure, intuitive, robust) with no measurable criterion; placeholders (TODO, TBD, ???, angle-bracket fields) |
| C. Underspecification | Verb with no object or measurable outcome; story with no aligned acceptance criterion; task naming a file or component the spec or design never defines |
| D. Rule alignment | Requirement or design element conflicting with a MUST in the project's rules document; missing mandated sections or quality gates. A violated MUST is CRITICAL and is resolved by adjusting the artifacts, not by diluting the rule |
| E. Coverage gaps | Requirement with zero tasks; task mapped to no requirement or story; success criteria that need buildable work (performance, security, availability) not reflected in tasks |
| F. Inconsistency | Terminology drift; entity in the design absent from the spec (or reverse); ordering contradictions (integration before foundation without a dependency note); conflicting requirements (two incompatible stacks) |

Atomicity of tasks: one task, one verifiable deliverable. Only success criteria that require buildable work are mapped to tasks; post-launch outcome metrics and business KPIs are excluded from coverage counts.

## Requirements catalog audit (four tables, always all four)

Read-only; every finding is a proposal for the owner. Order and shape are fixed. A class with no findings still gets its table with one row "none found". Never merge two classes.

Rules for every table: excerpts are verbatim, trimmed with an ellipsis; only real ids (otherwise file:line; never invent or renumber); severity Critical (ships a defect or blocks verification), Major (real ambiguity needing a decision), Minor (wording); uncertain findings are labelled uncertain.

Start with a summary table (class by finding count by severity), then requirements analyzed, ids skipped and why, and the quality bar used (name the standard you applied if the project mandates one, for example a requirements-attribute standard; otherwise say "generic bar: unique id, atomic, verifiable, unambiguous, free of design detail, traceable both ways"). If the project type is unknown, run the analysis and say which bar you used. When the target is a phase tag or id prefix, analyze only matching requirements and say so.

1. **Atomicity.** One requirement, one independently verifiable statement. Flag two or more `shall` clauses; verifiable predicates joined by and, or, as well as; "and/or"; a bulleted list of distinct behaviors under one id; one id mixing unrelated trigger and action pairs. Do not flag a compound condition guarding one action. Columns: id, excerpt, why not atomic, proposed split, severity.
2. **Design detail (solution leakage).** The requirement states how, not what: named libraries, algorithms, data structures, class, table or column names, pin or register numbers, protocols, file formats where the need is behavioral. A mechanism that is genuinely imposed (mandated bus, customer- or standard-fixed interface, legal format) is a constraint, not leakage; give it the verdict "constraint, not leakage" and leave it out of the counts. Columns: id, excerpt, leaked mechanism, what-level restatement, verdict, severity.
3. **Redundancy.** Group overlapping ids on one row, never one row per member. Types: exact duplicate, subsumption (one fully implies the other), partial overlap. Columns: ids in group, overlap type, shared content, recommended action, severity.
4. **Contradiction.** Pairwise, most severe first. Types: direct negation, threshold conflict, unit mismatch, timing conflict, conditional overlap (same trigger, different mandated outcome). Quote both excerpts side by side. Columns: id A, excerpt A, id B, excerpt B, conflict type, severity.

Close with "Top 3 to fix first" (id and one-line reason each) and any assumption a finding depends on. If the catalog is clean say so plainly instead of padding with weak findings.

## Consistency report shape

```
## Specification Analysis Report
| ID | Category | Severity | Location | Summary | Recommendation |
Coverage summary: | Requirement key | Has task? | Task ids | Notes |
Rule alignment issues (if any) / Unmapped tasks (if any)
Metrics: requirements, tasks, coverage percent, ambiguity count, duplication count, critical count
Next actions: CRITICAL present -> resolve before implementing; only LOW or MEDIUM -> may proceed with suggestions.
```
Offer remediation proposals for the top N findings; apply none without explicit approval in the main session.

## Convergence report shape

```
## Convergence Findings
| ID | Gap type | Severity | Source | Evidence | Remaining work |
Metrics: criteria and acceptance scenarios checked, design decisions checked, rules checked, findings by gap type and by severity.
Aligned: <items matching>   Drift: <items diverging>   Gaps: <spec items not yet built>
Proposed task block (new phase, continuing existing ids), or "converged: nothing to append".
```
Deliberately skipped items are marked with the reason instead of left open. Severity: CRITICAL = violated MUST or a missing or contradicting gap that blocks a first-priority story; HIGH = missing or partial on a core requirement; MEDIUM = partial on a secondary requirement or an unrequested addition with unclear justification; LOW = polish.

## Status-mark hygiene (task files)

Task markers are `[ ]` pending, `[/]` in progress, `[x]` done. At most one task is in progress at a time. A status that disagrees with reality (done with no code, in progress with no activity) is reported as WARNING; a malformed marker is INFO; a missing task file for a registered plan is CRITICAL.
