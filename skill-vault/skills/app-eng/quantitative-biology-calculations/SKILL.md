---
name: quantitative-biology-calculations
description: "Numeric biology problems solved by script: dilution, decay and half-life, binding, pharmacokinetics, R0, enzyme kinetics, population genetics (HWE, Fst), dN/dS, codon counts. TR: nicel biyoloji hesabı, yarı ömür, popülasyon genetiği, kinetik."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Quantitative Biology Calculations

Map a numeric biology problem to its physical process, set up the algebra, compute with a script (never in your head), and check units, magnitude and back-substitution before answering.

Paths below (`scripts/...`, `references/...`) are relative to the directory that contains this SKILL.md. All scripts use the Python standard library only and run offline.

## When to use

- Dilutions, mixing, stock preparation, serial dilution (C1V1 = C2V2).
- Exponential decay or growth: half-life, doubling time, drug elimination, radioactive decay, environmental persistence.
- Saturation and binding: Michaelis-Menten, Hill, inhibition constants, receptor occupancy.
- Pharmacokinetics basics, dose and rate arithmetic, epidemiology (R0, herd immunity, vaccine coverage, NNT, diagnostic accuracy, Bayesian post-test probability).
- Population genetics: HWE, Fst, inbreeding, selection, drift, LD decay, mutation-selection balance, heritability.
- Sequence arithmetic: dN/dS, codon degeneracy and wobble, residue counts in a region, GC content, reading frames, read-trimming bookkeeping.
- Genetics combinatorics (haplotype and genotype counts).

## When not to use

- Drug-drug interaction or dosing safety review: use the drug-interaction-review skill. The clinical fluid and dosing scripts here are arithmetic aids only and never replace clinical judgment.
- Statistical modelling of omics data (use transcriptomics-analysis) or curve fitting of experimental data beyond the helper scripts (write the fit with scipy and report fit quality).
- Looking up a named constant or compound property from memory: retrieve it from a database or the user's data instead.

## Steps

1. **Name the physical process.** Almost every problem is one of these:

   | Process | Signature | Core math |
   |---|---|---|
   | Conservation, dilution, mixing | concentrations and volumes, streams | amount before = amount after; C1V1 = C2V2; mixed concentration = sum(Ci Qi) / sum(Qi) |
   | Exponential decay or growth | "half-life", "doubling time" | N(t) = N0 x 0.5^(t / t_half); time to target = t_half x log2(N0 / target) |
   | Saturation and binding | receptor, enzyme, adsorption | response = Rmax x C / (C + Kd); Kd is the concentration at half-maximal binding |
   | Threshold, crossover | "when does X equal Y" | set the two expressions equal and solve (brentq for non-algebraic cases) |
   | Rate and dimensional analysis | clearance, flux, dose rate, drip rate | output = input x time; mass rate = concentration x flow; arrange units so they cancel |
   | Spread through a population | R0, attack rate | herd immunity threshold = 1 - 1/R0; Re = R0 x susceptible fraction; required coverage = threshold / vaccine efficacy |
   | Population comparison | two groups, allele frequencies | an effect size (Fst, odds ratio, relative risk) plus a measure of reality (p value, interval) |
   | Compartment models | SIR, SEIR, PK compartments | R0 = beta x N / gamma (basic SIR); trace one infected individual through all compartments |

2. **Extract every given with units.** Write down what the question asks for, exactly, including the unit and the requested precision. Convert to one unit system (SI) first; mixed ms and mV or mg and g produce silent factor errors.
3. **Solve algebraically, then substitute numbers.**
4. **Compute by script.** Use a bundled script when one fits (table below); otherwise write a short Python snippet and run it. Counting and enumeration problems (haplotypes, genotypes, specimens) are always run with `itertools` or an exact formula, never counted by eye.
5. **Check:** substitute the answer back (rate x time equals total volume; coverage x efficacy exceeds the herd threshold; activity divided by remaining fraction recovers A0), confirm units cancel and the magnitude is physically reasonable.
6. **Report with the assumption and uncertainty.** One-compartment decay assumes mono-exponential elimination (many drugs are biexponential); regression-based estimates are order-of-magnitude; one SNP's Fst or one measurement's Kd is noisy. Say which assumption dominates the uncertainty.
7. **Format.** Match the precision and notation of the data in the question and give the unit; give a plain number when only a number is asked.

### Bundled scripts

