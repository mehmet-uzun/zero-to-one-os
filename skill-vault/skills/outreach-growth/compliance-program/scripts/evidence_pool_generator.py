#!/usr/bin/env python3
"""Build one evidence pool for the enabled frameworks and rank artefacts by reuse.

Each artefact is cited by every (framework, theme) pair it serves. Reuse leverage
counts only HIGH and MEDIUM mappings; LOW mappings are listed separately because
they need a new artefact. The pool says what to collect once and cite many times;
it does not say any artefact is sufficient.

Exit codes: 0 no input gap; 1 unknown framework ids or missing fields; 2 invalid
or unsafe input.

Example:
    python3 scripts/evidence_pool_generator.py assets/templates/program-template.json
"""

from __future__ import annotations

from typing import Any

from _common import (
    Review,
    build_report,
    emit_report,
    guarded_main,
    load_json,
    require_root_object,
    standard_parser,
)
from _frameworks import EVIDENCE_CATALOG, FRAMEWORK_SPECIFIC_ARTEFACTS, MERGED_CONTROLS
from cross_framework_mapper import enabled_frameworks

HIGH_LEVERAGE = 5


def pool(enabled: list[str]) -> list[dict[str, Any]]:
    themes = {str(c["id"]): c for c in MERGED_CONTROLS}
    artefacts: list[dict[str, Any]] = []
    for item in EVIDENCE_CATALOG:
        reuse: list[dict[str, str]] = []
        concept_only: list[dict[str, str]] = []
        for theme_id in item["themes"]:  # type: ignore[union-attr]
            mappings = themes[theme_id]["mappings"]
            assert isinstance(mappings, dict)
            for fid in enabled:
                if fid not in mappings:
                    continue
                citation, confidence = mappings[fid]
                row = {"framework": fid, "theme": theme_id, "citation": citation}
                (concept_only if confidence == "L" else reuse).append(row)
        if not reuse and not concept_only:
            continue
        artefacts.append(
            {
                "id": item["id"],
                "title": item["title"],
                "owner_role": item["owner_role"],
                "acquisition_cost": item["acquisition_cost"],
                "refresh_cadence": item["refresh_cadence"],
                "reuse_leverage": len(reuse),
                "frameworks_served": sorted({r["framework"] for r in reuse}),
                "serves": sorted(reuse, key=lambda r: (r["framework"], r["theme"])),
                "concept_overlap_only": sorted(concept_only, key=lambda r: (r["framework"], r["theme"])),
            }
        )
    artefacts.sort(key=lambda a: (-a["reuse_leverage"], a["id"]))
    return artefacts


def analyze(program: dict[str, Any]) -> tuple[dict[str, Any], int]:
    review = Review()
    review.text(program, "program", "program", max_chars=300)
    enabled = enabled_frameworks(review, program)
    artefacts = pool(enabled)
    by_cost: dict[str, int] = {"low": 0, "medium": 0, "high": 0}
    for a in artefacts:
        by_cost[a["acquisition_cost"]] += 1

    report = build_report(
        "evidence_pool_generator",
        review.findings,
        metrics={
            "artefacts": len(artefacts),
            "by_acquisition_cost": by_cost,
            "high_leverage_artefacts": sum(1 for a in artefacts if a["reuse_leverage"] >= HIGH_LEVERAGE),
        },
    )
    report["enabled_frameworks"] = enabled
    report["artefacts"] = artefacts
    report["framework_specific_artefacts"] = {
        fid: FRAMEWORK_SPECIFIC_ARTEFACTS.get(fid, []) for fid in enabled
    }
    report["build_order_hint"] = (
        "Build high-leverage, low-cost artefacts first, start high-cost shared artefacts "
        "(risk register, data inventory, logging) in parallel, and leave "
        "framework-specific artefacts until the shared base exists."
    )
    report["method"] = (
        f"Leverage counts HIGH and MEDIUM (framework, theme) mappings; >= {HIGH_LEVERAGE} "
        "is flagged high leverage. Retention is not suggested here: each record series "
        "needs its own approved retention basis in the document register."
    )
    return report, 1 if review.findings else 0


def main() -> int:
    parser = standard_parser(
        "Build a reuse-ranked evidence pool for the enabled compliance frameworks.",
        "Path to the local program JSON file",
    )
    args = parser.parse_args()
    program = require_root_object(load_json(args.input))
    report, code = analyze(program)
    emit_report(report, args.output, force=args.force, compact=args.compact)
    return code


if __name__ == "__main__":
    guarded_main(main)
