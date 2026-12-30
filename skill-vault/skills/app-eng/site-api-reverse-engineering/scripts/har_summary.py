#!/usr/bin/env python3
"""Summarise a HAR capture: endpoints, methods, status codes and auth presence (redacted).

A lighter, read-only triage pass than har_to_client.py: it does not emit body or
header samples, only one grouped line per endpoint so you can see the API surface
at a glance before deriving a client. Request paths are templated with explicit
rules (numeric, uuid, hex, iso-date) so repeated calls collapse. Authorization and
Cookie headers are reported only as present/absent, never by value.

Usage:
  python3 har_summary.py <capture.har> [--json] [--host SUBSTRING] [--max-file BYTES]

Exit 0 on success, 2 on bad input (missing file, file over the size cap, bad JSON).
"""
import argparse
import json
import os
import re
import sys
from collections import OrderedDict
from urllib.parse import urlsplit

DEFAULT_MAX_FILE = 256 * 1024 * 1024   # refuse a HAR larger than this to bound memory

NUMERIC = re.compile(r"^\d+$")
UUID = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
HEX = re.compile(r"^[0-9a-fA-F]{32,}$")
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
STATIC_EXT = re.compile(r"\.(js|css|png|jpe?g|gif|svg|webp|ico|woff2?|ttf|mp4|map)$", re.I)
AUTH_HEADERS = {"authorization", "x-api-key", "x-auth-token", "x-access-token", "cookie"}


def template_segment(seg):
    if NUMERIC.match(seg):
        return "{numeric}"
    if UUID.match(seg):
        return "{uuid}"
    if HEX.match(seg):
        return "{hex}"
    if ISO_DATE.match(seg):
        return "{iso-date}"
    return seg


def path_template(path):
    return "/".join(template_segment(s) for s in path.split("/"))


def is_api(entry):
    rtype = (entry.get("_resourceType") or "").lower()
    mime = (entry.get("response", {}).get("content", {}).get("mimeType") or "").lower()
    method = entry.get("request", {}).get("method", "")
    url = urlsplit(entry.get("request", {}).get("url", ""))
    if rtype in ("xhr", "fetch"):
        return True
    if "json" in mime:
        return True
    if method not in ("GET", "HEAD") and not STATIC_EXT.search(url.path):
        return True
    return False


def summarize(har, host=None):
    groups = OrderedDict()
    examined = 0
    excluded = 0
    for entry in har.get("log", {}).get("entries", []):
        req = entry.get("request", {})
        url = urlsplit(req.get("url", ""))
        if url.scheme not in ("http", "https"):
            excluded += 1
            continue
        if host and host not in url.netloc:
            continue
        if STATIC_EXT.search(url.path) or not is_api(entry):
            excluded += 1
            continue
        examined += 1
        key = (req.get("method", "?"), url.netloc, path_template(url.path))
        g = groups.setdefault(key, {"count": 0, "statuses": set(),
                                    "auth_headers": set(), "query_params": set()})
        g["count"] += 1
        status = entry.get("response", {}).get("status")
        if status is not None:
            g["statuses"].add(status)
        for h in req.get("headers", []):
            name = h.get("name", "").lower().lstrip(":")
            if name in AUTH_HEADERS:
                g["auth_headers"].add(name)
        for q in req.get("queryString", []):
            g["query_params"].add(q.get("name", ""))

    endpoints = []
    for (method, netloc, path), g in groups.items():
        endpoints.append({
            "method": method, "host": netloc, "path_template": path,
            "count": g["count"], "statuses": sorted(g["statuses"]),
            "auth_present": sorted(g["auth_headers"]),
            "query_params": sorted(p for p in g["query_params"] if p),
        })
    return {"endpoints": endpoints, "endpoint_count": len(endpoints),
            "examined_records": examined, "excluded_records": excluded}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Summarise HAR endpoints, methods, statuses and auth presence.")
    ap.add_argument("har")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--host", default=None, help="only endpoints whose host contains this")
    ap.add_argument("--max-file", type=int, default=DEFAULT_MAX_FILE,
                    help=f"refuse a HAR larger than this many bytes (default {DEFAULT_MAX_FILE})")
    args = ap.parse_args(argv)

    if not os.path.isfile(args.har):
        print(f"error: not a regular file: {args.har}", file=sys.stderr)
        return 2
    if os.path.getsize(args.har) > args.max_file:
        print(f"error: {args.har} exceeds --max-file ({args.max_file} bytes); raise it only if you need to",
              file=sys.stderr)
        return 2
    try:
        with open(args.har, encoding="utf-8") as f:
            har = json.load(f)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(f"error: {args.har} is not valid JSON: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"error: cannot read {args.har}: {exc}", file=sys.stderr)
        return 2
    if not isinstance(har, dict) or "log" not in har:
        print("error: not a HAR file (no top-level log object)", file=sys.stderr)
        return 2

    report = summarize(har, args.host)
    if args.json:
        json.dump(report, sys.stdout, indent=2)
        print()
    else:
        if not report["endpoints"]:
            print("No API-looking endpoints found. The data may be server-rendered in the HTML.")
            return 0
        for e in report["endpoints"]:
            auth = ("auth:" + ",".join(e["auth_present"])) if e["auth_present"] else "no-auth-header"
            statuses = ",".join(str(s) for s in e["statuses"]) or "?"
            print(f"{e['method']:6} https://{e['host']}{e['path_template']}  "
                  f"x{e['count']}  [{statuses}]  {auth}")
            if e["query_params"]:
                print(f"       query: {', '.join(e['query_params'])}")
        print(f"\n{report['endpoint_count']} endpoints, "
              f"{report['examined_records']} API records examined.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
