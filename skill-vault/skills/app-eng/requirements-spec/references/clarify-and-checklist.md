# Clarify mode and requirements-quality checklist

## Clarify an existing spec

Goal: reduce ambiguity and missing decisions in a spec the user already has, and record the answers in the spec itself. Do this before planning; if the user skips it (exploratory spike), warn that downstream rework risk rises.

### 1. Scan with the taxonomy

Mark each category Clear, Partial or Missing. Keep the map internal unless no question will be asked.

| Category | Look for |
|---|---|
| Functional scope | Core goals, success criteria, explicit out-of-scope, role differences |
| Domain and data | Entities, attributes, relationships, identity and uniqueness, lifecycle and states, volume assumptions |
| Interaction and UX | Critical journeys, error, empty and loading states, accessibility, localization |
| Non-functional | Latency and throughput, scalability limits, reliability and recovery, observability, security and privacy, compliance |
| Integration | External services and their failure modes, import/export formats, protocol and versioning |
| Edge cases | Negative scenarios, rate limits, conflict resolution such as concurrent edits |
| Constraints and tradeoffs | Technical constraints, rejected alternatives |
| Terminology | Canonical terms, deprecated synonyms |
| Completion signals | Testable AC, measurable definition of done |
| Placeholders | TODO markers, unresolved decisions, vague adjectives with no number |

A Partial or Missing category becomes a candidate question unless answering it would not change implementation or validation, or it concerns implementation method, tech-stack comparison or task breakdown (defer those to planning).

### 2. Ask at most 5 questions, one at a time

- Rank by impact times uncertainty; cover the highest-impact unresolved category first. Do not ask two low-impact questions while a security posture question is open.
- Each question is answerable by a 2-5 option choice or a short phrase (at most 5 words).
- The question line is a full interrogative ending with `?`. Never use a topic label or requirement id as the question. After it, one plain sentence on why it matters.
- Always give a recommended option (with 1-2 sentences of reasoning) before the option table. For short-answer questions give a suggested answer. "yes" or "recommended" accepts it.
- Never reveal future queued questions. Stop at 5, when the user says done, or when nothing material is left.

### 3. Integrate after each accepted answer

- Create `## Clarifications` with a `### Session YYYY-MM-DD` heading on first use and add `- Q: ... -> A: ...`.
- Apply the answer to the right section at once: functional ambiguity to the requirements, actor differences to the stories or actors, data shape to the data model, non-functional detail to a measurable criterion, edge case to the edge-case list, terminology to every occurrence (note the old term once as "formerly").
- Replace the ambiguous or contradicted statement; leave no obsolete text. Do not reorder unrelated sections.
- Save after each integration so context loss costs at most one answer.

### 4. Validate and report

One bullet per accepted answer; at most 5 asked; no vague placeholder the answer was meant to resolve; no contradiction left; consistent terminology. Report: questions asked, sections touched, quality checklist before/after counts (for example 12/16 to 15/16), a coverage table with Resolved, Deferred, Clear or Outstanding per category, and the suggested next step. If the quota ended with high-impact categories unresolved, list them as Deferred with the reason.

## Requirements-quality checklist ("unit tests for the English")

Each item evaluates what is written, not whether an implementation works. Dimensions: completeness, clarity, consistency, measurability, coverage (plus dependencies, assumptions, ambiguities and conflicts).

Write items like:
- Are error-handling requirements defined for every failure mode of the external API? [Completeness, Gap]
- Is "fast loading" quantified with a threshold and measurement conditions? [Clarity, REQ-004]
- Do the two navigation requirements agree on the back-button behavior? [Consistency, REQ-010 vs REQ-012]
- Can "balanced layout" be objectively verified? [Measurability, REQ-002]
- Are zero-state requirements defined when the list is empty? [Coverage, Edge case]
- Is the assumption of an always-available upstream service validated? [Assumption]

Prohibited items: anything starting with "Verify", "Test", "Confirm" or "Check" plus a behavior; "works properly", "displays correctly"; click, navigate, render or execute steps; test plans or QA procedures; framework or API detail.

Rules:
- At least 80 percent of items trace to a spec section or carry a marker: `[Gap]`, `[Ambiguity]`, `[Conflict]`, `[Assumption]`.
- Number items `CHK001...` globally; append to an existing checklist file, never rewrite it.
- Newly generated items stay unchecked: `[x]` means a reviewer judged the requirement quality satisfied, not that work is done.
- Merge near-duplicates; above about 40 candidates keep the highest risk and impact; more than 5 low-impact edge cases become one item.
- Group by: completeness, clarity, consistency, acceptance criteria quality, scenario coverage, edge cases, non-functional requirements, dependencies and assumptions, ambiguities and conflicts.
- Use a short domain filename (`ux.md`, `api.md`, `security.md`) when saving.

## Built-in spec-quality gate (run after writing or clarifying)

- Content: no implementation details; focused on user value; mandatory sections complete.
- Completeness: no open question markers; requirements testable and unambiguous; success criteria measurable and technology-agnostic; acceptance scenarios and edge cases defined; scope bounded; dependencies and assumptions listed.
- Readiness: every requirement has an AC; primary flows covered; outcomes match success criteria; no implementation leakage.

Success criteria examples: good "95 percent of searches return results in under 1 second", "users complete checkout in under 3 minutes"; bad "Redis hit rate above 80 percent", "API p95 under 200 ms" (technology-specific, restate as a user-facing outcome).

Reasonable defaults you should not ask about: data retention (industry practice for the domain), performance targets (standard expectations unless stated), error handling (friendly message with fallback), authentication (standard session or OAuth for web apps), integration style (what the project already uses). Record them under Assumptions.
