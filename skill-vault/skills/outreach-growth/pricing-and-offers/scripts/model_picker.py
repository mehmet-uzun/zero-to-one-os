#!/usr/bin/env python3
"""Rank pricing models by fit (0-100) from a customer-context brief (stdlib only, deterministic).

Models: subscription_seat_based, usage_based, value_based, freemium, hybrid.

  python3 model_picker.py --sample
  python3 model_picker.py --input brief.json [--profile saas|api|ai-tools|enterprise-software|marketplace] [--json]

Brief JSON keys: industry, deal_size_avg, customer_count, value_drivers (list of text),
adoption_curve (viral|bottom-up|plg|product-led|top-down|enterprise), consumption_pattern
({"seat-based":0-1,"usage-based":0-1,"value-based":0-1,"hybrid":0-1}), competitor_pricing_models (list).

It recommends a model and trade-offs, never the price. The human picks the number.
"""
import argparse
import json
import sys

MODELS = ["subscription_seat_based", "usage_based", "value_based", "freemium", "hybrid"]
PROFILES = {
    "saas": {"subscription_seat_based": 10, "freemium": 5, "hybrid": 5},
    "api": {"subscription_seat_based": -10, "usage_based": 15, "freemium": 5, "hybrid": 5},
    "ai-tools": {"subscription_seat_based": -5, "usage_based": 10, "value_based": 5, "freemium": 5, "hybrid": 10},
    "enterprise-software": {"subscription_seat_based": 5, "usage_based": -5, "value_based": 10, "freemium": -10, "hybrid": 5},
    "marketplace": {"subscription_seat_based": -10, "usage_based": 10, "value_based": 10, "freemium": 5, "hybrid": 5},
}
MEASURABLE = ("revenue", "cost saved", "time saved", "conversion", "fraud prevented", "downtime")


def score(ctx, profile):
    cp = ctx.get("consumption_pattern") or {}
    deal = float(ctx.get("deal_size_avg") or 0)
    n = int(ctx.get("customer_count") or 0)
    drivers = " ".join(ctx.get("value_drivers") or []).lower()
    n_drivers = len(ctx.get("value_drivers") or [])
    adoption = (ctx.get("adoption_curve") or "").lower()
    comp = " ".join(ctx.get("competitor_pricing_models") or []).lower()
    seat, use, val, hyb = (float(cp.get(k) or 0) for k in ("seat-based", "usage-based", "value-based", "hybrid"))
    S = {m: {"score": 50, "why": [], "tradeoffs": []} for m in MODELS}

    def add(m, d, why=None, trade=None):
        S[m]["score"] += d
        if why:
            S[m]["why"].append(why)
        if trade:
            S[m]["tradeoffs"].append(trade)

    m = "subscription_seat_based"
    if seat >= 0.6:
        add(m, 20, "strong seat-based consumption signal")
    elif seat >= 0.3:
        add(m, 8, "moderate seat-based signal")
    if use > 0.5 and seat < 0.4:
        add(m, -15, None, "usage variance is high; seats leave money on the table")
    if 0 < deal < 5000:
        add(m, 5, "SMB deal size suits predictable seat math")
    if "subscription" in comp:
        add(m, 5, "competitors already train the market on subscriptions")
    S[m]["tradeoffs"].append("predictable revenue, friction when adding seats")

    m = "usage_based"
    if use >= 0.6:
        add(m, 25, "strong usage-variance signal")
    elif use >= 0.3:
        add(m, 10, "moderate usage signal")
    if seat > 0.6 and use < 0.3:
        add(m, -15, None, "usage is flat per seat; metering adds complexity for no upside")
    if "api" in (ctx.get("industry") or "").lower() or profile == "api":
        add(m, 8, "infrastructure and API products meter naturally")
    if "usage" in comp or "consumption" in comp:
        add(m, 5, "competitors price on usage")
    S[m]["tradeoffs"].append("aligned to value; revenue less predictable, bill-shock risk (add caps or alerts)")

    m = "value_based"
    measurable = any(k in drivers for k in MEASURABLE)
    if val >= 0.6 and measurable:
        add(m, 25, "customer value is measurable and primary")
    elif val >= 0.4 and measurable:
        add(m, 15, "value signal moderate, measurement plausible")
    elif val >= 0.4:
        add(m, -10, None, "no measurable value driver: collapses into whatever they will pay")
    if deal >= 50000:
        add(m, 10, "deal size justifies a bespoke value-pricing motion")
    if 0 < n < 50:
        add(m, 5, "small customer count allows per-customer calibration")
    if n > 500:
        add(m, -10, None, "high customer count: does not scale operationally")
    S[m]["tradeoffs"].append("highest yield, needs instrumented ROI proof per customer")

    m = "freemium"
    if adoption in ("viral", "bottom-up", "plg", "product-led"):
        add(m, 20, "adoption curve fits a product-led funnel")
    if n > 1000:
        add(m, 10, "large user base supports free-tier economics")
    if deal > 25000:
        add(m, -15, None, "enterprise ACV rarely amortizes freemium acquisition")
    if adoption in ("top-down", "enterprise"):
        add(m, -15, None, "top-down sale: free tier dilutes positioning")
    S[m]["tradeoffs"].append("strong acquisition channel; free cost-to-serve must be a small fraction of paid LTV")

    m = "hybrid"
    if hyb >= 0.5:
        add(m, 20, "hybrid signal explicit")
    if seat >= 0.4 and use >= 0.4:
        add(m, 15, "both seat and usage drivers present")
    if n_drivers >= 3:
        add(m, 5, "several value drivers: one model under-serves segments")
    if 0 < deal < 1000:
        add(m, -10, None, "small deal size: hybrid complexity not worth the friction")
    S[m]["tradeoffs"].append("captures more value across segments; more pricing-page complexity")

    for k, b in PROFILES.get(profile, {}).items():
        add(k, b, "profile %s adjustment %+d" % (profile, b))
    out = []
    for k, v in S.items():
        out.append({"model": k, "score": max(0, min(100, v["score"])), "why": v["why"], "tradeoffs": v["tradeoffs"]})
    return sorted(out, key=lambda x: -x["score"])


SAMPLE = {"industry": "B2B SaaS, sales intelligence", "deal_size_avg": 18000, "customer_count": 220,
          "value_drivers": ["revenue lift from better leads", "time saved in research", "conversion uplift"],
          "adoption_curve": "bottom-up",
          "consumption_pattern": {"seat-based": 0.45, "usage-based": 0.55, "value-based": 0.40, "hybrid": 0.50},
          "competitor_pricing_models": ["subscription seat-based", "hybrid seat plus usage overage"]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input")
    ap.add_argument("--profile", default="saas", choices=list(PROFILES))
    ap.add_argument("--sample", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not a.sample and not a.input:
        ap.error("provide --input or --sample")
    ctx = SAMPLE if a.sample else json.load(open(a.input))
    r = score(ctx, a.profile)
    if a.json:
        print(json.dumps(r, indent=2))
    else:
        for i, x in enumerate(r, 1):
            print("%d. %-24s %3d/100" % (i, x["model"], x["score"]))
            for w in x["why"]:
                print("     + " + w)
            for t in x["tradeoffs"]:
                print("     - " + t)
        print("Recommends a model and trade-offs, not a price. Validate with willingness-to-pay data.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
