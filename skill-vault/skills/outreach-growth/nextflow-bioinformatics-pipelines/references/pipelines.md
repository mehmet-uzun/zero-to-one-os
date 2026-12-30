# Pipelines: samplesheets, options, outputs

Pin with `-r <version>` and check `https://nf-co.re/<pipeline>/releases` for the current stable release; versions drift. Paths in samplesheets must be absolute. Parameter names can change between releases: confirm against `https://nf-co.re/<pipeline>/<version>/parameters` for the pinned version.

## rnaseq (bulk RNA-seq quantification)

```csv
sample,fastq_1,fastq_2,strandedness
SAMPLE1,/abs/path/R1.fastq.gz,/abs/path/R2.fastq.gz,auto
SAMPLE2,/abs/path/R1.fastq.gz,,auto
```
- `fastq_2` empty for single-end. `strandedness=auto` lets the pipeline infer it from a subsample; set it manually only when the library prep is known with certainty.
- Confirm: `--genome` (GRCh38, GRCm39, ...; required, do not default); `--aligner star_salmon` (common default), `star_rsem`, or `hisat2` (lower memory); `--pseudo_aligner salmon` for pseudo-alignment only (faster, no BAMs).
- Outputs: `results/star_salmon/salmon.merged.gene_counts.tsv` (counts for DE), `salmon.merged.gene_tpm.tsv`, `results/multiqc/multiqc_report.html`, per-sample BAMs.
- Handoff: counts to `transcriptomics-analysis`.

## sarek (germline or somatic variants, WGS or WES)

```csv
patient,sample,lane,fastq_1,fastq_2,status
patient1,tumor,L001,/abs/path/tumor_R1.fastq.gz,/abs/path/tumor_R2.fastq.gz,1
patient1,normal,L001,/abs/path/normal_R1.fastq.gz,/abs/path/normal_R2.fastq.gz,0
```
- `status`: 1 tumor, 0 normal; every sample is 0 for germline-only. Tumor and normal of one patient share the `patient` value. The generator infers status only from "tumor", "tumour" or "normal" in file names (and strips that token to derive the patient) and warns for everything else; fill the rest by hand.
- Confirm: `--genome`; `--tools haplotypecaller` (germline) or `mutect2` (somatic, needs matched pairs with correct status); `--wes` for exome data (ask; do not infer from size).
- Outputs: `results/variant_calling/<tool>/<sample>/*.vcf.gz`, `results/preprocessing/recalibrated/<sample>/*.bam`, `results/multiqc/multiqc_report.html`.
- Handoff: VCFs to variant interpretation; accuracy benchmark on a GIAB sample with `hap.py` or `vcfeval` against the NIST truth set.

## atacseq (chromatin accessibility)

```csv
sample,fastq_1,fastq_2,replicate
CONTROL,/abs/path/ctrl_R1.fastq.gz,/abs/path/ctrl_R2.fastq.gz,1
CONTROL,/abs/path/ctrl_rep2_R1.fastq.gz,/abs/path/ctrl_rep2_R2.fastq.gz,2
```
- Same `sample` across replicate rows with increasing `replicate`. The generator reads a `_rep<N>` or `-rep<N>` suffix as the replicate number; otherwise every row is replicate 1 of its own sample. It cannot tell biological from technical replicates: the user confirms the grouping.
- Confirm: `--genome`; `--read_length` (required in older releases, one of 50, 75, 100, 150; ask); narrow versus broad peaks (`--narrow_peak`) for the assay.
- Outputs: `results/macs2/narrowPeak/*.narrowPeak`, `results/bwa/mergedLibrary/bigwig/*.bigWig`, `results/multiqc/multiqc_report.html` (FRiP and other QC).
- Handoff: consensus peak counts to count-based differential accessibility.
