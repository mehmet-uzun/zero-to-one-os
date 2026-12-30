# scRNA-seq troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: scanpy` / `leidenalg` / `umap` / `harmonypy` | package missing | `pip install scanpy anndata leidenalg umap-learn harmonypy`; if install is impossible, report what was not run |
| Genes and cells swapped | CSV loaded genes as rows | transpose when rows outnumber columns roughly fivefold; confirm with metadata |
| Metadata does not align | different index spelling | `adata.obs_names.intersection(meta.index)`, strip whitespace, compare case |
| Gene symbols versus Ensembl IDs | mixed identifier spaces | convert with a gene-annotation resource before marker or enrichment steps; report how many mapped |
| `TypeError` on arithmetic with `adata.X` | sparse matrix | `X = adata.X.toarray() if issparse(adata.X) else adata.X`; for means use `np.asarray(adata.X.mean(axis=0)).ravel()` to avoid densifying |
| Memory error | dense conversion of a large matrix | subset to HVGs first, keep operations sparse |
| No mitochondrial genes found | prefix differs (`mt-` in mouse) | `adata.var_names.str.startswith(("MT-", "mt-", "Mt-"))` or pass an explicit gene list |
| `IndexError` in `calculate_qc_metrics` | small gene panel | `percent_top=None` |
| All cells filtered out | thresholds too strict | print `.describe()` of the metrics, relax (for example `min_genes=100`, mito ceiling 25%) and justify |
| `n_neighbors must be less than n_samples` | too few cells | `n_neighbors=min(15, adata.n_obs - 1)` |
| Only one cluster | resolution too low | raise resolution (0.8 to 1.2) and recheck markers |
| Hundreds of tiny clusters | resolution too high | lower it; verify each cluster has distinct markers |
| NaN in correlations | missing gene-level annotation | mask `~np.isnan(x) & ~np.isnan(y)` before `pearsonr` |
| Too few cells for DE | under 3 cells per group | skip and say so, or pool types |
| Clusters follow batch | batch effect | Harmony or another integration, then recheck markers |
