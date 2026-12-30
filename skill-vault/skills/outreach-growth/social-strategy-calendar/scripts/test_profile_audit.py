#!/usr/bin/env python3
"""Tests for profile_audit.py: the Instagram rubric, fix-first order and the before/after delta.
Run: python3 scripts/test_profile_audit.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import profile_audit as pa  # noqa: E402

SCRIPT = os.path.join(HERE, "profile_audit.py")
EXAMPLE = os.path.join(HERE, "..", "assets", "example-profile.json")
IG_EXAMPLE = os.path.join(HERE, "..", "assets", "example-profile-instagram.json")

STRONG = {
    "name_field": "Dana | Proposal templates",
    "handle": "dana.proposals", "handle_same_elsewhere": True,
    "bio": "Proposal templates for freelance designers who want to win before the call.\n"
           "Used by 1,200 studios. Free sample at the link.",
    "links": 1, "link_matches_bio": True,
    "highlights": ["Pricing", "Results", "How it works", "About"], "highlights_oldest_days": 90,
    "pinned": 3, "pinned_jobs": ["proof", "offer", "intro"],
    "grid_covers_with_text": 8, "photo": True, "photo_face_close": True,
    "professional_account": True, "category_matches": True, "contact_works": True,
    "days_since_last_post": 3, "replied_recent_comments": True, "story_days_per_week": 5,
}
WEAK = {
    "name_field": "Dana", "handle": "d__ana_2019", "handle_same_elsewhere": False,
    "bio": "Entrepreneur | Coffee lover | Dog dad | Dreamer", "links": 11,
    "highlights": ["Random", "Life", "2023"], "pinned": 0, "grid_covers_with_text": 1,
    "photo": True, "photo_face_close": False, "professional_account": False,
    "days_since_last_post": 40, "story_days_per_week": 0,
}


def ig():
    return pa.load_platform("instagram")


class InstagramRubric(unittest.TestCase):
    def test_weights_sum_to_100(self):
        self.assertEqual(sum(c[1] for c in pa.RUBRICS["instagram"]), 100)
        self.assertEqual(len(pa.RUBRICS["instagram"]), 12)

    def test_strong_profile(self):
        r = pa.audit(STRONG, ig())
        self.assertEqual(r["rubric"], "instagram")
        self.assertGreaterEqual(r["score"], 80)
        self.assertEqual(r["exit_code"], 0)

    def test_weak_profile_and_fix_order(self):
        r = pa.audit(WEAK, ig())
        self.assertLess(r["score"], 50)
        self.assertEqual(r["exit_code"], 3)
        lost = [f["points_available"] for f in r["fixes_by_points_lost"]]
        self.assertEqual(lost, sorted(lost, reverse=True))
        labels = {c["check"] for c in r["checks"]}
        self.assertIn("pinned_three", labels)
        self.assertIn("name_field", labels)

    def test_name_field_cap(self):
        frac, detail = pa.eval_instagram("name_field", {"name_field": "Dana Acme | Proposal templates for studios"}, ig())
        self.assertLess(frac, 0.5)
        self.assertIn("30", detail)

    def test_generic_highlights_lose_points(self):
        good, _ = pa.eval_instagram("highlights", {"highlights": ["Pricing", "Results", "How it works", "About"]}, ig())
        bad, _ = pa.eval_instagram("highlights", {"highlights": ["Random", "Life", "Faves", "2022"]}, ig())
        self.assertGreater(good, bad)

    def test_link_menu(self):
        one, _ = pa.eval_instagram("link", {"links": 1, "link_matches_bio": True}, ig())
        menu, _ = pa.eval_instagram("link", {"links": 5}, ig())
        self.assertEqual(one, 1.0)
        self.assertLess(menu, 0.5)

    def test_linkedin_unchanged(self):
        with open(EXAMPLE, encoding="utf-8") as fh:
            prof = json.load(fh)
        r = pa.audit(prof, pa.load_platform("linkedin"))
        self.assertEqual((r["score"], r["verdict"]), (100, "STRONG"))
        self.assertNotIn("rubric", r)


class Cli(unittest.TestCase):
    def test_example_asset_and_delta(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
            json.dump(WEAK, fh)
            prev = fh.name
        try:
            p = subprocess.run([sys.executable, SCRIPT, "--platform", "instagram", "completeness", "--input",
                                IG_EXAMPLE, "--previous", prev], capture_output=True, text=True)
            data = json.loads(p.stdout)
            self.assertGreater(data["delta"]["change"], 0)
            self.assertEqual(data["delta"]["before"], pa.audit(WEAK, ig())["score"])
            p = subprocess.run([sys.executable, SCRIPT, "--platform", "instagram", "completeness", "--print-schema"],
                               capture_output=True, text=True)
            self.assertIn("name_field", json.loads(p.stdout))
            p = subprocess.run([sys.executable, SCRIPT, "--platform", "instagram", "--output", "human",
                                "completeness", "--input", IG_EXAMPLE], capture_output=True, text=True)
            self.assertIn("Fix first", p.stdout)
        finally:
            os.unlink(prev)


if __name__ == "__main__":
    unittest.main()
