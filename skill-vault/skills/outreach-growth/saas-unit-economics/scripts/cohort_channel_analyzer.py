#!/usr/bin/env python3
"""Per-cohort LTV and per-acquisition-source CAC. Python 3 standard library only.

Blended averages hide cohort decay and bad acquisition sources, so this tool
never reports a blended number without the per-cohort and per-source rows
next to it.

Cohorts: CAC, ARPA (month-1 revenue / customers), monthly churn derived from
revenue decay (M1 -> M12, or M1 -> M6; 2% assumed and labelled below 6 months),
LTV (lifetime 1/churn capped at 60 months, capped rows marked), LTV:CAC, CAC payback, observed
retention at M6 and M12, realized gross profit to date and the observed
payback month (first month cumulative gross profit covers the cohort's CAC).

Sources (paid search, organic, referral, ...): CAC, LTV, LTV:CAC, payback,
rating and a budget action (scale / optimize / cut), plus the blended row.

Input JSON (see --sample for a full example):
  {"cohorts": [{"label": "2025-Q1", "customers_acquired": 12, "total_cac_spend": 54000,
                "gross_margin_pct": 68, "monthly_revenue": [10200, 9600, ...]}],
   "channels": [{"channel": "Organic", "spend": 9500, "customers_acquired": 14,
                 "avg_arpa": 950, "gross_margin_pct": 73, "avg_monthly_churn": 1.5}]}
  avg_monthly_churn: values >= 1 are percents (1.5 = 1.5%), values below 1 fractions (0.015).

Usage:
  python3 cohort_channel_analyzer.py --sample
  python3 cohort_channel_analyzer.py --input data.json [--json | --csv]
"""

import argparse
import csv
import io
import json
import sys

INF = float("inf")
DEFAULT_CHURN = 0.02
CHURN_FLOOR, CHURN_CEIL = 0.001, 0.30
LIFETIME_CAP_MONTHS = 60  # vanity-LTV guard: 1/churn above this is capped and flagged


def _frac(v, default=None):
    """Gross margin: 72 or 0.72 both mean 72%."""
    if v is None:
        return default
    v = float(v)
    return v / 100.0 if v > 1 else v


def _churn(v, default=None):
    """Monthly churn: values >= 1 are percents (1 = 1%, 2.5 = 2.5%); values below 1 are fractions (0.025)."""
    if v is None:
        return default
    v = float(v)
    return v / 100.0 if v >= 1 else v


def calc_ltv(arpa, gm, churn):
    """LTV = ARPA x GM x lifetime, lifetime = 1 / churn capped at LIFETIME_CAP_MONTHS."""
    if churn <= 0:
        return arpa * gm * LIFETIME_CAP_MONTHS
    return arpa * gm * min(1.0 / churn, LIFETIME_CAP_MONTHS)


def lifetime_capped(churn):
    return churn <= 0 or 1.0 / churn > LIFETIME_CAP_MONTHS


def calc_payback(cac, arpa, gm):
    d = arpa * gm
    return INF if d <= 0 else cac / d


