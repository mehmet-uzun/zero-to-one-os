#!/usr/bin/env python3
"""Map shared control themes across the frameworks a program has enabled.

Input: a program JSON with ``enabled_frameworks`` (ids from _frameworks.py). Output:
one merged control per theme with the per-framework citation and a confidence of
HIGH, MEDIUM or LOW, plus per-framework coverage counts. The tool never produces a
compliance percentage; counts describe the catalog, not the organization.

Exit codes: 0 no input gap; 1 unknown or unsupported framework ids or missing
fields; 2 invalid or unsafe input.

Example:
    python3 scripts/cross_framework_mapper.py assets/templates/program-template.json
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
from _frameworks import FRAMEWORKS, MAPPABLE, MERGED_CONTROLS

CONFIDENCE = {"H": "HIGH", "M": "MEDIUM", "L": "LOW"}


def enabled_frameworks(review: Review, program: dict[str, Any]) -> list[str]:
    raw = review.list(program.get("enabled_frameworks"), "enabled_frameworks", min_items=1) or []
    enabled: list[str] = []
    for index, value in enumerate(raw):
        path = f"enabled_frameworks[{index}]"
        if not isinstance(value, str) or value not in FRAMEWORKS:
            review.add("VALUE_UNKNOWN", path, f"must be one of: {', '.join(sorted(FRAMEWORKS))}")
            continue
        if value not in MAPPABLE:
            review.add(
                "NOT_IN_OVERLAP_CATALOG",
                path,
                f"{value} is not in the overlap catalog; map laboratory standards by hand",
            )
            continue
        enabled.append(value)
    if len(enabled) != len(set(enabled)):
        review.add("VALUE_DUPLICATE", "enabled_frameworks", "must not contain duplicates")
    return sorted(set(enabled))


def merge(enabled: list[str]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for control in MERGED_CONTROLS:
        mappings = control["mappings"]
        assert isinstance(mappings, dict)
        active = {
            fid: {"citation": mappings[fid][0], "confidence": CONFIDENCE[mappings[fid][1]]}
            for fid in enabled
            if fid in mappings
        }
        if not active:
            continue
        reuse = sorted(fid for fid, m in active.items() if m["confidence"] in {"HIGH", "MEDIUM"})
        out.append(
            {
                "id": control["id"],
                "theme": control["theme"],
                "evidence": control["evidence"],
                "frameworks": active,
                "frameworks_count": len(active),
                "reuse_frameworks": reuse,
                "new_artefact_needed_for": sorted(fid for fid, m in active.items() if m["confidence"] == "LOW"),
            }
        )
    out.sort(key=lambda c: (-len(c["reuse_frameworks"]), c["id"]))
    return out


def analyze(program: dict[str, Any]) -> tuple[dict[str, Any], int]:
    review = Review()
    review.text(program, "program", "program", max_chars=300)
    enabled = enabled_frameworks(review, program)
    merged = merge(enabled)

    coverage = {fid: {"themes": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0} for fid in enabled}
    for control in merged:
        for fid, mapping in control["frameworks"].items():
            coverage[fid]["themes"] += 1
            coverage[fid][mapping["confidence"]] += 1

    report = build_report(
        "cross_framework_mapper",
        review.findings,
        metrics={
            "enabled_frameworks": len(enabled),
            "themes_in_scope": len(merged),
            "themes_shared_by_3plus": sum(1 for c in merged if len(c["reuse_frameworks"]) >= 3),
        },
    )
    report["enabled_frameworks"] = enabled
    report["per_framework_coverage"] = coverage
    report["merged_controls"] = merged
    report["frameworks_with_own_skill"] = sorted(
        fid for fid in enabled if FRAMEWORKS[fid]["owner_skill"] != "compliance-program"
    )
    report["method"] = (
        "Curated theme catalog. HIGH: same artefact usually serves both. MEDIUM: "
        "artefact plus a framework-specific overlay. LOW: concept overlap only. "
        "Reuse is a planning assumption that the auditor of each framework confirms."
    )
    return report, 1 if review.findings else 0


def main() -> int:
    parser = standard_parser(
        "Map shared control themes across enabled compliance frameworks.",
        "Path to the local program JSON file",
    )
    args = parser.parse_args()
    program = require_root_object(load_json(args.input))
    report, code = analyze(program)
    emit_report(report, args.output, force=args.force, compact=args.compact)
    return code


if __name__ == "__main__":
    guarded_main(main)
