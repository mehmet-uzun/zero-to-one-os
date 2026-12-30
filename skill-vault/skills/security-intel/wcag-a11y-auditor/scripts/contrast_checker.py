#!/usr/bin/env python3
"""WCAG 2.2 contrast and target-size checker (standard library only).

The ratio is always computed here, never estimated by eye. Semi-transparent colours are
composited onto their background first, so the effective contrast is what gets graded.
Colour syntax: hex (3, 4, 6, 8 digits), rgb()/rgba(), hsl()/hsla(), oklch(), oklab(),
color(srgb r g b), common names. A background may be a list of layers, top first.

Subcommands:
  pair FG BG [--kind text|large|ui|focus|placeholder] [--base COLOR]
      One pair. Exit 0 pass, 1 fail.
  suggest FG BG [--kind ...] [--level aa|aaa]
      Nearest passing foreground (same hue, lightness moved) and nearest passing background.
  css FILE [FILE ...]
      Unique colour/background pairs declared in the same rule, light and dark contexts,
      with simple var() resolution. Unresolvable values are listed, not guessed.
  batch FILE.json
      Measured checks, typically extracted from the rendered page:
      {"checks": [{"name": "body text", "type": "contrast", "fg": "rgb(118,118,118)",
                   "bg": "#fff", "kind": "text", "theme": "light", "count": 12},
                  {"name": "text on tinted card", "type": "contrast", "fg": "oklch(0.45 0 0)",
                   "bg": ["rgba(0, 0, 0, 0.05)", "rgb(255, 255, 255)"], "kind": "text"},
                  {"name": "close button", "type": "target", "w": 20, "h": 20,
                   "platform": "web", "exception": "spacing"}]}

Kinds and AA thresholds: text 4.5 (AAA 7), large text 3 (AAA 4.5; 24 px, or 18.66 px bold),
ui components and graphical objects 3, focus indicator 3 against adjacent colours,
placeholder 4.5. Disabled controls and pure decoration are exempt: leave them out.
Targets: web 24x24 CSS px is the 2.5.8 AA minimum (44x44 advised for touch); iOS 44x44 pt;
Android 48x48 dp.

Common flags: --json. Exit codes: 0 all pass, 1 any failure, 2 usage or parse error.
"""

import argparse
import colorsys
import json
import math
import re
import sys

NAMED = {
    "black": "000000", "white": "ffffff", "red": "ff0000", "green": "008000", "blue": "0000ff",
    "yellow": "ffff00", "cyan": "00ffff", "aqua": "00ffff", "magenta": "ff00ff", "fuchsia": "ff00ff",
    "gray": "808080", "grey": "808080", "silver": "c0c0c0", "maroon": "800000", "olive": "808000",
    "lime": "00ff00", "navy": "000080", "teal": "008080", "purple": "800080", "orange": "ffa500",
    "pink": "ffc0cb", "brown": "a52a2a", "gold": "ffd700", "coral": "ff7f50", "salmon": "fa8072",
    "tomato": "ff6347", "crimson": "dc143c", "darkred": "8b0000", "darkgreen": "006400",
    "darkblue": "00008b", "indigo": "4b0082", "violet": "ee82ee", "beige": "f5f5dc", "ivory": "fffff0",
    "darkgray": "a9a9a9", "darkgrey": "a9a9a9", "lightgray": "d3d3d3", "lightgrey": "d3d3d3",
    "dimgray": "696969", "dimgrey": "696969", "gainsboro": "dcdcdc", "whitesmoke": "f5f5f5",
    "slategray": "708090", "slategrey": "708090", "lightslategray": "778899",
    "darkslategray": "2f4f4f", "rebeccapurple": "663399",
}

AA = {"text": 4.5, "large": 3.0, "ui": 3.0, "focus": 3.0, "placeholder": 4.5}
AAA = {"text": 7.0, "large": 4.5, "ui": 3.0, "focus": 3.0, "placeholder": 7.0}
TARGET_MIN = {"web": 24, "ios": 44, "android": 48}
TOUCH_ADVISED = 44
TARGET_EXCEPTIONS = {"spacing", "equivalent", "inline", "user-agent", "essential"}


# --------------------------------------------------------------------------- colour parsing

def _num(token, scale):
    token = token.strip()
    if token.endswith("%"):
        return float(token[:-1]) / 100.0 * scale
    return float(token)


