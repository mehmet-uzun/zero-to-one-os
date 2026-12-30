# Deep-learning integration with scvi-tools (Route D)

Use only when the question needs a probabilistic latent space: strong nonlinear batch effects, multimodal data, or mapping a query onto a trained reference. If Harmony already gives a clean UMAP, or the task is plain QC, clustering and markers, stay on Route A.

## Honesty contract

1. Preflight first. Every script in `scripts/scvi/` checks `import scvi`, `anndata`, `scanpy`, `numpy`. If one is missing it prints `pip install scvi-tools scanpy anndata` and exits 0 without running anything; relay that plan to the user and stop. Never describe hypothetical training results.
2. Raw integer counts only. Training scripts refuse normalized or log data. Never rename a normalized layer to `counts` to get past the check.
3. Report the device. Each script prints CUDA, MPS or CPU before training. CPU can be 10 to 50 times slower; say so, cap with `--max-epochs` for a smoke test, and never claim GPU training that did not happen.
4. Never overwrite the input. Outputs go to a new directory or file; `prepare_data.py` refuses output equal to input.
5. Installing scvi-tools pulls in PyTorch (large download); tell the user before running the install.
6. Load a saved model directory only from a source you trust: scvi-tools checkpoints are PyTorch files that can execute code when loaded.

## Model selection

```
Single-modality scRNA-seq counts
  no labels, want integration .................. scVI
  partial or full cell-type labels ............. scANVI (semi-supervised, entry point for label transfer)
Multimodal
  CITE-seq (RNA + protein tags) ................ totalVI
  Multiome (RNA + ATAC, same cells) ............ MultiVI
  scATAC-seq only (peak counts) ................ PeakVI
Spatial counts + matched labeled scRNA reference . DestVI (two-stage)
Spliced and unspliced layers ................... veloVI
Trained scANVI reference + new unlabeled query . scANVI load_query_data (scArches-style)
```

| Model | Minimum data | Script |
|---|---|---|
| scVI | raw counts, `batch_key` recommended | `train_model.py --model scvi` |
| scANVI | scVI input + `label_key` (partial labels fine, mark unlabeled with `--unlabeled-category`) | `--model scanvi` |
| totalVI | raw RNA counts + raw protein counts in `obsm` | `--model totalvi --protein-obsm <key>` |
| PeakVI | raw peak-by-cell matrix | `--model peakvi` |
| MultiVI | genes and peaks concatenated, `var['modality']` in `Gene Expression` and `Peaks` | `--model multivi` |
| DestVI | labeled single-cell reference + spatial counts | direct code below |
| veloVI | `spliced` and `unspliced` layers | `--model velovi` |

When several models fit, pick the most specific (totalVI over scVI if a protein matrix exists). `validate_adata.py --suggest` inspects `obs` and `obsm` and recommends one.

## Workflow

Paths are relative to the skill directory.

```bash
python3 scripts/scvi/validate_adata.py raw.h5ad --batch-key batch --suggest
python3 scripts/scvi/prepare_data.py raw.h5ad $TMPDIR/prepared.h5ad --batch-key batch --n-hvgs 2000
python3 scripts/scvi/train_model.py $TMPDIR/prepared.h5ad $TMPDIR/results --model scvi --batch-key batch
python3 scripts/scvi/differential_expression.py $TMPDIR/results/scvi_model \
    $TMPDIR/results/adata_scvi_trained.h5ad de.csv --groupby leiden
python3 scripts/scvi/transfer_labels.py $TMPDIR/results/scanvi_model prepared.h5ad query.h5ad $TMPDIR/mapped
```

