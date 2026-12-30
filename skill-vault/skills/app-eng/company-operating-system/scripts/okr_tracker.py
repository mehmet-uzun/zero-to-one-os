#!/usr/bin/env python3
"""OKR tracker: score key results (0.0-1.0), compare with time elapsed, roll up the cascade.

Input (JSON, see assets/okr-progress-example.json or --sample):
  {"period_start": "2026-01-01", "period_end": "2026-03-31", "as_of": "2026-02-15",
   "objectives": [{"id": "C1", "level": "company", "owner": "CEO", "parent": null,
                   "key_results": [{"name": "...", "type": "numeric", "baseline": 0, "target": 50,
                                    "current": 20, "lower_is_better": false, "weight": 1}]}]}
KR types: numeric (baseline, target, current), boolean (done), milestone (milestones_hit, milestones_total).

Status per key result: complete, on_track, at_risk, off_track, not_started.
  on_track  = score >= 0.70 of the time-proportional expectation, at_risk = 0.40-0.70, off_track = below 0.40.
Objective status is its worst key result. Flags: every objective scoring at or above 0.95 (probably too easy),
objectives scoring below 0.30 (disconnected from capacity), objectives with no owner or no key results,
parents that do not exist.

Usage:
  python3 okr_tracker.py --input okrs.json [--json]
  python3 okr_tracker.py --sample
Standard library only; local file only; no network; symlink inputs rejected; 2 MB input cap.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

MAX_BYTES = 2 * 1024 * 1024
ORDER = {"off_track": 0, "at_risk": 1, "not_started": 2, "on_track": 3, "complete": 4}
SAMPLE = {
    "period_start": "2026-01-01", "period_end": "2026-03-31", "as_of": "2026-02-15",
    "objectives": [
        {"id": "C1", "level": "company", "owner": "CEO", "parent": None, "key_results": [
            {"name": "Paying customers", "type": "numeric", "baseline": 0, "target": 50, "current": 20},
            {"name": "Net revenue retention", "type": "numeric", "baseline": 95, "target": 110, "current": 104}]},
        {"id": "S1", "level": "team", "owner": "Sales lead", "parent": "C1", "key_results": [
            {"name": "New logos", "type": "numeric", "baseline": 0, "target": 15, "current": 3},
            {"name": "Pricing page shipped", "type": "boolean", "done": False}]},
        {"id": "E1", "level": "team", "owner": "Engineering lead", "parent": "C2", "key_results": [
            {"name": "API milestones", "type": "milestone", "milestones_hit": 2, "milestones_total": 4}]}],
}


def read(path_text: str) -> dict:
    path = Path(path_text)
    if path.is_symlink():
        raise ValueError(f"symlink inputs are not allowed: {path}")
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError(f"input missing or larger than {MAX_BYTES} bytes: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON: {exc}") from exc


def kr_score(kr: dict) -> float:
    kind = kr.get("type", "numeric")
    if kind == "boolean":
        return 1.0 if kr.get("done") else 0.0
    if kind == "milestone":
        total = kr.get("milestones_total", 0)
        return min(1.0, kr.get("milestones_hit", 0) / total) if total else 0.0
    base, target, cur = kr.get("baseline", 0), kr["target"], kr.get("current", kr.get("baseline", 0))
    if target == base:
        return 0.0
    return max(0.0, min(1.0, (cur - base) / (target - base)))  # works for lower-is-better too (target < baseline)


def kr_status(score: float, elapsed: float, kr: dict) -> str:
    if kr.get("done") or score >= 1.0:
        return "complete"
    if score == 0 and elapsed < 0.1:
        return "not_started"
    expected = max(elapsed, 0.05)
    ratio = score / expected
    return "on_track" if ratio >= 0.70 else "at_risk" if ratio >= 0.40 else "off_track"


def evaluate(data: dict) -> dict:
    start, end = date.fromisoformat(data["period_start"]), date.fromisoformat(data["period_end"])
    as_of = date.fromisoformat(data.get("as_of", date.today().isoformat()))
    if end <= start:
        raise ValueError("period_end must be after period_start")
    elapsed = max(0.0, min(1.0, (as_of - start).days / (end - start).days))
    ids = {o["id"] for o in data["objectives"]}
    rows, flags = [], []
    for obj in data["objectives"]:
        krs = obj.get("key_results", [])
        scored = []
        for kr in krs:
            s = kr_score(kr)
            scored.append({"name": kr.get("name", ""), "score": round(s, 2), "status": kr_status(s, elapsed, kr)})
        weights = [kr.get("weight", 1) for kr in krs]
        score = round(sum(k["score"] * w for k, w in zip(scored, weights)) / sum(weights), 2) if krs else 0.0
        status = min((k["status"] for k in scored), key=lambda x: ORDER[x]) if scored else "not_started"
        rows.append({"id": obj["id"], "level": obj.get("level", ""), "owner": obj.get("owner"), "parent": obj.get("parent"),
                     "score": score, "status": status, "key_results": scored})
        if not obj.get("owner"):
            flags.append(f"{obj['id']}: no owner")
        if not krs:
            flags.append(f"{obj['id']}: no key results")
        if obj.get("parent") and obj["parent"] not in ids:
            flags.append(f"{obj['id']}: parent {obj['parent']} does not exist")
        if krs and score >= 0.95:
            flags.append(f"{obj['id']}: score {score} (probably too easy)")
        if krs and score < 0.30 and elapsed > 0.8:
            flags.append(f"{obj['id']}: score {score} late in the period (strategy and capacity disconnected?)")
    children = {}
    for r in rows:
        if r["parent"]:
            children.setdefault(r["parent"], []).append(r)
    for r in rows:
        kids = children.get(r["id"], [])
        r["supporting_score"] = round(sum(k["score"] for k in kids) / len(kids), 2) if kids else None
    return {"elapsed": round(elapsed, 2), "objectives": rows, "flags": flags}


def render(res: dict) -> str:
    out = [f"Time elapsed: {int(res['elapsed'] * 100)}%", ""]
    for o in res["objectives"]:
        sup = f", supporting goals avg {o['supporting_score']}" if o["supporting_score"] is not None else ""
        out.append(f"[{o['id']}] {o['level']} owner={o['owner']} score={o['score']} {o['status']}{sup}")
        out += [f"    - {k['name']}: {k['score']} {k['status']}" for k in o["key_results"]]
    out.append("\nFLAGS")
    out += [f"  {f}" for f in res["flags"]] or ["  none"]
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description="Score OKR progress against time elapsed and roll up the cascade.")
    parser.add_argument("--input")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--sample", action="store_true")
    args = parser.parse_args()
    if args.sample:
        print(json.dumps(SAMPLE, indent=2))
        return 0
    if not args.input:
        parser.error("--input is required (or use --sample)")
    try:
        res = evaluate(read(args.input))
    except (ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(res, indent=2) if args.json else render(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