def parse_color(text):
    """Return (r, g, b, a) with r, g, b in 0..255 floats and a in 0..1."""
    s = text.strip().lower()
    if s == "transparent":
        return (0.0, 0.0, 0.0, 0.0)
    if s in NAMED:
        s = "#" + NAMED[s]
    m = re.fullmatch(r"#([0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})", s)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        a = int(h[6:8], 16) / 255.0 if len(h) == 8 else 1.0
        return (float(r), float(g), float(b), a)
    m = re.fullmatch(r"(rgba?|hsla?)\((.*)\)", s)
    if m:
        fn, body = m.group(1), m.group(2)
        parts = re.split(r"\s*,\s*|\s*/\s*|\s+", body.strip())
        parts = [p for p in parts if p]
        if len(parts) not in (3, 4):
            raise ValueError("cannot parse colour %r" % text)
        alpha = _num(parts[3], 1.0) if len(parts) == 4 else 1.0
        if fn.startswith("rgb"):
            r, g, b = (_num(p, 255.0) for p in parts[:3])
        else:
            hue = float(parts[0].replace("deg", "")) % 360 / 360.0
            sat, light = _num(parts[1], 1.0), _num(parts[2], 1.0)
            if not parts[1].endswith("%"):
                sat /= 100.0
            if not parts[2].endswith("%"):
                light /= 100.0
            rr, gg, bb = colorsys.hls_to_rgb(hue, light, sat)
            r, g, b = rr * 255, gg * 255, bb * 255
        clamp = lambda v: max(0.0, min(255.0, v))
        return (clamp(r), clamp(g), clamp(b), max(0.0, min(1.0, alpha)))
    m = re.fullmatch(r"(oklch|oklab|color)\((.*)\)", s)
    if m:
        fn, body = m.group(1), m.group(2).strip()
        alpha = 1.0
        if "/" in body:
            body, a = body.rsplit("/", 1)
            alpha = _num(a, 1.0)
        parts = body.split()
        if fn == "color":
            if not parts or parts[0] != "srgb" or len(parts) != 4:
                raise ValueError("only color(srgb r g b) is supported, got %r" % text)
            r, g, b = (_num(p, 1.0) * 255 for p in parts[1:])
        else:
            if len(parts) != 3:
                raise ValueError("cannot parse colour %r" % text)
            lightness = _num(parts[0], 1.0)
            if fn == "oklch":
                chroma = _num(parts[1], 0.4)
                hue = 0.0 if parts[2] == "none" else math.radians(float(parts[2].replace("deg", "")))
                a_, b_ = chroma * math.cos(hue), chroma * math.sin(hue)
            else:
                a_, b_ = _num(parts[1], 0.4), _num(parts[2], 0.4)
            r, g, b = (c * 255 for c in _oklab_to_srgb(lightness, a_, b_))
        clamp = lambda v: max(0.0, min(255.0, v))
        return (clamp(r), clamp(g), clamp(b), max(0.0, min(1.0, alpha)))
    raise ValueError("cannot parse colour %r (use hex, rgb(), hsl(), oklch(), oklab(), color(srgb ...) or a common name)" % text)


def _oklab_to_srgb(L, a, b):
    """OKLab to gamma-encoded sRGB in 0..1 (clipped to the sRGB gamut)."""
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b
    l, m, s = l_ ** 3, m_ ** 3, s_ ** 3
    lin = (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
           -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
           -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)
    out = []
    for c in lin:
        c = max(0.0, min(1.0, c))
        out.append(12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055)
    return out


def to_hex(rgb):
    return "#%02x%02x%02x" % tuple(int(round(c)) for c in rgb[:3])


def composite(top, bottom):
    """Alpha-composite top (rgba) over an opaque bottom (rgb or rgba with a=1)."""
    a = top[3]
    return tuple(top[i] * a + bottom[i] * (1 - a) for i in range(3))


def effective_pair(fg, bg, base="#ffffff"):
    """Resolve both colours to opaque RGB: background layers over base, then fg over the result.

    bg is one colour, or a list of layers from the element up to its first opaque ancestor
    (top layer first), as the in-page probe returns them.
    """
    layers = [bg] if isinstance(bg, str) else list(bg)
    if not layers:
        raise ValueError("empty background")
    rgb = parse_color(base)[:3]
    translucent = False
    for layer in reversed(layers):
        c = parse_color(layer)
        if c[3] < 1:
            translucent = True
            rgb = composite(c, rgb)
        else:
            rgb = c[:3]
    fg_rgba = parse_color(fg)
    fg_rgb = composite(fg_rgba, rgb) if fg_rgba[3] < 1 else fg_rgba[:3]
    return fg_rgb, rgb, translucent or fg_rgba[3] < 1 or len(layers) > 1


