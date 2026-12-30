#!/usr/bin/env python3
"""Tests for the wtp_analyzer sources, price placement, money format and cross(): python3 test_wtp_analyzer.py"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wtp_analyzer as w  # noqa: E402


def ladder(n=40):
    out = []
    for i in range(n):
        k = i / float(n - 1)
        out.append({"too_cheap": 2.5 + k, "bargain": 4.0 + k,
                    "getting_expensive": 6.0 + 1.5 * k, "too_expensive": 7.5 + 2 * k})
    return out


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = w.main(argv)
    return code, out.getvalue(), err.getvalue()


class Cross(unittest.TestCase):
    def test_tie_at_first_point(self):
        self.assertEqual(w.cross([1, 2, 3], [0.5, 0.4, 0.1], [0.5, 0.6, 0.9]), 1)

    def test_tie_at_interior_point(self):
        self.assertEqual(w.cross([1, 2, 3], [0.9, 0.5, 0.1], [0.1, 0.5, 0.9]), 2)

    def test_touch_at_last_point_is_found(self):
        # prev becomes 0 only on the last grid point; the old loop returned None here
        self.assertEqual(w.cross([1, 2, 3], [1.0, 0.5, 0.0], [0.0, 0.25, 0.0]), 3)

    def test_tied_flat_stretch_returns_its_midpoint(self):
        # both curves sit at 0 between the answers: the meeting point is the middle of the gap
        self.assertEqual(w.cross([1, 2, 3, 4, 5], [1.0, 0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0, 1.0]), 3)

    def test_interpolates_between_points(self):
        self.assertAlmostEqual(w.cross([1, 2], [1.0, 0.0], [0.0, 1.0]), 1.5)

    def test_no_crossing(self):
        self.assertIsNone(w.cross([1, 2, 3], [0.9, 0.8, 0.7], [0.1, 0.2, 0.3]))

    def test_empty_grid(self):
        self.assertIsNone(w.cross([], [], []))


class ParseAndFormat(unittest.TestCase):
    def test_parse_try_and_usd_strings(self):
        self.assertEqual(w.parse_price("₺1.250,50", "TRY"), 1250.5)
        self.assertEqual(w.parse_price("1.250 TL", "TRY"), 1250.0)
        self.assertEqual(w.parse_price("12,5", "TRY"), 12.5)
        self.assertEqual(w.parse_price("$1,250.00", "USD"), 1250.0)
        self.assertEqual(w.parse_price("1.25", "USD"), 1.25)
        self.assertEqual(w.parse_price(7, None), 7.0)

    def test_parse_rejects_bad_values(self):
        for v in ("", "abc", None, 0, -3, True):
            self.assertIsNone(w.parse_price(v, "USD"), v)

    def test_money_format(self):
        self.assertEqual(w.fmt_money(12345.678, "TRY"), "₺12.345,68")
        self.assertEqual(w.fmt_money(12345.678, "USD"), "$12,345.68")
        self.assertEqual(w.fmt_money(-5, "USD"), "-$5.00")
        self.assertEqual(w.fmt_money(None, "TRY"), "n/a")
        self.assertEqual(w.fmt_money(3.5, None), "3.50")


class Sources(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        p = os.path.join(self.d, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(text)
        return p

    def test_csv_column_aliases_and_drop_counts(self):
        rows = ["respondent,too_cheap,cheap,expensive,too_expensive,segment"]
        for r in ladder(10):
            rows.append("x,%s,%s,%s,%s,a" % (r["too_cheap"], r["bargain"], r["getting_expensive"], r["too_expensive"]))
        rows.append("x,9,4,6,8,a")   # out of order
        rows.append("x,3,,6,8,a")    # missing
        p = self.write("prices.csv", "\n".join(rows) + "\n")
        rs, cur = w.load_source(csv_path=p)
        self.assertIsNone(cur)
        res = w.analyze(rs)
        self.assertEqual(res["n"], 10)
        self.assertEqual(res["dropped"], {"total": 2, "missing": 1, "out_of_order": 1, "unreadable": 0})

    def test_csv_canonical_names_with_currency_strings(self):
        p = self.write("p.csv", 'too_cheap,bargain,getting_expensive,too_expensive\n"₺100","₺150","₺1.200,00","₺1.500"\n')
        rs, _ = w.load_source(csv_path=p, currency="TRY")
        clean, counts = w.screen(rs, "TRY")
        self.assertEqual(clean[0]["getting_expensive"], 1200.0)
        self.assertEqual(counts["total"], 0)

    def test_answers_dir_counts_unreadable_and_ignores_tally(self):
        for i, r in enumerate(ladder(6)):
            self.write("answers/b%02d.json" % i, json.dumps({
                "buyer": i, "price_too_cheap": r["too_cheap"], "price_cheap": r["bargain"],
                "price_expensive": r["getting_expensive"], "price_too_expensive": r["too_expensive"]}))
        self.write("answers/broken.json", "{not json")
        self.write("answers/order.json", json.dumps({"price_too_cheap": 9, "price_cheap": 4,
                                                     "price_expensive": 6, "price_too_expensive": 8}))
        self.write("answers/nested.json", json.dumps({"price": {"too_cheap": 3, "cheap": 4.5,
                                                                "expensive": 7, "too_expensive": 9}}))
        self.write("tally.json", json.dumps({"schema": "synthetic-buyer-panel/1", "currency": "TRY",
                                             "price": {"too_cheap": [1], "cheap": [2], "expensive": [3], "too_expensive": [4]}}))
        # panel folder with an answers/ subfolder: the answers win over tally.json
        rs, cur = w.load_source(dir_path=self.d)
        self.assertEqual(cur, "TRY")
        res = w.analyze(rs)
        self.assertEqual(res["n"], 7)
        self.assertEqual(res["dropped"]["unreadable"], 1)
        self.assertEqual(res["dropped"]["out_of_order"], 1)
        # the answers folder itself works too
        rs2, _ = w.load_source(dir_path=os.path.join(self.d, "answers"))
        self.assertEqual(w.analyze(rs2)["n"], 7)

    def test_tally_file_parallel_arrays(self):
        lad = ladder(8)
        price = {"too_cheap": [r["too_cheap"] for r in lad], "cheap": [r["bargain"] for r in lad],
                 "expensive": [r["getting_expensive"] for r in lad],
                 "too_expensive": [r["too_expensive"] for r in lad][:-1]}  # last buyer missing one answer
        p = self.write("panel/tally.json", json.dumps({"schema": "synthetic-buyer-panel/1", "currency": "USD", "price": price}))
        rs, cur = w.load_source(dir_path=p)
        self.assertEqual(cur, "USD")
        res = w.analyze(rs)
        self.assertEqual((res["n"], res["dropped"]["missing"]), (7, 1))
        # a folder holding only tally.json falls back to it
        rs2, _ = w.load_source(dir_path=os.path.dirname(p))
        self.assertEqual(len(rs2), 8)

    def test_currency_mismatch_is_refused(self):
        p = self.write("tally.json", json.dumps({"currency": "TRY", "price": {"too_cheap": [1], "cheap": [2], "expensive": [3], "too_expensive": [4]}}))
        with self.assertRaises(w.PricingError):
            w.load_source(dir_path=p, currency="USD")

    def test_bad_sources_are_refused(self):
        with self.assertRaises(w.PricingError):
            w.load_source(dir_path=os.path.join(self.d, "nope"))
        empty = os.path.join(self.d, "empty")
        os.makedirs(empty)
        with self.assertRaises(w.PricingError):
            w.load_source(dir_path=empty)
        with self.assertRaises(w.PricingError):
            w.load_source(csv_path=self.write("x.csv", "a,b\n1,2\n"))

    def test_legacy_json_still_works(self):
        res = w.analyze(w.sample(50))
        self.assertEqual(res["n"], 50)
        self.assertEqual(res["dropped"]["total"], 0)


class PlacementAndEconomics(unittest.TestCase):
    def setUp(self):
        self.rs = ladder()
        self.res = w.analyze(self.rs)

    def test_place_inside_below_above(self):
        mid = (self.res["pmc"] + self.res["pme"]) / 2
        inside = w.place(self.res, w.screen(self.rs)[0], mid)
        self.assertEqual(inside["position"], "inside")
        self.assertTrue(0 <= inside["range_share"] <= 1)
        self.assertEqual(w.place(self.res, w.screen(self.rs)[0], 1.0)["position"], "below")
        above = w.place(self.res, w.screen(self.rs)[0], 40)
        self.assertEqual(above["position"], "above")
        self.assertEqual(above["share_too_expensive"], 1.0)
        self.assertIsNone(above["range_share"])

    def test_optimal_zone_flag(self):
        p = self.res
        mid = (p["opp"] + p["idp"]) / 2
        self.assertTrue(w.place(p, w.screen(self.rs)[0], mid)["in_optimal_zone"])

    def test_unit_net_price_and_variable_cost_flag(self):
        u = w.unit(120.0, variable_cost=110.0, tax_rate=0.20, includes_tax=True)
        self.assertAlmostEqual(u["net"], 100.0)
        self.assertAlmostEqual(u["tax_collected"], 20.0)
        self.assertAlmostEqual(u["contribution"], -10.0)
        self.assertTrue(u["below_variable_cost"])
        ex = w.unit(100.0, variable_cost=40.0, tax_rate=0.20, includes_tax=False)
        self.assertAlmostEqual(ex["gross"], 120.0)
        self.assertAlmostEqual(ex["margin"], 0.6)
        self.assertFalse(ex["below_variable_cost"])

    def test_tax_rate_out_of_range_is_refused(self):
        with self.assertRaises(w.PricingError):
            w.unit(100.0, variable_cost=1.0, tax_rate=1.5, includes_tax=True)


class Cli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.csv = os.path.join(self.tmp.name, "p.csv")
        with open(self.csv, "w", encoding="utf-8") as fh:
            fh.write("too_cheap,cheap,expensive,too_expensive\n")
            for r in ladder(40):
                fh.write("%s,%s,%s,%s\n" % (r["too_cheap"], r["bargain"], r["getting_expensive"], r["too_expensive"]))

    def tearDown(self):
        self.tmp.cleanup()

    def mid(self):
        r = w.analyze(ladder(40))
        return "%.4f" % ((r["pmc"] + r["pme"]) / 2)

    def test_json_output_with_price_currency_and_cost(self):
        code, out, _ = run(["--csv", self.csv, "--price", self.mid(), "--currency", "TRY", "--variable-cost", "5.5",
                            "--tax-rate", "0.2", "--price-includes-tax", "--json"])
        self.assertEqual(code, 0)
        d = json.loads(out)
        self.assertEqual(d["currency"], "TRY")
        self.assertEqual(d["candidate"]["position"], "inside")
        self.assertTrue(d["economics"]["price"]["below_variable_cost"])
        self.assertTrue(any("below variable cost" in f for f in d["flags"]))

    def test_text_output_uses_currency(self):
        code, out, _ = run(["--csv", self.csv, "--price", self.mid(), "--currency", "TRY"])
        self.assertEqual(code, 0)
        self.assertIn("₺", out)
        self.assertIn("inside", out)

    def test_missing_tax_rate_for_try_uses_contract_default(self):
        # TRY without a rate: KDV 0.20 included in the shelf price (contract default), with a confirm note
        code, out, _ = run(["--csv", self.csv, "--currency", "TRY", "--price", "12", "--variable-cost", "3", "--json"])
        self.assertEqual(code, 0)
        d = json.loads(out)
        self.assertTrue(any("KDV" in n and "0.20" in n and "confirm" in n.lower() for n in d["notes"]), d["notes"])
        self.assertAlmostEqual(d["economics"]["price"]["net"], 10.0)
        self.assertAlmostEqual(d["economics"]["price"]["tax_collected"], 2.0)
        # an explicit zero rate means net prices (B2B), no default applied
        code, out, _ = run(["--csv", self.csv, "--currency", "TRY", "--price", "12", "--variable-cost", "3", "--tax-rate", "0", "--json"])
        self.assertAlmostEqual(json.loads(out)["economics"]["price"]["net"], 12.0)

    def test_given_rate_carries_confirm_note(self):
        code, out, _ = run(["--csv", self.csv, "--currency", "USD", "--price", "12", "--variable-cost", "3",
                            "--tax-rate", "0.2", "--price-includes-tax", "--json"])
        self.assertTrue(any("confirm" in n for n in json.loads(out)["notes"]))

    def test_below_cost_flag_names_net_price(self):
        code, out, _ = run(["--csv", self.csv, "--currency", "TRY", "--price", "6", "--variable-cost", "5.5", "--json"])
        flag = [f for f in json.loads(out)["flags"] if "below variable cost" in f][0]
        self.assertIn("net ₺5,00", flag)

    def panel_dir(self, tax, currency):
        pd = os.path.join(self.tmp.name, "panel")
        os.makedirs(os.path.join(pd, "answers"), exist_ok=True)
        with open(os.path.join(pd, "plan.json"), "w", encoding="utf-8") as fh:
            json.dump({"currency": currency, "tax": tax, "seed": 7}, fh)
        for i, r in enumerate(ladder(30)):
            with open(os.path.join(pd, "answers", "P%03d.json" % (i + 1)), "w", encoding="utf-8") as fh:
                json.dump({"id": "P%03d" % (i + 1), "price": {"too_cheap": r["too_cheap"], "cheap": r["bargain"],
                           "expensive": r["getting_expensive"], "too_expensive": r["too_expensive"]}}, fh)
        return pd

    def test_answers_dir_reads_currency_and_tax_from_panel_plan(self):
        pd = self.panel_dir({"kind": "VAT", "rate": 0.19, "price_includes_tax": True}, "USD")
        code, out, _ = run(["--dir", os.path.join(pd, "answers"), "--price", "11.9", "--variable-cost", "3", "--json"])
        self.assertEqual(code, 0)
        d = json.loads(out)
        self.assertEqual(d["currency"], "USD")
        self.assertAlmostEqual(d["economics"]["price"]["net"], 10.0)
        self.assertTrue(any("plan.json" in n for n in d["notes"]), d["notes"])
        # an explicit flag still wins over the plan
        code, out, _ = run(["--dir", os.path.join(pd, "answers"), "--price", "11.9", "--variable-cost", "3", "--tax-rate", "0", "--json"])
        self.assertAlmostEqual(json.loads(out)["economics"]["price"]["net"], 11.9)

    def test_unknown_tax_is_noted_not_silent(self):
        code, out, _ = run(["--csv", self.csv, "--currency", "USD", "--price", "12", "--variable-cost", "3", "--json"])
        d = json.loads(out)
        self.assertAlmostEqual(d["economics"]["price"]["net"], 12.0)
        self.assertTrue(any("tax" in n.lower() and "net" in n.lower() for n in d["notes"]), d["notes"])

    def test_bad_input_exits_2(self):
        code, _, err = run(["--csv", os.path.join(self.tmp.name, "missing.csv")])
        self.assertEqual(code, 2)
        self.assertIn("error", err)
        bad = os.path.join(self.tmp.name, "bad.csv")
        with open(bad, "w", encoding="utf-8") as fh:
            fh.write("too_cheap,cheap,expensive,too_expensive\n9,4,6,8\n")
        self.assertEqual(run(["--csv", bad])[0], 2)


if __name__ == "__main__":
    unittest.main()
