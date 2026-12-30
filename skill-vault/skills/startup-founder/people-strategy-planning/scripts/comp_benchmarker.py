#!/usr/bin/env python3
"""Compensation benchmarker. Python 3 standard library only, no network access.

Reads salary bands and an employee roster, then reports band compliance,
compa-ratio (salary / band midpoint) distribution, per-employee flags
(below band, high performer underpaid, raise overdue, equity nearly vested
without refresh), a pay equity screen by group, and the cost of fixing
below-band pay.

The roster holds personal data. Process it locally only; do not paste it into
third-party services. Share aggregated results, not the roster.

Usage:
  python3 comp_benchmarker.py                            # anonymous sample roster
  python3 comp_benchmarker.py --config roster.json       # your bands and roster
  python3 comp_benchmarker.py --config roster.json --json
  python3 comp_benchmarker.py --export-template > roster.json
  python3 comp_benchmarker.py --config roster.json --export-csv > comp.csv
  python3 comp_benchmarker.py --config roster.json --currency EUR

Money values are annual amounts in the roster currency. Rates are fractions.
The pay equity screen compares average compa-ratios between groups; it is not
a regression and does not prove or disprove a pay gap.
"""

import argparse
import csv
import io
import json
import sys
from dataclasses import asdict, dataclass, field, fields
from datetime import date
from typing import Optional

MIN_GROUP_SIZE = 5          # smaller groups are reported but not interpreted
GAP_FLAG_PCT = 5.0          # absolute gap vs. reference group that gets a flag
UNDISCLOSED = {"", "undisclosed", "unknown", "prefer not to say"}


@dataclass
class BandDefinition:
    level: str
    function: str
    band_min: int
    band_mid: int
    band_max: int
    market_p25: int = 0
    market_p50: int = 0
    market_p75: int = 0
    location_zone: str = "Zone1"


@dataclass
class Employee:
    id: str
    role: str
    level: str
    function: str
    base_salary: int
    location_zone: str = "Zone1"
    name: str = ""
    bonus_target_pct: float = 0.0
    equity_units: int = 0                    # unvested options or shares
    equity_strike: float = 0.0               # 0 for restricted shares
    equity_fair_value: float = 0.0           # current fair value per share
    equity_vest_years_remaining: float = 0.0
    benefits_annual: int = 0
    gender: str = "Undisclosed"
    ethnicity: str = "Undisclosed"           # collect only where lawful
    tenure_years: float = 0.0
    performance_rating: int = 0              # 1-5, 0 = not rated
    last_raise_months_ago: Optional[int] = None
    last_equity_refresh_months_ago: Optional[int] = None


@dataclass
class CompRoster:
    company: str
    as_of_date: str
    funding_stage: str = ""
    comp_philosophy_target: str = "P50"
    currency: str = "USD"
    employees: list = field(default_factory=list)
    bands: list = field(default_factory=list)


# ---------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------

def find_band(roster, level, function, zone):
    """Exact level+function+zone, then level+function, then level only."""
    for pred in (lambda b: b.level == level and b.function == function and b.location_zone == zone,
                 lambda b: b.level == level and b.function == function,
                 lambda b: b.level == level):
        matches = [b for b in roster.bands if pred(b)]
        if matches:
            return matches[0]
    return None


def annualized_equity_value(e):
    if e.equity_vest_years_remaining <= 0:
        return 0
    intrinsic = max(0.0, e.equity_fair_value - e.equity_strike) * e.equity_units
    return round(intrinsic / e.equity_vest_years_remaining)


def total_comp(e):
    return e.base_salary + round(e.base_salary * e.bonus_target_pct) + annualized_equity_value(e) + e.benefits_annual


