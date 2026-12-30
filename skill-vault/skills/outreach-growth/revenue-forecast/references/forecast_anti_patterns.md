# Forecast anti-patterns

Each pattern below is a way of producing a forecast that cannot be checked. The fix is always structural, not "be more careful".

## 1. Single number, no band

**Symptom:** the slide says "Q3 commit: 8.4M" and nothing else.
**Why it fails:** nobody can tell whether 8.4 is safe, conservative or aspirational; it is unfalsifiable before and unaccountable after.
**Fix:** commit, best-case and pipe-only together, with the assumption block.

## 2. Last-12-quarter rates used blindly

**Symptom:** stage rates are a trailing 12-quarter average nobody has recomputed in a year.
**Why it fails:** a recent 10-point drop in a stage takes 2-3 quarters to show up in a 12-quarter average; two forecasts are missed before it does.
**Fix:** 70% last-4Q + 30% last-12Q, disclosed. A gap above 10 points between the windows is a regime change to explain.

## 3. Stage-to-next conversion used as close probability

**Symptom:** a discovery-stage deal is weighted at 35% because 35% of discovery deals reach the demo stage.
**Why it fails:** the close probability from discovery is the product of every later step, often under 10%; the forecast is overstated several times for early stages.
**Fix:** use stage win rates (share of deals in the stage that eventually closed-won).

## 4. NRR without cohorts

**Symptom:** "NRR: 108%". One number.
**Why it fails:** a recent cohort can leak 5-15 points while the average holds; the topline catches up 2-3 quarters later.
**Fix:** cohort heatmap plus leaky-cohort callout next to every NRR figure.

## 5. Best-case presented as commit

**Symptom:** commit quietly includes proposal and negotiation deals weighted optimistically.
**Why it fails:** when the quarter turns, commit is missed and credibility goes with it. Teams that miss commit badly usually conflated it with best-case.
**Fix:** commit = commit-grade stages only; best-case is a separate number.

## 6. Hidden assumptions

**Symptom:** "what rate are you using?" gets "the historical one" or "trust me, it is calibrated".
**Fix:** the assumption block names the rate definition, rates, window, weighting and coverage. The scripts always print it; removing it by hand moves responsibility to whoever removed it.

## 7. Leaky cohort not called out

**Symptom:** the heatmap shows a cohort 15 points below the rest; nobody mentions it.
**Fix:** a flagged cohort goes on the slide with an owner and a root-cause date.

## 8. Stalled late-stage deals in commit

**Symptom:** a deal has been verbal for 180 days with no activity for 60.
**Why it fails:** it is dead, deprioritized or being shopped. Counting it in commit guarantees a miss.
**Fix:** stall rule (age > 2x median stage duration and 45+ days without activity -> half weight in commit); list stalled deals explicitly and do not re-up them by hand.

## 9. No coverage check

**Symptom:** commit 8.4M on an 18M pipeline (2.1x) and nobody says so.
**Why it fails:** below 3.0x, a normal share of slipped deals breaks the commit even if every rate is right.
**Fix:** show pipeline / commit and pipeline / quota; below 3.0x is a warning.

## 10. Sandbagging

**Symptom:** pipe-only 25M, best-case 9M (36%).
**Why it fails:** the team has written off most of the pipeline; either the rates are too pessimistic or the pipeline is not being worked. More common than hockey-sticking, especially after a missed quarter.
**Fix:** below 50% of pipe-only, decompose before presenting.

## 11. Hockey-sticking

**Symptom:** pipe-only 20M, best-case 18M (90%).
**Why it fails:** assumes nearly all pipeline converts, which no realistic stage mix supports.
**Fix:** above 80% of pipe-only, find the stages weighted optimistically.

## 12. Volatile stages treated as firm

**Symptom:** a stage's quarterly win rate swings between 30% and 95%, yet it feeds commit at its average.
**Fix:** score stage reliability with `funnel_confidence_scorer.py`; LOW and VERY LOW stages go in `soft_floor_stages` and stay out of commit.
