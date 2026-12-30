#!/usr/bin/env python3
"""Tests for review_checks.py: python3 test_review_checks.py"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import review_checks as rc  # noqa: E402


def run_cli(args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = rc.main(args)
        except SystemExit as exc:
            code = exc.code
    return code, out.getvalue(), err.getvalue()


def codes(flags):
    return {f["code"] for f in flags}


class Checklist(unittest.TestCase):
    def test_has_46_unique_items_in_7_categories(self):
        ids = [i["id"] for i in rc.CHECKLIST]
        self.assertEqual(len(ids), 46)
        self.assertEqual(len(set(ids)), 46)
        self.assertEqual(len({i["category"] for i in rc.CHECKLIST}), 7)

    def test_score_and_band(self):
        profile = {"stage": "seed", "geography": "US", "sector": "saas", "traits": [], "format": "spreadsheet"}
        statuses = {i: "pass" for i in rc.applicable_ids(profile)}
        r = rc.score_checklist(statuses, profile)
        self.assertEqual(r["score_pct"], 100.0)
        self.assertEqual(r["band"], "strong")
        self.assertTrue(r["complete"])
        some = sorted(statuses)[:4]
        for k in some:
            statuses[k] = "fail"
        r = rc.score_checklist(statuses, profile)
        n = len(statuses)
        self.assertAlmostEqual(r["score_pct"], round((n - 4) / n * 100, 1))

    def test_warn_counts_half(self):
        profile = {"stage": "pre-seed", "geography": "US", "sector": "saas", "traits": [], "format": "spreadsheet"}
        ids = rc.applicable_ids(profile)
        statuses = {i: "warn" for i in ids}
        r = rc.score_checklist(statuses, profile)
        self.assertEqual(r["score_pct"], 50.0)
        self.assertEqual(r["band"], "needs work")

    def test_gates_force_not_applicable(self):
        us = {"stage": "pre-seed", "geography": "US", "sector": "saas", "traits": [], "format": "spreadsheet"}
        tr = dict(us, geography="TR")
        self.assertNotIn("C30", rc.applicable_ids(us))
        self.assertIn("C30", rc.applicable_ids(tr))
        self.assertIn("C32", rc.applicable_ids(tr))
        self.assertNotIn("R17", rc.applicable_ids(us))  # seed+ only
        self.assertIn("R17", rc.applicable_ids(dict(us, stage="series-a")))
        self.assertNotIn("S01", rc.applicable_ids(dict(us, format="deck")))
        self.assertIn("X39", rc.applicable_ids(dict(us, sector="marketplace")))
        self.assertIn("C28", rc.applicable_ids(dict(us, traits=["multi-currency"])))
        r = rc.score_checklist({"C30": "fail"}, us)
        self.assertEqual(r["items"]["C30"], "na")
        self.assertIn("C30", r["gated_overrides"])

    def test_unassessed_reported(self):
        profile = {"stage": "seed", "geography": "US", "sector": "saas", "traits": [], "format": "spreadsheet"}
        r = rc.score_checklist({"S01": "pass"}, profile)
        self.assertFalse(r["complete"])
        self.assertIn("S02", r["unassessed"])

    def test_invalid_status_and_id(self):
        with self.assertRaises(rc.InputError):
            rc.score_checklist({"S01": "great"}, {})
        with self.assertRaises(rc.InputError):
            rc.score_checklist({"Z99": "pass"}, {})


class DataSufficiency(unittest.TestCase):
    def test_complete_saas(self):
        f = {"cash": 1, "monthly_net_burn": 1, "gross_margin": 0.7, "mrr": 1, "growth_rate_monthly": 0.05, "cac": 1}
        r = rc.data_sufficiency(f, "saas")
        self.assertEqual(r["missing"], [])
        self.assertEqual(r["gate"], "quantitative")

    def test_three_missing_triggers_gate(self):
        r = rc.data_sufficiency({"cash": 1, "monthly_net_burn": 1, "gross_margin": 0.7}, "saas")
        self.assertEqual(sorted(r["missing"]), ["cac", "growth_rate_monthly", "mrr"])
        self.assertEqual(r["gate"], "insufficient")
        self.assertIn("do not estimate", r["action"].lower())

    def test_alternatives(self):
        r = rc.data_sufficiency({"cash": 1, "monthly_net_burn": 1, "gross_margin": 0.4, "take_rate": 0.1,
                                 "growth_rate_monthly": 0.1}, "marketplace")
        self.assertEqual(r["missing"], [])
        r = rc.data_sufficiency({"cash": 1, "monthly_net_burn": 1, "gross_margin": 0.4,
                                 "subscribers": 100, "growth_rate_monthly": 0.1, "cac": 3}, "consumer-subscription")
        self.assertEqual(r["missing"], [])

    def test_unknown_model(self):
        with self.assertRaises(rc.InputError):
            rc.data_sufficiency({}, "crypto-magic")


class Implausibility(unittest.TestCase):
    def test_clean_inputs_no_flags(self):
        f = {"cash": 2000000, "monthly_net_burn": 120000, "gross_margin": 0.75, "mrr": 40000,
             "growth_rate_monthly": 0.06, "customers": 80, "arpu_monthly": 500, "grr": 0.9,
             "monthly_expenses_extracted": 150000}
        self.assertEqual(rc.implausibility(f, "seed", "USD", headcount=8), [])

    def test_each_flag(self):
        self.assertIn("ARPU_ABOVE_MRR", codes(rc.implausibility({"mrr": 10000, "arpu_monthly": 10000,
                                                                 "customers": 20}, "seed", "USD")))
        self.assertIn("GROWTH_TOO_HIGH", codes(rc.implausibility({"growth_rate_monthly": 0.6}, "seed", "USD")))
        self.assertIn("GROWTH_ZERO_PLACEHOLDER", codes(rc.implausibility(
            {"growth_rate_monthly": 0.0, "mrr": 5000, "customers": 10}, "seed", "USD")))
        self.assertIn("BURN_VS_REVENUE", codes(rc.implausibility({"monthly_net_burn": 600000, "mrr": 20000},
                                                                 "series-a", "USD")))
        self.assertNotIn("BURN_VS_REVENUE", codes(rc.implausibility({"monthly_net_burn": 600000, "mrr": 20000},
                                                                    "pre-seed", "USD")))
        self.assertIn("GRR_ABOVE_ONE", codes(rc.implausibility({"grr": 1.1}, "seed", "USD")))
        self.assertIn("BURN_MULTIPLE_EXTREME", codes(rc.implausibility(
            {"monthly_net_burn": 200000, "mrr": 50000, "growth_rate_monthly": 0.02}, "seed", "USD")))
        self.assertIn("EXPENSE_COVERAGE_LOW", codes(rc.implausibility(
            {"monthly_net_burn": 100000, "mrr": 20000, "monthly_expenses_extracted": 40000}, "seed", "USD", headcount=5)))
        self.assertIn("CASH_ZERO", codes(rc.implausibility({"cash": 0}, "seed", "USD")))
        self.assertIn("PERCENT_AS_WHOLE_NUMBER", codes(rc.implausibility({"gross_margin": 72}, "seed", "USD")))
        self.assertIn("SCALE_SUSPECT", codes(rc.implausibility({"monthly_net_burn": 80, "cash": 4000},
                                                               "seed", "USD", headcount=6)))

    def test_scale_threshold_by_currency(self):
        # 20,000 a month for six people is plausible in USD terms only if it were thousands; in TRY it is too low.
        self.assertIn("SCALE_SUSPECT", codes(rc.implausibility({"monthly_net_burn": 20000}, "seed", "TRY", headcount=6)))
        self.assertNotIn("SCALE_SUSPECT", codes(rc.implausibility({"monthly_net_burn": 20000}, "seed", "USD", headcount=6)))

    def test_markup_conversion(self):
        self.assertAlmostEqual(rc.markup_to_margin(0.30), 0.30 / 1.30)


class Cli(unittest.TestCase):
    def test_example_round_trip(self):
        code, out, _ = run_cli(["--example"])
        self.assertEqual(code, 0)
        fd, path = tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd, "w") as fh:
            fh.write(out)
        try:
            code, out, _ = run_cli(["--input", path, "--json"])
            self.assertEqual(code, 0)
            res = json.loads(out)
            for key in ("data_sufficiency", "flags", "checklist", "currency"):
                self.assertIn(key, res)
            code, out, _ = run_cli(["--input", path])
            self.assertEqual(code, 0)
            self.assertIn("Data sufficiency", out)
        finally:
            os.remove(path)

    def test_bad_input_exit_2(self):
        fd, path = tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd, "w") as fh:
            json.dump({"currency": "EUR", "figures": {}}, fh)
        try:
            code, _, err = run_cli(["--input", path])
            self.assertEqual(code, 2)
            self.assertIn("currency", err)
        finally:
            os.remove(path)


if __name__ == "__main__":
    unittest.main()