def analyze_employee(e, roster):
    band = find_band(roster, e.level, e.function, e.location_zone)
    r = {
        "id": e.id, "name": e.name or e.id, "role": e.role, "level": e.level, "function": e.function,
        "zone": e.location_zone, "base": e.base_salary,
        "bonus_target": round(e.base_salary * e.bonus_target_pct),
        "equity_annual": annualized_equity_value(e), "benefits": e.benefits_annual,
        "total_comp": total_comp(e), "performance": e.performance_rating,
        "tenure_years": e.tenure_years, "last_raise_months": e.last_raise_months_ago,
        "band_min": None, "band_mid": None, "band_max": None,
        "compa_ratio": None, "band_position": None, "vs_market_p50_pct": None, "flags": [],
    }
    if not band or band.band_mid <= 0:
        r["flags"].append(("INFO", "No band found for this level, function and zone"))
        return r

    cr = e.base_salary / band.band_mid
    span = band.band_max - band.band_min
    r.update(band_min=band.band_min, band_mid=band.band_mid, band_max=band.band_max,
             compa_ratio=round(cr, 3),
             band_position=round((e.base_salary - band.band_min) / span, 3) if span else 0.5)
    if band.market_p50:
        r["vs_market_p50_pct"] = round((e.base_salary - band.market_p50) / band.market_p50 * 100, 1)

    if e.base_salary < band.band_min:
        r["flags"].append(("CRITICAL", "Base below band minimum: immediate attrition risk"))
    elif cr < 0.88:
        r["flags"].append(("HIGH", f"Compa-ratio {cr:.2f}: well below midpoint"))
    elif cr < 0.93:
        r["flags"].append(("MEDIUM", f"Compa-ratio {cr:.2f}: below target zone 0.95-1.05"))
    if e.base_salary > band.band_max:
        r["flags"].append(("HIGH", "Base above band maximum: review for promotion or band update"))
    if e.performance_rating >= 4 and cr < 0.95:
        r["flags"].append(("HIGH", f"High performer (rating {e.performance_rating}) paid below target zone: flight risk"))
    if e.last_raise_months_ago is not None and e.last_raise_months_ago > 18:
        r["flags"].append(("MEDIUM", f"No raise in {e.last_raise_months_ago} months: review due"))
    if (e.equity_units and 0 < e.equity_vest_years_remaining < 1.0
            and (e.last_equity_refresh_months_ago is None or e.last_equity_refresh_months_ago > 24)):
        r["flags"].append(("HIGH", "Equity nearly fully vested with no refresh: retention hook gone"))
    return r


def group_screen(analyses, employees, attr):
    by_id = {e.id: e for e in employees}
    groups = {}
    for a in analyses:
        if a["compa_ratio"] is None:
            continue
        key = str(getattr(by_id[a["id"]], attr) or "Undisclosed")
        groups.setdefault(key, []).append(a["compa_ratio"])
    stats = {k: {"n": len(v), "avg_cr": round(sum(v) / len(v), 3), "min_cr": round(min(v), 3),
                 "max_cr": round(max(v), 3)} for k, v in groups.items()}
    candidates = {k: s for k, s in stats.items() if k.lower() not in UNDISCLOSED}
    if not candidates:
        return {"reference_group": None, "groups": stats}
    ref, ref_s = max(candidates.items(), key=lambda kv: kv[1]["n"])
    for k, s in stats.items():
        s["gap_pct_vs_reference"] = round((s["avg_cr"] - ref_s["avg_cr"]) / ref_s["avg_cr"] * 100, 1)
        s["interpretable"] = s["n"] >= MIN_GROUP_SIZE and ref_s["n"] >= MIN_GROUP_SIZE
        s["flag"] = bool(s["interpretable"] and abs(s["gap_pct_vs_reference"]) > GAP_FLAG_PCT)
    return {"reference_group": ref, "groups": stats}


def cr_distribution(analyses):
    crs = [a["compa_ratio"] for a in analyses if a["compa_ratio"] is not None]
    if not crs:
        return {}
    buckets = {"< 0.85 (below range)": 0, "0.85-0.94 (developing)": 0, "0.95-1.05 (target zone)": 0,
               "1.06-1.15 (senior in role)": 0, "> 1.15 (above range)": 0}
    for cr in crs:
        if cr < 0.85:
            buckets["< 0.85 (below range)"] += 1
        elif cr < 0.95:
            buckets["0.85-0.94 (developing)"] += 1
        elif cr <= 1.05:
            buckets["0.95-1.05 (target zone)"] += 1
        elif cr <= 1.15:
            buckets["1.06-1.15 (senior in role)"] += 1
        else:
            buckets["> 1.15 (above range)"] += 1
    return {"n": len(crs), "avg_compa_ratio": round(sum(crs) / len(crs), 3), "distribution": buckets}


def remediation(analyses, payroll):
    below_min = [a for a in analyses if a["band_min"] is not None and a["base"] < a["band_min"]]
    to_min = sum(a["band_min"] - a["base"] for a in below_min)
    below_90 = [a for a in analyses if a["compa_ratio"] is not None and a["compa_ratio"] < 0.90]
    to_90 = sum(max(0, round(a["band_mid"] * 0.90) - a["base"]) for a in below_90)
    pct = lambda v: round(v / payroll * 100, 2) if payroll else None
    return {"to_band_min": {"employees": len(below_min), "cost": to_min, "pct_of_payroll": pct(to_min)},
            "to_compa_ratio_0_90": {"employees": len(below_90), "cost": to_90, "pct_of_payroll": pct(to_90)},
            "note": "The two figures are alternatives, not additive: the 0.90 target includes the below-minimum fix."}


