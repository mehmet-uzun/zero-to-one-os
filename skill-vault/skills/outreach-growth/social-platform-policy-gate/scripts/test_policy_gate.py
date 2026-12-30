#!/usr/bin/env python3
"""Tests for policy_gate.py: Instagram official-API rules, API writes, synthetic media, unverified limits.
Run: python3 scripts/test_policy_gate.py"""
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import policy_gate as pg  # noqa: E402

SCRIPT = os.path.join(HERE, "policy_gate.py")


def ids(r):
    return {x["id"] for x in r["refusals"]} | {x["id"] for x in r["constraints"]}


class InstagramRules(unittest.TestCase):
    def setUp(self):
        self.p = pg.load_profiles()

    def test_unofficial_api_refused(self):
        r = pg.evaluate("Use instagrapi with my session cookie to pull competitor reels on Instagram", self.p)
        self.assertEqual(r["verdict"], "REFUSE")
        self.assertIn("R2-SCRAPING", ids(r))
        self.assertIn("meta", r["platforms"])

    def test_logged_in_browser_refused(self):
        r = pg.evaluate("Drive my logged-in Instagram session in the browser and read every reel in the niche", self.p)
        self.assertEqual(r["verdict"], "REFUSE")

    def test_video_downloader_refused(self):
        r = pg.evaluate("Download their reels with yt-dlp and transcribe the hooks", self.p)
        self.assertIn("R2-SCRAPING", ids(r))

    def test_official_api_write_constrained(self):
        r = pg.evaluate("Publish the approved reel to our Instagram account through Composio at 19:00", self.p)
        self.assertEqual(r["verdict"], "CONSTRAIN")
        self.assertIn("C6-API-WRITE", ids(r))

    def test_reply_via_api_constrained(self):
        r = pg.evaluate("Reply to these comments on Instagram via the Graph API", self.p)
        self.assertIn("C6-API-WRITE", ids(r))

    def test_read_only_research_allowed(self):
        r = pg.evaluate("Read our own media insights and look up public professional accounts with business discovery",
                        self.p)
        self.assertEqual(r["verdict"], "ALLOW")

    def test_synthetic_media_constrained(self):
        r = pg.evaluate("Use an AI-generated video of a customer for the Instagram reel", self.p)
        self.assertIn("C7-SYNTHETIC-MEDIA", ids(r))

    def test_auto_reply_bot_still_refused(self):
        r = pg.evaluate("Set up a bot that auto-replies and auto-likes every comment on Instagram", self.p)
        self.assertEqual(r["verdict"], "REFUSE")
        self.assertIn("R1-AUTOMATION", ids(r))

    def test_unverified_level_and_limits(self):
        self.assertIn("unverified", self.p["evidence_levels"])
        claims = self.p["platforms"]["meta"]["claims"]
        unverified = [c for c in claims if c["evidence"] == "unverified"]
        self.assertGreaterEqual(len(unverified), 1)
        self.assertTrue(all(any(ch.isdigit() for ch in c["claim"]) or "window" in c["claim"] for c in unverified))
        limits = [c for c in claims if c["claim"].split(":")[0] in
                  ("Content publishing", "Hashtag search", "Rate limit", "Messaging", "Private reply to a comment")]
        self.assertEqual(len(limits), 5)
        for c in limits:
            self.assertIn(c["evidence"], ("official", "unverified"))
            if c["evidence"] == "official":
                self.assertIn("read ", c["source"])  # an official limit names the date it was read

    def test_every_platform_anchors_every_rule(self):
        for name, prof in self.p["platforms"].items():
            for rule in self.p["refuse_rules"]:
                self.assertIn(rule["id"], prof["anchors"], name)

    def test_standing_constraint_names_approval(self):
        text = " ".join(self.p["standing_constraints"]).lower()
        self.assertIn("approv", text)
        self.assertIn("read-only", text)

    def test_self_test_passes(self):
        p = subprocess.run([sys.executable, SCRIPT, "--self-test"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout)

    def test_missing_file_is_usage_error(self):
        p = subprocess.run([sys.executable, SCRIPT, "--input", "/nonexistent/plan.md"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)

    def test_empty_input_is_usage_error(self):
        p = subprocess.run([sys.executable, SCRIPT, "--text", "   "], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)


if __name__ == "__main__":
    unittest.main()
