#!/usr/bin/env python3
"""Tests for calculate_market_sizing.py: python3 test_calculate_market_sizing.py

Characterization of the existing TAM/SAM/SOM output plus the optional
sizing_basis declaration (current_year, forecast_year, mixed).
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import calculate_market_sizing as ms  # noqa: E402
from _common import ValidationError  # noqa: E402

TEMPLATE = os.path.join(HERE, "..", "assets", "market_sizing_scenarios_template.json")


def template() -> dict:
    with open(TEMPLATE, encoding="utf-8") as handle:
        return json.load(handle)


def legacy_template() -> dict:
    payload = template()
    payload.pop("sizing_basis", None)
    payload.pop("sizing_basis_note", None)
    return payload


def digest(data: dict) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


class CharacterizationTests(unittest.TestCase):
    def test_template_output_is_unchanged(self):
        result = ms.calculate(legacy_template())
        result.pop("sizing_basis", None)
        self.assertEqual(
            digest(result),
            "3ee058fdad91b0c940be3bc8953a1f11ce86a467cd5f00f4961dbe5194996ef3",
        )

    def test_reconciliation_values(self):
        result = ms.calculate(legacy_template())
        self.assertEqual(result["method_estimates"]["top_down_tam"], 100000000.0)
        self.assertEqual(result["method_estimates"]["bottom_up_tam"], 84000000.0)
        self.assertAlmostEqual(
            result["reconciliation"]["difference_percent_of_midpoint"], 17.3913, places=3
        )
        self.assertEqual(result["warnings"], [])

    def test_duplicate_coverage_key_is_rejected(self):
        payload = legacy_template()
        components = payload["top_down"]["components"]
        components.append(dict(components[0], component_id="TD-DUP"))
        with self.assertRaises(ValidationError):
            ms.calculate(payload)


class SizingBasisTests(unittest.TestCase):
    def test_absent_basis_is_reported_not_defaulted(self):
        result = ms.calculate(legacy_template())
        self.assertEqual(result["sizing_basis"], {"basis": "not-declared", "note": ""})

    def test_template_declares_current_year(self):
        self.assertEqual(ms.calculate(template())["sizing_basis"]["basis"], "current_year")

    def test_forecast_year_is_accepted(self):
        payload = legacy_template()
        payload["sizing_basis"] = "forecast_year"
        self.assertEqual(ms.calculate(payload)["sizing_basis"]["basis"], "forecast_year")

    def test_mixed_requires_note(self):
        payload = legacy_template()
        payload["sizing_basis"] = "mixed"
        with self.assertRaisesRegex(ValidationError, "sizing_basis_note"):
            ms.calculate(payload)
        payload["sizing_basis_note"] = "industry total 2025, segment share from a 2028 forecast"
        self.assertEqual(
            ms.calculate(payload)["sizing_basis"],
            {"basis": "mixed", "note": "industry total 2025, segment share from a 2028 forecast"},
        )

    def test_unknown_basis_is_rejected(self):
        payload = legacy_template()
        payload["sizing_basis"] = "today"
        with self.assertRaises(ValidationError):
            ms.calculate(payload)


if __name__ == "__main__":
    unittest.main()
