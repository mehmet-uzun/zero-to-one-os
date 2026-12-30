---
name: effort-scope-estimation
description: "Estimate a custom project before a quote: work packages, three-point man-month ranges, unknowns, change-request impact, audit of an estimate. TR: efor tahmini, adam-ay, iş paketi, kapsam değişikliği etkisi. Not sprint velocity."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Effort and scope estimation

Turn a customer or stakeholder request into an effort estimate that can be explained line by line, and protect it when the scope moves. Every estimate carries a range, its assumptions and what would change it.

## When to use

- A new custom project, integration or R&D job needs man-days or man-months before a quote or a go decision.
- Someone asks for extra work on an agreed scope and the effect on effort, date and acceptance is needed, with a reply draft.
- An existing estimate looks thin and needs an audit.

## When not to use

- Sprint capacity, velocity or a delivery forecast from ticket history: `sprint-delivery-planning`.
- Ranking features against each other: `prioritization-roadmap`.
- One technical unknown that needs a time-boxed experiment: `feasibility-spike`.
- Price, discount, margin: `pricing-and-offers`, `deal-desk`. Filling a buyer's RFP format: `rfp-response`.

## Requirements

`python3`, standard library only. No network. `scripts/` and `assets/` paths are relative to the folder that contains this SKILL.md.

## Steps

### Estimate

1. **Fix the scope before counting.** Three lists: in scope, out of scope, assumed. An unknown becomes a question only if the answer changes the estimate; otherwise write it as an assumption.
2. **Break into work packages.** Each ends in something that can be shown or accepted. Split anything above about 3 man-months. In a code repository read the affected modules first and name them; an estimate made without opening the code is marked `unverified against code`.
3. **Mark the usually forgotten work** as included, excluded or not applicable: data collection and labeling, access and credentials from the customer, integration, migration, hardware lead time, deployment, acceptance test, documentation, training, project management, the fix round after acceptance, warranty.
4. **Three points per package and role:** best (a), likely (m), worst (b), with the source of each: a comparable past job, the person who will do it, or judgement (say so). Then:

   ```
   python3 scripts/effort_estimate.py assets/sample-packages.csv
   python3 scripts/effort_estimate.py packages.csv --json
   ```

   Mean is (a + 4m + b) / 6, spread is (b - a) / 6. The script prints two P80 totals: packages independent, and packages that slip together. Use the second when one team, supplier or dataset sits behind most packages. Treat P80 as an approximation.
5. **Calendar is a separate step.** Dependencies, critical path, waiting on others, real availability per person. State the start condition ("from data delivery"). Never divide effort by headcount.
6. **Name at most five unknowns** with the affected packages, the effect, and the cheapest spike that settles each. If one unknown moves the total by more than about a quarter, recommend a discovery phase with its own acceptance.
7. **Report** one recommended figure with the reason, the range, assumptions and exclusions. A customer-facing table shows packages, roles, effort, duration, assumptions and exclusions; if contingency is included, the internal version says where.

### Change request

1. Put the agreed scope line and the request side by side. No written scope: say that first.
2. Classify: in scope, clarification, small addition, change.
3. Compute the effect on effort, date, acceptance criteria and support with the steps above.
4. Offer at most three options: add with effort and time, swap for an item of similar size, move to a later phase. Recommend one.
5. Draft the reply: what can be done, one-sentence reason, options, one decision. The user sends it.
6. Log date, request, decision, approver, effect. Log free additions too.

### Audit

Look for forgotten work, packages without an output, single-point figures, calendar equal to effort over people, one person on parallel packages, no acceptance round, assumptions that contradict the source document. Report by effect, largest first, then the corrected range.

## Verification

- [ ] The script ran on the final table and exits 0; every warning is resolved or explained
- [ ] Every package has an output, a role, three points and a source
- [ ] The forgotten-work list has no silent row
- [ ] The report names one recommended figure and what would change it
- [ ] No rate, past project or productivity figure without a source

## Pitfalls

- Adding only the likely column. It understates the job because bad cases are longer than good ones.
- Treating the independent P80 as safe for a small team. Delays there are shared.
- Hiding contingency in inflated packages. The first detailed question exposes it.
- Answering a scope request with a flat no, or a silent yes.
- Never comparing actual with estimated effort at the end, so the next estimate starts from zero again.