def build_result(roster):
    analyses = [analyze_employee(e, roster) for e in roster.employees]
    payroll = sum(e.base_salary for e in roster.employees)
    n = len(analyses)
    return {
        "company": roster.company, "as_of_date": roster.as_of_date, "stage": roster.funding_stage,
        "target_percentile": roster.comp_philosophy_target, "currency": roster.currency,
        "summary": {
            "employees": n,
            "flagged_critical_or_high": sum(1 for a in analyses if any(s in ("CRITICAL", "HIGH") for s, _ in a["flags"])),
            "base_payroll": payroll,
            "avg_total_comp": round(sum(a["total_comp"] for a in analyses) / n) if n else 0,
            "within_band_pct": round(sum(1 for a in analyses if a["band_min"] is not None
                                         and a["band_min"] <= a["base"] <= a["band_max"]) / n * 100, 1) if n else 0,
        },
        "compa_ratio": cr_distribution(analyses),
        "pay_equity_screen": {"gender": group_screen(analyses, roster.employees, "gender"),
                              "ethnicity": group_screen(analyses, roster.employees, "ethnicity"),
                              "min_group_size": MIN_GROUP_SIZE, "gap_flag_pct": GAP_FLAG_PCT},
        "remediation": remediation(analyses, payroll),
        "employees": [{**a, "flags": [{"severity": s, "message": m} for s, m in a["flags"]]} for a in analyses],
    }


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

def fmt(n, cur):
    return f"{n:,.0f} {cur}"


def bar(share, width=25):
    filled = min(width, max(0, int(share * width)))
    return "#" * filled + "." * (width - filled)


def print_report(res):
    cur = res["currency"]
    s = res["summary"]
    width = 78
    print("=" * width)
    print(f"  COMPENSATION REPORT: {res['company']}  |  as of {res['as_of_date']}  |  target {res['target_percentile']}")
    print("  Contains personal data: keep local, share aggregates only.")
    print("=" * width)
    print("\n[ SUMMARY ]")
    print(f"  Employees analyzed:        {s['employees']}")
    print(f"  Flagged critical or high:  {s['flagged_critical_or_high']}")
    print(f"  Within band:               {s['within_band_pct']}%")
    print(f"  Base payroll:              {fmt(s['base_payroll'], cur)}")
    print(f"  Average total comp:        {fmt(s['avg_total_comp'], cur)}")

    d = res["compa_ratio"]
    if d:
        print(f"\n[ COMPA-RATIO DISTRIBUTION ]  average {d['avg_compa_ratio']:.3f}")
        for label, count in d["distribution"].items():
            share = count / d["n"]
            print(f"  {label:<28} {bar(share)} {count:3d} ({share * 100:4.0f}%)")

    print("\n[ PAY EQUITY SCREEN ]  (average compa-ratio vs. largest disclosed group)")
    for attr, block in res["pay_equity_screen"].items():
        if attr in ("min_group_size", "gap_flag_pct"):
            continue
        print(f"  By {attr}: reference = {block['reference_group']}")
        for g, st in block["groups"].items():
            gap = st.get("gap_pct_vs_reference")
            gap_s = "" if gap is None else f"gap {gap:+.1f}%"
            note = " FLAG" if st.get("flag") else ("" if st.get("interpretable") else " (group too small to interpret)")
            print(f"    {g:<18} n={st['n']:<3} avg CR {st['avg_cr']:.3f}  {gap_s}{note}")
    print(f"  Flags need n >= {MIN_GROUP_SIZE} in both groups and |gap| > {GAP_FLAG_PCT}%."
          " Confirm with a regression controlling for level, tenure and performance.")

    print("\n[ EMPLOYEE DETAIL ]")
    for fn in sorted({e["function"] for e in res["employees"]}):
        print(f"\n  -- {fn} --")
        for a in sorted((e for e in res["employees"] if e["function"] == fn), key=lambda x: -x["base"]):
            cr = f"{a['compa_ratio']:.2f}" if a["compa_ratio"] is not None else "n/a"
            sev = ", ".join(f["severity"] for f in a["flags"] if f["severity"] in ("CRITICAL", "HIGH", "MEDIUM")) or "OK"
            print(f"  {a['name'][:16]:<16} {a['role'][:26]:<26} {a['level']:<4} {fmt(a['base'], cur):>14} CR {cr:>5}  {sev}")
            for f in a["flags"]:
                if f["severity"] in ("CRITICAL", "HIGH"):
                    print(f"  {'':<16}   -> [{f['severity']}] {f['message']}")

    print("\n[ ACTION ITEMS ]")
    for sev, when in (("CRITICAL", "this review cycle"), ("HIGH", "within 30 days"), ("MEDIUM", "next comp cycle")):
        items = [(a["name"], f["message"]) for a in res["employees"] for f in a["flags"] if f["severity"] == sev]
        if items:
            print(f"  {sev}: address {when}")
            for name, msg in items[:10]:
                print(f"    - {name}: {msg}")
            if len(items) > 10:
                print(f"    ... and {len(items) - 10} more")

    rem = res["remediation"]
    print("\n[ REMEDIATION COST ]")
    for key, label in (("to_band_min", "Raise below-minimum pay to band minimum"),
                       ("to_compa_ratio_0_90", "Raise compa-ratio < 0.90 to 0.90")):
        r = rem[key]
        pct = f"{r['pct_of_payroll']}% of payroll" if r["pct_of_payroll"] is not None else ""
        print(f"  {label}: {fmt(r['cost'], cur)} for {r['employees']} employees  {pct}")
    print(f"  {rem['note']}")
    print("=" * width)


