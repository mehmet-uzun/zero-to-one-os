#!/usr/bin/env python3
"""Tests for compile_plan.py. Run: python3 test_compile_plan.py"""

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import compile_plan as cp  # noqa: E402

FIXTURE = os.path.join(HERE, "..", "assets", "founder", "acme")
SCRIPT = os.path.join(HERE, "compile_plan.py")
DATE = "211026"


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def load(path):
    return json.loads(read(path))


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.dir = os.path.join(self.tmp, "founder", "acme")
        shutil.copytree(FIXTURE, self.dir)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def path(self, *parts):
        return os.path.join(self.dir, *parts)

    def numbers(self, **changes):
        p = self.path("numbers.json")
        with open(p, encoding="utf-8") as fh:
            d = json.load(fh)
        for k, v in changes.items():
            d[k] = v
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(d, fh)
        return d

    def panel(self, **changes):
        p = self.path("panel", "tally.json")
        with open(p, encoding="utf-8") as fh:
            d = json.load(fh)
        d.update(changes)
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(d, fh)

    def evaluate(self, **kw):
        kw.setdefault("available_cash", 200000)
        return cp.evaluate(self.dir, cp.Thresholds(**{k: v for k, v in kw.items() if k != "available_cash"}),
                           available_cash=kw["available_cash"])

    def gate(self, result, name):
        for g in result["gates"]:
            if g["gate"] == name:
                return g
        self.fail("gate %s missing" % name)

    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cp.main(list(args))
        return code, out.getvalue(), err.getvalue()


class TestVerdictBranches(Base):
    def test_fixture_with_enough_cash_is_profitable(self):
        r = self.evaluate()
        self.assertEqual(r["verdict"], "Profitable")
        self.assertEqual(r["currency"], "TRY")
        self.assertEqual(r["missing"], [])
        self.assertTrue(all(g["pass"] for g in r["gates"]))

    def test_no_available_cash_caps_at_not_yet(self):
        r = self.evaluate(available_cash=None)
        self.assertEqual(r["verdict"], "Not yet")
        g = self.gate(r, "cash_needed")
        self.assertEqual(g["status"], "unknown")
        self.assertFalse(g["pass"])

    def test_cash_short_fails(self):
        r = self.evaluate(available_cash=100000)
        self.assertEqual(r["verdict"], "Not yet")
        self.assertEqual(self.gate(r, "cash_needed")["status"], "fail")

    def test_cash_exactly_covered_passes(self):
        r = self.evaluate(available_cash=150000)
        self.assertEqual(self.gate(r, "cash_needed")["status"], "pass")

    def test_year1_after_startup_zero_fails(self):
        self.numbers(year1_after_startup=0)
        r = self.evaluate()
        self.assertEqual(r["verdict"], "Not yet")
        self.assertEqual(self.gate(r, "year1_after_startup")["status"], "fail")

    def test_payback_null_fails(self):
        self.numbers(payback_months=None)
        r = self.evaluate()
        self.assertEqual(r["verdict"], "Not yet")
        g = self.gate(r, "payback_months")
        self.assertEqual(g["status"], "fail")
        self.assertIn("not within", g["value"])

    def test_payback_boundary(self):
        self.numbers(payback_months=12)
        self.assertEqual(self.gate(self.evaluate(), "payback_months")["status"], "pass")
        self.numbers(payback_months=13)
        self.assertEqual(self.gate(self.evaluate(), "payback_months")["status"], "fail")

    def test_panel_buy_rate_boundary(self):
        self.panel(buy_rate=0.25)
        self.assertEqual(self.evaluate()["verdict"], "Profitable")
        self.panel(buy_rate=0.2499)
        r = self.evaluate()
        self.assertEqual(r["verdict"], "Not yet")
        self.assertEqual(self.gate(r, "panel_buy_rate")["status"], "fail")

    def test_panel_too_small_fails(self):
        self.panel(n_valid=19)
        r = self.evaluate()
        self.assertEqual(r["verdict"], "Not yet")
        self.assertEqual(self.gate(r, "panel_n_valid")["status"], "fail")


