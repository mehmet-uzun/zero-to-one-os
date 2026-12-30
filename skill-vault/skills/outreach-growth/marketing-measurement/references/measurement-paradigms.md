# Measurement paradigms: MTA, MMM, incrementality

Models split credit inside tracked data. Paradigms get at causality, with rising rigor and cost. They are layers, not competitors.

| | MTA (multi-touch) | MMM (mix modeling) | Incrementality (experiments) |
|---|---|---|---|
| Approach | Stitch user-level touches, apply a model | Top-down regression of outcomes on spend over time | Withhold exposure from a control group, measure the difference |
| Answers | Which touches appear on converting journeys | Aggregate contribution per channel, incl. offline and brand | Did this channel cause lift that would not have happened anyway |
| Granularity | Per user, per touch | Per channel, per week | Per test, one channel or tactic |
| Needs | Clean cross-device tracking | 1-2+ years of weekly data and real spend variation | Ability to withhold; enough volume for significance |
| Reacts | Real time | Slowly (weeks to quarters) | Per test cycle |
| Offline and brand | No | Yes | Yes, if exposure can be split |
| Privacy durable | Weak | Strong (aggregate) | Strong (aggregate) |

## MTA
The "attribution" most people mean. Good for tactical day-to-day questions. Structurally weakening: browser tracking limits, platform tracking prompts, consent gating, ad blockers and ordinary cross-device behavior mean it silently under-measures what it cannot follow (dumping it into direct) and over-measures what it can see (retargeting, branded search). Click-based paths add a second bias: impression channels (social, video, display) often never enter the journey, since a view without a click leaves no stitchable touch, so MTA over-weights demand capture (search, email, direct) and under-weights demand creation. Incomplete and directionally biased, not a clean lower bound. Never the sole basis for a big reallocation.

## MMM
Explains an outcome (revenue, signups) from spend per channel plus controls (seasonality, promotions, price). Aggregate only, so privacy changes do not touch it. It uniquely sees offline, brand and hard-to-track channels, and saturation curves (where the next unit of spend stops paying).

Choose the method by data maturity, not spend alone:
- Confirm at least 1-2 years of weekly observations and real spend variance across channels over that history. A small spender with a long history may qualify; a big spender that just launched may not. If you always spend the same on a channel, the model cannot learn its effect; you sometimes must vary budgets on purpose.
- Open-source Bayesian and regularized-regression packages exist; for production use one of them rather than a custom model: they include adstock (carryover) and saturation transforms and uncertainty estimates.
- **Adstock guard**: carryover transforms are recursive, so one missing spend week poisons every later week. Never silently impute. A missing observation (unavailable data) is not confirmed zero spend; ask the data owner, then fill confirmed zeros explicitly and exclude or document-impute unavailable periods. Treating the two alike biases the result.
- Separate a real channel-mix shift from a measurement artifact before acting: after a tracking migration, check consent configuration, server-side setup and conversion-API changes first, then validate any real shift with a holdout.
- Correlational and slow; validate its coefficients with experiments.
- Allocate the next dollar on marginal ROI and the saturation curve, not on average platform ROAS.

## Incrementality
The only paradigm that measures cause directly. Lift = exposed rate minus control rate; the rest of the exposed rate would have happened anyway, which is why last-click ROAS is usually overstated.

Designs:
- Geo holdout: run the channel in some regions, hold it out of comparable ones.
- Public-service-ad test: the control sees an unrelated ad in your slot, so both groups are equally targeted.
- Ghost ads: the platform runs the auction but withholds your ad from control and logs the impression that would have served; the control user may see another advertiser's ad or organic inventory instead of a placeholder. Cleaner and cheaper where supported; distinct from crude on/off, which logs no would-have-served set.
- On/off (pulse): turn a channel fully off for a window and watch total conversions. Crude, revealing for "is paid brand search cannibalizing organic".
- Holdout audience: withhold a random share from a retargeting or email program.

Reading a test:
1. Lift = exposed minus control. 4.2% vs 3.6% is about 0.6 points of real lift.
2. Check the interval: "5% lift, interval -2% to +12%" means nothing was learned; the test was underpowered. Get enough volume and duration before believing a point estimate.
3. Watch contamination: control users reached anyway (cross-device, spillover between geos) shrink the gap. "No lift" can be a leaky test.
4. Translate to a decision: incremental CPA = spend / incremental conversions, not total. It is usually worse than the platform's CPA, which is the point.
Spend the few tests you can run on the highest-stakes questions and tiebreakers (does retargeting do anything; is paid brand search buying clicks that would arrive free; which of two channels claiming the same sales really drives growth). Test design details: `experiment-program`.

## Survey share and triangulated overrides
- Discount survey share when turning it into credit: 22% recalling a video channel is evidence of awareness, not a claim that the channel earned 22% of conversions. Pair it with a holdout or platform deltas before writing an allocation rule.
- Do not derive a multiplier from a platform-vs-analytics gap (a platform claiming twice what analytics shows does not mean "halve the platform"). Investigate windows and view-through scope first.
- When a holdout or a trusted survey band says a channel is under-credited in click-MTA, document a bounded channel-level override instead: after MTA runs, shift a conservative slice of conversions from direct or branded search to that channel for the window the evidence covers (holdout dates, flight). Keep the raw table intact; decision views read the adjusted one. Start with one channel and one rule; expand after stakeholders trust it.
- Advanced (needs engineering): insert synthetic touches (for example a channel impression) onto direct journeys where survey match, geo-test membership or exposure logs justify it, then re-score.
- Safe alternative when no evidence exists: leave credit unadjusted and label the gap as a blind spot.

## The mature stack
MTA for daily tactical optimization, MMM for quarterly or annual allocation across the full mix, incrementality as calibration and tiebreaker on the biggest bets. If the data history is not enough for MMM, use incrementality plus MTA in the interim.

Scale to the user: most small accounts need clean UTMs, last non-direct, a self-reported survey and the occasional on/off test, not an MMM. Match rigor to the size of the decision.
