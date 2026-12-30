#!/usr/bin/env python3
"""Smoke tests: python3 test_experiment_scripts.py"""
import json, os, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sample_size, readout


class T(unittest.TestCase):
    def test_sample_size_known(self):
        r = sample_size.calculate(0.05, 0.20)
        self.assertTrue(8000 < r["per_variant"] < 8400)  # ~8.2k per arm

    def test_bonferroni_raises_n(self):
        self.assertGreater(sample_size.calculate(0.05, 0.2, variants=3)["per_variant"],
                           sample_size.calculate(0.05, 0.2)["per_variant"])

    def test_duration_min_week(self):
        r = sample_size.add_duration(sample_size.calculate(0.3, 0.5), 100000)
        self.assertEqual(r["duration"]["days"], 7)

    def test_srm(self):
        self.assertEqual(readout.srm([5000, 5000])["verdict"], "ok")
        self.assertIn("SRM", readout.srm([5000, 5600])["verdict"])
        self.assertAlmostEqual(readout.chi2_sf(3.841, 1), 0.05, places=3)

    def test_rate_winner(self):
        r = readout.two_prop(10000, 500, 10000, 600, 0.05)
        self.assertLess(r["p"], 0.01)
        self.assertGreater(r["ci_abs"][0], 0)

    def test_bh(self):
        adj = readout.adjust([0.01, 0.04, 0.03], "bh")
        self.assertTrue(all(a >= p for a, p in zip(adj, [0.01, 0.04, 0.03])))

    def test_ledger_roundtrip(self):
        d = tempfile.mkdtemp(); f = os.path.join(d, "l.jsonl")
        row = {"id": "EXP-1", "date": "010125", "hypothesis": "h pricing", "primary_metric": "cvr", "result": "winner", "status": "implemented"}
        run = lambda *a: subprocess.run([sys.executable, os.path.join(HERE, "ledger.py"), *a], capture_output=True, text=True)
        self.assertEqual(run("add", "--file", f, "--json", json.dumps(row)).returncode, 0)
        self.assertEqual(run("add", "--file", f, "--json", json.dumps(row)).returncode, 2)
        self.assertIn("EXP-1", run("search", "--file", f, "pricing").stdout)


if __name__ == "__main__":
    unittest.main()
