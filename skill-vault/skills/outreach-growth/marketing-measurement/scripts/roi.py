#!/usr/bin/env python3
"""Campaign ROI, ROAS, CPA, CPL, CAC, CTR, CVR and portfolio roll-up (stdlib only).

Input JSON: {"currency": "USD", "campaigns": [{"name": "...", "channel": "paid_search", "spend": 1000,
             "revenue": 4000, "impressions": 100000, "clicks": 2000, "leads": 100, "customers": 20}]}
All campaigns must share one currency (the input names it once); revenue is whatever the source of truth says,
not the platform's claim. Platform-claimed conversions summed across channels are not revenue: see reconcile.py.
Optional --benchmarks file.json: {"ctr": {"paid_search": [low, target, high]}, "roas": {...}, "cpa": {...}}.
No benchmark is built in: numbers from other accounts are priors, never facts, so supply your own or read none.

Usage: roi.py data.json [--benchmarks file.json] [--format json]       Exit codes: 0 ok, 1 input error.
"""
import argparse
import json
import sys


def div(a, b):
    return a / b if b else None


def rnd(x, n=2):
    return None if x is None else round(x, n)


def assess(value, bench, higher_better):
    low, target, high = bench
    if higher_better:
        return "excellent" if value >= high else "good" if value >= target else "below_target" if value >= low else "underperforming"
    return "excellent" if value <= low else "good" if value <= target else "below_target" if value <= high else "underperforming"


def campaign_metrics(c, benchmarks=None):
    spend, revenue = float(c.get("spend", 0)), float(c.get("revenue", 0))
    imp, clicks, leads, cust = (c.get(k, 0) or 0 for k in ("impressions", "clicks", "leads", "customers"))
    if min(spend, revenue, imp, clicks, leads, cust) < 0:
        raise ValueError("negative value in campaign %s" % c.get("name", "?"))
    if clicks > imp and imp:
        raise ValueError("campaign %s has more clicks than impressions" % c.get("name", "?"))
    roas = div(revenue, spend)
    m = {"spend": rnd(spend), "revenue": rnd(revenue), "profit": rnd(revenue - spend),
         "roi_pct": rnd((revenue - spend) / spend * 100) if spend else None, "roas": rnd(roas),
         "cpa": rnd(div(spend, cust)), "cpl": rnd(div(spend, leads)),
         "ctr_pct": rnd(div(clicks, imp) * 100 if imp else None), "cvr_pct": rnd(div(cust, leads) * 100 if leads else None),
         "cpc": rnd(div(spend, clicks)), "cpm": rnd(div(spend, imp) * 1000 if imp else None),
         "impressions": imp, "clicks": clicks, "leads": leads, "customers": cust}
    flags, assessments = [], {}
    if revenue < spend:
        flags.append("unprofitable: net %.2f" % (revenue - spend))
    if benchmarks:
        ch = c.get("channel", "")
        for metric, hb, val in (("ctr", True, m["ctr_pct"]), ("roas", True, m["roas"]), ("cpa", False, m["cpa"])):
            b = (benchmarks.get(metric) or {}).get(ch)
            if b and val is not None:
                a = assess(val, b, hb)
                assessments[metric] = a
                if a == "underperforming":
                    flags.append("%s %s is underperforming against the supplied benchmark" % (metric, val))
    return {"name": c.get("name", "unnamed"), "channel": c.get("channel", "unknown"), "metrics": m,
            "assessments": assessments, "flags": flags}


def portfolio(results):
    tot = {k: sum(r["metrics"][k] for r in results) for k in ("spend", "revenue", "impressions", "clicks", "leads", "customers")}
    channels = {}
    for r in results:
        ch = channels.setdefault(r["channel"], {"spend": 0.0, "revenue": 0.0})
        ch["spend"] += r["metrics"]["spend"]
        ch["revenue"] += r["metrics"]["revenue"]
    return {"campaigns": len(results), "spend": rnd(tot["spend"]), "revenue": rnd(tot["revenue"]),
            "profit": rnd(tot["revenue"] - tot["spend"]),
            "roi_pct": rnd((tot["revenue"] - tot["spend"]) / tot["spend"] * 100) if tot["spend"] else None,
            "roas": rnd(div(tot["revenue"], tot["spend"])), "blended_cpa": rnd(div(tot["spend"], tot["customers"])),
            "blended_cpl": rnd(div(tot["spend"], tot["leads"])),
            "by_channel": {k: {"spend": rnd(v["spend"]), "revenue": rnd(v["revenue"]), "roas": rnd(div(v["revenue"], v["spend"]))}
                           for k, v in sorted(channels.items())}}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("input_file")
    ap.add_argument("--benchmarks")
    ap.add_argument("--format", choices=["text", "json"], default="text", dest="fmt")
    a = ap.parse_args(argv)
    try:
        with open(a.input_file, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        bench = None
        if a.benchmarks:
            with open(a.benchmarks, "r", encoding="utf-8") as fh:
                bench = json.load(fh)
        camps = data.get("campaigns") or []
        if not camps:
            raise ValueError("no 'campaigns' array in input")
        results = [campaign_metrics(c, bench) for c in camps]
    except (OSError, ValueError, TypeError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 1
    out = {"currency": data.get("currency", "unspecified"), "portfolio": portfolio(results), "campaigns": results}
    if a.fmt == "json":
        print(json.dumps(out, indent=2))
        return 0
    p = out["portfolio"]
    print("ROI (currency: %s)" % out["currency"])
    print("portfolio: spend %s revenue %s profit %s ROI %s%% ROAS %s CPA %s" % (
        p["spend"], p["revenue"], p["profit"], p["roi_pct"], p["roas"], p["blended_cpa"]))
    for r in results:
        m = r["metrics"]
        print("- %s [%s]: spend %s revenue %s ROAS %s CPA %s CTR %s%% CVR %s%%" % (
            r["name"], r["channel"], m["spend"], m["revenue"], m["roas"], m["cpa"], m["ctr_pct"], m["cvr_pct"]))
        for f in r["flags"]:
            print("    ! " + f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
