---
name: computer-vision-pipeline
description: "Use for image/video analysis pipelines: object detection, segmentation, multi-object tracking, OCR and layout, dataset audit, annotation conversion and splits, quantization, edge deployment. TR: görüntü işleme, nesne tespiti, takip, anotasyon, edge çıkarım."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Computer vision pipeline

Build an image or video analysis pipeline end to end: a model selection ladder, a deterministic dataset preparation script, an optimization path per deployment target, and a biometric/PII compliance gate before release.

## When to use
- Detection, segmentation, classification, multi-object tracking, OCR or document layout work.
- Auditing, converting, splitting or validating an annotated image dataset.
- Quantizing or exporting a trained model for a target (cloud GPU, edge GPU, CPU, mobile).

## When not to use
- A one-off visual question or reasoning task that a multimodal LLM can answer by prompting: no pipeline needed.
- Generic MLOps beyond the model itself (feature stores, retraining infrastructure).
- Robot-level perception integration (timestamps, fusion, planning): use `robotics-systems-engineer`.
- Microcontroller-class inference firmware: use `embedded-firmware-engineer`.

## Requirements
- Dataset script: Python 3 standard library only.
- Training, inference, OCR and tracking need optional libraries chosen per task (a deep learning framework, OpenCV, an OCR engine, a runtime such as ONNX Runtime or TensorRT). Check licences first: some popular detector families are AGPL, which blocks closed-source commercial use without a paid licence; permissive alternatives exist.
- No API key or paid service is required. A multimodal LLM is an optional prototyping aid.

## Steps
1. **Requirements.** Write down: target classes, real-time need and target FPS, speed versus accuracy priority, deployment target, dataset size and annotation quality, licence constraints. Ask for what is missing; do not assume.
2. **Model ladder.** Climb only as far as needed:
   1. Zero-shot prototype with a foundation model (open-vocabulary detector, promptable segmenter, image-text embeddings, or a multimodal LLM) to validate the concept before labeling anything.
   2. Fine-tuned lightweight detector once classes are fixed and latency or cost matters.
   3. Transformer detector when the accuracy budget tolerates the latency (often better on complex scenes, no NMS).
   4. Bespoke architecture only if the above miss the accuracy, latency or domain target; justify the maintenance cost in writing.
   See [references/architectures.md](references/architectures.md) for the requirement-to-architecture table and indicative speed/accuracy figures.