def analyze_cohort(c):
    label = str(c.get("label", "?"))
    n = int(c.get("customers_acquired") or 0)
    if n <= 0:
        return {"label": label, "error": "customers_acquired must be > 0"}
    rev = [float(x) for x in (c.get("monthly_revenue") or [])]
    gm = _frac(c.get("gross_margin_pct"), 0.70)
    cac = float(c.get("total_cac_spend") or 0) / n
    m1 = rev[0] if rev else 0.0
    arpa = m1 / n

    churn, churn_source = DEFAULT_CHURN, "assumed (fewer than 6 months of data)"
    for months, idx in ((12, 11), (6, 5)):
        if len(rev) >= months and m1 > 0 and rev[idx] > 0:
            churn = 1 - (rev[idx] / m1) ** (1 / (months - 1))
            churn_source = f"derived from M1 -> M{months} revenue"
            break
    churn = max(CHURN_FLOOR, min(churn, CHURN_CEIL))

    ltv = calc_ltv(arpa, gm, churn)
    payback = calc_payback(cac, arpa, gm)
    total_cac = float(c.get("total_cac_spend") or 0)
    cum, payback_month = 0.0, None
    for i, r in enumerate(rev, start=1):
        cum += r * gm
        if payback_month is None and total_cac > 0 and cum >= total_cac:
            payback_month = i

    def ret(idx):
        return rev[idx] / m1 if len(rev) > idx and m1 > 0 else None

    return {
        "label": label, "customers": n, "cac": cac, "arpa": arpa, "gross_margin": gm,
        "monthly_churn": churn, "churn_source": churn_source, "ltv": ltv,
        "ltv_lifetime_capped": lifetime_capped(churn),
        "ltv_cac": ltv / cac if cac > 0 else INF, "payback_months": payback,
        "months_observed": len(rev), "retention_m6": ret(5), "retention_m12": ret(11),
        "realized_gross_profit": cum, "observed_payback_month": payback_month,
    }


def analyze_channel(ch):
    name = str(ch.get("channel", "?"))
    n = int(ch.get("customers_acquired") or 0)
    if n <= 0:
        return {"label": name, "error": "customers_acquired must be > 0"}
    spend = float(ch.get("spend") or 0)
    arpa = float(ch.get("avg_arpa") or 0)
    gm = _frac(ch.get("gross_margin_pct"), 0.70)
    churn = _churn(ch.get("avg_monthly_churn"), DEFAULT_CHURN)
    cac = spend / n
    ltv = calc_ltv(arpa, gm, churn)
    return {
        "label": name, "spend": spend, "customers": n, "cac": cac, "arpa": arpa,
        "gross_margin": gm, "monthly_churn": churn, "ltv": ltv, "ltv_lifetime_capped": lifetime_capped(churn),
        "ltv_cac": ltv / cac if cac > 0 else INF, "payback_months": calc_payback(cac, arpa, gm),
    }


def blended(channels):
    ok = [c for c in channels if "error" not in c]
    customers = sum(c["customers"] for c in ok)
    if not customers:
        return None
    spend = sum(c["spend"] for c in ok)
    cac = spend / customers
    ltv = sum(c["ltv"] * c["customers"] for c in ok) / customers
    margin_rev = sum(c["arpa"] * c["gross_margin"] * c["customers"] for c in ok) / customers
    return {"label": "BLENDED (do not manage to this)", "spend": spend, "customers": customers, "cac": cac,
            "ltv": ltv, "ltv_cac": ltv / cac if cac > 0 else INF,
            "payback_months": cac / margin_rev if margin_rev > 0 else INF}


def rating(ltv_cac, payback):
    if ltv_cac == INF:
        return "n/a"
    if ltv_cac >= 5 and payback <= 12:
        return "EXCELLENT"
    if ltv_cac >= 3 and payback <= 18:
        return "GOOD"
    if ltv_cac >= 2 and payback <= 24:
        return "MARGINAL"
    return "POOR"


def action(ltv_cac):
    return "scale" if ltv_cac >= 3 else "optimize" if ltv_cac >= 2 else "cut or pause"


def money(v):
    if v == INF:
        return "inf"
    if abs(v) >= 1_000_000:
        return f"${v / 1_000_000:.2f}M"
    if abs(v) >= 1_000:
        return f"${v / 1_000:.1f}K"
    return f"${v:.0f}"


def pct(v):
    return "n/a" if v is None else f"{v * 100:.1f}%"


def months(v):
    return "inf" if v == INF else f"{v:.1f}"


def ratio(v):
    return "inf" if v == INF else f"{v:.1f}x"


def cap_mark(row):
    return " (capped)" if row.get("ltv_lifetime_capped") else ""


