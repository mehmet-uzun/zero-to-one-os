# Solver-specific notes

Versions below are those the notes were verified against at source review. Always record the installed version and check signatures with `--help` or docstrings; later releases may change names.

## Cantera (homogeneous ignition)

Scope: closed, adiabatic, homogeneous ideal-gas reactor with a known mechanism, initial T, P and mole composition; constant volume or constant pressure. Not a flame solver or reactor-network builder.

- Check the phase is ideal-gas and every reactant, diluent and tracked species exists. Preserve mechanism source, version, citation, modifications; for custom YAML with imports keep the dependency files too; custom Python rate extensions need their original code to replay.
- Delay definition: time of the global maximum of the finite-difference `dT/dt` on a uniform output grid, reported only if the temperature rise reaches a stated minimum and the maximum lies at least two samples from each boundary; otherwise null with a reason. An OH peak, OH* onset, fixed temperature rise and pressure-based delay are different observables; species-based delays must say mole or mass fraction. Two-stage ignition: the global maximum picks the strongest peak, so report first-stage delay with a separate event detector.
- Use `clone=True` on the reactor and read evolving properties from `reactor.phase`; the original solution keeps the initial state. `advance(t)` takes an absolute time.
- Refinement set: baseline, half output spacing, tolerances divided by ten with half the maximum step, double horizon. Calculation example verified: H2/O2/Ar 2:1:7 at 1000 K, 101325 Pa, constant volume, delay about 0.313 ms with the dT/dt definition; final temperature agreed with a UV equilibrium. These are package regression values, not experimental data.
- Check that saved states stay within the species thermodynamic temperature bounds (`min_temp`, `max_temp`). Small mass, energy and element residuals do not detect a poor mechanism, missing pathways or wrong third-body efficiencies.
- Model boundaries: shock tubes, rapid compression machines and engines need volume histories, heat transfer or non-ideal equations of state; those are physics changes, not tolerance changes.

## PyBaMM (battery experiments)

Scope: single-cell constant-current charge, discharge and rest; SPM or DFN; isothermal; no aging, plating, mechanics or pack control; CCCV, power control and thermal models need extra validation.

- Protocol fields: model, parameter set, initial SOC in (0, 1], temperature in kelvin, sample period, steps with duration, C-rate and optional voltage cutoff within the set's cutoffs. Positive current discharges. A cutoff must lie below the loaded starting voltage for discharge and above it for charge; reject skipped or infeasible steps instead of presenting a partial protocol.
- C-rate uses the set's nominal capacity (changing it changes the current but not electrode geometry).
- Reject unknown or contradictory parameter overrides: initial concentrations (SOC replaces them), current function (steps replace it), temperatures (use one explicit temperature). Only existing numeric parameters may be overridden; do not inject functions or executable code through JSON.
- Snapshot the base parameters after SOC initialization and keep the protocol with it.
- Three runs: baseline (rtol 1e-6, atol 1e-8), tight tolerances (1e-8, 1e-10) on the same mesh, doubled mesh at tight tolerances. Reference case: Chen2020 SPM, 80% SOC, 0.5C discharge 600 s, rest 120 s, charge 600 s; integrated charge 0.4166667 Ah then net zero; tolerance change about 1 microvolt; mesh 20 to 40 changed voltage about 2.17 mV.
- Measurements CSV: `time_s, voltage_V, current_A`, finite, strictly increasing time, within the simulated interval (no extrapolation). Residuals are prediction minus measurement, with the current mismatch; a small voltage error under mismatched current validates nothing.
- Public reference datasets exist but may have a different cell, columns and units than the parameter set; hash what you download and check before building a comparison. Disable usage telemetry before importing.

## pycalphad (TDB equilibria)

Scope: equilibrium phase fractions and compositions at fixed bulk elemental mole composition, pressure and a list of temperatures; no kinetics, no metastable microstructures, no phases missing from the database.

