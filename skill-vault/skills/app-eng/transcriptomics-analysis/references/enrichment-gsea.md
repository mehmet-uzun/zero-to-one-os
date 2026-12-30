# GSEA preranked

Use when you have a ranked list with scores (log2FC, t statistic, signal-to-noise, signed -log10 p). It detects weak but coordinated changes that do not pass gene-level thresholds.

## Prepare the ranked list

```python
import numpy as np, pandas as pd
rank = df.set_index("gene_symbol")["log2FoldChange"]                        # or t statistic
# alternative: -np.log10(df["pvalue"]) * np.sign(df["log2FoldChange"])
rank = rank.dropna()
rank = rank[~rank.index.duplicated(keep="first")].sort_values(ascending=False)
```
Descending order, no NaN, no duplicates, consistent symbols.

## Run

```python
import gseapy
res = gseapy.prerank(rnk=rank, gene_sets="MSigDB_Hallmark_2020", outdir=None, no_plot=True,
                     seed=42, min_size=5, max_size=500, permutation_num=1000, threads=1)
out = res.res2d     # Term, ES, NES, NOM p-val, FDR q-val, FWER p-val, Tag %, Gene %, Lead_genes
sig = out[out["FDR q-val"].astype(float) < 0.25]
```
`scripts/gseapy_enrichment_runner.py --mode prerank --ranked-list ranked.tsv --library ...` does the same and prints the top terms by FDR.

## Interpret

| Quantity | Reading |
|---|---|
| NES above 0 | set enriched at the top of the list (up-regulated) |
| NES below 0 | enriched at the bottom (down-regulated) |
| abs(NES) above 1.5 | strong; above 2.0 very strong |
| FDR q below 0.25 | conventional GSEA cutoff (more permissive than ORA's 0.05); use 0.05 for stringent claims |
| FWER p below 0.05 | very stringent |
| Lead_genes | core members driving the signal; report them |

Report up-regulated and down-regulated sets separately: sort positive NES descending and negative NES ascending, with FDR and lead genes. Set seeds and permutations explicitly, since results vary with them.
