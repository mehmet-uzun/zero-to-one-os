---
name: primer-design
description: "Design and audit PCR and RT-qPCR primers: Primer3 design, thermodynamics, off-target product screening, cloning tails, multiplex panels. TR: primer tasarımı, PCR, qPCR, özgüllük taraması, klonlama primeri, primer çifti kontrolü."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Primer Design and Specificity

Produce primer candidates (5'->3' as ordered) with the exact template, chemistry, intended products and search scope behind every conclusion. A familiar gene name, a good Primer3 penalty or one BLAST alignment never establishes specificity.

## When to use

- A new genomic PCR, RT-qPCR, cloning or genotyping primer pair, or a check of an existing pair.
- Exon-junction, isoform-specific or variant-masked designs; 5' cloning or assembly tails; multiplex panels.
- Reading Primer-BLAST output or deciding whether a candidate is only "designed", "screened" or "validated".

## When not to use

- Guide RNA design, expression normalization, reference-gene choice, diagnostic validation statistics: separate tasks (statistical-analysis for the numbers).
- Plain sequence arithmetic (GC content, reverse complement, codon counts) with no assay: quantitative-biology-calculations.
- Analyzing sequencing or screen data produced by an amplicon assay: lab-assay-analysis.
- Degenerate, bisulfite, probe or modified-base chemistry cannot be reduced to ordinary DNA primers; use the specialist route in `references/specialized-assays.md`.

## Steps

1. **Write the assay contract before any sequence.** Purpose and template (gDNA, cDNA, plasmid), organism, accession with version, strand, wanted and unwanted products, product-size range, target interval, forbidden regions (repeats, variants), fixed primers or tails, polymerase and buffer. Salts and dNTP in mM, oligo in nM. Use explicit provisional values for unknown chemistry and label them as assumptions. Details: `references/assay-contract.md`.
2. **Get the sequence, hash it, keep the mapping.** Local FASTA with source, retrieval date and SHA-256; template-local coordinates differ from chromosome coordinates, so record the offset and strand. A gene symbol is not a reference. Never invent a sequence or substitute another assembly.
3. **Design several candidates.** Primer3 (`primer3-py`, see Requirements). Fixed tags: 0-based indexing, ambiguous template bases masked to N and never allowed in primers, multiple `SEQUENCE_TARGET` intervals are alternatives (to cover all, give one enclosing target). If nothing returns, read the explain flags, relax one justified constraint at a time and record each change. Typical starting ranges: PCR 100-1000 bp, qPCR 70-200 bp, primer 18-25 nt, Tm 57-63 C, pair Tm difference <= 3 C. These are starting values, not validity thresholds.
4. **Verify the output yourself.** Each returned primer equals the template window (forward) or its reverse complement (reverse); product length equals right end minus left start; reverse primers are already in ordering orientation and are never reverse-complemented again.
5. **Assess thermodynamics with the same chemistry as the design.** Core Tm, GC, hairpin and homodimer of the full ordered oligo, heterodimer, both directional 3' end-stability values. Record the temperature used for delta-G (it is not the annealing temperature). Reject nonfinite Tm or Tm at or below -273.15 C as an input error. Oligos over 60 nt are reported unassessed, never truncated. See `references/specificity-and-thermodynamics.md`.
6. **Screen for products, not just binding.** Run `scripts/screen_primers.py` against the full relevant reference (wanted and unwanted templates, paralogs, pseudogenes, vector and host for cloning, genomic DNA for RT-qPCR). It enumerates F/R, R/F, F/F and R/R inward-facing products under a bounded ungapped mismatch model and fails closed when a cap is hit. Supply the intended product interval via `--expected`; without it the result is an inventory, not a verdict. For a genome-scale reference use local BLAST+ (`blastn-short`, then full-length re-check of each hit) or NCBI Primer-BLAST; rules in the references file.
7. **Tails and cloning.** Keep three strings per oligo: annealing core, 5' tail, full ordered sequence. Core drives template binding and the reference screen; the full oligo drives hairpin and dimer checks; reconstruct the final product as `forward_tail + template_product + reverse_complement(reverse_tail)` and verify junctions, frame and restriction sites.
8. **Multiplex.** Validate each pair alone first, then check every oligo pair in the tube (including F/F and R/R across pairs) for dimers, and screen cross-pair products against the reference (run the screen on each cross combination as its own pair). A dimer matrix alone is not multiplex specificity.
9. **Rank and label.** Rank by assay purpose, coverage and specificity evidence, not by the lowest penalty alone; keep an alternative pair at a different site. Label every candidate exactly: **designed**, **computationally screened within stated limits**, or **empirically validated under stated conditions**. Fill `assets/assay-report-template.md`.

## Verification

- Template hash, accession.version and coordinate mapping are recorded; each primer and product re-derived from the template.
- Thermodynamic report lists chemistry, delta-G temperature and any unsupported oligo.
- Screen report shows reference hash, settings, status, F/F and R/R products and the reason for each non-clean pair. `intended_target_not_found`, `incomplete` or `no_expected_target` is not a pass.
- Wet-lab evidence listed separately from predictions: product size or sequence identity, no-template control, no-RT control for RT-qPCR, efficiency and dynamic range for quantification. A single melt peak is not identity proof.

Check the script: `python3 scripts/screen_primers.py --help`, then run it on a small synthetic FASTA that contains a duplicated primer site and confirm the status is `potential_off_target`; on a clean copy it must report `no_off_target_found_within_search_scope`.

## Pitfalls

- Thermodynamic score or a clean search of a truncated reference passes as specificity; it does not.
- Searching only the design window; omitted paralogs, pseudogenes, alternate loci or genomic DNA.
- Treating a mismatch budget as polymerase behavior: tight 3' limits exclude amplifiable sites; keep settings fixed when ranking and report them.
- Reference `N` bases read as proof of no binding; they are unresolved.
- Exon-junction primers assumed to exclude genomic or processed-pseudogene products without checking.
- Predicted Tm used as annealing temperature; follow the polymerase instructions and test a gradient.
- VCF POS used as a 0-based coordinate; a 1-based SNP at p is `[p-1, p)`; indels need the whole affected interval.
- Submitting a sequence to Primer-BLAST sends it to NCBI. For unpublished or client sequences warn that data leaves the machine, or keep the work local.
- Panel or tail oligos silently truncated for a 60-nt engine limit.

## Requirements

- Python 3.11+. `scripts/screen_primers.py` is standard library only and offline.
- Design and thermodynamics: `primer3-py` (pin the version you tested, 2.x), free, installed from PyPI into a separate virtual environment. Record Python, primer3-py and libprimer3 versions. Without it, state that design was not computed; do not estimate Tm by hand.
- Optional: NCBI BLAST+ (`blastn`, `makeblastdb`) for larger local references. NCBI Primer-BLAST is a web service and sends the sequence out.

## References

- `references/assay-contract.md`: inputs, coordinate conventions, file schemas, design settings and Primer3 snippets.
- `references/specificity-and-thermodynamics.md`: reference universe, orientation, mismatch interpretation, Primer-BLAST and BLAST+ review, Tm and structure rules.
- `references/specialized-assays.md`: RT-qPCR, variants and allele-specific PCR, cloning, multiplex, degenerate and bisulfite assays.
- `assets/assay-report-template.md`: evidence report to fill in.
