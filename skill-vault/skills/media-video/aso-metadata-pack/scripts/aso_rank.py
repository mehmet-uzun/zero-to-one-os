#!/usr/bin/env python3
"""aso_rank: keyword rank tracking on Apple's public search API. Python 3.8+, stdlib only.

Companion of aso_tool.py (same folder): it reuses that tool's fetch, TTL disk cache and stale-cache fallback,
so a rerun inside the cache window sends no request.

Subcommands
  store-rank  Rank of one app per search term in the first N results (1-based; 0 = not there), the top 3
              names and the request URL. Identify the app by --track-id, or by exact --name (and --developer).
              --delay waits before each live request and before the single retry of a failed one.
  rank-diff   Compare two snapshots {captured, results: [{lang, country, term, rank, top3}]}: rising,
              falling, entered (from 0), left (to 0), unchanged, new and dropped terms. Local files only.

The public search API approximates App Store search; personalised in-app rank can differ.
Exit codes: 0 ok; 1 every term failed to fetch with no cache; 2 usage error.
Only store-rank touches the network, and only itunes.apple.com over HTTPS (through aso_tool).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.parse
from typing import Any, Dict, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aso_tool  # noqa: E402

_sleep = time.sleep  # patched in tests


def _match(app: Dict[str, Any], track_id: Optional[str], name: Optional[str], developer: Optional[str]) -> bool:
    if track_id:
        return str(app.get("trackId") or "") == str(track_id)
    if not name:
        return False
    same = str(app.get("trackName") or "").strip().casefold() == name.strip().casefold()
    if same and developer:
        same = str(app.get("artistName") or "").strip().casefold() == developer.strip().casefold()
    return same


def store_rank(term: str, country: str, track_id: Optional[str] = None, name: Optional[str] = None,
               developer: Optional[str] = None, limit: int = 200, delay: float = 0.0) -> Dict[str, Any]:
    if not 1 <= limit <= 200:
        raise ValueError("--limit must be 1-200")
    if not track_id and not name:
        raise ValueError("give --track-id or --name")
    params = {"term": term, "country": country, "entity": "software", "limit": limit}
    url = f"{aso_tool.SEARCH_URL}?{urllib.parse.urlencode(params)}"
    cached = None if aso_tool.cache_bypassed() else aso_tool.cache_get(url)
    if cached is None and delay > 0:
        _sleep(delay)
    data = aso_tool.fetch_json(url)
    if "error" in data and not data.get("results"):
        if delay > 0:
            _sleep(delay)
        data = aso_tool.fetch_json(url)
    results = [a for a in data.get("results", []) if isinstance(a, dict)]
    rank, matched = 0, None
    for i, app in enumerate(results, 1):
        if _match(app, track_id, name, developer):
            rank, matched = i, app
            break
    out: Dict[str, Any] = {
        "term": term,
        "country": country,
        "track_id": str(track_id or (matched or {}).get("trackId") or "") or None,
        "rank": rank,
        "in_top": limit,
        "top3": [str(a.get("trackName") or "") for a in results[:3]],
        "result_count": len(results),
        "source": url,
        "fetched_via": data.get("_source", "live"),
    }
    if "_warning" in data:
        out["warning"] = data["_warning"]
    if "error" in data and not results:
        out["error"] = data["error"]
    return out


def rank_diff(old: Dict[str, Any], new: Dict[str, Any]) -> Dict[str, Any]:
    def key(r: Dict[str, Any]) -> Tuple[str, str]:
        return (str(r.get("country") or "").lower(), str(r.get("term") or "").strip().casefold())

    def rows(s: Dict[str, Any]) -> Dict[Tuple[str, str], Dict[str, Any]]:
        out: Dict[Tuple[str, str], Dict[str, Any]] = {}
        for r in s.get("results") or []:
            if isinstance(r, dict) and r.get("term"):
                out[key(r)] = r
        return out

    a, b = rows(old), rows(new)
    rising, falling, entered, left, unchanged = [], [], [], [], 0
    for k, r in b.items():
        if k not in a:
            continue
        prev, cur = int(a[k].get("rank") or 0), int(r.get("rank") or 0)
        row = {"country": r.get("country"), "lang": r.get("lang"), "term": r.get("term"), "previous": prev, "current": cur}
        if prev == cur:
            unchanged += 1
        elif prev == 0:
            entered.append(row)
        elif cur == 0:
            left.append(row)
        elif cur < prev:
            rising.append(dict(row, change=prev - cur))
        else:
            falling.append(dict(row, change=prev - cur))
    rising.sort(key=lambda x: (-x["change"], x["term"]))
    falling.sort(key=lambda x: (x["change"], x["term"]))
    entered.sort(key=lambda x: (x["current"], x["term"]))
    left.sort(key=lambda x: (x["previous"], x["term"]))
    return {
        "previous_captured": old.get("captured"),
        "current_captured": new.get("captured"),
        "rising": rising, "falling": falling, "entered": entered, "left": left, "unchanged": unchanged,
        "new_terms": sorted(str(b[k].get("term")) for k in b if k not in a),
        "dropped_terms": sorted(str(a[k].get("term")) for k in a if k not in b),
        "not_ranked_now": sum(1 for r in b.values() if not int(r.get("rank") or 0)),
    }


def cmd_store_rank(args: argparse.Namespace) -> int:
    terms = [t.strip() for t in (args.term or []) if t and t.strip()]
    if not terms:
        raise ValueError("give at least one --term")
    rows = [store_rank(t, args.country, args.track_id, args.name, args.developer, args.limit, args.delay) for t in terms]
    errors = [r["term"] + ": " + r["error"] for r in rows if "error" in r]
    out = {"country": args.country, "track_id": args.track_id, "name": args.name, "results": rows, "errors": errors,
           "note": "Apple public search API approximates App Store search; personalised in-app rank can differ."}
    aso_tool.emit(out, args.output)
    return 1 if errors and len(errors) == len(rows) else 0


def cmd_rank_diff(args: argparse.Namespace) -> int:
    aso_tool.emit(rank_diff(aso_tool.read_json(args.old), aso_tool.read_json(args.new)), args.output)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="aso_rank", description="Keyword rank tracking on Apple's public search (stdlib only).")
    sub = p.add_subparsers(dest="command", required=True)
    sr = sub.add_parser("store-rank", help="rank of one app per term (cached, network)")
    sr.add_argument("--term", action="append", help="search term; repeat for several")
    sr.add_argument("--country", default="us", help="two-letter storefront code")
    sr.add_argument("--track-id", help="the app's track id (preferred)")
    sr.add_argument("--name", help="exact app name, when the track id is unknown")
    sr.add_argument("--developer", help="exact developer name, narrows --name")
    sr.add_argument("--limit", type=int, default=200, help="results to search, 1-200 (default 200)")
    sr.add_argument("--delay", type=float, default=0.0, help="seconds before each live request and before the one retry")
    sr.add_argument("--output", "-o")
    sr.set_defaults(func=cmd_store_rank)
    rd = sub.add_parser("rank-diff", help="compare two rank snapshots (local files)")
    rd.add_argument("old")
    rd.add_argument("new")
    rd.add_argument("--output", "-o")
    rd.set_defaults(func=cmd_rank_diff)
    return p


def main(argv: Optional[list] = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code or 0) if exc.code in (0, None) else 2
    try:
        return args.func(args)
    except (ValueError, TypeError, KeyError, json.JSONDecodeError, FileNotFoundError) as exc:
        sys.stderr.write(f"usage error: {exc}\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())
