---
name: change-necessity-gate
description: "Before building a proposed persistent change (RFC, issue, new field, API, table, module, service, dependency): is it needed, smallest sufficient scope, consumer ledger, STOP/REDUCE/PROCEED verdict. Değişiklik kapısı, aşırı mühendislik."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Change Necessity Gate

Treat a proposed change as a hypothesis about a real system, not a checklist to implement. Decide whether it should exist and how small it can be before designing or building it, and keep the process proportional to the risk.

## When to use

- An RFC, issue, design or feature request proposes a durable addition: a field, event, API, table, store, module, service, dependency, migration or workflow.
- A change feels larger than the problem it claims to solve, or "future flexibility" is the main justification.
- During implementation, review findings keep adding conditions to the same abstraction (scope creep).

## When not to use

- Mechanical edits (rename, formatting, version bump) or explaining existing code.
- A dedicated review of an already complete diff: use a code-review method instead.
- Designing a new system from scratch: use `system-design`; recording the resulting decision: use `architecture-decision-records`.

## Task boundary

- Asked only to assess, review or plan: touch no project file and no external state. Output the verdict.
- Asked to implement (also after an assessment): pass the gates first, then edit, then verify.
- Implementation permission is separate from permission to commit, push, deploy, publish, or update issues and PRs. Ask for each.
- If repository truth matters, read the current target revision and the relevant discussion. Do not rely on a stale checkout, the RFC text alone, or remembered architecture.
- Label every material claim `VERIFIED` (observed in code, test, trace or doc), `INFERENCE` (reasoned, not observed) or `UNKNOWN`. Never turn missing evidence into a confident conclusion.

## Steps

### Gate 1. Ground the problem

1. Trace the current workflow, failure or code path before proposing anything.
2. State the undesirable observable behavior and the outcome or invariant that should replace it.
3. Name who is affected and which decision or action changes for them.
4. Check whether existing code, configuration, documentation or an operating procedure already solves it.
5. List adjacent product paths and workarounds, not only the proposed surface. For each, say precisely which accepted outcome it fails. One missing UI control or code path does not prove "the only option".
6. An absent field, interface or standard is an observation, not a requirement.

`STOP` only on affirmative evidence that no change is needed. If one unverified fact blocks the decision, `NEEDS_EVIDENCE`.

### Gate 2. Consumer ledger

For every proposed durable field, event, API, table, store, module, service or workflow, fill one row:

| Question | Required answer |
|---|---|
| Producer or owner | What creates, updates or owns it? |
| Committed consumer | Which named caller, component, operator or user reads or acts on it now, or in this same accepted slice? |
| Semantic use | What behavior, decision or visible result changes after consumption? |
| Reachable path | Where does production reach the consumption? |
| Absence test | Which verified scenario or accepted outcome fails if it is removed? |

- Accept a consumer only if tied to a verified current need and a committed integration in the same change.
- A roadmap, a possible future evaluator, a generic read/debug API, storage alone or "flexibility" is not a consumer. No consumer means remove or defer.
- A public or externally consumed contract is a compatibility boundary even if no in-repo caller is visible. No visible caller is uncertainty, not proof.
- Tie every abstraction, state machine, option, defensive copy and compatibility path to a current contract or production consumer. Configurability does not justify an unsupported default or format: use current-consumer evidence or prior art, otherwise require an explicit value or defer.

### Gate 3. Smallest sufficient change

Walk this ladder in order and stop at the first rung that fully meets the verified outcome and invariants without pushing disproportionate cost, coupling or risk downstream:

1. No product or code change
2. Documentation, configuration or operating procedure
3. Reuse an existing capability
4. Local behavior fix
5. Extend an existing abstraction
6. New abstraction
7. New subsystem or migration path

- Minimize concepts, states, interfaces, irreversible decisions and maintenance surface, not line count.
- Generalize a local solution only with a second current consumer, a demonstrated variation or a hard boundary.
- Prefer independently reversible slices over a comprehensive rollout.
- "The problem is real; reduce the proposal to this smaller change" is a valid verdict.
- Apply the gates to your own recommendation: a new field, contract, abstraction or validation system needs a named consumer, a check of existing mechanisms and a reason a smaller change fails.
- Reversibility sorts effort. Reversible decisions: decide fast, keep the process light. Only the two or three irreversible ones (data model, public contract, external side effects, vendor lock-in) get deep analysis and a production-like rehearsal.

### Gate 4. Consequence map

