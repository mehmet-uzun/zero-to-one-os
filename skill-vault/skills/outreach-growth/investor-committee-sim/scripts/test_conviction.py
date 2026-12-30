#!/usr/bin/env python3
"""Tests for conviction.py (scoring, verdict caps, named-entity guard, portfolio conflicts): python3 test_conviction.py"""
import contextlib
import copy
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conviction as c  # noqa: E402


def dims(default="moderate_conviction", **over):
    out = []
    for d in c.DIMENSIONS:
        status = over.get(d["id"], default)
        item = {"id": d["id"], "status": status}
        if status in ("strong_conviction", "moderate_conviction", "concern", "dealbreaker"):
            item["evidence"] = "stated in the deck"
        if status == "to_confirm":
            item["question"] = "please share the figure"
        out.append(item)
    return out


def base(default="moderate_conviction", stage="seed", **over):
    return {"schema": "investor-committee-sim/1", "stage": stage,
            "dimensions": dims(default, **over)}


def run(argv, stdin_text=None):
    out, err = io.StringIO(), io.StringIO()
    old_stdin = sys.stdin
    if stdin_text is not None:
        sys.stdin = io.StringIO(stdin_text)
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = c.main(argv)
    finally:
        sys.stdin = old_stdin
    return code, out.getvalue(), err.getvalue()


class Catalogue(unittest.TestCase):
    def test_28_dimensions_in_7_categories(self):
        self.assertEqual(len(c.DIMENSIONS), 28)
        self.assertEqual(len({d["id"] for d in c.DIMENSIONS}), 28)
        cats = {}
        for d in c.DIMENSIONS:
            cats[d["category"]] = cats.get(d["category"], 0) + 1
        self.assertEqual(len(cats), 7)
        self.assertTrue(all(v == 4 for v in cats.values()))

    def test_three_roles(self):
        self.assertEqual(set(c.ROLES), {"visionary", "operator", "analyst"})


class Formula(unittest.TestCase):
    def test_all_strong_is_100_invest(self):
        r = c.evaluate(base("strong_conviction"))
        self.assertEqual(r["conviction_score"], 100.0)
        self.assertEqual(r["verdict"], "invest")

    def test_all_moderate_is_50_more_diligence(self):
        r = c.evaluate(base("moderate_conviction"))
        self.assertEqual(r["conviction_score"], 50.0)
        self.assertEqual(r["verdict"], "more_diligence")

    def test_all_concern_is_pass(self):
        r = c.evaluate(base("concern"))
        self.assertEqual(r["conviction_score"], 0.0)
        self.assertEqual(r["verdict"], "pass")

    def test_band_edges(self):
        # 21 strong + 7 concern -> 75.0 invest
        ids = [d["id"] for d in c.DIMENSIONS]
        over = {i: "concern" for i in ids[:7]}
        r = c.evaluate(base("strong_conviction", **over))
        self.assertEqual(r["conviction_score"], 75.0)
        self.assertEqual(r["verdict"], "invest")
        # 20 strong + 8 concern -> 71.4 more_diligence
        over = {i: "concern" for i in ids[:8]}
        r = c.evaluate(base("strong_conviction", **over))
        self.assertEqual(r["verdict"], "more_diligence")

    def test_not_applicable_and_to_confirm_leave_denominator(self):
        ids = [d["id"] for d in c.DIMENSIONS]
        over = {ids[20]: "not_applicable", ids[21]: "to_confirm"}
        r = c.evaluate(base("strong_conviction", **over))
        self.assertEqual(r["basis"]["applicable"], 26)
        self.assertEqual(r["conviction_score"], 100.0)
        self.assertEqual(r["to_confirm"][0]["id"], ids[21])
        self.assertEqual(r["to_confirm"][0]["question"], "please share the figure")


