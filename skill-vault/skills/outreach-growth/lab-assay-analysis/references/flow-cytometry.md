# Flow cytometry gating (FlowKit)

Apply or build gating strategies, analyze FCS batches, reproduce supported FlowJo workspace analyses. FlowKit supports GatingML 2.0 and a subset of FlowJo 10: polygon, rectangle, ellipse, quadrant and Boolean gates and documented transforms. Plugins, derived parameters or specialized models may not reproduce; import success alone does not establish agreement with FlowJo.

## Install

Pin the FlowKit version in a separate virtual environment (the notes below were verified for 1.3.x with a recent NumPy and pandas below 3), and print `flowkit.__version__` in the report. Check the signature of any API call against the installed release.

## Workflow

1. **Analysis definition.** `Session` for programmatic or GatingML strategies; `Workspace` for FlowJo sample-specific gates, compensation and transforms. Ask for the actual strategy and controls when thresholds were not supplied; demonstration thresholds are not transferable biology.
2. **Sample and channel identity.** Match detector (PnN) labels to compensation matrices and gate dimensions; PnS marker names can be empty or repeated. The default sample ID is the FCS `$FIL` keyword, which can differ from the filename; reject ID collisions before loading a batch; `filename_as_id` only when basenames match the definition.
3. **Coordinate system.** Decide whether events are already compensated (an FCS exported compensated must not be compensated again) and apply compensation **before** nonlinear transforms. Gate thresholds must be in the same coordinates as the transformed or untransformed dimension. Classical spillover compensation is not spectral unmixing; confirm how spectral data were unmixed.
4. **Hierarchy and controls.** Keep parent gates and full paths including `root`. Review time stability, debris, singlets, viability, then phenotype gates. Compensate from single-stain controls; set positivity from FMO or negative controls.
5. **Analyze on all events**, then inspect gate overlays and sample QC. A plot subsample is not the population denominator.
6. **Export** counts with denominators and provenance: gate paths, sample IDs, total events, input hashes, package versions, definition. Events from one specimen are not independent replicates.

## Event sources and compensation

- `Sample` applies FlowIO preprocessing (gain, log encoding, time scaling) on load; `source="raw"` therefore means before compensation and transforms, not necessarily the DATA segment. Reserve `preprocess=False` for investigating encoding.
- `source="comp"` needs compensation applied to the Sample; `source="xform"` needs a transform. State the source explicitly; do not rely on the default. Gating through a `GatingStrategy` does not populate the Sample's `comp` or `xform` arrays.
- `fk.Matrix(spill, detectors, fluorochromes=...)`: detector names in matrix order; check all detectors present, finite, nonsingular. Identity means "no spillover", not a fallback for a missing matrix. For GatingML export supply nonempty fluorochrome labels, or the XML fails schema validation on re-import. Registering a matrix does not apply it: set `compensation_ref` on each `Dimension` (`"FCS"` uses each sample's own spillover keyword; the default is `"uncompensated"`).
- `LogicleTransform(param_t, param_w, param_m, param_a)` handles signed fluorescence. FlowJo's biex transform is distinct; substituting logicle or an arcsinh cofactor changes gate membership. Register with `add_transform`, reference by ID per dimension. If a justified threshold is on the compensated linear scale, transform it with the same object. Never re-transform workspace-imported gates.
- Compensated negative values are legitimate: do not clip them or drop those events to allow a log scale.

## Gates and results

- Top-level gates have path `("root",)`; a child of `Cells` has `("root","Cells")` (the gate's own name is excluded). Rectangle lower bound inclusive, upper exclusive; missing bound unbounded. Events near polygon edges and thresholds differ between software.
- Report columns: `count` (events passing the gate and ancestors), `absolute_percent` (of all events), `relative_percent` (of the parent); percentages, not fractions. Join on sample ID plus full population path. Gate names can repeat under different parents. A quadrant is reported at its owning QuadrantGate's path with the owner in a separate column; its children use the full path. Use unique quadrant names (membership lookup cannot disambiguate repeats).
- Empty parent: relative percent is undefined (the library may report 0 or NaN); export blank with an explicit flag, distinct from a valid 0% under a nonempty parent.
- Masks via `get_gate_membership` keep event order; child masks are subsets of parents; their sum equals the count. Boolean and overlapping gates need not sum to the parent; exclusive quadrants should partition it.
- GatingML export is a template by default and does not carry per-sample overrides; export per sample when custom gates exist. A WSP export is not a guaranteed round-trip: validate any conversion.

## Workspaces

- Pass explicit FCS files; keep missing-sample metadata (`load_missing_file_data=True`, `find_fcs_files_from_wsp=False`) so a partial group cannot look complete. Compare `get_sample_ids(group, loaded_only=False)` with the loaded set; fail on empty groups or missing samples. Do not follow file paths embedded in a workspace. For an intentional partial group analyze explicit sample IDs and report included and missing IDs.
- `$FIL`, file basename and workspace sample name can disagree; inspect them rather than matching by position. When a reviewed mapping is needed, build `fk.Sample(path, sample_id=workspace_id, use_flowjo_labels=True)` objects with unique IDs.
- Compare counts, percentages and overlays to the original FlowJo export on representative samples, including overrides and rare gates, and record both software versions and any mismatch.

## Fluorescence summaries

Name the statistic (mean or median) and the event source; keep sample and gate path and report the event count. Get the gate mask first, then apply the matrix and read the detector from `source="comp"`. Workspace `get_gate_events(..., source="comp")` silently returns raw events when the sample has no matrix, and its default source applies compensation and transforms; the Session method defaults to raw unless a matrix or transform is passed, so identical-looking calls differ. Empty gates have no mean or median: return missing and count 0. Negative values make geometric means inappropriate. Across samples account for panel, instrument, batch, controls and calibration. A transformed display value is not an intensity on the original scale.

## Minimal programmatic strategy

```python
import flowkit as fk, numpy as np
sample = fk.Sample("sample.fcs")
gs = fk.GatingStrategy()
gs.add_comp_matrix("spill", fk.Matrix(np.array([[1.0, 0.1], [0.2, 1.0]]), ["FL1-A", "FL2-A"],
                                      fluorochromes=["FITC", "PE"]))   # teaching values
lg = fk.transforms.LogicleTransform(param_t=262144, param_w=0.5, param_m=4.5, param_a=0)
gs.add_transform("logicle", lg)
gs.add_gate(fk.gates.RectangleGate("Cells", [fk.Dimension("FSC-A", range_min=50, range_max=300)]), gate_path=("root",))
lo, hi = lg.apply(np.array([50.0, 600.0]))
gs.add_gate(fk.gates.RectangleGate("Positive", [fk.Dimension("FL1-A", compensation_ref="spill",
            transformation_ref="logicle", range_min=float(lo), range_max=float(hi))]), gate_path=("root", "Cells"))
session = fk.Session(gating_strategy=gs, fcs_samples=[sample])
session.analyze_samples(use_mp=False)
report = session.get_analysis_report()
```

Matrix, thresholds and transform parameters are synthetic; replace them with the study's validated settings. Add denominators yourself (`sample_event_count`, `parent_event_count`) before exporting `report`.
