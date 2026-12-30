#!/usr/bin/env python3
"""Routing regression evaluator for Zero-to-One OS Unified 3-Harness Router."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_FIXTURE = ROOT / "evals" / "routing" / "dev_z2o.jsonl"
RECEIPT_OUT = ROOT / "logs" / "routing-eval-receipt.json"

sys.path.insert(0, str(ROOT / "tools"))
from z2o_route import is_silent_prompt, route_prompt  # noqa: E402


def evaluate(fixture_path: Path, harness: str = "antigravity") -> dict:
    lines = [ln.strip() for ln in fixture_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    cases = [json.loads(ln) for ln in lines]

    pos_total = 0
    pos_injected_hits = 0
    pos_vault_hits = 0
    neg_total = 0
    neg_unneeded = 0
    latencies: list[float] = []
    failures: list[dict] = []

    for case in cases:
        cid = case["id"]
        intent = case["intent"]
        is_neg = case.get("expected") == "none"

        if is_silent_prompt(intent):
            silent = True
            res = {"domain": "SILENT", "skills": [], "vaultTop": [], "latencyMs": 0.1}
        else:
            res = route_prompt(intent, cwd=str(ROOT), top_k=5, harness=harness)
            silent = (not res.get("skills") and res.get("domain") == "GENERAL")

        latencies.append(float(res.get("latencyMs", 0.0)))

        if is_neg:
            neg_total += 1
            if not silent:
                neg_unneeded += 1
                failures.append({"id": cid, "type": "false_positive", "intent": intent, "got_domain": res.get("domain")})
        else:
            pos_total += 1
            expected = {e.lower() for e in case.get("expected_any", [])}
            injected_tokens = {str(res.get("domain", "")).lower()} | {s["id"].lower() for s in res.get("skills", [])}
            vault_tokens = injected_tokens | {v["id"].lower() for v in res.get("vaultTop", [])[:3]}
            inj_ok = (not silent) and bool(expected & injected_tokens)
            vault_ok = (not silent) and bool(expected & vault_tokens)
            if inj_ok:
                pos_injected_hits += 1
            if vault_ok:
                pos_vault_hits += 1
            if not inj_ok:
                failures.append({
                    "id": cid,
                    "type": "miss",
                    "intent": intent,
                    "expected_any": sorted(expected),
                    "got_domain": res.get("domain"),
                    "got_skills": [s["id"] for s in res.get("skills", [])],
                })

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "harness": harness,
        "fixture": str(fixture_path),
        "totalCases": len(cases),
        "positiveCases": pos_total,
        "negativeCases": neg_total,
        "strictTop3Hits": pos_injected_hits,
        "strictTop3Rate": round(pos_injected_hits / pos_total, 4) if pos_total else 1.0,
        "vaultTop3Rate": round(pos_vault_hits / pos_total, 4) if pos_total else 1.0,
        "unneededCount": neg_unneeded,
        "unneededRate": round(neg_unneeded / neg_total, 4) if neg_total else 0.0,
        "avgLatencyMs": round(sum(latencies) / len(latencies), 2) if latencies else 0.0,
        "failures": failures,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate z2o_route.py precision and latency.")
    parser.add_argument("--fixture", default=str(DEFAULT_FIXTURE))
    parser.add_argument("--harness", choices=["antigravity", "claude", "codex"], default="antigravity")
    parser.add_argument("--all-harnesses", action="store_true", help="Evaluate all 3 harnesses (antigravity, claude, codex)")
    parser.add_argument("--gate", action="store_true")
    parser.add_argument("--min-top3", type=float, default=0.90)
    parser.add_argument("--max-unneeded", type=float, default=0.10)
    parser.add_argument("--max-latency-ms", type=float, default=60.0)
    args = parser.parse_args()

    harnesses = ["antigravity", "claude", "codex"] if args.all_harnesses else [args.harness]
    reports = [evaluate(Path(args.fixture), harness=h) for h in harnesses]
    payload: dict | list = reports[0] if len(reports) == 1 else {
        "harnesses": {r["harness"]: r for r in reports},
        "minStrictTop3Rate": min(r["strictTop3Rate"] for r in reports),
        "maxUnneededRate": max(r["unneededRate"] for r in reports),
        "maxAvgLatencyMs": max(r["avgLatencyMs"] for r in reports),
    }
    RECEIPT_OUT.parent.mkdir(parents=True, exist_ok=True)
    RECEIPT_OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2, ensure_ascii=False))

    if args.gate:
        for report in reports:
            ok = (
                report["strictTop3Rate"] >= args.min_top3
                and report["unneededRate"] <= args.max_unneeded
                and report["avgLatencyMs"] < args.max_latency_ms
            )
            if not ok:
                raise SystemExit(1)


if __name__ == "__main__":
    main()
