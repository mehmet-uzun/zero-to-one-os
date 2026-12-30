---
name: test-case-design
description: "Derive test cases from a requirement, story or acceptance criteria, then run the acceptance pass. Edge cases, boundary values, exploratory testing, QA plan. Kriterden test vakası çıkar, sınır değer, kenar durum, regresyon süiti."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Test case design

Turn a requirement, user story or change into test cases and acceptance criteria a reviewer can run and judge pass or fail without asking the author. TDD owns the red-green loop; this skill owns the question "what do we test".

## When to use

- A requirement, story or change needs test cases, acceptance criteria or a QA plan.
- A change touching user-visible behavior is heading to review and needs a validation pass.
- A release candidate needs a smoke or regression suite chosen.
- Writing the case list before a TDD cycle, or auditing the cases of an existing suite against a requirement.

## When not to use

- Unit-test-only change (utility refactor, internal rename): criteria are churn.
- Writing the failing test and implementing it: `test-driven-development`.
- Language runner, mock and fixture idioms: `test-stack-patterns`.
- Finding what is untested in existing code: `test-gap-analysis`.

## Steps

1. **Derive from the requirement, not from the code.** Cases written from the implementation confirm the implementation. Read the requirement, the existing test patterns (reference them as `file:line`) and then the code.
2. **Write acceptance criteria** as single, independently verifiable statements:
   `Given <starting state>, when <one action>, then <observable outcome>.`
   One `when` and one `then` per criterion; split anything that combines several. Number them (AC-1, AC-2) so tests and results trace back.
3. **Cover the eight mandatory headings.** For each, write cases or `N/A: <reason>`; never omit silently.
   1. Golden path: the most common successful flow end to end.
   2. Empty and minimum states: zero items, one item, missing optional inputs.
   3. Boundary inputs: use the matrix in [edge-case-catalog](references/edge-case-catalog.md) (min-1, min, max, max+1, unicode, long strings).
   4. Error states: network failure, permission denied, validation failure, conflict (409), not found (404).
   5. Concurrency and ordering: two actors at once, race with background jobs, refresh during mutation.
   6. Performance envelope: the largest realistic input without hangs or timeouts.
   7. Backward compatibility: existing data, URLs and stored preferences keep working.
   8. Telemetry and audit: events, logs or activity entries the change must emit.
4. **Add challenge cases that try to break it:** unexpected input (null, undefined, empty string, empty list, `{}`, 0, -1, NaN, Infinity), malformed data (`{data: null}` instead of `[]`, extra fields, wrong date format, numbers as strings), "what must NOT happen" (another user's data untouched, read-only user cannot mutate, XSS payload sanitized), rapid or concurrent actions (double-click submit, unmount mid-request). Details in [edge-case-catalog](references/edge-case-catalog.md).
5. **Assert outcomes that survive change.** A form or save test checks more than the success response: read the form back or query the store to confirm the values were persisted. Never assert a translated or localized string literally (use the key, the id or a locale-independent value), so wording changes do not break tests.
   For HTTP endpoints add the auth, validation and error-code matrices from [api-matrices](references/api-matrices.md).
6. **Prioritize** by probability times impact (see [exploratory-and-regression](references/exploratory-and-regression.md)); mark must-pass criteria apart from nice-to-have.
7. **Write each case as a card:** id (linked to AC number), category (unit, integration, e2e, manual), setup, steps, expected assertion, priority, and the existing pattern it follows (`file:line`). In test names or descriptions keep the AC number (`# AC-3: account locks after 5 failed attempts`).
8. **Pick the regression suite** (smoke, targeted, full, sanity) for the change, see [exploratory-and-regression](references/exploratory-and-regression.md).
9. **Optionally run the acceptance pass** (below).

Ambiguous criteria, boundary values that need domain knowledge, security-critical logic, or unclear external dependencies: stop and ask instead of guessing. More than about 50 cases: present a summary and ask which areas to prioritize.

## Acceptance pass

Run it against the running system, ideally as a separate subagent when independence matters. The verifier does not edit production code, does not make architecture decisions and does not change requirements; requirement gaps go to the human.

- Evidence per criterion: screenshot or clip for UI, copied console or network output for API, log or activity row for telemetry, timing measurement for performance. "Looks good" without evidence is not a pass; reject it.
- A criterion added mid-pass restarts the pass; partial coverage hides regressions.
- A failing criterion blocks acceptance unless the owner waives it with a tracked follow-up. "Known issue" without a linked follow-up is not a waiver.
- Severity: Critical (down, data loss, security) and High (major criterion fails) block; Medium (partially works, edge case fails) blocks until fixed; Low (cosmetic) is logged and does not block.
- After two fix iterations, escalate to a human instead of looping again.
- Hand back three sections: **Pass** (criterion plus one-line evidence), **Fail** (criterion plus exact reproduction), **Blocked** (criterion plus why it could not run).

## Verification

- Every criterion is one given/when/then with one action and one observable outcome.
- All eight headings are present, each with cases or `N/A: reason`.
- Boundary matrix and challenge cases exist; error and boundary cases are present, not only the happy path.
- Cases come from the requirement; each traces to an AC number.
- Acceptance pass: every criterion has evidence or is listed Blocked.

## Pitfalls

- Acceptance phrased as a test plan ("write a Cypress test for X"): acceptance is what is true after shipping, tests are how you check it.
- Criteria that inspect implementation (selectors, query plans) instead of observable behavior.
- Long checklists with no priority.
- Happy paths only; most bugs live in error and boundary paths.
- Hardcoded ids and shared state between cases; use factories and independent setup.
- Reports that say "passed" with no evidence.
- Success-response-only form tests that never check what was stored; assertions on translated text.
- Mixing cleanup or style improvements into the same commit as the change under test: keep them in a separate commit so the behavior diff stays reviewable.

## References

- [references/edge-case-catalog.md](references/edge-case-catalog.md): mandatory edge cases, boundary matrix, challenge categories
- [references/api-matrices.md](references/api-matrices.md): auth, validation, error-code, pagination matrices and route discovery
- [references/exploratory-and-regression.md](references/exploratory-and-regression.md): checking vs testing, exploration sessions, heuristics, priority matrix, regression suites
