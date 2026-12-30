#!/usr/bin/env python3
"""Tests for beats.py. Run: python3 scripts/test_beats.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import beats  # noqa: E402

SCRIPT = os.path.join(HERE, "beats.py")

LONG_MIDDLE = (
    "Here is the clause we now add to every agreement before any work starts and it has saved us "
    "more than once this year, and I want to walk you through exactly why it matters so much."
)
GOOD = "\n".join([
    "We lost $6,400 on one unsigned change order.",
    LONG_MIDDLE,
    "Clause 4. Payment on delivery, not on sign-off.",
    "Sign-off is a mood. Delivery is a date.",
    "That one line is worth $6,400 to us.",
])


def run_cli(args, stdin=None):
    p = subprocess.run([sys.executable, SCRIPT] + args, input=stdin, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


class BeatSheet(unittest.TestCase):
    def test_words_keep_money_as_one_word(self):
        self.assertEqual(beats.words("We lost $6,400 today."), ["We", "lost", "$6400", "today"])

    def test_turkish_words_are_counted(self):
        self.assertEqual(len(beats.words("Teklifler eskiden dört saat sürüyordu.")), 5)

    def test_long_beat_flagged_and_loop_found(self):
        a = beats.analyse(GOOD, wpm=165, target=30)
        long_beats = [b["n"] for b in a["beats"] if "long_beat" in b["flags"]]
        self.assertEqual(long_beats, [2])
        self.assertIn("long_beat", a["fix_flags"])
        self.assertTrue(a["loop"]["found"])
        self.assertIn("$6400", a["loop"]["words"])
        self.assertEqual(a["beats"][0]["label"], "HOOK")
        self.assertEqual(a["beats"][-1]["label"], "CTA")

    def test_slow_hook_flagged(self):
        a = beats.analyse("So today I want to talk a little bit about how we think about pricing for clients.\n"
                          "Price on delivery.", wpm=165)
        self.assertIn("hook_over_window", a["fix_flags"])
        self.assertGreater(a["beats"][0]["dur"], beats.HOOK_WINDOW)

    def test_abstract_run_flagged(self):
        a = beats.analyse("We lost 3 clients.\nit was hard\nwe kept going\nwe learned a lot\nthat is all", wpm=165)
        self.assertIn("abstract_run", a["fix_flags"])

    def test_clean_script_has_no_fix_flags(self):
        a = beats.analyse("We lost 3 clients in May.\nOne clause fixed it.\nPay on delivery, 30 days.\n"
                          "Three clients came back.", wpm=165, target=8)
        self.assertEqual(a["fix_flags"], [])

    def test_wpm_changes_duration(self):
        slow = beats.analyse(GOOD, wpm=120)["total_seconds"]
        fast = beats.analyse(GOOD, wpm=200)["total_seconds"]
        self.assertGreater(slow, fast)

    def test_target_note(self):
        a = beats.analyse(GOOD, wpm=165, target=60)
        self.assertEqual(a["target_status"], "under")

    def test_cli_json_and_exit_codes(self):
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as fh:
            fh.write(GOOD)
            path = fh.name
        try:
            code, out, _ = run_cli([path, "--target", "30"])
            self.assertEqual(code, 1)
            data = json.loads(out)
            self.assertIn("beats", data)
            code, out, _ = run_cli([path, "--output", "human"])
            self.assertIn("BEAT SHEET", out)
        finally:
            os.unlink(path)

    def test_cli_bad_input_exit_2(self):
        code, _, err = run_cli(["-"], stdin="   \n")
        self.assertEqual(code, 2)
        code, _, _ = run_cli(["/nonexistent/script.txt"])
        self.assertEqual(code, 2)
        code, _, _ = run_cli(["--text", "a line", "--wpm", "0"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
