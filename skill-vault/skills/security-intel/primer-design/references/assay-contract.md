# Assay contract, files and Primer3 settings

## Contract checklist (fill before designing)

| Item | What to record |
|---|---|
| Purpose | genomic PCR, RT-PCR/RT-qPCR, cloning, genotyping; biological material and expected background DNA |
| Target set | one locus, one transcript, named isoforms, or an explicit list; a gene symbol alone is insufficient |
| Reference | accession with version, assembly and annotation release, strand, extraction coordinates, FASTA SHA-256, retrieval date |
| Product | desired size interval, region that must lie inside the product, regions primers must avoid, fixed primers, required junction |
| Chemistry | polymerase and master mix, monovalent mM, total divalent mM, total dNTP mM, initial primer nM, Primer3 effective oligo nM (`PRIMER_DNA_CONC`) and why |
| Success definition | reference sets to screen, product-length ceiling for unintended products, mismatch limits, controls, validation experiments |

Unknown chemistry: use explicit provisional values (for example 50 mM monovalent, 1.5 mM divalent, 0.6 mM total dNTP, 50 nM oligo) and flag them. Never back-fill exact chemistry from a kit name. Primer3's `PRIMER_DNA_CONC` is an effective annealing-oligo concentration, not the pipetted primer concentration; record both.

## Files

- **FASTA**: first token after `>` is the record ID, unique. Case-normalized; digits, gaps, RNA U and non-IUPAC symbols are rejected. Design uses one selected record. A label is not proof of an accession; keep a separate manifest.
- **Pairs TSV** (tab-separated, header row required): `pair_id`, `forward`, `reverse`, optional `forward_tail`, `reverse_tail`. Cores and tails are unambiguous ACGT in ordering orientation 5'->3'. Full ordered oligo is `tail + core`. The reverse primer is already reverse-complemented relative to the target.
- **Expected TSV** (tab-separated, header row required): exactly `pair_id`, `record_id`, `start`, `end`. 0-based half-open. Linear: `0 <= start < end <= length`. Circular: end may exceed the length (a 100-base product at `[450,550)` on a 500-base circle). Several rows per pair list several acceptable products.
- **Design coordinates belong to the design FASTA.** Translate them explicitly when screening another reference; genomic and transcript coordinates are not interchangeable and a cDNA product cannot be relabeled as a genomic interval across introns.

## Coordinates

- Binding interval of the forward primer: `[left, left+len)`. Primer3 reports the right primer by its 5' end (rightmost base); the half-open interval is `[right-len+1, right+1)`.
- Reverse complement of a whole record of length L: `[start, end)` becomes `[L-end, L-start)` and the direction flips.
- A primer's 3' end is its last base on either strand. Mismatch positions are counted from the synthesized primer's 3' end.
- 1-based SNP at `p` on a plus-strand template starting at offset `s`: local interval `[p-1-s, p-s)`. For reverse-complement extraction also transform through the extracted length. Confirm the reference allele after mapping.

## Primer3 design (primer3-py)

