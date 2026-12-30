#!/usr/bin/env python3
"""svg_check.py - static checks for SVG marks and icon sets (standard library only).

Per file:
  FAIL  not XML / no <svg> root, no viewBox, <script>, <foreignObject>, on* event
        attributes, raster <image> or external references, <text> (unless --allow-text),
        <title> missing in icon mode, more distinct colors than --max-colors in mark mode
  WARN  <title> missing in mark mode, hardcoded colors in icon mode, more drawable shapes
        than --max-shapes in mark mode, strokes thinner than 1 px at --min-size,
        non-square viewBox in icon mode, file larger than 10 KB
Per set (2+ files):
  WARN  mixed viewBoxes or stroke widths

Exit code: 0 = no FAIL, 1 = at least one FAIL, 2 = usage error.

Examples:
  python3 svg_check.py icons/*.svg --mode icon --min-size 16
  python3 svg_check.py logo/mark.svg --mode mark --max-colors 3 --max-shapes 7
"""

from __future__ import annotations

import argparse
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Set, Tuple

DRAWABLE = {"path", "rect", "circle", "ellipse", "polygon", "polyline", "line"}
COLOR_PROPS = ("fill", "stroke", "stop-color", "color", "flood-color", "lighting-color")
NON_COLORS = {"none", "currentcolor", "inherit", "transparent", "context-fill", "context-stroke", ""}
SIZE_LIMIT = 10 * 1024
HREF_ATTRS = ("href", "{http://www.w3.org/1999/xlink}href")


@dataclass
class Report:
    path: Path
    fails: List[str] = field(default_factory=list)
    warns: List[str] = field(default_factory=list)
    viewbox: Optional[Tuple[float, float, float, float]] = None
    stroke_widths: Set[str] = field(default_factory=set)
    colors: Set[str] = field(default_factory=set)
    shapes: int = 0


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def parse_style(style: str) -> dict:
    out = {}
    for part in style.split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            out[k.strip().lower()] = v.strip()
    return out


def normalize_color(value: str) -> Optional[str]:
    v = value.strip().lower()
    if v in NON_COLORS or v.startswith("url("):
        return None
    m = re.fullmatch(r"#([0-9a-f]{3})", v)
    if m:
        return "#" + "".join(c * 2 for c in m.group(1))
    return v


def parse_viewbox(value: str) -> Optional[Tuple[float, float, float, float]]:
    parts = re.split(r"[\s,]+", value.strip())
    if len(parts) != 4:
        return None
    try:
        return tuple(float(p) for p in parts)  # type: ignore[return-value]
    except ValueError:
        return None


