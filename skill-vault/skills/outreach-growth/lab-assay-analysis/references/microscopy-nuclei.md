# Nuclear microscopy with CellProfiler 4.2.x

Scope: a repeatable `.cppipe` for nuclear counts, nuclear fluorescence and batch measurements on **one 2D grayscale TIFF nuclear channel per field**, black-is-zero pixels, bright nuclei on a dark background. Palette or white-is-zero TIFFs need explicit conversion. Volumes, multichannel cell painting and tissue-specific segmentation need a separate, separately validated pipeline; never silently project z-stacks or split channels.

## Runtime

Use the full CellProfiler 4.2.8 application or its official container (Linux amd64; emulated on Apple Silicon; pin the image by digest). `cellprofiler-core` alone lacks the segmentation and measurement modules. Do not upgrade the container's numpy or tifffile in place. Native pip installs have an old dependency stack (MySQL client headers, pinned scipy and scikit-image); keep any helper environment separate. Verify with `cellprofiler --version`. For containers, mount inputs, manifest, pipeline and outputs at the same absolute paths as the host, because LoadData CSV file URLs must resolve inside the container.

## Workflow

1. **Acquisition unit.** Plate, well, site, time point, pixel size, nuclear channel identity, camera bit depth, exposure, biological replicate. Keep original intensities; convert proprietary formats explicitly with Bio-Formats first.
2. **Manifest CSV** `sample_id,image_path,plate,well,site`. Sample IDs use letters, digits, dots, dashes, underscores and are nonnumeric (`sample_001`, not `001`; LoadData infers column types and turns `001` into `1`). Unique sample IDs and unique plate/well/site. No surrounding whitespace. Canonical well names (`A01`). TIFFs: uint8 or uint16, single plane, series and resolution level, nonconstant, MINISBLACK. Reject RGB, z-stacks and float images instead of guessing.
3. **Starting pipeline**: LoadData -> IdentifyPrimaryObjects -> intensity and size measurements -> outline overlay -> ExportToSpreadsheet. Starting diameter range 8-80 pixels, global Otsu threshold, no threshold smoothing, border objects excluded. Calibrate to the pixel size and nuclei. Name objects `Nuclei`, image `DNA`, metadata `Metadata_Sample`; keep the single-object `Image.csv` and `Nuclei.csv` export. Write the `.cppipe` in the GUI or from an official example for your assay; this skill does not ship one.
4. **Pilot** across controls, low and high density, dim images and plate edges. Inspect saved overlays for misses, splits, merges and edge exclusions; adjust thresholding and declumping, export the tuned `.cppipe`, then **freeze it**. Never tune settings per treatment to make counts agree.
5. **Batch run, headless**: `cellprofiler -c -r -p pipeline.cppipe --data-file load_data.csv -o OUTDIR --done-file DONE`. Without `--done-file` some non-complete statuses still exit 0, so require the file to contain `Complete`, then check `ModuleError_*` columns and the tables. Use an empty output directory per run and save a copy of the pipeline and the command.
6. **Aggregate** to the biological replicate. Thousands of cells from one well are not independent samples.

## Intensity scaling

With LoadData rescaling off, pixels divide by the integer storage maximum (uint8 -> 255, uint16 -> 65535). A 12-bit camera saved as uint16 peaks near 0.0625. Do not compare intensities across bit depths, exposures, gains or staining batches without calibration. Check saturation at the storage maximum and, separately, at the detector's true ceiling (4095 for 12-bit). More than about 1% saturated pixels is a triage prompt, not a limit. Mean per-pixel intensity is 0-1; integrated intensity sums pixels and may exceed 1; a field mean over nuclei weights each nucleus equally. Illumination correction uses a separately estimated flat-field; never normalize each image to its own minimum and maximum.

## Output checks

- `Image.csv` one row per field with `Count_Nuclei`; `Nuclei.csv` one row per accepted object keyed by `ImageNumber`, `ObjectNumber` (1..count per image). Reject duplicate keys, orphan rows, missing object indices, fractional counts, nonfinite or negative intensities and nonpositive areas. A zero-nucleus field stays present with null means and a warning. Area is in square pixels.
- Counts per field, area distribution (inflated area suggests merges or background; many tiny objects suggest debris or noise), control behavior.
- A passing count check does not prove correct segmentation: compare against manually counted fields spanning the density range, assessing misses, splits and merges, not only mean correlation. Overlapping tiles need an explicit deduplication and edge policy. Review out-of-focus fields.
- "Complete" means the engine and the consistency checks passed, not that segmentation is biologically accurate.
