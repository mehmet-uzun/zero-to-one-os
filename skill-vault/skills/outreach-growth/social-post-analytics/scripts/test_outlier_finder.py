#!/usr/bin/env python3
"""Tests for outlier_finder.py (metric choice, supplied baselines, size bands, hook formulas, thirds).
Run: python3 scripts/test_outlier_finder.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import outlier_finder as of  # noqa: E402

SCRIPT = os.path.join(HERE, "outlier_finder.py")
HOOKS = os.path.join(HERE, "..", "..", "social-video-ideation", "assets", "hook-formulas.json")


def rows_for(creator, base, spike_hook, followers, n=8, metric="views"):
    out = []
    for i in range(n):
        v = base * 8 if i == n - 1 else base + (i % 3) * base // 10
        hook = spike_hook if i == n - 1 else "a quiet note about the week %d" % i
        out.append({"creator": creator, "type": "short", "post_id": "%s-%d" % (creator, i),
                    "title": hook, "hook": hook, metric: v, "age_hours": 200, "followers": followers})
    return out


class Basics(unittest.TestCase):
    def test_existing_behaviour(self):
        res = of.analyse(of.sample(), 2.0)
        self.assertEqual(res["exit_code"], 0)
        self.assertEqual(res["outliers"][0]["multiple"] > 4, True)
        self.assertIn("band", res["outliers"][0])

    def test_metric_choice(self):
        rows = rows_for("acct_a", 100, "Nobody tells you the first 20 videos flop", 5000, metric="likes")
        self.assertEqual(of.analyse(rows, 2.0)["exit_code"], 3)
        res = of.analyse(rows, 2.0, metric="likes")
        self.assertEqual(res["exit_code"], 0)
        self.assertEqual(res["metric"], "likes")

    def test_supplied_median_baseline(self):
        rows = [{"creator": "acct_b", "type": "short", "post_id": "b1", "title": "x", "views": 9000,
                 "median": 1000, "age_hours": 100},
                {"creator": "acct_b", "type": "short", "post_id": "b2", "title": "y", "views": 1200,
                 "median": 1000, "age_hours": 100}]
        res = of.analyse(rows, 2.0)
        self.assertEqual(res["exit_code"], 0)
        o = res["outliers"][0]
        self.assertEqual(o["baseline_source"], "supplied")
        self.assertEqual(o["multiple"], 9.0)
        self.assertEqual(o["band"], "signal")

    def test_size_band(self):
        rows = rows_for("big", 10000, "Stop posting every day", 2000000) + rows_for("peer", 100, "Stop posting daily", 8000)
        res = of.analyse(rows, 2.0, own_followers=5000)
        bands = {o["creator"]: o["size_band"] for o in res["outliers"]}
        self.assertEqual(bands["big"], "outsized")
        self.assertEqual(bands["peer"], "comparable")


class Formulas(unittest.TestCase):
    def test_classification_and_thirds(self):
        rows = []
        for k in range(6):
            rows += rows_for("c%d" % k, 100 + k, "Nobody tells you the first %d reels flop" % (20 + k), 5000, n=6)
        formulas = of.load_formulas(HOOKS)
        self.assertEqual(len(formulas), 26)
        res = of.analyse(rows, 2.0, formulas=formulas)
        top = res["comparison"]["top_third"]["formulas"]
        self.assertEqual(top[0][0], "Nobody Tells You")
        self.assertIn("unclassified", res["comparison"])
        self.assertEqual(res["outliers"][0]["formula_id"], 3)
        self.assertFalse(res["sample"]["enough"])

    def test_turkish_formula(self):
        formulas = of.load_formulas(HOOKS)
        self.assertEqual(of.classify("Kimse sana ilk 20 videonun çakılacağını söylemiyor.", formulas)[0], 3)
        self.assertEqual(of.classify("Teklifler eskiden 4 saat sürüyordu, artık 15 dakika.", formulas)[0], 5)

    def test_sample_size_enough(self):
        rows = []
        for k in range(7):
            rows += rows_for("c%d" % k, 100, "Stop doing discovery calls", 5000, n=7)
        res = of.analyse(rows, 2.0)
        self.assertTrue(res["sample"]["enough"])


class Cli(unittest.TestCase):
    def test_cli_hooks_and_json(self):
        rows = []
        for k in range(3):
            rows += rows_for("c%d" % k, 100, "Steal this three-line follow-up", 4000)
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
            json.dump(rows, fh)
            path = fh.name
        try:
            p = subprocess.run([sys.executable, SCRIPT, "--input", path, "--hooks", "--output", "json",
                                "--own-followers", "4000"], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            data = json.loads(p.stdout)
            self.assertEqual(data["outliers"][0]["formula"], "The Steal")
            p = subprocess.run([sys.executable, SCRIPT, "--input", path, "--hooks", "/nonexistent.json"],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, 4)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
