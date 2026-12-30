import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import roas_calculator as rc  # noqa: E402


class CalculatorTests(unittest.TestCase):
    def test_break_even_and_profit(self):
        r = rc.calculate({"spend": 1000, "revenue": 4000, "conversions": 40, "margin_pct": 40})
        m = r["metrics"]
        self.assertEqual(m["roas"]["value"], 4.0)
        self.assertEqual(m["break_even_roas"]["value"], 2.5)
        self.assertEqual(m["contribution_after_ads"]["value"], 600.0)
        self.assertTrue(m["profitability"]["above_break_even"])
        self.assertEqual(m["cpa"]["value"], 25.0)
        self.assertEqual(m["break_even_cpa"]["value"], 40.0)

    def test_below_break_even_note_is_conditional(self):
        r = rc.calculate({"spend": 1000, "revenue": 1500, "conversions": 50, "margin_pct": 50})
        self.assertFalse(r["metrics"]["profitability"]["above_break_even"])
        self.assertTrue(any("conversion lag" in n for n in r["notes"]))

    def test_zero_denominator_is_explicit(self):
        r = rc.calculate({"spend": 500, "revenue": 0, "clicks": 0})
        self.assertIsNone(r["metrics"]["cpc"]["value"])
        self.assertIn("clicks is 0", r["metrics"]["cpc"]["reason"])
        self.assertTrue(any("broken tracking" in n for n in r["notes"]))

    def test_no_margin_skips_profit(self):
        r = rc.calculate({"spend": 100, "revenue": 300})
        self.assertNotIn("break_even_roas", r["metrics"])
        self.assertEqual(r["scenarios"], [])

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            rc.calculate({"spend": -1})
        with self.assertRaises(ValueError):
            rc.calculate({"spend": 10, "margin_pct": 120})
        with self.assertRaises(ValueError):
            rc.calculate({"spend": "10"})

    def test_scenarios(self):
        r = rc.calculate({"spend": 1000, "revenue": 3000, "margin_pct": 40})
        cases = {s["case"]: s for s in r["scenarios"]}
        self.assertFalse(cases["downside"]["above_break_even"])
        self.assertTrue(cases["upside"]["above_break_even"])

    def test_cli(self):
        script = os.path.join(HERE, "roas_calculator.py")
        ok = subprocess.run([sys.executable, script, "--spend", "5000", "--revenue", "18000", "--conversions", "120",
                             "--clicks", "2400", "--margin-pct", "40", "--json"], capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0)
        self.assertEqual(json.loads(ok.stdout)["metrics"]["roas"]["value"], 3.6)
        bad = subprocess.run([sys.executable, script, "--spend", "-5"], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)


if __name__ == "__main__":
    unittest.main()
