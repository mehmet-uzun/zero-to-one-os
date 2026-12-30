#!/usr/bin/env python3
"""Good/Better/Best packaging draft with anti-pattern flags (stdlib only, deterministic).

  python3 packaging_check.py --sample
  python3 packaging_check.py --input features.json [--profile saas|api|enterprise|prosumer] [--json]

features.json: {"segments":["SMB","Mid-market","Enterprise"], "current_pricing":{"good":49,"better":149,"best":499},
 "features":[{"name":"...","importance":0-1,"cost_to_serve":relative,"segment_fit":{"SMB":0-1,...}}]}
The last segment is treated as the enterprise-leaning one. Output is a starting frame to validate
with willingness-to-pay data, not a final price list.

Flags: empty tier, feature in all tiers, feature dump in Best, Best price-to-value mismatch,
no upgrade trigger, loss-leader entry tier, premium tier without a published anchor price.
"""
import argparse
import json
import sys

RATIOS = {"saas": (2.5, 2.0), "api": (3.0, 2.5), "enterprise": (2.0, 2.5), "prosumer": (3.0, 2.0)}


def assign(features, segments):
    tiers = {"good": [], "better": [], "best": []}
    ent = segments[-1] if segments else None
    for f in features:
        fit = f.get("segment_fit") or {}
        avg = sum(fit.values()) / len(fit) if fit else 0.5
        ent_fit = fit.get(ent, avg) if ent else avg
        imp, cost = f.get("importance", 0.5), f.get("cost_to_serve", 1.0)
        if imp >= 0.75 and avg >= 0.6 and cost <= 2.0:
            tiers["good"].append(f)
        elif (ent_fit >= 0.7 and avg < 0.6) or cost >= 3.0 or imp <= 0.4:
            tiers["best"].append(f)
        else:
            tiers["better"].append(f)
    return tiers


def prices(cur, profile):
    r1, r2 = RATIOS[profile]
    g = float(cur.get("good") or 100.0)
    b = float(cur.get("better") or g * r1)
    t = cur.get("best")
    t = float(t) if t not in (None, "") else b * r2
    return {"good": g, "better": b, "best": t}


def flags(tiers, pr, published_best=True):
    out = []
    for k, fs in tiers.items():
        if not fs:
            out.append("empty tier '%s': collapse or rebalance" % k)
    names = [{f["name"] for f in tiers[k]} for k in ("good", "better", "best")]
    common = names[0] & names[1] & names[2]
    if common:
        out.append("no differentiation, feature in all tiers: %s" % sorted(common))
    gb, bb = len(tiers["better"]), len(tiers["best"])
    if gb and bb and pr["better"] > 0:
        if bb / gb > 2.0 and pr["best"] / pr["better"] < 1.5:
            out.append("feature dump in Best: %.1fx the features for %.1fx the price; buyers pick Better and never upgrade" % (bb / gb, pr["best"] / pr["better"]))
    val = lambda k: sum(f.get("importance", 0.5) for f in tiers[k])
    if pr["better"] > 0 and val("better") > 0 and pr["best"] / pr["better"] > 2.0 and val("best") / val("better") < 1.5:
        out.append("Best price-to-value mismatch: %.1fx price for %.1fx value" % (pr["best"] / pr["better"], val("best") / val("better")))
    if tiers["good"] and tiers["better"]:
        gi = sum(f.get("importance", .5) for f in tiers["good"]) / len(tiers["good"])
        bi = sum(f.get("importance", .5) for f in tiers["better"]) / len(tiers["better"])
        if bi < gi - 0.1:
            out.append("no clear upgrade trigger Good to Better: name the single event or limit that pushes an upgrade")
    if tiers["good"] and sum(f.get("cost_to_serve", 1.0) for f in tiers["good"]) > 0.8 * pr["good"]:
        out.append("entry tier near loss-leader: cost to serve above 80% of its price")
    if tiers["best"] and not published_best:
        out.append("premium tier has no published anchor price: publish a 'starting at' number")
    out.append("manual check: usage overage hidden inside a subscription tier is two models in one; pick one or use a clean platform-plus-usage hybrid")
    return out


SAMPLE = {"segments": ["SMB", "Mid-market", "Enterprise"], "current_pricing": {"good": 49, "better": 149, "best": 499},
          "features": [
              {"name": "Core dashboard", "importance": .95, "cost_to_serve": .5, "segment_fit": {"SMB": 1, "Mid-market": 1, "Enterprise": 1}},
              {"name": "Basic reporting", "importance": .85, "cost_to_serve": .8, "segment_fit": {"SMB": .9, "Mid-market": .9, "Enterprise": .8}},
              {"name": "API access", "importance": .6, "cost_to_serve": 1.5, "segment_fit": {"SMB": .3, "Mid-market": .7, "Enterprise": .9}},
              {"name": "Advanced analytics", "importance": .65, "cost_to_serve": 2.0, "segment_fit": {"SMB": .2, "Mid-market": .8, "Enterprise": .9}},
              {"name": "SSO", "importance": .4, "cost_to_serve": 1.0, "segment_fit": {"SMB": .05, "Mid-market": .4, "Enterprise": 1}},
              {"name": "Dedicated support", "importance": .3, "cost_to_serve": 5.0, "segment_fit": {"SMB": 0, "Mid-market": .2, "Enterprise": 1}}]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input")
    ap.add_argument("--profile", default="saas", choices=list(RATIOS))
    ap.add_argument("--sample", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not a.sample and not a.input:
        ap.error("provide --input or --sample")
    d = SAMPLE if a.sample else json.load(open(a.input))
    tiers = assign(d.get("features", []), d.get("segments", []))
    cur = d.get("current_pricing", {})
    pr = prices(cur, a.profile)
    fl = flags(tiers, pr, published_best=bool(cur.get("best")) or not cur)
    res = {"profile": a.profile, "prices": pr, "tiers": {k: [f["name"] for f in v] for k, v in tiers.items()}, "flags": fl}
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        for k in ("good", "better", "best"):
            print("%s  %.2f: %s" % (k.upper(), pr[k], ", ".join(f["name"] for f in tiers[k]) or "(none)"))
        for f in fl:
            print("flag: " + f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
