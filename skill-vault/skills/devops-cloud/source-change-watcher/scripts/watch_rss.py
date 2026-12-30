#!/usr/bin/env python3
"""Watch an RSS 2.0 or Atom feed; print new items, silent when nothing is new.

  watch_rss.py --name news --url https://example.com/feed.xml --max 5

First run records a baseline and prints nothing. Later runs print items whose
<guid> / <id> is not in the watermark. Exit 2 on fetch or parse errors (state untouched).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).parent))
from _watermark import FetchError, Watermark, fetch, format_items_as_markdown  # noqa: E402


def _strip_ns(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def parse_feed(xml_bytes: bytes):
    """Return [{id, title, url, summary}] from RSS 2.0 <item> or Atom <entry>."""
    root = ET.fromstring(xml_bytes)  # ParseError handled by caller
    entries = []
    for node in root.iter():
        if _strip_ns(node.tag) not in {"item", "entry"}:
            continue
        kids = {}
        for c in node:
            kids.setdefault(_strip_ns(c.tag), c)  # first wins (Atom may carry several <link>)
        guid_el = kids.get("guid") if kids.get("guid") is not None else kids.get("id")
        link_el = kids.get("link")
        href = ""
        if link_el is not None:
            href = link_el.attrib.get("href") or (link_el.text or "").strip()
        guid = ((guid_el.text or "").strip() if guid_el is not None else "") or href
        if not guid:
            continue
        title_el = kids.get("title")
        summ_el = kids.get("description") if kids.get("description") is not None else kids.get("summary")
        entries.append({
            "id": guid,
            "title": (title_el.text or "").strip() if title_el is not None else "",
            "url": href,
            "summary": (summ_el.text or "").strip() if summ_el is not None else "",
        })
    return entries


def main() -> int:
    p = argparse.ArgumentParser(description="Watch an RSS/Atom feed.")
    p.add_argument("--name", required=True, help="watcher name (state file name)")
    p.add_argument("--url", required=True)
    p.add_argument("--max", type=int, default=10, help="max new items printed per run")
    p.add_argument("--with-summary", action="store_true")
    p.add_argument("--timeout", type=float, default=20.0)
    a = p.parse_args()
    try:
        entries = parse_feed(fetch(a.url, timeout=a.timeout))
    except FetchError as e:
        print(f"watch_rss: {e}", file=sys.stderr)
        return 2
    except ET.ParseError as e:
        print(f"watch_rss: invalid XML: {e}", file=sys.stderr)
        return 2
    try:
        wm = Watermark.load(a.name)
    except ValueError as e:
        print(f"watch_rss: {e}", file=sys.stderr)
        return 2
    new_items = wm.filter_new(entries, id_key="id")
    wm.save()  # watermark records ALL seen ids even when --max truncates the output
    if a.max > 0:
        new_items = new_items[: a.max]
    out = format_items_as_markdown(new_items, body_key="summary" if a.with_summary else None)
    if out:
        sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
