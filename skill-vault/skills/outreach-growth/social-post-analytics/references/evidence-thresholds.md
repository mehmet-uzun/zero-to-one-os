# Evidence thresholds: why most social "insights" are noise

"Carousels do 3x better for me" is usually built on four posts. With heavy-tailed engagement, four posts will show a 3x gap between almost any two groups, including groups defined by the first letter of the title.

## The four gates (pattern_miner.py)
1. **Group floor**: 5 in, 5 out. Below that the median is one or two posts. Reported as NOT_TESTED with counts: "not enough data yet" is a real finding.
2. **Effect floor**: 15% relative difference in medians. A detectable 3% difference is not a decision.
3. **Permutation test**: shuffle labels 2,000 times with a fixed seed, recompute the difference of medians, and require the observed gap to beat at least 90%. No distributional assumption; same data in, same verdict out.
4. **Multiple comparisons**: count every candidate tested; at alpha 0.10 about one in ten passes on noise. The report states tested, expected false positives and passed. Mirrored two-value candidates count once. Declare attributes in advance (fixed list) instead of searching for whatever splits best (garden of forking paths).

## A found pattern is a hypothesis
Retrospective differences are confounded: you made carousels when you had structured material, on topics you knew best, in weeks you had time. No statistics on the same data remove that. Only a deliberate test does: decide the variable in advance, alternate arms, hold confounds constant, run the window (`experiment_planner.py`).

## The arithmetic
At robust CV 0.35-0.6 and a 30% target effect, a two-arm test needs roughly 20-60 posts: 5-30 weeks at two posts a week. Most social A/B tests people describe are not runnable at their posting volume. Honest responses: test only variables with a large expected effect, accept and state a larger minimum detectable effect, or stop testing and write what you would rather write.

## Stop conditions
- Nothing survives: say so, do not re-slice the data, recommend re-running in six weeks.
- Test too long: report the minimum detectable effect in the window; never shrink the effect silently.
- Plan changed mid-test: the test is over.

## Not evidence
One post that did well; this month versus last month (season, news, audience growth, product changes); someone else's benchmark; a pattern found after going looking for one.

## Instead of measuring more
Post consistently for a quarter against a brief, log Tier 1 outcomes by hand, re-run the miner every six weeks and expect "nothing survived".
