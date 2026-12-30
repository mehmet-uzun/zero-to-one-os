---
name: organic-chemistry-reasoning
description: "Organic chemistry problems: predict reaction products, arrow-pushing mechanisms, stereochemistry, retrosynthesis, NMR/IR/MS interpretation, SMILES, formula and unsaturation checks. TR: organik kimya, tepkime mekanizması, retrosentez, spektrum yorumu."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Organic Chemistry Reasoning

Solve organic chemistry problems from electron flow, driving force and atom bookkeeping instead of memorized named reactions, then verify every proposed structure with the bundled stdlib scripts.

Paths below (`scripts/...`, `references/...`) are relative to the directory that contains this SKILL.md.

## When to use

- Predicting the product of a reaction, or explaining a mechanism (substitution, addition, elimination, pericyclic, radical).
- Choosing regiochemistry and stereochemistry; tracking R/S through a multi-step sequence.
- Retrosynthesis and ring-forming disconnections.
- Deducing a structure from molecular formula, IR, 1H/13C NMR and MS.
- Designing or checking a SMILES string against MW, heavy-atom, valence-electron or charge constraints.
- Combustion analysis, degrees of unsaturation, crystal density sanity checks.

## When not to use

- Looking up measured properties of a named compound (boiling point, pKa, solubility): query a compound database instead of reasoning from memory.
- Drug-likeness, bioactivity or pharmacology questions: use a pharmacology resource or the drug-interaction-review skill.
- Inorganic or purely physical-chemistry calculations without an organic structure question.

## Steps

### 1. Predict a reaction product

1. **Find the reactive sites.** Electron-rich: lone pairs on N, O, S; pi bonds; carbanions; enolates. Electron-poor: carbon bonded to electronegative atoms (C=O, C-X), carbocations, atoms with empty orbitals. The reaction happens where the strongest nucleophile meets the strongest electrophile.
2. **Classify the bond change.** Ionic (electron pairs move; most solution chemistry), radical (heat plus peroxide, hv, NBS, initiators), pericyclic (heat or light with no other reagent; diene plus dienophile; sigmatropic shifts).
3. **Push the electrons.** Draw arrows from nucleophile to electrophile and check orbital overlap.
   - SN2 needs backside attack; SN1 allows either face.
   - Addition to C=C: Markovnikov via the more stable cation; anti-Markovnikov via radical or hydroboration.
   - Addition to C=O: nucleophile attacks carbon at about 107 degrees (Burgi-Dunitz).
   - E2 regiochemistry follows base size: bulky bases (KOtBu, LDA, DBU) give the Hofmann (less substituted) alkene; small bases (NaOEt, NaOMe, KOH) give Zaitsev (more substituted). Check base size before answering.
   - Multi-step ionic chemistry: write the full ionic equation at every step, track each cation and anion, use solubility (Ksp) and complex stability (Kf) to decide what precipitates, dissolves or complexes.
4. **Name the driving force.** Good leaving group (I > Br > Cl > F; tosylate, triflate), ring-strain relief, aromaticity gain, strong bond formation (C-O, C-F, H-O), gas evolution (CO2, N2). A reaction with no driving force does not go.
5. **Sanity-check the product** (see Verification).

Match reagents to a named pattern only after steps 1 to 4, using `references/named-reactions-retrosynthesis.md`.

### 2. Structure determination from reactions

- A hydrocarbon plus Br2 with no light and no catalyst is ionic addition (C=C or strained ring), not radical substitution. One Br per reacting carbon suggests addition or ring opening.
- A metal dissolving in a solution of its own higher-valent salt gives the intermediate oxidation state (comproportionation), not displacement.
- Combine the degree of unsaturation with functional-group tests (Br2 decolorization, KMnO4) to narrow candidates.

### 3. Interpret spectra

Start from the molecular formula, then combine data; never read one spectrum alone. If the NMR input is a raw FID rather than a peak list, process it first with `references/nmr-fid-processing.md` (phase, baseline and ppm calibration decide whether shifts and integrals can be trusted).

1. **Degrees of unsaturation** DoU = (2C + 2 + N - H - X) / 2. O and S do not count. 0 = saturated acyclic; 1 = one ring or one double bond; 4 = almost certainly a benzene ring; 2 = triple bond, two double bonds, or ring plus double bond.
2. **IR, three questions only.** Broad 2500-3500: O-H (very broad) or N-H (sharper, two peaks for primary amine). Strong sharp 1650-1750: C=O (ester about 1735, ketone about 1715, acid about 1710, amide about 1680). 2100-2300: triple bond or cumulated double bond.
3. **13C NMR: count signals.** Fewer signals than carbons means symmetry. Above 160 ppm carbonyl; 100-160 aromatic or alkene; 0-90 sp3.
4. **1H NMR: use all three pieces per signal.** Shift (aromatic 6.5-8.5, alkyl 0.8-1.7, alpha to C=O 2.0-2.7), multiplicity (n neighbors give n+1 peaks), integration ratio (3:2:1 on a C3 compound suggests CH3, CH2, CH).
5. **MS:** molecular ion gives MW and the nitrogen rule; M+2 pattern flags Cl or Br.
6. Propose a structure consistent with all data, then predict every signal back from the structure and compare.

### 4. Stereochemistry

