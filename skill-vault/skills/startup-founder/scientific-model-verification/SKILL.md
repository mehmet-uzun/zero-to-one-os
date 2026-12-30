---
name: scientific-model-verification
description: "Verify numerical scientific and engineering model runs (ODE, reactor, battery, equilibrium, kinetic, carbonate chemistry): units, refinement, conservation, analytic and replay checks. TR: simülasyon doğrulama, çözücü yakınsama, korunum kontrolü, model sonucu güvenilir mi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Scientific Model Verification

Take a run of an ODE, PDE or equilibrium solver (reactor, battery, phase diagram, reaction network, carbonate system, and similar) and prove that the numbers are right before anyone interprets them. Numerical success is not model validity; this skill checks the first and states the limits of the second.

## When to use

- Running or reviewing a simulation from Cantera, PyBaMM, pycalphad, Tellurium/RoadRunner (SBML), PyCO2SYS, or any comparable solver, and deciding whether the result can be trusted.
- A reported value (ignition delay, voltage curve, phase fraction, pH, concentration trajectory) must come with convergence, conservation and provenance evidence.
- Comparing a model with measurements and needing a fair residual analysis.

## When not to use

- Closed-form or hand-derivable arithmetic (dilution, half-life, kinetics fits): quantitative-biology-calculations computes it by script.
- Statistical modelling, fitting uncertainty, hypothesis tests: statistical-analysis. Machine-learning evaluation: production-ml-engineering.
- Choosing the physics or the mechanism for a new problem: that is modelling, not verification; this skill only audits what was chosen.
- Speed tuning of a solver: measured-optimization. Making publication figures: publication-figures.

## Steps

1. **Pin the environment.** Use a separate virtual environment or container. Record the installed tool versions with `scripts/verify_model.py provenance`; verify the API against the installed version's `--help` or docstrings instead of a remembered signature (parameters and function names move between releases). Pin versions in what you deliver; when a pin ages, write "verify the installed version" rather than silently upgrading.
2. **Define the observable.** Name exactly what is computed: for example "time of the global maximum of dT/dt", not "ignition time"; cell voltage versus battery voltage; molar versus mass phase fraction; total-scale pH. Different definitions give different numbers.
3. **Write the unit and basis table before running.** Every input with its unit and basis (see the checklist in `references/verification-ladder.md`): kelvin not Celsius, pascal, seconds, mole versus mass fractions, weight percent converted to mole fraction, per kg seawater not per litre, sea pressure in dbar, pH scale, C-rate relative to the stated nominal capacity.
4. **Hash and record.** Hash input and model files (mechanism, database, parameter set, SBML, protocol, config) and record package versions, solver settings, grid and horizon. Keep a snapshot of the model actually loaded, not just the file name.
5. **Start every scenario from a fresh model object.** A new reactor, a new SBML load, a new simulation, so earlier final states cannot leak into the next condition. Write results to a new output directory; never overwrite.
6. **Baseline, then refine.** Run the baseline and then separately: finer output spacing or time grid, tighter solver tolerances (and smaller maximum step), longer horizon, doubled spatial mesh (with tight tolerances). Solver error and discretization error are different; isolate them by changing one factor at a time. Compare the quantities that matter with `scripts/verify_model.py refine`. One refinement does not prove convergence; refine again when the change is not small compared with the accuracy the question needs.
7. **Check conservation and sanity.** Mass, element masses, the conserved energy of the reactor type, charge integrated from current, species or phase sums, bulk composition reconstructed from phase compositions. Do not clip negative concentrations or fractions to hide a problem; treat a violation as a model or solver defect (`scripts/verify_model.py conserve`).
8. **Check against something independent.** An analytic solution (first-order decay, ideal binary common tangent and lever rule), a second equilibrium calculation of the final state, an integrated charge, a published benchmark in the stated condition range. Compare numerically with `scripts/verify_model.py replay`.
9. **Replay what you export.** Reload the exported archive, SBML, parameter snapshot or mechanism snapshot and match it against the direct result; a replay that matches proves reproducibility, not correctness.
10. **Treat boundaries honestly.** A maximum on the edge of the time window is unresolved, not a result; never extrapolate beyond the horizon. "Threshold not reached" does not mean "never ignites". An observable that depends on a requested cutoff must show the actual termination reason.
11. **State scope.** List what the model leaves out (heat loss, real-gas effects, surfaces, degradation, thermal effects, missing phases, activity corrections, kinetics) and the validated range of the mechanism, database or parameter set. Numerical agreement says nothing about those.
12. **Compare with measurements last.** Check current, time origin, temperature, state of charge and units first. Do not fit a time shift or parameters to improve a curve unless that is an explicit fit with uncertainty and independent validation. Report residual structure (rest, charge, discharge), not one score; oversampled phases dominate an unweighted RMSE.

## Verification

- Provenance JSON exists with hashes, versions, observable definition and units.
- `refine` reports `numerically_resolved: true` for every reported quantity, with the grid, tolerance and horizon written next to the value.
- `conserve` passes (energy, mass, sums, lower bounds) with limits stated, and no values were clipped.
- At least one independent reference or replay matches within a stated tolerance.
- The final report lists the scope limits and what remains unvalidated.

## Pitfalls

- Reporting a value that was computed once on one grid and one tolerance.
- Reading the original model object as the evolved state (for example the source solution instead of the reactor's phase).
- Comparing runs whose output grids differ or that were started from different states.
- Using stale or mismatched units: Celsius, litre-based concentrations, wrong pH scale, percent as fraction, weight percent as atomic fraction.
- Trusting a smooth curve or a zero replay error as evidence of correct physics.
- Loading user-supplied mechanism, database or extension files as if they were data only: custom rate extensions and Python hooks can execute code. Treat them as untrusted input, review them, and run in an isolated environment.
- Installing a solver stack with unpinned downloads; use version-pinned installs from the official package index and review what is pulled in.
- Silently tuning tolerances until two runs agree.

## Requirements

- Python 3.9+. `scripts/verify_model.py` is standard library only, offline and needs no package installs.
- The solver you are verifying (Cantera, PyBaMM, pycalphad, Tellurium, PyCO2SYS, and so on) is free software, installed from the official index into its own environment; installation needs network access only once. PyBaMM can send usage telemetry; disable it with the documented environment variable before import. No paid service.

## References

- `references/verification-ladder.md`: unit and basis checklist, refinement design, conservation tolerances, replay rules, reporting template.
- `references/solver-notes.md`: Cantera, PyBaMM, pycalphad, Tellurium/SBML and PyCO2SYS specifics and traps.
- Script help: `python3 scripts/verify_model.py --help`; each subcommand has its own `--help`.
