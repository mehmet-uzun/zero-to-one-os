# Phase: brief

Synthesize everything in `analysis/<system>/` into the Modernization Brief: the single document a steering committee approves and engineering executes. Arguments: `<system> [target-stack]` (blank: the target in `INTENT.md`, else recommend one from the assessment; never override an intent with a guess).

## Inputs

Read `ASSESSMENT.md` and `topology.json` (and the `.mmd` files beside it) first, and `BUSINESS_RULES.md` unless this is a same-technology uplift (an uplift keeps the code, so its behavior contract is the recorded baseline and `rules` can wait). Missing required file: say so and stop; they come from assess, map and rules. Conditional inputs:
- `RULE_REVIEWS.json` / `.md` (from review): never put a rule marked `wrong` or `discuss` in the behavior contract as settled; list each in section 7 as an open question with the reviewer's note and block the phase covering its module on it. A `confirmed` rule counts as confirmed by a person.
- `INTENT.md`: the objective of this plan. Its goal decides each phase's build phase: newer version of the same technology means `uplift`, rewrite in another technology `transform`, rebuild on a new architecture `reimagine`. Without it the assessment's pattern decides.
- `PREFLIGHT.md`: holds the human answers (scope, local build and test, bespoke build infrastructure, prior attempts, off limits) and the scope boundary (slice of a larger codebase, who depends on code inside). Both constrain this plan more than anything derivable from source. Never override a human answer with a guess.
- `DELTA_CATALOG.md`, required when the target is a newer version of the same stack: an uplift's phase order is decided by its version deltas, above all by whether the existing tests can run on the target runtime. If missing, produce it first (phase `uplift` through its delta step, or the version-delta-analyst role) and wait for its result; never write the brief before the catalog exists and never guess deltas.

Staleness: an input newer than an existing `MODERNIZATION_BRIEF.md` justifies regenerating; a brief newer than every input that is re-run anyway: ask what changed. Note input timestamps in the header.

## The brief: `analysis/<system>/MODERNIZATION_BRIEF.md`

**1. Objective.** One paragraph: from what, to what, why now.

**2. Target architecture.** Mermaid C4 Container diagram of the end state naming every service, data store and integration; a table mapping each legacy component to its target component(s).

**3. Phased sequence.** 3 to 6 phases ordered by strangler fig for a cross-stack rewrite (lowest risk and fewest dependencies first) or build-graph leaf-first for an uplift (libraries before apps). Three uplift overrides decide whether the plan works; the uplift phase re-applies them and the two must never disagree:
1. The test harness is a prerequisite, not a leaf: if the catalog shows the test framework or runner does not support the target (old NUnit or MSTest on modern .NET, JUnit 4 without the vintage engine, `nose` on Python 3), migrating it is Phase 1 by itself.
2. A dependency delta every consumer shares forces a coordinated cut (ORM major version, `javax` to `jakarta`): its own cross-cutting phase.
3. A shared node with consumers outside the scope (preflight boundary) needs an explicit decision in the phase that touches it: keep it buildable for old and new consumers (multi-targeting, publishing both), widen the scope, or schedule the break. Never migrate it in place silently.

Write every phase in exactly this shape (build phases and the report read it):

```
#### Phase N: <name>
Command: legacy-modernization transform | uplift | reimagine      (exactly one)
Modules: <module ids exactly as in topology.json, comma separated>
Scale: S | M | L | XL
Risk: <level>; <top 2 risks and mitigations>
Entry criteria:
- [ ] <a condition that can be checked>
Exit criteria:
- [ ] <a condition that can be checked>
```

- `transform` is a cross-stack module rewrite, `reimagine` a greenfield rebuild, `uplift` a same-stack version bump.
- Scale is a T-shirt size anchored to the phase's share of the assessment's complexity index. It ranks phases against each other and is not a duration: state no person-months, weeks, dates or delivery estimate.
- Criteria are conditions, never states. "All P0 rules in Phase 1 proven equivalent" is a criterion, "P0 rules proven" is a claim. Entry criteria are checkable preconditions ("baseline recorded in `analysis/<system>/BASELINE.md`", "pilot playbook approved"). Build phases treat them as binding and may tick a box or add a note but never reword a criterion: a proposed change goes on a `Proposed revision:` line for the approver. Tell the approver they steer execution by editing this file: an edited criterion is honored, a chat message is not.
- Add to the exit criteria of every migration phase: the legacy path of each migrated slice is no longer receiving traffic or running; a slice that is migrated while the old path still runs is not done.
- Draw the phases as a Mermaid `flowchart LR` of sequence and dependencies, never a `gantt` (that encodes durations this plan does not claim).
- Phase 1 is a pilot and the brief is a hypothesis. When a phase's units share one recipe, name one representative unit as its first slice in the entry criteria. State in section 3 that what the pilot surfaces (a missed delta, a prerequisite that reorders phases, an environment fact nobody wrote down) is expected to revise the brief and that regenerating it after the pilot is the normal path; legacy systems hide surprises in the build and the runtime, not the source.
- Optional rollout note for phases that replace a live component behind a router or flag: shift traffic gradually (for example 5%, 25%, 50%, 100%) with automatic rollback triggers (error rate, latency against the baseline, data-integrity or business-metric degradation), and remove the old path only after it has had zero traffic for an agreed period. Shadow (parallel) traffic comparison is limited to read-only or idempotent operations, or the new system's side effects must be isolated: duplicating a mutating transaction such as a payment can execute it twice. Agree the data-sync strategy (dual-write consistency checks, drift detection) before migration code is written.

**4. Business walkthroughs.** For each persona flow in `topology.json` (`flows`), a short table: persona, what happens in business language, which legacy modules implement it, which phase replaces each. This is the section non-technical approvers read. With no flows, derive 2 to 3 from the entry points and mark them as needing SME confirmation.

**5. Behavior contract.** The P0 rules from `BUSINESS_RULES.md` that must be proven equivalent before any phase ships: they become the regression suite. Flag any P0 rule below High confidence as a blocker needing SME confirmation before its phase starts. For an uplift with no rules file the contract is the baseline: `analysis/<system>/BASELINE.md` and the result files it points to, which the new version must reproduce.

**6. Validation strategy.** Per phase, which combination applies: characterization tests, contract tests, dual-execution diff, property-based tests, manual UAT.

**7. Open questions.** Everything needing a human decision before Phase 1, each a checkbox the approver ticks.

**8. Approval block.**

```
Approved by: ________________  Date: __________
Approval covers: Phase 1 only | Full plan
```

## Finish

Refresh the report (`python3 <kit>/scripts/build_report.py <system>`). Present a summary and stop: write nothing further until the user explicitly approves (plan mode when available). "No objection" is not approval. After approval the next step is Phase 1's build phase.
