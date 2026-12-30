#!/usr/bin/env python3
"""Tests for cap_table.py: python3 test_cap_table.py

Part 1 pins the existing priced-round behaviour (characterization). Part 2 covers the
instrument calculators (SAFE pre and post money, convertible note, option pool sizing,
anti-dilution) against hand-computed values.
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cap_table  # noqa: E402


def run_cli(args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = cap_table.main(args)
        except SystemExit as exc:  # argparse errors
            code = exc.code
    return code, out.getvalue(), err.getvalue()


def write_json(obj):
    fd, path = tempfile.mkstemp(suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)
    return path


class PricedRoundCharacterization(unittest.TestCase):
    """Behaviour that existed before the instrument calculators; must not change."""

    def test_self_test_passes(self):
        code, out, _ = run_cli(["--self-test"])
        self.assertEqual(code, 0)
        self.assertNotIn("FAIL", out)

    def test_example_prices_and_checks(self):
        res = cap_table.build(cap_table.EXAMPLE_CONFIG, "exclude", None)
        prices = [round(r["price_per_share"], 6) for r in res["rounds"]]
        self.assertEqual(prices, [0.487805, 0.83252, 2.623127])
        self.assertTrue(res["all_checks_pass"])
        first_exit = [round(x["proceeds"], 2) for x in res["exits"][0]["rows"]]
        self.assertEqual(first_exit, [14812952.8, 14812952.8, 740647.64, 3795819.15, 8896451.14, 16941176.47])

    def test_pool_shuffle_hits_target(self):
        for r in cap_table.build(cap_table.EXAMPLE_CONFIG, "exclude", None)["rounds"]:
            pool = [x for x in r["rows"] if x["class"] == "pool"][0]["pct"]
            self.assertAlmostEqual(pool, r["pool_target_post_pct"], places=9)

    def test_cli_json_and_text(self):
        path = write_json(cap_table.EXAMPLE_CONFIG)
        try:
            code, out, _ = run_cli(["--config", path, "--json"])
            self.assertEqual(code, 0)
            self.assertTrue(json.loads(out)["all_checks_pass"])
            code, out, _ = run_cli(["--config", path, "--pool-at-exit", "granted"])
            self.assertEqual(code, 0)
            self.assertIn("ALL CHECKS: PASS", out)
            code, out, _ = run_cli(["--config", path, "--csv"])
            self.assertEqual(code, 0)
            self.assertTrue(out.startswith("round,holder,class"))
        finally:
            os.remove(path)

    def test_bad_config_exit_2(self):
        path = write_json({"shareholders": [], "rounds": []})
        try:
            code, _, err = run_cli(["--config", path])
            self.assertEqual(code, 2)
            self.assertIn("shareholders", err)
        finally:
            os.remove(path)

    def test_unreachable_pool_target_rejected(self):
        cfg = {"shareholders": [{"name": "F", "shares": 1000}],
               "rounds": [{"pre_money": 100, "investment": 900, "pool_target_post_pct": 0.5}]}
        with self.assertRaises(cap_table.ConfigError):
            cap_table.build(cfg, "exclude", None)


class SafeConversion(unittest.TestCase):
    def test_single_post_money_safe(self):
        r = cap_table.convert_safes(10000000, [{"name": "S1", "kind": "post", "investment": 1000000, "cap": 10000000}])
        s = r["safes"][0]
        self.assertAlmostEqual(r["company_capitalization"], 10000000 / 0.9, places=4)
        self.assertAlmostEqual(s["cap_price"], 0.9, places=9)
        self.assertAlmostEqual(s["shares"], 1000000 / 0.9, places=4)
        self.assertAlmostEqual(s["ownership_at_cap"], 0.10, places=12)
        self.assertAlmostEqual(s["shares"] / r["company_capitalization"], 0.10, places=12)

    def test_stacked_post_money_safes(self):
        r = cap_table.convert_safes(10000000, [
            {"name": "S1", "kind": "post", "investment": 1000000, "cap": 10000000},
            {"name": "S2", "kind": "post", "investment": 500000, "cap": 5000000}])
        self.assertAlmostEqual(r["company_capitalization"], 12500000, places=4)
        a, b = r["safes"]
        self.assertAlmostEqual(a["cap_price"], 0.8, places=9)
        self.assertAlmostEqual(b["cap_price"], 0.4, places=9)
        self.assertAlmostEqual(a["shares"], 1250000, places=4)
        self.assertAlmostEqual(b["shares"], 1250000, places=4)
        self.assertTrue(r["checks_pass"])

    def test_post_money_discount_wins(self):
        r = cap_table.convert_safes(10000000, [
            {"name": "S1", "kind": "post", "investment": 1000000, "cap": 10000000, "discount": 0.2},
            {"name": "S2", "kind": "post", "investment": 500000, "cap": 5000000}], round_price=0.7)
        a, b = r["safes"]
        self.assertAlmostEqual(a["discount_price"], 0.56, places=9)
        self.assertAlmostEqual(a["conversion_price"], 0.56, places=9)
        self.assertEqual(a["price_basis"], "discount")
        self.assertAlmostEqual(a["shares"], 1000000 / 0.56, places=4)
        self.assertEqual(b["price_basis"], "cap")

    def test_pre_money_safe_cap_and_discount(self):
        r = cap_table.convert_safes(9000000, [
            {"name": "P", "kind": "pre", "investment": 500000, "cap": 4500000, "discount": 0.2}], round_price=1.0)
        s = r["safes"][0]
        self.assertAlmostEqual(s["cap_price"], 0.5, places=9)
        self.assertAlmostEqual(s["conversion_price"], 0.5, places=9)
        self.assertAlmostEqual(s["shares"], 1000000, places=4)
        low = cap_table.convert_safes(9000000, [
            {"name": "P", "kind": "pre", "investment": 500000, "cap": 4500000, "discount": 0.2}], round_price=0.4)
        self.assertAlmostEqual(low["safes"][0]["conversion_price"], 0.32, places=9)
        self.assertAlmostEqual(low["safes"][0]["shares"], 1562500, places=4)

    def test_pre_money_safe_custom_denominator(self):
        r = cap_table.convert_safes(9000000, [{"kind": "pre", "investment": 500000, "cap": 4500000,
                                               "cap_denominator": 10000000}], round_price=1.0)
        self.assertAlmostEqual(r["safes"][0]["cap_price"], 0.45, places=9)

    def test_uncapped_safe_needs_round_price(self):
        with self.assertRaises(cap_table.ConfigError):
            cap_table.convert_safes(1000000, [{"kind": "post", "investment": 100000, "discount": 0.2}])
        r = cap_table.convert_safes(1000000, [{"kind": "post", "investment": 100000, "discount": 0.2}], round_price=2.0)
        self.assertAlmostEqual(r["safes"][0]["conversion_price"], 1.6, places=9)
        self.assertTrue(any("uncapped" in w for w in r["warnings"]))

    def test_pre_money_without_round_price_warns(self):
        r = cap_table.convert_safes(9000000, [{"kind": "pre", "investment": 500000, "cap": 4500000}])
        self.assertAlmostEqual(r["safes"][0]["shares"], 1000000, places=4)
        self.assertTrue(any("round price" in w for w in r["warnings"]))

    def test_invalid_safe_inputs(self):
        bad = [
            [{"kind": "post", "investment": 1, "cap": 0}],
            [{"kind": "post", "investment": -1, "cap": 10}],
            [{"kind": "post", "investment": 1, "cap": 10, "discount": 1.0}],
            [{"kind": "mezzanine", "investment": 1, "cap": 10}],
            [{"kind": "post", "investment": 6, "cap": 10}, {"kind": "post", "investment": 5, "cap": 10}],
        ]
        for safes in bad:
            with self.assertRaises(cap_table.ConfigError, msg=str(safes)):
                cap_table.convert_safes(1000, safes, round_price=1.0)


class NoteConversion(unittest.TestCase):
    def test_simple_interest_cap_wins(self):
        r = cap_table.convert_note(principal=100000, annual_rate=0.08, days=365, cap=5000000,
                                   cap_denominator=5000000, round_price=2.0, discount=0.2)
        self.assertAlmostEqual(r["interest"], 8000, places=6)
        self.assertAlmostEqual(r["conversion_balance"], 108000, places=6)
        self.assertAlmostEqual(r["cap_price"], 1.0, places=9)
        self.assertAlmostEqual(r["discount_price"], 1.6, places=9)
        self.assertEqual(r["price_basis"], "cap")
        self.assertAlmostEqual(r["shares"], 108000, places=6)

    def test_compounding_modes(self):
        m = cap_table.convert_note(principal=100000, annual_rate=0.08, days=365, compounding="monthly",
                                   round_price=1.0)
        self.assertAlmostEqual(m["conversion_balance"], 100000 * (1 + 0.08 / 12) ** 12, places=6)
        a = cap_table.convert_note(principal=100000, annual_rate=0.08, days=730, compounding="annual",
                                   round_price=1.0)
        self.assertAlmostEqual(a["conversion_balance"], 116640, places=6)

    def test_interest_paid_in_cash(self):
        r = cap_table.convert_note(principal=100000, annual_rate=0.08, days=365, round_price=1.0,
                                   interest_converts=False)
        self.assertAlmostEqual(r["shares"], 100000, places=6)
        self.assertAlmostEqual(r["interest_not_converted"], 8000, places=6)

    def test_note_needs_some_price(self):
        with self.assertRaises(cap_table.ConfigError):
            cap_table.convert_note(principal=100000, annual_rate=0.05, days=100)
        with self.assertRaises(cap_table.ConfigError):
            cap_table.convert_note(principal=100000, annual_rate=0.05, days=100, cap=1000000)


class OptionPool(unittest.TestCase):
    def test_post_basis_with_new_money(self):
        r = cap_table.pool_topup(fd_shares=10000000, existing_pool=500000, target=0.10, basis="post",
                                 new_money_shares=2000000)
        x = (0.1 * 12000000 - 500000) / 0.9
        self.assertAlmostEqual(r["topup_shares"], x, places=4)
        self.assertAlmostEqual((500000 + x) / (12000000 + x), 0.10, places=12)
        self.assertTrue(r["check_target"])

    def test_pre_basis(self):
        r = cap_table.pool_topup(fd_shares=10000000, existing_pool=500000, target=0.10, basis="pre")
        self.assertAlmostEqual(r["topup_shares"], (0.1 * 10000000 - 500000) / 0.9, places=4)

    def test_already_above_target(self):
        r = cap_table.pool_topup(fd_shares=10000000, existing_pool=2000000, target=0.10, basis="pre")
        self.assertEqual(r["topup_shares"], 0.0)

    def test_pool_from_hires(self):
        r = cap_table.pool_from_hires([{"role": "VP", "count": 2, "pct_each": 0.01},
                                       {"role": "Engineer", "count": 5, "pct_each": 0.002}], buffer=0.02)
        self.assertAlmostEqual(r["grants_pct"], 0.03, places=12)
        self.assertAlmostEqual(r["target_pct"], 0.05, places=12)

    def test_invalid_pool(self):
        with self.assertRaises(cap_table.ConfigError):
            cap_table.pool_topup(fd_shares=100, existing_pool=0, target=1.0)
        with self.assertRaises(cap_table.ConfigError):
            cap_table.pool_topup(fd_shares=100, existing_pool=0, target=0.1, basis="sideways")
        with self.assertRaises(cap_table.ConfigError):
            cap_table.pool_from_hires([{"count": 50, "pct_each": 0.03}])


class AntiDilution(unittest.TestCase):
    def test_broad_based_weighted_average(self):
        r = cap_table.anti_dilution("broad", old_price=1.0, new_price=0.5, new_shares=2000000,
                                    a_shares=10000000, preferred_shares=3000000)
        self.assertAlmostEqual(r["new_conversion_price"], 11.0 / 12.0, places=9)
        self.assertAlmostEqual(r["conversion_shares"], 3000000 * 12.0 / 11.0, places=4)
        self.assertAlmostEqual(r["extra_shares"], 3000000 * 12.0 / 11.0 - 3000000, places=4)

    def test_full_ratchet(self):
        r = cap_table.anti_dilution("full_ratchet", old_price=1.0, new_price=0.5, new_shares=2000000,
                                    preferred_shares=3000000)
        self.assertAlmostEqual(r["new_conversion_price"], 0.5, places=12)
        self.assertAlmostEqual(r["extra_shares"], 3000000, places=6)
        self.assertTrue(any("ratchet" in w for w in r["warnings"]))

    def test_no_down_round_no_adjustment(self):
        r = cap_table.anti_dilution("broad", old_price=1.0, new_price=1.2, new_shares=100, a_shares=1000)
        self.assertAlmostEqual(r["new_conversion_price"], 1.0, places=12)
        self.assertFalse(r["adjusted"])

    def test_narrow_needs_a_shares(self):
        with self.assertRaises(cap_table.ConfigError):
            cap_table.anti_dilution("narrow", old_price=1.0, new_price=0.5, new_shares=10)
        with self.assertRaises(cap_table.ConfigError):
            cap_table.anti_dilution("sideways", old_price=1.0, new_price=0.5, new_shares=10, a_shares=10)


class InstrumentCli(unittest.TestCase):
    def test_example_round_trip(self):
        code, out, _ = run_cli(["--instrument-example"])
        self.assertEqual(code, 0)
        path = write_json(json.loads(out))
        try:
            code, out, _ = run_cli(["--instrument", path, "--json"])
            self.assertEqual(code, 0)
            res = json.loads(out)
            self.assertEqual({r["calc"] for r in res["results"]},
                             {"safe", "note", "pool", "pool_hires", "anti_dilution"})
            self.assertIn("not legal advice", res["reliance"])
            code, out, _ = run_cli(["--instrument", path])
            self.assertEqual(code, 0)
            self.assertIn("SAFE", out)
        finally:
            os.remove(path)

    def test_unknown_calc_exit_2(self):
        path = write_json([{"calc": "warrant"}])
        try:
            code, _, err = run_cli(["--instrument", path])
            self.assertEqual(code, 2)
            self.assertIn("calc", err)
        finally:
            os.remove(path)

    def test_currency_label_in_text(self):
        path = write_json({"currency": "TRY", "items": [
            {"calc": "note", "principal": 1000000, "annual_rate": 0.3, "days": 365, "round_price": 10.0}]})
        try:
            code, out, _ = run_cli(["--instrument", path])
            self.assertEqual(code, 0)
            self.assertIn("TRY", out)
        finally:
            os.remove(path)


if __name__ == "__main__":
    unittest.main()
