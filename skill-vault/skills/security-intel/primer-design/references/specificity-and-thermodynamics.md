# Specificity and thermodynamics

Specificity is a claim about named sequences, search settings and assay conditions. A favorable thermodynamic score or a clean search of an incomplete reference does not establish a unique biological product.

## Reference universe

Write a manifest before screening: source, accession.version or assembly release, annotation release, retrieval date, SHA-256, record IDs, lengths, topology, and which wanted and background molecules it covers.

| Assay | References to include |
|---|---|
| Genomic locus | assembly; alternate and unplaced sequence and relevant haplotypes when required |
| Transcript assay | intended and excluded isoforms; related genes and pseudogenes; genomic DNA as a separate check |
| Plasmid or cloning | complete construct, parental vector, inserts, plausible host background |
| Family-wide detection | explicit intended collection plus near-neighbor negatives |
| Mixed sample | target plus likely host and other background |

Document omitted components. Do not shrink the reference to the design window to speed the screen. Keep distinct identifiers: several loci with the same amplicon sequence stay several loci.

## What `scripts/screen_primers.py` establishes

- Exhaustive ungapped search: every full-length window on both strands under the configured total-mismatch and 3'-mismatch limits (defaults: 2 total, 0 in the last 5 bases). Completeness holds only for the supplied reference, the implemented geometry and the bounded model; indels, longer products, absent haplotypes and unknown bases are not dismissed.
- Product geometry: nonoverlapping, inward-facing hits, F/R, R/F, F/F and R/R, product from the upstream primer's outer 5' boundary to the downstream primer's outer 5' boundary, size inclusive of both primers. Keep the intended size range separate from `--max-product`, the largest unintended product screened; set the latter from plausible competing products.
- Fail closed: a comparison, hit or product cap makes the run exit 2 and write no report. Raise a cap deliberately or switch method; never read a truncated list as a pass.
- Status: `potential_off_target` (inspect every unexpected product: orientation, length, mismatch positions, reference identity; redesign or justify), `intended_target_not_found` (fix mapping, reference or search first), `no_expected_target` (inventory only), `incomplete` (ambiguous reference bases at binding sites), `no_off_target_found_within_search_scope` (state the exact reference and model; not empirical validation).
- Orientation: a primer equal to the plus-strand window is a plus hit extending to higher coordinates; equal to the reverse complement of the window is a minus hit. "Forward" and "reverse" are design labels; either primer can hit either strand elsewhere.
- Circular molecules: use `--circular RECORD_ID`; wrapped products use a canonical start and an end beyond the length; only products up to one molecule length count. Linear screening cannot clear an origin-spanning risk.

## Mismatch settings

A mismatch budget is a screening model, not a polymerase law. Identity, position, conditions and template abundance decide amplification. Compare total mismatches with positions near the 3' end; do not collapse them into one percent identity. Tightening limits reduces predicted products by definition and does not improve the oligo. Keep settings fixed when ranking candidates or report the difference. Review plausible competing products just outside the bound. Indel-containing alignments need a gapped method.

## BLAST+ for larger references

Use `blastn-short` (word size 7), both strands, ungapped discovery, low-complexity masking off, a high E-value, and record query masking, scoring, limits, executable version and database metadata. For each hit keep query, subject, orientation, alignment endpoints, gaps; recover the full-length window and recheck the entire primer including the 3' end; then pair hits by geometry. A table of single-primer high scores is not an amplicon report. BLAST discovery is heuristic: realignment cannot recover sites that discovery never returned, so a no-hit result never proves absence. Run BLAST+ via argument lists (no shell string); write databases to a fresh working directory.

## NCBI Primer-BLAST review (web, sends the sequence out)

1. Supply a versioned target record and both primers in synthesized orientation; choose organism and database deliberately.
2. Set the maximum product size from plausible competing products, not the desired range.
3. Save actual stringency, short-query sensitivity and result caps; do not assume web defaults.
4. Review intended-target assignments and similar matches manually; a shared gene symbol does not excuse an off-target.
5. Save the full report, retrieval date, database description and settings; a job URL is not provenance.

Database notes: `core_nt` excludes assembled eukaryotic chromosomes, so it cannot establish genome-wide eukaryotic specificity; RefSeq reference genomes include alternate loci; selected-organism primary assemblies exclude them. In Custom mode the organism field is ignored. Primer-BLAST's "minimum mismatches for discrimination" is a different control from this script's "maximum mismatches retained"; do not copy numbers between them. There is no documented REST API for the pair-specific workflow; do not invent one.

Keep four statements separate: no unintended products were found; the search completed within its model and caps; the supplied references represent the required background; wet-lab evidence supports specificity under tested conditions. Assert only those with evidence.

## Thermodynamics

Nearest-neighbor values depend on sequence and solution conditions; Tm is not an invariant property.

| Input | Unit | Reporting requirement |
|---|---|---|
| Monovalent cations | mM | measured, supplied by the manufacturer, or assumed |
| Divalent cations | mM | total magnesium or cation value supplied |
| dNTPs | mM | state whether total or per nucleotide; do not mix |
| Oligo concentration | nM | the model's convention, used consistently |
| delta-G temperature | C | store with every comparison |
| DMSO, formamide | percent, mol/L | additive correction is not a complete reaction model; do not enter a percentage as molarity |

- Report per oligo: core Tm, GC, length, hairpin and homodimer of the full ordered sequence, and per pair heterodimer plus both directional 3'-end stabilities. Keep predicted structure alignments to see where terminal complementarity sits.
- A small Tm difference between primers says nothing about specificity or efficiency. A favorable dimer delta-G does not show the polymerase can extend it; inspect 3' placement. Compare energies only at matched temperature, concentrations and model.
- Thresholds are selection criteria for a given assay, not universal pass or fail constants. Record assumption, threshold definition, observed value and the reason for any override. Near a limit, do a sensitivity check instead of quoting precision.
- Tm is not the annealing temperature; follow the polymerase's current instructions and test a range. A temperature validated for one enzyme or target set does not carry over.
- Nearest-neighbor Tm applies up to about 60 nt; longer sequences use an approximation and structure routines have length limits. Report unsupported, never truncate. Modified bases, RNA, inosine and degenerate mixtures need an appropriate model; LNA changes both stability and mismatch discrimination.
- Native Primer3 can return a finite -273.15 C at zero effective salt: treat Tm that is nonfinite or at or below absolute zero as a failed calculation.
- Tails: model the core's initial template interaction separately from full-oligo structures. Degenerate mixtures: one consensus Tm hides species and concentrations. Multiplex: include cross-pair interactions and disclose any cap.
- Reproducibility: record Python, primer3-py and libprimer3 versions, all settings, warnings and raw results. Test that Tm changes when chemistry changes, units match raw values, swapping oligos preserves symmetric dimer values while directional end results swap, invalid sequences are reported unassessed, and tails enter full-oligo analysis but not the core Tm or the reference screen.