Inspect the relevant dimensions, and do not skip one only because the proposal skipped it:

- callers and downstream consumers; API, data, event and UI contracts
- authorization, ownership, privacy, trust boundaries
- persistence, migration, replay, side effects; for replay or retry, separate restored application state from external side effects that cannot be undone
- concurrency, ordering, retries, idempotency, failure recovery
- compatibility, dependencies, performance, deployment, operations
- observability and rollback

Design-hygiene checks while mapping:

- Publish state and notifications only at the commit point of the operation; derive caches, UI echoes and query views from one authoritative source.
- Enforce a decision in the operation that makes it. Hiding it in a schema, prompt, wrapper or listener order is not enforcement if another caller can bypass it.
- Apply byte, token, item and time limits to the complete result including wrappers and metadata; test tiny and exact limits.
- Design a service contract for all current consumers; keep consumer-specific behavior in the consumer.
- A public method with a single internal caller is a smell: pass a private closure instead.
- One asynchronous operation gets one lifecycle owner. Separate readiness, cancel and dispose flags need an independent owner.

Use an `INFERENCE` to request a focused check, not to demand new architecture as if it were proven. An `UNKNOWN` forces `NEEDS_EVIDENCE` only when it blocks a material decision.

Before implementation, require observed evidence for the current-system claims behind the decision and an executable verification plan. A planned check is a plan, not evidence.

### Gate 5. Implement only the justified slice (when authorized)

1. Write the implementation scope contract first, in the existing plan or notes (one paragraph for a local fix; mark unaffected items "n/a"):
   - Required behavior: the smallest user-visible scenario that must work.
   - Compatibility requirements: released behavior or durable boundary that must stay usable.
   - Intentionally unsupported cases: nearby inputs or shapes to reject, and when and how.
   - Supported alternative: an existing wrapper, override, config or lower-level API, or `none`.
2. If the unsupported cases cannot be stated, do not start with a general resolver. Narrow the behavior contract first.
3. Classify the surface: released public API, unreleased branch-local API, internal helper, persisted schema, wire protocol, CLI/config surface, docs only. Released compatibility baseline: the latest release tag, read with `git tag -l 'v*' --sort=-v:refname | head -n1` (after `git fetch --tags` if the remote is allowed; report a local-only tag as potentially stale).
4. A released-version reproducer proves reachability, not support. Treat the exact shape as a compatibility requirement only when covered by public docs, examples, tests or typing, a durable boundary, or concrete reliance. Otherwise record the risk and prefer early rejection plus a supported alternative.
5. Reproduce the baseline first, as a failing behavioral test when executable; otherwise record a reproducible check.
6. Adapt the input to the nearest existing pipeline and one source of truth for schema, validation, identity and invocation. Do not build a parallel one.
7. Deletion test for each new abstraction: keep it if removing it would spread required complexity over several callers; remove it if the complexity itself disappears. A replaceable boundary needs demonstrated variation, ownership or testability, not one hypothetical adapter.
8. Prefer deletion or direct replacement of unreleased code. No speculative compat layers, selectors, shadow systems, canaries or dual stacks unless an irreversible or high-risk transition demands it.
9. Prefer an actionable validation-time error plus an existing alternative over partial emulation. Reject unsupported cases before side effects.
10. Keep unrelated refactors and pre-existing failures out of the patch. Update repository guidance only if architecture, commands or durable conventions really changed.

### Review-feedback gate and complexity reset

When review feedback changes the scope contract or implementation shape, write:

```text
Review checkpoint:
- Root cause and required behavior:
- Compatibility evidence and unsupported cases:
- Source of truth:
- Behavior-space change: narrows / unchanged / widens
- Action: focused patch / complexity reset / reject as unsupported
```

Classify each finding as: required-behavior defect, supported compatibility requirement, another combination of the same dimensions, or unrelated. Widening the behavior space needs new contract evidence.

Run a complexity reset when:

- A second related finding would add another condition, protocol hop, compatibility case or test permutation to the same abstraction.
- The patch interprets a host-language or third-party protocol, or infers representations separately that can drift.
- A narrow requirement needs recursive resolution, cached modes, new state or unrelated subsystem changes.
- Tests enumerate mechanics, or the diff keeps growing while the required scenario stays small.

Reset procedure:

