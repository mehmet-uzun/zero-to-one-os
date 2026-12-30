# Edge Vision, Pose Estimation & Kiosk Field Reference

## 1. Latency Budget Targets

| Use Case | Target FPS | Max End-to-End Latency | Recommended Runtime |
| :--- | :--- | :--- | :--- |
| Interactive movement / exergaming / pose feedback | 30-60 FPS | <= 50 ms | CoreML / MediaPipe / TensorRT FP16 |
| Retail / QSR queue & service-time analytics | 5-15 FPS | <= 300 ms | ONNX Runtime / TensorRT INT8 |
| Industrial PPE / safety kiosk check | 15-30 FPS | <= 150 ms | TensorRT / OpenVINO |

## 2. Privacy-by-Design Edge Checklist

- Keep raw video frames strictly in volatile RAM; discard immediately after inference.
- Output structured JSON telemetry (counts, dwell times, skeleton keypoints, compliance flags) instead of faces or PII.
- Enforce local TLS or signed queue batches when syncing aggregated metrics to the cloud.

## 3. Field Deployment & Kiosk Watchdog Checklist

- Verify camera focal length, field of view (FOV), glare/backlight handling, and fixed white balance.
- Implement a systemd / launchd watchdog that restarts capture on USB/RTSP stall and raises a health heartbeat alert after 3 missed intervals.
- Measure sustained thermal performance after 30 minutes of continuous load (not just cold-start benchmarks).
