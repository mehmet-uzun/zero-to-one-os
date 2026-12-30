---
name: edge-vision-perception
description: "Design, budget, and verify real-time multimodal computer vision, pose/action perception, and edge AI kiosk deployments (ONNX, TensorRT, CoreML, MediaPipe, camera streams, latency/FPS caps, on-device privacy frame discard). Bilgisayarli goru, hareket algilama, edge kamera ve kiosk mimarisi."
metadata:
  source: "community:original"
  license: "Apache-2.0"
  upstream: "original"
---

# Edge Vision and Multimodal Perception Systems

Architect and validate real-time camera, pose/gesture, action-fusion, and edge AI kiosk deployments before buying hardware or training custom models.

## When to use

- Building a camera-driven pose, gesture, object, or operational-analytics pipeline on edge devices (Jetson, Apple Silicon, mobile NPU, industrial IPC, interactive kiosk).
- Budgeting FPS, inference latency, multi-stream GPU/NPU utilization, and bandwidth before committing to a model family or sensor BOM.
- Designing privacy-by-design video systems where raw frames must be discarded in memory and only anonymized telemetry or pose keypoints leave the device.

## When not to use

- Offline batch image generation or static graphic design (`banner-social-graphics`, `image-generate-edit`).
- General cloud backend APIs without real-time sensor streams.

## Steps

1. **Lock the perception contract:** Define target event, required FPS, max end-to-end latency (capture + preprocess + infer + postprocess + UI/alert), lighting range, camera mount geometry, and failure fallback.
2. **Run the deterministic latency budget first:**
   ```bash
   python3 scripts/vision_latency_budget.py --fps 30 --inference-ms 14 --preprocess-ms 4 --postprocess-ms 3 --streams 2 --width 1280 --height 720
   ```
   Never ship a pipeline whose utilization exceeds `0.80` on target hardware without quantization (`FP16`/`INT8`), resolution tuning, or frame-skipping.
3. **Enforce on-device privacy by design:** Strip raw RGB frames immediately after keypoint/box extraction unless explicit signed consent and encrypted retention policies exist. Log only structured events.
4. **Verify kiosk and field resilience:** Add camera disconnect watchdog, auto-exposure lock / low-light calibration, thermal throttling alert, and offline ring-buffer sync (see `references/guide.md`).

## Verification

- `python3 scripts/vision_latency_budget.py --self-test` exits 0 and target hardware budget passes with >= 20% headroom.
- Privacy gate confirms zero raw video persistence by default and fallback behavior on camera loss is documented.
