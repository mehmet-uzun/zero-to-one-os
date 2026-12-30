#!/usr/bin/env python3
"""Tests for unit_economics.py (launch-unit-economics/1 schema).

Run: python3 test_unit_economics.py
"""
import copy
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import unit_economics as ue  # noqa: E402

ASSETS = os.path.join(os.path.dirname(HERE), "assets")

TOP_KEYS = {"schema", "currency", "tax", "fx", "unit", "fixed_monthly", "startup_cost",
            "break_even_units_per_day", "days_per_month", "monthly", "year1_profit",
            "year1_after_startup", "cash_needed", "payback_months", "sensitivity",
            "red_flags", "inputs"}
UNIT_KEYS = {"gross_price", "net_price", "variable_cost", "contribution", "margin", "tax_collected"}
MONTH_KEYS = {"month", "units", "revenue_net", "contribution", "fixed", "profit", "cumulative"}


def base(**overrides):
    """TRY, KDV 20% included, net price 100, variable 40, 50 a day, 30 days."""
    s = {
        "business": "Acme test", "unit": "cup",
        "currency": "TRY", "market": "TR", "segment": "B2C",
        "price": 120,
        "variable": [{"label": "beans", "cost": 40, "source": "quote"}],
        "fixed_monthly": [{"label": "rent", "cost": 30000, "source": "quote"}],
        "startup": [{"label": "fit-out", "cost": 100000, "source": "quote"}],
        "days_per_month": 30,
        "plan_per_day": 50,
    }
    s.update(overrides)
    return s


def run(spec):
    return ue.build(spec)


class Schema(unittest.TestCase):
    def test_keys_match_contract_exactly(self):
        r = run(base())
        self.assertEqual(set(r), TOP_KEYS)
        self.assertEqual(r["schema"], "launch-unit-economics/1")
        self.assertEqual(set(r["unit"]), UNIT_KEYS)
        self.assertEqual(len(r["monthly"]), 12)
        for m in r["monthly"]:
            self.assertEqual(set(m), MONTH_KEYS)
        for row in r["sensitivity"]:
            self.assertEqual(set(row), {"case", "year1_after_startup"})
        self.assertIsInstance(r["red_flags"], list)
        json.dumps(r)  # serialisable, no inf or nan objects


class TryKdvB2C(unittest.TestCase):
    def test_kdv_included_price_is_split(self):
        r = run(base())
        u = r["unit"]
        self.assertEqual(r["currency"], "TRY")
        self.assertEqual(r["tax"]["kind"], "KDV")
        self.assertAlmostEqual(u["gross_price"], 120.0)
        self.assertAlmostEqual(u["net_price"], 100.0)
        self.assertAlmostEqual(u["tax_collected"], 20.0)
        self.assertAlmostEqual(u["variable_cost"], 40.0)
        self.assertAlmostEqual(u["contribution"], 60.0)
        self.assertAlmostEqual(u["margin"], 0.6)

    def test_twelve_month_loop(self):
        r = run(base())
        m1 = r["monthly"][0]
        self.assertAlmostEqual(m1["units"], 1500)
        self.assertAlmostEqual(m1["revenue_net"], 150000)
        self.assertAlmostEqual(m1["contribution"], 90000)
        self.assertAlmostEqual(m1["profit"], 60000)
        self.assertAlmostEqual(m1["cumulative"], -40000)
        self.assertAlmostEqual(r["year1_profit"], 720000)
        self.assertAlmostEqual(r["year1_after_startup"], 620000)
        self.assertAlmostEqual(r["cash_needed"], 100000)
        self.assertEqual(r["payback_months"], 2)
        self.assertAlmostEqual(r["break_even_units_per_day"], 30000 / (60 * 30), places=4)
        self.assertAlmostEqual(r["startup_cost"], 100000)
        self.assertAlmostEqual(r["fixed_monthly"], 30000)

    def test_cost_including_kdv_is_deducted(self):
        s = base(variable=[{"label": "beans", "cost": 48, "cost_includes_tax": True, "source": "quote"}])
        self.assertAlmostEqual(run(s)["unit"]["variable_cost"], 40.0)

    def test_nonstandard_kdv_rate_is_flagged(self):
        r = run(base(tax={"rate": 0.18}))
        self.assertTrue(any("KDV" in f for f in r["red_flags"]))


