# Assay-specific procedures

The bundled screen handles paired unambiguous ACGT cores on a bounded local reference. The assays below need the listed extra steps; do not silently reduce them to ordinary PCR.

## Ordinary genomic PCR

1. Extract the target with enough flanking sequence for alternative sites; keep the mapping to the full reference.
2. Mark low-confidence sequence, repeats and sample variants as exclusions when avoiding them is part of the specification.
3. Design several candidates with explicit product and primer constraints; relax one justified constraint at a time.
4. Verify both primers against the template, their inward orientation and the whole product (primer sites included in the length).
5. Screen against the broader reference and background; a clean design window says nothing genome-wide.
6. Keep at least one alternative pair at a different site; rank by assay priorities, not only penalty.

## RT-PCR and RT-qPCR

- Choose transcript-specific, gene-level or explicit multi-transcript detection first; list intended and excluded accessions and confirm the annotation actually contains the junction.
- An exon-junction primer can reduce genomic amplification, but check its site against genomic DNA and processed pseudogenes. A pair in different exons relies on intervening intron length; short introns still amplify. Test transcript and genomic context separately.
- Primer-BLAST "allow splice variants" permits extra variants; it does not require coverage of all of them.
- qPCR: no size or Tm range guarantees efficiency. Plan no-template and no-RT controls, product identity checks, efficiency and usable dynamic range with suitable material; report sequences, chemistry, controls and measured validation separately from predictions (MIQE 2.0 reporting).
- Primer design does not establish reference-gene stability or biological replication. A hydrolysis probe needs probe-specific chemistry and modification-aware analysis; a Primer3 internal oligo alone is not a validated probe assay.

## Variants and allele-specific PCR

- General assay: intersect both complete binding intervals with variants of the relevant assembly and population; inspect near-3' variants closely and keep every overlapping variant's position and identity. Absence from a database is not absence in the sample.
- Convert coordinates before building exclusions (see `assay-contract.md`); indels need the full affected interval and normalization, not a one-base exclusion.
- Allele-specific PCR: state which allele each primer should recognize, keep both allele sequences, predict binding and product on both, and validate with known positive and negative genotypes. A terminal mismatch or a mismatch budget does not prove discrimination.

## Cloning primers and 5' additions

- Three strings per oligo: core, tail, full order (`tail + core`). The reverse primer is supplied in synthesized orientation.
- Core: template binding and reference specificity. Full oligo: hairpins and primer-primer interactions. Reconstruct the final double-stranded product and verify each junction, orientation, coding frame and required downstream sequence.
- Restriction cloning: recognition-site placement, internal sites, enzyme end-cleavage requirements. Overlap assembly: validate overlap identity and order against the neighboring fragment, not the source template; follow the reagent's current instructions.
- Very long tails can exceed the thermodynamic engine's lengths: report the gap. Circular plasmids need an origin-aware product search.

## Multiplex panels

Validate each pair first. Then enumerate interactions across all oligos sharing a tube (tails included, cross-pair F/F, R/R, F/R, R/F). Screen cross-pair products on the reference in addition to dimers. Build a conflict table (interacting oligo IDs, structures, products, proposed pool assignment), split pools or replace pairs, and recompute the whole panel. Report omitted combinations and caps. Check performance in the final mixture; singleplex results do not give multiplex efficiency or balanced yield. With N pairs there are 2N(N-1) cross-pair oligo combinations (cap the count before expanding). Intentional shared primers need explicit standalone pair definitions with reviewed expected products.

## Degenerate and family-wide primers

Start from a curated alignment and an explicit coverage target; identify which variants each concrete oligo binds. IUPAC codes describe mixtures, not ordinary bases: expand small bounded mixtures to every concrete oligo and analyze all species and products, recording expansion size and assumed concentration per species. If expansion is capped, report incomplete coverage instead of picking one realization. Protein-guided discovery (CODEHOP-style: degenerate core plus consensus clamp) needs its own procedure; do not substitute single-template Primer3 design.

## Bisulfite and other specialized chemistries

Separate methylation-specific amplification from methylation-independent bisulfite sequencing; they treat CpGs in binding sites differently. Design on the appropriate converted sequence states and screen the converted reference strands; an untreated-reference search cannot establish specificity after conversion. Use conversion-aware tools. Modified oligos, LNA or PNA, nested, long-range, inverse PCR and site-directed mutagenesis add requirements beyond this skill; use the specialist method and report what the bundled tools could not establish.

## Candidate decision record

Ranked table: oligo IDs, 5'->3' sequences, core and tail separated, reference coordinates and strand, expected product, chemistry-specific Tm, structure flags, specificity evidence, decision and reason; include discarded candidates with concrete failure reasons when useful. Label the state: designed, computationally screened within stated limits, or empirically validated under stated conditions.
