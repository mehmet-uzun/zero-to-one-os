#!/usr/bin/env python3
"""Generate deterministic scenario forecasts and one-way growth sensitivity.

Optional ``driver_sensitivity`` block: a multiplicative sizing figure
(output = product of driver base values, e.g. customers x share x price) is
varied one driver at a time. Each driver's range is widened to a minimum width
set by its confidence tier (sourced 0%, derived +/-30%, agent_estimate +/-50%;
wider ranges are never narrowed), and the result is a table ranked by impact
on the output. A driver may be labeled "validated" only with 2+ distinct
source IDs; independence of those sources is checked against the source ledger
by audit_claim_citations.py.
"""

from __future__ import annotations

import argparse
from typing import Any

from _common import (
    ValidationError,
    error_exit,
    parse_currency,
    parse_iso_date,
    parse_number,
    parse_sizing_basis,
    parse_year,
    read_json,
    require_identifier,
    require_list,
    require_object,
    require_text,
    require_unique_identifiers,
    write_json_report,
)

MAX_VALUE = 1e18
MAX_HORIZON = 50
MAX_SCENARIOS = 20
MAX_DRIVERS = 30
TIER_MIN_WIDTH_PCT = {"sourced": 0.0, "derived": 30.0, "agent_estimate": 50.0}
DRIVER_KINDS = {"count", "quantity", "fraction", "money"}
EVIDENCE_STATUSES = {"validated", "partially_supported", "unsupported"}


def _identifiers(value: Any, context: str, *, minimum: int = 0) -> list[str]:
    items = require_list(value, context, minimum=minimum, maximum=100)
    parsed = [
        require_identifier(item, f"{context}[{index}]")
        for index, item in enumerate(items)
    ]
    require_unique_identifiers(parsed, context)
    return parsed


def _integer(value: Any, context: str, minimum: int, maximum: int) -> int:
    if type(value) is not int:
        raise ValidationError(f"{context} must be an integer")
    if not minimum <= value <= maximum:
        raise ValidationError(f"{context} must be between {minimum} and {maximum}")
    return value


def _metadata(payload: dict[str, Any]) -> dict[str, Any]:
    raw = require_object(payload.get("metadata"), "metadata")
    required = (
        "series_id",
        "description",
        "geography",
        "currency",
        "base_year",
        "price_basis",
        "unit",
        "measure_type",
        "as_of_date",
        "source_ids",
    )
    missing = [field for field in required if field not in raw]
    if missing:
        raise ValidationError(f"metadata is missing: {', '.join(missing)}")
    currency = parse_currency(raw["currency"], "metadata.currency", allow_empty=True)
    base_year_text = require_text(
        raw["base_year"], "metadata.base_year", allow_empty=True, maximum=4
    )
    base_year: int | None = None
    if base_year_text:
        base_year = parse_year(base_year_text, "metadata.base_year")
    price_basis = require_text(raw["price_basis"], "metadata.price_basis", maximum=20)
    if price_basis not in {
        "nominal",
        "real",
        "current",
        "constant",
        "not-applicable",
    }:
        raise ValidationError("metadata.price_basis has an unsupported value")
    if currency and (base_year is None or price_basis == "not-applicable"):
        raise ValidationError(
            "monetary forecasts require currency, base_year, and price_basis"
        )
    measure_type = require_text(
        raw["measure_type"], "metadata.measure_type", maximum=20
    )
    if measure_type not in {"stock", "flow", "index", "share", "count", "rate", "price"}:
        raise ValidationError("metadata.measure_type has an unsupported value")
    return {
        "series_id": require_identifier(raw["series_id"], "metadata.series_id"),
        "description": require_text(raw["description"], "metadata.description"),
        "geography": require_text(raw["geography"], "metadata.geography"),
        "currency": currency,
        "base_year": base_year,
        "price_basis": price_basis,
        "unit": require_text(raw["unit"], "metadata.unit", maximum=80),
        "measure_type": measure_type,
        "as_of_date": parse_iso_date(raw["as_of_date"], "metadata.as_of_date"),
        "source_ids": _identifiers(
            raw["source_ids"], "metadata.source_ids", minimum=1
        ),
    }


