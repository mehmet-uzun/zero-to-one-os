# Grant proposals and responses to reviewers

Both documents follow the same evidence rules as a manuscript: every factual or numeric
statement maps to registered evidence, and nothing that only the authors can supply is
invented.

## Grant proposals

### The call is the controlling document

Record a dated policy record for the funding call, as for a journal (see
`journal_policies.md`): call identifier and URL, access date, deadline, eligibility,
page and character limits, mandatory sections and their order, review criteria and
weights, budget rules, data-management and sharing requirements, and AI-use rules for
applicants.

Build a criteria map before drafting, in the same spirit as reporting coverage:

| Review criterion | Where the proposal answers it | Evidence or record IDs | Status |
|---|---|---|---|
| e.g. significance | Section 1.2 | E004, E011 | addressed |
| e.g. feasibility | Section 3, preliminary data | R002, N014 | missing |

Every criterion is `addressed` with a location, `not_applicable` with a reason, or
`missing`. Missing items go to the authors as questions, not into the text as guesses.

### Structure per aim

For each specific aim, keep these parts distinct:

1. Rationale: the verified context and the gap (evidence IDs).
2. Preliminary data: registered results only (`R` and `N` IDs), labelled with their
   status (published, under review, unpublished internal).
3. Approach: planned methods in the future tense, with sample-size reasoning or power
   analysis only if the authors supplied it.
4. Expected outcomes, potential problems, and alternative strategies.
5. Milestones and timeline.

Never present planned work as done, and never upgrade preliminary results.

### Never generate

- preliminary data, pilot numbers, or figures;
- letters of support, collaborator commitments, or institutional resources;
- budgets, salaries, effort percentages, or cost justifications;
- prior funding, publication lists, or biosketch content;
- data-management or sharing promises the team has not agreed to;
- ethics or regulatory approvals.

Leave `[[TODO: ...]]` markers and list them for the applicant.

### Register

Grant narratives invite anaphora ("We will ... We will ... We will ...") and inflated
stakes. Collapse repeated "We will" sentences into ones that name aims, data, and
deliverables, and keep impact claims bounded by the evidence (see
`scientific_register.md`).

## Responses to reviewers and editors

Reviewer and editorial material is confidential. Do not upload it to an external service
without the required authorization and policy review [SW-S01].

### Workflow

For each comment:

1. Record it with a stable ID (`R1.3` = reviewer 1, comment 3) inside the approved
   boundary.
2. Classify it: editorial, scientific, statistical, policy, or unresolved.
3. Identify affected claims, evidence, methods, results, and displays.
4. Revise the registries before the prose when facts change.
5. Re-run every affected audit.
6. Draft the response: what changed and where.
7. Obtain human approval of both the revision and the response.

Do not comply with a request that would fabricate, hide, overstate, or breach policy. Say
so in the response, with the reason.

### Response matrix

Keep a working table, then render it as the letter:

| ID | Type | Response | Change made | Location (section, page, line) | New or changed IDs | Status |
|---|---|---|---|---|---|---|

### Letter format

- One short thank-you at the start, not one per comment.
- For each comment: the comment (quoted or summarized as the venue prefers), the response,
  and the exact change with its location. Quote the revised text when it is short.
- Disagree with evidence, not adjectives: cite the result, analysis, or source that
  supports the position, and offer what you can change (a clarification, a limitation,
  an added analysis).
- New analyses requested by reviewers enter the registries first, with their status
  (often post hoc or exploratory), and are labelled that way in the paper.
- Use the same terms as the manuscript; do not introduce new names in the letter.

### Conference rebuttals

Rebuttals are short and often forbid new results or links. Check the venue rules, then
prioritize factual misunderstandings and the concerns most likely to change the score.
Answer each reviewer by comment ID. Never promise experiments the authors have not
committed to run.