class UsdUs(unittest.TestCase):
    def test_sales_tax_zero_excluded(self):
        s = base(currency="USD", market="US", price=5,
                 variable=[{"label": "beans", "cost": 2, "source": "quote"}],
                 fixed_monthly=[{"label": "rent", "cost": 2000, "source": "quote"}],
                 startup=[{"label": "cart", "cost": 5000, "source": "quote"}])
        r = run(s)
        self.assertEqual(r["currency"], "USD")
        self.assertEqual(r["tax"]["kind"], "sales_tax")
        self.assertEqual(r["tax"]["rate"], 0.0)
        self.assertAlmostEqual(r["unit"]["net_price"], 5.0)
        self.assertAlmostEqual(r["unit"]["gross_price"], 5.0)
        self.assertAlmostEqual(r["unit"]["tax_collected"], 0.0)
        self.assertAlmostEqual(r["unit"]["contribution"], 3.0)


class UsdUk(unittest.TestCase):
    def spec(self, segment="B2C"):
        return base(currency="USD", market="GB", segment=segment, price=6,
                    tax={"rate": 0.20},
                    variable=[{"label": "beans", "cost": 2, "source": "quote"}],
                    fixed_monthly=[{"label": "rent", "cost": 2000, "source": "quote"}],
                    startup=[{"label": "cart", "cost": 5000, "source": "quote"}])

    def test_vat_020_b2c_included(self):
        r = run(self.spec())
        self.assertEqual(r["tax"]["kind"], "VAT")
        self.assertAlmostEqual(r["unit"]["net_price"], 5.0)
        self.assertAlmostEqual(r["unit"]["tax_collected"], 1.0)
        self.assertAlmostEqual(r["unit"]["contribution"], 3.0)

    def test_vat_b2b_excluded(self):
        r = run(self.spec("B2B"))
        self.assertAlmostEqual(r["unit"]["net_price"], 6.0)
        self.assertAlmostEqual(r["unit"]["gross_price"], 7.2)

    def test_vat_without_rate_is_refused(self):
        s = self.spec()
        del s["tax"]
        with self.assertRaises(ue.NumbersError):
            run(s)


class Fx(unittest.TestCase):
    def spec(self):
        return base(variable=[{"label": "imported beans", "cost": 1, "currency": "USD", "source": "quote"}],
                    fx={"USD_TRY": 40.0, "as_of": "2026-10-01", "source": "bank rate"})

    def test_usd_cost_converted_to_try(self):
        r = run(self.spec())
        self.assertAlmostEqual(r["unit"]["variable_cost"], 40.0)
        self.assertEqual(r["fx"]["USD_TRY"], 40.0)

    def test_missing_fx_is_refused(self):
        s = self.spec()
        del s["fx"]
        with self.assertRaises(ue.NumbersError):
            run(s)

    def test_fx_sensitivity_only_when_mixed(self):
        cases = [row["case"] for row in run(self.spec())["sensitivity"]]
        self.assertIn("fx +15%", cases)
        cases = [row["case"] for row in run(base())["sensitivity"]]
        self.assertNotIn("fx +15%", cases)

    def test_fx_shock_value(self):
        rows = {row["case"]: row["year1_after_startup"] for row in run(self.spec())["sensitivity"]}
        # beans 46 TRY, contribution 54, 1500 a month: (81000 - 30000) * 12 - 100000
        self.assertAlmostEqual(rows["fx +15%"], 512000)


class Payback(unittest.TestCase):
    def test_payback_null_when_not_earned_back(self):
        r = run(base(startup=[{"label": "fit-out", "cost": 10000000, "source": "quote"}]))
        self.assertIsNone(r["payback_months"])
        self.assertTrue(any("not earned back" in f for f in r["red_flags"]))

    def test_losses_deepen_cash_needed(self):
        r = run(base(fixed_monthly=[{"label": "rent", "cost": 120000, "source": "quote"}]))
        self.assertAlmostEqual(r["year1_profit"], -360000)
        self.assertAlmostEqual(r["cash_needed"], 460000)
        self.assertIsNone(r["payback_months"])


