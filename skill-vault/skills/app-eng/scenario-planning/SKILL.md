---
name: scenario-planning
description: "Model uncertain futures with numbers: what if, best/base/worst case, downside -30/-50/-80%, runway stress (base/slow/crisis), compound risk cascade, early warning trigger. TR: ya X olursa, senaryo analizi, varsayım stres testi, nakit ömrü stresi. Not a qualitative plan critique."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Scenario planning

Turn "what if" into structured, mostly numeric scenarios that end in early-warning thresholds and a table of protective actions to take now (cost, owner, date). Scenarios are thinking tools, not forecasts.

## When to use

- A plan rests on a number you cannot yet defend (revenue, conversion, churn, hiring speed, market size) and you want to know what happens if it is 30, 50 or 80 percent worse.
- "What if X AND Y both happen": compound adversity and how one problem triggers the next.
- A fork with several plausible futures and you want branches, triggers and no-regret moves.
- "When does the cash run out if growth slows or stops": runway under fixed base, slow and crisis cases, from direct figures or a launch-unit-economics `numbers.json`.
- You want to know how stakeholders would react to a draft policy, announcement or report (optional simulation mode).

## When not to use

- Qualitative attack on a plan from a separate context ("poke holes", pre-mortem): use the `plan-red-team` agent. This skill models downside numerically; that agent critiques.
- Choosing one option and logging the call: use `decision-journal`.
- Sizing a market or building a forecast report with sources: use `market-opportunity-research`.
- Valuing or comparing investments: use `capital-allocation`.

## Requirements

None required. Optional: `python3` (standard library) for `scripts/cascade_modeler.py` and `scripts/runway_stress.py`; parallel subagent support for the stakeholder simulation mode. No paid service.

## Choose the mode

| Mode | Use when | Output |
|---|---|---|
| 1. Assumption stress test | one assumption, one number | counter-evidence, downside table, sensitivity grade, three-part hedge |
| 2. Compound cascade | up to 3 variables hitting together | severity levels, named cascade, thresholds, hedge table |
| 3. Branches | open question about the future | 4 to 6 branches with triggers, no-regret and hedge moves |
| 4. Stakeholder reactions (optional) | a draft artifact meets many parties | persona reactions per round and an interview report |
| 5. Runway stress | cash, burn and growth (or a `numbers.json`) are known | runway, static runway, decision month, breakeven and default alive per base, slow and crisis case |

State the chosen mode and why, then follow its steps. Modes can chain: a branch from mode 3 can become a mode 2 scenario.

## Mode 1: assumption stress test

1. **Isolate the assumption** as a falsifiable number with scope: not "our market is large" but "about 4,000 mid-size firms in segment S can buy at 12k per year". Record where it came from (model, pitch, gut feel, survey). Survey-derived inputs: AI-generated answers are simulations, not human respondents, and a trend across survey waves with a changed question wording or sample is not a trend.
2. **Find counter-evidence.** Who tried this and failed, what historical forecasts of this type got wrong, what a smart skeptic would cite, what the base rate is. Search for it actively; cite what you found and label unverified claims as such.
3. **Model the downside.**

   | Case | Assumption value | Plan outcome | Does the business survive |
   |---|---|---|---|
   | Base | original | | |
   | Bear | -30% | | |
   | Stress | -50% | | |
   | Catastrophic | -80% | | |

   Probabilities in this table are subjective estimates: label them "my estimate" unless a validated probabilistic model exists. For qualitative assumptions (a moat, team capability) answer instead: earliest signal it is wrong, how long until you notice, what happens in between.
4. **Grade the sensitivity.** Change the assumption by 10 percent and record the change in the outcome (runway, margin, hit rate). HIGH if the outcome moves more than the assumption does. Also record the switching value: the assumption level at which the decision would change.
5. **Propose the three-part hedge.** Validation (test it before betting: pilot, five customer conversations), contingency (plan B if it is wrong), early warning (leading indicator plus the threshold at which you act).

Assumption patterns (revenue, market size, moat, hiring, competitor response) with stress questions and tests are in [references/assumption-patterns.md](references/assumption-patterns.md).

## Mode 2: compound cascade

1. **Define up to 3 variables.** For each: what changes (quantified), timeline, probability estimate (subjective). More than 3 is noise.
2. **Map domain impact.** For each variable list the affected domains: cash and runway, revenue, product, engineering, people, operations, security and compliance, market position.
3. **Name the cascade.** Write the chain: first hit, then each domain it triggers, then the second variable's amplification, then the end state. Mark where it can be interrupted cheaply (usually at step 2). Seed chains in [references/cascade-patterns.md](references/cascade-patterns.md).
4. **Run severity levels.** Base (the single worst variable alone), stress (two variables), severe (all). For each: cash runway, revenue, headcount, and the date the situation becomes unacceptable. Use the script when the numbers are available:

   ```bash
   python3 scripts/cascade_modeler.py --sample > scenario.json    # edit the numbers
   python3 scripts/cascade_modeler.py --file scenario.json
   python3 scripts/cascade_modeler.py --file scenario.json --json
   ```
   The script multiplies independent probabilities for the "all hit" case, which understates correlated risks; say so when you report it.
5. **Set early-warning thresholds.** Measurable signals that fire before the scenario is confirmed, each tied to the scenario it indicates (for example sponsor silent for 3 weeks, usage down 25 percent month on month, fewer than 3 offers after 60 days).
6. **Write the hedge table** and recommend a decision.

   | Hedge (do now) | Cost | What it buys | Owner | Date |
   |---|---|---|---|---|

Use 3 to 4 scenarios per planning cycle; more causes paralysis. Do not stop at first-order effects: the damage is in the cascade. Model recovery as well as impact.