def export_csv(res):
    out = io.StringIO()
    w = csv.writer(out)
    keys = ["id", "name", "role", "level", "function", "zone", "base", "bonus_target", "equity_annual", "benefits",
            "total_comp", "compa_ratio", "band_position", "vs_market_p50_pct", "performance", "tenure_years",
            "last_raise_months"]
    w.writerow(keys + ["flags"])
    for a in res["employees"]:
        w.writerow([a[k] for k in keys] + ["; ".join(f"{f['severity']}: {f['message']}" for f in a["flags"])])
    return out.getvalue()


# ---------------------------------------------------------------------------
# Sample and loading
# ---------------------------------------------------------------------------

def build_sample_roster():
    r = CompRoster(company="Acme (sample)", as_of_date=date.today().isoformat(), funding_stage="Series A",
                   comp_philosophy_target="P50", currency="USD")
    B = BandDefinition
    r.bands = [
        B("L2", "Engineering", 115_000, 132_000, 155_000, 110_000, 132_000, 155_000, "Zone1"),
        B("L3", "Engineering", 148_000, 170_000, 198_000, 145_000, 170_000, 198_000, "Zone1"),
        B("L4", "Engineering", 185_000, 215_000, 248_000, 182_000, 215_000, 250_000, "Zone1"),
        B("M1", "Engineering", 170_000, 195_000, 225_000, 168_000, 195_000, 225_000, "Zone1"),
        B("L2", "Engineering", 95_000, 108_000, 125_000, 92_000, 108_000, 126_000, "Zone2"),
        B("L3", "Engineering", 122_000, 140_000, 162_000, 120_000, 140_000, 162_000, "Zone2"),
        B("L2", "Sales", 80_000, 92_000, 108_000, 78_000, 92_000, 108_000, "Zone1"),
        B("L3", "Sales", 95_000, 110_000, 128_000, 93_000, 110_000, 128_000, "Zone1"),
        B("M1", "Sales", 130_000, 150_000, 172_000, 128_000, 150_000, 172_000, "Zone1"),
        B("L2", "Product", 125_000, 145_000, 168_000, 123_000, 145_000, 168_000, "Zone1"),
        B("L3", "Product", 155_000, 178_000, 205_000, 153_000, 178_000, 205_000, "Zone1"),
        B("L2", "G&A", 85_000, 98_000, 115_000, 83_000, 98_000, 115_000, "Zone1"),
        B("L3", "G&A", 110_000, 128_000, 148_000, 108_000, 128_000, 148_000, "Zone1"),
    ]
    E = Employee
    r.employees = [
        E("E01", "Senior Engineer (Backend)", "L3", "Engineering", 168_000, "Zone1", "Employee 01", 0.0, 40_000, 1.50, 6.80, 2.5, 18_000, "M", "Group A", 2.5, 4, 14, None),
        E("E02", "Senior Engineer (Frontend)", "L3", "Engineering", 152_000, "Zone1", "Employee 02", 0.0, 30_000, 2.20, 6.80, 0.5, 18_000, "F", "Group A", 3.8, 5, 11, 30),
        E("E03", "Engineer II (Backend)", "L2", "Engineering", 110_000, "Zone1", "Employee 03", 0.0, 15_000, 2.50, 6.80, 3.0, 15_000, "M", "Group B", 1.2, 3, 12, None),
        E("E04", "Staff Engineer", "L4", "Engineering", 222_000, "Zone1", "Employee 04", 0.0, 60_000, 0.80, 6.80, 2.0, 18_000, "F", "Group A", 4.2, 5, 8, 8),
        E("E05", "Engineer II (Platform)", "L2", "Engineering", 88_000, "Zone2", "Employee 05", 0.0, 12_000, 3.00, 6.80, 2.5, 14_000, "M", "Group C", 1.8, 4, 22, None),
        E("E06", "Engineering Manager", "M1", "Engineering", 192_000, "Zone1", "Employee 06", 0.10, 35_000, 1.20, 6.80, 1.8, 18_000, "F", "Group A", 2.8, 4, 9, 9),
        E("S01", "Account Executive (Mid-Market)", "L3", "Sales", 105_000, "Zone1", "Employee 07", 0.50, 8_000, 3.50, 6.80, 2.0, 15_000, "M", "Group A", 1.5, 3, 15, None),
        E("S02", "Account Executive (Mid-Market)", "L3", "Sales", 98_000, "Zone1", "Employee 08", 0.50, 6_000, 3.50, 6.80, 2.5, 15_000, "F", "Group B", 1.0, 4, 12, None),
        E("S03", "Sales Manager", "M1", "Sales", 155_000, "Zone1", "Employee 09", 0.20, 20_000, 2.00, 6.80, 1.5, 16_000, "NB", "Group D", 2.2, 3, 10, 10),
        E("P01", "Senior Product Manager", "L3", "Product", 176_000, "Zone1", "Employee 10", 0.10, 22_000, 1.80, 6.80, 2.0, 17_000, "F", "Group A", 2.0, 4, 12, 12),
        E("G01", "Finance Manager", "L3", "G&A", 125_000, "Zone1", "Employee 11", 0.10, 10_000, 2.80, 6.80, 3.0, 16_000, "M", "Group D", 1.5, 3, 15, None),
        E("G02", "People Operations Specialist", "L2", "G&A", 82_000, "Zone1", "Employee 12", 0.08, 5_000, 4.00, 6.80, 3.5, 14_000, "F", "Undisclosed", 0.8, 3, 8, None),
    ]
    return r


