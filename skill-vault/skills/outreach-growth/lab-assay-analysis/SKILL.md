---
name: lab-assay-analysis
description: "Analyze wet-lab assay data: pooled CRISPR screens (MAGeCK), 16S amplicons (QIIME 2), nuclear microscopy (CellProfiler), flow cytometry gating (FlowKit). TR: CRISPR tarama analizi, 16S amplikon, mikroskopi çekirdek sayımı, akış sitometrisi kapı analizi."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Lab Assay Analysis

Route a wet-lab dataset to the right analysis recipe, fix the unit of replication first, run the QC gates, and report "ran correctly" separately from "scientifically correct". Four assay families, each with its own reference file.

## When to use

| Data in hand | Go to |
|---|---|
| Guide read counts or FASTQ from a pooled CRISPR knockout/inhibition/activation screen | `references/crispr-screen.md` |
| Demultiplexed paired-end 16S (or similar) amplicon reads plus sample metadata | `references/amplicon-16s.md` |
| 2D fluorescence nuclear images: counts, nuclear area or intensity per field | `references/microscopy-nuclei.md` |
| FCS files with a gating strategy, GatingML or FlowJo workspace | `references/flow-cytometry.md` |

## When not to use

- Gene expression matrices, single-cell RNA-seq, bulk differential expression: transcriptomics-analysis.
- Choosing the test or model, effect sizes and intervals for already-summarized results: statistical-analysis. Designing the study before data exist: experiment-study-design.
- Training or deploying image or video models, annotation sets: computer-vision-pipeline.
- Designing the PCR primers behind an amplicon assay: primer-design. Plain dilution, kinetics or population-genetics arithmetic: quantitative-biology-calculations.
- Clinical or diagnostic decisions: this skill analyzes research data only.

## Steps

1. **Define the experimental unit.** Name the independent biological replicate (culture, animal, donor, plate). Lanes, wells, fields, cells, events and reads from one specimen are technical replicates, never independent samples. Aggregate to the biological replicate before inference. Record batch, time point, baseline material and the treatment versus control contrast explicitly; never let unused samples become controls by default.
2. **Keep controls.** Negative, blank, mock-community, single-stain, FMO and zero-count items stay in the data. Dropping them to improve QC is a defect.
3. **Open the matching reference file** and validate the inputs with its checklist before running the heavy tool. Use the bundled stdlib scripts for the pre-flight and post-run checks (below).
4. **Pin the runtime.** Heavy tools (MAGeCK, QIIME 2, CellProfiler, FlowKit) run in their own environment, container or conda env, never the global Python. Record each tool version, command line, parameters, and SHA-256 of inputs, library, classifier, pipeline and gate definitions. Verify the installed version's `--help` instead of trusting a remembered flag. Install from the official release or distribution and check its published checksum; do not pipe downloads into a shell.
5. **Write to a new output directory every run.** A changed parameter is a different analysis, not a continuation; keep the failed run's log next to the corrected one.
6. **Treat QC thresholds as review prompts.** Zero fraction, correlation, retention, saturation and similar flags trigger inspection; they are not universal accept or reject rules. Set acceptance criteria for the assay and record them before looking at results.
7. **Report with limits.** State the contrast, replicate level, normalization or compensation actually applied (read it from the tool's log, not from the request), exclusions with reasons, effect sizes next to FDR or counts next to denominators, and what the analysis cannot show. Validate leading hits or counts independently (second guide or modality, manual counts, a known control population).

## Bundled scripts (standard library only, offline)

| Script | Use |
|---|---|
| `scripts/crispr_count_qc.py` | Validate count table against library, contrast groups and control guides; per-sample depth, zero fraction, Gini, replicate correlation. `python3 scripts/crispr_count_qc.py --counts counts.tsv --library library.tsv --control c1 c2 --treatment t1 t2` |
| `scripts/amplicon_check.py` | `overlap` (merge geometry), `validate` (manifest, metadata, FASTQ pairing, primer-prefix profile), `retention` (stage losses from DADA2 stats). `python3 scripts/amplicon_check.py overlap --trunc-f 220 --trunc-r 200 --amplicon-max 300` |

Run either with `--help` first. Both exit 1 with a one-line reason on invalid input.

## Verification

- Replicate level, contrast and baseline are written down and match the sample sheet.
- Input hashes, tool versions, exact commands and the applied (not requested) settings are in the output folder.
- Pre-flight script ran clean or every warning has a written disposition.
- Controls are present and behave as expected (negative controls flat, positive controls recovered, blanks and mock communities checked, single stains compensated).
- A claim "analysis succeeded" is paired with an independent check of the biology; if none exists, say "execution verified, biological accuracy not assessed".

## Pitfalls

- Counting cells, events or fields as n; p-values from pseudoreplication.
- Numeric sample labels (1, 2, 3) read as column indices or counts by MAGeCK.
- Reusing an output directory, so old and new results mix.
- Applying a request ("median normalization") that the tool silently replaced by a fallback; read the log.
- Classifiers, pipelines or gates tuned per treatment group to make counts agree.
- Loading a serialized classifier model from an untrusted source: that is executable-risk data (see `references/amplicon-16s.md`).
- Metadata with personal identifiers: analysis artifacts keep it in provenance; use de-identified replicate IDs.
- Treating compensated negative fluorescence as an error and clipping it.

## Requirements

- Python 3.9+ for the bundled scripts; nothing to install, no network.
- Per recipe, free software installed separately: MAGeCK 0.5.x (needs NumPy, SciPy, a compiler for the RRA binary, or conda), QIIME 2 distribution (conda or container, amd64), CellProfiler 4.2.x (container or native), FlowKit via pip in its own environment. Large downloads and container pulls need disk space and network for installation only. No paid service.

## References

- `references/crispr-screen.md`, `references/amplicon-16s.md`, `references/microscopy-nuclei.md`, `references/flow-cytometry.md`.
