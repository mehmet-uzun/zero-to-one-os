#!/usr/bin/env python3
"""Tests for hook_screen.py (weak-hook screen, never a prediction).
Run: python3 scripts/test_hook_screen.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hook_screen as hs  # noqa: E402

SCRIPT = os.path.join(HERE, "hook_screen.py")


def run(*args, stdin=None):
    p = subprocess.run([sys.executable, SCRIPT] + list(args), input=stdin, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


class Screen(unittest.TestCase):
    def test_greeting_is_dealbreaker(self):
        r = hs.screen("Hey guys, today I wanted to talk about content strategy")
        self.assertEqual(r["verdict"], "WEAK")
        self.assertTrue(r["dealbreakers"])

    def test_concrete_hook_clears(self):
        r = hs.screen("We lost $6,400 because of one unsigned change order.")
        self.assertEqual(r["verdict"], "CLEAR", r)
        self.assertGreaterEqual(r["score"], 70)

    def test_turkish_hooks(self):
        weak = hs.screen("Merhaba arkadaşlar, bugün size içerik stratejisinden bahsedeceğim")
        self.assertEqual(weak["verdict"], "WEAK")
        good = hs.screen("Tek bir imzasız değişiklik bize 6.400 lira kaybettirdi.")
        self.assertGreater(good["score"], weak["score"])
        self.assertNotEqual(good["verdict"], "WEAK")

    def test_preamble_and_stop_scrolling(self):
        self.assertTrue(hs.screen("Stop scrolling if you want to grow on Instagram")["dealbreakers"])
        self.assertTrue(hs.screen("In this video I'm going to show you my morning routine")["dealbreakers"])
        self.assertTrue(hs.screen("Bu videoda size sabah rutinimi göstereceğim")["dealbreakers"])

    def test_hashtag_and_emoji(self):
        r = hs.screen("Three pricing mistakes #freelance \U0001F525")
        self.assertGreaterEqual(len(r["dealbreakers"]), 2)

    def test_long_hook_loses_length(self):
        r = hs.screen("This is a story about how over the course of many years I slowly figured out what my clients "
                      "actually wanted from the proposals that I kept sending them every week")
        self.assertLess(r["checks"]["LENGTH"]["score"], 50)

    def test_formula_named(self):
        formulas = hs.load_formulas(hs.DEFAULT_FORMULAS)
        r = hs.screen("Nobody tells you that your first 20 videos are supposed to flop.", formulas)
        self.assertEqual(r["formula_id"], 3)

    def test_ranking_and_limitation_in_json(self):
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as fh:
            fh.write("Hey everyone, welcome back\nWe lost $6,400 because of one unsigned change order.\n")
            path = fh.name
        try:
            code, out, _ = run(path)
            self.assertEqual(code, 0)
            data = json.loads(out)
            self.assertIn("not a prediction", data["limitation"])
            self.assertEqual(data["hooks"][0]["hook"].startswith("We lost"), True)
            code, out, _ = run(path, "--output", "human")
            self.assertIn("LIMITATION", out)
        finally:
            os.unlink(path)

    def test_exit_codes(self):
        self.assertEqual(run("--hook", "Hey guys, welcome to my channel")[0], 1)
        self.assertEqual(run("-", stdin="  \n")[0], 2)
        self.assertEqual(run("/nonexistent/hooks.txt")[0], 2)
        self.assertEqual(run("--hook", "x", "--formulas", "/nonexistent.json")[0], 2)


if __name__ == "__main__":
    unittest.main()
