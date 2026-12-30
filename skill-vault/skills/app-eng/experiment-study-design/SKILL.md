---
name: experiment-study-design
description: "Use before any data is collected to plan a study or experiment: testable hypotheses, rival explanations, randomization, blocking, DOE, sample size, power, MDE, preregistration. Deney tasarımı, örneklem büyüklüğü, güç analizi, kaç kullanıcı gerekir, ön kayıt."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Experiment and study design

Plan a study before data exist: turn the observation into testable hypotheses and rivals, pick a design that analysis cannot later break, generate a seeded randomization or DOE layout, compute a defensible sample size, and lock the plan with a preregistration. The design decides what the data can answer; no analysis rescues a confounded or pseudoreplicated design.

Paths below (`references/...`, `scripts/...`, `assets/...`, `templates/...`) are relative to the directory that contains this SKILL.md, not to the project being worked on; run bundled scripts with that directory as prefix, for example `python3 <this directory>/scripts/<script>.py --help`.

Three ideas sit behind almost every good design:
- **Randomization:** random assignment balances known and unknown confounders in expectation; it is what turns a comparison into a causal claim.
- **Replication at the right level:** independent repeats of whatever the treatment is randomized to. Counting repeated measures on one unit as replicates is pseudoreplication.
- **Blocking:** group similar units (day, batch, site, litter) and randomize within groups so nuisance variation leaves the error term.

## When to use
- Planning a comparative experiment, trial or A/B test and deciding how to assign units.
- Turning a surprising observation into hypotheses, rival explanations, predictions and an analysis plan.
- "How many users, samples or replicates do I need", MDE, power curve, sample-size justification for a grant, protocol or preregistration.
- Multi-factor work: factorial, fractional factorial, screening, response-surface; crossover, repeated measures, split-plot, Latin square, cluster-randomized; plate layouts and run order.
- Sequential or adaptive designs with interim looks.

## When not to use
- Analyzing data already collected, running the test, reporting results: use a statistical analysis workflow.
- Marketing A/B copy, variant text, tracking instrumentation: this skill only does the statistical design and sizing.
- Evaluating a trained model on held-out data: use ml-model-evaluation.
- Post-hoc power ("observed power") of a finished study: report the MDE at the achieved n or the confidence interval instead.

## Requirements
- Python 3.12+. `scripts/randomization.py` needs numpy and pandas; `scripts/doe_designs.py` adds `pydoe==1.5.0` (import name `pydoe`, lowercase; pyDOE3 was archived in May 2026 and maintenance moved to pydoe); `scripts/power.py` needs statsmodels>=0.14.6, scipy>=1.11, numpy, matplotlib; `scripts/simulate_power.py` needs numpy, scipy, statsmodels (lifelines optional for survival).
- `scripts/sample_size_fallback.py` and the seven hypothesis validators are standard library only.
- Install the optional stack in a separate environment: `uv venv --python 3.13 .venv-design && uv pip install --python .venv-design/bin/python "numpy==2.5.3" "pandas==3.0.6" "pydoe==1.5.0" "statsmodels>=0.14.6" "scipy>=1.11" matplotlib` (on Windows the interpreter is `.venv-design/Scripts/python.exe`). Archive the environment versions and the exported schedule: a seed alone does not promise identical output across package or script upgrades.
- No paid service or network access is needed.

## Steps

1. **State the question, the unit and the response.** What is randomized, what is measured, and at what level is one true independent replicate? Everything follows from this. If the input is an observation or a hunch rather than a question, first run the hypothesis workflow in [references/hypotheses.md](references/hypotheses.md): freeze the observation, write the question, generate rivals from different explanatory classes, declare claim type (descriptive, associational, predictive, causal, mechanistic) and, for causal claims, the estimand.
2. **List nuisance factors** (batch, day, site, operator, instrument, plate position, reagent lot) and plan to block, stratify or randomize across each.
3. **Pick the design** with the decision tree below, then open the matching reference.
4. **Choose the effect size and compute n** (SESOI first, shrunk pilot second, convention last) with [references/power.md](references/power.md). Use closed form for standard tests, simulation for mixed models, GLMs, clusters, survival, interactions. Report a sensitivity range, not one number. Add dropout, design effect and multiplicity adjustments.
5. **Generate the layout** with the seeded scripts, randomize run or processing order and plate or batch positions, and archive the seed and the schedule.
6. **Fix the stopping rule.** Either a fixed n, or a pre-planned group-sequential or adaptive scheme ([references/sequential-adaptive.md](references/sequential-adaptive.md)). Naive peeking at p < 0.05 inflates false positives (about 0.14 with 5 looks, 0.20 with 10).
7. **Write the plan down before data collection:** hypotheses, predictions, falsifiers, controls, design, seed, sample-size rationale, exclusions, multiplicity, model including blocks, strata and clusters. Validate it with the local validators and generate the preregistration scaffold ([references/hypotheses.md](references/hypotheses.md)).
8. **Hand off to analysis** with the model matched to the design: blocks, strata, clusters and nesting must appear in it.