class Caps(unittest.TestCase):
    def test_startup_dealbreaker_forces_hard_pass(self):
        r = c.evaluate(base("strong_conviction", risk_regulatory="dealbreaker"))
        self.assertEqual(r["verdict"], "hard_pass")
        self.assertTrue(r["dealbreakers"][0]["blocking"])

    def test_fund_fit_dealbreaker_caps_at_more_diligence(self):
        r = c.evaluate(base("strong_conviction", fit_stage_match="dealbreaker"))
        self.assertEqual(r["verdict"], "more_diligence")
        self.assertIn("FUND_FIT_DEALBREAKER_CAPPED", r["warnings"])
        self.assertFalse(r["dealbreakers"][0]["blocking"])

    def test_many_to_confirm_caps_invest(self):
        ids = [d["id"] for d in c.DIMENSIONS if d["category"] in ("Team", "Fund Fit")]
        over = {i: "to_confirm" for i in ids[:7]}
        r = c.evaluate(base("strong_conviction", **over))
        self.assertEqual(r["conviction_score"], 100.0)
        self.assertEqual(r["verdict"], "more_diligence")
        self.assertIn("LOW_COVERAGE_CAP", r["warnings"])

    def test_many_to_confirm_floors_pass(self):
        ids = [d["id"] for d in c.DIMENSIONS if d["category"] in ("Team", "Fund Fit")]
        over = {i: "to_confirm" for i in ids[:7]}
        r = c.evaluate(base("concern", **over))
        self.assertEqual(r["verdict"], "more_diligence")
        self.assertIn("LOW_COVERAGE_FLOOR", r["warnings"])

    def test_six_to_confirm_does_not_cap(self):
        ids = [d["id"] for d in c.DIMENSIONS if d["category"] in ("Team", "Fund Fit")]
        over = {i: "to_confirm" for i in ids[:6]}
        r = c.evaluate(base("strong_conviction", **over))
        self.assertEqual(r["verdict"], "invest")

    def test_dealbreaker_beats_coverage(self):
        ids = [d["id"] for d in c.DIMENSIONS if d["category"] in ("Team", "Fund Fit")]
        over = {i: "to_confirm" for i in ids[:7]}
        over["risk_single_point_failure"] = "dealbreaker"
        r = c.evaluate(base("concern", **over))
        self.assertEqual(r["verdict"], "hard_pass")

    def test_zero_applicable(self):
        r = c.evaluate(base("not_applicable"))
        self.assertEqual(r["verdict"], "more_diligence")
        self.assertIn("ZERO_APPLICABLE_DIMENSIONS", r["warnings"])

    def test_low_basis_warning(self):
        ids = [d["id"] for d in c.DIMENSIONS]
        over = {i: "strong_conviction" for i in ids[:5]}
        r = c.evaluate(base("not_applicable", **over))
        self.assertIn("LOW_CONVICTION_BASIS", r["warnings"])
        self.assertFalse(r["basis"]["sufficient"])


class AbsenceIsFinding(unittest.TestCase):
    def test_series_a_unit_economics_to_confirm_becomes_concern(self):
        r = c.evaluate(base("strong_conviction", stage="series-a", biz_unit_economics="to_confirm"))
        self.assertEqual(r["basis"]["applicable"], 28)
        self.assertIn("ABSENCE_IS_FINDING:biz_unit_economics", r["warnings"])
        self.assertEqual(r["counts"]["concern"], 1)

    def test_pre_seed_unit_economics_to_confirm_stays(self):
        r = c.evaluate(base("strong_conviction", stage="pre-seed", biz_unit_economics="to_confirm"))
        self.assertEqual(r["counts"]["to_confirm"], 1)

    def test_seed_traction_to_confirm_becomes_concern(self):
        r = c.evaluate(base("strong_conviction", stage="seed", product_traction_evidence="to_confirm"))
        self.assertEqual(r["counts"]["concern"], 1)


