#!/usr/bin/env python3
"""Tests for the cash-close scripts. Run from the cash-close scripts folder:
python3 -m unittest discover -s tests -v"""

import contextlib
import csv
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SAMPLES = HERE / "samples"
sys.path.insert(0, str(HERE))

import budget_variance as bv  # noqa: E402
import cash_projector as cp  # noqa: E402
import eom_cash as ec  # noqa: E402
import receipts as rc  # noqa: E402


def run(main, argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class EomTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def base_args(self, month="2026-09", accounts=None):
        return ["--transactions", str(SAMPLES / "transactions.csv"),
                "--accounts", str(accounts or SAMPLES / "accounts.json"), "--month", month]

    def test_sample_reconciles(self):
        code, out, _ = run(ec.main, self.base_args())
        self.assertEqual(code, 0, out)
        self.assertIn("RECONCILED", out)
        self.assertIn("251,475.25", out)
        self.assertIn("internal transfers excluded: 2", out)

    def test_balance_mismatch_stops(self):
        acc = json.loads((SAMPLES / "accounts.json").read_text())
        acc[0]["current_balance"] += 42000
        p = self.d / "acc.json"
        p.write_text(json.dumps(acc))
        code, out, _ = run(ec.main, self.base_args(accounts=p))
        self.assertEqual(code, 1)
        self.assertIn("NOT RECONCILED", out)
        self.assertIn("gap +42,000.00", out)

    def test_missing_balance_stops(self):
        acc = json.loads((SAMPLES / "accounts.json").read_text())
        del acc[1]["current_balance"]
        p = self.d / "acc.json"
        p.write_text(json.dumps(acc))
        code, _, _ = run(ec.main, self.base_args(accounts=p))
        self.assertEqual(code, 1)

    def test_history_chain_and_restatement(self):
        hist = self.d / "hist"
        self.assertEqual(run(ec.main, self.base_args("2026-08") + ["--history-dir", str(hist)])[0], 0)
        code, out, _ = run(ec.main, self.base_args() + ["--history-dir", str(hist)])
        self.assertEqual(code, 0, out)
        self.assertIn("Chain: prior reported EOM", out)
        self.assertTrue((hist / "2026-09.json").exists())
        prior = json.loads((hist / "2026-08.json").read_text())
        prior["eom"] -= 500  # the August report said something else
        (hist / "2026-08.json").write_text(json.dumps(prior))
        code, out, _ = run(ec.main, self.base_args() + ["--history-dir", str(hist)])
        self.assertEqual(code, 1)
        self.assertIn("a past month changed", out)

    def test_one_leg_internal_transfer(self):
        rows = list(csv.DictReader((SAMPLES / "transactions.csv").read_text().splitlines()))
        rows = [r for r in rows if not (r["account"] == "reserve" and r["kind"] == "internal_transfer")]
        p = self.d / "tx.csv"
        with p.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        acc = json.loads((SAMPLES / "accounts.json").read_text())
        acc[1]["current_balance"] += 20000
        a = self.d / "acc.json"
        a.write_text(json.dumps(acc))
        code, out, _ = run(ec.main, ["--transactions", str(p), "--accounts", str(a), "--month", "2026-09"])
        self.assertEqual(code, 1)
        self.assertIn("internal transfers in 2026-09 net to", out)

    def test_money_parsing(self):
        self.assertEqual(ec.parse_money("(1,234.50)", False), -1234.5)
        self.assertEqual(ec.parse_money("1.234,50", True), 1234.5)
        self.assertEqual(ec.parse_money("$-12.00", False), -12.0)

    def test_debit_credit_columns(self):
        p = self.d / "dc.csv"
        p.write_text("Booking Date,Debit,Credit,Account\n2026-09-01,100.00,,op\n2026-09-02,,250.00,op\n")
        a = self.d / "a.json"
        a.write_text(json.dumps([{"id": "op", "type": "cash", "current_balance": 150.0}]))
        code, out, _ = run(ec.main, ["--transactions", str(p), "--accounts", str(a), "--month", "2026-09"])
        self.assertEqual(code, 0, out)


class ProjectorTests(unittest.TestCase):
    def test_sample(self):
        code, out, _ = run(cp.main, ["--config", str(SAMPLES / "projector.json")])
        self.assertEqual(code, 0)
        self.assertIn("| Status quo |", out)
        self.assertIn("START FUNDING", out)
        self.assertIn("BREACH", out)

    def test_chain_and_lows(self):
        cfg = json.loads((SAMPLES / "projector.json").read_text())
        rows = cp.project(cfg, {"name": "x"})
        for prev, cur in zip(rows, rows[1:]):
            self.assertAlmostEqual(prev["end"], cur["start"])
            self.assertAlmostEqual(cur["start"] + cur["revenue"] - cur["expenses"], cur["end"])
            self.assertLessEqual(cur["low"], min(cur["start"], cur["end"]))

    def test_weekly_payout_softens_low(self):
        cfg = json.loads((SAMPLES / "projector.json").read_text())
        monthly = cp.project(cfg, {})[2]["low"]
        cfg["payout_cadence"] = "weekly"
        self.assertGreater(cp.project(cfg, {})[2]["low"], monthly)

    def test_zero_months_refused(self):
        cfg = json.loads((SAMPLES / "projector.json").read_text())
        cfg["months"] = 0
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "p.json"
            p.write_text(json.dumps(cfg))
            code, _, err = run(cp.main, ["--config", str(p)])
        self.assertEqual(code, 2)
        self.assertIn("months must be at least 1", err)

    def test_triggers(self):
        cfg = {"run_date": "2026-10-01", "starting_cash": 100000, "baseline_revenue": 0,
               "expenses": {"team": 25000}, "cash_floor": 0, "months": 6}
        s = cp.summarize(cfg, cp.project(cfg, {}))
        self.assertAlmostEqual(s["runway_months"], 4.0)
        self.assertTrue(s["trigger"].startswith("EXECUTE CUTS"))


class VarianceTests(unittest.TestCase):
    def test_favorability_and_unbudgeted(self):
        data = {"period": "p", "line_items": [
            {"name": "rev", "type": "revenue", "actual": 90, "budget": 100},
            {"name": "cost", "type": "expense", "actual": 80, "budget": 100},
            {"name": "new", "type": "expense", "actual": 9000, "budget": 0}]}
        lines = {r["name"]: r for r in bv.analyze(data, 10, 5000, 20)["lines"]}
        self.assertEqual(lines["rev"]["favorability"], "Unfavorable")
        self.assertEqual(lines["cost"]["favorability"], "Favorable")
        self.assertEqual(lines["new"]["favorability"], "UNBUDGETED")
        self.assertTrue(lines["new"]["material"])
        self.assertEqual(lines["cost"]["flag"], "")
        self.assertTrue(lines["rev"]["material"])


class ReceiptTests(unittest.TestCase):
    def test_plan_apply_copy_only(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "inbox").mkdir()
            (t / "inbox" / "a.pdf").write_bytes(b"invoice-a")
            (t / "inbox" / "b.pdf").write_bytes(b"invoice-a")  # duplicate content
            (t / "inbox" / "c.jpg").write_bytes(b"receipt-c")
            m = t / "manifest.csv"
            m.write_text("source,date,vendor,doc_type,number,description,amount,currency,category\n"
                         "inbox/a.pdf,2026-09-14,Acme Hosting,Invoice,1,Monthly hosting,129,USD,software\n"
                         "inbox/b.pdf,2026-09-14,Acme Hosting,Invoice,1,Monthly hosting,129,USD,software\n"
                         "inbox/c.jpg,,Acme Shop,Receipt,,Paper,4,USD,office\n")
            plan_file = t / "plan.json"
            code, out, _ = run(rc.main, ["plan", "--manifest", str(m), "--dest", str(t / "Filed"),
                                         "--plan-out", str(plan_file)])
            self.assertEqual(code, 0, out)
            self.assertIn("Duplicates skipped: 1", out)
            self.assertFalse((t / "Filed").exists())  # plan writes nothing but the plan
            code, out, _ = run(rc.main, ["apply", "--plan", str(plan_file)])
            self.assertEqual(code, 0, out)
            target = t / "Filed" / "2026" / "software" / "2026-09-14 Acme Hosting - Invoice - Monthly hosting.pdf"
            self.assertTrue(target.exists())
            self.assertTrue((t / "Filed" / "Needs-Review" / "c.jpg").exists())
            self.assertTrue((t / "inbox" / "a.pdf").exists())  # original kept
            summary = t / "Filed" / "receipts-summary.csv"
            self.assertEqual(len(list(csv.DictReader(summary.read_text().splitlines()))), 2)
            code, out, _ = run(rc.main, ["apply", "--plan", str(plan_file)])  # idempotent
            self.assertEqual(code, 0, out)
            self.assertEqual(len(list(csv.DictReader(summary.read_text().splitlines()))), 2)


if __name__ == "__main__":
    unittest.main()