def _rate_path(value: Any, context: str, horizon: int) -> list[float]:
    items = require_list(value, context, minimum=horizon, maximum=horizon)
    return [
        parse_number(
            item,
            f"{context}[{index}]",
            minimum=-0.99,
            maximum=10.0,
        )
        for index, item in enumerate(items)
    ]


def _project(
    start_year: int, start_value: float, rates: list[float]
) -> list[dict[str, float | int]]:
    observations: list[dict[str, float | int]] = [
        {"year": start_year, "value": start_value}
    ]
    value = start_value
    for offset, rate in enumerate(rates, start=1):
        value *= 1.0 + rate
        if value > MAX_VALUE:
            raise ValidationError("forecast exceeds the supported numeric bound")
        observations.append(
            {"year": start_year + offset, "value": value, "growth_rate": rate}
        )
    return observations


def _cagr(start: float, end: float, periods: int) -> float | None:
    if periods <= 0 or start <= 0.0 or end < 0.0:
        return None
    return (end / start) ** (1.0 / periods) - 1.0


def _driver_status(
    declared: str | None, source_ids: list[str], context: str
) -> str:
    count = len(set(source_ids))
    if declared is None:
        if count == 0:
            return "unsupported"
        if count == 1:
            return "partially_supported"
        return "multi_source_unchecked"
    if declared not in EVIDENCE_STATUSES:
        raise ValidationError(
            f"{context}.evidence_status must be one of "
            f"{', '.join(sorted(EVIDENCE_STATUSES))}"
        )
    if declared == "validated" and count < 2:
        raise ValidationError(
            f"{context}: 'validated' needs 2 or more independent sources "
            f"(has {count}); use partially_supported or unsupported"
        )
    if declared == "partially_supported" and count < 1:
        raise ValidationError(f"{context}: partially_supported needs a source_id")
    return declared


def _bounded_value(value: float, kind: str) -> tuple[float, bool]:
    if kind == "fraction" and value > 1.0:
        return 1.0, True
    if value < 0.0:
        return 0.0, True
    return value, False


def _product(values: list[float]) -> float:
    result = 1.0
    for value in values:
        result *= value
    if result > MAX_VALUE:
        raise ValidationError("driver output exceeds the supported numeric bound")
    return result


