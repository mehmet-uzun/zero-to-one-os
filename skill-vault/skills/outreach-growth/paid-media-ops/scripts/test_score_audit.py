import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import score_audit as sa  # noqa: E402


def f(cid, cat, sev, res):
    return {"control_id": cid, "category": cat, "severity": sev, "result": res, "confidence": "high"}


class ScoringTests(unittest.TestCase):
    def test_category_health_and_coverage(self):
        r = sa.score_findings([f("a", "x", "critical", "pass"), f("b", "x", "medium", "fail"), f("c", "x", "high", "unknown")])
        cat = r["categories"][0]
        self.assertEqual(cat["health_score"], round(5 / 6 * 100, 2))
        self.assertEqual(r["evidence_coverage"], round(6 / 9 * 100, 2))
        self.assertEqual(r["status"], "provisional")

    def test_unknown_does_not_change_health_not_applicable_removed(self):
        base = sa.score_findings([f("a", "x", "high", "pass"), f("b", "x", "high", "fail")])
        more = sa.score_findings([f("a", "x", "high", "pass"), f("b", "x", "high", "fail"),
                                  f("c", "x", "high", "unknown"), f("d", "x", "critical", "not_applicable")])
        self.assertEqual(base["health_score"], more["health_score"])
        self.assertEqual(base["evidence_coverage"], 100.0)
        self.assertLess(more["evidence_coverage"], 100.0)

    def test_insufficient_evidence_withholds_health(self):
        r = sa.score_findings([f("a", "x", "high", "pass"), f("b", "x", "high", "unknown"), f("c", "x", "high", "unknown")])
        self.assertEqual(r["status"], "insufficient_evidence")
        self.assertIsNone(r["health_score"])

    def test_category_weights_must_sum_to_100(self):
        with self.assertRaises(sa.ScoreError):
            sa.score_findings([f("a", "x", "high", "pass")], category_weights={"x": 60})

    def test_duplicate_and_invalid_findings(self):
        with self.assertRaises(sa.ScoreError):
            sa.score_findings([f("a", "x", "high", "pass"), f("a", "x", "high", "fail")])
        with self.assertRaises(sa.ScoreError):
            sa.score_findings([f("a", "x", "severe", "pass")])

    def test_expected_controls_count_as_unknown(self):
        r = sa.score_findings([f("a", "x", "high", "pass")], expected_controls=[{"control_id": "z", "category": "x", "severity": "high"}])
        self.assertEqual(r["evidence_coverage"], 50.0)

    def test_failed_platform_is_partial_and_excluded(self):
        b = json.loads(json.dumps(sa.DEMO_BUNDLE))
        b["requested_platforms"].append("video")
        r = sa.score_bundle(b)
        self.assertEqual(r["completeness"], "partial")
        self.assertEqual(r["platforms"]["video"]["status"], "failed")
        names = [a["name"] for a in r["portfolio"]["accounts"]]
        self.assertNotIn("video", names)
        self.assertIsNotNone(r["portfolio"]["health_score"])

    def test_spend_weighting_and_withheld(self):
        r = sa.score_portfolio([{"name": "a", "health_score": 80, "spend": 3000, "window": {"s": 1}},
                                {"name": "b", "health_score": 40, "spend": 1000, "window": {"s": 1}}])
        self.assertEqual(r["weighting"], "spend")
        self.assertEqual(r["health_score"], 70.0)
        w = sa.score_portfolio([{"name": "a", "health_score": 80, "spend": 3000, "window": {"s": 1}},
                                {"name": "b", "health_score": 40, "spend": 1000, "window": {"s": 2}}])
        self.assertIsNone(w["health_score"])
        self.assertEqual(w["status"], "withheld")
        e = sa.score_portfolio([{"name": "a", "health_score": 80, "spend": None}, {"name": "b", "health_score": 40, "spend": None}])
        self.assertEqual(e["weighting"], "equal_provisional")
        self.assertEqual(e["health_score"], 60.0)

    def test_required_slice_failure_and_exposure(self):
        b = {"requested_platforms": ["search"], "required_slices": ["tracking", "regulatory"],
             "platforms": {"search": {"status": "ok", "spend": 100, "window": {"s": 1},
                                      "findings": [f("a", "x", "high", "pass")]}},
             "slices": {"regulatory": {"status": "ok", "findings": [f("r1", "consent", "critical", "fail")]}}}
        r = sa.score_bundle(b)
        self.assertEqual(r["completeness"], "partial")
        self.assertEqual(r["regulatory_exposure"][0]["level"], "P0")
        self.assertIsNone(r["slices"]["regulatory"]["health_score"])

    def test_stale_claim_makes_provisional(self):
        b = json.loads(json.dumps(sa.DEMO_BUNDLE))
        b["stale_claims"] = [{"id": "c1", "load_bearing": True}]
        for p in b["platforms"].values():
            for fi in p["findings"]:
                if fi["result"] == "unknown":
                    fi["result"] = "pass"
        self.assertEqual(sa.score_bundle(b)["completeness"], "provisional")

    def test_verify_run(self):
        with tempfile.TemporaryDirectory() as d:
            for name, body in (("manifest.json", "{}"), ("action-plan.json", "[]"),
                               ("audit.json", json.dumps({"completeness": "partial"})),
                               ("report.md", "# Report\nCompleteness: complete\n")):
                with open(os.path.join(d, name), "w") as fh:
                    fh.write(body)
            res = sa.verify_run(d)
            self.assertFalse(res["ok"])
            self.assertTrue(any("completeness label" in i for i in res["issues"]))
            with open(os.path.join(d, "report.md"), "w") as fh:
                fh.write("# Report\nCompleteness: partial\n")
            self.assertTrue(sa.verify_run(d)["ok"])
            with open(os.path.join(d, "report.md"), "a") as fh:
                fh.write("token ghp_" + "a" * 36 + "\n")
            self.assertFalse(sa.verify_run(d)["ok"])

    def test_cli_demo(self):
        out = subprocess.run([sys.executable, os.path.join(HERE, "score_audit.py"), "demo"], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0)
        self.assertIn("completeness", json.loads(out.stdout))


if __name__ == "__main__":
    unittest.main()
