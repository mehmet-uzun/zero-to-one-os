#!/usr/bin/env python3
"""
AI bot traffic from an access log: who fetched what, and what they were told.

Reads a web server or CDN access log (combined/common format, or JSON lines
with ip, ua, path, status keys) and reports, per AI bot and per purpose class
(training, search, user-triggered): hits, distinct pages, status codes, top
pages, and which listed pages were never fetched.

The user-agent string is self-declared and trivially spoofed. Every count here
is "claimed bot" traffic until the source IP is verified. Pass --verify-ranges
with the vendor's published IP range JSON (CIDR prefixes) to split verified
from unverified hits; without it, treat counts as an upper bound.

--engines search reports Googlebot, bingbot and YandexBot instead, for crawl
diagnosis: status by first directory, requests per day, unique URLs and the
share of parameter URLs, redirects and server errors. Requests for /.env and
/.git are counted apart, because they are probes that borrow a crawler's name.

Usage:
    python3 ai_bot_logs.py access.log
    python3 ai_bot_logs.py access.log --pages sitemap-paths.txt --verify-ranges ranges.json --json
    python3 ai_bot_logs.py access.log --engines search --json
    cat access.log | python3 ai_bot_logs.py - --since 2026-09-01

No network access. Reads local files only.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from typing import Iterable, Optional

# token substring (case-insensitive) -> (display name, class). Order matters: first match wins.
# class: training | search | user | other-ai. Search engine crawlers are kept apart in ENGINES.
BOTS = [
    ("oai-searchbot", "OAI-SearchBot", "search"),
    ("chatgpt-user", "ChatGPT-User", "user"),
    ("gptbot", "GPTBot", "training"),
    ("claude-searchbot", "Claude-SearchBot", "search"),
    ("claude-user", "Claude-User", "user"),
    ("claude-agent", "Claude-Agent", "user"),
    ("claudebot", "ClaudeBot", "training"),
    ("perplexity-user", "Perplexity-User", "user"),
    ("perplexitybot", "PerplexityBot", "search"),
    ("google-agent", "Google-Agent", "user"),
    ("google-cloudvertexbot", "Google-CloudVertexBot", "other-ai"),
    ("bytespider", "Bytespider", "training"),
    ("ccbot", "CCBot", "training"),
    ("meta-externalagent", "meta-externalagent", "training"),
    ("meta-webindexer", "meta-webindexer", "search"),
    ("amazonbot", "Amazonbot", "other-ai"),
    ("cohere-ai", "cohere-ai", "training"),
    ("applebot", "Applebot", "search"),
    ("duckassistbot", "DuckAssistBot", "search"),
    ("mistralai-user", "MistralAI-User", "user"),
    ("mistralai-index", "MistralAI-Index", "search"),
]
ENGINES = [("googlebot", "Googlebot"), ("bingbot", "bingbot"), ("yandexbot", "YandexBot")]
PROBE = re.compile(r"^/\.(?:env|git)", re.I)
COMBINED = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] "(?P<method>[A-Z]+) (?P<path>\S+)[^"]*" (?P<status>\d{3}) \S+'
    r'(?: "[^"]*" "(?P<ua>[^"]*)")?'
)


def classify(ua: str):
    low = (ua or "").lower()
    for token, name, cls in BOTS:
        if token in low:
            return name, cls
    return None, None


def load_ranges(path: Optional[str]) -> list:
    if not path:
        return []
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    nets = []
    for item in data.get("prefixes", data if isinstance(data, list) else []):
        cidr = item.get("ipv4Prefix") or item.get("ipv6Prefix") or item.get("cidr") if isinstance(item, dict) else item
        try:
            nets.append(ipaddress.ip_network(cidr, strict=False))
        except (ValueError, TypeError):
            continue
    return nets


def in_ranges(ip: str, nets: list) -> bool:
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return any(addr in n for n in nets)


def _path(raw: str, keep_query: bool) -> str:
    return raw if keep_query else raw.split("?")[0]


def parse_line(line: str, keep_query: bool = False) -> Optional[dict]:
    line = line.strip()
    if not line:
        return None
    if line.startswith("{"):
        try:
            d = json.loads(line)
        except ValueError:
            return None
        return {"ip": d.get("ip") or d.get("client_ip") or "", "ua": d.get("ua") or d.get("user_agent") or "",
                "path": _path(d.get("path") or d.get("uri") or "", keep_query),
                "status": int(d.get("status") or 0), "time": d.get("time")}
    m = COMBINED.match(line)
    if not m:
        return None
    return {"ip": m.group("ip"), "ua": m.group("ua") or "", "path": _path(m.group("path"), keep_query),
            "status": int(m.group("status")), "time": m.group("time")}


def parse_time(raw: Optional[str]) -> Optional[datetime]:
    if not raw:
        return None
    for fmt in ("%d/%b/%Y:%H:%M:%S %z", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    return None


def analyse(lines: Iterable[str], nets: list, since: Optional[datetime], pages: Optional[set]) -> dict:
    per_bot = defaultdict(lambda: {"class": None, "hits": 0, "verified_hits": 0, "status": Counter(),
                                   "paths": Counter()})
    total = parsed = 0
    fetched_paths = set()
    robots_hits = Counter()
    for line in lines:
        total += 1
        rec = parse_line(line)
        if not rec:
            continue
        parsed += 1
        if since:
            t = parse_time(rec["time"])
            if t and t.replace(tzinfo=None) < since.replace(tzinfo=None):
                continue
        name, cls = classify(rec["ua"])
        if not name:
            continue
        b = per_bot[name]
        b["class"] = cls
        b["hits"] += 1
        b["status"][str(rec["status"])] += 1
        b["paths"][rec["path"]] += 1
        if nets and in_ranges(rec["ip"], nets):
            b["verified_hits"] += 1
        if rec["path"] == "/robots.txt":
            robots_hits[name] += 1
        if cls in ("search", "user", "training"):
            fetched_paths.add(rec["path"])
    out = {"lines_read": total, "lines_parsed": parsed, "ip_verification": bool(nets), "bots": {}, "by_class": Counter(),
           "warnings": []}
    for name, b in sorted(per_bot.items(), key=lambda kv: -kv[1]["hits"]):
        blocked = sum(v for k, v in b["status"].items() if k in ("401", "403", "429"))
        out["bots"][name] = {
            "class": b["class"], "hits": b["hits"], "verified_hits": b["verified_hits"] if nets else None,
            "distinct_pages": len(b["paths"]), "status": dict(b["status"]), "top_pages": b["paths"].most_common(5),
            "robots_txt_fetches": robots_hits.get(name, 0),
        }
        out["by_class"][b["class"]] += b["hits"]
        if blocked and blocked / b["hits"] > 0.3:
            out["warnings"].append(f"{name}: {blocked} of {b['hits']} responses were 401/403/429; check WAF treatment "
                                   "(an unverified request carrying a bot token may be challenged correctly)")
        if b["class"] in ("search", "training") and not robots_hits.get(name) and b["hits"] > 20:
            out["warnings"].append(f"{name}: {b['hits']} hits but robots.txt never fetched in this window "
                                   "(the window may be short, or the token is spoofed)")
    out["by_class"] = dict(out["by_class"])
    if pages is not None:
        out["listed_pages_never_fetched"] = sorted(p for p in pages if p not in fetched_paths)[:200]
        out["listed_pages"] = len(pages)
    if not nets:
        out["warnings"].append("source IPs were not verified: counts are claimed-bot traffic and an upper bound")
    return out


def _directory(path: str) -> str:
    parts = path.split("?")[0].split("/")
    return f"/{parts[1]}/" if len(parts) > 2 else "/"


def analyse_engines(lines: Iterable[str], nets: list, since: Optional[datetime], pages: Optional[set]) -> dict:
    """Crawl profile of the search engine crawlers; AI bots are not part of this report."""
    seen: dict = {}
    total = parsed = 0
    fetched_paths = set()
    for line in lines:
        total += 1
        rec = parse_line(line, keep_query=True)
        if not rec:
            continue
        parsed += 1
        when = parse_time(rec["time"])
        if since and when and when.replace(tzinfo=None) < since.replace(tzinfo=None):
            continue
        ua = rec["ua"].lower()
        name = next((label for token, label in ENGINES if token in ua), None)
        if not name:
            continue
        e = seen.setdefault(name, {"hits": 0, "verified": 0, "probes": 0, "params": 0, "urls": set(),
                                   "status": Counter(), "days": Counter(), "dirs": defaultdict(Counter)})
        if PROBE.match(rec["path"]):
            e["probes"] += 1
            continue
        status = str(rec["status"])
        e["hits"] += 1
        e["verified"] += in_ranges(rec["ip"], nets)
        e["params"] += "?" in rec["path"]
        e["urls"].add(rec["path"])
        e["status"][status] += 1
        e["dirs"][_directory(rec["path"])][status] += 1
        if when:
            e["days"][when.date().isoformat()] += 1
        fetched_paths.add(rec["path"].split("?")[0])
    out = {"lines_read": total, "lines_parsed": parsed, "ip_verification": bool(nets), "engines": {}, "warnings": []}
    for name, e in sorted(seen.items(), key=lambda kv: -kv[1]["hits"]):
        hits = e["hits"] or 1
        redirects = sum(v for k, v in e["status"].items() if k.startswith("3") and k != "304")
        errors = sum(v for k, v in e["status"].items() if k.startswith("5"))
        dirs = sorted(e["dirs"].items(), key=lambda kv: -sum(kv[1].values()))
        out["engines"][name] = {
            "hits": e["hits"], "verified_hits": e["verified"] if nets else None, "probe_hits": e["probes"],
            "unique_urls": len(e["urls"]), "parameter_url_share": round(e["params"] / hits, 4),
            "redirect_share": round(redirects / hits, 4), "server_error_share": round(errors / hits, 4),
            "status": dict(e["status"]), "requests_per_day": dict(sorted(e["days"].items())),
            "directories": {d: dict(c) for d, c in dirs[:30]},
        }
    if pages is not None:
        out["listed_pages_never_fetched"] = sorted(p for p in pages if p not in fetched_paths)[:200]
        out["listed_pages"] = len(pages)
    if not nets:
        out["warnings"].append("source IPs were not verified: counts are claimed-crawler traffic and an upper bound")
    return out


def _print_ai(res: dict) -> None:
    print(f"lines read {res['lines_read']}, parsed {res['lines_parsed']}; by class: {res['by_class'] or 'no AI bot hits'}")
    for name, b in res["bots"].items():
        v = f", verified {b['verified_hits']}" if b["verified_hits"] is not None else ""
        print(f"  {name:22} {b['class']:9} hits {b['hits']}{v}, pages {b['distinct_pages']}, status {b['status']}")
        for path, n in b["top_pages"][:3]:
            print(f"      {n:5}  {path}")


def _print_engines(res: dict) -> None:
    print(f"lines read {res['lines_read']}, parsed {res['lines_parsed']}")
    for name, e in res["engines"].items():
        v = f", verified {e['verified_hits']}" if e["verified_hits"] is not None else ""
        print(f"  {name}: hits {e['hits']}{v}, unique URLs {e['unique_urls']}, parameter URLs "
              f"{e['parameter_url_share']:.1%}, 3xx {e['redirect_share']:.1%}, 5xx {e['server_error_share']:.1%}, "
              f"probes {e['probe_hits']}")
        for directory, statuses in list(e["directories"].items())[:10]:
            print(f"      {sum(statuses.values()):6}  {directory}  {statuses}")


def main() -> int:
    ap = argparse.ArgumentParser(description="AI bot traffic from an access log")
    ap.add_argument("log", help="log file, or - for stdin")
    ap.add_argument("--pages", help="file with one URL path per line (for example from the sitemap) to compare against")
    ap.add_argument("--verify-ranges", help="JSON file of published vendor IP prefixes")
    ap.add_argument("--since", help="YYYY-MM-DD: ignore older lines")
    ap.add_argument("--engines", choices=("ai", "search"), default="ai",
                    help="ai (default): AI bots; search: Googlebot, bingbot and YandexBot")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    since = datetime.strptime(a.since, "%Y-%m-%d") if a.since else None
    pages = None
    if a.pages:
        with open(a.pages, encoding="utf-8") as fh:
            pages = {ln.strip() for ln in fh if ln.strip()}
    fh = sys.stdin if a.log == "-" else open(a.log, encoding="utf-8", errors="replace")
    try:
        res = (analyse_engines if a.engines == "search" else analyse)(fh, load_ranges(a.verify_ranges), since, pages)
    finally:
        if fh is not sys.stdin:
            fh.close()
    if a.json:
        print(json.dumps(res, indent=2))
        return 0
    (_print_engines if a.engines == "search" else _print_ai)(res)
    if "listed_pages_never_fetched" in res:
        miss = res["listed_pages_never_fetched"]
        print(f"listed pages never fetched by these bots: {len(miss)} of {res['listed_pages']}")
    for w in res["warnings"]:
        print("warning:", w)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
