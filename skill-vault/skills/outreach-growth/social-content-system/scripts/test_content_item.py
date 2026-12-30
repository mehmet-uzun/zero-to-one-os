#!/usr/bin/env python3
"""Tests for content_item.py: schema validation, readiness, mark-ready, evidence-bound transitions, listing.
The z2o-outreach-growth evidence, migrate and schema field tests live in tests/test_content_item.py at the repo root.
Run: python3 scripts/test_content_item.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import content_item as ci  # noqa: E402

SCRIPT = os.path.join(HERE, "content_item.py")
EXAMPLE = os.path.join(HERE, "..", "assets", "example-item.json")


def run(*args):
    p = subprocess.run([sys.executable, SCRIPT] + list(args), capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def ready_item(root, item_id="2026-10-27-reel-clause"):
    code, out, err = run("init", "--root", root, "--id", item_id, "--platform", "instagram", "--format", "reel",
                         "--objective", "Explain the delivery clause and earn saves", "--account", "acme.studio",
                         "--connector", "z2o-outreach-growth")
    assert code == 0, err
    path = os.path.join(root, "items", item_id, "item.json")
    with open(path, encoding="utf-8") as fh:
        item = json.load(fh)
    os.makedirs(os.path.join(root, "items", item_id, "assets"), exist_ok=True)
    with open(os.path.join(root, "items", item_id, "assets", "cover.png"), "wb") as fh:
        fh.write(b"fake-png-bytes")
    item.update({
        "audience": "Freelance designers who send proposals",
        "hook": {"spoken": "We lost $6,400 on one unsigned change order.", "on_screen": "$6,400 MISTAKE",
                 "formula_id": 1},
        "copy": "We lost $6,400 on one unsigned change order. Here is the clause we use now.",
        "caption": "Payment on delivery, not on sign-off. Save this for your next contract.",
        "hashtags": ["#freelancedesign", "#contracts"],
        "cta": {"type": "save"},
        "assets": [{"type": "cover", "path": "assets/cover.png", "source": "own", "alt_text": "Text card: $6,400 mistake"}],
        "video": {"script": "script.txt", "beats": "beats.json", "duration": 24.5, "captions": "captions.srt"},
        "schedule": {"datetime": "2026-10-27T19:00:00+03:00", "timezone": "Europe/Istanbul"},
    })
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(item, fh, indent=2)
    return path


def write_units(social, rows):
    os.makedirs(os.path.join(social, "public"), exist_ok=True)
    with open(os.path.join(social, "public", "units.json"), "w", encoding="utf-8") as fh:
        json.dump(rows, fh)


def unit_row(path, state, approval_id="appr-1", binding="b" * 64):
    item = load(path)
    return {"unit_id": item["id"] + "--acme-ig", "item_id": item["id"], "state": state, "approval_id": approval_id,
            "binding_sha256": binding, "item_payload_hash": ci.payload_hash(item, os.path.dirname(path))}


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


class Schema(unittest.TestCase):
    def test_example_is_valid(self):
        code, out, err = run("validate", EXAMPLE)
        self.assertEqual(code, 0, out + err)

    def test_schema_errors(self):
        item = load(EXAMPLE)
        item["status"] = "live"
        item["id"] = "Bad ID"
        del item["objective"]
        errs = ci.schema_errors(item, ci.load_schema())
        joined = " ".join(errs)
        self.assertIn("status", joined)
        self.assertIn("id", joined)
        self.assertIn("objective", joined)

    def test_unknown_top_level_field(self):
        item = load(EXAMPLE)
        item["caption_text"] = "typo field"
        self.assertTrue(ci.schema_errors(item, ci.load_schema()))

    def test_init_bad_value_and_help(self):
        with tempfile.TemporaryDirectory() as d:
            code, _, _ = run("init", "--root", d, "--id", "abc-1", "--platform", "myspace", "--format", "reel",
                             "--objective", "x x x")
            self.assertEqual(code, 2)
        self.assertEqual(run("--help")[0], 0)
        self.assertEqual(run("transition")[0], 2)

    def test_bad_input_exit_2(self):
        self.assertEqual(run("validate", "/nonexistent/item.json")[0], 2)
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            fh.write("{not json")
            bad = fh.name
        try:
            self.assertEqual(run("validate", bad)[0], 2)
        finally:
            os.unlink(bad)


class Flow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.path = ready_item(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_init_refuses_duplicate(self):
        code, _, _ = run("init", "--root", self.root, "--id", "2026-10-27-reel-clause", "--platform", "instagram",
                         "--format", "reel", "--objective", "again")
        self.assertEqual(code, 3)

    def test_review_needs_alt_text(self):
        item = load(self.path)
        item["assets"][0]["alt_text"] = ""
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(item, fh)
        code, out, _ = run("transition", self.path, "--to", "review")
        self.assertEqual(code, 3)
        self.assertIn("alt", out)

    def test_licensed_asset_needs_license(self):
        item = load(self.path)
        item["assets"].append({"type": "image", "path": "assets/stock.jpg", "source": "stock", "alt_text": "Desk"})
        problems = ci.readiness(item, "review", os.path.dirname(self.path))
        self.assertTrue(any("license" in p for p in problems))

    def test_full_path_to_published(self):
        social = os.path.join(self.root, "social-state")
        self.assertEqual(run("transition", self.path, "--to", "review")[0], 0)
        code, out, _ = run("mark-ready", self.path, "--by", "Editor")
        self.assertEqual(code, 3, "mark-ready must refuse without policy and review checks")
        self.assertEqual(run("check", self.path, "--name", "policy", "--verdict", "CONSTRAIN",
                             "--tool", "policy_gate.py")[0], 0)
        self.assertEqual(run("check", self.path, "--name", "review", "--verdict", "PASS",
                             "--tool", "content-publish-reviewer")[0], 0)
        code, out, err = run("mark-ready", self.path, "--by", "Editor")
        self.assertEqual(code, 0, out + err)
        item = load(self.path)
        self.assertEqual(item["status"], "ready")
        self.assertEqual(item["approvals"], [])
        self.assertEqual(item["history"][-1]["payload_hash"], ci.payload_hash(item, os.path.dirname(self.path)))
        code, out, _ = run("transition", self.path, "--to", "scheduled", "--ref", "job-123")
        self.assertEqual(code, 3, "scheduled needs z2o-outreach-growth evidence")
        write_units(social, [unit_row(self.path, "approved")])
        ev = ["--z2o-outreach-growth-approval", "appr-1", "--binding-sha", "b" * 64, "--social-dir", social]
        self.assertEqual(run("transition", self.path, "--to", "scheduled", *ev)[0], 0)
        write_units(social, [unit_row(self.path, "published")])
        self.assertEqual(run("transition", self.path, "--to", "published", "--ref", "https://example.com/p/abc", *ev)[0], 0)
        item = load(self.path)
        self.assertEqual(item["status"], "published")
        self.assertEqual(item["links"]["published_url"], "https://example.com/p/abc")
        self.assertEqual(item["am_social_approvals"][-1]["approval_id"], "appr-1")
        self.assertEqual(run("transition", self.path, "--to", "review")[0], 3)

    def _approve(self):
        """Mark ready and write an approved z2o-outreach-growth unit row; returns the evidence arguments."""
        run("transition", self.path, "--to", "review")
        run("check", self.path, "--name", "policy", "--verdict", "ALLOW")
        run("check", self.path, "--name", "review", "--verdict", "WARN")
        code, out, err = run("mark-ready", self.path, "--by", "Editor")
        self.assertEqual(code, 0, out + err)
        social = os.path.join(self.root, "social-state")
        write_units(social, [unit_row(self.path, "approved")])
        return ["--z2o-outreach-growth-approval", "appr-1", "--binding-sha", "b" * 64, "--social-dir", social]

    def test_publish_refused_without_approval(self):
        run("transition", self.path, "--to", "review")
        code, out, _ = run("transition", self.path, "--to", "published", "--ref", "123")
        self.assertEqual(code, 3)

    def test_policy_refuse_blocks_mark_ready(self):
        run("transition", self.path, "--to", "review")
        run("check", self.path, "--name", "policy", "--verdict", "REFUSE")
        run("check", self.path, "--name", "review", "--verdict", "PASS")
        self.assertEqual(run("mark-ready", self.path, "--by", "Editor")[0], 3)
        self.assertEqual(run("approve", self.path, "--by", "Account holder")[0], 3)

    def test_edit_after_approval_blocks_schedule(self):
        ev = self._approve()
        item = load(self.path)
        item["caption"] += " Edited after approval."
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(item, fh)
        code, out, _ = run("transition", self.path, "--to", "scheduled", *ev)
        self.assertEqual(code, 3)
        self.assertIn("payload", out.lower())
        self.assertEqual(run("validate", self.path)[0], 3)

    def test_asset_change_after_approval_blocks(self):
        ev = self._approve()
        with open(os.path.join(os.path.dirname(self.path), "assets", "cover.png"), "wb") as fh:
            fh.write(b"regenerated")
        self.assertEqual(run("transition", self.path, "--to", "scheduled", *ev)[0], 3)

    def test_time_change_after_approval_blocks(self):
        ev = self._approve()
        item = load(self.path)
        item["schedule"]["datetime"] = "2026-10-28T19:00:00+03:00"
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(item, fh)
        self.assertEqual(run("transition", self.path, "--to", "scheduled", *ev)[0], 3)

    def test_reject_returns_to_draft(self):
        run("transition", self.path, "--to", "review")
        self.assertEqual(run("reject", self.path, "--by", "Account holder", "--note", "Fix the hook")[0], 0)
        item = load(self.path)
        self.assertEqual(item["status"], "draft")
        self.assertEqual(item["approvals"][-1]["decision"], "changes-requested")

    def test_list_by_status(self):
        ready_item(self.root, "2026-10-28-carousel-steps")
        self._approve()
        code, out, _ = run("list", "--root", self.root, "--status", "ready")
        self.assertEqual(code, 0)
        rows = json.loads(out)["items"]
        self.assertEqual([r["id"] for r in rows], ["2026-10-27-reel-clause"])
        code, out, _ = run("list", "--root", self.root)
        self.assertEqual(len(json.loads(out)["items"]), 2)
        code, out, _ = run("list", "--root", self.root, "--output", "human")
        self.assertIn("ready", out)
        self.assertEqual(run("list", "--root", os.path.join(self.root, "missing"))[0], 2)


if __name__ == "__main__":
    unittest.main()