class Validation(unittest.TestCase):
    def assertInvalid(self, data, code=None):
        with self.assertRaises(c.InputError) as ctx:
            c.evaluate(data)
        if code:
            self.assertEqual(ctx.exception.code, code)
        return ctx.exception

    def test_missing_dimension(self):
        d = base()
        d["dimensions"].pop()
        e = self.assertInvalid(d, "INVALID_INPUT")
        self.assertIn("fit_value_add", " ".join(e.where))

    def test_duplicate_dimension(self):
        d = base()
        d["dimensions"][1] = dict(d["dimensions"][0])
        self.assertInvalid(d, "INVALID_INPUT")

    def test_bad_status(self):
        d = base()
        d["dimensions"][0]["status"] = "great"
        self.assertInvalid(d, "INVALID_INPUT")

    def test_bad_stage(self):
        self.assertInvalid(base(stage="series-z"), "INVALID_INPUT")

    def test_dealbreaker_without_evidence(self):
        d = base(team_coachability="dealbreaker")
        for item in d["dimensions"]:
            if item["id"] == "team_coachability":
                item["evidence"] = "  "
        self.assertInvalid(d, "INVALID_INPUT")

    def test_bad_currency(self):
        d = base()
        d["fund"] = {"check_min": 100, "check_max": 200, "currency": "EUR"}
        self.assertInvalid(d, "INVALID_INPUT")


class NamedEntityGuard(unittest.TestCase):
    def assertRejected(self, data, secret):
        with self.assertRaises(c.InputError) as ctx:
            c.evaluate(data)
        e = ctx.exception
        self.assertEqual(e.code, "NAMED_ENTITY")
        # a refusal never echoes the refused value
        self.assertNotIn(secret, e.message)
        self.assertNotIn(secret, " ".join(e.where))
        return e

    def test_fund_name_key(self):
        d = base()
        d["fund"] = {"fund_name": "Zeta Growth"}
        self.assertRejected(d, "Zeta Growth")

    def test_top_level_name_key(self):
        d = base()
        d["investor"] = "Jane Roe"
        self.assertRejected(d, "Jane Roe")

    def test_partner_with_person_name_role(self):
        d = base()
        d["partners"] = [{"role": "Jane Roe", "stance": "invest"}]
        self.assertRejected(d, "Jane Roe")

    def test_partner_name_field(self):
        d = base()
        d["partners"] = [{"role": "visionary", "name": "Jane Roe"}]
        self.assertRejected(d, "Jane Roe")

    def test_portfolio_named_company_id(self):
        d = base()
        d["portfolio"] = [{"id": "Globex", "sector": "fintech", "segment": "payments"}]
        self.assertRejected(d, "Globex")

    def test_fund_like_name_in_evidence(self):
        d = base()
        d["dimensions"][0]["evidence"] = "Backed earlier by Northwind Ventures in a prior round"
        self.assertRejected(d, "Northwind")

    def test_turkish_fund_like_name(self):
        d = base()
        d["dimensions"][0]["evidence"] = "Kuzey Girişim Sermayesi Fonu daha önce yatırım yaptı"
        self.assertRejected(d, "Kuzey")

    def test_honorific_in_text(self):
        d = base()
        d["dimensions"][2]["evidence"] = "Dr. Roe would object to the burn"
        self.assertRejected(d, "Roe")

    def test_person_page_url(self):
        d = base()
        d["dimensions"][3]["evidence"] = "see https://www.linkedin.com/in/someone-123"
        self.assertRejected(d, "someone-123")

    def test_social_handle(self):
        d = base()
        d["dimensions"][3]["evidence"] = "as @someinvestor said"
        self.assertRejected(d, "someinvestor")

    def test_generic_phrases_pass(self):
        d = base()
        d["dimensions"][0]["evidence"] = ("Working Capital is thin; Venture Capital norms for Series A; "
                                         "the Analyst and the Operator disagree; Human Capital plan exists")
        d["partners"] = [{"role": "visionary", "stance": "invest", "focus_areas": ["timing"]},
                         {"role": "operator", "stance": "more_diligence"},
                         {"role": "analyst", "stance": "pass"}]
        r = c.evaluate(d)
        self.assertEqual(r["partners"]["split"], "1 invest / 1 more_diligence / 1 pass")

    def test_cli_rejection_exit_2_no_echo(self):
        d = base()
        d["fund"] = {"fund_name": "Zeta Growth"}
        code, out, err = run(["--json"], json.dumps(d))
        self.assertEqual(code, 2)
        self.assertNotIn("Zeta Growth", out + err)
        self.assertEqual(json.loads(out)["status"], "rejected")