def cap_note(rows):
    if any(r.get("ltv_lifetime_capped") for r in rows if "error" not in r):
        return [f"(capped): implied lifetime 1/churn exceeds {LIFETIME_CAP_MONTHS} months, so LTV uses "
                f"{LIFETIME_CAP_MONTHS} months. Treat it as an upper bound until cohorts show that retention."]
    return []


def trend(cohorts):
    usable = [c for c in cohorts if "error" not in c and c["months_observed"] >= 6]
    if len(usable) < 2:
        return ["Trend: need at least 2 cohorts with 6+ months of data."]
    first, last = usable[0], usable[-1]
    out = [f"Trend {first['label']} -> {last['label']} (cohorts with 6+ months only):"]
    if first["ltv_cac"] != INF and last["ltv_cac"] != INF:
        out.append(f"  LTV:CAC {ratio(first['ltv_cac'])} -> {ratio(last['ltv_cac'])} "
                   f"({'improving' if last['ltv_cac'] > first['ltv_cac'] else 'deteriorating'})")
    out.append(f"  CAC {money(first['cac'])} -> {money(last['cac'])} "
               f"({'falling' if last['cac'] < first['cac'] else 'rising'})")
    out.append(f"  Monthly churn {pct(first['monthly_churn'])} -> {pct(last['monthly_churn'])} "
               f"({'improving' if last['monthly_churn'] < first['monthly_churn'] else 'worsening'})")
    return out


def render(cohorts, channels):
    L = []
    if cohorts:
        L += ["# Cohort unit economics", "",
              "| Cohort | Cust | CAC | ARPA/mo | Churn/mo | Churn basis | LTV | LTV:CAC | Payback (mo) | Observed payback month | Ret M12 |",
              "|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|"]
        for c in cohorts:
            if "error" in c:
                L.append(f"| {c['label']} | ERROR: {c['error']} |||||||||| ")
                continue
            L.append(f"| {c['label']} | {c['customers']} | {money(c['cac'])} | {money(c['arpa'])} | "
                     f"{pct(c['monthly_churn'])} | {c['churn_source']} | {money(c['ltv'])}{cap_mark(c)} | {ratio(c['ltv_cac'])} | "
                     f"{months(c['payback_months'])} | {c['observed_payback_month'] or 'not yet'} | {pct(c['retention_m12'])} |")
        L += [""] + trend(cohorts) + cap_note(cohorts) + [""]
    if channels:
        L += ["# Acquisition-source unit economics", "",
              "| Source | Spend | Cust | CAC | LTV | LTV:CAC | Payback (mo) | Rating | Action |",
              "|---|---:|---:|---:|---:|---:|---:|---|---|"]
        for c in sorted([c for c in channels if "error" not in c], key=lambda x: -x["ltv_cac"]):
            L.append(f"| {c['label']} | {money(c['spend'])} | {c['customers']} | {money(c['cac'])} | {money(c['ltv'])}{cap_mark(c)} | "
                     f"{ratio(c['ltv_cac'])} | {months(c['payback_months'])} | {rating(c['ltv_cac'], c['payback_months'])} | "
                     f"{action(c['ltv_cac'])} |")
        for c in channels:
            if "error" in c:
                L.append(f"| {c['label']} | ERROR: {c['error']} ||||||||")
        b = blended(channels)
        if b:
            L.append(f"| {b['label']} | {money(b['spend'])} | {b['customers']} | {money(b['cac'])} | {money(b['ltv'])} | "
                     f"{ratio(b['ltv_cac'])} | {months(b['payback_months'])} | {rating(b['ltv_cac'], b['payback_months'])} | - |")
        L += [""] + cap_note(channels) + ["Blended numbers hide weak sources. Move budget per source, not on the blended row."]
    return "\n".join(L)


