#!/usr/bin/env python3
"""Tests for max_cac.py. Run: python3 test_max_cac.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "max_cac.py")


def run(*args):
    return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=30)


def run_json(*args):
    r = run(*args, "--json")
    if r.returncode != 0:
        raise AssertionError("exit %s: %s" % (r.returncode, r.stderr))
    return json.loads(r.stdout)


class MaxCacFormula(unittest.TestCase):
    def test_contribution_times_purchases(self):
        out = run_json("--contribution", "120", "--purchases", "2.5", "--currency", "TRY")
        self.assertEqual(out["schema"], "growth-strategy/max-cac/1")
        self.assertEqual(out["currency"], "TRY")
        self.assertAlmostEqual(out["max_cac"], 300.0)
        self.assertAlmostEqual(out["contribution"], 120.0)

    def test_price_with_kdv_included_is_netted(self):
        # 240 TRY incl. 20% KDV -> net 200, minus cost 80 -> contribution 120, x 2 purchases = 240
        out = run_json("--price", "240", "--tax-rate", "0.20", "--price-includes-tax",
                       "--variable-cost", "80", "--purchases", "2", "--currency", "TRY")
        self.assertAlmostEqual(out["net_price"], 200.0)
        self.assertAlmostEqual(out["tax_collected"], 40.0)
        self.assertAlmostEqual(out["contribution"], 120.0)
        self.assertAlmostEqual(out["max_cac"], 240.0)

    def test_price_tax_excluded_usd(self):
        out = run_json("--price", "50", "--variable-cost", "20", "--purchases", "3", "--currency", "USD")
        self.assertAlmostEqual(out["net_price"], 50.0)
        self.assertAlmostEqual(out["tax_collected"], 0.0)
        self.assertAlmostEqual(out["max_cac"], 90.0)

    def test_simulated_source_is_labelled_upper_bound(self):
        out = run_json("--contribution", "10", "--purchases", "4", "--currency", "USD",
                       "--purchases-source", "simulated")
        self.assertEqual(out["purchases_source"], "simulated")
        self.assertIn("upper bound", out["label"])

    def test_channels_within_and_over(self):
        out = run_json("--contribution", "100", "--purchases", "1", "--currency", "USD",
                       "--channel", "search=60", "--channel", "creators=140")
        by = {c["name"]: c for c in out["channels"]}
        self.assertEqual(by["search"]["verdict"], "within")
        self.assertAlmostEqual(by["search"]["headroom"], 40.0)
        self.assertEqual(by["creators"]["verdict"], "over")
        self.assertAlmostEqual(by["creators"]["headroom"], -40.0)


class NumbersJsonInput(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd, "w") as fh:
            json.dump({"schema": "launch-unit-economics/1", "currency": "TRY",
                       "unit": {"net_price": 200, "variable_cost": 80, "contribution": 120}}, fh)

    def tearDown(self):
        os.unlink(self.path)

    def test_reads_contribution_and_currency(self):
        out = run_json("--numbers", self.path, "--purchases", "1.5")
        self.assertEqual(out["currency"], "TRY")
        self.assertAlmostEqual(out["max_cac"], 180.0)

    def test_currency_conflict_rejected(self):
        r = run("--numbers", self.path, "--purchases", "1", "--currency", "USD")
        self.assertEqual(r.returncode, 2)
        self.assertIn("currency", r.stderr)


class Formatting(unittest.TestCase):
    def test_nan_and_inf_are_bad_input(self):
        for args in (("--contribution", "nan", "--purchases", "2"), ("--contribution", "50", "--purchases", "inf"),
                     ("--contribution", "-inf", "--purchases", "2")):
            r = run(*args, "--purchases-source", "assumed", "--currency", "USD", "--json")
            self.assertEqual(r.returncode, 2, (args, r.stdout))

    def test_try_format(self):
        r = run("--contribution", "6172.835", "--purchases", "2", "--currency", "TRY")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("₺12.345,67", r.stdout)

    def test_usd_format(self):
        r = run("--contribution", "6172.835", "--purchases", "2", "--currency", "USD")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("$12,345.67", r.stdout)


class BadInput(unittest.TestCase):
    def test_missing_currency(self):
        self.assertEqual(run("--contribution", "10", "--purchases", "1").returncode, 2)

    def test_non_positive_contribution(self):
        r = run("--contribution", "0", "--purchases", "1", "--currency", "USD")
        self.assertEqual(r.returncode, 2)
        self.assertIn("contribution", r.stderr)

    def test_price_below_cost(self):
        r = run("--price", "10", "--variable-cost", "12", "--purchases", "1", "--currency", "USD")
        self.assertEqual(r.returncode, 2)

    def test_non_positive_purchases(self):
        self.assertEqual(run("--contribution", "10", "--purchases", "0", "--currency", "USD").returncode, 2)

    def test_bad_tax_rate(self):
        r = run("--price", "10", "--tax-rate", "1.5", "--variable-cost", "1", "--purchases", "1",
                "--currency", "TRY")
        self.assertEqual(r.returncode, 2)

    def test_bad_channel(self):
        r = run("--contribution", "10", "--purchases", "1", "--currency", "USD", "--channel", "search")
        self.assertEqual(r.returncode, 2)

    def test_contribution_and_price_both_rejected(self):
        r = run("--contribution", "10", "--price", "20", "--variable-cost", "5", "--purchases", "1",
                "--currency", "USD")
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
