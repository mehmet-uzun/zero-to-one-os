#!/usr/bin/env python3
"""Check CAPA record structure, evidence, effectiveness gates and investigation red flags.

Closure fails closed: a CAPA cannot be closed with unimplemented actions, without an
approved "effective" result, or with an effectiveness review dated before the last
action was implemented. Red flags that need human judgment are reported with
severity "review": a root cause that names human error, actions that are only
retraining or reminders, a root cause that restates the problem, effectiveness
criteria with nothing measurable, and a new CAPA opened for the recurrence of a
closed one (reopen the original instead).

The check reads structure only. It never decides that a root cause is right, that
an action is adequate, or that a CAPA may be closed.
"""

from __future__ import annotations

import re
from typing import Any

from _common import (
    Review,
    finish,
    guarded_main,
    is_placeholder,
    load_json,
    require_root_object,
    standard_parser,
    valid_iso_date,
)

CAPA_STATUSES = {
    "open",
    "investigating",
    "actions-in-progress",
    "effectiveness-pending",
    "closed",
    "cancelled",
}
EFFECTIVENESS_RESULTS = {"pending", "effective", "ineffective"}
RISK_DECISIONS = {"escalate", "control-and-monitor", "no-escalation"}
SEVERITIES = {"critical", "major", "minor"}
SOURCE_TYPES = {
    "complaint",
    "internal-audit",
    "external-audit",
    "nonconformance",
    "supplier",
    "trend",
    "management-review",
    "regulatory",
    "incident",
    "risk-signal",
    "other",
}
HUMAN_ERROR = re.compile(
    r"\b(human|operator|user|staff|employee)\s+(error|mistake|oversight)\b|\bcareless\w*|\bnegligen\w*|\bdid not follow\b",
    re.IGNORECASE,
)
TRAINING_ONLY = re.compile(r"\b(re-?train\w*|training|remind\w*|awareness|re-?brief\w*|toolbox talk)\b", re.IGNORECASE)
MEASURABLE = re.compile(r"\d|%|\b(zero|none|no recurrence|rate|count|within|per|ppm|cpk|percent)\b", re.IGNORECASE)
WORD = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> set[str]:
    return {w for w in WORD.findall(text.lower()) if len(w) > 2}


def _similar(a: Any, b: Any) -> bool:
    if not isinstance(a, str) or not isinstance(b, str):
        return False
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return False
    return len(ta & tb) / len(ta | tb) >= 0.7


def _red_flags(review: Review, capa: dict[str, Any], path: str, actions: list[Any]) -> None:
    investigation = capa.get("investigation") if isinstance(capa.get("investigation"), dict) else {}
    cause = investigation.get("root_cause_or_justified_conclusion")
    if isinstance(cause, str) and not is_placeholder(cause):
        if HUMAN_ERROR.search(cause):
            review.add(
                "RCA_HUMAN_ERROR",
                f"{path}.investigation.root_cause_or_justified_conclusion",
                "human error is a symptom; state why the process or system allowed it",
                "review",
            )
        if _similar(cause, capa.get("problem_statement")):
            review.add(
                "RCA_RESTATES_PROBLEM",
                f"{path}.investigation.root_cause_or_justified_conclusion",
                "root cause reads like the problem statement reworded",
                "review",
            )
    descriptions = [
        a.get("description")
        for a in actions
        if isinstance(a, dict) and isinstance(a.get("description"), str) and not is_placeholder(a.get("description"))
    ]
    if descriptions and all(TRAINING_ONLY.search(d) for d in descriptions):
        review.add(
            "ACTION_TRAINING_ONLY",
            f"{path}.actions",
            "every action is training or a reminder; add a process, design or control change that removes the cause",
            "review",
        )
    effectiveness = capa.get("effectiveness") if isinstance(capa.get("effectiveness"), dict) else {}
    criteria = effectiveness.get("objective_acceptance_criteria")
    if isinstance(criteria, str) and not is_placeholder(criteria) and not MEASURABLE.search(criteria):
        review.add(
            "EFFECTIVENESS_NOT_MEASURABLE",
            f"{path}.effectiveness.objective_acceptance_criteria",
            "criteria contain nothing measurable (rate, count, threshold, window)",
            "review",
        )