- A stereocenter has four different substituents; trace each path outward until it differs. Ring carbons count when the two ring paths differ.
- R/S: rank by CIP priority, orient so priority 4 points away, read 1-2-3 (clockwise R). If 4 points toward you, read and flip.
- Outcome by mechanism: SN2 inversion; SN1 racemization; E2 needs anti-periplanar H and leaving group; hydroboration and catalytic hydrogenation add syn; bromination and epoxide opening add anti; Felkin-Anh for carbonyls with an alpha stereocenter.
- Relationships: enantiomers (mirror images), diastereomers (not mirror images, separable), meso (stereocenters plus internal mirror plane).
- For multi-step sequences run `scripts/stereochem_tracker.py` instead of tracking by hand.

### 5. Compute with the bundled scripts

Run them with `python3`; they print verification lines. All are stdlib only.

| Script | Use | Example |
|---|---|---|
| `scripts/smiles_verifier.py` | MW, heavy atoms, total atoms, valence electrons, formal charge of a SMILES, with optional constraint checks (no RDKit) | `python3 scripts/smiles_verifier.py --smiles "CC(=O)Oc1ccccc1C(=O)O" --mw 180.16 --heavy_atoms 13` |
| `scripts/degrees_of_unsaturation.py` | DoU from formula or atom counts, with interpretation and round-trip check | `python3 scripts/degrees_of_unsaturation.py --formula C6H6` |
| `scripts/molecular_formula.py` | Combustion analysis (empirical and molecular formula) and formula analysis (MW, DoU, composition) | `python3 scripts/molecular_formula.py --sample_g 0.2 --CO2_g 0.4874 --H2O_g 0.1998 --molar_mass 78` |
| `scripts/stereochem_tracker.py` | R/S through SN2, SN1, E1/E2, retention steps, Mitsunobu, racemization | `python3 scripts/stereochem_tracker.py --start R --reactions "SN2, oxidation, SN1"` |
| `scripts/crystal_validator.py` | Theoretical density from unit cell (all seven systems); batch mode with `--datasets file.json` finds the inconsistent dataset | `python3 scripts/crystal_validator.py --a 5.43 --b 5.43 --c 5.43 --Z 8 --MW 28.085 --density 2.329` |
| `scripts/molecular_complexity.py` | Bottcher molecular complexity from formula, bonds and rings | `python3 scripts/molecular_complexity.py --help` |
| `scripts/chemistry_facts.py` | Easily mis-remembered facts: allotropes (P, C, S, O), point groups (15 molecules), 24 reagents with selectivity and key distinctions | `python3 scripts/chemistry_facts.py --type common_reagents --reagent LiAlH4` |

Key formulas when no script fits: combustion moles C = CO2_g / 44.01, moles H = 2 x H2O_g / 18.015, oxygen by mass difference, ratio to smallest integer, scale by molar mass / empirical mass. Limiting reagent: equivalents = mass / (MW x stoichiometric coefficient); the minimum is limiting; theoretical yield = min equivalents x product coefficient x product MW.

### 6. Reason, look up, or compute

| Reason it through | Compute with a script | Look up |
|---|---|---|
| Products, mechanisms, spectra combination, stereochemical outcome, thermodynamic plausibility | DoU, combustion analysis, SMILES properties, stereochemistry tracking, crystal density | Physical constants, pKa, solubility, systematic-name to structure, bioactivity |

For lookups use a compound database or an IUPAC-name parser when one is available (see Requirements); otherwise state the value as unverified.

### 7. Design a SMILES from constraints

1. Estimate the formula from the MW, heavy-atom and valence-electron constraints.
2. Write a candidate SMILES.
3. Run `smiles_verifier.py` with every constraint. If any check fails, revise and re-run until all pass.

## Verification

Before reporting any answer:

- Valences correct (C 4, N 3, O 2, H 1, halogen 1) and formal charges balanced.
- Molecular formula balances: count every atom on both sides.
- DoU of the product is consistent with its structure (benzene ring = 4).
- Proposed SMILES passes `smiles_verifier.py` against all stated constraints.
- Numerical answers come from a script run, not mental arithmetic.
- Product is thermodynamically reasonable (no unjustified antiaromatic or highly strained species).
- Anything not computed or looked up is marked as unverified.

## Pitfalls

- Pattern-matching a named reaction without checking the reactive sites, then missing that the conditions favor a different pathway.
- Forgetting base size in E2 regiochemistry, or reading Zaitsev as always correct.
- Excess organometallic with a polyhalide replaces every leaving group; count equivalents.
- Assigning R/S with the lowest-priority group toward the viewer and forgetting to flip.
- Treating O and S as if they change DoU.
- Reading one spectrum alone; a structure must explain all of them.
- Interpreting integrals from a raw FID that was auto-phased or baseline-fitted through signals; a negative integral means rephase, never take the absolute value.
- Naming biaryl chains by counting rings loosely (three linked phenyls is a terphenyl, not a triphenylbenzene).
- Reporting a SMILES that was never verified.

## Requirements

- Python 3 standard library only for all bundled scripts.
- Optional, only for raw FID processing: `pip install nmrglue numpy scipy` (see the NMR reference). The bundled scripts stay stdlib only.
- Optional: a compound database or MCP server (name-to-structure, physical properties). Not needed for the reasoning workflow; free public databases exist, and no paid service is required.

## References

- `references/nmr-fid-processing.md`: raw 1D FID to phased, calibrated spectrum and signed integrals, with the acquisition evidence needed first.
- `references/named-reactions-retrosynthesis.md`: reagent-pattern decision table, retrosynthetic disconnections and carbon-counting rules.
