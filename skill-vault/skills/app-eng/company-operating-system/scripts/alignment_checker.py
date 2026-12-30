#!/usr/bin/env python3
"""Alignment checker: find orphan goals, coverage gaps and conflicts in an OKR cascade.

Input (JSON, see assets/okrs-example.json or run with --sample):
  company.okrs[]            id, objective, key_results[]
  teams[].okrs[]            id, objective, parent_company_okr_id (null = orphan), potential_conflicts[] (ids)
  known_conflicts[]         team_a, okr_a, team_b, okr_b, description

Output: alignment score (0-100), orphan goals, company goals without team support,
over-indexed company goals, conflicts. Exit code 0 on success, 2 on invalid input.

Usage:
  python3 alignment_checker.py --file okrs.json [--json]
  python3 alignment_checker.py --sample          # print the example input
Standard library only; local file only; no network; symlink inputs rejected; 2 MB input cap.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

MAX_BYTES = 2 * 1024 * 1024

SAMPLE = {
    "quarter": "Q1",
    "company": {
        "name": "Acme",
        "okrs": [
            {"id": "C1", "objective": "Win the mid-size segment in one region",
             "key_results": ["50 paying customers", "Net revenue retention above 110%"]},
            {"id": "C2", "objective": "Ship the public API",
             "key_results": ["API v1 live with 3 partner integrations"]},
            {"id": "C3", "objective": "Build a capital-efficient growth engine",
             "key_results": ["Payback period under 12 months"]},
        ],
    },
    "teams": [
        {"name": "Sales", "okrs": [
            {"id": "S1", "objective": "Hit new-business targets", "parent_company_okr_id": "C1",
             "potential_conflicts": ["CS2"]},
            {"id": "S2", "objective": "Open a second country", "parent_company_okr_id": None}]},
        {"name": "Engineering", "okrs": [
            {"id": "E1", "objective": "Deliver API v1", "parent_company_okr_id": "C2"},
            {"id": "E2", "objective": "Cut infrastructure cost by 30%", "parent_company_okr_id": "C3"}]},
        {"name": "Customer Success", "okrs": [
            {"id": "CS1", "objective": "Drive retention and expansion", "parent_company_okr_id": "C1"},
            {"id": "CS2", "objective": "Reduce ticket volume by 40%", "parent_company_okr_id": "C3"}]},
    ],
    "known_conflicts": [
        {"team_a": "Sales", "okr_a": "S1", "team_b": "Customer Success", "okr_b": "CS2",
         "description": "Volume closing may add poor-fit customers and raise ticket load."}
    ],
}


def load(path_text: str) -> dict:
    path = Path(path_text)
    if path.is_symlink():
        raise ValueError(f"symlink inputs are not allowed: {path}")
    if not path.is_file():
        raise ValueError(f"input file not found: {path}")
    if path.stat().st_size > MAX_BYTES:
        raise ValueError(f"input exceeds {MAX_BYTES} bytes")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON: {exc}") from exc
    if not isinstance(data.get("company", {}).get("okrs"), list) or not isinstance(data.get("teams"), list):
        raise ValueError("expected company.okrs[] and teams[]")
    ids = [o["id"] for o in data["company"]["okrs"]] + [o["id"] for t in data["teams"] for o in t.get("okrs", [])]
    if len(ids) != len(set(ids)):
        raise ValueError("goal ids must be unique across company and teams")
    return data


def analyze(data: dict) -> dict:
    company_ids = {o["id"] for o in data["company"]["okrs"]}
    coverage = defaultdict(list)
    orphans = []
    for team in data["teams"]:
        for okr in team.get("okrs", []):
            parent = okr.get("parent_company_okr_id")
            if parent is None:
                orphans.append({"team": team["name"], "id": okr["id"], "objective": okr["objective"], "issue": "no parent company goal"})
            elif parent not in company_ids:
                orphans.append({"team": team["name"], "id": okr["id"], "objective": okr["objective"], "issue": f"unknown parent {parent}"})
            else:
                coverage[parent].append(team["name"])
    gaps, over_indexed = [], []
    for okr in data["company"]["okrs"]:
        teams = sorted(set(coverage.get(okr["id"], [])))
        row = {"id": okr["id"], "objective": okr["objective"], "teams": teams}
        if not teams:
            gaps.append(row)
        elif len(teams) >= 4:
            over_indexed.append(row)
    index = {o["id"]: (t["name"], o["objective"]) for t in data["teams"] for o in t.get("okrs", [])}
    conflicts = [dict(c, type="declared") for c in data.get("known_conflicts", [])]
    seen = {frozenset((c["okr_a"], c["okr_b"])) for c in conflicts}
    for team in data["teams"]:
        for okr in team.get("okrs", []):
            for other in okr.get("potential_conflicts", []):
                key = frozenset((okr["id"], other))
                if other in index and key not in seen:
                    seen.add(key)
                    conflicts.append({"type": "potential", "team_a": team["name"], "okr_a": okr["id"],
                                      "team_b": index[other][0], "okr_b": other,
                                      "description": f"'{okr['objective']}' may conflict with '{index[other][1]}'"})
    team_total = sum(len(t.get("okrs", [])) for t in data["teams"])
    score = 100.0
    score -= len(orphans) / max(team_total, 1) * 30
    score -= len(gaps) / max(len(company_ids), 1) * 30
    score -= min(len(conflicts) * 10, 30)
    score = max(0, round(score))
    label = ("excellent" if score >= 85 else "moderate misalignment" if score >= 70
             else "significant misalignment" if score >= 50 else "critical misalignment")
    return {"score": score, "label": label, "orphans": orphans, "coverage_gaps": gaps,
            "over_indexed": over_indexed, "conflicts": conflicts,
            "counts": {"company_goals": len(company_ids), "team_goals": team_total}}


def render(result: dict) -> str:
    out = [f"ALIGNMENT SCORE: {result['score']}/100 ({result['label']})",
           f"Company goals: {result['counts']['company_goals']}, team goals: {result['counts']['team_goals']}", ""]
    out.append(f"ORPHAN GOALS ({len(result['orphans'])})")
    out += [f"  [{o['id']}] {o['team']}: {o['objective']} ({o['issue']})" for o in result["orphans"]] or ["  none"]
    out.append("  action: connect each orphan to a company goal, or cut it")
    out.append(f"\nCOVERAGE GAPS ({len(result['coverage_gaps'])} company goals with no team support)")
    out += [f"  [{g['id']}] {g['objective']}" for g in result["coverage_gaps"]] or ["  none"]
    out.append("  action: assign one owning team per unowned company goal")
    if result["over_indexed"]:
        out.append(f"\nOVER-INDEXED ({len(result['over_indexed'])} company goals with 4 or more teams)")
        out += [f"  [{g['id']}] {g['objective']}: {', '.join(g['teams'])}" for g in result["over_indexed"]]
    out.append(f"\nCONFLICTS ({len(result['conflicts'])})")
    out += [f"  {c['type']}: {c['team_a']} [{c['okr_a']}] vs {c['team_b']} [{c['okr_b']}]: {c['description']}"
            for c in result["conflicts"]] or ["  none"]
    out.append("  action: add a shared guardrail metric for each conflict pair")
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description="Find orphan goals, coverage gaps and conflicts in an OKR cascade.")
    parser.add_argument("--file", help="OKR JSON file")
    parser.add_argument("--sample", action="store_true", help="print example input and exit")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args()
    if args.sample:
        print(json.dumps(SAMPLE, indent=2))
        return 0
    if not args.file:
        parser.error("--file is required (or use --sample)")
    try:
        result = analyze(load(args.file))
    except (ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2) if args.json else render(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
