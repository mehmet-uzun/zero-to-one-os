#!/usr/bin/env python3
"""Tests for landscape_check.py: python3 test_landscape_check.py"""
from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import landscape_check as lc  # noqa: E402

HEADER = "name,type,price,currency,positioning,top_complaint,source_url,source_date,complaint_reviews\n"
GOOD = HEADER + (
    "Acme Bar,Direct,120,TRY,Fast matcha to go,Long queue at noon,https://example.com/acme,2026-09-01,5\n"
    "Beta Cafe,Indirect,90,TRY,Coffee first,Bitter drinks,https://example.com/beta,2026-08-20,4\n"
    "Gamma Shop,Direct,150,TRY,Premium ceremony,Too expensive,https://example.com/gamma,2026-09-10,2\n"
    "Home powder,Substitute,,,Make it yourself,Hard to whisk,https://example.com/powder,2026-09-05,7\n"
)
TODAY = "2026-10-21"


def write(tmp: str, text: str, name: str = "competitors.csv") -> str:
    path = Path(tmp) / name
    path.write_text(text, encoding="utf-8")
    return str(path)


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_good_csv_has_no_errors(self):
        r = lc.check(write(self.tmp, GOOD), today=TODAY)
        self.assertEqual(r["errors"], [])
        self.assertEqual(r["schema"], "competitive-intelligence/landscape/1")
        self.assertEqual(r["rows"], 4)
        self.assertEqual(r["by_type"], {"Direct": 2, "Indirect": 1, "Substitute": 1})
        self.assertFalse(r["thin_landscape"])

    def test_price_range_per_currency_with_median(self):
        r = lc.check(write(self.tmp, GOOD), today=TODAY)
        self.assertEqual(r["price_range"], {"TRY": {"n": 3, "min": 90.0, "median": 120.0, "max": 150.0}})
        self.assertFalse(r["mixed_currency"])

    def test_missing_required_column_is_error(self):
        text = "name,type,price\nAcme,Direct,10\n"
        r = lc.check(write(self.tmp, text), today=TODAY)
        self.assertTrue(any("missing required column" in e for e in r["errors"]))

    def test_invalid_type_is_error(self):
        text = GOOD.replace("Beta Cafe,Indirect", "Beta Cafe,Partner")
        r = lc.check(write(self.tmp, text), today=TODAY)
        self.assertTrue(any("type" in e and "Beta Cafe" in e for e in r["errors"]))

    def test_type_is_case_insensitive(self):
        text = GOOD.replace("Beta Cafe,Indirect", "Beta Cafe,indirect")
        r = lc.check(write(self.tmp, text), today=TODAY)
        self.assertEqual(r["errors"], [])
        self.assertEqual(r["by_type"]["Indirect"], 1)

    def test_missing_source_url_is_error(self):
        text = GOOD.replace("https://example.com/beta", "")
        r = lc.check(write(self.tmp, text), today=TODAY)
        self.assertTrue(any("source_url" in e for e in r["errors"]))

    def test_non_http_source_url_is_error(self):
        text = GOOD.replace("https://example.com/beta", "file:///etc/passwd")
        r = lc.check(write(self.tmp, text), today=TODAY)
        self.assertTrue(any("source_url" in e for e in r["errors"]))

    def test_bad_date_and_future_date_are_errors(self):
        bad = GOOD.replace("2026-08-20", "20/08/2026")
        r = lc.check(write(self.tmp, bad), today=TODAY)
        self.assertTrue(any("source_date" in e for e in r["errors"]))
        future = GOOD.replace("2026-08-20", "2026-12-01")
        r2 = lc.check(write(self.tmp, future, "f.csv"), today=TODAY)
        self.assertTrue(any("future" in e for e in r2["errors"]))

    def test_stale_date_is_warning(self):
        stale = GOOD.replace("2026-08-20", "2025-01-01")
        r = lc.check(write(self.tmp, stale), today=TODAY, max_age_days=180)
        self.assertEqual(r["errors"], [])
        self.assertEqual(r["stale"], ["Beta Cafe"])
        self.assertTrue(any("stale" in w for w in r["warnings"]))

    def test_price_needs_currency_and_contract_currency(self):
        no_cur = GOOD.replace("120,TRY", "120,")
        r = lc.check(write(self.tmp, no_cur), today=TODAY)
        self.assertTrue(any("currency" in e and "Acme Bar" in e for e in r["errors"]))
        eur = GOOD.replace("120,TRY", "120,EUR")
        r2 = lc.check(write(self.tmp, eur, "e.csv"), today=TODAY)
        self.assertTrue(any("TRY or USD" in e for e in r2["errors"]))

    def test_bad_price_is_error_and_unknown_is_allowed(self):
        bad = GOOD.replace("120,TRY", "₺120,TRY")
        r = lc.check(write(self.tmp, bad), today=TODAY)
        self.assertTrue(any("price" in e for e in r["errors"]))
        unk = GOOD.replace("120,TRY", "unknown,TRY")
        r2 = lc.check(write(self.tmp, unk, "u.csv"), today=TODAY)
        self.assertEqual(r2["errors"], [])
        self.assertTrue(any("price unknown" in w for w in r2["warnings"]))

    def test_mixed_currency_flagged(self):
        mixed = GOOD.replace("150,TRY", "4,USD")
        r = lc.check(write(self.tmp, mixed), today=TODAY)
        self.assertTrue(r["mixed_currency"])
        self.assertIn("USD", r["price_range"])
        self.assertTrue(any("mixed" in w for w in r["warnings"]))

    def test_duplicate_name_is_error(self):
        dup = GOOD + "Acme Bar,Direct,100,TRY,Again,Queue,https://example.com/a2,2026-09-01,3\n"
        r = lc.check(write(self.tmp, dup), today=TODAY)
        self.assertTrue(any("duplicate" in e for e in r["errors"]))

    def test_thin_landscape_below_three_rows(self):
        text = HEADER + "Acme Bar,Direct,120,TRY,Fast,Queue,https://example.com/a,2026-09-01,5\n"
        r = lc.check(write(self.tmp, text), today=TODAY)
        self.assertTrue(r["thin_landscape"])
        self.assertTrue(any("thin landscape" in w for w in r["warnings"]))

    def test_thin_complaint_below_three_reviews(self):
        r = lc.check(write(self.tmp, GOOD), today=TODAY)
        thin = {o["competitor"]: o["thin"] for o in r["objections"]}
        self.assertTrue(thin["Gamma Shop"])
        self.assertFalse(thin["Acme Bar"])

    def test_complaint_without_count_is_thin(self):
        text = GOOD.replace(",5\n", ",\n", 1)
        r = lc.check(write(self.tmp, text), today=TODAY)
        acme = [o for o in r["objections"] if o["competitor"] == "Acme Bar"][0]
        self.assertTrue(acme["thin"])
        self.assertIsNone(acme["reviews"])

    def test_objections_carry_source_and_skip_empty(self):
        text = GOOD.replace("Bitter drinks", "")
        r = lc.check(write(self.tmp, text), today=TODAY)
        names = [o["competitor"] for o in r["objections"]]
        self.assertNotIn("Beta Cafe", names)
        acme = [o for o in r["objections"] if o["competitor"] == "Acme Bar"][0]
        self.assertEqual(acme["source_url"], "https://example.com/acme")
        self.assertEqual(acme["complaint"], "Long queue at noon")

    def test_missing_substitute_and_direct_warn(self):
        text = HEADER + (
            "A,Indirect,1,USD,x,y,https://example.com/a,2026-09-01,3\n"
            "B,Indirect,2,USD,x,y,https://example.com/b,2026-09-01,3\n"
            "C,Indirect,3,USD,x,y,https://example.com/c,2026-09-01,3\n"
        )
        r = lc.check(write(self.tmp, text), today=TODAY)
        self.assertTrue(any("no Substitute" in w for w in r["warnings"]))
        self.assertTrue(any("no Direct" in w for w in r["warnings"]))

    def test_report_gap_section_no_gap_is_valid(self):
        report = write(self.tmp, "# Landscape\n\n## The gap\n\nNo gap: every buyer need is served.\n\n## Information gaps\n\n- Gamma price\n", "competitors.md")
        r = lc.check(write(self.tmp, GOOD), today=TODAY, report=report)
        self.assertEqual(r["gap"], "no_gap")
        self.assertEqual(r["errors"], [])

    def test_report_gap_must_cite_a_row(self):
        report = write(self.tmp, "## Gap\n\nSomething vague.\n\n## Information gaps\n\n- none\n", "competitors.md")
        r = lc.check(write(self.tmp, GOOD), today=TODAY, report=report)
        self.assertEqual(r["gap"], "uncited")
        self.assertTrue(any("gap" in w for w in r["warnings"]))
        report2 = write(self.tmp, "## Gap\n\nNobody fixes the noon queue that Acme Bar has.\n\n## Information gaps\n\n- none\n", "c2.md")
        r2 = lc.check(write(self.tmp, GOOD), today=TODAY, report=report2)
        self.assertEqual(r2["gap"], "cited")

    def test_report_missing_sections_are_errors(self):
        report = write(self.tmp, "# Landscape\n\nNo sections here.\n", "competitors.md")
        r = lc.check(write(self.tmp, GOOD), today=TODAY, report=report)
        self.assertTrue(any("gap section" in e for e in r["errors"]))
        self.assertTrue(any("Information gaps" in e for e in r["errors"]))

    def test_symlink_input_rejected(self):
        real = write(self.tmp, GOOD)
        link = Path(self.tmp) / "link.csv"
        link.symlink_to(real)
        with self.assertRaises(lc.LandscapeError):
            lc.check(str(link), today=TODAY)

    def test_missing_file_rejected(self):
        with self.assertRaises(lc.LandscapeError):
            lc.check(str(Path(self.tmp) / "nope.csv"), today=TODAY)


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = lc.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_json_output_exit_zero(self):
        code, out, _ = self.run_cli([write(self.tmp, GOOD), "--today", TODAY, "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["rows"], 4)

    def test_invalid_rows_exit_two(self):
        bad = GOOD.replace("Beta Cafe,Indirect", "Beta Cafe,Partner")
        code, _, err = self.run_cli([write(self.tmp, bad), "--today", TODAY])
        self.assertEqual(code, 2)

    def test_unreadable_input_exit_two_with_message(self):
        code, _, err = self.run_cli([str(Path(self.tmp) / "nope.csv"), "--today", TODAY])
        self.assertEqual(code, 2)
        self.assertIn("not found", err)

    def test_bad_today_exit_two(self):
        code, _, err = self.run_cli([write(self.tmp, GOOD), "--today", "21-10-2026"])
        self.assertEqual(code, 2)

    def test_strict_fails_on_warnings(self):
        stale = GOOD.replace("2026-08-20", "2025-01-01")
        code, _, _ = self.run_cli([write(self.tmp, stale), "--today", TODAY, "--strict"])
        self.assertEqual(code, 1)

    def test_text_output_mentions_counts(self):
        code, out, _ = self.run_cli([write(self.tmp, GOOD), "--today", TODAY])
        self.assertEqual(code, 0)
        self.assertIn("rows: 4", out)


if __name__ == "__main__":
    unittest.main()
