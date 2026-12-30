# Verification ladder: details

## Unit and basis checklist

| Area | Convention to fix and write down |
|---|---|
| Temperature | kelvin for kinetics, thermodynamic databases and battery parameters; Celsius only where a tool explicitly takes it (seawater carbonate chemistry: in situ Celsius) |
| Pressure | pascal for gas reactors and TDB equilibria; sea pressure in dbar for seawater (0 at the surface, not 1 atm) |
| Time | seconds unless the model states its own unit; compare like with like on the time axis |
| Amount | mole amounts normalize to mole fractions; mass fractions are a different input; weight percent must first be divided by 100 and converted: `x_i = (w_i/M_i) / sum_j(w_j/M_j)` (50 wt% of a heavier element is not 0.5 atomic fraction) |
| Concentration | amount per volume versus amount per mass (micromol per kg seawater is not per litre); species with amount-only semantics change meaning under replay |
| Phase fractions | molar fractions are native; mass fraction needs `NP*M/sum(NP*M)`; volume fraction needs densities; microscopy area fractions need an explicit conversion |
| Electrochemistry | positive current discharges in many tools; C-rate times the stated nominal capacity gives amperes; cell versus battery voltage differ for series strings; net discharge capacity is signed charge, not throughput or state of health |
| Chemistry scales | pH scale (total, seawater, free, NBS) belongs to the measurement method, not a guess; pCO2 and fCO2 are different quantities; TA and DIC are conserved in a closed sample under temperature or pressure change |
| Sampling density | `pdens`, mesh points, output spacing are numerical controls, not physical inputs |

## Refinement design

| Run | Change |
|---|---|
| baseline | configured settings |
| finer_output | half the output spacing, same solver controls and horizon |
| tighter_solver | relative and absolute tolerances divided by ten; halve the maximum step |
| longer_horizon | double the horizon with the original spacing |
| refined_mesh | double every spatial point count, at the tight tolerances |

- Compare derived observables (delay, voltage at event times, phase amount, pH) and event times, not just trajectories.
- A derivative maximum can be sampled coarsely even with tight integration: output spacing and solver tolerance are separate controls.
- Voltage and similar curves: compare over the shared elapsed interval of each step, to avoid interpolating across current discontinuities; report event-time differences separately.
- Typical outcome to expect honestly: tightening tolerances may change a voltage by microvolts while doubling the mesh changes it by millivolts; do not claim sub-millivolt mesh accuracy from one doubling.
- Record the tolerance you required (for example 1% relative change of delay) before looking at the runs. Write results as JSON (`{"baseline": {...}, "finer_output": {...}}`) and run `refine`.
- Phase equilibria: doubled `pdens` tests one density change only; also repeat near transitions with finer temperature steps, compare alternative candidate phase sets, and inspect nearby conditions. Degenerate phase fractions at invariant points can be nonunique while Gibbs energies agree.

## Conservation and sanity tolerances (diagnostics, adjust to the problem)

- Mass relative drift below 1e-8; elemental mass fraction absolute drift below 1e-8.
- Conserved energy: internal energy for constant volume, enthalpy for constant pressure; scaled drift `|E-E0| / max(|E0|, 1 J)` below 1e-6.
- Species mass-fraction sum error below 1e-8; mass fractions above -1e-10.
- Integrated charge: current times duration equals the change in capacity; the reverse step returns the net value to zero.
- Phase amounts sum to one; the reconstructed bulk composition equals the requested one (some solvers clip independent fractions to [1e-10, 1-1e-10], so a tighter tolerance can fail at an endpoint: report the adjustment).
- DIC species balance: dissolved CO2 + bicarbonate + carbonate equals DIC, all nonnegative.
- These checks reveal numerical problems; they do not measure kinetic-model uncertainty or detect a poor mechanism.

## Analytic and independent references

- First-order decay `A(t) = exp(-k t)`, `B = 1 - A`: compare a trajectory to the formula within a stated tolerance and check `A+B` conservation.
- Ideal-solution binary common tangent: equal chemical potentials give closed-form phase compositions and a lever-rule fraction.
- Closed adiabatic reactor: final state against a separate equilibrium calculation at the same conserved quantities (UV for constant volume, HP for constant pressure).
- Charge integral for constant-current steps; single-solver round trips (solve from a pair of inputs, then recover the inputs).

## Replay rules

Reload the exported archive or snapshot in a fresh process, run it, and compare every selected value with the direct run (`scripts/verify_model.py replay`). Check that references inside archives (for example element paths) resolve to the exported files. Replay catches serialization and bookkeeping errors only.

## Report template

1. Question and exact observable definition, with units.
2. Environment: tool and package versions, platform, container digest if used.
3. Inputs: file hashes, model or mechanism snapshot hash, parameter set and source, validated range.
4. Settings: tolerances, mesh, horizon, output spacing; every numerical change made.
5. Results with the refinement table and the conservation table.
6. Independent reference or replay result.
7. Scope limits and unvalidated physics; comparison with measurements and residual structure if any.
8. Verdict in three separate lines: numerically resolved (yes or no), conservation (pass or fail), model validity (not assessed, or assessed against what).
