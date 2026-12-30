# Plan template (single-session)

```markdown
# <Feature> implementation plan

> For the implementer: execute task by task; steps use checkboxes for tracking. Read the spec and this plan before starting.

**Goal:** <one sentence>
**Architecture:** <2-3 sentences; path to `docs/ARCHITECTURE.md` when it exists>
**Tech stack:** <key technologies>
**Spec:** <path to the spec or design this plan implements>
**Complexity:** Small | Medium | Large | XL
**Single-pass confidence:** <1-10>

## Global constraints
- <project-wide requirement with the exact value copied from the spec>

## Review focus
- <input or condition, expected behavior; owned by Task N test `name`>

## Patterns to mirror
| Category | Source (`path:line`) | Pattern |
|---|---|---|
| Naming | | |
| Errors | | |
| Logging | | |
| Data access | | |
| Tests | | |

## Mandatory reading
| Priority | File | Lines | Why |
|---|---|---|---|
| P0 | | | core pattern to follow |
| P1 | | | related types |

## Files
| File | Action | Why | Requirement |
|---|---|---|---|
| `path` | CREATE / MODIFY / DELETE | | REQ-001 |

## Not building
- <explicit exclusion that prevents scope creep>

## User review required
<only when a breaking change or critical decision exists>

## Tasks
### Task 1: <name>   [covers REQ-001]
Files, Consumes, Produces, steps as in SKILL.md.
Boundary: <paths this task may touch>; ADR: <AD-n, only for a new dependency or a boundary change>
Gotcha: <known pitfall, if any>

## Verification plan
Commands and expected output:
- static check: `<command>` expect zero errors
- affected tests: `<command>` expect all pass
- full suite: `<command>` expect no regressions
Manual: <step and expected observation>

## Risks
| Risk | Likelihood | Mitigation |
|---|---|---|

Rollback: <how to undo the whole change; for a schema or contract change, the expand/contract order>

## Acceptance
- [ ] All tasks complete
- [ ] Verification plan passes
- [ ] Patterns mirrored, not reinvented
```

Per-task optional fields when they pay for themselves: ACTION (what to do), MIRROR (which pattern above), GOTCHA (pitfall), VALIDATE (command that proves the task).

## Pattern grounding

Search for conventions before writing the plan: similar implementations, naming, error handling, logging, type definitions, test patterns, configuration, dependencies. Trace entry points, data flow, state changes, contracts and architectural pattern in the touched area. Compile a single discovery table (category, `file:lines`, pattern, short snippet). Capture whatever you would otherwise have to search for during implementation, once, in the plan.

## Input handling

- Spec path or PRD with milestones: select the next pending milestone or phase whose dependencies are done; plan only that slice. Update only that milestone's status line, and only when the user wants the PRD edited.
- Free text: restate requirements, ask when the deliverable, success criteria or approach has a major unknown.
- Empty input: ask what should be planned.

## External documentation (only when an unfamiliar library or API is involved)

Record each finding as: key insight, which task it affects, gotcha or version warning, source. Skip with a one-line note when only established internal patterns are used. List the allowed API calls with citations; anything not on the list is not used.