class Capacity(unittest.TestCase):
    def test_plan_above_capacity_is_capped_and_flagged(self):
        r = run(base(plan_per_day=200, capacity_per_day=150))
        self.assertAlmostEqual(r["monthly"][0]["units"], 150 * 30)
        self.assertTrue(any("capacity" in f for f in r["red_flags"]))

    def test_break_even_above_capacity_is_flagged(self):
        r = run(base(capacity_per_day=10))
        self.assertTrue(any("Break-even" in f for f in r["red_flags"]))


class Ramp(unittest.TestCase):
    def test_ramp_and_variable_days(self):
        days = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
        ramp = [10, 20, 30, 40, 50, 50, 50, 50, 50, 50, 50, 50]
        r = run(base(days_per_month=days, ramp_per_day=ramp))
        self.assertAlmostEqual(r["monthly"][0]["units"], 310)
        self.assertAlmostEqual(r["monthly"][1]["units"], 560)
        self.assertEqual(r["days_per_month"], days)

    def test_bad_ramp_or_days_refused(self):
        with self.assertRaises(ue.NumbersError):
            run(base(ramp_per_day=[1] * 11))
        with self.assertRaises(ue.NumbersError):
            run(base(days_per_month=[30] * 5))
        with self.assertRaises(ue.NumbersError):
            run(base(days_per_month=40))


class Sensitivity(unittest.TestCase):
    def test_cases_and_values(self):
        rows = {row["case"]: row["year1_after_startup"] for row in run(base())["sensitivity"]}
        self.assertEqual(list(rows), ["base", "price -10%", "volume -20%", "variable cost +15%"])
        self.assertAlmostEqual(rows["base"], 620000)
        self.assertAlmostEqual(rows["price -10%"], 440000)
        self.assertAlmostEqual(rows["volume -20%"], 404000)
        self.assertAlmostEqual(rows["variable cost +15%"], 512000)


    def test_fragile_plan_is_flagged(self):
        r = run(base(fixed_monthly=[{"label": "rent", "cost": 80000, "source": "quote"}]))
        self.assertGreater(r["year1_after_startup"], 0)
        self.assertTrue(any("volume -20%" in f for f in r["red_flags"]))


class MultiSku(unittest.TestCase):
    def test_weighted_mix(self):
        s = base(skus=[
            {"name": "espresso", "price": 96, "mix": 3, "variable": [{"label": "shot", "cost": 20, "source": "quote"}]},
            {"name": "latte", "price": 144, "mix": 1, "variable": [{"label": "shot+milk", "cost": 60, "source": "quote"}]},
        ])
        del s["price"]
        del s["variable"]
        u = run(s)["unit"]
        self.assertAlmostEqual(u["gross_price"], 108.0)
        self.assertAlmostEqual(u["net_price"], 90.0)
        self.assertAlmostEqual(u["variable_cost"], 30.0)
        self.assertAlmostEqual(u["contribution"], 60.0)

    def test_price_and_skus_together_refused(self):
        s = base(skus=[{"name": "a", "price": 10, "mix": 1}])
        with self.assertRaises(ue.NumbersError):
            run(s)

    def test_bad_mix_refused(self):
        s = base(skus=[{"name": "a", "price": 10, "mix": 0}])
        del s["price"]
        with self.assertRaises(ue.NumbersError):
            run(s)


class Refusals(unittest.TestCase):
    def test_bad_inputs_refused(self):
        for bad in (
            base(price=0),
            base(price=-5),
            base(variable=[{"label": "x", "cost": "lots"}]),
            base(variable=[{"label": "x", "cost": -1}]),
            base(capacity_per_day=0),
            base(currency="EUR"),
        ):
            with self.assertRaises(ue.NumbersError):
                run(bad)
        s = base()
        del s["price"]
        with self.assertRaises(ue.NumbersError):
            run(s)
        s = base()
        del s["plan_per_day"]
        with self.assertRaises(ue.NumbersError):
            run(s)


class Provenance(unittest.TestCase):
    def test_unlabelled_inputs_flagged(self):
        r = run(base(variable=[{"label": "beans", "cost": 40}]))
        self.assertTrue(any("source label" in f for f in r["red_flags"]))

    def test_bad_label_refused(self):
        with self.assertRaises(ue.NumbersError):
            run(base(variable=[{"label": "beans", "cost": 40, "source": "vibes"}]))

    def test_implausible_margin_flagged(self):
        r = run(base(variable=[{"label": "beans", "cost": 1, "source": "quote"}]))
        self.assertTrue(any("implausible" in f for f in r["red_flags"]))

    def test_clean_base_has_no_flags(self):
        self.assertEqual(run(base())["red_flags"], [])