1. Stop editing and freeze the current revision.
2. Group findings by root cause; re-read the original requirement, the scope contract and the supported boundaries.
3. Draft a finding-derived reset spec from those inputs only (not from accumulated review explanations or branch-local machinery).
4. Audit the spec against every affected entry point and the nearest supported paths, revise, then freeze it.
5. Compare the full diff to the merge base or latest release tag. Map each abstraction, branch and test to `retain`, `replace` or `delete`.
6. Delete unmapped machinery, narrow the contract, reject unsupported cases before side effects.
7. Rebuild tests around required behavior, supported compatibility, cross-entry-point consistency and one representative case per unsupported category.
8. Judge later findings against the frozen spec; revising it needs explicit new evidence.

```text
Finding-derived reset spec:
- Original required outcome:
- Supported release or durable boundaries:
- Grouped findings and common root cause:
- Invariants across affected entry points:
- Allowed states and behavior:
- Rejected states, failure timing, side-effect boundary:
- Trusted and untrusted boundaries:
- Single sources of truth:
- Persistence, resume, cleanup, lifecycle semantics:
- Non-goals and supported alternatives:
- Representative test categories:
- Diff reset: retain / replace / delete:
```

Do not wait for a reviewer to ask for a reset when the signals are already present.

### Gate 6. Prove the result

1. Map each important result claim to observed evidence: test, contract check, static analysis, runtime trace, benchmark or reproducible manual check. The agent's own summary is not proof.
2. Verify negative boundaries and failure behavior, not only the happy path.
3. Scale verification to risk: focused regression for local reversible changes; targeted integration and adversarial checks for contract, persistence, security, concurrency, replay or cross-component changes; production-like rehearsal plus executable containment or rollback for irreversible or high-risk external side effects.
4. Effectiveness check before handoff; any "no" means revise the design:
   - Can the required behavior be described without naming internal helper types?
   - Does it reuse the nearest existing pipeline instead of a parallel interpretation?
   - Does every new abstraction and branch map to the scope contract or a verified risk?
   - Does each new boundary correspond to demonstrated variation, ownership or testability?
   - Are unsupported neighbors rejected before side effects, with an alternative named?
   - Do tests hit the highest stable caller boundary, with expected values independent of the implementation logic?
   - Did the latest revision shrink or preserve the behavior space rather than widen it without evidence?
5. State what remains unverified and how that affects the verdict.

## Verdicts

| Verdict | Meaning |
|---|---|
| `STOP` | Evidence shows no change is needed, or an existing capability already achieves the outcome. |
| `REDUCE` | Problem is real; scope or abstraction exceeds the evidence. Give the smaller change. |
| `REVISE` | Problem and rough scope are justified, but a correctness, contract or failure-semantics defect must change first. |
| `PROCEED` | Problem, consumers, minimum solution, consequences and proportional verification are established. |
| `NEEDS_EVIDENCE` | A decision would be a guess until a named fact, code path, incident or consumer is verified. |

- Pick the verdict from the condition blocking the earliest gate: affirmative no-change evidence is `STOP`; a decision-blocking unknown is `NEEDS_EVIDENCE`; real problem with unsupported scope or no committed consumer is `REDUCE`; a confirmed defect is `REVISE`; `PROCEED` only when no gate is blocked.
- With several applicable conditions, give one primary verdict and list the other required changes. Do not invent compound statuses.
- A verdict never expands authorization.

## Verification

The output is complete when:

1. Each non-trivial claim carries `VERIFIED` / `INFERENCE` / `UNKNOWN`.
2. Every proposed addition has a consumer-ledger row or is marked removed or deferred.
3. One primary verdict is stated with the smallest sufficient change.
4. If implemented: scope contract written first, failing baseline test, observed passing evidence, and a separate list of remaining uncertainty.

## Output shape

Simple change, report only: (1) problem and desired behavior, (2) named semantic consumer, (3) smallest sufficient change, (4) observed evidence and, before implementation, the verification plan, (5) verdict.

Cross-boundary change or RFC, add: verified current-system facts, existing alternatives and why they fail the outcome, consumer ledger, affected contracts and side effects, rejected or deferred scope with reasons, failure, observation and rollback strategy.

## Pitfalls

- Ceremony: long documents or exhaustive matrices for a small change. The gate itself must not become overengineering.
- Treating "no caller found" as "no consumer exists" for a public contract.
- Accepting a future roadmap item as the consumer.
- Rejecting a real problem because the proposed solution is oversized: reduce, do not stop.
- Resuming incremental patching after a reset spec is frozen just because the new finding is locally fixable.
- Using a verdict as permission to commit, push or deploy.