def check_file(path: Path, mode: str, max_colors: int, max_shapes: int, min_size: int,
               allow_text: bool) -> Report:
    rep = Report(path)
    try:
        raw = path.read_bytes()
        root = ET.fromstring(raw)
    except (OSError, ET.ParseError) as exc:
        rep.fails.append(f"not valid XML: {exc}")
        return rep
    if local(root.tag) != "svg":
        rep.fails.append("root element is not <svg>")
        return rep
    if len(raw) > SIZE_LIMIT:
        rep.warns.append(f"file is {len(raw) // 1024} KB; optimize paths")

    vb_attr = root.get("viewBox")
    if not vb_attr:
        rep.fails.append("missing viewBox")
    else:
        rep.viewbox = parse_viewbox(vb_attr)
        if rep.viewbox is None:
            rep.fails.append(f"invalid viewBox '{vb_attr}'")
        elif mode == "icon" and rep.viewbox[2] != rep.viewbox[3]:
            rep.warns.append(f"non-square viewBox {vb_attr}")

    has_title = False
    has_text = False
    for el in root.iter():
        name = local(el.tag)
        if name == "title" and (el.text or "").strip():
            has_title = True
        if name in ("text", "tspan", "textPath"):
            has_text = True
        if name in ("script", "foreignObject"):
            rep.fails.append(f"<{name}> is not allowed")
        if name == "image":
            rep.fails.append("raster <image> is not allowed; draw shapes")
        if name == "style" and el.text and re.search(r"@import|url\(\s*['\"]?(?:https?:|data:)", el.text):
            rep.fails.append("<style> loads external or embedded resources")
        for attr, value in el.attrib.items():
            a = local(attr).lower()
            if a.startswith("on"):
                rep.fails.append(f"event attribute '{a}' on <{name}>")
            if attr in HREF_ATTRS or a == "href":
                if not value.startswith("#"):
                    rep.fails.append(f"external reference '{value[:40]}' on <{name}>")
        if name in DRAWABLE:
            rep.shapes += 1
        props = {k: v for k, v in el.attrib.items()}
        props.update(parse_style(el.get("style", "")))
        for prop in COLOR_PROPS:
            if prop in props:
                c = normalize_color(props[prop])
                if c:
                    rep.colors.add(c)
        sw = props.get("stroke-width")
        if sw is not None:
            rep.stroke_widths.add(sw.strip())

    if has_text and not allow_text:
        rep.fails.append("<text> found; outline text to paths (or pass --allow-text for drafts)")
    if not has_title:
        (rep.fails if mode == "icon" else rep.warns).append("missing <title>")
    if mode == "icon" and rep.colors:
        rep.warns.append(f"hardcoded colors {sorted(rep.colors)}; use currentColor")
    if mode == "mark":
        if len(rep.colors) > max_colors:
            rep.fails.append(f"{len(rep.colors)} distinct colors > {max_colors}: {sorted(rep.colors)}")
        if rep.shapes > max_shapes:
            rep.warns.append(f"{rep.shapes} drawable shapes > {max_shapes}; simplify or merge")
    if rep.viewbox and min_size > 0:
        vb_size = max(rep.viewbox[2], rep.viewbox[3]) or 1
        for sw in rep.stroke_widths:
            try:
                width = float(re.sub(r"px$", "", sw))
            except ValueError:
                continue
            px = width * min_size / vb_size
            if 0 < px < 1:
                rep.warns.append(f"stroke-width {sw} renders {px:.2f} px at {min_size} px; thicken")
    return rep


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="+")
    p.add_argument("--mode", choices=("icon", "mark"), default="icon")
    p.add_argument("--max-colors", type=int, default=3, help="mark mode: distinct colors incl. background")
    p.add_argument("--max-shapes", type=int, default=7, help="mark mode: drawable shapes before WARN")
    p.add_argument("--min-size", type=int, default=16, help="smallest render size in px for stroke check")
    p.add_argument("--allow-text", action="store_true")
    args = p.parse_args(argv)

    reports = []
    for f in args.files:
        path = Path(f)
        if not path.is_file():
            print(f"FAIL {f}: not found")
            reports.append(Report(path, fails=["not found"]))
            continue
        reports.append(check_file(path, args.mode, args.max_colors, args.max_shapes, args.min_size,
                                  args.allow_text))

    total_fail = 0
    for rep in reports:
        for msg in rep.fails:
            print(f"FAIL {rep.path}: {msg}")
        for msg in rep.warns:
            print(f"WARN {rep.path}: {msg}")
        if not rep.fails and not rep.warns:
            print(f"PASS {rep.path}")
        total_fail += len(rep.fails)

    valid = [r for r in reports if r.viewbox]
    if len(valid) > 1:
        boxes = {r.viewbox for r in valid}
        if len(boxes) > 1:
            print(f"WARN set: mixed viewBoxes {sorted(boxes)}")
        widths = set().union(*(r.stroke_widths for r in valid))
        if len(widths) > 1:
            print(f"WARN set: mixed stroke widths {sorted(widths)}")
        else:
            print(f"INFO set: viewBox {next(iter(boxes))}, stroke widths {sorted(widths) or ['none']}")
    print(f"{'FAIL' if total_fail else 'PASS'} {len(reports)} file(s), {total_fail} fail")
    return 1 if total_fail else 0


if __name__ == "__main__":
    sys.exit(main())