## Choosing a design

```
What are you trying to learn?
|
+- Compare a few predefined conditions (A vs B vs C)?
|   +- Units independent, a known nuisance factor (day, batch, site)?
|   |     -> completely randomized (none) or RANDOMIZED BLOCK design
|   +- Each unit can receive every condition in sequence (washout possible)?
|   |     -> CROSSOVER / repeated measures (more power; watch carry-over, period effects)
|   +- You can only randomize groups (schools, clinics, tanks)?
|         -> CLUSTER-randomized (cluster is the unit; analyze at cluster level)
|
+- Screen MANY factors (5+) to find the vital few?      -> FRACTIONAL FACTORIAL or PLACKETT-BURMAN
+- Main effects AND interactions of a handful of factors? -> full 2^k FACTORIAL (add center points)
+- Optimize a response, curvature matters?               -> CENTRAL COMPOSITE or BOX-BEHNKEN
+- Hard-to-change factor plus easy-to-change factor?     -> SPLIT-PLOT (two error terms)
+- Explore a simulation or computer model?               -> LATIN HYPERCUBE (space-filling)
```

| Need | Reference |
|---|---|
| Randomization methods, blocking, stratification, controls, blinding, batch and plate layout | [references/randomization-blocking.md](references/randomization-blocking.md) |
| Factorial, fractional, resolution and aliasing, screening, response surface | [references/factorial-doe.md](references/factorial-doe.md) |
| Crossover, repeated measures, split-plot, Latin square, cluster, nested, pseudoreplication | [references/design-types.md](references/design-types.md) |
| Group-sequential, alpha spending, adaptive designs, interim looks | [references/sequential-adaptive.md](references/sequential-adaptive.md) |
| Sample size, power, MDE, effect sizes, simulation | [references/power.md](references/power.md) |
| Hypotheses, rivals, predictions, controls, preregistration, validators | [references/hypotheses.md](references/hypotheses.md) |

## Generating the layout

Run from `scripts/` or add it to `sys.path`. Seeds support reproducible layouts within the recorded software environment. The default seed is for demonstrations: choose and securely record a study-specific seed for a real allocation. These helpers are not an enrollment system and do not conceal future assignments from recruiters.

```python
from randomization import (simple_randomization, block_randomization,
    stratified_block_randomization, cluster_randomization, assign_factorial_runs, arm_balance)

sched = block_randomization(n=60, arms=["treatment", "control"], seed=42)   # balanced at completed-block boundaries
sched = stratified_block_randomization({"siteA": 30, "siteB": 30}, arms=["drug", "placebo"], ratio=(2, 1), seed=42)
sched = cluster_randomization(["clinic1", "clinic2", "clinic3", "clinic4"], seed=42)
arm_balance(sched); sched.to_csv("allocation_schedule.csv", index=False)
```

```python
from doe_designs import (full_factorial, two_level_factorial, fractional_factorial,
    plackett_burman, central_composite, box_behnken, latin_hypercube)

factors = {"temp_C": (20, 60), "conc_mM": (1, 10), "pH": (6, 8)}       # (low, high) in real units
design = two_level_factorial(factors, seed=42)                          # 8 runs, order randomized
design = plackett_burman({f"f{i}": (0, 1) for i in range(7)}, seed=42)  # screen 7 factors
design = central_composite({"temp_C": (20, 60), "conc_mM": (1, 10)},
                           center=(2, 2), face="inscribed", seed=42)   # 4 center runs; stays inside the stated range
design.to_csv("experimental_runs.csv", index=False)
```

Method choice: simple randomization is fine for large n (about 100 and up) but drifts out of balance with small n; permuted blocks enforce the ratio within each complete block (a partial final block or an interim prefix need not hold the ratio; vary block size when unblinded staff could guess the last allocation); stratified blocks do this independently within each stratum, so a few strata beat many; cluster randomization is mandatory when the intervention is delivered to a group. Sample-size quick path without the numeric stack:

```bash
python3 scripts/sample_size_fallback.py --test proportion --baseline 0.05 --mde 0.20 --daily-traffic 4000 --table
```

