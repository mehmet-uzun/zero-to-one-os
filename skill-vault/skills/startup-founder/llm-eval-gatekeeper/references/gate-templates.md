# Gate templates

The promotion report template, the stage specifics per candidate type, the drift budget with its sizing math, and the paired-comparison protocol. `CANDIDATE` and `BASELINE` are placeholders; no model or vendor names belong in a report template.

## Stage specifics per candidate type

| Stage | Fine-tune checkpoint | Prompt version | Model or provider swap | RAG configuration change |
|---|---|---|---|---|
| 1. Integrity and data quality | Dedup the training set; golden leakage check by ID (must be 0); label-noise sample | Registry entry exists with semver and diff; golden IDs absent from few-shot examples | Exact model version or snapshot pinned; dry-run shows access; prices and limits read from live docs | Index or corpus snapshot pinned; golden IDs and answers absent from indexed sources unless intended |
| 2. Capability and regression | Same harness plus frozen drift suite vs baseline; drift budget | Same harness vs production version; per-bucket floors and max drop | Same harness; paired test, 95% CI, subgroup breakdown (300+ items per reported slice); drift suite if general ability matters | Same harness; retrieval metrics and answer buckets; every metric at or above baseline |
| 3. Paired comparison | Arena vs base model | Arena vs production prompt | Arena vs current model | Arena vs current configuration |
| 4. Canary | Production traffic only | Production traffic only | Production traffic only | Production traffic only |
| After PROMOTE | Export and smoke test (human-triggered) | Registry: candidate to production, previous to archived (proposed, applied by a human) | Config change behind a flag, rollback target named | Config change behind a flag, rollback target named |

More than two candidates compared at once: apply a multiple-comparison correction and say which.

## Drift budget (points = absolute percentage points, never relative percent)

| Drop vs baseline | Band | Meaning |
|---|---|---|
| ≤ 1 pt | noise | Proceed |
| > 1 and ≤ 5 pts | rerun-seed | Not a verdict. Rerun with seed variation; rerun drop ≤ 1 pt resolves to pass, anything above resolves to hard fail |
| > 5 pts | hard fail | No exception for task-metric gains |

Score every benchmark row independently; the worst row governs the stage. One domain-adjacent row breaching 5 pts fails the stage even if all general benchmarks stayed in noise.

```bash
python3 "$RECIPE_DIR/scripts/gate_math.py" drift --baseline 81.0 --candidate 78.4 --n 250
python3 "$RECIPE_DIR/scripts/gate_math.py" drift --baseline 81.0 --candidate 78.4 --n 250 --rerun 80.6
```

### Sizing: the honest math, then the floor

- 95% half-width for accuracy `p` on `n` items: `1.96 · sqrt(p(1−p)/n)`. Items for half-width `h`: `n ≈ 1.96² · p(1−p) / h²`.
- Strict target: half-width under half the hard-fail threshold (2.5 pts for a 5-pt budget). At `p ≈ 0.7` that is about 1,300 items (`gate_math.py n-for --p 0.7 --halfwidth-pts 2.5`).
- 200 items is a pragmatic floor (about ±6.3 pts at `p ≈ 0.7`); 50 items (about ±13 pts) is wider than the whole budget.
- Report the half-width with every stage-2 row. When the margin between the drop and the hard-fail line is smaller than the half-width, the row is `REJECT (uncertain)`, never pass and never hard fail. Resolve it with a larger suite toward the strict n, or a same-configuration seed repeat, before promoting. At the 200 floor, expect many rows to be uncertain; that is the honest result.
- A remediation story built from a sequence of small-n runs is a hypothesis: one documented series looked like a clear lever effect at n=50 and turned out to be noise when re-measured at n=200 (two same-config seeds landed within overlapping intervals). Re-measure at budget-derived n before attributing a gain to a lever.
- Disclose instruction reuse: if training or few-shot data copied the drift harness's exact instruction phrasing, that benchmark's score is an upper bound; flag it or re-probe with a paraphrase.

## Paired-comparison protocol (stage 3)

**Judge arena**

- Items: at least 200, from the same domain-adjacent pool as stage 2, never from training data or the goldens used to build the candidate.
- Position randomization: for each item, a coin flip decides which of CANDIDATE and BASELINE is shown first; log the assignment.
- Judge: pinned snapshot, calibrated (TPR and TNR on a sealed split), from a different family than the candidate. An uncalibrated judge invalidates the stage.
- Ties count half a win to each side.
- Pass: win rate ≥ 50% + margin (5 pts is a reasonable start) and the 95% CI lower bound above 50%. A win rate over the threshold with a CI touching 50% is `REJECT (uncertain)`.

