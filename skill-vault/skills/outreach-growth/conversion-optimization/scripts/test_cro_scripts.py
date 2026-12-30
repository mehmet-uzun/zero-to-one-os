#!/usr/bin/env python3
"""Smoke tests: python3 test_cro_scripts.py"""
import json, os, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import page_audit, funnel_analyzer, churn_impact

HTML = """<html><head><meta name="viewport" content="width=device-width"></head><body>
<h1>Cut wasted ad spend</h1><button>Submit</button>
<form><input type="text"><input type="email"><input type="hidden" name="x"><input type="submit" value="Get my audit"></form>
<p>Trusted by 500+ customers. We never share your data.</p><p>&copy; 2019 Acme</p></body></html>"""


class T(unittest.TestCase):
    def test_page(self):
        r = page_audit.audit(HTML)
        self.assertEqual(r["form_fields"], 2)
        self.assertTrue(r["viewport_meta"])
        self.assertTrue(any("generic CTA" in f for f in r["findings"]))
        self.assertTrue(any("copyright" in f for f in r["findings"]))

    def test_ssrf_blocked(self):
        for u in ("http://127.0.0.1/", "http://169.254.169.254/latest/", "file:///etc/passwd"):
            with self.assertRaises(SystemExit):
                page_audit.fetch(u)

    def test_funnel(self):
        r = funnel_analyzer.analyze([("a", 1000), ("b", 500), ("c", 450), ("d", 90)])
        self.assertEqual(r["worst_by_rate"], "d")
        self.assertEqual(r["worst_by_loss"], "b")
        self.assertAlmostEqual(r["overall_conversion"], 0.09)
        self.assertAlmostEqual(r["halve_worst_drop"]["extra_units_at_end"], 180.0)

    def test_churn(self):
        r = churn_impact.calc(churn_impact.EXAMPLE)
        self.assertGreater(r["extra_mrr_month"], 0)
        self.assertEqual(r["churned_mrr_month"], 2250)

    def test_history(self):
        f = os.path.join(tempfile.mkdtemp(), "h.json")
        run = lambda *a: subprocess.run([sys.executable, os.path.join(HERE, "landing_history.py"), *a], capture_output=True, text=True)
        run("add", "--file", f, "--url", "https://x.test", "--json", '{"lcp_s":4.2}')
        run("add", "--file", f, "--url", "https://x.test", "--json", '{"lcp_s":2.1}')
        self.assertIn("4.2 -> 2.1", run("diff", "--file", f, "--url", "https://x.test").stdout)


if __name__ == "__main__":
    unittest.main()
