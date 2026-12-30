#!/usr/bin/env python3
"""Tech debt trend dashboard (stdlib only).

Reads dated scanner snapshots (debt_YYYY-MM-DD.json or any inventory with
scan_metadata.scan_date), compares them in date order and reports: totals,
points per kloc, health index, counts per class and type, new and resolved
items between consecutive snapshots (matched by a fingerprint of type, file
and function), and a trend direction.

Verification of a cleanup:
  python3 debt_dashboard.py snapshots/*.json --expect-drop high_complexity,duplicate_code
exits 1 unless every named type has a lower count in the newest snapshot than
in the one before it.

Usage:
  python3 debt_dashboard.py snapshots/*.json --format text
  python3 debt_dashboard.py --input-dir snapshots/ --output dashboard.json
"""
import argparse
import glob
import json
import os
import re
import sys
from collections import Counter


def load(paths):
    snaps = []
    for p in paths:
        try:
            with open(p, "r", encoding="utf-8") as fh:
                d = json.load(fh)
        except (OSError, ValueError) as exc:
            print("warning: skipped %s (%s)" % (p, exc), file=sys.stderr)
            continue
        if not isinstance(d, dict) or "debt_items" not in d:
            print("warning: skipped %s (no debt_items)" % p, file=sys.stderr)
            continue
        date = (d.get("scan_metadata") or {}).get("scan_date")
        if not date:
            m = re.search(r"(\d{4}-\d{2}-\d{2})", os.path.basename(p))
            date = m.group(1) if m else ""
        snaps.append({"path": p, "date": date[:19], "data": d})
    snaps.sort(key=lambda s: s["date"] or s["path"])
    return snaps


def fp(item):
    meta = item.get("metadata") or {}
    return "|".join([item.get("type", ""), item.get("file_path", ""),
                     str(meta.get("function_name") or meta.get("class_name") or item.get("description", ""))[:60]])


def summarize(snap):
    d = snap["data"]
    items = d["debt_items"]
    s = d.get("summary", {})
    return {
        "date": snap["date"], "file": os.path.basename(snap["path"]), "git_sha": (d.get("scan_metadata") or {}).get("git_sha"),
        "total": len(items), "points_per_kloc": s.get("points_per_kloc"), "health_index": s.get("health_index"),
        "high_priority": sum(1 for i in items if i.get("priority") in ("critical", "high")),
        "by_class": dict(Counter(i.get("class", "code") for i in items)),
        "by_type": dict(Counter(i.get("type", "") for i in items)),
        "markers_without_trigger": s.get("markers_without_trigger"),
    }


def direction(vals, lower_is_better=True):
    vals = [v for v in vals if v is not None]
    if len(vals) < 2:
        return "insufficient data"
    delta = vals[-1] - vals[0]
    if abs(delta) <= max(1, 0.03 * abs(vals[0])):
        return "stable"
    return "improving" if (delta < 0) == lower_is_better else "worsening"


def velocity(snaps):
    out = []
    for a, b in zip(snaps, snaps[1:]):
        fa = {fp(i) for i in a["data"]["debt_items"]}
        fb = {fp(i) for i in b["data"]["debt_items"]}
        new, res = len(fb - fa), len(fa - fb)
        out.append({"from": a["date"], "to": b["date"], "new": new, "resolved": res, "net": new - res,
                    "resolved_to_new": round(res / new, 2) if new else None})
    return out


def render_text(rep):
    out = ["TECH DEBT DASHBOARD", ""]
    out.append("%-20s %-7s %-6s %-9s %-7s" % ("date", "items", "high", "pts/kloc", "health"))
    for s in rep["snapshots"]:
        out.append("%-20s %-7d %-6d %-9s %-7s" % (s["date"], s["total"], s["high_priority"], s["points_per_kloc"], s["health_index"]))
    t = rep["trend"]
    out += ["", "trend: items %s, points/kloc %s" % (t["items"], t["points_per_kloc"]), "", "VELOCITY (new vs resolved)"]
    for v in rep["velocity"]:
        out.append("%s -> %s: +%d new, -%d resolved (net %+d)" % (v["from"], v["to"], v["new"], v["resolved"], v["net"]))
    if rep.get("expectations"):
        out += ["", "EXPECTED DROPS"]
        for e in rep["expectations"]:
            out.append("%s: %d -> %d %s" % (e["type"], e["before"], e["after"], "OK" if e["dropped"] else "NOT DROPPED"))
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("files", nargs="*")
    ap.add_argument("--input-dir")
    ap.add_argument("--expect-drop", help="comma separated debt types that must have dropped since the previous snapshot")
    ap.add_argument("--format", choices=["json", "text"], default="text")
    ap.add_argument("--output")
    a = ap.parse_args()
    paths = list(a.files)
    if a.input_dir:
        paths += sorted(glob.glob(os.path.join(a.input_dir, "*.json")))
    snaps = load(paths)
    if not snaps:
        print("error: no usable snapshots", file=sys.stderr)
        return 2
    sums = [summarize(s) for s in snaps]
    rep = {"snapshots": sums, "velocity": velocity(snaps),
           "trend": {"items": direction([s["total"] for s in sums]),
                     "points_per_kloc": direction([s["points_per_kloc"] for s in sums])}}
    rc = 0
    if a.expect_drop:
        if len(sums) < 2:
            print("error: --expect-drop needs two snapshots", file=sys.stderr)
            return 2
        rep["expectations"] = []
        for typ in [t.strip() for t in a.expect_drop.split(",") if t.strip()]:
            before, after = sums[-2]["by_type"].get(typ, 0), sums[-1]["by_type"].get(typ, 0)
            ok = after < before
            rep["expectations"].append({"type": typ, "before": before, "after": after, "dropped": ok})
            rc = rc or (0 if ok else 1)
    text = json.dumps(rep, indent=1) if a.format == "json" else render_text(rep)
    if a.output:
        with open(a.output, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print("wrote %s" % a.output)
    else:
        print(text)
    return rc


if __name__ == "__main__":
    sys.exit(main())
