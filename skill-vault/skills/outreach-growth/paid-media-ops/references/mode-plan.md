# Mode: plan

Output: an advisory media plan. It becomes an account change only through the launch or optimize modes and the mutation gate.

## Steps
1. Read context: objective, offer, customer, conversion and its value, geography, regulated category, horizon, constraints, current account state, economics (margin, ARPU or AOV, payback tolerance).
2. Choose channel roles from first principles. Do not require every platform. Match intent to channel:

| Demand situation | Natural first channel type |
|---|---|
| People already search for the solution | search ads |
| Visual product, need to create demand | social feed ads |
| B2B, job title or company filtering matters, high price point | professional-network ads |
| Audience is young, video capacity exists | short-video ads |
| Product demand lives in a marketplace | marketplace retail ads |
| Tech audience, timely content | microblog ads |

3. Apply the cold-start contract (evidence-policy.md) before proposing budgets, learning expectations, bidding, consolidation or forecasts.
4. Specify architecture: campaign per objective and audience or product, ad groups or sets per targeting variation, 3 or more creative variants per set. Naming: `[Platform]_[Objective]_[Audience]_[Offer]_[Period]`, for example `SOC_Conv_Lookalike-Customers_FreeTrial_2026Q1`, `SRCH_Brand_Demo_Ongoing`.
5. Audience strategy (below), creative system, budget and pacing (mode-math-budget.md), measurement, experiments, policy controls, cadence.
6. Phase it: prerequisites (tracking verified end to end), learning, optimization, scale.
7. Every action gets owner, timing, dependency, guardrail, evidence, success measure and rollback or exit condition.

## Where to apply audience knowledge (directional, test in the account)
Algorithms increasingly find buyers themselves, so audience knowledge pays more in creative than in targeting filters on some platform types.

| Platform type | Weight to creative | Weight to targeting filters |
|---|---|---|
| Social feed (broad, automated) | high (about 80%) | low |
| Search | moderate (about 40%) | high (about 60%): keywords, match types, negatives |
| Automated cross-inventory and demand-gen formats | high (about 70%) | low |
| Professional network | moderate (about 40%) | high (about 60%): firmographics are high quality |
| Short video | high (about 70%) | low |
| Microblog | balanced | balanced |

Use identifiers as follows: pain points and fears into the headline and first line; desired outcomes into transformation copy and CTA; objections into retargeting; the audience's own vocabulary into all copy; niche or identity words into headlines; best customers by lifetime value into lookalike seeds. Failure mode: weak generic creative rescued by stacking interests and filters produces a small audience that all sees a bad ad. Write several variants, each speaking to a segment, target broadly, let delivery match them.

## Retargeting
- Funnel layers: top (content viewers), middle (pricing and feature page visitors), bottom (cart or trial). Windows: hot 1 to 7 days, warm 7 to 30, cold 30 to 90; lower frequency caps as the window widens.
- Exclusions: existing customers (unless upsell), recent converters (7 to 14 days), bounces under 10 seconds, irrelevant pages.
- A person who did not buy often saw the wrong offer. Re-showing the same offer harder rarely helps; test a different offer.
- Four-part layer to test together: an objection-handling ad (objections from real non-buyer conversations), a proof carousel, an other-offers set, a free assessment or audit ad.

## Zero or small budget branch
Pick one primary and one secondary channel, not seven. Fixed small budget or fixed hours for a 30-day experiment, one hypothesis, a stated stop rule ("double down or stop", no extension by default). Splitting a small budget across many channels is an underpowered experiment: say so. Optional heuristic: CAC below one third of LTV, only with observed LTV. Prefer organic channels while paid has no proven conversion path.

## Plan artifact
| Field | Content |
|---|---|
| Objective and economics | conversion, value, break-even ROAS or CPA, payback tolerance |
| Channel roles | role, exclusions, why not others |
| Architecture and audiences | structure, targeting stance, exclusions |
| Budget | currency, daily and monthly cap, baseline, experiment, reserve |
| Creative system | concepts, formats, refresh cadence |
| Measurement | source of truth, attribution window, verification test |
| Experiments | hypothesis, variable, metric, guardrail, stop condition |
| Phases and owners | action, owner, date, dependency, rollback |
