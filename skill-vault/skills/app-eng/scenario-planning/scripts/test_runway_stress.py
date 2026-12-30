#!/usr/bin/env python3
"""Tests for runway_stress.py: python3 test_runway_stress.py"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runway_stress as rs  # noqa: E402


def by_name(result):
    return {s["name"]: s for s in result["scenarios"]}


def run_cli(args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = rs.main(args)
        except SystemExit as exc:
            code = exc.code
    return code, out.getvalue(), err.getvalue()


def write_json(obj):
    fd, path = tempfile.mkstemp(suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)
    return path


NUMBERS = {"schema": "launch-unit-economics/1", "currency": "TRY", "startup_cost": 200000,
           "monthly": [{"month": i, "contribution": 10000 * i, "fixed": 60000} for i in range(1, 13)]}


class Direct(unittest.TestCase):
    def test_flat_burn_runways(self):
        r = by_name(rs.direct({"cash": 1200000, "monthly_revenue": 0, "monthly_costs": 100000,
                               "growth_monthly": 0.0}))
        self.assertEqual(r["base"]["runway_months"], 12)
        self.assertEqual(r["slow"]["runway_months"], 11)
        self.assertEqual(r["crisis"]["runway_months"], 10)
        self.assertAlmostEqual(r["base"]["static_runway_months"], 12.0)
        self.assertAlmostEqual(r["slow"]["static_runway_months"], 1200000 / 110000.0)
        self.assertEqual(r["base"]["decision_month"], 0)
        self.assertFalse(r["base"]["default_alive"])

    def test_lead_time_moves_decision_month(self):
        r = by_name(rs.direct({"cash": 1200000, "monthly_revenue": 0, "monthly_costs": 100000,
                               "growth_monthly": 0.0, "lead_months": 6}))
        self.assertEqual(r["base"]["decision_month"], 6)

    def test_growth_reaches_breakeven(self):
        r = by_name(rs.direct({"cash": 1000000, "monthly_revenue": 50000, "monthly_costs": 100000,
                               "growth_monthly": 0.10, "growth_decay": 1.0}))
        self.assertEqual(r["base"]["breakeven_month"], 8)
        self.assertTrue(r["base"]["default_alive"])
        self.assertIsNone(r["base"]["runway_months"])
        self.assertEqual(r["slow"]["breakeven_month"], 17)
        self.assertTrue(r["slow"]["default_alive"])
        self.assertEqual(r["crisis"]["runway_months"], 15)
        self.assertFalse(r["crisis"]["default_alive"])

    def test_fx_share_raises_costs(self):
        r = by_name(rs.direct({"cash": 1000000, "monthly_revenue": 0, "monthly_costs": 100000,
                               "growth_monthly": 0.0, "fx_cost_share": 0.5}))
        self.assertAlmostEqual(r["slow"]["monthly"][0]["costs"], 112750.0)
        self.assertAlmostEqual(r["crisis"]["monthly"][0]["costs"], 126000.0)
        self.assertAlmostEqual(r["base"]["monthly"][0]["costs"], 100000.0)

    def test_ordering_and_custom_scenarios(self):
        res = rs.direct({"cash": 2000000, "monthly_revenue": 30000, "monthly_costs": 150000,
                         "growth_monthly": 0.05,
                         "scenarios": [{"name": "base"}, {"name": "hiring freeze", "growth_factor": 0.5,
                                                          "cost_change": -0.15}]})
        names = [s["name"] for s in res["scenarios"]]
        self.assertEqual(names, ["base", "hiring freeze"])

    def test_risk_labels(self):
        self.assertEqual(rs.risk_label(None, True), "low")
        self.assertEqual(rs.risk_label(5, False), "critical")
        self.assertEqual(rs.risk_label(10, False), "high")
        self.assertEqual(rs.risk_label(15, False), "elevated")
        self.assertEqual(rs.risk_label(30, False), "low")

    def test_invalid(self):
        for bad in ({"cash": -1, "monthly_revenue": 0, "monthly_costs": 1, "growth_monthly": 0},
                    {"cash": 1, "monthly_revenue": 0, "monthly_costs": 1, "growth_monthly": 1.5},
                    {"cash": 1, "monthly_revenue": 0, "monthly_costs": 1, "growth_monthly": 0, "horizon": 100},
                    {"cash": 1, "monthly_revenue": 0, "growth_monthly": 0}):
            with self.assertRaises(rs.InputError, msg=str(bad)):
                rs.direct(bad)


class FromNumbers(unittest.TestCase):
    def test_numbers_feed(self):
        res = rs.from_numbers(NUMBERS, cash=500000)
        r = by_name(res)
        self.assertEqual(res["currency"], "TRY")
        self.assertAlmostEqual(res["starting_cash"], 300000)
        self.assertEqual(r["base"]["breakeven_month"], 6)
        self.assertTrue(r["base"]["default_alive"])
        self.assertEqual(r["slow"]["runway_months"], 8)
        self.assertEqual(r["crisis"]["runway_months"], 5)
        self.assertTrue(any("month 12" in w for w in res["warnings"]))

    def test_cash_below_startup(self):
        res = rs.from_numbers(NUMBERS, cash=150000)
        self.assertEqual(by_name(res)["base"]["runway_months"], 0)
        self.assertTrue(any("startup" in w for w in res["warnings"]))

    def test_wrong_schema_or_currency(self):
        with self.assertRaises(rs.InputError):
            rs.from_numbers({"schema": "other/1", "monthly": []}, cash=1)
        with self.assertRaises(rs.InputError):
            rs.from_numbers(NUMBERS, cash=1, currency="USD")


class Cli(unittest.TestCase):
    def test_example_and_json(self):
        code, out, _ = run_cli(["--example"])
        self.assertEqual(code, 0)
        path = write_json(json.loads(out))
        try:
            code, out, _ = run_cli(["--input", path, "--json"])
            self.assertEqual(code, 0)
            res = json.loads(out)
            self.assertEqual(res["schema"], "runway-stress/1")
            self.assertEqual([s["name"] for s in res["scenarios"]], ["base", "slow", "crisis"])
            code, out, _ = run_cli(["--input", path])
            self.assertEqual(code, 0)
            self.assertIn("crisis", out)
        finally:
            os.remove(path)

    def test_numbers_cli_and_currency_format(self):
        path = write_json(NUMBERS)
        try:
            code, out, _ = run_cli(["--numbers", path, "--cash", "500000"])
            self.assertEqual(code, 0)
            self.assertIn("₺300.000", out)
            code, _, err = run_cli(["--numbers", path])
            self.assertEqual(code, 2)
        finally:
            os.remove(path)

    def test_fmt(self):
        self.assertEqual(rs.fmt(12345.67, "TRY"), "₺12.345,67")
        self.assertEqual(rs.fmt(12345.67, "USD"), "$12,345.67")
        self.assertEqual(rs.fmt(-1500, "USD", 0), "-$1,500")


if __name__ == "__main__":
    unittest.main()
