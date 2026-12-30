#!/usr/bin/env python3
"""convert.py: markdown file to a single-file interactive HTML document (parse, render, inject).

Stdlib only. Runs the three stages in-process, resolves the output path with a collision suffix
(doc-<slug>.html, doc-<slug>-2.html, ...) and prints a short JSON summary. Never overwrites an
existing file unless --on-collision overwrite is given.

Usage:
    python3 convert.py --input spec.md [--out DIR] [--style technical|editorial|minimal|playful|paper]
                       [--features search,copycode,smoothscroll,scrollspy] [--cdn] [--lang tr]
                       [--config cfg.json] [--on-collision suffix|timestamp|overwrite]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import html_renderer as hr  # noqa: E402
import interactivity_injector as ii  # noqa: E402
import markdown_parser as mp  # noqa: E402


def resolve_output(input_path: Path, out_dir: str | None, on_collision: str) -> Path:
    base = Path(out_dir).expanduser() if out_dir else Path.cwd() / "html-out"
    base.mkdir(parents=True, exist_ok=True)
    if not os.access(base, os.W_OK):
        raise PermissionError(f"output directory not writable: {base}")
    slug = mp.slugify(input_path.stem)
    target = base / f"doc-{slug}.html"
    if not target.exists() or on_collision == "overwrite":
        return target
    if on_collision == "timestamp":
        return base / f"doc-{slug}-{dt.datetime.now().strftime('%Y%m%dT%H%M%S')}.html"
    for n in range(2, 1000):
        cand = base / f"doc-{slug}-{n}.html"
        if not cand.exists():
            return cand
    return base / f"doc-{slug}-{dt.datetime.now().strftime('%Y%m%dT%H%M%S')}.html"


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", help="output directory (default ./html-out)")
    ap.add_argument("--style", choices=sorted(hr.STYLE_CSS))
    ap.add_argument("--features", default=",".join(ii.ALL))
    ap.add_argument("--cdn", action="store_true", help="add Google Fonts and Prism.js (external requests)")
    ap.add_argument("--lang")
    ap.add_argument("--config")
    ap.add_argument("--on-collision", choices=["suffix", "timestamp", "overwrite"], default="suffix")
    a = ap.parse_args(argv)

    src = Path(a.input)
    if not src.exists():
        print(json.dumps({"error": f"input not found: {src}"}))
        return 2
    feats = [f.strip() for f in a.features.split(",") if f.strip()]
    bad = [f for f in feats if f not in ii.ALL]
    if bad:
        print(json.dumps({"error": f"unknown features {bad}"}))
        return 2
    sections = mp.parse_markdown(src.read_text(encoding="utf-8"))
    cfg = hr.load_config(a.config)
    if a.style:
        cfg["style"] = a.style
    if a.cdn:
        cfg["cdn"] = True
    if a.lang:
        cfg["lang"] = a.lang
    page = hr.render(sections, cfg)
    page, _ = ii.inject(page, feats)
    try:
        dest = resolve_output(src, a.out, a.on_collision)
    except PermissionError as e:
        print(json.dumps({"error": str(e)}))
        return 3
    dest.write_text(page, encoding="utf-8")
    print(json.dumps({
        "input": str(src), "input_lines": sections["meta"]["line_count"], "output": str(dest),
        "bytes": len(page.encode("utf-8")), "title": sections["meta"]["title"], "style": cfg["style"],
        "sections": sections["meta"]["section_count"], "features": feats, "external_requests": bool(cfg.get("cdn")),
        "advisory": "under 100 lines: plain markdown is usually enough" if sections["meta"]["line_count"] < 100 else "",
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
