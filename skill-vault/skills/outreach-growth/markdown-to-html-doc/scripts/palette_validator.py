#!/usr/bin/env python3
"""palette_validator.py: validate brand HEX colours and derive the 12-token --md-* palette.

Stdlib only. Checks WCAG 2.2 contrast (body text, accent, link on background) and
derives missing tokens. Link colour is walked toward 4.5:1 on the background.

Usage:
    python3 palette_validator.py --primary "#2B5CA8" --output json
    python3 palette_validator.py --primary "#0A1628" --accent "#00D4AA"
    python3 palette_validator.py --sample
Exit code 1 when a hard contrast check fails.
"""
from __future__ import annotations

import argparse
import colorsys
import json
import re
import sys

HEX_RE = re.compile(r"^#?([0-9a-fA-F]{6})$")
RGB = tuple


def parse_hex(s: str) -> RGB:
    m = HEX_RE.match(s.strip())
    if not m:
        raise ValueError(f"invalid HEX '{s}', expected #RRGGBB")
    h = m.group(1)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def to_hex(c: RGB) -> str:
    return "#{:02X}{:02X}{:02X}".format(*c)


def luminance(c: RGB) -> float:
    def lin(v: int) -> float:
        v /= 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = c
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast(a: RGB, b: RGB) -> float:
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def lighten(c: RGB, pct: float) -> RGB:
    h, l, s = colorsys.rgb_to_hls(*(v / 255.0 for v in c))
    r, g, b = colorsys.hls_to_rgb(h, min(1.0, max(0.0, l + pct)), s)
    return (int(r * 255), int(g * 255), int(b * 255))


def shift_hue(c: RGB, deg: float) -> RGB:
    h, l, s = colorsys.rgb_to_hls(*(v / 255.0 for v in c))
    r, g, b = colorsys.hls_to_rgb((h + deg / 360.0) % 1.0, l, s)
    return (int(r * 255), int(g * 255), int(b * 255))


def rgba(c: RGB, a: float) -> str:
    return f"rgba({c[0]}, {c[1]}, {c[2]}, {a})"


def is_dark(c: RGB) -> bool:
    return luminance(c) < 0.18


def ensure_contrast(fg: RGB, bg: RGB, target: float = 4.5) -> RGB:
    step = 0.04 if luminance(bg) < 0.5 else -0.04
    cur = fg
    for _ in range(25):
        if contrast(cur, bg) >= target:
            return cur
        nxt = lighten(cur, step)
        if nxt == cur:
            break
        cur = nxt
    return cur


def derive_palette(primary: RGB, accent: RGB | None = None, bg: RGB | None = None,
                   text: RGB | None = None) -> dict[str, str]:
    """Dark primary: dark document. Otherwise a near-neutral light document with primary as accent."""
    if bg is None:
        if is_dark(primary):
            bg = primary
        else:
            h, _, _ = colorsys.rgb_to_hls(*(v / 255.0 for v in primary))
            r, g, b = colorsys.hls_to_rgb(h, 0.97, 0.04)
            bg = (int(r * 255), int(g * 255), int(b * 255))
    dark = is_dark(bg)
    if text is None:
        text = (247, 247, 242) if dark else (16, 24, 32)
    if accent is None:
        accent = lighten(shift_hue(primary, 160), 0.45) if is_dark(primary) else primary
    surface = lighten(bg, 0.06 if dark else -0.03)
    border = lighten(bg, 0.12 if dark else -0.08)
    code_bg = lighten(bg, 0.04 if dark else -0.04)
    link = ensure_contrast(accent, bg)
    green, amber = (16, 168, 92), (200, 124, 16)
    if not dark:
        green, amber = lighten(green, -0.08), lighten(amber, -0.04)
    return {
        "--md-bg": to_hex(bg), "--md-surface": to_hex(surface), "--md-border": to_hex(border),
        "--md-text": to_hex(text), "--md-text-muted": rgba(text, 0.68),
        "--md-accent": to_hex(ensure_contrast(accent, bg, 3.0)), "--md-accent-soft": rgba(accent, 0.14),
        "--md-code-bg": to_hex(code_bg), "--md-link": to_hex(link),
        "--md-link-hover": to_hex(lighten(link, 0.08 if dark else -0.06)),
        "--md-success": to_hex(ensure_contrast(green, bg, 3.0)), "--md-warn": to_hex(ensure_contrast(amber, bg, 3.0)),
    }


def validate(primary: str, accent=None, bg=None, text=None) -> dict:
    findings = []

    def add(rule, level, msg):
        findings.append({"rule": rule, "level": level, "message": msg})

    try:
        p = parse_hex(primary)
        a = parse_hex(accent) if accent else None
        b = parse_hex(bg) if bg else None
        t = parse_hex(text) if text else None
    except ValueError as e:
        add("hex", "FAIL", str(e))
        return {"verdict": "FAIL", "findings": findings, "derived_palette": {}}
    pal = derive_palette(p, a, b, t)
    bgc, tc, ac, lc = (parse_hex(pal[k]) for k in ("--md-bg", "--md-text", "--md-accent", "--md-link"))
    r = contrast(tc, bgc)
    add("text-on-bg", "PASS" if r >= 4.5 else ("WARN" if r >= 3 else "FAIL"), f"body text {r:.2f}:1 (need 4.5)")
    r = contrast(ac, bgc)
    add("accent-on-bg", "PASS" if r >= 3 else "WARN", f"accent {r:.2f}:1 (need 3 for UI)")
    r = contrast(lc, bgc)
    add("link-on-bg", "PASS" if r >= 4.5 else ("WARN" if r >= 3 else "FAIL"), f"link {r:.2f}:1 (need 4.5)")
    verdict = "FAIL" if any(f["level"] == "FAIL" for f in findings) else (
        "WARN" if any(f["level"] == "WARN" for f in findings) else "PASS")
    return {"verdict": verdict, "findings": findings, "derived_palette": pal}


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--primary"); ap.add_argument("--accent"); ap.add_argument("--bg"); ap.add_argument("--text")
    ap.add_argument("--sample", action="store_true")
    ap.add_argument("--output", choices=["human", "json"], default="human")
    a = ap.parse_args(argv)
    if a.sample:
        res = validate("#2B5CA8")
    elif a.primary:
        res = validate(a.primary, a.accent, a.bg, a.text)
    else:
        ap.print_help(); return 0
    if a.output == "json":
        print(json.dumps(res, indent=2))
    else:
        print(f"verdict: {res['verdict']}")
        for f in res["findings"]:
            print(f"  [{f['level']}] {f['rule']}: {f['message']}")
        for k, v in res["derived_palette"].items():
            print(f"  {k:<18s} {v}")
    return 1 if res["verdict"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
