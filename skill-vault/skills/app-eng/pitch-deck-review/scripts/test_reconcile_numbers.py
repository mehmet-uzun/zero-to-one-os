#!/usr/bin/env python3
"""Tests for reconcile_numbers.py: python3 test_reconcile_numbers.py"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(HERE), "assets")
sys.path.insert(0, HERE)
import reconcile_numbers as r  # noqa: E402


DECK = """# Acme deck

## Slide 1
Acme: invoice automation for mid-size distributors.

## Slide 2
Traction: ARR of $1.2M, growing 15% month over month.
1. We serve 40 customers since Q4 2023.

## Slide 7
Financials: ARR $1,238,400 at the end of 2025.

## Slide 9
Revenue run rate: ARR of $1.5M today.
"""


def fig(**kw):
    base = {"id": "x", "metric": "arr", "slide": 2, "raw": "$1.2M", "value": 1200000,
            "unit_kind": "money", "currency": "USD", "quote": "ARR of $1.2M"}
    base.update(kw)
    return base


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = r.main(argv)
    return code, out.getvalue(), err.getvalue()


class ParseFigure(unittest.TestCase):
    def test_usd_suffix_million(self):
        p = r.parse_figure("$1.2M")
        self.assertEqual(p["value"], 1200000)
        self.assertEqual(p["unit_kind"], "money")
        self.assertEqual(p["currency"], "USD")

    def test_usd_thousand_suffix(self):
        self.assertEqual(r.parse_figure("$493K")["value"], 493000)

    def test_usd_grouped(self):
        self.assertEqual(r.parse_figure("$1,238,400")["value"], 1238400)

    def test_try_symbol_tr_format(self):
        p = r.parse_figure("₺12.345,67")
        self.assertAlmostEqual(p["value"], 12345.67)
        self.assertEqual(p["currency"], "TRY")

    def test_try_suffix_code(self):
        self.assertEqual(r.parse_figure("1.250 TL")["value"], 1250)

    def test_turkish_word_scale(self):
        p = r.parse_figure("2,5 milyon TL")
        self.assertEqual(p["value"], 2500000)
        self.assertEqual(p["currency"], "TRY")

    def test_percent(self):
        p = r.parse_figure("40%")
        self.assertEqual((p["value"], p["unit_kind"]), (40, "percent"))

    def test_multiple(self):
        p = r.parse_figure("3.5x")
        self.assertEqual((p["value"], p["unit_kind"]), (3.5, "multiple"))

    def test_locale_decides_bare_separator(self):
        self.assertEqual(r.parse_figure("1.250")["value"], 1.25)
        self.assertEqual(r.parse_figure("1.250", locale="tr")["value"], 1250)

    def test_lowercase_m_without_currency_is_not_million(self):
        p = r.parse_figure("200m")
        self.assertEqual(p["value"], 200)

    def test_no_number(self):
        self.assertIsNone(r.parse_figure("B2B"))
        self.assertIsNone(r.parse_figure("growth"))

    def test_tolerance_from_precision(self):
        self.assertAlmostEqual(r.parse_figure("$1.2M")["tolerance"], 50000)
        self.assertAlmostEqual(r.parse_figure("$493K")["tolerance"], 500)
        # a round integer is capped at 5 percent of its value
        self.assertAlmostEqual(r.parse_figure("100")["tolerance"], 5)


class SplitAndExtract(unittest.TestCase):
    def test_markdown_markers(self):
        slides = r.split_slides(DECK)
        self.assertEqual(sorted(slides), [1, 2, 7, 9])
        self.assertIn("$1.5M", slides[9])

    def test_plain_markers(self):
        slides = r.split_slides("Slide 1: Hello\nSlide 2: ARR $3M\n")
        self.assertEqual(sorted(slides), [1, 2])

    def test_no_markers_is_input_error(self):
        with self.assertRaises(r.InputError):
            r.split_slides("just text with $1M")

    def test_extract_skips_years_and_list_numbers(self):
        found = r.extract_numbers(r.split_slides(DECK)[2])
        raws = [f["raw"] for f in found]
        self.assertIn("$1.2M", raws)
        self.assertIn("15%", raws)
        self.assertIn("40", raws)
        self.assertNotIn("2023", raws)
        self.assertNotIn("1", raws)
        self.assertNotIn("4", raws)  # Q4 is a label, not a figure


class Ledger(unittest.TestCase):
    def test_verified(self):
        out = r.reconcile(DECK, {"figures": [fig()]})
        self.assertEqual(out["figures"][0]["status"], "verified")

    def test_quote_not_found(self):
        out = r.reconcile(DECK, {"figures": [fig(quote="ARR of $9.9M")]})
        self.assertEqual(out["figures"][0]["status"], "quote_not_found")

    def test_quote_on_other_slide(self):
        out = r.reconcile(DECK, {"figures": [fig(slide=7)]})
        self.assertEqual(out["figures"][0]["status"], "wrong_slide")
        self.assertEqual(out["figures"][0]["found_on"], [2])

    def test_scale_slip_between_raw_and_value(self):
        out = r.reconcile(DECK, {"figures": [fig(value=1200)]})
        self.assertEqual(out["figures"][0]["status"], "value_mismatch_raw")
        self.assertEqual(out["numbers_consistent"], "fail")

    def test_missing_quote(self):
        f = fig()
        del f["quote"]
        out = r.reconcile(DECK, {"figures": [f]})
        self.assertEqual(out["figures"][0]["status"], "missing_quote")

    def test_bare_figure_quote_is_flagged(self):
        out = r.reconcile(DECK, {"figures": [fig(quote="$1.2M")]})
        self.assertIn("quote_not_identifying", out["figures"][0]["notes"])

    def test_bad_ledger_shape(self):
        with self.assertRaises(r.InputError):
            r.reconcile(DECK, {"figures": "nope"})
        with self.assertRaises(r.InputError):
            r.reconcile(DECK, {"figures": [{"id": "a"}]})

    def test_duplicate_ids(self):
        with self.assertRaises(r.InputError):
            r.reconcile(DECK, {"figures": [fig(), fig()]})


class Conflicts(unittest.TestCase):
    def test_contradiction_across_slides(self):
        led = {"figures": [fig(id="arr_s2"),
                           fig(id="arr_s9", slide=9, raw="$1.5M", value=1500000, quote="ARR of $1.5M today")]}
        out = r.reconcile(DECK, led)
        kinds = [c["kind"] for c in out["conflicts"]]
        self.assertEqual(kinds, ["contradiction"])
        self.assertEqual(out["conflicts"][0]["slides"], [2, 9])
        self.assertEqual(out["numbers_consistent"], "fail")

    def test_rounding_is_consistent(self):
        led = {"figures": [fig(id="arr_s2"),
                           fig(id="arr_s7", slide=7, raw="$1,238,400", value=1238400,
                               quote="ARR $1,238,400 at the end of 2025")]}
        out = r.reconcile(DECK, led)
        self.assertEqual(out["conflicts"], [])
        self.assertEqual(out["comparisons"][0]["status"], "rounding")
        self.assertEqual(out["numbers_consistent"], "pass")

    def test_period_mismatch_not_comparable(self):
        led = {"figures": [fig(id="a", period="year"),
                           fig(id="b", slide=9, raw="$1.5M", value=1500000, quote="ARR of $1.5M today",
                               period="month")]}
        out = r.reconcile(DECK, led)
        self.assertEqual(out["conflicts"], [])
        self.assertEqual(out["comparisons"][0]["status"], "not_comparable")

    def test_currency_mismatch_not_comparable(self):
        led = {"figures": [fig(id="a"),
                           fig(id="b", slide=9, raw="$1.5M", value=1500000, quote="ARR of $1.5M today",
                               currency="TRY")]}
        out = r.reconcile(DECK, led)
        self.assertEqual(out["comparisons"][0]["status"], "not_comparable")


class Reference(unittest.TestCase):
    NUMBERS = {"schema": "launch-unit-economics/1", "currency": "USD",
               "year1_profit": 1238400, "unit": {"gross_price": 49},
               "monthly": [{"month": 1, "revenue_net": 1000}]}

    def test_match_by_dotted_path(self):
        led = {"figures": [fig(ref="year1_profit")]}
        out = r.reconcile(DECK, led, numbers=self.NUMBERS)
        self.assertEqual(out["reference_checks"][0]["status"], "rounding")

    def test_list_index_path(self):
        self.assertEqual(r.lookup(self.NUMBERS, "monthly.0.revenue_net"), 1000)
        self.assertIsNone(r.lookup(self.NUMBERS, "monthly.5.revenue_net"))

    def test_mismatch(self):
        led = {"figures": [fig(ref="unit.gross_price")]}
        out = r.reconcile(DECK, led, numbers=self.NUMBERS)
        self.assertEqual(out["reference_checks"][0]["status"], "mismatch")
        self.assertEqual(out["numbers_consistent"], "fail")

    def test_missing_ref(self):
        led = {"figures": [fig(ref="nope.value")]}
        out = r.reconcile(DECK, led, numbers=self.NUMBERS)
        self.assertEqual(out["reference_checks"][0]["status"], "missing_ref")

    def test_currency_mismatch_refuses_comparison(self):
        nums = dict(self.NUMBERS, currency="TRY")
        led = {"figures": [fig(ref="year1_profit")]}
        out = r.reconcile(DECK, led, numbers=nums)
        self.assertEqual(out["reference_checks"][0]["status"], "not_comparable")

    def test_generic_figures_numbers_file(self):
        nums = {"figures": [{"id": "arr", "value": 1500000, "currency": "USD"}]}
        led = {"figures": [fig(ref="arr")]}
        out = r.reconcile(DECK, led, numbers=nums)
        self.assertEqual(out["reference_checks"][0]["status"], "mismatch")


class CoverageAndSecondRead(unittest.TestCase):
    def test_unrecorded_numbers_listed(self):
        out = r.reconcile(DECK, {"figures": [fig()]})
        raws = {(u["slide"], u["raw"]) for u in out["unrecorded"]}
        self.assertIn((2, "15%"), raws)
        self.assertIn((9, "$1.5M"), raws)
        self.assertNotIn((2, "$1.2M"), raws)
        self.assertLess(out["summary"]["coverage"], 1.0)

    def test_second_read_confirms_and_misses(self):
        second = "## Slide 2\nTraction: ARR of $1.2M, growing 15% month over month.\n"
        led = {"figures": [fig(id="a"),
                           fig(id="b", slide=9, raw="$1.5M", value=1500000, quote="ARR of $1.5M today", metric="rr")]}
        out = r.reconcile(DECK, led, second_read=second)
        by_id = {f["id"]: f for f in out["figures"]}
        self.assertEqual(by_id["a"]["second_read"], "confirmed")
        self.assertEqual(by_id["b"]["second_read"], "not_covered")

    def test_second_read_disagrees(self):
        second = "## Slide 2\nTraction: ARR of $1.3M, growing 15% month over month.\n"
        out = r.reconcile(DECK, {"figures": [fig()]}, second_read=second)
        self.assertEqual(out["figures"][0]["second_read"], "not_confirmed")
        self.assertEqual(out["numbers_consistent"], "warn")

    def test_nothing_compared_is_not_applicable(self):
        out = r.reconcile(DECK, {"figures": [fig()]})
        self.assertEqual(out["numbers_consistent"], "not_applicable")

    def test_draft_ledger_without_input(self):
        out = r.draft_ledger(DECK)
        raws = [(f["slide"], f["raw"]) for f in out["figures"]]
        self.assertIn((9, "$1.5M"), raws)
        first = out["figures"][0]
        self.assertTrue(first["quote"])
        self.assertIn("value", first)


class Normalize(unittest.TestCase):
    def test_smart_quotes_and_dashes_match_plain(self):
        text = "Revenue " + chr(0x201C) + "net" + chr(0x201D) + " is $1M " + chr(0x2014) + " up"
        self.assertTrue(r.quote_in('Revenue "net" is $1M - up', text))


class Golden(unittest.TestCase):
    def test_acme_fixture_matches_golden(self):
        with open(os.path.join(ASSETS, "acme-deck.md"), encoding="utf-8") as f:
            deck = f.read()
        with open(os.path.join(ASSETS, "acme-ledger.json"), encoding="utf-8") as f:
            ledger = json.load(f)
        with open(os.path.join(ASSETS, "acme-numbers.json"), encoding="utf-8") as f:
            numbers = json.load(f)
        with open(os.path.join(ASSETS, "acme-second-read.md"), encoding="utf-8") as f:
            second = f.read()
        with open(os.path.join(ASSETS, "acme-reconcile.golden.json"), encoding="utf-8") as f:
            golden = json.load(f)
        out = r.reconcile(deck, ledger, numbers=numbers, second_read=second)
        self.assertEqual(json.loads(json.dumps(out)), golden)


class Cli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.deck = os.path.join(self.tmp.name, "deck.md")
        with open(self.deck, "w", encoding="utf-8") as f:
            f.write(DECK)
        self.ledger = os.path.join(self.tmp.name, "ledger.json")
        with open(self.ledger, "w", encoding="utf-8") as f:
            json.dump({"figures": [fig()]}, f)

    def tearDown(self):
        self.tmp.cleanup()

    def test_json_output(self):
        code, out, _ = run(["--deck", self.deck, "--ledger", self.ledger, "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["schema"], "pitch-deck-review/reconcile/1")

    def test_text_output_has_no_em_dash(self):
        code, out, _ = run(["--deck", self.deck, "--ledger", self.ledger])
        self.assertEqual(code, 0)
        self.assertIn("numbers_consistent", out)
        self.assertNotIn(chr(0x2014), out)

    def test_draft_mode(self):
        code, out, _ = run(["--deck", self.deck, "--json"])
        self.assertEqual(code, 0)
        self.assertIn("figures", json.loads(out))

    def test_fail_on_conflict(self):
        bad = os.path.join(self.tmp.name, "bad.json")
        with open(bad, "w", encoding="utf-8") as f:
            json.dump({"figures": [fig(value=1200)]}, f)
        code, _, _ = run(["--deck", self.deck, "--ledger", bad, "--json", "--fail-on-conflict"])
        self.assertEqual(code, 1)

    def test_missing_file_exit_2(self):
        code, _, err = run(["--deck", os.path.join(self.tmp.name, "none.md")])
        self.assertEqual(code, 2)
        self.assertTrue(err.strip())

    def test_invalid_json_exit_2(self):
        bad = os.path.join(self.tmp.name, "bad.json")
        with open(bad, "w", encoding="utf-8") as f:
            f.write("{not json")
        code, _, err = run(["--deck", self.deck, "--ledger", bad])
        self.assertEqual(code, 2)
        self.assertIn("JSON", err)

    def test_help(self):
        with self.assertRaises(SystemExit) as cm, contextlib.redirect_stdout(io.StringIO()):
            r.main(["--help"])
        self.assertEqual(cm.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