class Portfolio(unittest.TestCase):
    def setUp(self):
        self.d = base("strong_conviction")
        self.d["startup"] = {"sector": "Fintech", "segment": "SME payments", "customer_segments": ["smb retail"]}

    def test_direct_conflict_overrides_and_caps(self):
        self.d["portfolio"] = [{"id": "P1", "sector": "fintech", "segment": "sme payments", "status": "active"}]
        r = c.evaluate(self.d)
        self.assertEqual(r["conflicts"][0]["type"], "direct")
        self.assertEqual(r["conflicts"][0]["severity"], "blocking")
        self.assertIn("CONFLICT_OVERRIDES_STATUS", r["warnings"])
        self.assertEqual(r["verdict"], "more_diligence")

    def test_adjacent_conflict_is_manageable(self):
        self.d["portfolio"] = [{"id": "P2", "sector": "fintech", "segment": "consumer lending"}]
        r = c.evaluate(self.d)
        self.assertEqual(r["conflicts"][0]["type"], "adjacent")
        self.assertEqual(r["conflicts"][0]["severity"], "manageable")
        self.assertEqual(r["verdict"], "invest")

    def test_customer_overlap(self):
        self.d["portfolio"] = [{"id": "P3", "sector": "logistics", "segment": "last mile",
                                "customer_segments": ["SMB Retail"]}]
        r = c.evaluate(self.d)
        self.assertEqual(r["conflicts"][0]["type"], "customer_overlap")

    def test_exited_holding_is_ignored(self):
        self.d["portfolio"] = [{"id": "P4", "sector": "fintech", "segment": "sme payments", "status": "exited"}]
        r = c.evaluate(self.d)
        self.assertEqual(r["conflicts"], [])
        self.assertEqual(r["verdict"], "invest")


class Money(unittest.TestCase):
    def test_try_format(self):
        self.assertEqual(c.format_money(12345.67, "TRY"), "₺12.345,67")

    def test_usd_format(self):
        self.assertEqual(c.format_money(12345.67, "USD"), "$12,345.67")

    def test_check_size_rendered(self):
        d = base()
        d["fund"] = {"check_min": 250000, "check_max": 1000000, "currency": "USD", "decision_model": "majority"}
        r = c.evaluate(d)
        self.assertEqual(r["fund"]["check_range"], "$250,000.00 - $1,000,000.00")


class Cli(unittest.TestCase):
    def test_json_output_and_label(self):
        code, out, _ = run(["--json"], json.dumps(base("strong_conviction")))
        self.assertEqual(code, 0)
        res = json.loads(out)
        self.assertEqual(res["schema"], "investor-committee-sim/1")
        self.assertIn("not customer evidence", res["label"])

    def test_markdown_output(self):
        code, out, _ = run([], json.dumps(base("strong_conviction", risk_regulatory="dealbreaker")))
        self.assertEqual(code, 0)
        self.assertIn("hard_pass", out)
        self.assertIn("Simulated", out)

    def test_input_file_and_bad_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "in.json")
            with open(p, "w", encoding="utf-8") as f:
                f.write("{not json")
            code, out, err = run(["--input", p])
            self.assertEqual(code, 2)
            self.assertIn("JSON", err)

    def test_example_asset_runs(self):
        here = os.path.dirname(os.path.abspath(__file__))
        p = os.path.join(here, "..", "assets", "example-input.json")
        code, out, _ = run(["--input", p, "--json"])
        self.assertEqual(code, 0)
        self.assertIn(json.loads(out)["verdict"], c.VERDICTS)

    def test_input_not_mutated(self):
        d = base("strong_conviction", stage="series-a", biz_unit_economics="to_confirm")
        before = copy.deepcopy(d)
        c.evaluate(d)
        self.assertEqual(d, before)


if __name__ == "__main__":
    unittest.main()
