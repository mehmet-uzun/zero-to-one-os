#!/usr/bin/env python3
"""Tests for post_lint.py (platform caption rules, search terms, declared keyword funnel).
Run: python3 scripts/test_post_lint.py"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import post_lint  # noqa: E402

SCRIPT = os.path.join(HERE, "post_lint.py")
EXAMPLE = os.path.join(HERE, "..", "assets", "example-post.md")

BODY = ("We lost a $6,400 deposit because one change order was never signed. Here is the clause we "
        "use now.\n\nPayment is due on delivery, not on sign-off. Sign-off is a mood, delivery is a date. "
        "We put it in section 4 of every client contract and nobody has argued with it since March.\n\n")


def ig():
    return post_lint.load_platform("instagram")


def checks(findings):
    return {f.get("check") for f in findings}


def blocking(findings):
    return [f for f in findings if f["severity"] == "blocking"]


class CaptionRules(unittest.TestCase):
    def test_opening_hashtag_is_major(self):
        f = post_lint.lint("#freelance " + BODY + "Save this for your next contract.", ig())
        self.assertIn("first-line-tag", checks(f))
        self.assertEqual([x for x in f if x.get("check") == "first-line-tag"][0]["severity"], "major")

    def test_tag_in_visible_window_and_filler(self):
        text = "Contract clause #freelance that saved $6,400 this year. " + BODY + "Save this.\n\n#viral #fyp"
        c = checks(post_lint.lint(text, ig()))
        self.assertIn("tags-in-visible-window", c)
        self.assertIn("filler-hashtags", c)

    def test_one_ask(self):
        none = post_lint.lint(BODY.strip(), ig())
        self.assertIn("no-ask", checks(none))
        two = post_lint.lint(BODY + "Save this for later. DM me for the template.", ig())
        self.assertIn("several-asks", checks(two))
        one = post_lint.lint(BODY + "Save this for your next contract.", ig())
        self.assertFalse({"no-ask", "several-asks"} & checks(one))

    def test_turkish_ask_counts(self):
        f = post_lint.lint(BODY + "Bir sonraki sözleşmen için kaydet.", ig())
        self.assertFalse({"no-ask", "several-asks"} & checks(f))

    def test_emoji_density(self):
        f = post_lint.lint("Deposit lost " + "\U0001F525" * 8 + " " + BODY[:120], ig())
        self.assertIn("emoji-density", checks(f))

    def test_link_policy_names_bio(self):
        f = post_lint.lint(BODY + "Read more at https://example.com/clause", ig())
        link = [x for x in f if "link" in x["finding"]]
        self.assertTrue(link)
        self.assertIn("bio", link[0]["fix"])

    def test_linkedin_unchanged(self):
        with open(EXAMPLE, encoding="utf-8") as fh:
            text = fh.read()
        s, verdict, code = post_lint.score(post_lint.lint(text, post_lint.load_platform("linkedin")))
        self.assertEqual((verdict, code), ("SHIP", 0))
        s, verdict, code = post_lint.score(post_lint.lint(post_lint.SAMPLE_POST, post_lint.load_platform("linkedin")))
        self.assertEqual(s, 100)


class SearchTerms(unittest.TestCase):
    def test_keywords(self):
        f = post_lint.lint(BODY, ig(), keywords=["client contract", "freelance pricing"])
        part = [x for x in f if x.get("check") == "search-terms"]
        self.assertEqual(part[0]["severity"], "warning")
        f = post_lint.lint(BODY, ig(), keywords=["wedding photography"])
        self.assertEqual([x for x in f if x.get("check") == "search-terms"][0]["severity"], "major")
        f = post_lint.lint(BODY, ig(), keywords=["client contract"])
        self.assertNotIn("search-terms", checks(f))


class KeywordFunnel(unittest.TestCase):
    TEXT = BODY + "Comment CLAUSE and I'll send you the full wording."

    def test_without_declaration_bait_blocks(self):
        f = post_lint.lint(self.TEXT, ig())
        self.assertTrue(blocking(f))

    def test_declared_keyword_downgrades(self):
        f = post_lint.lint(self.TEXT, ig(), keyword_cta="CLAUSE")
        self.assertFalse(blocking(f))
        self.assertIn("keyword-funnel", checks(f))

    def test_untypable_keyword_blocks(self):
        f = post_lint.lint(self.TEXT, ig(), keyword_cta="the clause")
        self.assertIn("keyword-not-typable", checks(blocking(f)))

    def test_other_bait_still_blocks(self):
        f = post_lint.lint(self.TEXT + " Tag someone who needs this.", ig(), keyword_cta="CLAUSE")
        self.assertTrue(blocking(f))

    def test_platform_without_permission(self):
        f = post_lint.lint(self.TEXT, post_lint.load_platform("linkedin"), keyword_cta="CLAUSE")
        self.assertTrue(blocking(f))
        self.assertIn("keyword-funnel-not-allowed", checks(f))


class Cli(unittest.TestCase):
    def test_visible_window_in_stats_and_human(self):
        p = subprocess.run([sys.executable, SCRIPT, "--platform", "instagram", "--text", BODY * 2,
                            "--output", "json"], capture_output=True, text=True)
        data = json.loads(p.stdout)
        self.assertEqual(len(data["stats"]["visible"]), 125)
        self.assertTrue(data["stats"]["truncated"])
        p = subprocess.run([sys.executable, SCRIPT, "--platform", "instagram", "--text", BODY * 2,
                            "--output", "human"], capture_output=True, text=True)
        self.assertIn("WHAT THE FEED SHOWS", p.stdout)

    def test_cli_flags(self):
        p = subprocess.run([sys.executable, SCRIPT, "--platform", "instagram", "--text",
                            KeywordFunnel.TEXT, "--keyword-cta", "CLAUSE", "--keywords", "client contract"],
                           capture_output=True, text=True)
        data = json.loads(p.stdout)
        self.assertNotEqual(data["verdict"], "REWRITE")
        self.assertFalse([x for x in data["findings"] if x["severity"] == "blocking"])

    def test_bad_input(self):
        p = subprocess.run([sys.executable, SCRIPT, "--input", "/nonexistent/draft.md"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 4)


if __name__ == "__main__":
    unittest.main()