class TestJakeBug(Base):
    """The source compiler checked year 1 operating profit only, so a plan that never
    earned back its startup spend could come out Profitable."""

    def test_operating_profit_but_startup_not_recovered(self):
        self.numbers(year1_profit=90000, year1_after_startup=-60000, payback_months=None)
        r = self.evaluate()
        self.assertNotEqual(r["verdict"], "Profitable")
        self.assertEqual(r["verdict"], "Not yet")
        self.assertEqual(self.gate(r, "payback_months")["status"], "fail")
        self.assertEqual(self.gate(r, "year1_after_startup")["status"], "fail")

    def test_payback_over_12_with_positive_after_startup_is_not_profitable(self):
        self.numbers(payback_months=14, year1_after_startup=20000)
        r = self.evaluate()
        self.assertNotEqual(r["verdict"], "Profitable")
        self.assertEqual(r["verdict"], "Not yet")
        self.assertEqual(self.gate(r, "year1_after_startup")["status"], "pass")
        self.assertEqual(self.gate(r, "payback_months")["status"], "fail")
        self.assertTrue(any("inconsistent" in w for w in r["warnings"]))


class TestPanelMissing(Base):
    def test_no_panel_caps_at_unvalidated(self):
        os.remove(self.path("panel", "tally.json"))
        r = self.evaluate()
        self.assertEqual(r["verdict"], "Not yet (unvalidated)")
        self.assertEqual(self.gate(r, "panel_buy_rate")["status"], "unknown")
        self.assertEqual(self.gate(r, "panel_n_valid")["status"], "unknown")
        self.assertEqual(r["missing"], [])

    def test_no_panel_and_no_cash_is_not_yet(self):
        os.remove(self.path("panel", "tally.json"))
        self.assertEqual(self.evaluate(available_cash=None)["verdict"], "Not yet")

    def test_no_panel_and_failing_gate_is_not_yet(self):
        os.remove(self.path("panel", "tally.json"))
        self.numbers(payback_months=None)
        self.assertEqual(self.evaluate()["verdict"], "Not yet")


class TestMissingFiles(Base):
    def test_missing_numbers_is_incomplete(self):
        os.remove(self.path("numbers.json"))
        r = self.evaluate()
        self.assertEqual(r["verdict"], "Incomplete")
        self.assertIn("numbers.json", r["missing"])
        self.assertEqual(r["currency"], "")

    def test_missing_idea_is_incomplete(self):
        os.remove(self.path("idea.md"))
        r = self.evaluate()
        self.assertEqual(r["verdict"], "Incomplete")
        self.assertEqual(r["missing"], ["idea.md"])

    def test_missing_section_listed_in_not_done_yet(self):
        code, _, _ = self.run_main("--dir", self.dir, "--available-cash", "200000", "--date", DATE)
        self.assertEqual(code, 0)
        plan = read(self.path("business-plan.md"))
        nd = plan.split("## Not done yet", 1)[1]
        for name in ("competitors.md", "offer.md", "launch.md", "ops.md", "brand.md"):
            self.assertIn(name, nd)
        self.assertNotIn("pricing.md", nd)


class TestThresholdArgs(Base):
    def test_custom_threshold_needs_reason(self):
        code, _, err = self.run_main("--dir", self.dir, "--max-payback", "6", "--date", DATE)
        self.assertEqual(code, 2)
        self.assertIn("--threshold-reason", err)

    def test_custom_threshold_applies(self):
        self.numbers(payback_months=8)
        code, _, _ = self.run_main("--dir", self.dir, "--available-cash", "200000", "--max-payback", "6",
                                   "--threshold-reason", "lender wants the fit-out back within 6 months", "--date", DATE)
        self.assertEqual(code, 0)
        v = load(self.path("verdict.json"))
        self.assertNotEqual(v["verdict"], "Profitable")
        self.assertEqual(v["thresholds"]["max_payback_months"], 6)
        self.assertIn("lender wants", read(self.path("business-plan.md")))

    def test_payback_threshold_above_horizon_refused(self):
        # numbers.json covers 12 months; a later payback is null, so a threshold above 12 could never pass
        code, _, err = self.run_main("--dir", self.dir, "--max-payback", "18",
                                     "--threshold-reason", "lease runs 24 months", "--date", DATE)
        self.assertEqual(code, 2)
        self.assertIn("12", err)

    def test_min_buy_rate_arg(self):
        r = self.evaluate(min_buy_rate=0.4)
        self.assertEqual(self.gate(r, "panel_buy_rate")["status"], "fail")


