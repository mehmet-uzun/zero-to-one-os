#!/usr/bin/env python3
"""Generic GPU training-environment preflight; writes env-report.json with a verdict.

Read-only checks: GPUs and driver (nvidia-smi), free memory per GPU against the brief's per-device
budget, other processes holding GPU memory, free disk at the run directory, training packages
importable, and optionally CUDA and bf16 support through torch (in a subprocess). It never kills
processes, installs packages or changes settings. Standard library only; no network.

Verdict: ready (all pass), ready-with-warnings (at least one warn), blocked (at least one fail).

Examples:
  python3 env_preflight.py --run-dir runs/2026-10-01-support-tone --need-gb 24 --disk-gb 60 --method sft --quant qlora
  python3 env_preflight.py --run-dir runs/x --need-gb 70 --method grpo --check-torch --min-driver 535

Exit codes: 0 ready; 3 ready-with-warnings; 1 blocked; 2 usage error.
"""
import argparse
import importlib.util
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

BASE_PACKAGES = ["torch", "transformers", "peft", "trl", "datasets", "accelerate"]
EXTRA_REQUIRED = {"qlora": ["bitsandbytes"]}
EXTRA_OPTIONAL = {"grpo": ["vllm"], "vlm": ["PIL"]}
TORCH_PROBE = ("import json, torch; ok = torch.cuda.is_available(); "
               "print(json.dumps({'torch': torch.__version__, 'cuda': ok, 'cuda_version': torch.version.cuda, "
               "'bf16': bool(ok and torch.cuda.is_bf16_supported()), 'devices': torch.cuda.device_count() if ok else 0}))")


def check(name, status, detail, fix=""):
    return {"name": name, "status": status, "detail": detail, "fix": fix}


def run_cmd(args, timeout=15):
    try:
        res = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, str(exc)
    if res.returncode != 0:
        return None, (res.stderr or res.stdout).strip()[:300]
    return res.stdout, ""


def parse_csv(text):
    return [[c.strip() for c in line.split(",")] for line in text.strip().splitlines() if line.strip()]


def query_gpus():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return None, "nvidia-smi not found"
    out, err = run_cmd([exe, "--query-gpu=index,name,memory.total,memory.used,driver_version",
                        "--format=csv,noheader,nounits"])
    if out is None:
        return None, f"nvidia-smi failed: {err}"
    gpus = []
    for row in parse_csv(out):
        if len(row) < 5:
            continue
        try:
            total, used = float(row[2]) / 1024, float(row[3]) / 1024      # MiB -> GiB
        except ValueError:
            continue
        gpus.append({"index": row[0], "name": row[1], "total_gb": round(total, 1),
                     "used_gb": round(used, 1), "free_gb": round(total - used, 1), "driver": row[4]})
    return gpus, ""


def query_processes():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return []
    out, _ = run_cmd([exe, "--query-compute-apps=pid,process_name,used_memory", "--format=csv,noheader,nounits"])
    procs = []
    for row in parse_csv(out or ""):
        if len(row) >= 3:
            try:
                procs.append({"pid": row[0], "name": Path(row[1]).name, "used_gb": round(float(row[2]) / 1024, 1)})
            except ValueError:
                continue
    return procs


