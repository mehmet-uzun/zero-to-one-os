# Pooled CRISPR screens (MAGeCK 0.5.x)

Counts existing reads against a guide library, or compares already-counted screens. It analyzes screens; it does not design guides or infer function from a hit alone. MAGeCK2 is a separate project: these commands target 0.5.x (`mageck --version`, `mageck test --help`; it also needs NumPy, SciPy and the compiled `RRA` binary, so a wrapper-only install cannot rank genes).

## Design facts to collect

Library version, modality (knockout, inhibition, activation), sample names, selection direction, biological replicates, baseline material (plasmid and day-zero cells answer different questions), time point, batch. Lanes of one library preparation are technical replicates; independent cultures are never summed.

## Input rules

1. Library: **headerless TSV** `guide_ID  DNA_sequence  gene`, unique IDs and sequences, unambiguous bases, no whitespace in IDs.
2. Count table: header begins `sgRNA`, `Gene`, then unique **nonnumeric** sample names; integer counts. A zero-count guide stays in the table. Count and library IDs and genes must agree exactly.
3. FASTQ: inspect read structure and known guide sequences to set trimming and orientation. `mageck count` takes one space-separated argument per biological sample; comma-join only lanes of the same library. Keep unmapped-read and count-summary evidence when mapping is poor.

```bash
mageck count -l library.tsv --fastq c1.fastq.gz c2.fastq.gz t1.fastq.gz t2.fastq.gz \
  --sample-label c1,c2,t1,t2 --trim-5 0 --norm-method none -n counts
python3 scripts/crispr_count_qc.py --counts counts.count.txt --library library.tsv \
  --control c1 c2 --treatment t1 t2 --output qc.json
mageck test -k counts.count.txt -c c1,c2 -t t1,t2 --norm-method median \
  --gene-lfc-method median --remove-zero both --normcounts-to-file -n screen
```

Trim and orientation values above are illustrative. Run `mageck test` from a working directory that contains the staged copies of its inputs under simple file names (upstream builds shell commands internally, so avoid spaces and quotes in paths), call it with an argument list from scripts, and write to a fresh directory.

## QC before testing

Library representation, median reads per guide, zero fraction, Gini, within-condition replicate correlation (`scripts/crispr_count_qc.py`). Flags (10% zeros, 0.8 correlation) are prompts. High correlation can coexist with systematic artifacts. Read depth is not cell coverage. The script's raw-count Gini differs from MAGeCK's count-summary Gini (log(count+1) with finite-sample correction); do not compare them.

## Normalization

- Median normalization assumes most guides are stable. 0.5.9.5 switches to total-count scaling for a zero median or more than 45% zero guides in a selected sample; read the actual size factors and warnings in the execution log.
- For a strong global shift use validated negative-control guides with `--normalization control` (`--control-sgrna`, guide IDs one per line, at least two, every guide of a control gene must be listed, gene names are not accepted). Supplying control guides also changes the RRA null distribution even with median normalization. Record their origin and check their count distribution.
- Biological control samples and negative-control guides are different things.

## Testing

- Two-group `test`: explicit control and treatment sample lists. `--paired` needs both lists in corresponding biological order; equal length alone does not establish pairing.
- Defaults to verify: `--remove-zero` default is `both` in 0.5.9.5 although old wiki text says `none`; all-zero guides stay in QC but leave the ranking. `NA` gene labels are skipped. The gene FDR cutoff you report is not MAGeCK's `--gene-test-fdr-threshold`, which is the RRA guide-selection cutoff.
- Negative and positive selections are separate FDR families; their union and several contrasts are not jointly FDR-controlled.
- Time courses, genotype-by-treatment interactions or batch-adjusted comparisons: `mageck mle` with a design matrix. Rows labeled by sample (a named matrix file selects and reorders count columns, so do not also pass `--include-samples` or `--beta-labels`); first numeric column all ones; at least one all-zero baseline row; no aliased columns (check rank and batch-treatment confounding). Report beta with permutation `fdr` or `wald-fdr` by name; beta is not an RRA log2 fold change. Use enough permutation rounds for real inference.
- Reports must carry: MAGeCK version, actual command, hashes of count table, library and control guide list, applied normalization and size factors, QC, direction, FDR, log2 fold change and rank.

## Interpretation

Check guide concordance for leading genes, essential-gene recovery where appropriate, negative-control behavior, replicate consistency and copy-number artifacts in nuclease screens. Enriched means resistance, growth advantage or a sampling artifact depending on the selection; depletion does not imply universal essentiality. Low counts and missing replication weaken inference. FDR is not an individual hit's probability of being false. Validate hits independently.