def driver_sensitivity(raw: Any, currency: str) -> dict[str, Any]:
    block = require_object(raw, "driver_sensitivity")
    output_id = require_identifier(
        block.get("output_id"), "driver_sensitivity.output_id"
    )
    output_label = require_text(
        block.get("output_label"), "driver_sensitivity.output_label", maximum=200
    )
    basis, basis_note = parse_sizing_basis(
        block.get("sizing_basis"),
        block.get("sizing_basis_note"),
        "driver_sensitivity.sizing_basis",
    )
    items = require_list(
        block.get("drivers"),
        "driver_sensitivity.drivers",
        minimum=2,
        maximum=MAX_DRIVERS,
    )
    drivers: list[dict[str, Any]] = []
    money_drivers: list[str] = []
    for index, item in enumerate(items):
        context = f"driver_sensitivity.drivers[{index}]"
        row = require_object(item, context)
        driver_id = require_identifier(row.get("driver_id"), f"{context}.driver_id")
        kind = require_text(row.get("kind"), f"{context}.kind", maximum=20)
        if kind not in DRIVER_KINDS:
            raise ValidationError(
                f"{context}.kind must be one of {', '.join(sorted(DRIVER_KINDS))}"
            )
        base_value = parse_number(
            row.get("base_value"),
            f"{context}.base_value",
            minimum=0.0,
            maximum=1.0 if kind == "fraction" else MAX_VALUE,
        )
        confidence = require_text(
            row.get("confidence"), f"{context}.confidence", maximum=20
        )
        if confidence not in TIER_MIN_WIDTH_PCT:
            raise ValidationError(
                f"{context}.confidence must be one of "
                f"{', '.join(TIER_MIN_WIDTH_PCT)}"
            )
        source_ids = _identifiers(row.get("source_ids", []), f"{context}.source_ids")
        if confidence == "sourced" and not source_ids:
            raise ValidationError(
                f"{context}: confidence 'sourced' requires at least one source_id"
            )
        status = _driver_status(row.get("evidence_status"), source_ids, context)
        driver_currency = parse_currency(
            row.get("currency", ""), f"{context}.currency", allow_empty=True
        )
        if kind == "money":
            if not driver_currency:
                raise ValidationError(f"{context}: kind 'money' requires currency")
            if driver_currency != currency:
                raise ValidationError(
                    f"{context}: currency {driver_currency} does not match "
                    f"metadata.currency {currency or 'empty'}; convert with a "
                    "recorded FX calculation first and check the rows with "
                    "check_unit_consistency.py"
                )
            money_drivers.append(driver_id)
        elif driver_currency:
            raise ValidationError(
                f"{context}: currency is only allowed on kind 'money'"
            )
        low_pct = parse_number(
            row.get("low_pct"), f"{context}.low_pct", minimum=-99.0, maximum=0.0
        )
        high_pct = parse_number(
            row.get("high_pct"), f"{context}.high_pct", minimum=0.0, maximum=1000.0
        )
        floor = TIER_MIN_WIDTH_PCT[confidence]
        effective_low = min(low_pct, -floor)
        effective_high = max(high_pct, floor)
        drivers.append(
            {
                "driver_id": driver_id,
                "label": require_text(
                    row.get("label", driver_id), f"{context}.label", maximum=200
                ),
                "kind": kind,
                "base_value": base_value,
                "confidence": confidence,
                "evidence_status": status,
                "source_ids": source_ids,
                "original_range": {"low_pct": low_pct, "high_pct": high_pct},
                "effective_range": {
                    "low_pct": effective_low,
                    "high_pct": effective_high,
                },
                "range_widened": (effective_low, effective_high)
                != (low_pct, high_pct),
            }
        )
    require_unique_identifiers(
        [d["driver_id"] for d in drivers], "driver_sensitivity driver IDs"
    )
    if len(money_drivers) > 1:
        raise ValidationError(
            "driver_sensitivity allows at most one 'money' driver; a product of "
            f"two money values has no unit ({', '.join(money_drivers)})"
        )

    base_values = [d["base_value"] for d in drivers]
    base_output = _product(base_values)
    table: list[dict[str, Any]] = []
    for position, entry in enumerate(drivers):
        effective = entry["effective_range"]
        low_value, low_clamped = _bounded_value(
            entry["base_value"] * (1.0 + effective["low_pct"] / 100.0), entry["kind"]
        )
        high_value, high_clamped = _bounded_value(
            entry["base_value"] * (1.0 + effective["high_pct"] / 100.0), entry["kind"]
        )
        low_output = _product(
            base_values[:position] + [low_value] + base_values[position + 1 :]
        )
        high_output = _product(
            base_values[:position] + [high_value] + base_values[position + 1 :]
        )
        swing = abs(high_output - low_output)
        table.append(
            {
                **entry,
                "low_value": low_value,
                "high_value": high_value,
                "clamped": low_clamped or high_clamped,
                "low_output": low_output,
                "high_output": high_output,
                "swing": swing,
                "swing_pct_of_base": (
                    swing / base_output * 100.0 if base_output > 0.0 else 0.0
                ),
            }
        )
    table.sort(key=lambda row: (-row["swing"], row["driver_id"]))
    for rank, row in enumerate(table, start=1):
        row["rank"] = rank

    warnings: list[str] = []
    if basis == "not-declared":
        warnings.append(
            "sizing_basis is not declared; state current_year, forecast_year or "
            "mixed so the headline figure can be read correctly"
        )
    unsupported = [row["driver_id"] for row in table if row["evidence_status"] == "unsupported"]
    if unsupported:
        warnings.append(
            "drivers without any source are agent estimates: " + ", ".join(unsupported)
        )
    return {
        "output_id": output_id,
        "output_label": output_label,
        "output_currency": currency if money_drivers else "",
        "sizing_basis": basis,
        "sizing_basis_note": basis_note,
        "formula": " x ".join(d["driver_id"] for d in drivers),
        "base_output": base_output,
        "tier_min_width_pct": dict(TIER_MIN_WIDTH_PCT),
        "table": table,
        "warnings": warnings,
        "interpretation": (
            "One-way ranges around a base product, ranked by output swing. They "
            "are conditional on the stated ranges, not confidence intervals."
        ),
    }