| Script | Modes and example |
|---|---|
| `scripts/enzyme_kinetics.py` | `--type km_vmax` (Lineweaver-Burk and nonlinear), `hill`, `ki` (competitive, uncompetitive, noncompetitive): `python3 scripts/enzyme_kinetics.py --type km_vmax --substrate "1,2,5,10,20" --velocity "0.5,0.8,1.2,1.5,1.7"` |
| `scripts/radioactive_decay.py` | forward (`--A0 --half_life --time`), reverse (`--target`), parent-daughter Bateman (`--parent_daughter`); half-lives in hours: `python3 scripts/radioactive_decay.py --A0 8 --half_life 67.3 --time 72` |
| `scripts/epidemiology.py` | `--type r0_herd`, `vaccine_coverage`, `nnt`, `diagnostic`, `bayesian`: `python3 scripts/epidemiology.py --type r0_herd --R0 3.5 --VE 0.90` |
| `scripts/popgen_calculator.py` | `--type hwe` (chi-square, df = 1), `fst`, `inbreeding` (pedigree types), `haplotypes`: `python3 scripts/popgen_calculator.py --type hwe --AA 50 --Aa 40 --aa 10` |
| `scripts/dnds.py` | Nei-Gojobori dN/dS with Jukes-Cantor correction on two codon-aligned CDS (FASTA files or `--seq1/--seq2`); returns null for dN/dS when dS is zero or saturated: `python3 scripts/dnds.py --seq1 ATG... --seq2 ATG...` |
| `scripts/amino_acids.py` | `--type codon_table`, `amino_acid` (`--name` or `--code`), `count_codons`, `wobble`; codon usage frequencies are human only: `python3 scripts/amino_acids.py --type wobble --anticodon IAU` |
| `scripts/translate_dna.py` | translate in all three forward frames and pick the longest ORF: `python3 scripts/translate_dna.py "ATGCCC..."` |
| `scripts/sequence_tools.py` | `count_residues`, `count_region` (1-based inclusive), `gc_content`, `reverse_complement`, `stats`: `python3 scripts/sequence_tools.py --type count_region --sequence "MAC..." --start 5 --end 20 --residue C` |
| `scripts/env_risk_assessment.py` | soil contaminant to food pathway hazard quotient (Kd = foc x Koc, then daily intake per pathway, HQ = sum of intake / body weight / reference dose) |
| `scripts/fluid_calculations.py`, `scripts/burn_fluids.py` | drip rate, BSA dosing, maintenance fluid (Holliday-Segar), dilution; Parkland and Galveston burn formulas. Arithmetic aids with a printed notice; they do not replace clinical protocols |

Run `python3 scripts/<name>.py --help` for flags. Every script prints a verification line (recomputed value); read it.

### Domain notes

- **Population genetics formulas** (selection, drift, LD decay, mutation-selection balance, F-statistics, heritability, Mendelian crosses, Hfr mapping): `references/popgen-formulas.md`.
- **Sequence arithmetic and comparative genomics** (dN/dS interpretation, ortholog type, paired-end trimming counts, multimer scaling, codon tables, wobble): `references/sequence-arithmetic.md`.
- **Epidemiology and PK specifics** (R0 versus Re, vaccine coverage derivation, NNT, diagnostic 2x2, Bayes, tracer decay): `references/process-templates.md`.

## Verification

- Every numeric result comes from a script run or an exact formula executed in Python in this session.
- Units are written next to each given and the final answer; a unit-cancellation check was done.
- The answer was substituted back into the original statement and reproduces the givens.
- Order of magnitude is plausible (state the sanity reference).
- Assumptions (mono-exponential decay, random mating, equal sex ratio, no selection) and the main uncertainty are stated.
- Anything that needed a looked-up constant is labelled with its source or marked unverified.

## Pitfalls

- Unit mismatch (mg versus g, mL versus L, hours versus seconds); half-life units must match the time axis (the radioactive script expects hours).
- Treating a biexponential drug decline as single-exponential without saying so.
- R0 versus Re: R0 assumes a fully susceptible population.
- Using Hardy-Weinberg expectations when the sample violates random mating (excess homozygotes suggest inbreeding or population structure).
- Pooling dN/dS conclusions from a single pair with too few synonymous sites; null dN/dS means undetermined, not zero.
- Reporting trimmed read pairs as reads (see `references/sequence-arithmetic.md`).
- Forgetting the subunit count for homomeric complexes.
- Counting by hand instead of enumerating.
- Mixing the clinical scripts into patient decisions.

## Requirements

- Python 3 standard library for all bundled scripts. Optional: `scipy` for curve fitting and root finding in your own snippets.
- Optional: a compound or variant database for constants (half-life, molecular weight, Kd, log Kow, allele frequency). No paid service is needed; without one, ask for the value or mark it unverified.

## References

- `references/process-templates.md`: reasoning patterns, code templates, epidemiology and PK notes.
- `references/popgen-formulas.md`: population and quantitative genetics formulas, crosses, mapping.
- `references/sequence-arithmetic.md`: dN/dS, orthology, trimming counts, multimers, codons.
