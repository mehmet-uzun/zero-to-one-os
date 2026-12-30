# Convergence mode (blocker ledger)

Optional variant of the review loop for output that attracts endless findings (large plans, specs, long documents). It trades the fresh, context-free reviewer of the default gate for a loop that is guaranteed to terminate. Pick one mode per gate run and say which; the two instructions conflict on purpose: the default gate hides earlier findings from round-2 reviewers (anti-anchoring), this mode hands them the frozen ledger (anti-inflation).

## Blocker eligibility

A finding may BLOCK only if it names one of these categories with concrete evidence (quote, command output, file:line):

| Category | Example |
|---|---|
| Explicit requirement or accepted decision | The goal says "support offline use"; nothing in the work does |
| Existing failing regression | A test that passed on the base now fails |
| Reproducible broken flow | Steps that reach a dead end or wrong result, with the steps written out |
| Concrete security, data-loss or compatibility risk | A named input path that loses or exposes data |
| Conflict with an external API, provider or release contract | Calls an endpoint with a documented-incompatible argument |
| Ideal-state row unmapped or unreachable | A stated outcome for the affected user that no part of the work delivers or proves |

Everything else (speculative durability, crash-recovery or replay concerns, schema or parsing hardening, state-machine extras the agreed scope never required) is recorded as a non-blocking note. Notes become follow-up work, never scope growth of the gated output. A reviewer finding with no category is a note, whatever its severity label.

## Procedure

1. Round 1 runs exactly like the default gate (steps 5-7 of SKILL.md). The host then classifies every finding as blocker (names a category plus evidence) or note, and writes the **blocker ledger**: id, category, evidence, status (open, fixed).
2. The ledger freezes after round 1. Later rounds never rediscover the work from scratch.
3. Fix each accepted blocker with the smallest edit that resolves it. No scope expansion from reviews or fixes.
4. Closure rounds use fresh reviewers (new agents, never the same ones). Brief them with: the frozen ledger, the delta since the last round, and the criteria already approved marked out of scope. They verify only (a) ledger blockers are resolved, (b) fixes introduced no regression, (c) new findings that pass the eligibility table.
5. Approval means no open blocker. An approval whose only remaining items are notes is an approval.
6. Cap: 5 rounds in this mode. On cap exhaustion without approval, stop, list outstanding blockers and ask the user: continue, accept, or adjust. Do not raise the cap on your own.

Everything else (V1-V8 validation, content-hash binding, ASK USER arbitration, reporting) is unchanged. Add `Mode: convergence` and the ledger summary (blockers fixed, notes recorded) to the report.

## When to prefer which mode

| Situation | Mode |
|---|---|
| Short or factual output, reviewers rarely disagree | Default |
| Reviewers keep producing new medium findings each round, later rounds find different things than earlier ones | Convergence |
| Regulated wording where any reader-visible defect matters | Default (convergence would demote taste-level defects to notes) |
