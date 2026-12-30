#!/usr/bin/env python3
"""Smoke tests: python3 test_pricing_scripts.py"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_picker, wtp_analyzer, packaging_check, price_increase


class T(unittest.TestCase):
    def test_picker_deterministic(self):
        a = model_picker.score(model_picker.SAMPLE, "saas")
        self.assertEqual(a, model_picker.score(model_picker.SAMPLE, "saas"))
        self.assertEqual(len(a), 5)
        self.assertTrue(all(0 <= x["score"] <= 100 for x in a))
        api = model_picker.score({"industry": "API", "consumption_pattern": {"usage-based": 0.9, "seat-based": 0.1}}, "api")
        self.assertEqual(api[0]["model"], "usage_based")

    def test_psm_ordering_and_warning(self):
        r = wtp_analyzer.analyze(wtp_analyzer.sample(50))
        self.assertLessEqual(r["pmc"], r["opp"] + 1e-9)
        self.assertLess(r["pmc"], r["pme"])
        small = wtp_analyzer.analyze(wtp_analyzer.sample(10))
        self.assertTrue(any("below 30" in w for w in small["warnings"]))

    def test_packaging_flags(self):
        d = packaging_check.SAMPLE
        t = packaging_check.assign(d["features"], d["segments"])
        self.assertTrue(t["good"] and t["best"])
        fl = packaging_check.flags({"good": [], "better": t["better"], "best": t["best"]}, {"good": 49, "better": 149, "best": 499})
        self.assertTrue(any("empty tier" in f for f in fl))
        fl2 = packaging_check.flags(t, {"good": 49, "better": 149, "best": 0}, published_best=False)
        self.assertTrue(any("anchor" in f for f in fl2))

    def test_price_increase(self):
        r = price_increase.model(100, 100, 0.25, trial_to_paid=0.5, churn_pct=6)
        self.assertAlmostEqual(r["break_even_retention"], 0.8)
        full70 = [s for s in r["scenarios"] if s["rollout"] == "full base" and s["retention"] == 0.7][0]
        self.assertAlmostEqual(full70["mrr"], 8750.0)
        self.assertTrue(any("underpriced" in f for f in r["flags"]))
        self.assertTrue(any("fix churn" in f for f in r["flags"]))


if __name__ == "__main__":
    unittest.main()
