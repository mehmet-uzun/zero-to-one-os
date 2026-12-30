#!/usr/bin/env python3
"""Tests for money.py: currency, tax defaults, net price, fx, formatting.

Run: python3 test_money.py
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import money  # noqa: E402


class Currency(unittest.TestCase):
    def test_auto_picks_try_for_turkey_and_usd_elsewhere(self):
        self.assertEqual(money.resolve_currency("auto", "TR"), "TRY")
        self.assertEqual(money.resolve_currency("auto", "US"), "USD")
        self.assertEqual(money.resolve_currency("auto", "GB"), "USD")
        self.assertEqual(money.resolve_currency("try", None), "TRY")

    def test_unsupported_currency_is_refused(self):
        with self.assertRaises(money.MoneyError):
            money.resolve_currency("EUR", "DE")
        with self.assertRaises(money.MoneyError):
            money.resolve_currency("auto", None)


class TaxDefaults(unittest.TestCase):
    def test_try_b2c_is_kdv_20_included(self):
        t = money.resolve_tax(None, "TRY", "TR", "B2C")
        self.assertEqual(t["kind"], "KDV")
        self.assertEqual(t["rate"], 0.20)
        self.assertTrue(t["price_includes_tax"])
        self.assertTrue(t["as_of"])
        self.assertIn("confirm", t["note"].lower())

    def test_try_b2b_is_kdv_excluded(self):
        t = money.resolve_tax(None, "TRY", "TR", "B2B")
        self.assertFalse(t["price_includes_tax"])

    def test_try_reduced_rate_is_kept(self):
        t = money.resolve_tax({"rate": 0.10}, "TRY", "TR", "B2C")
        self.assertEqual(t["rate"], 0.10)
        self.assertEqual(t["kind"], "KDV")

    def test_us_sales_tax_zero_excluded(self):
        t = money.resolve_tax(None, "USD", "US", "B2C")
        self.assertEqual(t["kind"], "sales_tax")
        self.assertEqual(t["rate"], 0.0)
        self.assertFalse(t["price_includes_tax"])

    def test_uk_vat_needs_user_rate(self):
        with self.assertRaises(money.MoneyError):
            money.resolve_tax(None, "USD", "GB", "B2C")
        t = money.resolve_tax({"rate": 0.20}, "USD", "UK", "B2C")
        self.assertEqual(t["kind"], "VAT")
        self.assertTrue(t["price_includes_tax"])
        t = money.resolve_tax({"rate": 0.20}, "USD", "GB", "B2B")
        self.assertFalse(t["price_includes_tax"])

    def test_bad_rate_or_kind_is_refused(self):
        with self.assertRaises(money.MoneyError):
            money.resolve_tax({"rate": 1.5}, "TRY", "TR", "B2C")
        with self.assertRaises(money.MoneyError):
            money.resolve_tax({"kind": "GST"}, "TRY", "TR", "B2C")
        with self.assertRaises(money.MoneyError):
            money.resolve_tax(None, "TRY", "TR", "B2X")


class NetPrice(unittest.TestCase):
    def test_included_tax_is_backed_out(self):
        tax = {"kind": "KDV", "rate": 0.20, "price_includes_tax": True}
        self.assertAlmostEqual(money.net_from_price(120, tax), 100.0)
        self.assertAlmostEqual(money.gross_from_net(100, tax), 120.0)

    def test_excluded_tax_leaves_price(self):
        tax = {"kind": "VAT", "rate": 0.20, "price_includes_tax": False}
        self.assertAlmostEqual(money.net_from_price(10, tax), 10.0)
        self.assertAlmostEqual(money.gross_from_net(10, tax), 12.0)


class Fx(unittest.TestCase):
    FX = {"USD_TRY": 40.0, "as_of": "2026-10-01", "source": "test"}

    def test_convert_both_directions(self):
        self.assertAlmostEqual(money.convert(2, "USD", "TRY", self.FX), 80.0)
        self.assertAlmostEqual(money.convert(80, "TRY", "USD", self.FX), 2.0)
        self.assertAlmostEqual(money.convert(5, "TRY", "TRY", None), 5.0)

    def test_missing_fx_is_refused(self):
        with self.assertRaises(money.MoneyError):
            money.convert(1, "USD", "TRY", None)
        with self.assertRaises(money.MoneyError):
            money.convert(1, "USD", "TRY", {"USD_TRY": 0})


class Format(unittest.TestCase):
    def test_try_and_usd_formats(self):
        self.assertEqual(money.fmt(12345.67, "TRY"), "₺12.345,67")
        self.assertEqual(money.fmt(12345.67, "USD"), "$12,345.67")
        self.assertEqual(money.fmt(-1500, "TRY", 0), "-₺1.500")
        self.assertEqual(money.fmt(-0.5, "USD"), "-$0.50")


class Cli(unittest.TestCase):
    def test_tax_subcommand_json(self):
        import io
        import json
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = money.main(["tax", "--currency", "auto", "--market", "TR", "--json"])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(buf.getvalue())["kind"], "KDV")

    def test_bad_input_exit_2(self):
        import io
        from contextlib import redirect_stderr
        with redirect_stderr(io.StringIO()):
            rc = money.main(["fmt", "10", "EUR"])
        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
