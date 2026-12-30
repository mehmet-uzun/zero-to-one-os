---
name: requirements-spec
description: "Write or clarify testable requirements and acceptance criteria (EARS), mine a behavior spec from code, or keep a living spec current with change deltas. Spec yaz, kabul kriterleri yaz, gereksinimleri netleştir, koddan spec çıkar, yaşayan spec ve değişiklik deltası."
metadata:
  source: "z2o-vault:core-skills"
  runtime: "antigravity"
---

# Requirements spec

Turn an ambiguous or high-impact change into scoped, observable requirements and acceptance criteria (AC), with depth proportional to risk. Four modes: write (default), clarify an existing spec, mine a behavior spec from existing code, change a living spec through a delta.

## When to use

- A feature, migration, integration or security/data change whose expected outcome is not yet observable or testable.
- A handoff artifact is needed so another agent or team can build without inventing requirements.
- A pasted PRD, issue or draft has vague, untestable or silent-assumption requirements: clarify mode.
- A brownfield module has no spec and its current behavior must be written down: mine mode (see [references/mine-from-code.md](references/mine-from-code.md)).
- A shipped capability has a living spec (`docs/specs/<capability>/spec.md`) and its behavior is about to change: change mode (see [references/change-mode.md](references/change-mode.md)).

## When not to use

