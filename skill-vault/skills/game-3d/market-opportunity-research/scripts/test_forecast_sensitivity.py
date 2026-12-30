#!/usr/bin/env python3
"""Tests for forecast_sensitivity.py: python3 test_forecast_sensitivity.py

Part 1 pins the existing growth-rate forecast (characterization). Part 2 covers
the optional driver_sensitivity block: tier floors, ranked impact table,
"validated" bar, sizing_basis and currency consistency.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forecast_sensitivity as fs  # noqa: E402
from _common import ValidationError  # noqa: E402

TEMPLATE = os.path.join(HERE, "..", "assets", "forecast_sensitivity_template.json")
SCRIPT = os.path.join(HERE, "forecast_sensitivity.py")


def template() -> dict:
    with open(TEMPLATE, encoding="utf-8") as handle:
        return json.load(handle)


def legacy_template() -> dict:
    payload = template()
    payload.pop("driver_sensitivity", None)
    return payload


def digest(data: dict) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def driver(driver_id, base, confidence, low=-10.0, high=10.0, **extra):
    row = {
        "driver_id": driver_id,
        "label": driver_id,
        "kind": extra.pop("kind", "count"),
        "base_value": base,
        "confidence": confidence,
        "low_pct": low,
        "high_pct": high,
        "source_ids": extra.pop("source_ids", ["S-001"]),
    }
    row.update(extra)
    return row


def with_drivers(drivers, **block) -> dict:
    payload = legacy_template()
    payload["driver_sensitivity"] = {
        "output_id": "SOM-base",
        "output_label": "SOM, base scenario",
        "sizing_basis": "current_year",
        "drivers": drivers,
        **block,
    }
    return payload


def run_cli(payload: dict, *extra: str) -> subprocess.CompletedProcess:
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "input.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle)
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run(
            [sys.executable, SCRIPT, path, *extra],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )


class CharacterizationTests(unittest.TestCase):
    """Behavior of the growth forecast before the driver block existed."""

    def test_template_output_is_unchanged(self):
        result = fs.forecast(legacy_template())
        self.assertEqual(
            sorted(result),
            [
                "horizon_years",
                "interpretation",
                "metadata",
                "scenario_range_by_year",
                "scenarios",
                "schema_version",
                "sensitivity",
                "start_value",
                "start_year",
            ],
        )
        self.assertEqual(
            digest(result),
            "2381242146853f354ee31d4a8dd8c258ca9099721dc513c55dfc7cd50fefe585",
        )

    def test_endpoints_and_shifts(self):
        result = fs.forecast(legacy_template())
        endpoints = {s["scenario_id"]: s["endpoint"] for s in result["scenarios"]}
        self.assertAlmostEqual(endpoints["downside"], 110408080.32, places=2)
        self.assertAlmostEqual(endpoints["base"], 127628156.25, places=2)
        self.assertAlmostEqual(endpoints["upside"], 146932807.68, places=2)
        shifts = [r["growth_rate_shift"] for r in result["sensitivity"]["results"]]
        self.assertEqual(shifts, [-0.02, -0.01, 0.0, 0.01, 0.02])
        last = result["scenario_range_by_year"][-1]
        self.assertEqual(last["year"], 2030)
        self.assertAlmostEqual(last["minimum"], 110408080.32, places=2)

    def test_probability_is_rejected(self):
        payload = legacy_template()
        payload["scenarios"][0]["probability"] = 0.3
        with self.assertRaises(ValidationError):
            fs.forecast(payload)

    def test_identical_rate_paths_are_rejected(self):
        payload = legacy_template()
        for scenario in payload["scenarios"]:
            scenario["annual_growth_rates"] = [0.05] * 5
        with self.assertRaises(ValidationError):
            fs.forecast(payload)

    def test_cli_exit_codes(self):
        self.assertEqual(run_cli(legacy_template()).returncode, 0)
        bad = legacy_template()
        bad["schema_version"] = "2.0"
        proc = run_cli(bad)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("schema_version", proc.stderr)


class DriverSensitivityTests(unittest.TestCase):
    def test_template_block_runs(self):
        result = fs.forecast(template())
        self.assertIn("driver_sensitivity", result)
        self.assertGreaterEqual(len(result["driver_sensitivity"]["table"]), 3)

    def test_tier_floors_widen_narrow_ranges(self):
        result = fs.forecast(
            with_drivers(
                [
                    driver("a", 100.0, "sourced", -5, 5),
                    driver("b", 0.5, "derived", -10, 10, kind="fraction"),
                    driver("c", 20.0, "agent_estimate", -10, 10, source_ids=[]),
                ]
            )
        )
        rows = {r["driver_id"]: r for r in result["driver_sensitivity"]["table"]}
        self.assertEqual(rows["a"]["effective_range"], {"low_pct": -5.0, "high_pct": 5.0})
        self.assertFalse(rows["a"]["range_widened"])
        self.assertEqual(rows["b"]["effective_range"], {"low_pct": -30.0, "high_pct": 30.0})
        self.assertTrue(rows["b"]["range_widened"])
        self.assertEqual(rows["c"]["effective_range"], {"low_pct": -50.0, "high_pct": 50.0})
        self.assertEqual(rows["c"]["original_range"], {"low_pct": -10.0, "high_pct": 10.0})
        self.assertEqual(
            result["driver_sensitivity"]["tier_min_width_pct"],
            {"sourced": 0.0, "derived": 30.0, "agent_estimate": 50.0},
        )

    def test_wide_ranges_are_never_narrowed(self):
        result = fs.forecast(
            with_drivers(
                [
                    driver("a", 10.0, "agent_estimate", -80, 120, source_ids=[]),
                    driver("b", 10.0, "sourced", -5, 5),
                ]
            )
        )
        row = result["driver_sensitivity"]["table"][0]
        self.assertEqual(row["driver_id"], "a")
        self.assertEqual(row["effective_range"], {"low_pct": -80.0, "high_pct": 120.0})
        self.assertFalse(row["range_widened"])

    def test_table_is_sorted_by_impact_with_rank(self):
        result = fs.forecast(
            with_drivers(
                [
                    driver("customers", 1000.0, "sourced", -5, 5),
                    driver("price", 50.0, "agent_estimate", -10, 10, kind="money",
                           currency="USD", source_ids=[]),
                    driver("share", 0.02, "derived", -10, 10, kind="fraction"),
                ]
            )
        )
        block = result["driver_sensitivity"]
        self.assertAlmostEqual(block["base_output"], 1000.0 * 50.0 * 0.02)
        self.assertEqual(block["output_currency"], "USD")
        ids = [r["driver_id"] for r in block["table"]]
        self.assertEqual(ids, ["price", "share", "customers"])
        self.assertEqual([r["rank"] for r in block["table"]], [1, 2, 3])
        price = block["table"][0]
        self.assertAlmostEqual(price["low_output"], 500.0)
        self.assertAlmostEqual(price["high_output"], 1500.0)
        self.assertAlmostEqual(price["swing_pct_of_base"], 100.0)

    def test_ties_break_by_driver_id(self):
        result = fs.forecast(
            with_drivers(
                [driver("zeta", 10.0, "sourced"), driver("alpha", 10.0, "sourced")]
            )
        )
        ids = [r["driver_id"] for r in result["driver_sensitivity"]["table"]]
        self.assertEqual(ids, ["alpha", "zeta"])

    def test_fraction_is_clamped_to_one(self):
        result = fs.forecast(
            with_drivers(
                [
                    driver("share", 0.9, "agent_estimate", -10, 10, kind="fraction",
                           source_ids=[]),
                    driver("customers", 100.0, "sourced"),
                ]
            )
        )
        row = [r for r in result["driver_sensitivity"]["table"] if r["driver_id"] == "share"][0]
        self.assertEqual(row["high_value"], 1.0)
        self.assertTrue(row["clamped"])

    def test_validated_requires_two_distinct_sources(self):
        payload = with_drivers(
            [
                driver("a", 10.0, "sourced", evidence_status="validated"),
                driver("b", 10.0, "sourced"),
            ]
        )
        with self.assertRaisesRegex(ValidationError, "validated"):
            fs.forecast(payload)
        ok = with_drivers(
            [
                driver("a", 10.0, "sourced", evidence_status="validated",
                       source_ids=["S-001", "S-002"]),
                driver("b", 10.0, "sourced"),
            ]
        )
        rows = {r["driver_id"]: r for r in fs.forecast(ok)["driver_sensitivity"]["table"]}
        self.assertEqual(rows["a"]["evidence_status"], "validated")
        self.assertEqual(rows["b"]["evidence_status"], "partially_supported")

    def test_undeclared_status_never_says_validated(self):
        result = fs.forecast(
            with_drivers(
                [
                    driver("a", 10.0, "sourced", source_ids=["S-001", "S-002"]),
                    driver("b", 10.0, "agent_estimate", source_ids=[]),
                ]
            )
        )
        rows = {r["driver_id"]: r for r in result["driver_sensitivity"]["table"]}
        self.assertEqual(rows["a"]["evidence_status"], "multi_source_unchecked")
        self.assertEqual(rows["b"]["evidence_status"], "unsupported")

    def test_sourced_without_source_is_rejected(self):
        payload = with_drivers(
            [driver("a", 10.0, "sourced", source_ids=[]), driver("b", 1.0, "sourced")]
        )
        with self.assertRaisesRegex(ValidationError, "sourced"):
            fs.forecast(payload)

    def test_unknown_confidence_is_rejected(self):
        payload = with_drivers([driver("a", 10.0, "high"), driver("b", 1.0, "sourced")])
        with self.assertRaisesRegex(ValidationError, "confidence"):
            fs.forecast(payload)

    def test_sizing_basis_values(self):
        declared = fs.forecast(with_drivers([driver("a", 1.0, "sourced"), driver("b", 2.0, "sourced")]))
        self.assertEqual(declared["driver_sensitivity"]["sizing_basis"], "current_year")
        payload = with_drivers([driver("a", 1.0, "sourced"), driver("b", 2.0, "sourced")])
        del payload["driver_sensitivity"]["sizing_basis"]
        missing = fs.forecast(payload)["driver_sensitivity"]
        self.assertEqual(missing["sizing_basis"], "not-declared")
        self.assertTrue(any("sizing_basis" in w for w in missing["warnings"]))
        mixed = with_drivers(
            [driver("a", 1.0, "sourced"), driver("b", 2.0, "sourced")],
            sizing_basis="mixed",
        )
        with self.assertRaisesRegex(ValidationError, "sizing_basis_note"):
            fs.forecast(mixed)
        mixed["driver_sensitivity"]["sizing_basis_note"] = "count is 2025, price is a 2028 forecast"
        self.assertEqual(fs.forecast(mixed)["driver_sensitivity"]["sizing_basis"], "mixed")
        bad = with_drivers(
            [driver("a", 1.0, "sourced"), driver("b", 2.0, "sourced")],
            sizing_basis="someday",
        )
        with self.assertRaises(ValidationError):
            fs.forecast(bad)

    def test_money_currency_must_match_metadata(self):
        payload = with_drivers(
            [
                driver("customers", 100.0, "sourced"),
                driver("price", 900.0, "derived", kind="money", currency="TRY"),
            ]
        )
        with self.assertRaisesRegex(ValidationError, "check_unit_consistency"):
            fs.forecast(payload)
        payload["metadata"]["currency"] = "TRY"
        block = fs.forecast(payload)["driver_sensitivity"]
        self.assertEqual(block["output_currency"], "TRY")

    def test_two_money_drivers_are_rejected(self):
        payload = with_drivers(
            [
                driver("price", 10.0, "sourced", kind="money", currency="USD"),
                driver("fee", 2.0, "sourced", kind="money", currency="USD"),
            ]
        )
        with self.assertRaisesRegex(ValidationError, "money"):
            fs.forecast(payload)

    def test_currency_only_on_money_drivers(self):
        payload = with_drivers(
            [driver("a", 10.0, "sourced", currency="USD"), driver("b", 1.0, "sourced")]
        )
        with self.assertRaisesRegex(ValidationError, "currency"):
            fs.forecast(payload)

    def test_non_monetary_output_has_empty_currency(self):
        block = fs.forecast(
            with_drivers([driver("a", 10.0, "sourced"), driver("b", 0.5, "sourced", kind="fraction")])
        )["driver_sensitivity"]
        self.assertEqual(block["output_currency"], "")

    def test_bad_ranges_are_rejected(self):
        for low, high in ((5, 10), (-10, -5), (-120, 10)):
            payload = with_drivers(
                [driver("a", 10.0, "sourced", low, high), driver("b", 1.0, "sourced")]
            )
            with self.assertRaises(ValidationError):
                fs.forecast(payload)

    def test_fraction_base_above_one_is_rejected(self):
        payload = with_drivers(
            [driver("a", 1.5, "sourced", kind="fraction"), driver("b", 1.0, "sourced")]
        )
        with self.assertRaises(ValidationError):
            fs.forecast(payload)

    def test_duplicate_driver_ids_are_rejected(self):
        payload = with_drivers([driver("a", 1.0, "sourced"), driver("a", 2.0, "sourced")])
        with self.assertRaises(ValidationError):
            fs.forecast(payload)

    def test_at_least_two_drivers(self):
        payload = with_drivers([driver("a", 1.0, "sourced")])
        with self.assertRaises(ValidationError):
            fs.forecast(payload)

    def test_legacy_keys_unchanged_when_block_present(self):
        result = fs.forecast(template())
        result.pop("driver_sensitivity")
        self.assertEqual(
            digest(result),
            "2381242146853f354ee31d4a8dd8c258ca9099721dc513c55dfc7cd50fefe585",
        )

    def test_markdown_table_cli(self):
        proc = run_cli(template(), "--markdown")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("| Rank |", proc.stdout)
        self.assertNotIn(chr(0x2014), proc.stdout)
        proc = run_cli(legacy_template(), "--markdown")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("driver_sensitivity", proc.stderr)

    def test_cli_rejects_bad_driver_with_code_2(self):
        payload = with_drivers([driver("a", 10.0, "sourced", source_ids=[]), driver("b", 1.0, "sourced")])
        proc = run_cli(payload)
        self.assertEqual(proc.returncode, 2)


if __name__ == "__main__":
    unittest.main()