- Record the database source, assessment, license, valid temperature, pressure and composition ranges; a hash identifies bytes, not assessment quality. Use the user's assessed database for real alloys; a teaching ideal binary is not Cu-Ni metallurgy.
- Select phases deliberately and record exclusions (they make the result a metastable constrained one). Include the vacancy component where sublattice models need it; do not select both partners of a coupled order/disorder model as separate candidates.
- Specify exactly N-1 independent mole fractions and one dependent non-vacancy element; do not silently normalize. Convert weight percent first.
- Phase amounts `NP` are molar at N=1; `GM` and `HM` are per mole of non-vacancy atoms, in J/mol; the system Gibbs energy repeated per vertex is not an individual phase energy. Same-phase miscibility gaps carry two composition sets with the same name: keep both; vertex indices are not persistent phase IDs. Pass sampling options through `calc_opts` (unused keyword arguments only warn).
- Checks: finite Gibbs energy, phase fractions sum to one, bulk reconstructed from phase compositions, stable under doubled `pdens`; verified analytically on an ideal binary (common tangent, lever rule, both single-phase limits). Database coverage, omitted phases, reference states and extrapolation can dominate error even when two numerical runs agree; there is no confidence interval from `pdens` alone.
- Databases load from local files or text; there is no URL download shortcut.

## Tellurium, RoadRunner and SBML (kinetic experiments)

Scope: deterministic reaction-network trajectories and constant-global-parameter scenarios from a local model; exports each scenario's SBML and a SED-ML/COMBINE archive and replays it.

- Inspect compartments, species, initial conditions, boundary species, reactions, parameters, rules and events. Distinguish a mechanistic kinetic model from a flux-balance reconstruction. Record model source, version, literature parameters.
- Units: reaction rates have amount per time; species may be concentration or amount (`hasOnlySubstanceUnits`); `k*A*cell` converts a concentration dependence into amount per time in a fixed-volume model. SBML consistency checks report undefined units as indeterminate: never assume SI.
- Select concentration outputs; reject amount-only selections, zero-dimensional compartments and rate-rule models in a simple harness (they need a separate tolerance workflow; scalar tolerances can order differently from states).
- Fresh SBML for every scenario; changes to species initial values, compartment volume, assignment rules or time-varying inputs are explicit model changes with their own tests.
- Absolute tolerance in some RoadRunner releases is a scalar adjustment factor for state tolerances, not a uniform concentration error bound: inspect the effective vector. Check solver sensitivity by repeating at stricter tolerances.
- Reference check: A -> B with k = 0.2 per second matched `exp(-k t)` within about 2e-8 and conserved A+B within 1e-10; replay of the generated archive matched the direct run. Never clip negative concentrations.
- Parse diagnostics of SED-ML are not a certificate of cross-simulator compatibility.

## PyCO2SYS (seawater carbonate chemistry)

Scope: two independent measured carbonate variables to a speciation table, mineral saturation and Revelle factor; seawater only (not freshwater, porewaters with large unknown alkalinity, brines outside the constant's calibration, or reaction-transport).

- Units: TA, DIC and nutrients in micromol per kg seawater; practical salinity; in situ temperature in Celsius; sea pressure in dbar; pH with its declared scale; pCO2 and fCO2 in microatm. Supply phosphate and silicate explicitly (zero is an assumption, not a missing-data code). Two independent inputs only (pCO2 plus fCO2 is not independent). With three or more, solve independent pairs and compare the predicted third parameter against its measurement and uncertainty; do not average inconsistent solutions.
- Constants: choose the study's convention explicitly (for example Lueker et al. 2000 for 2 to 35 C and salinity 19 to 43; Waters et al. 2014 for 0 to 45 C and 0 to 45). Check both measurement and output conditions against the range; flag boundary values. Borate option (Uppstrom 1974 or Lee et al. 2010) does not handle altered boron to salinity ratios.
- Closed-sample condition correction: input conditions are the measurement conditions (never set a laboratory pH's temperature to the ocean temperature); request output temperature and pressure for the result; TA and DIC stay constant, pH and gas quantities change. Gas results at nonzero pressure may lack hydrostatic corrections: flag them, do not compare directly with pressure-corrected sensor data.
- Checks: finite outputs, DIC species balance within 1e-8 relative or 1e-6 absolute micromol/kg, nonnegative species, pH-scale equivalence, round trips over independent pairs. Verified regression: TA 2300, DIC 2000, salinity 35, 25 C, 0 dbar gives total pH about 8.0459, pCO2 about 397 microatm, aragonite saturation about 3.39 for constants option 10 (regression checks, not field benchmarks).
- Uncertainty: propagated standard uncertainties assume independent input errors and treat unlisted inputs and constants as exact. This is a conditional budget, not accuracy; covariance, constants uncertainty and Monte Carlo need a tailored propagation. Omega below 1 is thermodynamic undersaturation, not a dissolution rate. A closed equilibrium alone says nothing about air-sea flux or carbon removal.