- Trivial edits, one-line fixes, active debugging, code review, or a request whose acceptance conditions are already clear (not when brainstorm-to-design's architectural path hands off to this skill).
- Turning an approved spec into tasks: use `implementation-plan`.
- Auditing a finished spec for holes and drift without rewriting it: use the `spec-auditor` recipe.
- Test cases written from existing criteria: that is test design, not spec writing.
- Given/When/Then user stories for a backlog: keep those in the story or ticket tool; this skill writes engineering criteria.

## Operating rules

1. Inspect repository, docs, schemas, issues and test setup before asking for any technical fact that can be discovered locally.
2. Separate two kinds of context. Technical facts (how the system behaves today, conventions, contracts) come from the repository. Product and business constraints (business rules, compliance and regulatory duties, contractual SLAs, pricing, data retention, priorities, target users) never come from code or naming. Record them only when the user or an authoritative artifact (PRD, contract, policy) states them; otherwise list them as assumptions to confirm.
3. Ask only questions whose answer is required, cannot be inferred, and changes scope or behavior. Maximum 3 blocking questions per round (priority: scope, then security/privacy, then UX, then technical). Fill the rest with reasonable defaults and write them under Assumptions.
4. A decision blocks progress only when it risks security exposure, data loss, an irreversible migration, a contract/API break or meaningful cost. Anything else is recorded and the work continues.
5. Do not write a spec file, branch or commit unless asked or the repository workflow requires it. Default output is in the conversation. When a file is wanted and no path is mandated, use `docs/specs/<id>/requirements.md`; a living spec for a shipped capability is `docs/specs/<capability>/spec.md` and its changes go under `changes/<id>/`. The architectural path of brainstorm-to-design requires the file `docs/specs/<id>/requirements.md`, without an approval stop.
6. Never put secrets, tokens, personal data or production payloads in criteria or examples; use redacted or synthetic values.
7. Never schedule destructive tests, migrations, load tests, paid calls or production probes without explicit authorization and a named safe environment.
8. Automated tests are evidence, not truth. Allow manual UX, accessibility, security, legal or operational verification where automation cannot establish the outcome.

## Steps

1. **Establish goal and risk.** Capture the observable outcome, affected actors, main failure consequence and only the risk dimensions that apply (security/privacy, persistent data, compatibility/API, migration, external dependencies, cost, concurrency, performance, accessibility).
2. **Choose depth.**
   - Quick Capture: clear, low or moderate risk. Goal, in/out of scope, assumptions, 3-7 AC, blocking questions if any. Do not hold implementation for approval.
   - Full Brief: ambiguous, cross-system, security, data, migration, compliance or high-cost work, or an explicit handoff. Use the template in [references/templates.md](references/templates.md).
3. **Discover context.** Read only what is needed: related files and interfaces, API contracts, schemas, migration history, existing verification commands. Keep Discovered facts apart from Product/business constraints and Assumptions.
4. **Define scope.** One-sentence goal (an outcome, not an implementation choice), In scope, Out of scope (mandatory, name the tempting adjacent work), Assumptions, Blocking decisions.
5. **Write requirements.** `REQ-001...` each atomic and testable, using RFC 2119 words (MUST, MUST NOT, SHOULD, MAY) with their exact meaning. Optional user-story line above the requirement: "As a <actor> I want <capability> so that <outcome>".
6. **Write AC.** `AC-001...`, each linked to at least one REQ id, in EARS form (see below) with: scenario, trigger, expected, must not (when meaningful), verification, environment/safety (when risky), priority. Ban "correctly", "securely", "fast", "intuitive", "robust", "works well" unless replaced by evidence or explicitly marked as human judgment.
7. **Cover only relevant boundaries** using the table below; skip categories that do not apply.
8. **Ask and settle.** Surface at most 3 blocking questions, each with 2-4 options, a recommended option and the consequence of each, all in one round. Replace each open marker with the answer, then re-check.
9. **Self-check** against the quality list below; revise up to 3 passes, then report what still fails.
10. **Hand off.** Present the brief, ask for decisions only on listed blockers, and pass REQ/AC ids to `implementation-plan`. For a clear implementation request with no blocker, show a compact criteria summary and continue working.

## EARS patterns for AC statements

| Pattern | Form |
|---|---|
| Event | WHEN <event> THEN the <system> SHALL <response> |
| State | WHILE <state> the <system> SHALL <response> |
| Conditional | IF <precondition> THEN the <system> SHALL <response> |
| Unwanted behavior | IF <fault or bad input> THEN the <system> SHALL <safe response> and SHALL NOT <side effect> |
| Always | The <system> SHALL <invariant> |

Example:

```
AC-003 (REQ-002): Export rejects rows outside the caller's tenant
- Statement: WHEN an authenticated user exports a filtered view THEN the system SHALL include only rows of that user's tenant.
- Scenario: user in tenant A, view contains matching rows of tenant B
- Trigger: click "Export CSV"
- Expected: file contains zero tenant-B rows, header is [id, name, created_at]
- Must not: leak internal fields or other tenants' row counts
- Verification: automated integration test with two seeded tenants
- Priority: Required
```

## Boundaries to consider (include only the ones that apply)

| Category | Include when | Typical evidence |
|---|---|---|
| Happy path | New or changed visible behavior | Successful flow or state transition |
| Validation | Input is accepted | Malformed or boundary value rejected, no mutation |
| Authorization/privacy | Data or actions have access limits | Denied access, no sensitive disclosure |
| Persistence/migration | Stored data or schema changes | Backward read, migration, rollback or backup behavior |
| Compatibility | Public API, file, event or client may break | Existing contract fixture still valid |
| Failure recovery | Network, service or async failure exists | No partial state, clear retry or degraded behavior |
| Idempotency/concurrency | Repeats or simultaneous writes plausible | No duplicate side effect, valid final state |
| Performance | A user or service threshold matters | Stated measurement conditions and threshold |
| UX/accessibility | A person interacts with the result | Keyboard, feedback, error recovery, manual review |

## Modes

- **Clarify an existing spec:** do not restart discovery. Scan with the taxonomy in [references/clarify-and-checklist.md](references/clarify-and-checklist.md), ask at most 5 questions one at a time with a recommended option, write each accepted answer straight into the matching section and a dated Clarifications entry, delete the contradicted old text, and report the before/after quality score.
- **Requirements-quality checklist:** a "unit test for the English": each item asks whether the requirement is complete, clear, consistent, measurable or covered. Never "verify the page displays X". Detail in the same reference.
- **Mine from code:** extract only Requirement and Invariant blocks from existing behavior. Mined behavior is a discovered fact, not a business requirement. Detail in [references/mine-from-code.md](references/mine-from-code.md).
- **Change a living spec:** `docs/specs/<capability>/spec.md` is the source of truth for current behavior. Write each change as `docs/specs/<capability>/changes/<id>/proposal.md` and `delta.md` with ADDED, MODIFIED (full new block) and REMOVED (with `Reason:`) requirements, check it against the spec, and archive it into `changes/archive/<id>/` after merge, which updates spec.md. Never edit spec.md by hand for a behavior change. Pattern from OpenSpec (MIT), pattern only. Detail in [references/change-mode.md](references/change-mode.md).
- **Revision protocol:** when an AC cannot be met because of an architectural, platform or external constraint found during implementation, never drop or silently work around it. Mark it `[revised]`, state the constraint, adjust scope or verification, bump the revision number, and re-present only the changed criteria. Require explicit confirmation only when the revision touches a blocking decision or materially weakens safety or correctness.

## Quality list (run before returning)

- Every required AC has a scenario, an observable expected result and a named verification method, and links to a REQ id.
- Every REQ is covered by at least one AC; no AC is orphaned.
- No vague term survives without evidence or a human-judgment mark; no implementation detail leaks into requirements or success criteria (success criteria are measurable and technology-agnostic).
- Scope has explicit out-of-scope items; Assumptions and Dependencies are listed.
- Business constraints are marked supplied or assumed, never inferred from code.
- Blocking decisions are only the safety/correctness kind, at most 3.
- Risk handling is stated where a category applies and omitted where it does not.
- No secret or production-sensitive value appears anywhere.

## Verification

- Run the optional structural checker on a written spec: `python3 scripts/spec_check.py --file docs/specs/<id>/requirements.md`. Exit 0 means every AC has required fields, unique ids, a REQ link and no banned vague words; 1 means warnings; 2 means structural errors. `--json` gives machine output.
- Change mode: `python3 scripts/spec_check.py --change docs/specs/<capability>/changes/<id>` validates the delta against spec.md and checks the applied result; exit 2 when it ADDs an existing id, MODIFIEs or REMOVEs a missing one, or leaves an invalid spec. `--capability docs/specs/<capability>` also flags two pending changes that touch the same requirement. `--archive` (after merge) writes spec.md and moves the change to `changes/archive/<id>/`; it writes nothing on exit 2.
- Without a file, walk the quality list above and state the result per item.

## Pitfalls

- Copying a business rule (tier limit, retention period) out of code into Discovered facts.
- Asking generic questions about risks that do not apply, or asking what the repository already answers.
- Requiring approval for every change: depth follows risk, not ceremony.
- Criteria that restate the implementation ("uses Redis") instead of an outcome.
- Mining a whole monorepo at once; mine one capability at a time.
- Compound requirements that hide two behaviors in one sentence. Splitting is wrong only when the conjunction is a single action.

## Requirements

`python3` (standard library only) for the optional checker. No network, no paid service.

## References

- [references/templates.md](references/templates.md): Quick Capture and Full Brief templates, escalation and question formats.
- [references/clarify-and-checklist.md](references/clarify-and-checklist.md): ambiguity taxonomy, clarification loop, requirements-quality checklist.
- [references/mine-from-code.md](references/mine-from-code.md): behavior mining protocol and output format.
- [references/change-mode.md](references/change-mode.md): living spec layout, delta format, propose, check, archive cycle, red conditions.
