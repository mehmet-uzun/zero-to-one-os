#!/usr/bin/env python3
"""Apply an organization's approved risk criteria to a risk file and FMEA rows.

The skill never supplies acceptability criteria. The input file carries the
criteria (levels, probability x severity matrix, FMEA thresholds) and their
approval by an authorized person. Without that approval the tool raises
HUMAN_DECISION_REQUIRED and evaluates no acceptability.

With approved criteria it reports, per risk, the initial and residual level from
the organization's own matrix, and structural red flags from the risk-management
chain: missing probability basis, controls without implementation or effectiveness
verification, no review of risks introduced by a control, information-only risk
reduction without an option analysis, residual risk needing benefit-risk analysis,
economic arguments in an EU "as far as possible" rationale, criteria approved after
the analysis started, and no overall residual-risk evaluation. FMEA rows are ranked
severity first, then RPN, so a high-severity mode is never hidden by a low RPN.

Exit codes: 0 no finding; 1 findings; 2 invalid or unsafe input.

Example:
    python3 scripts/risk_criteria_check.py assets/templates/risk-file-template.json
"""

from __future__ import annotations

import re
from typing import Any

from _common import (
    Review,
    build_report,
    emit_report,
    guarded_main,
    is_placeholder,
    load_json,
    require_root_object,
    standard_parser,
    valid_iso_date,
)

CONTROL_TYPES = ("inherent-safety-by-design", "protective-measure", "information-for-safety")
ECONOMIC = re.compile(r"\b(cost|costs|costly|budget|expensive|price|cheaper|economic|affordab\w*)\b", re.IGNORECASE)


def _int(value: Any, low: int, high: int) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return None
    return value


def _criteria(review: Review, data: dict[str, Any]) -> dict[str, Any] | None:
    crit = review.object(data.get("criteria"), "criteria")
    if crit is None:
        return None
    review.text(crit, "owner", "criteria", max_chars=200)
    approval = crit.get("approval")
    approved = isinstance(approval, dict) and approval.get("status") == "approved"
    review.approval(crit, "criteria", require_approved=False)
    if not approved:
        review.add(
            "HUMAN_DECISION_REQUIRED",
            "criteria.approval.status",
            "risk acceptability criteria are not approved by an authorized person; acceptability is not evaluated",
            "blocker",
        )
    levels = crit.get("levels")
    probs = crit.get("probability_levels")
    sevs = crit.get("severity_levels")
    matrix = crit.get("matrix")
    ok = True
    if not isinstance(levels, dict) or not levels:
        review.add("CRITERIA_INCOMPLETE", "criteria.levels", "must declare the organization's risk levels")
        ok = False
    if not (isinstance(probs, list) and probs and all(isinstance(p, str) for p in probs)):
        review.add("CRITERIA_INCOMPLETE", "criteria.probability_levels", "must list probability levels")
        ok = False
    if not (isinstance(sevs, list) and sevs and all(isinstance(s, str) for s in sevs)):
        review.add("CRITERIA_INCOMPLETE", "criteria.severity_levels", "must list severity levels")
        ok = False
    if not isinstance(matrix, dict):
        review.add("CRITERIA_INCOMPLETE", "criteria.matrix", "must map every probability x severity cell to a level")
        ok = False
    if ok:
        for p in probs:
            row = matrix.get(p)
            for s in sevs:
                cell = row.get(s) if isinstance(row, dict) else None
                if cell not in levels:
                    review.add(
                        "CRITERIA_INCOMPLETE",
                        f"criteria.matrix.{p}.{s}",
                        "cell must name a declared level",
                    )
                    ok = False
    started = data.get("metadata", {}).get("analysis_started") if isinstance(data.get("metadata"), dict) else None
    if approved and valid_iso_date(started) and valid_iso_date(approval.get("date")) and approval["date"] > started:
        review.add(
            "CRITERIA_AFTER_ANALYSIS",
            "criteria.approval.date",
            "criteria were approved after the analysis started; confirm they were not fitted to the results",
            "review",
        )
    if not (approved and ok):
        return None
    return crit