- `prepare_data.py` runs minimal QC (`--skip-qc` if Route A QC is done), stashes raw counts in `layers['counts']` before normalizing, selects HVGs. HVG selection is an RNA step: for MultiVI and PeakVI prepare the feature set yourself so genes and peaks stay together.
- `train_model.py` writes `<model>_model/` and `adata_<model>_trained.h5ad` with `obsm['X_<model>']`. Cluster on it with `sc.pp.neighbors(adata, use_rep="X_scvi")` then Leiden and UMAP.
- scANVI cells labeled `Unknown` (or the chosen category) are predicted by `model.predict()`. `transfer_labels.py` is different: it maps a separate query onto an already-trained reference and warns when under half of the reference genes are present.
- Differential expression uses the model posterior (`model.differential_expression`, change mode, `--delta` default 0.25), not `rank_genes_groups`. Inspect `de_df.columns` directly; `mean_lfc`, `bayes_factor`, `proba_de` are stable across versions while convenience columns get renamed. For condition effects between samples, pseudobulk (Route A step 6) remains the replicate-aware route.
- `n_latent` default 10: raise to 20-30 for heterogeneous atlases, lower to 5-8 for small narrow data (under about 5k cells), otherwise the clusters speckle.

## Multimodal input shapes (most failures are formatting)

- totalVI: RNA counts in `layers['counts']`, protein counts (cells by proteins) in `obsm['protein_counts']` with identical cell order. Raw antibody counts, not normalized. The latent space is `obsm['X_totalvi']`; protein background is available via the loaded model's `get_protein_foreground_probability()`.
- MultiVI: one AnnData with `var['modality']` set explicitly. `train_model.py` takes `n_genes` from that column and treats the rest as regions. Never infer the split from feature-name patterns.
- DestVI is two fits, so `train_model.py` does not cover it:

```python
from scvi.model import CondSCVI, DestVI
CondSCVI.setup_anndata(sc_adata, layer="counts", labels_key="cell_type")
sc_model = CondSCVI(sc_adata, weight_obs=False); sc_model.train(max_epochs=200)
DestVI.setup_anndata(spatial_adata, layer="counts")
spatial_model = DestVI.from_rna_model(spatial_adata, sc_model); spatial_model.train(max_epochs=2500)
proportions = spatial_model.get_proportions()   # spots x cell types
```
  Subset both objects to shared genes first, and make sure the reference labels are clean; the deconvolution is only as good as the reference profiles.
- None of these models does QC. Run Route A QC (empty droplets, doublets, ambient RNA) first, or the learned profiles carry the artifacts.

## Interpreting and validating

- ELBO should fall and plateau. Flat from epoch 1 or NaN means a data problem (see below).
- A trained model is not automatically right. Plot the latent UMAP colored by batch (should mix) and by canonical markers or known labels (should still separate). A mixed-everything UMAP is over-integration.
- Report scvi-tools version, seed, `n_latent`, epochs, device, and HVG count.

## Troubleshooting and silent failures

| Symptom | Likely cause | Fix |
|---|---|---|
| `No module named 'scvi'` | not installed | install plan above; large PyTorch download |
| "does not look like raw integer counts" | normalized or log input | rerun `prepare_data.py` on the original raw file, or pass the layer that really holds counts |
| ELBO flat | degenerate `batch_key` (one value), mismatched `n_latent` | `validate_adata.py --batch-key` must show 2 or more batches; try `n_latent` 5-8 on small data |
| Loss becomes NaN | extreme outlier cells, all-zero genes | QC first; keep the `min_cells` filter |
| CUDA out of memory | batch size too large | lower `plan_kwargs={"batch_size": ...}` in the `train_*` function, or train on CPU with a small `--max-epochs` first pass |
| `KeyError` on a key flag | typo or wrong AnnData | run `validate_adata.py` with the same key flags before training |
| Query mapping warns about missing genes | independently selected HVGs | run `prepare_data.py` with the same `--n-hvgs` on both and restrict to the shared gene intersection |
| MultiVI nonsensical embeddings | missing or wrong `var['modality']` | set it explicitly |
| DestVI gene-mismatch error | different gene panels | subset both to shared genes before stage 1 |
| No `is_de_fdr_0.05` column | version renamed columns | read `de_df.columns`; use `proba_de` and `mean_lfc` |

scvi-tools trains without complaint on badly prepared data, so a flat ELBO or a UMAP that mixes cell types (not just batches) is often the only sign. Always visualize before reporting.
