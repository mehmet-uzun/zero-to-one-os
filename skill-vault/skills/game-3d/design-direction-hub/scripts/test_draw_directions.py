#!/usr/bin/env python3
"""Tests for draw_directions.py (stdlib unittest).

Run from this folder or anywhere:  python3 -m unittest test_draw_directions -v
                                   python3 scripts/test_draw_directions.py
Temporary files go under $TMPDIR (tempfile honours it).
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import draw_directions as dd  # noqa: E402

SCRIPT = HERE / "draw_directions.py"
ASSETS = HERE.parent / "assets"
DASHES = ("–", "—")


def run_cli(*args):
    """Run the script as a user would; returns (exit code, stdout, stderr)."""
    p = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def options(**kw):
    args = dd.parse_args(dd.argv_from(**kw))
    return dd.run(args)


class AssetTests(unittest.TestCase):
    def test_library_counts(self):
        lib = dd.load_library(ASSETS)
        self.assertEqual(len(lib["directions"]), 20)
        self.assertGreaterEqual(len(lib["palettes"]), 50)
        self.assertGreaterEqual(len(lib["type"]), 40)
        self.assertGreaterEqual(len(lib["heroes"]), 50)
        self.assertGreaterEqual(len(lib["sections"]), 150)
        self.assertGreaterEqual(len(lib["app"]["styles"]), 5)
        self.assertTrue(lib["motions"])

    def test_assets_have_no_site_references_or_dashes(self):
        for f in sorted(ASSETS.glob("*.json")):
            text = f.read_text(encoding="utf-8")
            self.assertNotIn('"seenIn"', text, f.name)
            for ch in DASHES:
                self.assertNotIn(ch, text, f"{f.name} contains a long dash")
            self.assertNotIn(".mjs", text, f.name)

    def test_notice_present(self):
        notice = (ASSETS / "NOTICE.md").read_text(encoding="utf-8")
        self.assertIn("MIT", notice)
        self.assertIn("6010f91a9935f1c167dfc500fb1a475681892e6b", notice)


class RngTests(unittest.TestCase):
    def test_deterministic_and_in_range(self):
        a, b = dd.Rng(42), dd.Rng(42)
        xs = [a.next() for _ in range(200)]
        ys = [b.next() for _ in range(200)]
        self.assertEqual(xs, ys)
        self.assertTrue(all(0.0 <= x < 1.0 for x in xs))
        self.assertNotEqual(xs, [dd.Rng(43).next() for _ in range(200)])

    def test_seed_from_input_is_stable(self):
        s1 = dd.seed_from_input({"sector": "saas", "brief": "x"})
        s2 = dd.seed_from_input({"brief": "x", "sector": "saas"})
        self.assertEqual(s1, s2)
        self.assertTrue(1 <= s1 < 2 ** 31 - 1)


class OptionTests(unittest.TestCase):
    def test_three_distinct_directions(self):
        out = options(sector="restaurant", brief="A 38-seat fish restaurant by the harbour")
        ids = [o["id"] for o in out["options"]]
        self.assertEqual(out["mode"], "options")
        self.assertEqual(len(ids), 3)
        self.assertEqual(len(set(ids)), 3)

    def test_reproducible_without_seed_flag(self):
        a = options(sector="saas", brief="Invoice reconciliation for small accounting teams")
        b = options(sector="saas", brief="Invoice reconciliation for small accounting teams")
        self.assertEqual([o["id"] for o in a["options"]], [o["id"] for o in b["options"]])
        self.assertEqual(a["seed"], b["seed"])

    def test_seed_flag_is_used(self):
        a = options(sector="agency", brief="Brand studio", seed=7)
        self.assertEqual(a["seed"], 7)
        self.assertEqual(a["seed_source"], "flag")

    def test_sector_fit(self):
        lib = dd.load_library(ASSETS)
        by_id = {d["id"]: d for d in lib["directions"]}
        for seed in range(1, 25):
            out = options(sector="music", brief="Touring band", seed=seed)
            for o in out["options"]:
                if o["fit"] == "brief":
                    d = by_id[o["id"]]
                    self.assertTrue("music" in d["sectors"] or "*" in d["sectors"])

    def test_avoid_is_respected(self):
        lib = dd.load_library(ASSETS)
        avoid = [d["id"] for d in lib["directions"]][:5]
        for seed in range(1, 15):
            out = options(sector="other", brief="x", avoid=",".join(avoid), seed=seed)
            self.assertFalse({o["id"] for o in out["options"]} & set(avoid))

    def test_tone_filter_when_pool_allows(self):
        lib = dd.load_library(ASSETS)
        for seed in range(1, 15):
            out = options(sector="agency", brief="x", tone="bold", seed=seed)
            toned = [d for d in out["pool"]["ids"]]
            for i in toned:
                d = next(x for x in lib["directions"] if x["id"] == i)
                self.assertIn("bold", d["tones"])

    def test_interface_mode_drops_picture_led_directions(self):
        lib = dd.load_library(ASSETS)
        by_id = {d["id"]: d for d in lib["directions"]}
        for seed in range(1, 20):
            out = options(sector="saas", brief="Team analytics", seed=seed)
            self.assertEqual(out["imagery"], "interface")
            for o in out["options"]:
                if o["fit"] == "brief":
                    self.assertFalse(by_id[o["id"]].get("needsPictures"))

    def test_needs_are_feasible(self):
        lib = dd.load_library(ASSETS)
        by_id = {d["id"]: d for d in lib["directions"]}
        out = options(sector="physical-product", brief="Oak chairs", have="", seed=3)
        for o in out["options"]:
            if o["fit"] == "brief":
                for need in by_id[o["id"]].get("needs") or []:
                    self.assertEqual(need, "photography")

    def test_option_count_flag(self):
        out = options(sector="event", brief="Design conference", options=5, seed=11)
        self.assertEqual(len({o["id"] for o in out["options"]}), 5)

    def test_history_prefers_fresh_directions(self):
        base = options(sector="culture", brief="City museum", seed=5)
        first = [o["id"] for o in base["options"]]
        with tempfile.TemporaryDirectory() as tmp:
            hist = Path(tmp) / "history.json"
            hist.write_text(json.dumps([{"direction": i} for i in first]), encoding="utf-8")
            again = options(sector="culture", brief="City museum", seed=5, history=str(hist))
            self.assertFalse({o["id"] for o in again["options"]} & set(first))


class TopUpTests(unittest.TestCase):
    """A tiny library where the brief pool holds fewer than three directions."""

    def make_library(self, root):
        real = dd.load_library(ASSETS)
        dirs = []
        for i in range(5):
            d = dict(real["directions"][i])
            d["id"] = f"d{i}"
            d["sectors"] = ["music"] if i == 0 else ["fashion"]
            d["needs"] = []
            d["tones"] = ["quiet"]
            d.pop("needsPictures", None)
            dirs.append(d)
        for name in ("palettes", "type", "heroes", "sections", "motions"):
            (root / f"{name}.json").write_text(json.dumps(real[name]), encoding="utf-8")
        (root / "app.json").write_text(json.dumps(real["app"]), encoding="utf-8")
        (root / "directions.json").write_text(json.dumps(dirs), encoding="utf-8")

    def test_widened_to_three(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_library(root)
            out = options(sector="music", brief="Choir", library=str(root), seed=9)
            ids = [o["id"] for o in out["options"]]
            self.assertEqual(len(set(ids)), 3)
            fits = {o["id"]: o["fit"] for o in out["options"]}
            self.assertEqual(fits["d0"], "brief")
            self.assertEqual(sorted(v for k, v in fits.items() if k != "d0"), ["widened", "widened"])


class SheetTests(unittest.TestCase):
    def test_full_sheet(self):
        lib = dd.load_library(ASSETS)
        did = lib["directions"][0]["id"]
        out = options(sector="restaurant", brief="Harbour fish restaurant", direction=did,
                      sections="intro,list,gallery,contact,footer", seed=4)
        self.assertEqual(out["mode"], "sheet")
        self.assertEqual(out["direction"]["id"], did)
        self.assertTrue(out["hero"]["blueprint"])
        self.assertTrue(out["type"]["display"]["family"])
        self.assertTrue(out["palette"]["bg"].startswith("#"))
        self.assertEqual([s["role"] for s in out["sections"]], ["intro", "list", "gallery", "contact", "footer"])
        self.assertIn("--bg:", out["tokens"]["css"])

    def test_keep_palette_and_type(self):
        lib = dd.load_library(ASSETS)
        did = lib["directions"][1]["id"]
        out = options(sector="saas", brief="x", direction=did, keep="palette,type", seed=2)
        self.assertIsNone(out["palette"])
        self.assertIsNone(out["type"])

    def test_neighbouring_sections_vary(self):
        lib = dd.load_library(ASSETS)
        did = lib["directions"][3]["id"]
        out = options(sector="saas", brief="x", direction=did,
                      sections="features,how-it-works,pricing,faq,cta,footer", seed=21)
        shapes = [s["shape"] for s in out["sections"] if s["shape"]]
        repeats = sum(1 for a, b in zip(shapes, shapes[1:]) if a == b)
        self.assertLessEqual(repeats, 1)

    def test_record_writes_history(self):
        lib = dd.load_library(ASSETS)
        did = lib["directions"][2]["id"]
        with tempfile.TemporaryDirectory() as tmp:
            hist = Path(tmp) / "h.json"
            options(sector="agency", brief="x", direction=did, history=str(hist), record=True, seed=1)
            data = json.loads(hist.read_text(encoding="utf-8"))
            self.assertEqual(data[0]["direction"], did)


class AppTests(unittest.TestCase):
    def test_app_options(self):
        out = options(app=True, kind="analytics", brief="Usage analytics for a data team", seed=3)
        self.assertEqual(out["mode"], "app-options")
        ids = [o["id"] for o in out["options"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(ids), 2)

    def test_app_theme_filter(self):
        lib = dd.load_library(ASSETS)
        themes = {s["id"]: s["theme"] for s in lib["app"]["styles"]}
        out = options(app=True, kind="finance", brief="x", theme="dark", seed=8)
        if any(t == "dark" for t in themes.values()):
            self.assertTrue(all(themes[o["id"]] == "dark" for o in out["options"]))

    def test_app_sheet(self):
        lib = dd.load_library(ASSETS)
        sid = lib["app"]["styles"][0]["id"]
        out = options(app=True, kind="finance", brief="x", style=sid, seed=8)
        self.assertEqual(out["mode"], "app-sheet")
        self.assertEqual(out["style"]["id"], sid)
        self.assertTrue(out["shell"]["id"])
        self.assertTrue(out["screens"])
        self.assertIn("--text:", out["tokens"]["css"])


class CliTests(unittest.TestCase):
    def test_help(self):
        code, out, _ = run_cli("--help")
        self.assertEqual(code, 0)
        self.assertIn("--sector", out)

    def test_json_output(self):
        code, out, _ = run_cli("--sector", "studio-portfolio", "--brief", "Type foundry", "--json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(len(data["options"]), 3)

    def test_markdown_brief(self):
        code, out, _ = run_cli("--sector", "event", "--brief", "Design conference in a harbour town")
        self.assertEqual(code, 0)
        self.assertIn("Choose one", out)
        self.assertIn("--direction", out)
        for ch in DASHES:
            self.assertNotIn(ch, out)

    def test_out_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, _ = run_cli("--sector", "health", "--brief", "Clinic", "--out", tmp)
            self.assertEqual(code, 0)
            self.assertTrue((Path(tmp) / "draw-options.json").exists())
            self.assertTrue((Path(tmp) / "draw-options.md").exists())

    def test_list(self):
        code, out, _ = run_cli("--list", "sectors")
        self.assertEqual(code, 0)
        self.assertIn("restaurant", out.split())

    def test_bad_inputs_exit_2(self):
        cases = [
            ("--brief", "x"),
            ("--sector", "spaceships"),
            ("--sector", "saas", "--tone", "loud"),
            ("--sector", "saas", "--have", "drone-footage"),
            ("--sector", "saas", "--keep", "logo"),
            ("--sector", "saas", "--sections", "hero,unicorns"),
            ("--sector", "saas", "--direction", "no-such-direction"),
            ("--sector", "saas", "--options", "9"),
            ("--sector", "saas", "--options", "three"),
            ("--sector", "saas", "--seed", "abc"),
            ("--sector", "saas", "--record"),
            ("--app",),
            ("--app", "--kind", "spaceport"),
            ("--app", "--kind", "finance", "--theme", "sepia"),
            ("--app", "--kind", "finance", "--screens", "overview,nowhere"),
            ("--app", "--kind", "finance", "--style", "no-such-style"),
            ("--list", "planets"),
        ]
        for args in cases:
            code, _, err = run_cli(*args)
            self.assertEqual(code, 2, args)
            self.assertTrue(err.strip(), args)

    def test_bad_history_file_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "h.json"
            bad.write_text("{not json", encoding="utf-8")
            code, _, err = run_cli("--sector", "saas", "--history", str(bad))
            self.assertEqual(code, 2)
            self.assertIn("history", err)

    def test_missing_library_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = run_cli("--sector", "saas", "--library", os.path.join(tmp, "none"))
            self.assertEqual(code, 2)
            self.assertIn("library", err)


if __name__ == "__main__":
    unittest.main()
