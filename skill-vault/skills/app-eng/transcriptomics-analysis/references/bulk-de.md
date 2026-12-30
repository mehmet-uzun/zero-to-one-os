# Bulk RNA-seq differential expression: details

## Loading and validation

DESeq2 in R wants genes as rows and samples as columns; pydeseq2 wants samples as rows and genes as columns. Decide once and check against metadata.

```python
import pandas as pd
counts = pd.read_csv("counts.csv", index_col=0)           # sep="\t" for tsv or txt
meta = pd.read_csv("metadata.csv", index_col=0)
if len(set(counts.columns) & set(meta.index)) > len(set(counts.index) & set(meta.index)):
    counts = counts.T                                       # samples as rows
common = sorted(set(counts.index) & set(meta.index))
counts, meta = counts.loc[common], meta.loc[common]
assert (counts.values >= 0).all()
if not (counts.values % 1 == 0).all():
    print("WARNING: non-integer counts; normalized (TPM, FPKM) input is not valid for DESeq2")
counts = counts.round().astype(int)
counts = counts.loc[:, counts.sum(axis=0) > 0]             # drop all-zero genes
```

- A matrix of precomputed normalized values cannot be fed to DESeq2; ask for raw counts or use a different, honestly labelled method.
- Results stored as `.rds` can be exported to CSV with R: `write.csv(as.data.frame(readRDS("res.rds")), "res.csv")`.
- Precomputed result tables skip straight to filtering and enrichment.
- Sample names often differ by whitespace or case between counts and metadata; strip and compare before concluding a mismatch.

## Design formula

1. Print every metadata column and its levels. Separate columns of biological interest from batch or blocking factors.
2. Covariates first, factor of interest last: `~batch + condition`, `~replicate + strain + media`.
3. Interaction only when asked: `~strain + treatment + strain:treatment`.
4. Set the reference level explicitly (in R `relevel`, in pydeseq2 order the `pd.Categorical` categories with the reference first). The contrast is `factor, numerator, denominator`; a positive LFC means higher in the numerator.
5. Integer-coded categorical columns must be converted to factors, otherwise contrasts silently misbehave (the wrapper does this).
6. Continuous covariates (age, time) go in the design as numeric.

## Running

Preferred: `scripts/r_deseq2_wrapper.py` (R DESeq2). pydeseq2 only when an authoritative script uses it:

```python
from pydeseq2.dds import DeseqDataSet
from pydeseq2.ds import DeseqStats
dds = DeseqDataSet(counts=counts, metadata=meta, design="~batch + condition", quiet=True)
dds.deseq2()
st = DeseqStats(dds, contrast=["condition", "treated", "control"], alpha=0.05, quiet=True)
st.run_wald_test(); st.summary()
st.lfc_shrink(coeff="condition[T.treated]")        # optional; check dds.varm["LFC"].columns for the name
res = st.results_df
```
Copy every keyword of a reference script literally (for example `refit_cooks`, `alpha`, `fit_type`, sample exclusions). Dropping outlier samples upstream of the DESeq call changes dispersion and DEG counts; apply the same exclusions as the reference analysis. If the dispersion trend fails to converge, use `fit_type="mean"`.

## Filtering and extraction

```python
def filter_degs(res, padj=0.05, lfc=0, base=0, direction="both"):
    d = res.dropna(subset=["padj"])
    m = d["padj"] < padj
    if lfc > 0:  m &= d["log2FoldChange"].abs() > lfc
    if base > 0: m &= d["baseMean"] >= base
    if direction == "up":   m &= d["log2FoldChange"] > 0
    if direction == "down": m &= d["log2FoldChange"] < 0
    return d[m]
```

- `NaN` in `padj` comes from independent filtering or Cook's outliers; exclude, do not impute.
- Gene lookup: exact match first, then case-insensitive, then unique partial match; report ambiguity instead of picking.
- Alternative multiple-testing corrections (Bonferroni, BY, Holm) via `statsmodels.stats.multitest.multipletests` on `pvalue` after masking NaN.
- Notebook filter lines: respect `#` comment markers. A commented-out `baseMean` clause is not applied.
- Units must match the question: percentage (not a count), count (not a fraction), p-value (not the threshold).

## Dispersion diagnostics

In pydeseq2, dispersions live in `dds.var` (not `dds.varm`):

| Phrase | Column |
|---|---|
| before dispersion fitting, prior to shrinkage | `genewise_dispersions` |
| fitted dispersions | `fitted_dispersions` |
| after shrinkage, MAP | `MAP_dispersions` |
| final dispersion estimate | `dispersions` |

R DESeq2 and pydeseq2 differ on dispersion, especially for very low values (below 1e-5). Use R for dispersion counts: `mcols(dds)$dispGeneEst` holds the gene-wise estimates, `sum(gene_disp < 1e-05, na.rm = TRUE)`.

## Set operations and percentages

- Also DE in B: intersection only.
- Uniquely DE in A or B, not C: `(A - B - C) | (B - A - C)`.
- Not in any other strain or condition: all other levels in the metadata.
- Percentage denominators: union of DE sets for Venn-style questions; total tested genes (often 5 to 10% for bacteria, under 2% for eukaryotes) only when the wording says "of all genes". If a number looks unusually large (30 to 50%), re-check the denominator.
- Verify strain or genotype identity from the metadata, not from numeric order or file names such as `res_1vsN.rds`.

## Other conventions

- Gene length versus expression correlation: raw and log10 correlations can differ strongly. Per-cell-type correlations usually mean raw Pearson r; pooled all-sample protein-coding correlations usually mean log10 versus log10. Compute and report both when the wording is ambiguous.
- "Average chromosomal density" is the unweighted mean of per-chromosome (features divided by length) values, which differs from total features over total length (the expected value for a uniform chi-square test).
- PCA variance questions depend on orientation and transform; print the variants and name the one chosen.
- ANOVA questions need the F statistic and p-value together, with group sizes.

## Troubleshooting

| Error | Fix |
|---|---|
| No matching samples between counts and metadata | transpose, strip whitespace, compare case |
| Non-integer counts | confirm they are raw; round only if the data are integers stored as floats; otherwise use a labelled alternative |
| Dispersion trend did not converge | `fit_type="mean"` |
| Contrast not found | print `meta[factor].unique()`; names are case-sensitive |
| All genes filtered out | pre-filter only all-zero genes; DESeq2 handles low counts internally |
| Wrong LFC sign | check reference level and contrast order |
| `padj` all NaN | too few replicates, or a collinear design (check the design matrix) |
