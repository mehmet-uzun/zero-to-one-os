#!/usr/bin/env python3
"""Tests for outreach_message_builder.py profile overrides (Instagram DM profile).
Run: python3 scripts/test_outreach_message_builder.py"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import outreach_message_builder as omb  # noqa: E402
import platform_profile  # noqa: E402

SCRIPT = os.path.join(HERE, "outreach_message_builder.py")
IG = os.path.join(HERE, "..", "..", "instagram-playbook", "assets", "dm_profile.json")
PARTS = {"recipient": "Sam", "specific_line": "Your reel about late sign-offs matched what broke for us in June.",
         "reason": "You asked for the clause wording in the comments.", "ask": "Want the full clause?"}


class Overrides(unittest.TestCase):
    def test_default_rules_unchanged(self):
        r = omb.build(PARTS, "dm", False, platform_profile.load())
        self.assertIn("One follow-up", r["followup_rule"])
        self.assertEqual(r["cap"], 1800)

    def test_instagram_profile(self):
        r = omb.build(PARTS, "dm", False, platform_profile.load(IG))
        self.assertEqual(r["cap"], 1000)
        self.assertIn("+4 days", r["followup_rule"])
        self.assertIn("acted first", r["send_rule"])

    def test_cap_enforced(self):
        long = dict(PARTS, reason="x " * 600)
        r = omb.build(long, "dm", False, platform_profile.load(IG))
        self.assertEqual(r["exit_code"], 3)

    def test_cli_bad_profile(self):
        p = subprocess.run([sys.executable, SCRIPT, "--sample", "--profile", "/nonexistent.json"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 4)

    def test_cli_json(self):
        p = subprocess.run([sys.executable, SCRIPT, "--type", "dm", "--recipient", "Sam", "--specific-line",
                            PARTS["specific_line"], "--reason", PARTS["reason"], "--profile", IG],
                           capture_output=True, text=True)
        self.assertEqual(json.loads(p.stdout)["cap"], 1000)


if __name__ == "__main__":
    unittest.main()
