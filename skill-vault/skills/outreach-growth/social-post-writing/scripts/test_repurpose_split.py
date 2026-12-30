#!/usr/bin/env python3
"""Tests for repurpose_split.py (pull inventory, Instagram format and week order).
Run: python3 scripts/test_repurpose_split.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import repurpose_split as rs  # noqa: E402

SCRIPT = os.path.join(HERE, "repurpose_split.py")


def run(args, stdin=None):
    p = subprocess.run([sys.executable, SCRIPT] + args, input=stdin, capture_output=True, text=True)
    return p.returncode, p.stdout


class Inventory(unittest.TestCase):
    def test_sample_inventory_counts(self):
        inv = rs.inventory(rs.SAMPLE_SOURCE)
        for key in ("claims", "numbers", "stories", "mechanisms", "mistakes", "lines"):
            self.assertIn(key, inv["counts"])
        self.assertGreaterEqual(inv["counts"]["numbers"], 3)
        self.assertGreaterEqual(inv["counts"]["mistakes"], 1)
        self.assertFalse(inv["thin"])

    def test_thin_source(self):
        inv = rs.inventory("We had a nice meeting. Everyone enjoyed it.")
        self.assertTrue(inv["thin"])

    def test_turkish_pulls(self):
        inv = rs.inventory("Geçen yıl teklif başına 4 saat harcıyorduk. Asıl hata şablonu her seferinde "
                           "sıfırdan yazmaktı. Çünkü kimse eski teklifleri bulamıyordu. Çoğu kişi bunun "
                           "bir yazılım sorunu olduğunu sanıyor, yanlış.")
        c = inv["counts"]
        self.assertGreaterEqual(c["numbers"], 1)
        self.assertGreaterEqual(c["mistakes"], 1)
        self.assertGreaterEqual(c["mechanisms"], 1)
        self.assertGreaterEqual(c["claims"], 1)


class InstagramTarget(unittest.TestCase):
    def test_formats_and_week_order(self):
        code, out = run(["--sample", "--target", "instagram", "--inventory"])
        self.assertIn(code, (0, 2))
        data = json.loads(out)
        fmts = {u["instagram_format"] for u in data["units"]}
        self.assertTrue(fmts <= {"reel", "carousel", "story-frame"})
        self.assertIn("carousel", fmts)
        order = data["week_order"]
        self.assertEqual(len(order), len(data["units"]))
        self.assertEqual(len({o["index"] for o in order}), len(order))
        self.assertEqual(order[-1]["format"], "carousel")
        self.assertEqual(order[0]["role"], "strongest claim first")
        self.assertIn("inventory", data)

    def test_default_output_unchanged_without_flags(self):
        code, out = run(["--sample"])
        data = json.loads(out)
        self.assertNotIn("week_order", data)
        self.assertNotIn("inventory", data)
        self.assertNotIn("instagram_format", data["units"][0])

    def test_bad_target(self):
        p = subprocess.run([sys.executable, SCRIPT, "--sample", "--target", "fax"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)

    def test_ledger_still_skips(self):
        with tempfile.TemporaryDirectory() as d:
            ledger = os.path.join(d, "ledger.json")
            run(["--sample", "--ledger", ledger, "--record", "0", "--platform", "instagram",
                 "--posted-on", "2026-10-01"])
            code, out = run(["--sample", "--ledger", ledger, "--target", "instagram"])
            data = json.loads(out)
            self.assertEqual(data["skipped_as_already_posted"], 1)
            self.assertNotIn(0, [o["index"] for o in data["week_order"]])


if __name__ == "__main__":
    unittest.main()
