---
name: user-stories-backlog
description: "Turn a requirement or epic into INVEST user stories with Given/When/Then acceptance criteria, split epics, refine and file the backlog. TR: kullanıcı hikâyesi, kabul kriteri, epik bölme, backlog düzenleme, iş kalemi, ticket yazımı"
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# User stories and backlog

Turn a requirement or epic into a deliverable backlog: INVEST stories, testable Given/When/Then criteria, traceability, and a safe filing step. Capacity and commitment decisions belong to `sprint-delivery-planning`.

## When to use
- A requirement, feature idea or epic must become stories with acceptance criteria.
- An oversized story (13+ points) must be split.
- Backlog refinement: check readiness, remove duplicates, prioritize.
- Filing stories into a tracker or into a local markdown backlog.

## When not to use
- Sprint capacity, commitment or forecasts: use `sprint-delivery-planning`.
- Writing an engineering spec or a full PRD from scratch: use a requirements or PRD skill.
- Turning acceptance criteria into detailed test cases: use a test-design skill.

## Requirements
- No script is required. Tracker integration is optional (MCP, CLI such as `gh` or a Jira client, or none). Without a tracker, write to a local markdown backlog.
- Never invent tracker tool names; use only tools the session actually exposes.

## Steps

1. **Understand the request.** Extract the feature, the target users, the problem, and the project. If the input is thin, ask up to 3 clarifying questions: who is the user, what problem does it solve, what must be true for it to be accepted. Do not assume a persona.
2. **Write the story.** One persona, one action, one benefit:
   ```
   As a [persona], I want [action], so that [benefit].
   ```
   Give each story a unique ID (for example `US-001`). Types: feature (as above); improvement ("As a [persona], I need [capability] to [goal]"); bug fix ("As a [persona], I expect [behavior] when [condition]"); enabler ("As a developer, I need [technical task] to enable [capability]").
3. **Write acceptance criteria** in Given/When/Then (template in [references/story-template.md](references/story-template.md)). Cover every category: happy path, validation, error handling, performance, accessibility. Error and edge cases get the same detail as the happy path.
4. **Check the minimum criteria count by size.**

   | Story points | Minimum criteria |
   |---|---|
   | 1-2 | 3-4 |
   | 3-5 | 4-6 |
   | 8 | 5-8 |
   | 13 or more | split the story |

   Every story, whatever its size, has at least 3 criteria: success, failure and one edge case.
5. **Validate INVEST** before the story enters the backlog:

   | Criterion | Pass if |
   |---|---|
   | Independent | no blocking dependency on uncommitted stories |
   | Negotiable | more than one implementation is possible |
   | Valuable | the "so that" names a real benefit |
   | Estimable | understood well enough to size |
   | Small | 8 points or fewer, finishable in one sprint |
   | Testable | criteria are verifiable |
6. **State what is out of scope** in one short list per story or epic, to stop scope creep.
7. **Check duplicates before filing** (see Filing below).
8. **Show the final story and wait for approval** before writing anything to a tracker.

## Splitting an epic

1. Define the epic scope and success criteria. List the personas it affects and the capabilities each needs.
2. Group capabilities into stories of 8 points or fewer, each delivering standalone value; identify dependencies and sequence for incremental delivery.
3. Pick a split technique:

   | Technique | Use when | Example |
   |---|---|---|
   | By workflow step | linear process | checkout becomes add to cart, enter payment, confirm order |
   | By persona | several user types | dashboard becomes admin dashboard and user dashboard |
   | By data type | several inputs | import becomes import CSV and import Excel |
   | By operation | CRUD functionality | manage users becomes create, edit, delete |
   | Happy path first | risk reduction | feature becomes basic flow, error handling, edge cases |
4. Check coverage: the stories together cover the whole epic scope and nothing extra.

## Traceability
Keep a small matrix: business goal, story ID, acceptance criterion, test or verification. Every goal has at least one story; every story traces to a goal; an orphan on either side is a defect. Requirement IDs stay stable once issued.

## Prioritization (optional)
Priority levels: critical (blocking users, security, data loss) now; high this sprint; medium within 2-3 sprints; low backlog. Weighted factors: business value 40%, user impact 30%, risk and dependencies 15%, effort 15%. Write the reasoning for each factor, not only the score.

## Definition of ready
A story is ready when: persona, action and benefit are clear; criteria are testable and meet the minimum count; the team has estimated it; dependencies are resolved or scheduled; it fits in one sprint.

## Filing into a tracker

1. **Detect the tracker** from the session or the project (GitHub Issues via `gh`, Jira, Linear, other). If none is available, save to a local markdown backlog (for example `backlog/US-001-short-slug.md`) and say so.
2. **Search for duplicates in open and closed items** using the story's keywords (limit to the 10 most relevant). Present matches with title, status, link and similarity, then offer three options: (a) different, create it; (b) duplicate, skip creation; (c) related, create and link. Wait for the user's choice. If the duplicate check fails, say it was skipped and ask before continuing.
3. **Updates to existing items:** show a diff preview (field, old value, new value) before changing anything. Batch writes in groups of at most 10 and keep an operation log (item, action, result).
4. **Create only after explicit approval of the final text.** Report the created item's link, priority and labels, and add the relation if option (c) was chosen.
5. **Rollback note:** every write run ends with how to undo it (close or delete the created items by ID, restore the previous field values from the log). Deleting items or bulk status changes require separate explicit approval.
6. **Verify:** re-fetch the created item and confirm title, body and labels match what was approved; never report success from the create call alone.
7. If the tracker call fails: retry once after a short wait, then save locally, warn, and give the formatted text for manual creation.

## Verification
- Every story has persona, action, benefit, a unique ID and at least 3 criteria that meet the size table.
- No story above 8 points; INVEST table passed for each.
- Each criterion is testable by someone who has not read the discussion.
- Traceability has no orphan goal or story.
- Duplicate search ran (or its skip was stated) and the user approved the final text before any write.

## Pitfalls
- Template sentences with no real persona or benefit ("so that I can work more efficiently").
- Only happy-path criteria; errors and edge cases left to the developer.
- Stories that are tasks in disguise ("build the API"): frame as user value or label as an enabler.
- Splitting by technical layer instead of vertical slices that deliver value.
- Creating tracker items before the duplicate check and approval.
- Putting sprint capacity or commitment decisions here; they belong to the planning skill.

## References
- [references/story-template.md](references/story-template.md): story document template, criteria patterns, example epic breakdown.