def version_tuple(text):
    parts = []
    for p in str(text).split("."):
        digits = "".join(ch for ch in p if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def existing_parent(path):
    p = Path(path).resolve()
    while not p.exists() and p != p.parent:
        p = p.parent
    return p


def run_checks(args):
    checks, gpus = [], []
    gpu_list, err = query_gpus()
    if gpu_list is None or not gpu_list:
        status = "warn" if args.allow_other_accelerator else "fail"
        checks.append(check("gpu", status, err or "no GPU reported",
                            "install the GPU driver and tools, or confirm the accelerator manually "
                            "and rerun with --allow-other-accelerator"))
    else:
        gpus = gpu_list
        checks.append(check("gpu", "pass", f"{len(gpus)} GPU(s): " + ", ".join(f"{g['name']} {g['total_gb']} GB" for g in gpus)))
        if args.min_driver:
            low = [g for g in gpus if version_tuple(g["driver"]) < version_tuple(args.min_driver)]
            checks.append(check("driver", "fail" if low else "pass",
                                f"driver {gpus[0]['driver']} (minimum {args.min_driver})",
                                "upgrade the GPU driver to a version supported by the installed torch/CUDA" if low else ""))
        if args.need_gb:
            best_free = max(g["free_gb"] for g in gpus)
            best_total = max(g["total_gb"] for g in gpus)
            if best_free >= args.need_gb:
                checks.append(check("gpu-memory", "pass", f"{best_free} GB free on the best GPU, need {args.need_gb} GB per device"))
            elif best_total >= args.need_gb:
                checks.append(check("gpu-memory", "warn", f"only {best_free} GB free (total {best_total} GB), need {args.need_gb} GB",
                                    "free the memory held by other processes before launch"))
            else:
                checks.append(check("gpu-memory", "fail", f"largest GPU has {best_total} GB, need {args.need_gb} GB per device",
                                    "follow the playbook memory ladder: shorter max length, lighter method (LoRA, QLoRA), "
                                    "multi-GPU, or a smaller size class"))
        procs = query_processes()
        if procs:
            held = round(sum(p["used_gb"] for p in procs), 1)
            checks.append(check("gpu-processes", "warn", f"{len(procs)} process(es) hold {held} GB: "
                                + ", ".join(f"{p['name']}({p['pid']})" for p in procs[:5]),
                                "stop stale training or serving processes yourself if they are not needed"))
        else:
            checks.append(check("gpu-processes", "pass", "no other compute processes"))

    disk_root = existing_parent(args.run_dir)
    free_gb = round(shutil.disk_usage(disk_root).free / 1e9, 1)
    if free_gb >= args.disk_gb:
        checks.append(check("disk", "pass", f"{free_gb} GB free at {disk_root}, need {args.disk_gb} GB"))
    elif free_gb >= args.disk_gb / 2:
        checks.append(check("disk", "warn", f"{free_gb} GB free at {disk_root}, need {args.disk_gb} GB",
                            "lower save_total_limit or free space; checkpoints and merged exports are large"))
    else:
        checks.append(check("disk", "fail", f"{free_gb} GB free at {disk_root}, need {args.disk_gb} GB",
                            "free disk space or point the run directory at a larger volume"))

    required = list(args.packages) if args.packages else BASE_PACKAGES + EXTRA_REQUIRED.get(args.quant, [])
    optional = [] if args.packages else EXTRA_OPTIONAL.get(args.method, [])
    missing = [p for p in required if importlib.util.find_spec(p) is None]
    checks.append(check("packages", "fail" if missing else "pass",
                        ("missing: " + ", ".join(missing)) if missing else "importable: " + ", ".join(required),
                        "install the missing packages in this environment with pinned versions" if missing else ""))
    miss_opt = [p for p in optional if importlib.util.find_spec(p) is None]
    if miss_opt:
        checks.append(check("optional-packages", "warn", "missing: " + ", ".join(miss_opt),
                            "vllm speeds up GRPO generation; PIL is needed for image data"))

    torch_info = None
    if args.check_torch:
        out, err = run_cmd([args.python, "-c", TORCH_PROBE], timeout=120)
        if out is None:
            checks.append(check("torch-cuda", "fail", f"torch probe failed: {err}", "install a CUDA-enabled torch build"))
        else:
            torch_info = json.loads(out.strip().splitlines()[-1])
            if not torch_info["cuda"]:
                checks.append(check("torch-cuda", "fail", f"torch {torch_info['torch']} sees no CUDA device",
                                    "install a CUDA-enabled torch build matching the driver"))
            else:
                checks.append(check("torch-cuda", "pass", f"torch {torch_info['torch']}, CUDA {torch_info['cuda_version']}, "
                                    f"{torch_info['devices']} device(s)"))
                checks.append(check("bf16", "pass" if torch_info["bf16"] else "fail",
                                    "bf16 supported" if torch_info["bf16"] else "bf16 not supported",
                                    "" if torch_info["bf16"] else "use hardware with bf16; do not fall back to fp16"))

    statuses = {c["status"] for c in checks}
    verdict = "blocked" if "fail" in statuses else ("ready-with-warnings" if "warn" in statuses else "ready")
    return {"verdict": verdict, "platform": "generic-gpu",
            "checked_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "inputs": {"need_gb_per_device": args.need_gb, "disk_gb": args.disk_gb, "method": args.method,
                       "quant": args.quant},
            "gpus": gpus, "torch": torch_info, "checks": checks}


def build_parser():
    p = argparse.ArgumentParser(description="generic GPU training preflight -> env-report.json")
    p.add_argument("--run-dir", required=True, help="run directory; the report is written here")
    p.add_argument("--need-gb", type=float, help="per-device memory budget from the training brief")
    p.add_argument("--disk-gb", type=float, default=50.0, help="disk needed for checkpoints and export")
    p.add_argument("--method", default="sft", choices=["sft", "dpo", "orpo", "kto", "simpo", "grpo", "vlm"])
    p.add_argument("--quant", default="lora", choices=["full", "lora", "qlora"])
    p.add_argument("--packages", nargs="*", help="override the package list to check")
    p.add_argument("--check-torch", action="store_true", help="probe CUDA and bf16 through torch in a subprocess")
    p.add_argument("--python", default=sys.executable, help="interpreter of the training environment")
    p.add_argument("--min-driver", help="minimum GPU driver version, e.g. 535")
    p.add_argument("--allow-other-accelerator", action="store_true",
                   help="downgrade 'no nvidia-smi' to a warning for other accelerators checked by hand")
    p.add_argument("--out", help="report path (default <run-dir>/env-report.json)")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.need_gb is not None and args.need_gb <= 0:
        print("error: --need-gb must be positive", file=sys.stderr)
        return 2
    report = run_checks(args)
    out = Path(args.out) if args.out else Path(args.run_dir) / "env-report.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for c in report["checks"]:
        line = f"[{c['status'].upper():4s}] {c['name']}: {c['detail']}"
        print(line + (f"\n       fix: {c['fix']}" if c["fix"] and c["status"] != "pass" else ""))
    print(f"verdict: {report['verdict']} -> {out}")
    return {"ready": 0, "ready-with-warnings": 3, "blocked": 1}[report["verdict"]]


if __name__ == "__main__":
    sys.exit(main())