3. **Dataset.** Audit, convert, split with the bundled script (see Dataset script below). Fix empty and duplicate images before splitting. Hold the test split out untouched until the final evaluation.
4. **Train and validate.** Track experiments with any tracker (MLflow, Weights & Biases or plain CSV). Evaluate with the targets in [Metric targets](#metric-targets). Inspect failure cases by class and by object size, not only the aggregate.
5. **Video, counting, trajectories.** Use multi-object tracking, never independent per-frame detections. Reset tracker state when a new, independent stream starts on a reused model instance, otherwise stale IDs leak across streams. Use appearance-based re-identification (BoT-SORT, DeepSORT style) when occlusion or camera handoff matters. Keep capture and inference in separate threads with bounded queues, and on stop release the capture first so a blocked read returns.
6. **OCR and documents.** Run OCR on a cleaned image; keep a per-field confidence and route low-confidence fields to human review. Resolve layout (text, title, list, table, figure regions) with a dedicated layout-analysis model or a multimodal LLM, not contour heuristics. Convert BGR to RGB before feeding models trained on RGB. Include titles and list items when collecting text regions.
7. **Optimize and deploy.** Pick the path from the table below; benchmark before and after on the real target with warm-up runs and report P50 and P99 latency. Re-check accuracy after quantization with a representative calibration set.
8. **Compliance gate.** Before any release that touches faces or personal data, pass the checklist in [references/compliance.md](references/compliance.md).

### Optimization path by deployment target
| Target | Path |
|---|---|
| NVIDIA GPU (cloud) | framework model, ONNX, TensorRT FP16 |
| NVIDIA GPU (edge) | framework model, TensorRT INT8 with calibration |
| Intel CPU | ONNX, OpenVINO |
| Apple silicon | CoreML |
| Generic CPU | ONNX Runtime |
| Mobile | TFLite or ONNX Mobile |

### Precision trade-off (indicative)
| Precision | Size | Speed | Accuracy drop |
|---|---|---|---|
| FP32 | 100% | 1x | 0% |
| FP16 | 50% | 1.5-2x | under 0.5% |
| INT8 | 25% | 2-4x | 1-3% |

Check the inference engine's major-version API before copying export code: build and workspace-limit calls changed in recent TensorRT major versions, so pin the version and follow its docs.

### Metric targets
| Metric | Real-time | High accuracy | Edge |
|---|---|---|---|
| FPS | over 30 | over 10 | over 15 |
| mAP@50 | over 0.6 | over 0.8 | over 0.5 |
| Latency P99 | under 50 ms | under 150 ms | under 100 ms |
| GPU memory | under 4 GB | under 8 GB | under 2 GB |
| Model size | under 50 MB | under 200 MB | under 20 MB |

General detection targets when no product target exists: mAP@50 over 0.7, mAP@50:95 over 0.5, precision and recall over 0.8. Treat these as starting points and replace them with the product's real requirement.

### Dataset script
`scripts/dataset_pipeline_builder.py` uses only the standard library. Check the interface first:
```bash
python3 scripts/dataset_pipeline_builder.py --help
```
Subcommands (the real interface; it differs from older examples that pass a bare directory and flags like `--annotations` or `--clean`):
```bash
# Format, image count, class distribution, warnings
python3 scripts/dataset_pipeline_builder.py analyze --input data/raw [--json]

# Integrity: empty images, duplicate images (hash), label validity
python3 scripts/dataset_pipeline_builder.py validate --input data/raw [--format yolo|coco|voc] [--json]

# Annotation conversion: yolo, coco, voc (source auto-detected)
python3 scripts/dataset_pipeline_builder.py convert --input data/raw --output data/coco --format coco

# Seeded split (ratios must sum to 1); images are symlinked, not copied
python3 scripts/dataset_pipeline_builder.py split --input data/raw --output data/final \
    --train 0.8 --val 0.1 --test 0.1 --stratify --seed 42

# Augmentation config for albumentations, torchvision or ultralytics
python3 scripts/dataset_pipeline_builder.py augment-config --task detection --intensity medium \
    --framework albumentations --output aug.json
```
Verified behavior and limits (checked on a synthetic dataset):
- `validate` reports empty and duplicate images; `analyze` does not detect either, and neither opens files to find truly corrupted images. Add a decode pass with an image library if corruption matters.
- `--stratify` only stratifies YOLO datasets and only by the first label of each image; other formats fall back to a random split. Very small classes can leave a split empty.
- `convert` writes annotation files only; copy or link the images yourself. Pass `--output` to `split` to avoid writing into the source tree, and never re-split a directory that already contains a previous split output.
- Split ratios by dataset size: under 1,000 images 70/15/15; 1,000 to 10,000 images 80/10/10; over 10,000 images 90/5/5.
- Augmentation guidance: flips and small rotation by default; vertical flip only if orientation invariant; mosaic and mixup mainly for detector training; do not augment the validation or test splits.

## Verification
- Dataset: `validate` shows zero errors, duplicates resolved or justified, split counts match the chosen ratios, and no file appears in two splits (check by hash, not name).
- Model: metrics on the untouched test split meet the stated target; failure cases per class reviewed.
- Deployment: latency and memory measured on the actual target after optimization, with the accuracy change after quantization reported next to the speedup.
- Compliance: checklist in `references/compliance.md` completed or marked not applicable with a reason.
- State what was not verified (for example no target hardware available).

## Pitfalls
- Per-frame detections used for counting or trajectories instead of tracking; tracker state carried across independent streams.
- Test-set leakage: duplicates or near-duplicate frames from the same video split across train and test. Split by source video or scene.
- Calibrating INT8 on unrepresentative data; always re-measure accuracy.
- Deploying a detector family under a licence the product cannot satisfy.
- Contour heuristics for document layout; use a layout model.
- Copying export code across inference-engine major versions without checking the API.
- Face or document PII features shipped without legal basis, retention policy or bias testing.

## References
- [references/architectures.md](references/architectures.md): requirement-to-architecture table, indicative speed and accuracy, CNN versus transformer trade-offs.
- [references/compliance.md](references/compliance.md): biometric and PII gate.