## Mode 3: branches

1. **Sharpen the question** into variable, magnitude, timeframe and current context, and get the user's confirmation before analysis. "What if AI takes over" becomes "what if 40 percent of task type T is automated in industry I within 3 years".
2. **Map 4 to 6 branches:** best case, likely case, worst case (two things go wrong together), wild card (an untracked variable), contrarian (the consensus view is wrong), second order (first-order effects cascade).
3. **Keep drivers coupled.** Do not shift quantities independently across branches when they share a cause; keep common drivers and correlations. Use descriptive branch names in the final output; "best" and "worst" are lenses, not proven bounds.
4. **For each branch write:** how it unfolds in 2 to 3 sentences, key assumptions, trigger signals, consequences at immediate, 30 days and 6 months, the response required if it activates, event likelihood and evidence confidence as separate fields, and what most analyses miss.
5. **Synthesize.** Probabilities only where useful: "not estimated" is a valid entry when evidence cannot support a number; normalize to 100 percent only across a mutually exclusive, collectively exhaustive partition of one outcome (for example usable units 0-59, 60-79, 80-100), never across the branch lenses, which overlap. Compare actions in a table that includes the current plan (outcome, cost, reversibility); no-regret moves that help in several branches; hedge moves that protect against the worst without killing the upside; decision triggers (tripwires) that tell you which branch is becoming real.
6. **Wild-card list.** Low-probability, high-impact events relevant to the question, each with a leading indicator you can watch.

Variants: quick (best, likely, worst only), chain (analyze inside one branch, at most 3 rounds), reverse (start from a desired outcome and ask what must be true), competitive (the same question from your side, theirs and the market's). Domain templates in [references/branch-templates.md](references/branch-templates.md).

## Mode 4: stakeholder reactions (optional, costs tokens)

Simulate how role archetypes would react to a draft (policy, announcement, report). It spawns many parallel subagent calls: state the number of calls and a cost estimate to the user and get a yes before starting; cap at 5 rounds. Personas are role archetypes, never impersonations of real people. Procedure in [references/stakeholder-simulation.md](references/stakeholder-simulation.md).

## Mode 5: runway stress

1. **Collect** cash on hand (bank plus committed funds), monthly cash revenue net of KDV or sales tax, monthly cash costs, planned monthly growth, the share of costs priced in foreign currency, and the currency (`TRY` or `USD`). For a single launch, use the launch-unit-economics `numbers.json` and the available cash instead.
2. **Run** the three fixed cases (base; slow: half growth, costs +10%; crisis: no growth, costs +20%; FX shocks +5% and +10% on the foreign-currency share):

   ```bash
   python3 scripts/runway_stress.py --example > runway.json            # edit the numbers
   python3 scripts/runway_stress.py --input runway.json
   python3 scripts/runway_stress.py --numbers numbers.json --cash 1500000 --currency TRY
   ```
3. **Read** the crisis case first. Report runway and static runway side by side, the decision month (runway minus a 12-month fundraising lead time), breakeven and default alive.
4. **Act.** If the crisis decision month has passed or is within 3 months, the hedge table starts with financing or cost actions now. Feed the worst case into mode 2 when a second risk would compound it.

Definitions, the `numbers.json` field mapping and pitfalls: [references/runway-stress.md](references/runway-stress.md).

## Honesty about uncertainty

- Do not present scenario ranges as confidence intervals or prediction intervals.
- If there is no validated probabilistic model, label probabilities "subjective estimate", or write "not estimated".
- Event likelihood and evidence confidence are separate fields: confidence is the strength and consistency of evidence, not the chance the event happens.
- A "worst case" is not a proven lower bound; a "best case" is not a proven ceiling.
- Chained branches use P(A and B) = P(A) x P(B given A), not a product of marginals.
- Report the switching values: the input level at which the decision flips. A decision that does not flip anywhere in the plausible range does not need more modeling.
- Separate observed facts, estimates and forecasts in every table.
- Every output ends with early-warning thresholds and the hedge table (cost, owner, date).

## Verification

- Every scenario names its variables, quantities, timeline and the source of each number (data, estimate or guess).
- The downside table has a survive/does-not-survive verdict at -30, -50 and -80 percent, or the output explains why the assumption is qualitative.
- At least three early-warning signals have measurable thresholds and name the scenario they indicate.
- The hedge table has cost, owner and date for every row.
- If the script was used: `python3 scripts/cascade_modeler.py --file scenario.json --json | python3 -m json.tool` parses, and the printed severe-case numbers match the narrative.
- Runway stress: `runway_stress.py` exits 0, the report shows all three cases with runway, static runway and decision month, and `python3 scripts/test_runway_stress.py` ends with `OK`.

## Pitfalls

- Modeling only the base and upside; the downside is the point.
- Stopping at the first-order effect.
- Too many variables. Pick the 3 that worry you.
- Treating invented probabilities as data.
- Hedges without an owner and a date.
- Confusing "what probably happens" with "what could happen". Keep base case and sensitivity separate.
- Running the simulation mode without a cost estimate.
- Starting a runway stress from the plan's `cash_needed` instead of the cash that actually exists.

## References

- [references/assumption-patterns.md](references/assumption-patterns.md)
- [references/cascade-patterns.md](references/cascade-patterns.md)
- [references/branch-templates.md](references/branch-templates.md)
- [references/stakeholder-simulation.md](references/stakeholder-simulation.md)
- [references/runway-stress.md](references/runway-stress.md)
- `scripts/cascade_modeler.py`: severity levels, cascade amplification, thresholds and hedges from a JSON scenario
- `scripts/runway_stress.py`: base, slow and crisis runway month by month, from direct inputs or a launch-unit-economics `numbers.json`
