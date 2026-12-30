#!/usr/bin/env python3
"""Benchmark an OpenAI-compatible streaming chat endpoint: TTFT, inter-token latency, throughput.

Standard library only. Prompts file: JSONL rows {"prompt": "..."} or plain text lines.
Usage:
  python3 bench_endpoint.py --base-url http://localhost:8000/v1 --model <id> \
      --prompts prompts.jsonl --concurrency 16 --requests 200 --max-tokens 256
Prints one JSON summary on stdout; exit 1 if any request failed and --fail-on-error is set.
Chunks are counted as tokens (one streamed delta is approximately one token); use the engine's own
metrics when exact token counts matter.
"""
import argparse
import json
import os
import statistics
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor


def load_prompts(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
                out.append(row["prompt"] if isinstance(row, dict) else str(row))
            except (ValueError, KeyError):
                out.append(line)
    if not out:
        raise SystemExit("no prompts found")
    return out


def one_request(base_url, model, prompt, max_tokens, api_key, timeout):
    body = json.dumps({
        "model": model, "stream": True, "max_tokens": max_tokens, "temperature": 0,
        "messages": [{"role": "user", "content": prompt}],
    }).encode()
    req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions", data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    if api_key:
        req.add_header("Authorization", "Bearer " + api_key)
    t0 = time.perf_counter()
    first = None
    stamps = []
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            for raw in resp:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    delta = json.loads(data)["choices"][0].get("delta", {})
                except (ValueError, KeyError, IndexError):
                    continue
                if delta.get("content"):
                    now = time.perf_counter()
                    if first is None:
                        first = now
                    stamps.append(now)
    except Exception as exc:  # noqa: BLE001 - report any transport failure
        return {"ok": False, "error": str(exc)[:200]}
    end = time.perf_counter()
    if first is None:
        return {"ok": False, "error": "no content received"}
    gaps = [b - a for a, b in zip(stamps, stamps[1:])]
    return {"ok": True, "ttft": first - t0, "total": end - t0, "chunks": len(stamps),
            "itl": statistics.mean(gaps) if gaps else 0.0}


def pct(values, p):
    if not values:
        return None
    s = sorted(values)
    k = min(len(s) - 1, max(0, int(round(p / 100 * (len(s) - 1)))))
    return round(s[k], 4)


def run(args):
    prompts = load_prompts(args.prompts)
    results = []
    lock = threading.Lock()

    def job(i):
        r = one_request(args.base_url, args.model, prompts[i % len(prompts)], args.max_tokens, args.api_key, args.timeout)
        with lock:
            results.append(r)

    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        list(ex.map(job, range(args.requests)))
    wall = time.perf_counter() - t0
    ok = [r for r in results if r["ok"]]
    errors = [r["error"] for r in results if not r["ok"]]
    chunks = sum(r["chunks"] for r in ok)
    return {
        "requests": args.requests, "concurrency": args.concurrency, "ok": len(ok), "errors": len(errors),
        "error_samples": errors[:3], "wall_seconds": round(wall, 3),
        "requests_per_second": round(len(ok) / wall, 3) if wall else None,
        "output_chunks_per_second": round(chunks / wall, 3) if wall else None,
        "ttft_p50": pct([r["ttft"] for r in ok], 50), "ttft_p95": pct([r["ttft"] for r in ok], 95),
        "inter_chunk_latency_mean_s": round(statistics.mean([r["itl"] for r in ok]), 5) if ok else None,
        "total_p50": pct([r["total"] for r in ok], 50), "total_p95": pct([r["total"] for r in ok], 95),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url", required=True, help="for example http://localhost:8000/v1")
    ap.add_argument("--model", required=True)
    ap.add_argument("--prompts", required=True)
    ap.add_argument("--concurrency", type=int, default=8)
    ap.add_argument("--requests", type=int, default=50)
    ap.add_argument("--max-tokens", type=int, default=256)
    ap.add_argument("--timeout", type=float, default=300.0)
    ap.add_argument("--api-key", default=os.environ.get("BENCH_API_KEY", ""),
                    help="optional bearer token; defaults to the BENCH_API_KEY environment variable (avoid putting keys on the command line)")
    ap.add_argument("--fail-on-error", action="store_true")
    args = ap.parse_args(argv)
    summary = run(args)
    print(json.dumps(summary, indent=2))
    return 1 if (args.fail_on_error and summary["errors"]) else 0


if __name__ == "__main__":
    sys.exit(main())
