# scRNA-seq pipeline with scanpy

Run QC gating first (`scrna-qc.md`). Everything below assumes an AnnData with cells as rows.

## 1. Load and validate

```python
import scanpy as sc, anndata as ad, pandas as pd
adata = sc.read_h5ad("data.h5ad")            # or sc.read_10x_h5(...), sc.read_10x_mtx(dir)
print(adata.n_obs, "cells x", adata.n_vars, "genes", list(adata.obs.columns))

df = pd.read_csv("counts.csv", index_col=0)  # CSV: check orientation
if df.shape[0] > df.shape[1] * 5:            # genes outnumber samples roughly fivefold
    df = df.T
adata = ad.AnnData(df)

meta = pd.read_csv("metadata.csv", index_col=0)
common = adata.obs_names.intersection(meta.index)
adata = adata[common].copy()
for col in meta.columns:
    adata.obs[col] = meta.loc[common, col]
```

## 2. Normalize, select features, reduce

```python
adata.layers["counts"] = adata.X.copy()
sc.pp.normalize_total(adata, target_sum=1e4)
sc.pp.log1p(adata)
adata.raw = adata.copy()                      # normalized, log-transformed, all genes
sc.pp.highly_variable_genes(adata, n_top_genes=2000)   # flavor="seurat_v3" needs raw counts and scikit-misc
sc.pp.scale(adata, max_value=10)
sc.tl.pca(adata, n_comps=50, mask_var="highly_variable")
var_ratio = adata.uns["pca"]["variance_ratio"]
sc.pp.neighbors(adata, n_neighbors=15, n_pcs=30)
sc.tl.umap(adata)
```

Use the elbow of `var_ratio` to choose `n_pcs` instead of defaulting blindly. `sc.tl.tsne(adata, n_pcs=30)` is an alternative embedding. Older scanpy versions use `use_highly_variable=True` in `sc.tl.pca`.

## 3. Cluster

```python
sc.tl.leiden(adata, resolution=0.5, random_state=0)   # needs leidenalg
print(adata.obs["leiden"].nunique(), "clusters")
```

| Method | Use |
|---|---|
| Leiden | default for single-cell; guaranteed connected communities; publication standard |
| Louvain | only for comparison with older analyses; may give disconnected communities |
| Hierarchical (ward, complete, average) | bulk expression matrices and sample-level clustering, under about 1,000 samples |
| Bootstrap consensus | when cluster confidence is required: repeated subsampling, cluster the train part, predict the held-out part (logistic regression), average co-clustering matrices |

Higher resolution gives more clusters; typical range 0.3 to 1.5. Validate:

```python
from sklearn.metrics import silhouette_score
silhouette_score(adata.obsm["X_pca"][:, :30], adata.obs["leiden"])   # above 0.5 is good, near 0 weak

for seed in range(5):                                                # stability across seeds
    sc.tl.leiden(adata, resolution=0.5, random_state=seed, key_added=f"leiden_{seed}")
# compare partitions with adjusted Rand index (sklearn.metrics.adjusted_rand_score)
```

Variance-explained questions on an expression matrix depend on orientation and transform (samples as rows, log10(x+1), log2(x+1), z-scored). State the exact variant, and print several if the request is ambiguous.

## 4. Markers

```python
sc.tl.rank_genes_groups(adata, groupby="leiden", method="wilcoxon", n_genes=100,
                        corr_method="benjamini-hochberg")
sc.get.rank_genes_groups_df(adata, group="0").head(10)
```
Methods: `wilcoxon` (non-parametric, robust), `t-test` (fast), `logreg` (classification-style). Continue in `scrna-annotation.md`.

## 5. Batch correction (Harmony)

```python
import harmonypy
sc.tl.pca(adata, n_comps=50)
ho = harmonypy.run_harmony(adata.obsm["X_pca"][:, :30], adata.obs, "batch", random_state=0)
adata.obsm["X_pca_harmony"] = ho.Z_corr.T
sc.pp.neighbors(adata, use_rep="X_pca_harmony")
sc.tl.leiden(adata, resolution=0.5); sc.tl.umap(adata)
```
Newer harmonypy versions may return `Z_corr` already cells by PCs; check the shape before transposing.

## 6. Seurat to scanpy

| Operation | Seurat | scanpy |
|---|---|---|
| Load 10x | `Read10X()` | `sc.read_10x_mtx()` |
| Create object | `CreateSeuratObject()` | `ad.AnnData()` |
| Normalize | `NormalizeData()` | `sc.pp.normalize_total()` then `sc.pp.log1p()` |
| Variable genes | `FindVariableFeatures()` | `sc.pp.highly_variable_genes()` |
| Scale | `ScaleData()` | `sc.pp.scale()` |
| PCA | `RunPCA()` | `sc.tl.pca()` |
| Neighbors | `FindNeighbors()` | `sc.pp.neighbors()` |
| Cluster | `FindClusters()` | `sc.tl.leiden()` |
| UMAP, t-SNE | `RunUMAP()`, `RunTSNE()` | `sc.tl.umap()`, `sc.tl.tsne()` |
| Markers | `FindMarkers()` | `sc.tl.rank_genes_groups()` |
| Subset | `subset(obj, subset = ...)` | `adata[adata.obs["col"] == val]` |
| Batch correction | `RunHarmony()` | `harmonypy.run_harmony()` |

The R-side pipeline is the same sequence: `PercentageFeatureSet(pattern = "^MT-")`, `subset`, `NormalizeData`, `FindVariableFeatures(nfeatures = 2000)`, `ScaleData`, `RunPCA(npcs = 50)`, `FindNeighbors(dims = 1:30)`, `FindClusters(resolution = 0.5)`, `RunUMAP(dims = 1:30)`.
