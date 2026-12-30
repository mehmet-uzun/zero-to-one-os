#!/usr/bin/env python3
"""Group outdated dependencies by semver gap.

Reads JSON on stdin from one of:
  npm outdated --json
  pip list --outdated --format=json
and prints a table sorted patch, minor, major, unknown.

Usage:
  npm outdated --json | python3 classify-outdated.py
  pip list --outdated --format=json | python3 classify-outdated.py
"""
import json
import re
import sys


def parse(v):
    m = re.match(r"^v?(\d+)(?:\.(\d+))?(?:\.(\d+))?", str(v or ""))
    if not m:
        return None
    return tuple(int(x) if x else 0 for x in m.groups())


def gap(cur, lat):
    a, b = parse(cur), parse(lat)
    if a is None or b is None:
        return "unknown"
    if b[0] > a[0]:
        return "major"
    if b[0] == a[0] and b[1] > a[1]:
        return "minor"
    if b[:2] == a[:2] and b[2] > a[2]:
        return "patch"
    return "none"


def rows(data):
    if isinstance(data, dict):  # npm
        for name, info in data.items():
            info = info if isinstance(info, dict) else {}
            yield name, info.get("current"), info.get("latest"), info.get("type", "")
    elif isinstance(data, list):  # pip
        for info in data:
            yield info.get("name"), info.get("version"), info.get("latest_version"), info.get("latest_filetype", "")


def main():
    try:
        data = json.load(sys.stdin)
    except Exception as e:
        print(f"error: expected JSON on stdin ({e})", file=sys.stderr)
        return 1
    order = {"patch": 0, "minor": 1, "major": 2, "unknown": 3, "none": 4}
    out = sorted(
        ((gap(c, l), n, c, l, t) for n, c, l, t in rows(data)),
        key=lambda r: (order[r[0]], r[1] or ""),
    )
    print(f"{'gap':8} {'package':32} {'current':14} {'latest':14} type")
    for g, n, c, l, t in out:
        if g != "none":
            print(f"{g:8} {str(n):32} {str(c):14} {str(l):14} {t}")
    counts = {}
    for g, *_ in out:
        counts[g] = counts.get(g, 0) + 1
    print("summary:", ", ".join(f"{k}={v}" for k, v in sorted(counts.items(), key=lambda kv: order[kv[0]])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
