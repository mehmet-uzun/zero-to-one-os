# Over-representation analysis (ORA) and enrichment details

Use ORA for an unranked gene list (for example DEGs). Statistic: hypergeometric or Fisher exact test with Benjamini-Hochberg adjustment. For ranked lists see `enrichment-gsea.md`.

## Input preparation

- Detect the identifier type: `ENSG...` is Ensembl (strip version suffixes such as `.16`), digits are Entrez, otherwise symbol. Convert to official symbols for Enrichr libraries; report how many genes mapped.
- Apply only the DEG filter the request names (padj only means padj only).
- Choose the organism (human, mouse, rat, fly, worm, yeast, fish) and match the library species.

## gseapy over-representation

```python
import gseapy
res = gseapy.enrichr(gene_list=genes, gene_sets="GO_Biological_Process_2021",
                     organism="human", outdir=None, no_plot=True,
                     background=expressed_genes)     # custom background changes p-values materially
df = res.results                                     # Term, Overlap, P-value, Adjusted P-value, Odds Ratio, Combined Score, Genes
sig = df[df["Adjusted P-value"] < 0.05]
```

Multiple libraries in one call give a combined frame with a `Gene_set` column. Common libraries: `GO_Biological_Process_<year>`, `GO_Molecular_Function_<year>`, `GO_Cellular_Component_<year>`, `KEGG_2021_Human`, `Reactome_2022` (or `Reactome_Pathways_2024`), `MSigDB_Hallmark_2020`, `WikiPathways_<year>_Human`. List what exists with `gseapy.get_library_name(organism="human")`. Library snapshots are republished, so record the exact name.

A local `.gmt` file can be passed as `gene_sets="path.gmt"`; prefer it when the data ships one (no network, exactly reproducible).

## Result columns

| Column | Meaning |
|---|---|
| Term | GO term or pathway |
| Overlap | `x/y`: x list genes in a set of size y |
| P-value, Adjusted P-value | raw and Benjamini-Hochberg corrected |
| Odds Ratio | above 1 means over-represented |
| Combined Score | Enrichr ranking metric (log p times z-score of odds ratio) |
| Genes | the list genes behind the term; retrieve them, never assume |

Thresholds: adjusted p < 0.05 standard, < 0.01 stringent, < 0.1 exploratory.

## Background

The default (all annotated genes) inflates enrichment for tissue- or context-restricted lists. Use genes expressed or detected in the experiment (for brain RNA-seq, brain-expressed genes; for proteomics, detected proteins). A gene never expressed in the system cannot be a true negative.

## Ties and ranking

- Sorting by adjusted p and taking row 1 depends on the library's row order when many terms tie. Report the number of ties at the top, the first term, the deterministic tie-break (adjusted p, raw p, overlap size descending, name) and the full top 10.
- A large tie group (more than 5) indicates a too-small or mis-mapped gene list; re-check the DEG filter, the identifier space, and genes lost to `dropna()` after name lookup.

## clusterProfiler enrichGO and simplify

```r
ego <- enrichGO(gene = genes, universe = bg, keyType = "ENSEMBL", OrgDb = org.Hs.eg.db,
                ont = "BP", pAdjustMethod = "BH", pvalueCutoff = 0.05, qvalueCutoff = 0.05,
                readable = TRUE)
simp <- simplify(ego, cutoff = 0.7, by = "p.adjust", select_fun = min)
```

`simplify` removes redundant terms and shrinks the testing denominator, so adjusted p for surviving terms differs from the raw frame. Report both, name which one a statement uses, and check the raw frame to see which parent or sibling absorbed a missing term. Use the explicit universe supplied with the data instead of the tested genes. `scripts/enrichgo_runner.py` prints the raw and simplified top 10 and each candidate's rank in both.

## Per-condition screens

For "what fraction of conditions show significant enrichment of category X": run enrichment per condition against the same background and library, count conditions with any significant term and with a keyword-matching significant term, and report both numbers. Exclude control or baseline conditions from the denominator only when asked.

## Cross-validation

Run a second independent method (PANTHER, STRING functional enrichment, Reactome analysis service) for important claims and mark terms found by two or more as consensus. Public web services need network access; say when they were not reachable.

## Troubleshooting

| Problem | Action |
|---|---|
| No significant terms | verify symbols are valid, try another library year, check the background, relax the cutoff and say so, try GSEA with a ranked list |
| Gene not found | convert identifier type, remove Ensembl version suffix, use official symbols |
| Results differ between tools | different library snapshots, backgrounds and gene mapping; compare the overlap genes |
| Unstable GSEA | fix `seed`, raise permutations (1,000 or more), restrict set sizes |
| Memory error with very large lists | restrict to top ranked genes or smaller libraries |
