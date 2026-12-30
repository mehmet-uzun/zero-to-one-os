# Discovery frameworks

## Opportunity solution tree (OST)

Structure: one outcome (a metric with a number) -> opportunities (customer needs, pains, desires) -> solutions (candidate interventions) -> assumption tests (fastest learning actions).

- Keep the tree live; update it after every interview or test.
- Separate opportunity evidence from solution proposals; tie every branch to an evidence source with date, segment and method.
- Compare and contrast: at least 3 distinct opportunities before converging, at least 2 solutions per targeted opportunity, at least 1 test per solution.
- Avoid single-branch trees that force one pet solution.

JSON shape and the machine gate: `assets/sample_ost.json`, `scripts/ost_linter.py`.

## Assumption types and prioritization

| Type | Question | Typical test |
|---|---|---|
| Desirability | Do users want this? | Problem interviews, fake-door test |
| Viability | Does business value exist? | Pricing or willingness-to-pay test |
| Feasibility | Can the team build and run it? | Technical spike, architecture prototype |
| Usability | Can users succeed with it? | Moderated usability test |

Score each assumption on risk if wrong (0-1) and certainty (0-1); priority = risk x (1 - certainty).

| Quadrant | Action |
|---|---|
| High risk, low certainty | Test first |
| High risk, high certainty | Validate quickly |
| Low risk, low certainty | Defer |
| Low risk, high certainty | Document |

## Problem validation

Evidence thresholds: the same pain repeated across multiple target users; observable workaround behavior; measurable cost of the current pain. Techniques: problem interviews on current behavior, journey friction mapping, support-ticket and sales-call synthesis, behavioral analytics triangulation. Reject weak opportunities early. A single-participant quote is never promoted to an insight.

## Solution validation

Concept tests (value proposition comprehension), prototype usability tests (task success, time to complete), fake-door or concierge tests (demand signal), limited beta cohorts (retention and activation signals). Measure behavior, not only stated preference. Predefine decision criteria before running the test.

## Jobs to be done

"When <situation>, I want to <motivation>, so I can <outcome>." Probe trigger moments, current alternatives and workarounds, purchase or adoption anxieties, desired progress.

## Kano

Classify solution concepts after problem validation: must-be (baseline), performance (more is better), delighters, indifferent, reverse (hurts some users).

## Design sprint (high-ambiguity, one week)

Understand, sketch, decide, prototype, test. Use when an ambiguous opportunity needs cross-functional alignment fast.

## Opportunity generation (when the tree is thin)

Scan at three scales and tag results Now, Next, Explore or Backlog, then attach them to the tree as opportunities (needs), not features:

- Large: adjacent problems that would make the product indispensable, platform moves, new use cases.
- Medium: force multipliers on what works: make the core action 10x faster, use data you hold but ignore, automate a painful workflow.
- Small: one button, shortcut or indicator that removes daily friction or anxiety.

Mandatory category sweep: speed, automation, intelligence, integration, collaboration, personalization, visibility, confidence (what creates anxiety), delight, access. Score each idea on impact, reach, frequency, differentiation, defensibility, feasibility. Be specific ("one-click rescheduling from the notification" beats "better UX"), cite evidence from the product or research, and keep ideas as hypotheses until a test says otherwise.

## Evidence rules

One source is not enough for a major decision. Triangulate qualitative and quantitative signals. Archive evidence with date, segment, method.
