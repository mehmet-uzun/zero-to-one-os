# Sequence arithmetic and comparative genomics

Retrieve sequences, coordinates and domain boundaries from a database or the user's files; never reconstruct them from memory. Then compute with the scripts.

## dN/dS

`scripts/dnds.py` implements the Nei-Gojobori (1986) estimator with Jukes-Cantor correction on two in-frame, codon-aligned coding sequences of equal length (multiple of 3). It returns site counts, differences, pN, pS, dN, dS, dN/dS and an interpretation. For divergent pairs, align the proteins and back-translate the alignment to codons first.

Interpretation:

| dN/dS | Reading |
|---|---|
| well below 1 | purifying selection, functional constraint |
| about 1 | neutral evolution or relaxed constraint (possibly lost function in that lineage) |
| above 1 | positive selection, faster divergence than neutral expectation |

- `null` dN/dS means dS is zero or the correction is not defined (too few or too many substitutions); report it as undetermined, not as zero or infinity.
- Do not interpret a single high-divergence pair with few synonymous sites.
- Low conservation in one lineage is either relaxed selection or positive selection; use dN/dS to decide before concluding loss of function.

## Orthology and conservation

- Relationship type shapes interpretation. 1:1 orthologs are the highest-confidence functional equivalents. 1:many means duplication in the target lineage; copies may be subfunctionalized or neofunctionalized, so do not assume both keep the full ancestral role. Many:many requires pairwise paralog analysis.
- Conservation depth predicts constraint: present across vertebrates suggests a fundamental process; mammal-only suggests specialization; primate-only or human-only suggests a recent acquisition. High conservation is not the same as essentiality.
- Highly conserved positions (PhastCons above 0.8, GERP RS above 4) are under constraint, and mutations there are disproportionately pathogenic; mammalian PhastCons above 0.5 in non-coding sequence suggests a candidate regulatory element.
- Absence of an ortholog is a finding, not an error. Before concluding a gene is lineage-specific check relaxed-threshold homology search, a highly divergent ortholog, and whether the family evolves fast (immune, olfactory, reproductive genes). A fragmented assembly can create spurious missing orthologs.
- Annotation gaps (fewer GO terms in a less-studied species) reflect annotation bias more than divergence; base conservation claims on shared terms.
- Mouse is a disease-model candidate when the ortholog is 1:1 and its phenotypes recapitulate the human disease; flag divergence.

## Paired-end read trimming bookkeeping

Trimmomatic PE classifies each input pair as both surviving (B), forward only (F), reverse only (R) or dropped (D). The summary reports pairs. Convert to the unit the question asks for, then sum across all samples:

| Question | Formula per sample |
|---|---|
| reads completely discarded (in no output file) | `F + R + 2 * D` |
| read pairs dropped (both mates failed) | `D` |
| individual R2 reads lost with R1 kept as singleton | `F` |
| individual R1 reads lost with R2 kept as singleton | `R` |
| reads surviving in any output | `2 * B + F + R` |

Reporting only D as "reads discarded" understates the answer: D counts pairs and ignores the lost mate in F and R.

Coverage depth: `samtools depth -a aln.bam | awk '{s+=$3; n++} END {print s/n}'`; the `-a` flag includes zero-coverage positions, otherwise the mean is biased upward. Group by `$1` for per-chromosome depth.

## Residue counting and multimers

1. Identify the exact protein (subunit and species); gene families such as ligand-gated channel subunits are easily confused.
2. Get region boundaries from annotated features (transmembrane, domain, region) in a database; do not estimate them.
3. Count with code: `python3 scripts/sequence_tools.py --type count_region --sequence "<seq>" --start 318 --end 440 --residue C` (1-based, inclusive).
4. Read the question for "homomeric", "pentamer", "tetramer", "dimer": count in one subunit and multiply by the subunit number (pentamer 5, tetramer 4, dimer 2). "In the linker domains" (plural) means across all subunits of the complex.

## Reading frames and translation

Do not guess the frame: `python3 scripts/translate_dna.py "ATG..."` translates all three forward frames and reports the longest ORF. If every frame has early stops, the sequence may be non-coding, reversed (try the reverse complement with `sequence_tools.py --type reverse_complement`) or contain errors. The longest uninterrupted ORF is usually correct; an initial ATG suggests frame 1 but verify.

## Genetic code, degeneracy, wobble

Verify with `python3 scripts/amino_acids.py --type codon_table` before stating degeneracy (distribution 1, 2, 3, 4, 6 codons per amino acid; stop codons amber UAG, ochre UAA, opal UGA). Its codon-usage frequencies are human only; for another organism use a taxon-specific codon usage table.

Anticodon-codon pairing is antiparallel. The 5' base of the anticodon (position 34, wobble) pairs with the 3' base of the codon:

| Anticodon 5' base | Codon 3' base read |
|---|---|
| C | G only |
| A | U only (rare in bacteria) |
| U | A or G |
| G | C or U |
| I (inosine) | U, C or A |

A four-codon family needs only two tRNAs (one with I reading three codons, one with C or U for the rest). Check with `--type wobble --anticodon IAU`.

Amino-acid properties (mass, side-chain pKa, polarity, charge at pH 7, Kyte-Doolittle hydrophobicity) come from `--type amino_acid --code C`, not from memory.

## Peptide and foldamer helix naming

The number in a helix name is the number of atoms in the hydrogen-bonded ring. Alpha helix (3.6 residues per turn, i to i+4), 3_10 helix (3 per turn, i to i+3), pi helix (4.4 per turn, i to i+5). Beta-peptide helices: 14-helix, 12-helix, 10-helix, 8-helix; ring size of a cyclic beta-amino acid sets the type (4-membered gives 10-helix, 5-membered such as ACPC gives 12-helix, 6-membered such as ACHC gives 14-helix; acyclic beta3 residues default to 14-helix). Mixed alpha/beta 1:1 foldamers form an 11-helix or a 14/15-helix; longer sequences prefer 14/15.
