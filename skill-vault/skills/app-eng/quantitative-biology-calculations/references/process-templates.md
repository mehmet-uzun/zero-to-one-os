# Process templates and notes

Adapt, then run. Never report a number that was not executed.

## Templates

### 1. Exponential decay and growth

Covers drug clearance, radioactive decay, environmental persistence, bacterial growth, epidemic doubling. Only the rate constant and the decaying quantity change between applications.

```python
import numpy as np
def remaining(initial, half_life, t):          # growth: pass a negative half_life
    return initial * 0.5 ** (t / half_life)
def time_to_reach(initial, target, half_life):
    return half_life * np.log2(initial / target)
# 500 mg, t1/2 = 6 h, after 24 h -> 31.25 mg
# 20 mCi of a tracer, t1/2 = 6 h, after 12 h -> 5 mCi
# 100 ppm pesticide, t1/2 = 30 d, after 90 d -> 12.5 ppm
```

### 2. Conservation, dilution, mixing

`C1 * V1 = C2 * V2` (pass three knowns, solve the fourth). Mixing n streams: `sum(Ci * Qi) / sum(Qi)`. Serial dilutions multiply the factors. Check that the dilution factor and the final volume are consistent with the volume of stock added.

### 3. Threshold and equilibrium

When does a drug level fall below the therapeutic range, when is the herd threshold reached:

```python
from scipy.optimize import brentq
t_cross = brentq(lambda t: f(t) - target, lo, hi)     # f must change sign across [lo, hi]
```

### 4. Saturation and binding

Shape: `response = Rmax * C / (C + Kd)`. Fit with `scipy.optimize.curve_fit(model, C, y, p0=[max(y), np.median(C)])`, or use `scripts/enzyme_kinetics.py` for km_vmax, Hill and inhibition constants. Report fit quality, not only parameters. The Hill coefficient is empirical, not the number of binding sites.

### 5. Statistical comparison

`scipy.stats.chisquare(observed, expected)` for goodness of fit (HWE, Mendelian ratios; df = classes minus 1 minus estimated parameters); `ttest_ind(equal_var=False)` or `ttest_rel` for group comparisons; always give the effect size beside the p value.

### 6. Rate and dimensional analysis

`rate = amount / time`; `mass_rate = concentration * flow_rate`. Write units beside every number and cancel them explicitly.

### 7. Compartment models and R0

Basic SIR: `R0 = beta * N / gamma`. General: `R0 = transmission rate x infectious duration x susceptible contacts`. Derive by following one infected individual through all compartments.

## Epidemiology and diagnostics

- Herd immunity threshold `Hc = 1 - 1/R0`; with vaccine efficacy VE the required coverage is `Vc = Hc / VE`; effective reproduction number `Re = R0 * (1 - VE * coverage)`.
- Screening method for VE from field data: `VE = 1 - [PCV * (1 - PPV)] / [(1 - PCV) * PPV]`, where PCV is the proportion of cases vaccinated and PPV the proportion of the population vaccinated. `python3 scripts/epidemiology.py --type vaccine_coverage --R0 3.5 --PCV 0.3 --PPV 0.8`.
- NNT = 1 / absolute risk reduction (round up for reporting); also reports RR, RRR, OR.
- Diagnostic 2x2 gives sensitivity, specificity, PPV, NPV, likelihood ratios; PPV and NPV depend on prevalence. Bayesian update: pre-test odds times likelihood ratio equals post-test odds.
- Single-study R0 and VE values are uncertain; carry the uncertainty rather than a false precision.

## Pharmacokinetics notes

- Half-life `t1/2 = ln2 * Vd / CL`; elimination rate constant `k = CL / Vd`; steady state is reached after about 4 to 5 half-lives; loading dose `= target concentration x Vd / F`.
- Bioavailability F scales oral dose; multi-compartment drugs show a distribution phase before the terminal elimination phase, so a single half-life describes only the terminal slope.

## Radioactive tracers

Same exponential law as drug elimination, but the rate constant is a physical property of the isotope, not the patient. With parent and daughter nuclides use the Bateman equation (`scripts/radioactive_decay.py --parent_daughter`) and state which species the detector counts. Effective half-life combines physical and biological: `1/T_eff = 1/T_phys + 1/T_bio`.

## Environmental risk

Chain: soil concentration, soil-water partitioning with `Kd = foc * Koc`, plant uptake, daily intake per food pathway, average daily dose over body weight, hazard quotient `HQ = ADD / RfD`. HQ above 1 means the exposure exceeds the reference dose. Regression-based inputs (bioconcentration from log Kow, QSAR toxicity) are order-of-magnitude estimates; flag that.

## Clinical arithmetic (aids only)

Drip rate `= (volume / time) x drop factor`; BSA dose `= dose per m2 x BSA`; maintenance fluid by the Holliday-Segar weight bands; adult burn resuscitation by the Parkland formula (`4 mL x kg x %TBSA`, half in the first 8 hours from time of burn), pediatric under 30 kg by the Galveston formula (`5000 mL x BSA x %TBSA + 2000 mL x BSA` per day). Titrate to urine output and reassess; protocols and clinician verification govern.

## Combinatorics

Use `itertools.product` and `itertools.combinations` or a closed form, then verify the count. For n SNPs between two inbred strains: F1 is heterozygous at all n loci; F2 distinct haplotypes `2^n`, distinct diploid genotypes `3^n`; subtract the two parental haplotypes if "recombinant" or "novel" is asked.

## Neuron and physical models

Convert to SI (s, m, J, V) before computing; mixed ms and mV give silent factor-of-1000 errors. Integrate-and-fire firing rate depends on input current relative to threshold.