class Report(unittest.TestCase):
    def test_markdown_has_tax_line_and_try_format(self):
        r = run(base())
        md = ue.report(r)
        self.assertIn("KDV", md)
        self.assertIn("₺", md)
        self.assertIn("₺720.000", md)
        self.assertNotIn("\u2014", md)

    def test_markdown_usd_format(self):
        s = base(currency="USD", market="US", price=5,
                 variable=[{"label": "beans", "cost": 2, "source": "quote"}],
                 fixed_monthly=[{"label": "rent", "cost": 2000, "source": "quote"}],
                 startup=[{"label": "cart", "cost": 5000, "source": "quote"}])
        md = ue.report(run(s))
        self.assertIn("$", md)
        self.assertIn("sales tax", md.lower())


class Cli(unittest.TestCase):
    def write(self, d, spec, name="inputs.json"):
        p = os.path.join(d, name)
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(spec, fh)
        return p

    def test_json_flag(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.write(d, base())
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = ue.main([p, "--json"])
            self.assertEqual(rc, 0)
            self.assertEqual(set(json.loads(buf.getvalue())), TOP_KEYS)

    def test_bad_input_exit_2(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.write(d, base(price=0))
            with redirect_stderr(io.StringIO()):
                self.assertEqual(ue.main([p, "--json"]), 2)
            with redirect_stderr(io.StringIO()):
                self.assertEqual(ue.main([os.path.join(d, "missing.json")]), 2)

    def test_non_object_input_with_what_if_exit_2(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "list.json")
            with open(p, "w", encoding="utf-8") as fh:
                json.dump([1, 2], fh)
            for extra in ([], ["--price", "100"], ["--volume", "0.8"]):
                with redirect_stderr(io.StringIO()):
                    self.assertEqual(ue.main([p, "--json"] + extra), 2, extra)

    def test_out_dir_writes_both_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.write(d, base())
            out = os.path.join(d, "founder", "acme")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(ue.main([p, "--out-dir", out]), 0)
            self.assertTrue(os.path.exists(os.path.join(out, "numbers.json")))
            self.assertTrue(os.path.exists(os.path.join(out, "numbers.md")))
            with redirect_stderr(io.StringIO()):
                self.assertEqual(ue.main([p, "--out-dir", out]), 2)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(ue.main([p, "--out-dir", out, "--force"]), 0)

    def test_what_if_flags(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.write(d, base())
            buf = io.StringIO()
            with redirect_stdout(buf):
                ue.main([p, "--json", "--price", "108"])
            self.assertAlmostEqual(json.loads(buf.getvalue())["unit"]["net_price"], 90.0)


class Examples(unittest.TestCase):
    def load(self, name):
        with open(os.path.join(ASSETS, name), encoding="utf-8") as fh:
            return json.load(fh)

    def test_tr_example(self):
        r = run(self.load("example.tr.json"))
        self.assertEqual(r["currency"], "TRY")
        self.assertEqual(r["tax"]["kind"], "KDV")
        self.assertIsNotNone(r["fx"])
        self.assertIn("fx +15%", [row["case"] for row in r["sensitivity"]])
        self.assertEqual(r["payback_months"], 9)
        self.assertAlmostEqual(r["year1_after_startup"], 876329.54, places=2)
        self.assertAlmostEqual(r["monthly"][0]["profit"], -9204.55, places=2)
        self.assertAlmostEqual(r["unit"]["net_price"], 109.09, places=2)

    def test_us_example(self):
        r = run(self.load("example.us.json"))
        self.assertEqual(r["currency"], "USD")
        self.assertEqual(r["tax"]["kind"], "sales_tax")
        self.assertIsNone(r["fx"])
        self.assertEqual(r["payback_months"], 7)
        self.assertAlmostEqual(r["year1_after_startup"], 61349.6, places=2)
        self.assertEqual(r["red_flags"], [])

    def test_inputs_are_not_mutated(self):
        s = self.load("example.tr.json")
        before = copy.deepcopy(s)
        run(s)
        self.assertEqual(s, before)


if __name__ == "__main__":
    unittest.main()
