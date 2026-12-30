#!/usr/bin/env python3
"""Deterministic edge computer-vision FPS, latency headroom, and bandwidth budget calculator."""

from __future__ import annotations

import argparse
import json
import sys


def evaluate(fps: float, inference_ms: float, preprocess_ms: float, postprocess_ms: float, streams: int, width: int, height: int) -> dict:
    if fps <= 0 or streams <= 0 or width <= 0 or height <= 0:
        raise ValueError("fps, streams, width, and height must be positive")
    frame_budget_ms = 1000.0 / fps
    per_frame_ms = inference_ms + preprocess_ms + postprocess_ms
    total_ms_per_slot = per_frame_ms * streams
    utilization = round(total_ms_per_slot / frame_budget_ms, 3)
    raw_mbps = round((width * height * 3 * 8 * fps * streams) / 1_000_000.0, 2)
    h264_est_mbps = round(raw_mbps * 0.015, 2)
    verdict = "PASS" if utilization <= 0.80 else ("WARN_TIGHT_HEADROOM" if utilization <= 1.0 else "FAIL_FRAME_DROP")
    recommendations = []
    if utilization > 0.80:
        recommendations.append("Quantize model to FP16/INT8 or lower input resolution to restore >= 20% headroom.")
    if streams > 1 and utilization > 0.80:
        recommendations.append("Enable dynamic batching or frame-skipping on secondary streams.")
    return {
        "fps": fps,
        "streams": streams,
        "frame_budget_ms": round(frame_budget_ms, 2),
        "per_frame_ms": round(per_frame_ms, 2),
        "total_compute_ms_per_slot": round(total_ms_per_slot, 2),
        "utilization": utilization,
        "raw_memory_bandwidth_mbps": raw_mbps,
        "compressed_stream_est_mbps": h264_est_mbps,
        "verdict": verdict,
        "recommendations": recommendations,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Edge computer-vision latency & headroom budget checker")
    ap.add_argument("--fps", type=float, default=30.0)
    ap.add_argument("--inference-ms", type=float, default=12.0)
    ap.add_argument("--preprocess-ms", type=float, default=3.0)
    ap.add_argument("--postprocess-ms", type=float, default=2.0)
    ap.add_argument("--streams", type=int, default=1)
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        ok = evaluate(30, 12, 3, 2, 1, 1280, 720)
        fail = evaluate(30, 20, 5, 3, 2, 1920, 1080)
        assert ok["verdict"] == "PASS" and fail["verdict"] == "FAIL_FRAME_DROP", (ok, fail)
        print(json.dumps({"status": "SELF_TEST_PASS", "sample_pass": ok, "sample_fail": fail}, indent=2))
        return

    res = evaluate(args.fps, args.inference_ms, args.preprocess_ms, args.postprocess_ms, args.streams, args.width, args.height)
    print(json.dumps(res, indent=2))
    if res["verdict"] == "FAIL_FRAME_DROP":
        sys.exit(2)


if __name__ == "__main__":
    main()
