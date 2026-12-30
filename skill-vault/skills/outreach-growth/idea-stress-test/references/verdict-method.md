# Verdict method: five scores become one call

A mean treats all dimensions as interchangeable and lets strengths hide a fatal weakness. An idea scoring Champion 9 and Customer 2 averages to a respectable 6, yet "nobody will pay" is not offset by "the upside is huge". Two principles override the mean: some attributes are non-compensatory (a low value disqualifies regardless of the rest), and the weakest link dominates (demand, feasibility and a reason to switch must each clear a bar).

## Weights (compensatory layer)

| Role | Weight | Why |
|---|---|---|
| Customer | 0.30 | Willingness to pay is the hardest, most predictive signal, and the one builders fool themselves about |
| Critic | 0.25 | Surviving a hostile pre-mortem is strong evidence of robustness |
| Investigator | 0.20 | External evidence |
| Analyst | 0.15 | Internal logic |
| Champion | 0.10 | The advocate is the least trustworthy single signal |

Composite 7.0 or more is a base GO, 4.5 to 6.99 RESHAPE, below 4.5 KILL.

## Veto gates (non-compensatory layer)

| Gate | Trigger | Meaning |
|---|---|---|
| Demand | Customer <= 3 | No buyer, no business |
| Fatal flaw | Critic <= 2 | A landed objection is structural |
| Broken logic | Analyst <= 2 | The mechanism cannot work even in theory |
| Evidence (optional flag) | evidence weak or unknown | A GO needs at least adequate evidence |

Gates only ever downgrade: a vetoed GO becomes RESHAPE; Customer <= 2 with composite under 4.5, or Critic <= 2 with composite under 4.0, becomes KILL.

## Tension and confidence

- The widest gap between any two roles is the real tension. A spread of 4 or more means the panel fundamentally disagrees; that disagreement, not the mean, is the decision, and you must resolve it in prose.
- Confidence comes from agreement, not the score: spread <= 2 high, 3-5 medium, over 5 low; a gate-downgraded GO is never high.
- The helper fixes the call and the confidence so they are reproducible; you still write the reasoning, the money read and the cheapest test.

## Lens board mapping

The lens board has three memos instead of five roles. Each lens reads the role dimension closest to it, and the weights are renormalized over the three: Offers to Customer (0.46), Monopoly to Investigator (0.31), Product to Analyst (0.23). Gates: Offers <= 3 is the demand gate, Product <= 2 the broken-logic gate, any lens <= 2 the fatal-flaw gate; the evidence gate, thresholds, downgrade rules, tension and confidence are unchanged. FUND / FUND IF / PASS votes and the mean are a descriptive table and never set the call. Details in [lens-board](lens-board.md).

## Six-criterion scorecard (for decisions that stay on record)

Rate each strong, adequate, weak or unknown, with a one-line justification drawn from the evidence:

| Criterion | Question |
|---|---|
| Problem validity | Is the problem real and worth solving? |
| Evidence strength | How well supported versus assumption driven? |
| Value versus cost of inaction | Does solving it beat doing nothing? |
| Feasibility and appetite fit | Is there a credible option within a sane appetite? |
| Strategic fit | Does it align with goals, if known? |
| Risk posture | Are the major risks understood and mitigated? (strong means identified and credibly mitigated) |

Rules: GO needs problem validity at least adequate, evidence strength at least adequate (never weak or unknown) and a recommended option with a shaped scope; if evidence is weak or unknown, or no shaped option exists, the call is "needs clarification", not GO, and you list exactly what must be answered and which stage to revisit (gather evidence, define the problem, shape the option). KILL is a success and its decisive reason (weak problem, better alternative exists, cost above value, out of scope, superseded) is written plainly. Any unknown rating is acknowledged, not glossed.

## Handoff when GO

Problem statement in the problem space (who is affected, what hurts, under what conditions, why now), chosen approach, in scope and out of scope, success metrics with baselines, carried-forward open questions. Also write: the named work that gets cut to fund this (opportunity cost), and a 90-day kill criterion: metric, threshold and action if missed, in writing before launch. SHIP, SHARPEN and KILL map to GO, RESHAPE and KILL.

## When KILL, still extract value

Ask which angle of the idea can move to an existing project at near-zero cost. Optionally keep a dated record of the verdict (including KILL) in a user-chosen notes directory, never inside the skill folder, so the idea is not re-litigated; a "sleep on it" verdict gets a revisit date.

## Anchor and bias controls

- Same brief, parallel launch, no cross-visibility.
- You write your own position before reading the voices; if two voices align against it, that is signal; if an outside view changed your mind, say so.
- Never dismiss an outside view without saying why; the strongest dissent stays visible in the final answer.
- Role overreach (a role making calls outside its domain) is excluded from the synthesis.
