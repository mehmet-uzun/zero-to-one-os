# Visual mode: screenshots and designs to feature list

Use when the input is images (screenshots, mockups, exported design frames) instead of code. Core principle: describe WHAT must be built (features, interactions, data, rules), never HOW (no tech stack, no component or library names).

## Pipeline

| Phase | Who | Output |
|---|---|---|
| 0. Scope | You, with the user | Which screens, which product, purpose (competitor analysis vs internal planning), single screen vs whole app |
| 1. Collect | You | List of image paths, grouped by product and flow; note any context the user gave |
| 2. Parallel analysis | Three subagents per image, launched in ONE message | UI, interaction and business JSON (prompts in `subagent-prompts.md`) |
| 3. Synthesis | One subagent | Deduplicated module, feature, subtask list |
| 4. Completeness review | One subagent | Corrections checked against the original images |
| 5. Output | You | Dated plan file `docs/plans/YYYY-MM-DD-<product>-features.md` plus short summary |

## Scope questions (ask first if not given)

1. Which images, and which product or app are they from?
2. Single screen, a flow, or the whole application?
3. Competitor analysis (highlight unique features and gaps) or internal planning (inventory only)?

## Phase 2 rules

- One image per subagent triple; for many images, batch (for example 5 images, 15 subagents at most per message) and keep going until all are covered.
- Each subagent reads the image itself, returns JSON only, and marks anything it cannot see as unknown rather than guessing.
- UI analyzer: components, layout regions, design patterns, visible text and labels exactly as shown.
- Interaction analyzer and business analyzer: schemas in `subagent-prompts.md`.

## Phase 3 synthesis

- Cross-reference the three analyses: match UI components to business functions, link interactions to features.
- Deduplicate across all screens; the same feature seen on three screens is one feature with three entry points.
- Hierarchy: module, feature, subtask. Order by logical implementation sequence and note dependencies.
- Flag gaps between analyses (a button with no matching business function, an entity with no screen to create it) as `[TBC]` instead of inventing the missing half.
- Tasks use `- [ ]` checkboxes, describe what to build, contain no technology references, and carry acceptance criteria only where the image makes them clear.

## Phase 4 completeness review

Compare the task list to the original images: missing visible features, tasks that name a technology, vague tasks that cannot be verified, duplicated items. Return corrections, then apply them.

## Output format

```markdown
# <Product> Feature Inventory
## Project Overview
<one paragraph: what the product is and its core value>
---
## Task Breakdown
### 1. <Module>
#### <Feature>
- [ ] <what to implement>
  - [ ] <subtask>
---
## Feature Summary
- Modules: X, Features: Y, Tasks: Z
## Implementation Notes
<dependencies, complexity, suggested order, [TBC] items>
```

## Limits

Screenshots show one state. Hidden states (empty, error, permission-restricted, loading) are not visible: list them under `[TBC]` rather than assuming. Never claim a rule exists server-side from a screenshot alone.
