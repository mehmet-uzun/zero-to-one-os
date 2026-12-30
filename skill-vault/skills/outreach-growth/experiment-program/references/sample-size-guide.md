# Sample size and duration guide

Use `scripts/sample_size.py`; the table below is its output (two-proportion z-test, alpha 0.05 two-tailed, power 0.80, relative MDE, units per variant).

| Baseline | 5% lift | 10% lift | 20% lift | 50% lift |
|---|---|---|---|---|
| 1% | 637,008 | 163,092 | 42,691 | 7,747 |
| 3% | 207,936 | 53,208 | 13,911 | 2,515 |
| 5% | 122,121 | 31,231 | 8,155 | 1,468 |
| 10% | 57,760 | 14,749 | 3,839 | 683 |
| 20% | 25,580 | 6,507 | 1,680 | 291 |

## Inputs
1. Baseline of the exact metric on the exact surface (not a site-wide average).
2. MDE: the smallest relative lift worth shipping, judged by business value, build cost and past tests.
3. Alpha 0.05 and power 0.80 unless the decision's cost of error justifies otherwise; document any change.
4. Variant count: A/B/n needs more units per arm (the script applies a Bonferroni split of alpha across treatment arms). Prefer 2 or 3 arms.
5. If you plan segment analysis, size for the smallest segment you will act on.

## Duration
`days = total sample / (daily eligible traffic x exposure)`, then:
- At least 7 days, rounded up to whole weeks (day-of-week cycle). B2B: at least 2 business cycles. Retail: cover payday and month-end if relevant.
- Cap at 4-8 weeks: novelty fades and outside factors intrude.
- Decision bands: under 14 days easy; 14-30 feasible; 30-60 only for high-impact tests; over 60 do not run it as designed.

## When the required sample is out of reach
Raise the MDE (bolder variant), test upstream where traffic is higher, pool similar pages, cut variants, accept a longer run, or decide from qualitative evidence and say it was not tested. Lowering confidence to 90% is the last resort and must be written in the plan.

## Sequential testing
If peeking is unavoidable (high-risk change, need to kill a bad arm early), use a method designed for it (alpha-spending or always-valid tests) and accept a larger sample. Plain repeated significance checks inflate false positives.

## Low-volume signals (paid creative, outbound)
Observational side-by-side runs are not randomized experiments; label them so. Under about 100 clicks per variant is usually too early for CTR or conversion conclusions. For small-count metrics use a bootstrap CI (`readout.py mean`) and a stricter ship rule (significance plus a minimum lift, for example 15%). Test meaningfully different angles, not word swaps.
