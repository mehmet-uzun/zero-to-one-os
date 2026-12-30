#!/usr/bin/env python3
"""Tests for post_performance_analyzer.py --video-audit (own short-video posts).
Run: python3 scripts/test_post_performance_analyzer.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import post_performance_analyzer as ppa  # noqa: E402

SCRIPT = os.path.join(HERE, "post_performance_analyzer.py")


def make_rows(n=12):
    rows = []
    for i in range(n):
        strong = i < 4
        views = 9000 + i * 100 if strong else 2000 + i * 50
        rows.append({
            "date": "2026-09-%02d" % (i + 1), "title": "reel %d" % i, "platform": "instagram",
            "format": "reel", "views": views, "reach": int(views * 0.8),
            "reactions": views // 40, "comments": 12, "shares": 60 if strong else 4,
            "saves": 30, "follows": 2 if i in (0, 1) else (40 if strong else 3),
            "non_follower_share": 70 if strong else 30, "hold_3s": 0.72 if strong else 0.31,
            "duration_s": 22 if strong else 48, "hook_formula": "Cost Confession" if strong else "Numbered With A Favourite",
        })
    return rows


class VideoAudit(unittest.TestCase):
    def test_rankings_and_ratios(self):
        a = ppa.video_audit(make_rows())
        self.assertEqual(a["posts"], 12)
        self.assertEqual(a["reach_source"], "reach")
        top = a["top_by_outlier"][0]
        self.assertGreater(top["outlier_multiple"], 3)
        self.assertAlmostEqual(top["sends_per_reach"], 60 / top["reach"], places=5)
        self.assertEqual(top["length_bucket"], "15-30s")
        self.assertEqual(len(a["top_by_outlier"]), 5)
        self.assertEqual(len(a["bottom_by_outlier"]), 5)

    def test_findings(self):
        a = ppa.video_audit(make_rows())
        kinds = {f["kind"] for f in a["findings"]}
        self.assertIn("hook", kinds)
        self.assertIn("profile", kinds)
        self.assertIn("formula", kinds)
        self.assertEqual(a["findings"][-1]["kind"], "timing")

    def test_floor_is_descriptive(self):
        a = ppa.video_audit(make_rows(8))
        self.assertEqual(a["findings"], [])
        self.assertIn("below", a["note"])

    def test_percent_and_fraction_inputs(self):
        rows = make_rows()
        for r in rows:
            r["hold_3s"] = r["hold_3s"] * 100
        a = ppa.video_audit(rows)
        self.assertLessEqual(a["top_by_outlier"][0]["hold_3s"], 1.0)

    def test_reach_fallback(self):
        rows = make_rows()
        for r in rows:
            r.pop("reach")
        a = ppa.video_audit(rows)
        self.assertEqual(a["reach_source"], "views")

    def test_cli(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
            json.dump(make_rows(), fh)
            path = fh.name
        try:
            p = subprocess.run([sys.executable, SCRIPT, "--input", path, "--video-audit"], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("video_audit", json.loads(p.stdout))
            p = subprocess.run([sys.executable, SCRIPT, "--input", path, "--video-audit", "--output", "human"],
                               capture_output=True, text=True)
            self.assertIn("Video audit", p.stdout)
            p = subprocess.run([sys.executable, SCRIPT, "--input", path], capture_output=True, text=True)
            self.assertNotIn("video_audit", json.loads(p.stdout))
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