```bash
python3 "$RECIPE_DIR/scripts/gate_math.py" arena --wins 120 --ties 30 --losses 50 --margin-pts 5
```

**Deterministic variant** (every grader deterministic, no judge)

- Pair each golden's candidate verdict with the baseline verdict on the identical prompt (by item id). Win: candidate passes where baseline failed. Loss: the reverse. Tie: same verdict.
- N: every golden (the set is the population). If it is small (under 100), say so and treat the interval width as evidence quality; do not pad with unrelated items.
- Position randomization and judge calibration: N/A.
- Same tie handling and threshold. `check_gate.py` lists fixed and broken items; `paired_bootstrap.py` gives the interval and exact McNemar.

Stage 2 and stage 3 must agree. A holdout win that loses the paired comparison does not ship; do not average the two stages into a blended pass.

## Canary (stage 4)

Only when the deployment target has production traffic: 5-10% stratified rollout, a defined auto-rollback trigger, per-version dashboards for quality, latency and cost. Local-only deployments stop at stage 3; that is the correct stopping point, not a shortcut.

## promotion-report.md template

Every gate produces exactly one report. Every stage gets a section; a stage the run never reached is `NOT RUN`, never omitted. A re-gate overwrites the previous report in the same run directory.

```markdown
# Promotion Report: CANDIDATE

**Candidate type:** fine-tune checkpoint | prompt version | model swap | RAG config
**Run date:** YYYY-MM-DD
**Baseline:** eval/baseline-BASELINE.json
**Bar:** eval/bar.json (declared YYYY-MM-DD, before the candidate run)
**Goldens fingerprint:** <first 12 hex of the fixture hash>
**Goldens since last gate:** unchanged | CHANGED (old <sha12>, new <sha12>) | provenance unknown for original gate
**Judge:** <snapshot, prompt sha12, TPR x / TNR y on n sealed items> | N/A (all deterministic)

## Stage 1: Integrity and data quality
- <check>: PASS/FAIL, evidence
- **Stage verdict:** PASS / FAIL / CANNOT-MEASURE

## Stage 2: Capability and regression
check_gate.py: PASS / FAIL / CANNOT-MEASURE (exit n), reasons

| Benchmark or bucket | Baseline | Candidate | Delta (pts) | Half-width (pts) | Band | Verdict |
|---|---|---|---|---|---|---|
| <row> | | | | | noise / rerun-seed / hard-fail | pass / uncertain / hard fail |

Paired delta: <+x pts, 95% CI a to b, n, fixed f, broken k, McNemar p>
**Stage verdict:** PASS / HARD FAIL / REJECT (uncertain) / CANNOT-MEASURE
(never RERUN at report time: complete the seed rerun first)

## Stage 3: Paired comparison
- Items: N; position randomization: applied | N/A (deterministic)
- Win rate: XX% (95% CI XX% to XX%); threshold 50% + margin
- Agrees with stage 2: yes / no
- **Stage verdict:** PASS / FAIL / REJECT (uncertain) / NOT RUN

## Stage 4: Canary
- Applicable: yes (production target) | no (local-only, stopped at stage 3)
- **Stage verdict:** PASS / FAIL / NOT RUN

## Proposed follow-up (applied by a human)
- <registry transition, config flag, export step, rollback target>

## Verdict

REJECT

Evidence: <the stage and the number that decided it>

Top remediation: <exactly one, the highest-leverage fix>
```

`PROMOTE` needs no remediation line. `REJECT` names exactly one remediation. A CANNOT-MEASURE stage ends as `REJECT (cannot measure)` whose remediation fixes the instrument (fingerprint, missing baseline, broken control), not the candidate.

## Remediation order for a fine-tune drift breach

Work the ladder in order and name only the next rung: (1) adjust the general-data replay fraction by swapping rows, not adding them (adding changes fraction and step count at once); (2) lower the learning rate; (3) fewer epochs; (4) a smaller adapter rank. Label lever attribution from a single before/after pair as low confidence; prefer a seed repeat before trusting the next rung. A lever that fixes drift but drops a success metric below target is a trade-off for a human, not the next rung.
