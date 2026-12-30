# Paired-end 16S amplicons (QIIME 2)

Bounded workflow: import reads, remove 5' primers (Cutadapt), denoise with DADA2, classify ASVs with an explicitly supplied classifier, keep `.qza` and `.qzv` provenance. Read counts are not absolute cell counts and taxonomy is not strain identification.

## Establish the assay first

- Phred+33 (from sequencing metadata, not from character ranges), read orientation, primers as sequenced in R1 and R2, and whether primers are already removed. Anchored 5' trimming with discard of untrimmed pairs assumes primers start at base one; already trimmed reads need a direct import-to-DADA2 path with that omission recorded; staggered primers or leftover adapters need an adapted step.
- Truncation positions come from per-base quality and error profiles, as positions **after** primer removal. Require `trunc_f + trunc_r - max_insert >= 12` (use a margin for length variation; the maximum insert excludes primers). This predicts geometry only. Short inserts can have opposite-primer read-through that violates the fixed-length assumption. ITS and other variable-length amplicons need a different strategy.
- Include extraction blanks, PCR negatives and a mock community. Empty control FASTQs are reported separately, not deleted. Assess contamination before ecology.

## Inputs

Manifest: tab-separated `PairedEndFastqManifestPhred33V2` with columns `sample-id`, `forward-absolute-filepath`, `reverse-absolute-filepath`, literal absolute paths visible to the runtime (container mounts included), one row per sample, no reverse-complementing of R2. Metadata: tab-separated, first column `sample-id`, unique IDs matching the manifest, optional `#q2:types` row; include covariates and biological replicate IDs; metadata persists in artifact provenance, so de-identify.

```bash
python3 scripts/amplicon_check.py validate --manifest manifest.tsv --metadata sample-metadata.tsv \
  --primer-f GTGYCAGCMGCCGCGGTAA --primer-r GGACTACNVGGGTWTCTAAT \
  --trunc-f 220 --trunc-r 200 --amplicon-max 300
```

Primers and lengths here are illustrative, not assay settings. The check streams every read pair (mate IDs, order, counts, sequence and quality length), profiles the first 1,000 pairs for exact IUPAC primer-prefix matches (a low rate means wrong orientation, adapters or trimmed data; Cutadapt allows mismatches so this is a diagnostic only), and requires at least one pair per sample to reach the truncation length.

## Runtime

Use the official QIIME 2 distribution (conda or the matching container image, pinned by tag and, for reproducibility, by digest; amd64, emulated on Apple Silicon). Not the similarly named PyPI package. `qiime info` and each action's `--help` in the installed release are the command contract; rolling web docs can describe a development release. Do not upgrade Cutadapt, R or DADA2 inside the pinned environment. Release-specific actions drift (for example `feature-table summarize` argument names), so adapt to the installed `--help`.

Pipeline order and the options that matter:

1. `qiime tools import --type 'SampleData[PairedEndSequencesWithQuality]' --input-format PairedEndFastqManifestPhred33V2`
2. `qiime cutadapt trim-paired` with `--p-front-f ^PRIMER --p-front-r ^PRIMER --p-discard-untrimmed`; use `--output-dir` so release-specific outputs (statistics) are kept.
3. `qiime demux summarize` on the trimmed reads (positional quality plots are a sample, not every base).
4. `qiime dada2 denoise-paired` with positive `--p-trunc-len-f/-r`, `--p-trim-left-f/-r 0`, `--p-min-overlap` at least 12, `--output-dir`. Defaults to know: max expected errors 2 per mate, independent denoising, consensus chimera removal, zero merge mismatches, `retain_unmerged` false (merged-only statistics).
5. Summarize the table, classify with `classify-sklearn`, `taxa barplot`, export `denoising_stats` and run `tools validate --level max` on every artifact.
6. Keep `.qza` and `.qzv`: exports to CSV or BIOM drop the provenance graph. Run each action through an argument list, stop at the first failing command, keep the log, and never resume with changed parameters in the same directory.

## Classifier

Supply a classifier whose reference database, coverage, orientation and training fit the assay. Match its scikit-learn version to the installed environment exactly. Record database citation and version, source URL, region-extraction primers, training parameters, confidence threshold, artifact UUID and SHA-256. **Load a classifier artifact only from a source you trust: it contains a serialized scikit-learn model, and archive validation does not make an untrusted model safe.** Never auto-fetch "the latest" classifier and never reuse one built for another release. A classifier trained on a tiny test reference validates plumbing only, not taxonomic accuracy; do not substitute it for a real database. Classifier confidence is a model threshold, not a probability of species identity; automatic orientation detection does not establish the assay's orientation.

## Read-retention interpretation

`python3 scripts/amplicon_check.py retention stats.tsv` reports non-chimeric over DADA2-input pairs (raw pairs need a separate raw count source). Localize losses by stage: input to filtered is quality/length/error limits; filtered to denoised is denoising; denoised to merged includes reverse-denoising and merging failures (forward-denoised count is the reference); merged to non-chimeric is chimera removal. The 50% flag is a heuristic. Do not relax quality settings until every sample passes; compare loss by batch, treatment, quality and controls, and report excluded samples. Zero-retention samples remain in QC. Investigate unassigned features before exclusions. Rarefaction depth, diversity and differential abundance are separate design decisions, not chosen automatically here.

## Interpretation limits

ASVs are denoised sequences, not guaranteed organisms; copy number, primer bias and contamination distort abundance; taxonomic confidence does not remove ambiguity in a short region.
