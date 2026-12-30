# Task brief, dependency graph, roles

## Brief template (goal plus context, not steps)

```
## Goal
[1-2 sentences: the outcome this worker owns, and what it does not own]

## Owned files
- src/api/auth.ts
- src/api/middleware/auth-middleware.ts
- src/types/auth.ts (shared: read only, do not modify)

## Requirements
- [specific deliverables or behaviors, with error text or test names where relevant]

## Interface contract
- imports X from src/types/contract.ts (lead-owned); exports Y for the frontend lane

## Acceptance criteria
- [how to verify: command, expected output]

## Constraints and out of scope
- do not change other code; no new dependencies; [explicit exclusions]

## Output contract
Return: findings or changes made, evidence paths (files, command output), unknowns,
questions for the coordinator. You do not talk to the user. If data is missing, say so;
never invent what you could not find. No preamble or closing summary.
```

Good briefs are focused (one domain), self-contained (all context needed to start), and specific about output. Bad: "fix all the tests", "fix the race condition" with no location, "fix it".

Example, fixing failing tests in one file: list the failing test names and what each expects, state that these look like timing problems, say "do not just raise timeouts; find the root cause", fix tests only or production code only as appropriate, return a summary of cause and changes.

## Dependency graph

1. Prefer wide and shallow graphs. The longest chain is the minimum completion time; name it as the critical path.
2. Add `blocked_by` only for real data or interface dependencies. No cycles.
3. Patterns: independent lanes joined by an integration lane; a chain only where unavoidable; a diamond (A, then B and C, then D).

## Workload signals

| Signal | Meaning | Action |
|---|---|---|
| a worker idle while others are busy | uneven split | reassign pending work |
| a worker stuck on one task | possible blocker | check in, offer context or a stub |
| every lane blocked | dependency problem | resolve the critical path first |
| one worker has 3 times the others | overloaded | split its lane |

## Roles by task type (pick from the agent types actually installed)

| Task type | Roles | Stage chain |
|---|---|---|
| new feature | researcher, architect, implementer, tester, reviewer | design, implement, document |
| bug | researcher, implementer, tester | reproduce, isolate, fix, test |
| refactor | architect, implementer, reviewer | analyze impact, plan, execute, validate |
| security review | security reviewer, auditor, reviewer | scan, verify, report |
| performance | researcher, performance analyst, implementer | measure, change, re-measure |
| documentation | researcher, writer | draft, check against code |

Classify a free-text request by keywords: bug, error, broken lead to the bug set; feature, implement, add to the feature set; slow, performance, optimize to the performance set. Read-only roles (researchers, reviewers) get a read-only agent type. A role whose agent type is missing is run with the closest installed type and labeled degraded in the report.

## Merge strategy by output type

| Output | Strategy |
|---|---|
| documents | append in a fixed order, one editing pass |
| code | union, then full tests |
| test results | intersection; failures stay failures |
| conflicting recommendations | one judge with the evidence |
| partial results | proceed with a quorum (for example 80 percent), list what is missing |

Parallel lanes with background work: never leave a process alive past the turn, never parallelize a destructive command, and report skipped checks instead of hiding them behind a success summary.
