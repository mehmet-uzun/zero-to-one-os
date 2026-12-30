#!/usr/bin/env python3
"""Contrast and touch-target checker (standard library only).

Subcommands:
  contrast FG BG [BG ...] [--large] [--non-text] [--level AA|AAA]
      WCAG 2.x contrast ratio. Several backgrounds = translucent layer over changing
      content: the worst (lowest) ratio decides. FG may carry alpha (#RRGGBBAA); it is
      composited over each background.
  target W H [--platform ios|android|web|web-aaa]
      Minimum hit area: ios 44x44 pt, android 48x48 dp, web 24x24 CSS px (WCAG 2.5.8 AA,
      smaller targets pass only with enough spacing), web-aaa 44x44 CSS px (WCAG 2.5.5).
  batch FILE [--strict]
      JSON {"checks": [...]} -> scorecard. Score starts at 100, minus 10 per failed check
      (floor 0). 90-100 ship, 70-89 fix before release, below 70 systematic rework.
      Items of type "manual" are carried through as needs-device-test.

Every computed result is tagged "tool-verified"; manual items are "needs-device-test".
Exit codes: 0 pass (batch: always 0 unless --strict and violations), 1 fail, 2 usage error.
"""

import argparse
import json
import sys

TEXT_THRESHOLDS = {("AA", False): 4.5, ("AA", True): 3.0, ("AAA", False): 7.0, ("AAA", True): 4.5}
NON_TEXT_THRESHOLD = 3.0
TARGET_MIN = {"ios": 44, "android": 48, "web": 24, "web-aaa": 44}
UNITS = {"ios": "pt", "android": "dp", "web": "px", "web-aaa": "px"}


def parse_color(value):
    """Return (r, g, b, a) floats 0..1 from #RGB, #RGBA, #RRGGBB or #RRGGBBAA."""
    v = value.strip().lstrip("#")
    if len(v) in (3, 4):
        v = "".join(ch * 2 for ch in v)
    if len(v) not in (6, 8):
        raise ValueError(f"unsupported color: {value!r} (use #RGB, #RRGGBB or #RRGGBBAA)")
    try:
        parts = [int(v[i:i + 2], 16) / 255.0 for i in range(0, len(v), 2)]
    except ValueError:
        raise ValueError(f"unsupported color: {value!r}")
    if len(parts) == 3:
        parts.append(1.0)
    return tuple(parts)


def composite(fg, bg):
    a = fg[3]
    return tuple(fg[i] * a + bg[i] * (1 - a) for i in range(3)) + (1.0,)


def luminance(rgb):
    def channel(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(c) for c in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(fg_hex, bg_hex):
    bg = parse_color(bg_hex)
    if bg[3] < 1.0:
        raise ValueError(f"background must be opaque: {bg_hex!r}; list the layers it sits on instead")
    fg = composite(parse_color(fg_hex), bg)
    l1, l2 = luminance(fg), luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return round((hi + 0.05) / (lo + 0.05), 2)


def check_contrast(fg, bgs, large=False, non_text=False, level="AA"):
    ratios = {bg: ratio(fg, bg) for bg in bgs}
    worst_bg = min(ratios, key=ratios.get)
    worst = ratios[worst_bg]
    need = NON_TEXT_THRESHOLD if non_text else TEXT_THRESHOLDS[(level, large)]
    return {"ratio": worst, "worst_background": worst_bg, "all": ratios, "required": need,
            "pass": worst >= need, "confidence": "tool-verified"}


def check_target(w, h, platform="ios"):
    need = TARGET_MIN[platform]
    return {"width": w, "height": h, "required": need, "unit": UNITS[platform],
            "pass": w >= need and h >= need, "confidence": "tool-verified"}


def run_batch(data):
    score = 100
    violations, results, manual = [], [], []
    for item in data.get("checks", []):
        kind = item.get("type")
        name = item.get("name", "element")
        if kind == "contrast":
            bgs = item["bg"] if isinstance(item["bg"], list) else [item["bg"]]
            r = check_contrast(item["fg"], bgs, item.get("large", False), item.get("non_text", False),
                               item.get("level", "AA"))
            r["name"] = name
            results.append(r)
            if not r["pass"]:
                violations.append(f"Contrast {r['ratio']}:1 < {r['required']}:1 for {name} "
                                  f"(worst background {r['worst_background']})")
        elif kind == "target":
            platform = item.get("platform", "ios")
            r = check_target(float(item["w"]), float(item["h"]), platform)
            r["name"] = name
            results.append(r)
            if not r["pass"]:
                violations.append(f"Target {item['w']}x{item['h']}{UNITS[platform]} < "
                                  f"{r['required']}{UNITS[platform]} for {name}")
        elif kind == "manual":
            manual.append({"name": name, "note": item.get("note", ""), "confidence": "needs-device-test"})
            continue
        else:
            raise ValueError(f"unknown check type: {kind!r}")
        if not results[-1]["pass"]:
            score -= 10
    score = max(score, 0)
    verdict = "ship" if score >= 90 else ("fix before release" if score >= 70 else "systematic rework")
    return {"score": score, "verdict": verdict, "violations": violations,
            "results": results, "manual": manual}


def main(argv=None):
    p = argparse.ArgumentParser(description="Contrast and touch-target checker.")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("contrast")
    c.add_argument("fg")
    c.add_argument("bg", nargs="+")
    c.add_argument("--large", action="store_true", help="large text: >=24px regular or >=18.66px bold")
    c.add_argument("--non-text", action="store_true", help="icons, focus rings, control borders (3:1)")
    c.add_argument("--level", choices=["AA", "AAA"], default="AA")
    t = sub.add_parser("target")
    t.add_argument("width", type=float)
    t.add_argument("height", type=float)
    t.add_argument("--platform", choices=sorted(TARGET_MIN), default="ios")
    b = sub.add_parser("batch")
    b.add_argument("file")
    b.add_argument("--strict", action="store_true", help="exit 1 when any violation exists")
    args = p.parse_args(argv)

    try:
        if args.cmd == "contrast":
            r = check_contrast(args.fg, args.bg, args.large, args.non_text, args.level)
            status = "PASSED" if r["pass"] else "FAILED"
            print(f"Contrast Ratio: {r['ratio']}:1 (required {r['required']}:1) [{status}] tool-verified")
            if len(args.bg) > 1:
                print(f"Worst background: {r['worst_background']}")
            return 0 if r["pass"] else 1
        if args.cmd == "target":
            r = check_target(args.width, args.height, args.platform)
            status = "PASSED" if r["pass"] else "FAILED"
            print(f"Tap Target: {args.width:g}x{args.height:g}{r['unit']} "
                  f"(min {r['required']}{r['unit']}) [{status}] tool-verified")
            return 0 if r["pass"] else 1
        with open(args.file, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        out = run_batch(data)
        print(json.dumps(out, indent=2))
        return 1 if (args.strict and out["violations"]) else 0
    except (ValueError, KeyError, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
