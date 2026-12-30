# Statistics for eval decisions

The minimum discipline that keeps a delta from being noise in a nice table.

## Sample size

- Binary pass rate at accuracy `p`, 95% interval half-width `h` (as a fraction): `n ≈ 1.96² · p(1−p) / h²`. At `p = 0.7`, a 2.5-point half-width needs about 1,300 items; 200 items give about ±6.3 points; 50 items about ±13 points.
- Starting points: 20-50 real inputs for a smoke eval; at least 100 items for a decision at p < 0.05 with reasonable power; 300 or more before reporting a subgroup (slice) result.
- Derive `n` from the decision's tolerance, never copy a constant. When a delta is smaller than the half-width, the honest reading is "not established".

## Always report

- The point estimate with a 95% interval, n, and the flip counts (fixed, broken).
- An effect size next to any p-value (Cohen's d for continuous scores, difference in pass rate for binary, kappa for agreement); significance without practical size misleads.
- Cost and latency per item, separately from quality.

## Paired designs

Run both arms on the same items, then compare per item:

- Binary verdicts: exact McNemar on the discordant pairs (`paired_bootstrap.py` prints it).
- Continuous scores: Wilcoxon signed-rank, or the paired bootstrap interval.
- Paired bootstrap: resample items (or whole clusters of correlated items: one source document, one conversation) with replacement; the percentile interval of the mean delta is the answer. `scripts/paired_bootstrap.py --cluster-field <field>` does this with a fixed seed.
- Unpaired comparisons (different item sets) are not comparisons; the fixture hash exists to stop them.

## Graded scores and iterative optimization gates

When a loop accepts or rejects candidates round after round (skill or prompt optimization), an averaged gain can hide a task that got worse. Gate each candidate on the held-out items with three checks, in this order:

1. **Strict gain**: candidate mean strictly above the current mean (plus a margin): `check_gate.py --score-field score --require-gain [--min-gain 0.02]`. An equal mean is not a gain, and an item with a missing or non-finite score fails the check (the mean is never taken over a subset).
2. **No per-item regression**: no held-out item's score drops by more than a tolerance (default 0): `--no-item-regression [--regression-tolerance 0.05]`. A missing or non-finite score is a regression (fail closed).
3. **Evidence label**: paired bootstrap interval on the delta and the exact McNemar test on binarized outcomes: `paired_bootstrap.py --field score --pass-at 1.0`. McNemar is not defined for graded scores, so binarize (for example "all criteria met") and say which threshold was used. At small n this usually reads "not established"; report it as such instead of dropping the test.

A no-regression gate on a noisy judge rejects more often; that is the intended conservative failure. Reduce noise with repeated runs per item, not with a tolerance chosen after seeing the result. Repeated gate decisions on one held-out set slowly adapt the search to it: keep an untouched test split for the final claim or disclose that none exists.

## More than two candidates

Testing several prompts or models against one baseline multiplies false wins. Apply Bonferroni (divide alpha by the number of comparisons) or control the false discovery rate, and say which.

## Repetition and reliability

- Agents and sampled outputs are non-deterministic: run each item several times and report spread. Noise wider than the effect means there is no result yet.
- pass@k: at least one of k attempts succeeds (capability). pass^k: all k succeed (reliability). Example bars: capability pass@3 >= 0.90; release-critical regression pass^3 = 1.00.
- A case that flips between runs on an unchanged system is non-deterministic: confirm with repeated runs before calling it flaky; keep it out of gating tiers and note why; delete only as a last resort.

## Reading order

1. Did it run (exit codes, negative control red)?
2. Against the written bar.
3. Bigger than noise (paired interval excludes 0)?
4. Items before averages: broken items first, reproduce one flip by hand.
5. Surprise check: 0%, 99% or a 30-point jump is a harness bug until proven otherwise.
6. Layers (deterministic, judge, human) and cost separately.

## Honest wording

| Situation | Write |
|---|---|
| Interval excludes 0, above the bar | "Improved by X pts (95% CI a to b, n), meets the bar" |
| Interval includes 0 | "Not established at this n" (never "no effect") |
| Margin to a threshold smaller than the half-width | "Uncertain; needs a larger set or a seed repeat" |
| Self-run benchmark | Say so, with the harness version |
| Numbers of different tiers | Label measured, estimated, aspirational; never add them together |