def _level(crit: dict[str, Any], prob: Any, sev: Any) -> str | None:
    if not isinstance(prob, str) or not isinstance(sev, str):
        return None
    row = crit["matrix"].get(prob)
    cell = row.get(sev) if isinstance(row, dict) else None
    return cell if isinstance(cell, str) else None


def _requires_reduction(crit: dict[str, Any], level: str | None) -> bool:
    info = crit["levels"].get(level) if level else None
    return bool(isinstance(info, dict) and info.get("requires_reduction"))


def _risks(review: Review, data: dict[str, Any], crit: dict[str, Any] | None) -> list[dict[str, Any]]:
    meta = data.get("metadata") if isinstance(data.get("metadata"), dict) else {}
    jurisdictions = {j.lower() for j in meta.get("jurisdictions", []) if isinstance(j, str)}
    rows = review.list(data.get("risks"), "risks", min_items=1) or []
    results: list[dict[str, Any]] = []
    for index, value in enumerate(rows):
        path = f"risks[{index}]"
        risk = review.object(value, path)
        if risk is None:
            continue
        rid = review.text(risk, "id", path, max_chars=120)
        for key in ("hazard", "hazardous_situation", "harm", "owner"):
            review.text(risk, key, path, max_chars=2_000)
        if is_placeholder(risk.get("probability_basis")):
            review.add("PROBABILITY_BASIS_MISSING", f"{path}.probability_basis", "state the data or rationale behind the probability")
        controls = review.list(risk.get("controls"), f"{path}.controls", min_items=0) or []
        types: list[str] = []
        for c_index, c_value in enumerate(controls):
            c_path = f"{path}.controls[{c_index}]"
            control = review.object(c_value, c_path)
            if control is None:
                continue
            review.text(control, "id", c_path, max_chars=120)
            ctype = review.choice(control, "type", set(CONTROL_TYPES), c_path)
            if ctype:
                types.append(ctype)
            if not control.get("implementation_verification"):
                review.add("IMPLEMENTATION_NOT_VERIFIED", f"{c_path}.implementation_verification", "no evidence that the control was implemented")
            if not control.get("effectiveness_verification"):
                review.add("EFFECTIVENESS_NOT_VERIFIED", f"{c_path}.effectiveness_verification", "no evidence that the control reduces the risk as intended")
            if is_placeholder(control.get("side_effects_review")):
                review.add("SIDE_EFFECTS_NOT_REVIEWED", f"{c_path}.side_effects_review", "review of new or increased risks introduced by the control is missing")
        if types and all(t == "information-for-safety" for t in types) and is_placeholder(risk.get("option_analysis_rationale")):
            review.add(
                "INFORMATION_ONLY_CONTROL",
                f"{path}.option_analysis_rationale",
                "risk reduced by information for safety only; record why design or protective measures were not feasible",
                "review",
            )
        afap = risk.get("afap_rationale")
        if "eu" in jurisdictions and not is_placeholder(afap) and ECONOMIC.search(afap):
            review.add(
                "AFAP_ECONOMIC_ARGUMENT",
                f"{path}.afap_rationale",
                "EU 'as far as possible' rationale cites economic factors; acceptability must not rest on cost",
                "review",
            )
        result: dict[str, Any] = {"id": rid, "initial_level": None, "residual_level": None}
        if crit is not None:
            initial = _level(crit, risk.get("probability"), risk.get("severity"))
            if initial is None:
                review.add("LEVEL_UNKNOWN", path, "probability/severity are not levels in the approved criteria")
            result["initial_level"] = initial
            if initial and _requires_reduction(crit, initial) and not controls:
                review.add("CONTROL_MISSING", f"{path}.controls", f"level '{initial}' requires risk reduction but no control is recorded")
            residual = initial
            if controls:
                residual = _level(crit, risk.get("residual_probability"), risk.get("residual_severity"))
                if residual is None:
                    review.add("RESIDUAL_UNKNOWN", path, "residual probability/severity are missing or not approved levels")
            result["residual_level"] = residual
            if residual and _requires_reduction(crit, residual):
                if is_placeholder(afap):
                    review.add("AFAP_RATIONALE_MISSING", f"{path}.afap_rationale", "record why further reduction is not possible")
                if is_placeholder(risk.get("benefit_risk_ref")):
                    review.add(
                        "BENEFIT_RISK_MISSING",
                        f"{path}.benefit_risk_ref",
                        f"residual level '{residual}' needs a benefit-risk analysis approved by an authorized person",
                        "blocker",
                    )
        results.append(result)
    review.unique_ids(rows, "risks")
    return results


