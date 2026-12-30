# Marker genes, annotation, trajectory, cell communication

## Annotation from marker panels

```python
import numpy as np, pandas as pd
from scipy.sparse import issparse

panels = {                                   # starting panels (PBMC); replace per tissue
    "CD4 T": ["CD3D", "CD4", "IL7R", "TCF7"],
    "CD8 T": ["CD3D", "CD8A", "CD8B", "GZMK"],
    "Treg": ["FOXP3", "IL2RA", "CTLA4"],
    "NK": ["NKG7", "GNLY", "KLRD1", "KLRB1"],
    "B": ["CD19", "MS4A1", "CD79A", "CD79B"],
    "Plasma": ["IGHG1", "MZB1", "SDC1", "XBP1"],
    "CD14 mono": ["CD14", "LYZ", "FCN1", "S100A9"],
    "CD16 mono": ["FCGR3A", "MS4A7", "CDKN1C"],
    "DC": ["FCER1A", "CD1C", "CLEC10A"],
    "pDC": ["IL3RA", "GZMB", "SERPINF1", "ITM2C"],
    "Platelet": ["PPBP", "PF4", "TUBB1"],
}
X = adata.raw.X if adata.raw is not None else adata.X
X = X.toarray() if issparse(X) else X
genes = adata.raw.var_names if adata.raw is not None else adata.var_names
expr = pd.DataFrame(X, index=adata.obs_names, columns=genes)
scores = {ct: expr[[g for g in gs if g in expr.columns]].mean(axis=1)
              .groupby(adata.obs["leiden"]).mean()
          for ct, gs in panels.items() if any(g in expr.columns for g in gs)}
assign = pd.DataFrame(scores).idxmax(axis=1)
adata.obs["cell_type"] = adata.obs["leiden"].map(assign)
```

Tumor microenvironment panels: cancer cells (EPCAM, KRT8, KRT18, KRT19), fibroblasts (COL1A1, COL1A2, DCN, ACTA2), endothelial (PECAM1, VWF, CDH5), macrophages (CD68, CD163, MSR1), exhausted T cells (PDCD1, HAVCR2, LAG3, TIGIT).

Rules:

1. Use 3 to 5 markers per type; check negative markers as well.
2. Mean expression matters, not only presence; compute in-type versus out-of-type enrichment per marker.
3. Re-cluster ambiguous clusters at higher resolution before naming them.
4. A reference-based method (`sc.tl.ingest`, label transfer) is an alternative when a curated reference exists.
5. Review top markers by hand; do not accept the highest-scoring label blindly. Panels are a hypothesis, the data decide.
6. A marker-database lookup (CellMarker, Human Protein Atlas, PanglaoDB) supplies candidates; exact cell-type names are required by some of these, so list valid names first.

Visualize: `sc.pl.dotplot`, `sc.pl.stacked_violin`, `sc.pl.umap(adata, color=[...])`.

## Trajectory and pseudotime

Use for differentiation, cell cycle, time-course stimulation, disease progression.

```python
adata.uns["iroot"] = int(np.flatnonzero(adata.obs["leiden"] == "0")[0])   # choose the biological start
sc.tl.diffmap(adata); sc.tl.dpt(adata)            # diffusion pseudotime: adata.obs["dpt_pseudotime"]
sc.tl.paga(adata, groups="leiden"); sc.pl.paga(adata)
sc.tl.umap(adata, init_pos="paga")
```

- Root cell choice is critical; pick it from biology (stem or progenitor marker), not from cluster 0 by habit.
- DPT suits linear trajectories; PAGA handles branching; RNA velocity (scVelo: `filter_and_normalize`, `moments`, `velocity`, `velocity_graph`) adds direction when spliced and unspliced counts exist.
- Validate that marker genes follow the expected order along pseudotime.

## Ligand-receptor communication

1. Get ligand-receptor pairs from a curated resource (OmniPath integrates CellPhoneDB and CellChatDB; the CellPhoneDB and LIANA packages bundle their own).
2. Keep pairs where both genes are present and expressed: for example detected in at least 10% of cells of the sender and receiver type, mean expression above 0.1 after normalization.
3. Score each (sender type, receiver type, ligand, receptor) with the product or minimum of mean expressions, ideally with a permutation test over shuffled cell-type labels.
4. Filter by biology (for example tumor to T cell), rank by score, and look at the receptor's downstream signalling and transcription factors.
5. Treat results as hypotheses; cross-check with literature. Scores do not prove signalling.