def markdown_table(block: dict[str, Any]) -> str:
    currency = block["output_currency"]
    unit = f" ({currency})" if currency else ""
    lines = [
        f"Driver sensitivity: {block['output_label']} [{block['output_id']}], "
        f"sizing basis: {block['sizing_basis']}",
        f"Base output{unit}: {block['base_output']:,.2f}",
        "",
        "| Rank | Driver | Confidence | Evidence | Range used | Widened | "
        f"Low output{unit} | High output{unit} | Swing % of base |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for row in block["table"]:
        effective = row["effective_range"]
        lines.append(
            f"| {row['rank']} | {row['driver_id']} | {row['confidence']} | "
            f"{row['evidence_status']} | {effective['low_pct']:+.0f}% / "
            f"{effective['high_pct']:+.0f}% | {'yes' if row['range_widened'] else 'no'} | "
            f"{row['low_output']:,.2f} | {row['high_output']:,.2f} | "
            f"{row['swing_pct_of_base']:.1f} |"
        )
    for warning in block["warnings"]:
        lines.append(f"\nWarning: {warning}")
    return "\n".join(lines) + "\n"


def forecast(payload: dict[str, Any]) -> dict[str, Any]:
    schema_version = require_text(
        payload.get("schema_version"), "schema_version", maximum=10
    )
    if schema_version != "1.0":
        raise ValidationError("schema_version must be '1.0'")
    metadata = _metadata(payload)
    start_year = parse_year(payload.get("start_year"), "start_year")
    start_value = parse_number(
        payload.get("start_value"),
        "start_value",
        minimum=0.0,
        maximum=MAX_VALUE,
    )
    horizon = _integer(
        payload.get("horizon_years"),
        "horizon_years",
        minimum=1,
        maximum=MAX_HORIZON,
    )

    raw_scenarios = require_list(
        payload.get("scenarios"),
        "scenarios",
        minimum=2,
        maximum=MAX_SCENARIOS,
    )
    scenario_ids: list[str] = []
    unique_paths: set[tuple[float, ...]] = set()
    scenario_results: list[dict[str, Any]] = []
    scenario_rates: dict[str, list[float]] = {}
    for index, item in enumerate(raw_scenarios):
        row = require_object(item, f"scenarios[{index}]")
        if "probability" in row:
            raise ValidationError(
                f"scenarios[{index}].probability is not accepted; do not assign "
                "probabilities without a separately validated probabilistic model"
            )
        scenario_id = require_identifier(
            row.get("scenario_id"), f"scenarios[{index}].scenario_id"
        )
        scenario_ids.append(scenario_id)
        rates = _rate_path(
            row.get("annual_growth_rates"),
            f"scenarios[{index}].annual_growth_rates",
            horizon,
        )
        unique_paths.add(tuple(rates))
        scenario_rates[scenario_id] = rates
        assumptions = require_list(
            row.get("assumptions"),
            f"scenarios[{index}].assumptions",
            minimum=1,
            maximum=100,
        )
        observations = _project(start_year, start_value, rates)
        scenario_results.append(
            {
                "scenario_id": scenario_id,
                "label": require_text(
                    row.get("label"), f"scenarios[{index}].label", maximum=120
                ),
                "source_ids": _identifiers(
                    row.get("source_ids", []),
                    f"scenarios[{index}].source_ids",
                ),
                "assumptions": [
                    require_text(
                        assumption,
                        f"scenarios[{index}].assumptions[{position}]",
                    )
                    for position, assumption in enumerate(assumptions)
                ],
                "annual_growth_rates": rates,
                "observations": observations,
                "endpoint": observations[-1]["value"],
                "cagr": _cagr(start_value, float(observations[-1]["value"]), horizon),
            }
        )
    require_unique_identifiers(scenario_ids, "scenario IDs")
    if len(unique_paths) < 2:
        raise ValidationError("at least two scenarios must use different rate paths")

    sensitivity = require_object(payload.get("sensitivity"), "sensitivity")
    base_scenario_id = require_identifier(
        sensitivity.get("base_scenario_id"), "sensitivity.base_scenario_id"
    )
    if base_scenario_id not in scenario_rates:
        raise ValidationError(
            "sensitivity.base_scenario_id must reference one of the scenarios"
        )
    shifts_raw = require_list(
        sensitivity.get("growth_rate_shifts"),
        "sensitivity.growth_rate_shifts",
        minimum=2,
        maximum=21,
    )
    shifts = [
        parse_number(
            value,
            f"sensitivity.growth_rate_shifts[{index}]",
            minimum=-0.5,
            maximum=0.5,
        )
        for index, value in enumerate(shifts_raw)
    ]
    if len(shifts) != len(set(shifts)):
        raise ValidationError("sensitivity.growth_rate_shifts must be unique")
    sensitivity_results: list[dict[str, Any]] = []
    for shift in sorted(shifts):
        shifted_rates = [rate + shift for rate in scenario_rates[base_scenario_id]]
        if any(rate < -0.99 or rate > 10.0 for rate in shifted_rates):
            raise ValidationError(
                f"sensitivity shift {shift} produces an out-of-bounds growth rate"
            )
        observations = _project(start_year, start_value, shifted_rates)
        sensitivity_results.append(
            {
                "growth_rate_shift": shift,
                "annual_growth_rates": shifted_rates,
                "endpoint": observations[-1]["value"],
                "observations": observations,
            }
        )

    ranges: list[dict[str, float | int]] = []
    for offset in range(horizon + 1):
        values = [
            float(result["observations"][offset]["value"])
            for result in scenario_results
        ]
        ranges.append(
            {
                "year": start_year + offset,
                "minimum": min(values),
                "maximum": max(values),
            }
        )

    result: dict[str, Any] = {
        "schema_version": "1.0",
        "metadata": metadata,
        "start_year": start_year,
        "start_value": start_value,
        "horizon_years": horizon,
        "scenarios": scenario_results,
        "scenario_range_by_year": ranges,
        "sensitivity": {
            "base_scenario_id": base_scenario_id,
            "results": sensitivity_results,
        },
        "interpretation": (
            "Ranges are conditional on documented scenarios and are not confidence "
            "intervals or assigned probabilities."
        ),
    }
    if "driver_sensitivity" in payload:
        result["driver_sensitivity"] = driver_sensitivity(
            payload["driver_sensitivity"], metadata["currency"]
        )
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate bounded local scenario forecasts and one-way growth-rate "
            "sensitivity. No network or random sampling is used."
        )
    )
    parser.add_argument("input", help="Local .json forecast input")
    parser.add_argument("--output", help="Optional local .json result")
    parser.add_argument(
        "--force", action="store_true", help="Replace an existing --output file"
    )
    parser.add_argument(
        "--markdown",
        action="store_true",
        help="Print the ranked driver_sensitivity table as Markdown instead of JSON",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        payload = require_object(read_json(args.input), "root")
        result = forecast(payload)
        if args.markdown:
            if "driver_sensitivity" not in result:
                raise ValidationError(
                    "--markdown needs a driver_sensitivity block in the input"
                )
            print(markdown_table(result["driver_sensitivity"]), end="")
            return 0
        write_json_report(result, args.output, force=args.force)
        return 0
    except ValidationError as exc:
        return error_exit(exc)


if __name__ == "__main__":
    raise SystemExit(main())