Layout checks before running anything:
- For a sequence of stratum labels, `unit_id` is the original one-based input position, also when strata are interleaved. Join the schedule to the roster by that position and verify every subject ID appears exactly once. A dict input creates grouped planning slots, not an assignment of an existing roster. Missing stratum labels and duplicate cluster IDs are rejected.
- Central composite: the default `face="circumscribed"` puts axial points beyond the supplied low/high settings, which are not hard limits. If the ranges are physical limits use `face="inscribed"` or `"faced"` and recheck every row; never clip rows, because clipping changes the design geometry. Run the center points as independent, replicated runs (the wrapper default has only one, which gives no pure error), confirm the model matrix has full rank, and remember that center points check aggregate curvature but do not identify each quadratic term.
- The DOE wrappers shuffle run order globally. For split plots, plates, or a CCD run in separate batches, keep block IDs and randomize only within the permitted structure.

## The structural mistakes (cannot be fixed in analysis)

1. **Pseudoreplication:** 3 mice with 100 cells each is n = 3, not 300, for a treatment given to the mouse. Replicate and randomize at the level the treatment is applied; analyze with nesting (mixed model) or average to the unit.
2. **Confounding by a nuisance variable:** all treated on Monday and all controls on Tuesday confounds treatment with day. Block on or randomize across every nuisance factor you can name.
3. **No or broken randomization:** convenience assignment lets confounders in. Use a seeded schedule and follow it; keep allocation concealed.
4. **No proper control:** use concurrent (not historical) controls, vehicle or sham where relevant, a positive control to show the assay can detect an effect, and blinded outcome assessment.
5. **Batch effects mistaken for biology:** never let batch align with condition; spread each condition across batches and plate positions; include anchor samples per batch.
6. **Plate edge and position effects:** do not put all controls in the edge column.
7. **Aliasing ignored in fractional designs:** state the resolution and read the alias structure before concluding a factor has no effect (resolution III confounds main effects with two-factor interactions).
8. **Optimizing without curvature:** a two-level factorial alone cannot estimate pure quadratic terms and will miss an interior optimum; use a response-surface design and center points as a curvature check.
9. **Powering a different model than the one you will fit,** or only the primary endpoint while reporting interactions.
10. **Run order that follows treatment order:** randomize run order so drift (warm-up, reagent aging) is not confounded with factors.

## Verification

The design is done when all of these hold; report each with its evidence:
- The experimental unit, the replicate level and the nuisance factors are written down.
- `arm_balance(...)` (or the DOE table) shows the intended counts per arm, stratum or block; the seed and the schedule file are saved. Roster IDs map one to one to `unit_id`; balance is claimed only at completed-block boundaries; every CCD/Box-Behnken row is within feasible limits and the model matrix has full rank.
- For fractional designs the resolution and alias structure are stated.
- The sample-size statement lists every input (effect size and its basis, alpha, power, test, software version), the sensitivity range, and the dropout, clustering and multiplicity adjustments. A simulation-based figure also lists assumptions, number of simulations and the Monte Carlo interval, and a null simulation confirmed the rejection rate is near alpha.
- The stopping rule is fixed (fixed n or a registered sequential plan).
- The planned model includes blocks, strata, clusters and nesting.
- If hypotheses were drafted: `validate_hypothesis_schema.py` exits 0, and the prediction matrix, controls, evidence and claim-lint checks pass or list their remaining gaps. State that a passing validator checks declarations only.
- Anything not run (for example a script that needs a missing dependency) is reported as not verified.

## Pitfalls
- Inventing the effect size or copying an inflated pilot estimate; reporting a single n instead of a range. Do not shrink a pilot effect by an arbitrary factor: carry its uncertainty into a sensitivity range.
- Preregistering after looking at the data and calling it prospective. For an existing dataset record exactly what each analyst already saw; a later registration does not make those observations prospective, so name an untouched holdout or a new replication for any data-informed prediction.
- Post-hoc or observed power; one-sided tests without justification; confusing alpha with power.
- Forgetting dropout: power gives n analyzed, enroll `n / (1 - dropout)`.
- Treating a hypothesis as a finding, claiming novelty from a quick search, or writing causal verbs for associational designs.
- Rewriting a surprising result as an a priori prediction (HARKing); silently replacing the registration instead of appending dated deviations.
- Adaptive rules that use the unblinded effect without a pre-specified error-control method validated by end-to-end simulation.
- Skipping ethics, animal, biosafety or privacy gates because the design is otherwise ready; no script approval is a scientific, ethical or regulatory approval.
- A product experiment with a weekly cycle stopped after 3 days; round duration to whole weeks and check eligible traffic.

## References
- Fisher, The Design of Experiments (1935); Montgomery, Design and Analysis of Experiments; Hurlbert (1984) on pseudoreplication; Lakens (2022), Sample Size Justification; Platt (1964), Strong Inference.
