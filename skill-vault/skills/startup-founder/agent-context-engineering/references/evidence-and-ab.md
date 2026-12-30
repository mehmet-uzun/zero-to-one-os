# Evidence: what was measured and how to run the next test

## Results from one runtime (use as priors, not as law)

Setup: a search-heavy question benchmark, then an exec-heavy coding benchmark; fixed seed; paired design.

| Test | Result |
|---|---|
| Head versus middle preview, n=30 | middle looked better on score (12/30 vs 7/30 for head) and fewer recovery reads (9 vs 47) |
| Same test, n=100 | direction reversed or vanished: score middle 21 vs head 27 (p=0.36), recovery reads middle 151 vs head 102 (p=0.18), turns 50 up and 45 down (p=0.68); the n=30 findings were retracted |
| Exec cap 8K vs 50K at production window, n=40 | truncated results 51 (8K) vs 3 (50K), score 12 vs 11 (p=1.0), wall clock not significant; the 8K arm made about 25% more shell calls and still finished at least as fast |
| Compaction prompt research vs handoff, exec-heavy, n=20 | score identical (5 vs 5); peak prompt tokens 8% lower with handoff, lower on 16 of 20 (p=0.012 unadjusted, does not survive correction for six metrics); the mean wall-clock gap was one outlier task, paired median -5 s, split 10/10 |

Reading: truncation was not on the critical path of these workloads; compaction was nearly idle at production window size (4 compactions over 40 questions versus 300+ over 100 at a 32K stress window). What survived is correctness work that does not depend on model behaviour: pointer inside the cap, one file per body, the aggregate budget enforced, footer naming a bound tool, and a visible tail in the offline check.

## Running an A/B

1. Pre-register: variable, metrics, direction, what would make you keep the change. Write the prediction before running.
2. One variable per arm, nothing else differing (same seed, questions, profile, judge). Force the shape or prompt explicitly in each arm rather than relying on `auto`.
3. Scale cap and window together. Compare cap as a share of the window; a stress run at a shrunk window is only a stress run.
4. Make sure the changed path is on the critical path: lower the global cap if a tool class bypasses the per-tool cap, enable the spill store if recovery reads are the metric, use a profile with compaction on if compaction is the subject.
5. Instrument check first: the number of truncated results (or compactions) should be about equal across arms; if not, the arms did not see comparable work and nothing else compares.
6. Metrics: score, recovery reads (calls naming a spill path), truncated results, turns, tool calls, peak prompt tokens, wall clock, compactions (from log lines naming the tier, or token drops), redone calls.
7. Paired tests: exact McNemar for score, sign test for counts. Correct for the number of metrics (Bonferroni or report all). Report medians as well as means; one outlier can carry a mean.
8. Enough items: n=30 produced two findings that n=100 retracted. Treat a small run as a signal check.
9. Keep the judge pinned; a judge override changes absolute scores, so compare within a run only, and never quote the numbers next to a published score.
10. State null results as null. A rule written before the data, and then confirmed, is a pre-registered prediction; one written after is a rationalisation.

## Operational traps

- Do not edit the driver script while it runs; the shell re-reads from a byte offset and executes a fragment.
- Every question that starts after an edit to the truncation code runs the new code, since each question is a fresh process.
- Throttled windows degrade both arms; absolute scores are not production scores.
- A compacted summary that reaches no artifact cannot be audited after the run; record the compaction event first.

## Defaults when you have no data

- Ranked results: head. Sequential output: head and tail.
- Per-tool cap sized to about 1 to 5 percent of the window per result.
- Handoff prompt for tool-heavy coding work, research prompt for web-dominated work, research on ties.
- Keep the deterministic fixes; skip further cap tuning until you have an exec-heavy benchmark and a reason.