# --------------------------------------------------------------------------- WCAG maths

def luminance(rgb):
    def ch(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(rgb1, rgb2):
    l1, l2 = luminance(rgb1), luminance(rgb2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def required(kind, level="aa"):
    table = AAA if level == "aaa" else AA
    if kind not in table:
        raise ValueError("unknown kind %r (text, large, ui, focus, placeholder)" % kind)
    return table[kind]


def check_pair(fg, bg, kind="text", level="aa", base="#ffffff"):
    fg_rgb, bg_rgb, translucent = effective_pair(fg, bg, base)
    r = ratio(fg_rgb, bg_rgb)
    need = required(kind, level)
    return {
        "fg": fg, "bg": bg, "kind": kind, "level": level.upper(),
        "effective_fg": to_hex(fg_rgb), "effective_bg": to_hex(bg_rgb), "translucent": translucent,
        "ratio": round(r, 2), "required": need, "pass": r >= need,
        "aa_text": r >= 4.5, "aa_large": r >= 3.0, "aaa_text": r >= 7.0,
    }


def _shift_lightness(rgb, target_ratio, against):
    """Smallest lightness change (HLS, same hue and saturation) that reaches target_ratio."""
    h, l, s = colorsys.rgb_to_hls(*(c / 255.0 for c in rgb))
    best = None
    for direction in (-1, 1):
        for step in range(1, 101):
            nl = l + direction * step / 100.0
            if nl < 0 or nl > 1:
                break
            cand = tuple(c * 255 for c in colorsys.hls_to_rgb(h, nl, s))
            if ratio(cand, against) >= target_ratio:
                if best is None or step < best[0]:
                    best = (step, direction, cand)
                break
    if best is None:
        return None
    step, direction, cand = best
    return {"hex": to_hex(cand), "lightness_change": round(direction * step / 100.0, 2),
            "ratio": round(ratio(cand, against), 2)}


def suggest(fg, bg, kind="text", level="aa", base="#ffffff"):
    fg_rgb, bg_rgb, _ = effective_pair(fg, bg, base)
    need = required(kind, level)
    cur = ratio(fg_rgb, bg_rgb)
    out = {"fg": fg, "bg": bg, "kind": kind, "ratio": round(cur, 2), "required": need, "pass": cur >= need}
    if cur < need:
        out["foreground_option"] = _shift_lightness(fg_rgb, need, bg_rgb)
        out["background_option"] = _shift_lightness(bg_rgb, need, fg_rgb)
    return out


# --------------------------------------------------------------------------- CSS extraction

def iter_css_blocks(text):
    """Yield (context_preludes, selector, body) for every innermost declaration block."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    stack = []
    buf = ""
    for ch in text:
        if ch == "{":
            stack.append(buf.strip())
            buf = ""
        elif ch == "}":
            if stack:
                prelude = stack.pop()
                if ";" in buf or ":" in buf:
                    yield list(stack), prelude, buf
            buf = ""
        else:
            buf += ch


def _declarations(body):
    decls = {}
    for part in body.split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            decls[k.strip().lower()] = v.strip().replace("!important", "").strip()
    return decls


def _resolve(value, variables, depth=0):
    m = re.search(r"var\(\s*(--[\w-]+)\s*(?:,\s*([^()]*(?:\([^()]*\))?[^()]*))?\)", value)
    if not m or depth > 8:
        return value
    name, fallback = m.group(1), m.group(2)
    rep = variables.get(name, fallback.strip() if fallback else None)
    if rep is None:
        return None
    return _resolve(value[:m.start()] + rep + value[m.end():], variables, depth + 1)


COLOR_TOKEN = re.compile(r"#[0-9a-fA-F]{3,8}\b|(?:rgba?|hsla?|oklch|oklab|color)\([^)]*\)|\b[a-zA-Z]+\b")


def _first_color(value):
    """First token in a declaration value that parses as a colour (skips keywords like 'none')."""
    if value is None:
        return None
    for m in COLOR_TOKEN.finditer(value):
        try:
            parse_color(m.group(0))
            return m.group(0)
        except ValueError:
            continue
    return None


def css_pairs(paths):
    blocks = []
    for p in paths:
        with open(p, encoding="utf-8", errors="replace") as fh:
            for ctx, sel, body in iter_css_blocks(fh.read()):
                theme = "dark" if any("dark" in c.lower() for c in ctx + [sel]) else "light"
                blocks.append((p, theme, sel, _declarations(body)))
    variables = {"light": {}, "dark": {}}
    for _p, theme, _sel, decls in blocks:
        for k, v in decls.items():
            if k.startswith("--"):
                if theme == "light":
                    variables["light"][k] = v
                    variables["dark"].setdefault(k, v)
                else:
                    variables["dark"][k] = v
    has_dark_vars = any(variables["dark"].get(k) != v for k, v in variables["light"].items()) or \
        any(k not in variables["light"] for k in variables["dark"])
    seen = {}
    unresolved = []
    for p, theme, sel, decls in blocks:
        fg_raw = decls.get("color")
        bg_raw = decls.get("background-color") or decls.get("background")
        if not fg_raw or not bg_raw:
            continue
        themes = [theme]
        if theme == "light" and has_dark_vars and "var(" in fg_raw + bg_raw:
            themes.append("dark")  # same rule, re-evaluated with the dark-theme variables
        for th in themes:
            fg = _first_color(_resolve(fg_raw, variables[th]))
            bg_val = _resolve(bg_raw, variables[th])
            if bg_val and re.search(r"gradient|url\(", bg_val):
                unresolved.append({"file": p, "selector": sel, "theme": th, "reason": "gradient or image background: measure on the rendered page"})
                continue
            bg = _first_color(bg_val)
            if not fg or not bg:
                unresolved.append({"file": p, "selector": sel, "theme": th, "reason": "could not resolve %r on %r" % (fg_raw, bg_raw)})
                continue
            key = (fg.lower(), bg.lower(), th)
            if key in seen:
                seen[key]["selectors"].append(sel)
                continue
            res = check_pair(fg, bg, "text")
            res.update(theme=th, file=p, selectors=[sel])
            seen[key] = res
    return list(seen.values()), unresolved


# --------------------------------------------------------------------------- batch

def check_target(item):
    platform = str(item.get("platform", "web")).lower()
    w, h = float(item["w"]), float(item["h"])
    need = TARGET_MIN.get(platform, 24)
    res = {"name": item.get("name", "target"), "type": "target", "platform": platform,
           "w": w, "h": h, "required": need, "pass": w >= need and h >= need}
    exc = item.get("exception")
    if not res["pass"] and exc:
        if exc not in TARGET_EXCEPTIONS:
            raise ValueError("unknown target exception %r" % exc)
        res["pass"] = True
        res["note"] = "passes only through the %s exception: verify it on the page" % exc
        res["confidence"] = "needs check"
    elif platform == "web" and res["pass"] and (w < TOUCH_ADVISED or h < TOUCH_ADVISED):
        res["note"] = "meets 2.5.8 AA; below the %d px advised for touch" % TOUCH_ADVISED
    res.setdefault("confidence", "tool-verified")
    return res


def run_batch(data, level="aa", base="#ffffff"):
    results = []
    for item in data.get("checks", []):
        if item.get("type", "contrast") == "target":
            results.append(check_target(item))
            continue
        kind = item.get("kind", "text")
        r = check_pair(item["fg"], item["bg"], kind, level, item.get("base", base))
        r.update(name=item.get("name", ""), type="contrast", theme=item.get("theme", ""),
                 count=item.get("count", 1), confidence="tool-verified")
        if r["translucent"]:
            r["note"] = "translucent colour composited onto its background"
        results.append(r)
    failed = [r for r in results if not r["pass"]]
    worst = sorted([r for r in failed if r["type"] == "contrast"], key=lambda r: r["ratio"] / r["required"])
    total = len(results)
    return {
        "level": level.upper(),
        "checked": total,
        "passed": total - len(failed),
        "compliance_pct": round(100.0 * (total - len(failed)) / total, 1) if total else 100.0,
        "worst": [{"name": r["name"], "ratio": r["ratio"], "required": r["required"], "theme": r.get("theme", "")} for r in worst[:5]],
        "results": results,
    }


# --------------------------------------------------------------------------- cli

def _print(obj, as_json, text):
    print(json.dumps(obj, indent=1) if as_json else text)


def main(argv=None):
    ap = argparse.ArgumentParser(description="WCAG 2.2 contrast and target-size checker.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pair")
    p.add_argument("fg"); p.add_argument("bg")
    p.add_argument("--kind", default="text"); p.add_argument("--level", default="aa", choices=["aa", "aaa"])
    p.add_argument("--base", default="#ffffff", help="page colour under a translucent background")
    p.add_argument("--json", action="store_true")
    s = sub.add_parser("suggest")
    s.add_argument("fg"); s.add_argument("bg")
    s.add_argument("--kind", default="text"); s.add_argument("--level", default="aa", choices=["aa", "aaa"])
    s.add_argument("--json", action="store_true")
    c = sub.add_parser("css")
    c.add_argument("files", nargs="+"); c.add_argument("--json", action="store_true")
    b = sub.add_parser("batch")
    b.add_argument("file"); b.add_argument("--level", default="aa", choices=["aa", "aaa"])
    b.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    try:
        if args.cmd == "pair":
            r = check_pair(args.fg, args.bg, args.kind, args.level, args.base)
            _print(r, args.json, "%s on %s: %.2f:1 (%s %s needs %.1f) %s%s" % (
                args.fg, args.bg, r["ratio"], r["level"], r["kind"], r["required"], "PASS" if r["pass"] else "FAIL",
                "  [effective %s on %s]" % (r["effective_fg"], r["effective_bg"]) if r["translucent"] else ""))
            return 0 if r["pass"] else 1
        if args.cmd == "suggest":
            r = suggest(args.fg, args.bg, args.kind, args.level)
            lines = ["%s on %s: %.2f:1, needs %.1f: %s" % (args.fg, args.bg, r["ratio"], r["required"], "PASS" if r["pass"] else "FAIL")]
            for key, label in (("foreground_option", "foreground"), ("background_option", "background")):
                opt = r.get(key)
                if opt:
                    lines.append("  change %s to %s (%.2f:1)" % (label, opt["hex"], opt["ratio"]))
                elif key in r:
                    lines.append("  no %s of the same hue reaches the target" % label)
            _print(r, args.json, "\n".join(lines))
            return 0 if r["pass"] else 1
        if args.cmd == "css":
            pairs, unresolved = css_pairs(args.files)
            fails = [x for x in pairs if not x["pass"]]
            if args.json:
                print(json.dumps({"pairs": pairs, "unresolved": unresolved}, indent=1))
            else:
                for x in sorted(pairs, key=lambda x: x["ratio"]):
                    print("%-4s %5.2f:1  %s on %s  [%s]  %s" % ("PASS" if x["pass"] else "FAIL", x["ratio"], x["fg"], x["bg"],
                                                               x["theme"], ", ".join(x["selectors"])[:80]))
                for u in unresolved:
                    print("SKIP  %s  %s" % (u["selector"][:60], u["reason"]))
                print("%d unique pairs, %d fail AA text; %d unresolved" % (len(pairs), len(fails), len(unresolved)))
            return 1 if fails else 0
        if args.cmd == "batch":
            with open(args.file, encoding="utf-8") as fh:
                data = json.load(fh)
            r = run_batch(data, args.level)
            lines = ["%d/%d checks pass (%.1f%%), level %s" % (r["passed"], r["checked"], r["compliance_pct"], r["level"])]
            for x in r["results"]:
                if x["type"] == "target":
                    lines.append("%-4s target %-28s %gx%g (%s min %d)%s" % ("PASS" if x["pass"] else "FAIL", x["name"][:28], x["w"], x["h"],
                                                                         x["platform"], x["required"], "  " + x["note"] if x.get("note") else ""))
                else:
                    lines.append("%-4s %5.2f:1 %-24s %s on %s (%s, needs %.1f)%s" % ("PASS" if x["pass"] else "FAIL", x["ratio"], x["name"][:24],
                                                                                 x["fg"], x["bg"] if isinstance(x["bg"], str) else " over ".join(x["bg"]), x["kind"], x["required"], "  " + x["note"] if x.get("note") else ""))
            _print(r, args.json, "\n".join(lines))
            return 0 if r["passed"] == r["checked"] else 1
    except (ValueError, KeyError, OSError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(main())
