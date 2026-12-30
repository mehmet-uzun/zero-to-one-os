# Question gates

Ask in order, one gate at a time, wait for answers. Offer a recommended answer for each question and accept "skip" explicitly (a skipped answer becomes `TBD, needs validation via <method>` in the PRD).

## Gate 1: Frame

If no idea was given: "What do you want to build? One or two sentences." Otherwise restate it in one sentence and ask whether it is right. Then ask together:
1. Who has this problem? (specific role or segment, not "users")
2. What is the observable pain? (behavior, not assumed need)
3. Why can they not solve it with what exists today?
4. Why now? What changed?
5. How will you know it is solved? (the single number that moves, by how much, measured where)

## Gate 2: Evidence

"What evidence shows this problem is real? User quotes, support tickets, metrics, observed behavior, failed workarounds." No evidence: record `Assumption, needs validation via {user research | analytics | prototype}`. Do not invent evidence.

## Hard drafting gate

Do not draft when the answer to problem, user or metric is unknown, circular, or "we will figure it out later" ("the CEO wants it" is not evidence). Instead output: the open questions, and for each the cheapest way to answer it:

| Unknown | Cheapest answer |
|---|---|
| Is the problem real? | 5 customer interviews; support-ticket sample |
| How big is it? | A funnel or usage query |
| Do people want it? | Fake-door or landing-page test |
| Will it move the metric? | Prototype test or small experiment |

## Gate 3: Decide

1. Hypothesis: "We believe <capability> will <solve problem> for <users>. We will know we are right when <measurable outcome>."
2. MVP: the minimum needed to test the hypothesis.
3. Must-haves for v1 (2-3) and what can wait.
4. Out of scope: what you are explicitly not building, even if users ask.
5. Open questions: uncertainties that could change the approach.
6. Constraints: time, budget, technical, regulatory.

## Optional grounding phases (offer, do not force)

- Market grounding: find comparable products, how they solve the problem, common patterns and anti-patterns. Cite sources with dates; public pages only.
- Codebase grounding (if a repo exists): find existing related functionality, integration points and constraints, reported as location and observed behavior only, with no recommendations. This informs the feasibility rating (HIGH, MEDIUM, LOW with a reason); it never produces implementation detail in the PRD.
Run both in parallel when both apply, then summarize findings to the user and ask whether they change the framing.