```python
import primer3
seq_args = {"SEQUENCE_ID": "t1", "SEQUENCE_TEMPLATE": template,        # N for unknown bases
            "SEQUENCE_TARGET": [[235, 30]],                             # [start, length], 0-based
            "SEQUENCE_EXCLUDED_REGION": [[80, 5]]}
global_args = {"PRIMER_TASK": "generic", "PRIMER_PICK_LEFT_PRIMER": 1, "PRIMER_PICK_RIGHT_PRIMER": 1,
               "PRIMER_PICK_INTERNAL_OLIGO": 0, "PRIMER_FIRST_BASE_INDEX": 0, "PRIMER_EXPLAIN_FLAG": 1,
               "PRIMER_THERMODYNAMIC_OLIGO_ALIGNMENT": 1, "PRIMER_NUM_RETURN": 5,
               "PRIMER_MIN_SIZE": 18, "PRIMER_OPT_SIZE": 20, "PRIMER_MAX_SIZE": 25,
               "PRIMER_MIN_TM": 57.0, "PRIMER_OPT_TM": 60.0, "PRIMER_MAX_TM": 63.0,
               "PRIMER_PAIR_MAX_DIFF_TM": 3.0, "PRIMER_MAX_NS_ACCEPTED": 0,
               "PRIMER_SALT_MONOVALENT": 50.0, "PRIMER_SALT_DIVALENT": 1.5,
               "PRIMER_DNTP_CONC": 0.6, "PRIMER_DNA_CONC": 50.0,
               "PRIMER_TM_FORMULA": 1, "PRIMER_SALT_CORRECTIONS": 1,
               "PRIMER_PRODUCT_SIZE_RANGE": [[70, 200]]}              # qPCR; PCR [[100, 1000]]
res = primer3.bindings.design_primers(seq_args, global_args)
if res.get("PRIMER_ERROR"):
    raise ValueError(res["PRIMER_ERROR"])
for i in range(res.get("PRIMER_PAIR_NUM_RETURNED", 0)):
    left, ln = res[f"PRIMER_LEFT_{i}"]; right, rn = res[f"PRIMER_RIGHT_{i}"]
    fwd, rev = res[f"PRIMER_LEFT_{i}_SEQUENCE"], res[f"PRIMER_RIGHT_{i}_SEQUENCE"]
    assert template[left:left+ln] == fwd and revcomp(template[right-rn+1:right+1]) == rev
    product = template[left:right+1]
```

Notes:

- Unit conventions: salts and dNTP mM, DNA nM. `PRIMER_TM_FORMULA` 0 Breslauer, 1 SantaLucia; `PRIMER_SALT_CORRECTIONS` 0 Schildkraut, 1 SantaLucia, 2 Owczarzy. Match these in the thermodynamics calls (`tm_method`, `salt_corrections_method`).
- Constraint tags: `SEQUENCE_INCLUDED_REGION` (one region), `SEQUENCE_EXCLUDED_REGION` (list), `SEQUENCE_PRIMER_PAIR_OK_REGION_LIST` (`[left_start,left_len,right_start,right_len]`, `-1,-1` for unconstrained side), `SEQUENCE_OVERLAP_JUNCTION_LIST` (index of the base immediately left of the junction with 0-based indexing; junction between indices 99 and 100 is 99) with `PRIMER_MIN_5_PRIME_OVERLAP_OF_JUNCTION` and `PRIMER_MIN_3_PRIME_OVERLAP_OF_JUNCTION`, fixed primers `SEQUENCE_PRIMER` / `SEQUENCE_PRIMER_REVCOMP` (ordering orientation).
- Misspelled tags are silently ignored by some interfaces: validate tag names against a whitelist and reject the rest.
- Exclusions from a BED file: interval `[start,end)` becomes Primer3 `[start, end-start]`; every record must exist in the template FASTA and every interval fit inside it. Lowercase soft-masking is not a repeat mask for Primer3; pass explicit exclusions.
- Multiple `SEQUENCE_TARGET` intervals are alternatives; to require coverage of all, give the enclosing interval and verify the returned binding sites lie outside it.
- Tails are appended after design. The design score and core Tm exclude them.
- Exit status of your own wrapper: 0 candidates, 1 none, 2 invalid input. A completed run with an off-target is still success; read the status field.

## Thermodynamics calls

```python
chem = dict(mv_conc=50, dv_conc=1.5, dntp_conc=0.6, dna_conc=50)
tm = primer3.calc_tm(core, **chem, tm_method="santalucia", salt_corrections_method="santalucia")
hp = primer3.calc_hairpin(full, **chem, temp_c=37, output_structure=True)
hd = primer3.calc_homodimer(full, **chem, temp_c=37, output_structure=True)
he = primer3.calc_heterodimer(full_a, full_b, **chem, temp_c=37, output_structure=True)
e1 = primer3.calc_end_stability(full_a, full_b, **chem, temp_c=37)   # directional: also run (b, a)
```

`ThermoResult.dg` and `.dh` are cal/mol (divide by 1000 for kcal/mol), `.ds` cal/(mol K), `.tm` C. Store `structure_found`: a missing structure and a zero value are different evidence. Pass synthesized sequences; do not reverse-complement them first.
