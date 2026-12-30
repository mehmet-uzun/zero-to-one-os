#!/usr/bin/env python3
"""icon_fetch.py - search and download open-source icons from the keyless public icon API.

Subcommands:
  search QUERY [--prefix P] [--limit N]     list matching icon ids (<collection>:<name>)
  collections [--prefix p1,p2]              collection name, size and license
  fetch ICON_ID --out FILE.svg [--color HEX] [--height PX]
                                            download one SVG and write FILE.svg.license.json

Standard library only. Network: only the icon API host (default https://api.iconify.design,
override with the ICONIFY_API environment variable for a self-hosted instance).
No API key is needed or read.

Exit codes: 0 = ok, 1 = request or validation failure, 2 = usage error.

Examples:
  python3 icon_fetch.py search "upload" --prefix lucide --limit 10
  python3 icon_fetch.py collections --prefix lucide,tabler,ph
  python3 icon_fetch.py fetch lucide:upload --out icons/upload.svg
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional

DEFAULT_API = "https://api.iconify.design"
TIMEOUT = 20
USER_AGENT = "logo-icon-identity-icon-fetch/1.0"
ICON_ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*:[a-z0-9]+(?:[-_][a-z0-9]+)*$")
HEX = re.compile(r"^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


class Fail(Exception):
    pass


def api_base() -> str:
    base = os.environ.get("ICONIFY_API", DEFAULT_API).rstrip("/")
    if not base.startswith("https://") and not base.startswith("http://localhost"):
        raise Fail("ICONIFY_API must be an https URL (or http://localhost for a local instance)")
    return base


def split_id(icon_id: str):
    if not ICON_ID.match(icon_id):
        raise Fail(f"invalid icon id '{icon_id}'; expected <collection>:<icon-name>")
    return icon_id.split(":", 1)


def search_url(base: str, query: str, prefix: Optional[str], limit: int) -> str:
    params = {"query": query, "limit": str(limit)}
    if prefix:
        params["prefix"] = prefix
    return f"{base}/search?{urllib.parse.urlencode(params)}"


def collections_url(base: str, prefixes: Optional[str]) -> str:
    if prefixes:
        return f"{base}/collections?{urllib.parse.urlencode({'prefixes': prefixes})}"
    return f"{base}/collections"


def svg_url(base: str, icon_id: str, color: Optional[str], height: Optional[int]) -> str:
    collection, name = split_id(icon_id)
    params = {}
    if color:
        m = HEX.match(color)
        if not m:
            raise Fail(f"invalid color '{color}'; use a hex value like 0F766E")
        params["color"] = "#" + m.group(1)
    if height:
        params["height"] = str(height)
    query = f"?{urllib.parse.urlencode(params)}" if params else ""
    return f"{base}/{urllib.parse.quote(collection)}/{urllib.parse.quote(name)}.svg{query}"


def http_get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.read()
    except urllib.error.HTTPError as exc:
        raise Fail(f"HTTP {exc.code} for {url}")
    except urllib.error.URLError as exc:
        raise Fail(f"request failed for {url}: {exc.reason}")


def parse_search(payload: Dict) -> List[str]:
    icons = payload.get("icons") or []
    return [i for i in icons if isinstance(i, str)]


def license_info(collections: Dict, prefix: str) -> Dict:
    info = collections.get(prefix) or {}
    lic = info.get("license") or {}
    return {
        "collection": info.get("name"),
        "license": lic.get("title"),
        "spdx": lic.get("spdx"),
        "license_url": lic.get("url"),
        "total": info.get("total"),
    }


def validate_svg(data: bytes) -> str:
    text = data.decode("utf-8", errors="replace").strip()
    if not text.startswith("<svg") or "</svg>" not in text:
        raise Fail("response is not an SVG document")
    if re.search(r"<script|<foreignObject|\son\w+\s*=", text, re.I):
        raise Fail("SVG contains script or event attributes; refusing to save")
    return text


def cmd_search(args) -> int:
    base = api_base()
    payload = json.loads(http_get(search_url(base, args.query, args.prefix, args.limit)))
    icons = parse_search(payload)
    print(f"{len(icons)} of {payload.get('total', len(icons))} result(s) for '{args.query}'")
    for icon in icons:
        print(f"  {icon}")
    return 0


def cmd_collections(args) -> int:
    base = api_base()
    data = json.loads(http_get(collections_url(base, args.prefix)))
    for prefix in sorted(data):
        info = license_info(data, prefix)
        print(f"  {prefix:14s} {info['collection'] or '?'} ({info['total'] or '?'} icons) "
              f"license: {info['license'] or 'unknown'} [{info['spdx'] or '-'}]")
    return 0


def cmd_fetch(args) -> int:
    base = api_base()
    prefix, _ = split_id(args.icon_id)
    svg = validate_svg(http_get(svg_url(base, args.icon_id, args.color, args.height)))
    out = Path(args.out)
    if out.exists() and not args.force:
        raise Fail(f"{out} exists; pass --force or choose a new file name")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(svg + "\n", encoding="utf-8")
    try:
        meta = license_info(json.loads(http_get(collections_url(base, prefix))), prefix)
    except Fail as exc:
        meta = {"collection": None, "license": None, "spdx": None, "license_url": None,
                "error": str(exc)}
    meta = {"icon": args.icon_id, "source": base, **{k: v for k, v in meta.items() if k != "total"}}
    sidecar = out.with_name(out.name + ".license.json")
    sidecar.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"OK {out} ({len(svg)} bytes)")
    print(f"OK {sidecar}: license {meta.get('license') or 'UNKNOWN - check before shipping'}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("--prefix", help="limit to one collection, e.g. lucide")
    s.add_argument("--limit", type=int, default=20)
    s.set_defaults(func=cmd_search)
    s = sub.add_parser("collections")
    s.add_argument("--prefix", help="comma-separated collection prefixes")
    s.set_defaults(func=cmd_collections)
    s = sub.add_parser("fetch")
    s.add_argument("icon_id")
    s.add_argument("--out", required=True)
    s.add_argument("--color", help="hex color without or with #; default keeps currentColor")
    s.add_argument("--height", type=int)
    s.add_argument("--force", action="store_true")
    s.set_defaults(func=cmd_fetch)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except Fail as exc:
        print(f"FAIL {exc}")
        return 1
    except json.JSONDecodeError as exc:
        print(f"FAIL invalid JSON from API: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