class TestBadInput(Base):
    def test_malformed_numbers_exit_2(self):
        with open(self.path("numbers.json"), "w") as fh:
            fh.write("{not json")
        code, _, err = self.run_main("--dir", self.dir, "--date", DATE)
        self.assertEqual(code, 2)
        self.assertIn("numbers.json", err)
        self.assertFalse(os.path.exists(self.path("business-plan.md")))

    def test_wrong_schema_exit_2(self):
        self.numbers(schema="something/9")
        code, _, err = self.run_main("--dir", self.dir, "--date", DATE)
        self.assertEqual(code, 2)
        self.assertIn("schema", err)

    def test_non_numeric_field_exit_2(self):
        self.numbers(cash_needed="a lot")
        code, _, err = self.run_main("--dir", self.dir, "--date", DATE)
        self.assertEqual(code, 2)
        self.assertIn("cash_needed", err)

    def test_bad_currency_exit_2(self):
        self.numbers(currency="EUR")
        code, _, _ = self.run_main("--dir", self.dir, "--date", DATE)
        self.assertEqual(code, 2)

    def test_bad_panel_exit_2(self):
        self.panel(buy_rate=1.5)
        code, _, err = self.run_main("--dir", self.dir, "--date", DATE)
        self.assertEqual(code, 2)
        self.assertIn("buy_rate", err)

    def test_missing_dir_exit_2(self):
        code, _, _ = self.run_main("--dir", os.path.join(self.tmp, "nope"))
        self.assertEqual(code, 2)

    def test_bad_date_exit_2(self):
        code, _, _ = self.run_main("--dir", self.dir, "--date", "2026-10-21")
        self.assertEqual(code, 2)

    def test_negative_cash_exit_2(self):
        code, _, _ = self.run_main("--dir", self.dir, "--available-cash", "-5")
        self.assertEqual(code, 2)


class TestVersioning(Base):
    def outputs(self):
        return sorted(os.listdir(self.path("_versions"))) if os.path.isdir(self.path("_versions")) else []

    def test_first_run_writes_three_files_no_versions(self):
        self.run_main("--dir", self.dir, "--date", DATE)
        for f in ("business-plan.md", "summary.md", "verdict.json"):
            self.assertTrue(os.path.exists(self.path(f)), f)
        self.assertEqual(self.outputs(), [])

    def test_rerun_moves_old_outputs(self):
        self.run_main("--dir", self.dir, "--date", DATE)
        old_verdict = read(self.path("verdict.json"))
        self.run_main("--dir", self.dir, "--available-cash", "200000", "--date", DATE)
        self.assertEqual(self.outputs(), ["%s-1" % DATE])
        vdir = self.path("_versions", "%s-1" % DATE)
        self.assertEqual(sorted(os.listdir(vdir)), ["business-plan.md", "summary.md", "verdict.json"])
        self.assertEqual(read(os.path.join(vdir, "verdict.json")), old_verdict)
        self.assertEqual(load(self.path("verdict.json"))["verdict"], "Profitable")
        self.run_main("--dir", self.dir, "--date", DATE)
        self.assertEqual(self.outputs(), ["%s-1" % DATE, "%s-2" % DATE])

    def test_identical_rerun_writes_nothing(self):
        self.run_main("--dir", self.dir, "--date", DATE)
        code, out, _ = self.run_main("--dir", self.dir, "--date", DATE)
        self.assertEqual(code, 0)
        self.assertEqual(self.outputs(), [])
        self.assertIn("unchanged", out)

    def test_check_writes_nothing(self):
        code, out, _ = self.run_main("--dir", self.dir, "--check", "--available-cash", "200000")
        self.assertEqual(code, 0)
        self.assertIn("Profitable", out)
        self.assertFalse(os.path.exists(self.path("business-plan.md")))
        code, _, _ = self.run_main("--dir", self.dir, "--check")
        self.assertEqual(code, 1)