def _text_array(
    review: Review,
    value: Any,
    path: str,
    *,
    min_items: int = 1,
) -> list[str]:
    raw = review.list(value, path, min_items=min_items)
    if raw is None:
        return []
    result: list[str] = []
    for index, item in enumerate(raw):
        if not isinstance(item, str) or not item.strip():
            review.add(
                "TEXT_REQUIRED",
                f"{path}[{index}]",
                "requires non-placeholder text",
            )
        else:
            result.append(item.strip())
    return result


def validate(data: dict[str, Any]) -> tuple[Review, dict[str, int]]:
    review = Review()
    metadata = review.object(data.get("metadata"), "metadata")
    if metadata is not None:
        review.controlled_item(metadata, "metadata", require_approved=True)
        review.text(metadata, "register_id", "metadata", max_chars=120)
        review.date(metadata, "review_date", "metadata")

    capas = review.list(data.get("capas"), "capas", min_items=1) or []
    closed = 0
    for index, value in enumerate(capas):
        path = f"capas[{index}]"
        capa = review.object(value, path)
        if capa is None:
            continue
        review.text(capa, "id", path, max_chars=120)
        review.text(capa, "owner", path, max_chars=200)
        status = review.choice(capa, "status", CAPA_STATUSES, path)
        if "severity" in capa:
            review.choice(capa, "severity", SEVERITIES, path)
        if "source_type" in capa:
            review.choice(capa, "source_type", SOURCE_TYPES, path)
        for key in ("open_date", "due_date"):
            if key in capa:
                review.date(capa, key, path)
        review.text(capa, "source_event", path, max_chars=1_000)
        review.text(capa, "problem_statement", path, max_chars=2_000)
        review.text(capa, "scope", path, max_chars=2_000)
        review.text(capa, "correction_or_containment", path, max_chars=2_000)
        review.evidence(capa, path)
        review.source_refs(capa, path)
        review.approval(capa, path, require_approved=status in {"closed", "cancelled"})

        risk_path = f"{path}.risk_assessment"
        risk = review.object(capa.get("risk_assessment"), risk_path)
        if risk is not None:
            review.text(risk, "patient_and_user_impact", risk_path, max_chars=2_000)
            review.text(risk, "product_and_process_impact", risk_path, max_chars=2_000)
            review.text(risk, "reportability_review", risk_path, max_chars=2_000)
            review.choice(risk, "decision", RISK_DECISIONS, risk_path)
            review.text(risk, "decision_rationale", risk_path, max_chars=2_000)
            review.text(risk, "owner", risk_path, max_chars=200)
            review.evidence(risk, risk_path)
            review.approval(risk, risk_path, require_approved=True)

        investigation_path = f"{path}.investigation"
        investigation = review.object(capa.get("investigation"), investigation_path)
        if investigation is not None:
            review.text(investigation, "method", investigation_path, max_chars=500)
            review.text(
                investigation,
                "root_cause_or_justified_conclusion",
                investigation_path,
                max_chars=3_000,
            )
            review.text(
                investigation,
                "systemic_extent_review",
                investigation_path,
                max_chars=2_000,
            )
            review.text(investigation, "owner", investigation_path, max_chars=200)
            review.evidence(investigation, investigation_path)
            review.approval(
                investigation,
                investigation_path,
                require_approved=status not in {"open", "investigating"},
            )

        actions = review.list(capa.get("actions"), f"{path}.actions", min_items=1) or []
        all_implemented = True
        for action_index, action_value in enumerate(actions):
            action_path = f"{path}.actions[{action_index}]"
            action = review.object(action_value, action_path)
            if action is None:
                all_implemented = False
                continue
            review.text(action, "id", action_path, max_chars=120)
            review.text(action, "description", action_path, max_chars=2_000)
            review.text(action, "owner", action_path, max_chars=200)
            review.date(action, "due_date", action_path)
            implemented = action.get("implemented_date")
            if implemented in (None, ""):
                all_implemented = False
                if status in {"effectiveness-pending", "closed"}:
                    review.add(
                        "ACTION_NOT_IMPLEMENTED",
                        f"{action_path}.implemented_date",
                        "implemented date is required at this CAPA status",
                    )
            else:
                review.date(action, "implemented_date", action_path)
                review.evidence(action, action_path)
                review.approval(action, action_path, require_approved=True)
        review.unique_ids(actions, f"{path}.actions")

        _text_array(
            review,
            capa.get("change_control_refs"),
            f"{path}.change_control_refs",
            min_items=1,
        )

        _red_flags(review, capa, path, actions)
        latest_implemented = max(
            (
                a.get("implemented_date")
                for a in actions
                if isinstance(a, dict) and valid_iso_date(a.get("implemented_date"))
            ),
            default=None,
        )

        effect_path = f"{path}.effectiveness"
        effectiveness = review.object(capa.get("effectiveness"), effect_path)
        result = None
        if effectiveness is not None:
            review.text(effectiveness, "plan", effect_path, max_chars=2_000)
            review.text(
                effectiveness,
                "objective_acceptance_criteria",
                effect_path,
                max_chars=2_000,
            )
            review.text(effectiveness, "baseline", effect_path, max_chars=1_000)
            review.text(
                effectiveness,
                "sample_or_observation_window",
                effect_path,
                max_chars=1_000,
            )
            review.date(effectiveness, "due_date", effect_path)
            review.text(effectiveness, "owner", effect_path, max_chars=200)
            review.text(
                effectiveness,
                "independent_reviewer",
                effect_path,
                max_chars=200,
            )
            result = review.choice(
                effectiveness,
                "result",
                EFFECTIVENESS_RESULTS,
                effect_path,
            )
            if result != "pending":
                review.text(
                    effectiveness,
                    "conclusion",
                    effect_path,
                    max_chars=2_000,
                )
                reviewed = review.date(effectiveness, "review_date", effect_path)
                if reviewed and latest_implemented and reviewed <= latest_implemented:
                    review.add(
                        "EFFECTIVENESS_BEFORE_IMPLEMENTATION",
                        f"{effect_path}.review_date",
                        "effectiveness must be judged on data collected after the last action was implemented",
                        "blocker",
                    )
                review.evidence(effectiveness, effect_path)
                review.approval(
                    effectiveness,
                    effect_path,
                    require_approved=True,
                )

        if status == "closed":
            closed += 1
            if not all_implemented:
                review.add(
                    "CLOSURE_BLOCKED",
                    path,
                    "closed CAPA has unimplemented actions",
                    "blocker",
                )
            if result != "effective":
                review.add(
                    "CLOSURE_BLOCKED",
                    f"{effect_path}.result",
                    "closed CAPA requires approved effective result",
                    "blocker",
                )
            review.date(capa, "closure_date", path)
            review.text(capa, "closure_summary", path, max_chars=2_000)
        elif result == "ineffective":
            review.add(
                "REOPEN_REQUIRED",
                f"{effect_path}.result",
                "ineffective action must not be closed and needs documented follow-up",
                "blocker",
            )

        if status == "cancelled":
            review.text(capa, "cancellation_rationale", path, max_chars=2_000)

    review.unique_ids(capas, "capas")
    closed_ids = {
        c.get("id") for c in capas if isinstance(c, dict) and c.get("status") == "closed"
    }
    for index, value in enumerate(capas):
        if isinstance(value, dict) and value.get("recurrence_of") in closed_ids:
            review.add(
                "REOPEN_ORIGINAL",
                f"capas[{index}].recurrence_of",
                "recurrence of a closed CAPA: reopen and re-investigate the original instead of opening a new one",
                "review",
            )
    return review, {"capas": len(capas), "closed_capas": closed}


def main() -> int:
    parser = standard_parser(
        "Check CAPA records and fail closed on missing effectiveness evidence.",
        "Path to the local CAPA JSON file",
    )
    args = parser.parse_args()
    data = require_root_object(load_json(args.input))
    review, metrics = validate(data)
    return finish("check_capa", review, args, metrics=metrics)


if __name__ == "__main__":
    guarded_main(main)