def to_csv(cohorts, channels):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["type", "label", "customers", "cac", "arpa_monthly", "gross_margin", "monthly_churn",
                "ltv", "ltv_cac", "payback_months", "retention_m6", "retention_m12"])

    def num(v, nd=2):
        return "inf" if v == INF else ("" if v is None else round(v, nd))

    for kind, rows in (("cohort", cohorts), ("source", channels)):
        for r in rows:
            if "error" in r:
                continue
            w.writerow([kind, r["label"], r["customers"], num(r["cac"]), num(r["arpa"]), r["gross_margin"],
                        num(r["monthly_churn"], 4), num(r["ltv"]), num(r["ltv_cac"]), num(r["payback_months"]),
                        num(r.get("retention_m6"), 3), num(r.get("retention_m12"), 3)])
    return buf.getvalue()


SAMPLE = {
    "cohorts": [
        {"label": "2024-Q1", "customers_acquired": 12, "total_cac_spend": 54000, "gross_margin_pct": 68,
         "monthly_revenue": [10200, 9600, 9100, 8700, 8300, 8000, 7800, 7600, 7400, 7200, 7000, 6800]},
        {"label": "2024-Q2", "customers_acquired": 15, "total_cac_spend": 60000, "gross_margin_pct": 69,
         "monthly_revenue": [13500, 12900, 12500, 12100, 11800, 11500, 11300, 11100, 10900, 10700]},
        {"label": "2024-Q3", "customers_acquired": 18, "total_cac_spend": 63000, "gross_margin_pct": 70,
         "monthly_revenue": [16200, 15800, 15400, 15100, 14800, 14600, 14400]},
        {"label": "2024-Q4", "customers_acquired": 22, "total_cac_spend": 70400, "gross_margin_pct": 71,
         "monthly_revenue": [20900, 20500, 20200]},
    ],
    "channels": [
        {"channel": "Organic search", "spend": 9500, "customers_acquired": 14, "avg_arpa": 150,
         "gross_margin_pct": 73, "avg_monthly_churn": 1.5},
        {"channel": "Paid search", "spend": 48000, "customers_acquired": 18, "avg_arpa": 155,
         "gross_margin_pct": 73, "avg_monthly_churn": 2.0},
        {"channel": "Paid social", "spend": 32000, "customers_acquired": 8, "avg_arpa": 145,
         "gross_margin_pct": 72, "avg_monthly_churn": 2.5},
        {"channel": "Outbound", "spend": 22000, "customers_acquired": 4, "avg_arpa": 220,
         "gross_margin_pct": 73, "avg_monthly_churn": 2.2},
        {"channel": "Referral", "spend": 7800, "customers_acquired": 7, "avg_arpa": 150,
         "gross_margin_pct": 73, "avg_monthly_churn": 1.3},
    ],
}


def main():
    p = argparse.ArgumentParser(description="Per-cohort LTV and per-source CAC (stdlib only)")
    p.add_argument("--input", help="JSON file with 'cohorts' and/or 'channels'")
    p.add_argument("--sample", action="store_true", help="Run the built-in sample")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--json", action="store_true", help="JSON output")
    g.add_argument("--csv", action="store_true", help="CSV output")
    a = p.parse_args()
    if a.sample:
        data = SAMPLE
    elif a.input:
        with open(a.input, encoding="utf-8") as f:
            data = json.load(f)
    else:
        p.print_help()
        return 0
    cohorts = [analyze_cohort(c) for c in data.get("cohorts", [])]
    channels = [analyze_channel(c) for c in data.get("channels", [])]
    if a.json:
        def clean(o):
            return {k: (None if v == INF else v) for k, v in o.items()}
        b = blended(channels)
        print(json.dumps({"cohorts": [clean(c) for c in cohorts], "sources": [clean(c) for c in channels],
                          "blended": clean(b) if b else None}, indent=2))
    elif a.csv:
        sys.stdout.write(to_csv(cohorts, channels))
    else:
        print(render(cohorts, channels))
    return 0


if __name__ == "__main__":
    sys.exit(main())