def _fmea(review: Review, data: dict[str, Any], crit: dict[str, Any] | None) -> list[dict[str, Any]]:
    rows = review.list(data.get("fmea_rows"), "fmea_rows", min_items=0) or []
    thresholds = crit.get("fmea") if isinstance(crit, dict) else None
    sev_t = _int(thresholds.get("severity_review_threshold"), 1, 10) if isinstance(thresholds, dict) else None
    rpn_t = _int(thresholds.get("rpn_action_threshold"), 1, 1000) if isinstance(thresholds, dict) else None
    if rows and crit is not None and (sev_t is None or rpn_t is None):
        review.add("CRITERIA_INCOMPLETE", "criteria.fmea", "approved severity and RPN thresholds are needed to prioritize FMEA rows")
    ranked: list[dict[str, Any]] = []
    for index, value in enumerate(rows):
        path = f"fmea_rows[{index}]"
        row = review.object(value, path)
        if row is None:
            continue
        for key in ("id", "item", "failure_mode", "effect", "cause"):
            review.text(row, key, path, max_chars=1_000)
        s, o, d = (_int(row.get(k), 1, 10) for k in ("severity", "occurrence", "detection"))
        if None in (s, o, d):
            review.add("RATING_INVALID", path, "severity, occurrence and detection must be integers 1-10")
            continue
        rpn = s * o * d
        needs_action = False
        if sev_t is not None and s >= sev_t:
            needs_action = True
            review.add("SEVERITY_REVIEW", path, f"severity {s} meets the review threshold regardless of RPN {rpn}", "review")
        if rpn_t is not None and rpn >= rpn_t:
            needs_action = True
        if needs_action and not row.get("actions"):
            review.add("ACTION_MISSING", f"{path}.actions", "row meets an approved action threshold but has no action")
        ranked.append({"id": row.get("id"), "severity": s, "occurrence": o, "detection": d, "rpn": rpn, "meets_threshold": needs_action})
    review.unique_ids(rows, "fmea_rows")
    ranked.sort(key=lambda r: (-r["severity"], -r["rpn"], str(r["id"])))
    return ranked


def analyze(data: dict[str, Any]) -> tuple[dict[str, Any], int]:
    review = Review()
    meta = review.object(data.get("metadata"), "metadata")
    if meta is not None:
        review.text(meta, "file_id", "metadata", max_chars=120)
        review.text(meta, "owner", "metadata", max_chars=200)
        overall = meta.get("overall_residual_risk")
        if not isinstance(overall, dict) or is_placeholder(overall.get("evaluation")):
            review.add(
                "OVERALL_RESIDUAL_NOT_EVALUATED",
                "metadata.overall_residual_risk",
                "overall residual risk must be evaluated as a whole, not only item by item",
            )
    crit = _criteria(review, data)
    risks = _risks(review, data, crit)
    fmea = _fmea(review, data, crit)
    report = build_report(
        "risk_criteria_check",
        review.findings,
        metrics={"risks": len(risks), "fmea_rows": len(fmea), "criteria_applied": crit is not None},
    )
    report["risk_results"] = risks
    report["fmea_ranked"] = fmea
    report["method"] = (
        "Applies the organization's approved criteria only. The tool cannot judge "
        "hazard completeness, probability estimates, control adequacy or whether "
        "benefits outweigh residual risk."
    )
    return report, 1 if review.findings else 0


def main() -> int:
    parser = standard_parser(
        "Apply approved risk criteria to a risk file and FMEA rows.",
        "Path to the local risk-file JSON file",
    )
    args = parser.parse_args()
    data = require_root_object(load_json(args.input))
    report, code = analyze(data)
    emit_report(report, args.output, force=args.force, compact=args.compact)
    return code


if __name__ == "__main__":
    guarded_main(main)
