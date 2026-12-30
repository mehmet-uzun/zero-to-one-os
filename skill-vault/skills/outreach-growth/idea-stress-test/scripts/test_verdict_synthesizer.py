#!/usr/bin/env python3
"""Tests for verdict_synthesizer.py: the five-role panel mode and the lens board mode.

Run: python3 test_verdict_synthesizer.py
"""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import verdict_synthesizer as vs  # noqa: E402

EM_DASH = chr(0x2014)


def memo(lens, score, vote, risks=None, conditions=None, **extra):
    m = {
        "schema": "lens-board-memo/1",
        "lens": lens,
        "score": score,
        "vote": vote,
        "strong": ["clear buyer"],
        "risks": risks if risks is not None else [
            {"key": lens + "-risk", "risk": "a risk", "evidence": "ASSUMPTION"}],
        "questions": ["who pays first?"],
        "conditions": conditions if conditions is not None else [],
    }
    m.update(extra)
    return m


def cond(key, text="do the thing", answered_by="synthetic-buyer-panel"):
    return {"key": key, "condition": text, "test": "a test with a pass line",
            "answered_by": answered_by}


def run_main(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = vs.main(argv)
        except SystemExit as e:  # argparse errors
            code = e.code
    return code, out.getvalue(), err.getvalue()


class RolePanelMode(unittest.TestCase):
    """Characterization of the existing five-role behavior; must not change."""

    def test_sample_is_reshape(self):
        r = vs.synthesize(**vs.SAMPLE)
        self.assertEqual(r["composite_score"], 5.65)
        self.assertEqual(r["verdict"], "RESHAPE")
        self.assertEqual(r["confidence"], "medium")
        self.assertIsNotNone(r["tension"])

    def test_clean_go(self):
        r = vs.synthesize(critic=8, champion=8, analyst=8, investigator=8, customer=8)
        self.assertEqual(r["verdict"], "GO")
        self.assertEqual(r["confidence"], "high")
        self.assertEqual(r["gates_triggered"], [])

    def test_demand_gate_downgrades_go(self):
        r = vs.synthesize(critic=10, champion=10, analyst=10, investigator=10, customer=3)
        self.assertEqual(r["verdict"], "RESHAPE")
        self.assertTrue(r["gate_downgraded_go"])

    def test_evidence_gate(self):
        r = vs.synthesize(critic=8, champion=8, analyst=8, investigator=8, customer=8,
                          evidence="weak")
        self.assertEqual(r["verdict"], "RESHAPE")
        self.assertEqual(r["confidence"], "medium")

    def test_kill_on_missing_buyer(self):
        r = vs.synthesize(critic=5, champion=6, analyst=5, investigator=4, customer=2)
        self.assertEqual(r["verdict"], "KILL")

    def test_cli_missing_scores_exit_2(self):
        code, _, _ = run_main(["--critic", "4"])
        self.assertEqual(code, 2)

    def test_cli_json(self):
        code, out, _ = run_main(["--sample", "--output-format", "json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["verdict"], "RESHAPE")

    def test_no_em_dash_in_output(self):
        r = vs.synthesize(critic=2, champion=10, analyst=2, investigator=10, customer=2,
                          evidence="unknown")
        text = json.dumps(r, ensure_ascii=False) + vs.render_human(r)
        self.assertNotIn(EM_DASH, text)


class LensBoardValidation(unittest.TestCase):

    def good(self):
        return [memo("offers", 7, "FUND IF", conditions=[cond("prove-pay")]),
                memo("monopoly", 6, "FUND"),
                memo("product", 8, "FUND")]

    def test_valid_board_passes(self):
        vs.validate_memos(self.good())

    def test_missing_lens_rejected(self):
        with self.assertRaises(ValueError):
            vs.validate_memos(self.good()[:2])

    def test_duplicate_lens_rejected(self):
        m = self.good()
        m[2]["lens"] = "offers"
        with self.assertRaises(ValueError):
            vs.validate_memos(m)

    def test_score_out_of_range(self):
        m = self.good()
        m[0]["score"] = 11
        with self.assertRaises(ValueError):
            vs.validate_memos(m)

    def test_zero_score_allowed(self):
        m = self.good()
        m[1]["score"] = 0
        m[1]["vote"] = "PASS"
        vs.validate_memos(m)

    def test_bad_vote(self):
        m = self.good()
        m[1]["vote"] = "MAYBE"
        with self.assertRaises(ValueError):
            vs.validate_memos(m)

    def test_fund_if_needs_condition(self):
        m = self.good()
        m[0]["conditions"] = []
        with self.assertRaises(ValueError):
            vs.validate_memos(m)

    def test_risks_one_to_three(self):
        m = self.good()
        m[0]["risks"] = []
        with self.assertRaises(ValueError):
            vs.validate_memos(m)
        m[0]["risks"] = [{"key": "k%d" % i, "risk": "r", "evidence": "ASSUMPTION"}
                         for i in range(4)]
        with self.assertRaises(ValueError):
            vs.validate_memos(m)

    def test_vote_changed_needs_reason(self):
        m = self.good()
        m[1]["rebuttal"] = {"prior_vote": "PASS", "vote_changed": True,
                            "changed_because": "", "responses": []}
        with self.assertRaises(ValueError):
            vs.validate_memos(m)

    def test_wrong_schema(self):
        m = self.good()
        m[2]["schema"] = "something/2"
        with self.assertRaises(ValueError):
            vs.validate_memos(m)


class LensBoardDecision(unittest.TestCase):

    def test_votes_do_not_decide(self):
        # Every lens votes FUND, but Offers (demand) is at 3: demand gate vetoes GO.
        memos = [memo("offers", 3, "FUND"), memo("monopoly", 10, "FUND"),
                 memo("product", 10, "FUND")]
        r = vs.synthesize_lens_board(memos)
        self.assertNotEqual(r["verdict"], "GO")
        self.assertEqual(r["descriptive"]["votes"]["FUND"], 3)
        self.assertTrue(any("DEMAND" in g for g in r["gates_triggered"]))
        self.assertIn("descriptive", r["descriptive"]["note"].lower())
        self.assertIsNotNone(r["vote_verdict_note"])

    def test_weights_from_verdict_method(self):
        memos = [memo("offers", 8, "FUND"), memo("monopoly", 6, "FUND"),
                 memo("product", 7, "FUND")]
        r = vs.synthesize_lens_board(memos)
        # offers->customer 0.30, monopoly->investigator 0.20, product->analyst 0.15,
        # renormalized over 0.65
        expected = round((8 * 0.30 + 6 * 0.20 + 7 * 0.15) / 0.65, 2)
        self.assertEqual(r["composite_score"], expected)
        self.assertEqual(r["mapping"]["offers"], "customer")
        self.assertEqual(r["verdict"], "GO")

    def test_mean_is_descriptive_and_differs(self):
        memos = [memo("offers", 2, "PASS"), memo("monopoly", 9, "FUND"),
                 memo("product", 9, "FUND")]
        r = vs.synthesize_lens_board(memos)
        self.assertAlmostEqual(r["descriptive"]["mean_score"], 6.67, places=2)
        self.assertNotEqual(r["composite_score"], r["descriptive"]["mean_score"])
        self.assertEqual(r["verdict"], "RESHAPE")

    def test_fatal_flaw_gate_any_lens(self):
        memos = [memo("offers", 10, "FUND"), memo("monopoly", 2, "PASS"),
                 memo("product", 10, "FUND")]
        r = vs.synthesize_lens_board(memos)
        self.assertEqual(r["verdict"], "RESHAPE")
        self.assertTrue(any("FATAL" in g for g in r["gates_triggered"]))
        self.assertTrue(r["gate_downgraded_go"])

    def test_broken_logic_gate_product(self):
        memos = [memo("offers", 9, "FUND"), memo("monopoly", 9, "FUND"),
                 memo("product", 2, "PASS")]
        r = vs.synthesize_lens_board(memos)
        self.assertTrue(any("BROKEN-LOGIC" in g for g in r["gates_triggered"]))
        self.assertNotEqual(r["verdict"], "GO")

    def test_evidence_gate(self):
        memos = [memo("offers", 8, "FUND"), memo("monopoly", 8, "FUND"),
                 memo("product", 8, "FUND")]
        r = vs.synthesize_lens_board(memos, evidence="unknown")
        self.assertEqual(r["verdict"], "RESHAPE")

    def test_tension_and_confidence(self):
        memos = [memo("offers", 9, "FUND"), memo("monopoly", 4, "PASS"),
                 memo("product", 8, "FUND")]
        r = vs.synthesize_lens_board(memos)
        self.assertEqual(r["score_spread"], 5)
        self.assertEqual(r["confidence"], "medium")
        self.assertIsNotNone(r["tension"])

    def test_shared_risks_first_and_conditions_merged(self):
        shared = {"key": "no-distribution", "risk": "no channel", "evidence": "ASSUMPTION"}
        memos = [
            memo("offers", 6, "FUND IF", risks=[
                {"key": "weak-proof", "risk": "no proof", "evidence": "ASSUMPTION"}, shared],
                conditions=[cond("prove-pay", "show 10 paid pre-orders")]),
            memo("monopoly", 5, "FUND IF", risks=[shared],
                 conditions=[cond("prove-pay", "ten prepaid orders"),
                             cond("first-100", "name the first 100 channel",
                                  "competitive-intelligence")]),
            memo("product", 7, "FUND"),
        ]
        r = vs.synthesize_lens_board(memos)
        self.assertEqual(r["shared_risks"][0]["key"], "no-distribution")
        self.assertEqual(sorted(r["shared_risks"][0]["raised_by"]), ["monopoly", "offers"])
        keys = [c["key"] for c in r["conditions"]]
        self.assertEqual(keys, ["prove-pay", "first-100"])
        self.assertEqual(r["conditions"][0]["id"], "C1")
        self.assertEqual(sorted(r["conditions"][0]["raised_by"]), ["monopoly", "offers"])
        self.assertEqual(r["conditions"][0]["status"], "open")

    def test_capitulation_warning(self):
        reb = {"prior_vote": "PASS", "vote_changed": True,
               "changed_because": "offers memo showed prepaid orders", "responses": []}
        memos = [memo("offers", 8, "FUND"),
                 memo("monopoly", 7, "FUND", rebuttal=dict(reb)),
                 memo("product", 7, "FUND", rebuttal=dict(reb))]
        r = vs.synthesize_lens_board(memos)
        self.assertIn("POSSIBLE_CAPITULATION", r["warnings"])

    def test_no_em_dash(self):
        memos = [memo("offers", 1, "PASS"), memo("monopoly", 1, "PASS"),
                 memo("product", 1, "PASS")]
        r = vs.synthesize_lens_board(memos, evidence="weak")
        text = json.dumps(r, ensure_ascii=False) + vs.render_lens_human(r)
        self.assertNotIn(EM_DASH, text)


class ConditionsFile(unittest.TestCase):

    def test_build_conditions_schema(self):
        memos = [memo("offers", 6, "FUND IF", conditions=[cond("prove-pay")]),
                 memo("monopoly", 6, "FUND"), memo("product", 6, "FUND")]
        r = vs.synthesize_lens_board(memos)
        doc = vs.build_conditions(r, as_of="2026-10-21")
        self.assertEqual(doc["schema"], "idea-stress-test/conditions/1")
        self.assertEqual(doc["source"], "lens-board")
        self.assertEqual(doc["verdict"], r["verdict"])
        self.assertEqual(doc["as_of"], "2026-10-21")
        c = doc["conditions"][0]
        for k in ("id", "key", "condition", "test", "raised_by", "answered_by",
                  "status", "evidence"):
            self.assertIn(k, c)
        vs.validate_conditions(doc)

    def test_validate_conditions_rejects_bad_status(self):
        doc = {"schema": "idea-stress-test/conditions/1", "source": "lens-board",
               "verdict": "GO", "as_of": "2026-10-21", "conditions": [
                   {"id": "C1", "key": "k", "condition": "c", "test": "t",
                    "raised_by": ["offers"], "answered_by": "x", "status": "done",
                    "evidence": ""}], "shared_risks": [], "open_questions": []}
        with self.assertRaises(ValueError):
            vs.validate_conditions(doc)


class LensCli(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        for m in (memo("offers", 7, "FUND IF", conditions=[cond("prove-pay")]),
                  memo("monopoly", 6, "FUND"), memo("product", 8, "FUND")):
            with open(os.path.join(self.dir, m["lens"] + ".json"), "w") as f:
                json.dump(m, f)

    def tearDown(self):
        self.tmp.cleanup()

    def test_dir_json_output(self):
        code, out, _ = run_main(["--lens-memos", self.dir, "--output-format", "json"])
        self.assertEqual(code, 0)
        r = json.loads(out)
        self.assertEqual(r["mode"], "lens-board")
        self.assertIn(r["verdict"], ("GO", "RESHAPE", "KILL"))

    def test_files_human_output(self):
        files = [os.path.join(self.dir, n + ".json") for n in ("offers", "monopoly", "product")]
        code, out, _ = run_main(["--lens-memos"] + files)
        self.assertEqual(code, 0)
        self.assertIn("descriptive only", out)

    def test_conditions_out_and_no_overwrite(self):
        target = os.path.join(self.dir, "conditions.json")
        code, _, _ = run_main(["--lens-memos", self.dir, "--conditions-out", target,
                               "--as-of", "2026-10-21"])
        self.assertEqual(code, 0)
        with open(target) as f:
            doc = json.load(f)
        self.assertEqual(doc["conditions"][0]["key"], "prove-pay")
        code, _, err = run_main(["--lens-memos", self.dir, "--conditions-out", target,
                                 "--as-of", "2026-10-21"])
        self.assertEqual(code, 2)
        self.assertIn("exists", err)

    def test_bad_memo_exit_2(self):
        with open(os.path.join(self.dir, "product.json"), "w") as f:
            f.write("{not json")
        code, _, err = run_main(["--lens-memos", self.dir])
        self.assertEqual(code, 2)
        self.assertTrue(err)

    def test_lens_and_roles_exclusive(self):
        code, _, _ = run_main(["--lens-memos", self.dir, "--critic", "4"])
        self.assertEqual(code, 2)

    def test_bad_as_of(self):
        target = os.path.join(self.dir, "c2.json")
        code, _, _ = run_main(["--lens-memos", self.dir, "--conditions-out", target,
                               "--as-of", "211026"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
