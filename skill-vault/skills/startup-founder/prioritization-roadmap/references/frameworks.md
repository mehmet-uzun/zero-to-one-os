# Prioritization frameworks

## RICE

`RICE = (Reach x Impact x Confidence) / Effort`

| Factor | Meaning | Scale used by `scripts/rice_prioritizer.py` |
|---|---|---|
| Reach | Users or accounts affected per quarter | Count |
| Impact | Effect on each affected user | massive 3, high 2, medium 1, low 0.5, minimal 0.25 (or a number) |
| Confidence | Certainty in the estimates | high 100%, medium 80%, low 50% (or a percent) |
| Effort | Person-months | xl 13, l 8, m 5, s 3, xs 1 (or a number of person-months) |

Worked example: reach 10,000, impact massive (3), confidence medium (0.8), effort m (5): `10,000 x 3 x 0.8 / 5 = 4,800`.

Reading the score (scale depends on your reach units; calibrate on your own backlog): above 1000 strong candidate for next quarter, 500-999 consider, 100-499 backlog, below 100 needs new data before reconsidering.

Limits: garbage in, garbage out; ignores dependencies; undervalues platform and tech-debt work; reach estimates invite gaming. Always write the reason behind each factor, not only the number.

## Value vs effort quadrants

| | Low effort | High effort |
|---|---|---|
| High value | Quick win: do first | Big bet: plan, validate the ROI |
| Low value | Fill-in: use to fill gaps | Money pit: avoid unless required |

Healthy portfolio target (adjust to context): about 40% quick wins, 30% big bets, 20% fill-ins, 10% buffer. If everything is XL or everything is quick wins, the plan is unbalanced.

## ICE

Two common formulas, state which one you use:

- Average: `(Impact + Confidence + Ease) / 3`, each 1-10.
- Product: `Impact x Confidence / Effort`, each 1-5 (effort 1 = trivial).

Use ICE for brainstorming, early exploration and small option sets; narrow the result with constraints (runway, team size, dependencies, deadlines). Switch to RICE when reach is measurable and the plan is cross-team.

## WSJF (weighted shortest job first)

`WSJF = (User/Business value + Time criticality + Risk reduction or opportunity enablement) / Job size`, each factor scored relatively (1-10 here).

Use when delay has a price: seasonal windows, contractual dates, regulatory deadlines, competitor launches, compounding risk. It rewards small, urgent, valuable jobs.

Cost-of-delay question for every item: "If this slips one quarter, what do we lose, and does the loss grow or stay flat?" If the answer is "it grows", run WSJF next to RICE.

## MoSCoW

| Category | Meaning | Capacity share |
|---|---|---|
| Must | Release fails without it | about 60% |
| Should | Important, workaround exists | about 20% |
| Could | Desirable | about 10% |
| Won't | Explicitly out of this release, written down | 0% |

"Must" test: regulatory or legal requirement, the core user job cannot be done without it, promised to customers, security or data integrity. Pitfalls: everything becomes Must; Won't items not documented; Should treated as optional; not revisited next release. Best for several stakeholder groups with different priorities and a fixed scope.

## Kano

| Type | Absent | Present | Priority |
|---|---|---|---|
| Basic | Dissatisfied | Neutral | Table stakes |
| Performance | Neutral | Satisfied in proportion | Differentiation |
| Delighter | Neutral | Very satisfied | Competitive edge |
| Indifferent | Neutral | Neutral | Skip unless cheap |
| Reverse | Satisfied | Dissatisfied | Remove or avoid |

Survey pair per feature: "How would you feel if the product HAS this?" and "... DOES NOT have this?".

## Choosing a model

| Situation | Model |
|---|---|
| Resource-constrained, agile, cost of delay is quantifiable | WSJF (with RICE alongside) |
| Customer-facing, reach is measurable | RICE |
| Ideation, little time, few options | ICE |
| Several stakeholder groups, fixed scope | MoSCoW |
| Incommensurable criteria (cost, risk, strategy, compliance) | Weighted multi-criteria scoring |
| Satisfaction and differentiation questions | Kano |

When two models disagree on order, that disagreement is the finding: show both and explain what each assumes.