class TestDocument(Base):
    def compile(self, *extra):
        self.run_main("--dir", self.dir, "--available-cash", "200000", "--date", DATE, *extra)
        return read(self.path("business-plan.md"))

    def test_h1_stripped_and_headings_demoted(self):
        plan = self.compile()
        self.assertTrue(plan.startswith("# Acme lunch boxes: business plan"))
        self.assertNotIn("\n# Board memo", plan)
        self.assertIn("### Votes", plan)
        self.assertIn("### Who it is for", plan)

    def test_code_fence_left_alone(self):
        plan = self.compile()
        self.assertIn("\n# this line is inside a code block and must not change", plan)

    def test_key_numbers_formatted_try(self):
        plan = self.compile()
        self.assertIn("₺240,00", plan)
        self.assertIn("₺655.500,00", plan)
        self.assertIn("month 5", plan)
        self.assertIn("KDV", plan)
        self.assertIn("confirm", plan.lower())

    def test_simulated_label_and_sections(self):
        plan = self.compile()
        self.assertIn("simulated upper bound, not customers", plan)
        self.assertIn("## The buyer panel", plan)
        self.assertIn("**Verdict: Profitable**", plan)
        summary = read(self.path("summary.md"))
        self.assertIn("Profitable", summary)
        self.assertIn("simulated", summary)

    def test_verdict_json_shape(self):
        self.compile()
        v = load(self.path("verdict.json"))
        for key in ("verdict", "gates", "missing", "currency"):
            self.assertIn(key, v)
        for g in v["gates"]:
            self.assertIsInstance(g["pass"], bool)
            self.assertIsInstance(g["value"], str)
            self.assertIsInstance(g["threshold"], str)

    def test_usd_plan(self):
        self.numbers(currency="USD", tax={"kind": "sales_tax", "rate": 0, "price_includes_tax": False,
                                          "as_of": "2026-10-01", "note": ""})
        self.panel(currency="USD")
        plan = self.compile()
        self.assertIn("$655,500.00", plan)


class TestMoney(unittest.TestCase):
    def test_formats(self):
        self.assertEqual(cp.fmt_money(12345.678, "TRY"), "₺12.345,68")
        self.assertEqual(cp.fmt_money(12345.678, "USD"), "$12,345.68")
        self.assertEqual(cp.fmt_money(-1234, "TRY"), "-₺1.234,00")
        self.assertEqual(cp.fmt_money(-0.001, "USD"), "$0.00")
        self.assertEqual(cp.fmt_money(1234.4, "TRY", decimals=0), "₺1.234")

    def test_pct(self):
        self.assertEqual(cp.fmt_pct(0.45, "TRY"), "%45,0")
        self.assertEqual(cp.fmt_pct(0.45, "USD"), "45.0%")


class TestCli(unittest.TestCase):
    def test_help(self):
        r = subprocess.run([sys.executable, SCRIPT, "--help"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        self.assertIn("--available-cash", r.stdout)

    def test_json_output(self):
        tmp = tempfile.mkdtemp()
        try:
            d = os.path.join(tmp, "acme")
            shutil.copytree(FIXTURE, d)
            r = subprocess.run([sys.executable, SCRIPT, "--dir", d, "--check", "--json", "--available-cash", "1e6"],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout)["verdict"], "Profitable")
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main(verbosity=1)