def load_roster(path):
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    allowed = {f.name for f in fields(CompRoster)}
    unknown = set(raw) - allowed
    if unknown:
        raise ValueError(f"unknown roster fields: {sorted(unknown)}")
    emp_keys = {f.name for f in fields(Employee)}
    band_keys = {f.name for f in fields(BandDefinition)}
    employees, bands = [], []
    for i, e in enumerate(raw.get("employees", [])):
        bad = set(e) - emp_keys
        if bad:
            raise ValueError(f"employee {i}: unknown fields {sorted(bad)}")
        employees.append(Employee(**e))
    for i, b in enumerate(raw.get("bands", [])):
        bad = set(b) - band_keys
        if bad:
            raise ValueError(f"band {i}: unknown fields {sorted(bad)}")
        bands.append(BandDefinition(**b))
    roster = CompRoster(**{k: v for k, v in raw.items() if k not in ("employees", "bands")})
    roster.employees, roster.bands = employees, bands
    return roster


def main(argv=None):
    p = argparse.ArgumentParser(description="Compensation benchmarker: bands, compa-ratio, pay equity screen.")
    p.add_argument("--config", help="JSON roster file with bands and employees (see --export-template)")
    p.add_argument("--currency", help="override the currency label, e.g. EUR")
    p.add_argument("--json", action="store_true", help="print the full result as JSON")
    p.add_argument("--export-csv", action="store_true", help="print per-employee analysis as CSV")
    p.add_argument("--export-template", action="store_true", help="print the sample roster as a JSON template")
    a = p.parse_args(argv)
    try:
        roster = load_roster(a.config) if a.config else build_sample_roster()
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if a.currency:
        roster.currency = a.currency
    if a.export_template:
        print(json.dumps(asdict(roster), indent=2))
        return 0
    res = build_result(roster)
    if a.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    elif a.export_csv:
        print(export_csv(res), end="")
    else:
        print_report(res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
