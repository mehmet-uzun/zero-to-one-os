#!/usr/bin/env python3
"""Van Westendorp price sensitivity analysis (stdlib only).

Each respondent gives four prices: too_cheap (quality doubt), bargain, getting_expensive,
too_expensive. Output: PMC, OPP, IDP, PME and the range of acceptable prices (PMC..PME).

  python3 wtp_analyzer.py --input survey.json [--json]     # {"respondents":[{...}]} or a list
  python3 wtp_analyzer.py --csv prices.csv                 # one row per respondent
  python3 wtp_analyzer.py --dir panel/answers              # one JSON per buyer, or panel/ or tally.json
  python3 wtp_analyzer.py --sample

Column and key names: too_cheap, bargain or cheap, getting_expensive or expensive,
too_expensive; panel answer files may prefix them with price_ or nest them under "price".
tally.json (synthetic-buyer-panel/1) holds four parallel lists under "price".
Extra columns are ignored. Missing, non-positive, unreadable or out-of-order answers are
dropped and counted by reason.

  --price X            place a candidate price on the range (below, inside, above)
  --currency TRY|USD   display format (TRY 12.345,67 with the lira sign, USD $12,345.67);
                       a tally currency that differs is refused, nothing is converted
  --variable-cost C    net variable cost per unit (tax excluded); flags prices below it
  --tax-rate R         KDV, VAT or sales tax rate 0-1; --price-includes-tax when the
                       answers are shelf prices with tax inside (TRY B2C)

N under 30 prints a warning (directional only); N of 100+ is preferred. Segment the data
(ideal customer vs others) before trusting a pooled range. Simulated panel answers pick
what to test; they are not customer evidence. Bad input exits with code 2.
"""
import argparse
import csv
import glob
import json
import os
import random
import re
import sys

KEYS = ("too_cheap", "bargain", "getting_expensive", "too_expensive")
ALIASES = {
    "too_cheap": ("too_cheap", "price_too_cheap"),
    "bargain": ("bargain", "cheap", "price_bargain", "price_cheap"),
    "getting_expensive": ("getting_expensive", "expensive", "price_getting_expensive", "price_expensive"),
    "too_expensive": ("too_expensive", "price_too_expensive"),
}
TALLY_KEYS = {"too_cheap": "too_cheap", "bargain": "cheap", "getting_expensive": "expensive",
              "too_expensive": "too_expensive"}
CURRENCIES = ("TRY", "USD")
EPS = 1e-12


class PricingError(Exception):
    pass


def parse_price(v, currency=None):
    """Positive float from a number or a price string, else None."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        x = float(v)
        return x if x > 0 else None
    s = re.sub(r"(?i)us\$|usd|try|tl|[₺$\s]", "", str(v))
    if not s:
        return None
    if "," in s and "." in s:
        dec = "," if s.rfind(",") > s.rfind(".") else "."
        s = s.replace("." if dec == "," else ",", "").replace(",", ".")
    elif "," in s:
        if currency != "TRY" and re.fullmatch(r"\d{1,3}(,\d{3})+", s):
            s = s.replace(",", "")
        else:
            s = s.replace(",", ".")
    elif "." in s and currency == "TRY" and re.fullmatch(r"\d{1,3}(\.\d{3})+", s):
        s = s.replace(".", "")
    try:
        x = float(s)
    except ValueError:
        return None
    return x if x > 0 else None


def fmt_money(v, currency=None):
    if v is None:
        return "n/a"
    sign = "-" if v < 0 else ""
    s = "{:,.2f}".format(abs(v))
    if currency == "TRY":
        return sign + "₺" + s.replace(",", "_").replace(".", ",").replace("_", ".")
    if currency == "USD":
        return sign + "$" + s
    return "%s%.2f" % (sign, abs(v))


def _pick(d, key, currency):
    """Value for a canonical key from a flat or price-nested dict; None when absent."""
    pools = [d]
    if isinstance(d.get("price"), dict):
        pools.append(d["price"])
    for pool in pools:
        for name in ALIASES[key]:
            if name in pool:
                return pool[name]
    return None


def normalize(r, currency=None):
    """Respondent dict with canonical keys (values parsed), or None if unreadable."""
    if not isinstance(r, dict):
        return None
    return {k: parse_price(_pick(r, k, currency), currency) for k in KEYS}


def screen(rs, currency=None):
    """Split respondents into clean rows and drop counts by reason."""
    clean, counts = [], {"total": 0, "missing": 0, "out_of_order": 0, "unreadable": 0}
    for r in rs:
        v = normalize(r, currency) if r is not None else None
        if v is None:
            counts["unreadable"] += 1
        elif any(v[k] is None for k in KEYS):
            counts["missing"] += 1
        elif not (v["too_cheap"] <= v["bargain"] <= v["getting_expensive"] <= v["too_expensive"]):
            counts["out_of_order"] += 1
        else:
            clean.append(v)
            continue
        counts["total"] += 1
    return clean, counts


def read_csv(path, currency=None):
    try:
        with open(path, newline="", encoding="utf-8-sig") as fh:
            reader = csv.DictReader(fh)
            cols = {c.strip().lower() for c in (reader.fieldnames or [])}
            for k in KEYS:
                if not cols & set(ALIASES[k]):
                    raise PricingError("CSV %s has no column for %s (accepted: %s)" % (path, k, ", ".join(ALIASES[k])))
            return [{(c or "").strip().lower(): v for c, v in row.items()} for row in reader]
    except OSError as e:
        raise PricingError("cannot read %s: %s" % (path, e))


def _load_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError, UnicodeDecodeError):
        return None


def read_tally(path):
    d = _load_json(path)
    if not isinstance(d, dict) or not isinstance(d.get("price"), dict):
        raise PricingError("%s is not a panel tally with a price block" % path)
    lists = {k: d["price"].get(TALLY_KEYS[k]) or [] for k in KEYS}
    if not all(isinstance(v, list) for v in lists.values()):
        raise PricingError("%s: price answers must be lists" % path)
    n = max(len(v) for v in lists.values())
    rs = [{k: (lists[k][i] if i < len(lists[k]) else None) for k in KEYS} for i in range(n)]
    cur = d.get("currency")
    return rs, (cur if cur in CURRENCIES else None)


def read_dir(path):
    """Panel answers folder (one JSON per buyer), a panel folder with answers/, or tally.json."""
    if os.path.isfile(path):
        return read_tally(path)
    if not os.path.isdir(path):
        raise PricingError("no such folder or file: %s" % path)
    base = path
    sub = os.path.join(path, "answers")
    if os.path.isdir(sub):
        base = sub
    files = [f for f in sorted(glob.glob(os.path.join(base, "*.json")))
             if not os.path.basename(f).startswith("tally")]
    tally = next((t for t in (os.path.join(path, "tally.json"), os.path.join(base, "tally.json"))
                  if os.path.isfile(t)), None)
    cur = None
    if tally:
        td = _load_json(tally)
        if isinstance(td, dict) and td.get("currency") in CURRENCIES:
            cur = td["currency"]
    if not files:
        if tally:
            return read_tally(tally)
        raise PricingError("no answer files (*.json) or tally.json in %s" % path)
    return [_load_json(f) for f in files], cur


def panel_meta(dir_path):
    """Currency and tax of the panel a --dir points into: plan.json or tally.json in the folder, its answers/ or
    its parent. Returns (currency, tax, source_file); tax is None when no plan records it."""
    if not dir_path:
        return None, None, None
    start = os.path.dirname(dir_path) if os.path.isfile(dir_path) else dir_path
    seen = []
    for d in (start, os.path.dirname(os.path.normpath(start))):
        for name in ("plan.json", "tally.json"):
            f = os.path.join(d, name)
            if f in seen or not os.path.isfile(f):
                continue
            seen.append(f)
            data = _load_json(f)
            if not isinstance(data, dict):
                continue
            cur = data.get("currency") if data.get("currency") in CURRENCIES else None
            tax = data.get("tax") if isinstance(data.get("tax"), dict) else None
            if cur or tax:
                return cur, tax, f
    return None, None, None


def load_source(input_path=None, csv_path=None, dir_path=None, currency=None):
    """Return (respondents, source_currency). Refuses a tally currency that differs."""
    if csv_path:
        rs, src = read_csv(csv_path, currency), None
    elif dir_path:
        rs, src = read_dir(dir_path)
    elif input_path:
        d = _load_json(input_path)
        if d is None:
            raise PricingError("cannot read JSON from %s" % input_path)
        rs, src = (d.get("respondents", d) if isinstance(d, dict) else d), None
        if not isinstance(rs, list):
            raise PricingError("%s: expected a list of respondents" % input_path)
    else:
        raise PricingError("provide --input, --csv, --dir or --sample")
    if currency and src and currency != src:
        raise PricingError("panel currency %s differs from --currency %s; no conversion is done" % (src, currency))
    return rs, src


def curves(rs, grid):
    n = len(rs)
    return {
        "too_cheap": [sum(r["too_cheap"] >= p for r in rs) / n for p in grid],
        "bargain": [sum(r["bargain"] >= p for r in rs) / n for p in grid],
        "getting_expensive": [sum(r["getting_expensive"] <= p for r in rs) / n for p in grid],
        "too_expensive": [sum(r["too_expensive"] <= p for r in rs) / n for p in grid],
    }


def cross(grid, a, b):
    """First grid price where curves a and b meet.

    A sign change is interpolated linearly. An exact tie (the difference is 0, also on the
    first or the last grid point) returns the middle of the tied stretch, so two curves
    resting together at 0 across a gap meet in the middle of the gap, not at its edge.
    """
    if not grid:
        return None

    def tie(i):
        j = i
        while j + 1 < len(grid) and abs(a[j + 1] - b[j + 1]) < EPS:
            j += 1
        return (grid[i] + grid[j]) / 2

    prev = a[0] - b[0]
    if abs(prev) < EPS:
        return tie(0)
    for i in range(1, len(grid)):
        d = a[i] - b[i]
        if abs(d) < EPS:
            return tie(i)
        if prev * d < 0:
            t = prev / (prev - d)
            return grid[i - 1] + t * (grid[i] - grid[i - 1])
        prev = d
    return None


def analyze(rs, currency=None):
    warnings = []
    clean, dropped = screen(rs, currency)
    if dropped["total"]:
        warnings.append("%d of %d respondents dropped (missing %d, out of order %d, unreadable %d)" % (
            dropped["total"], len(rs), dropped["missing"], dropped["out_of_order"], dropped["unreadable"]))
    n = len(clean)
    if n == 0:
        return {"n": 0, "dropped": dropped, "warnings": warnings + ["no usable respondents"]}
    if n < 30:
        warnings.append("N=%d is below 30: directional only, treat the range as a hypothesis" % n)
    elif n < 100:
        warnings.append("N=%d is acceptable; N of 100+ is preferred" % n)
    pts = sorted({v[k] for v in clean for k in KEYS})
    grid = []
    for i, p in enumerate(pts):
        grid.append(p)
        if i + 1 < len(pts):
            grid.append((p + pts[i + 1]) / 2)
    c = curves(clean, grid)
    res = {"n": n,
           "pmc": cross(grid, c["too_cheap"], c["getting_expensive"]),
           "opp": cross(grid, c["too_cheap"], c["too_expensive"]),
           "idp": cross(grid, c["bargain"], c["getting_expensive"]),
           "pme": cross(grid, c["bargain"], c["too_expensive"]),
           "dropped": dropped,
           "warnings": warnings}
    res["range_of_acceptable_prices"] = [res["pmc"], res["pme"]]
    return res


def place(res, clean, price):
    """Where a candidate price sits on the range and how many answers object to it."""
    lo, hi = res.get("pmc"), res.get("pme")
    if lo is None or hi is None:
        pos, share = "unknown", None
    elif price < lo:
        pos, share = "below", None
    elif price > hi:
        pos, share = "above", None
    else:
        pos, share = "inside", ((price - lo) / (hi - lo) if hi > lo else 0.0)
    opp, idp = res.get("opp"), res.get("idp")
    zone = opp is not None and idp is not None and min(opp, idp) <= price <= max(opp, idp)
    n = float(len(clean)) or 1.0
    return {"price": price, "position": pos, "range_share": share, "in_optimal_zone": zone,
            "share_too_cheap": sum(r["too_cheap"] >= price for r in clean) / n,
            "share_too_expensive": sum(r["too_expensive"] <= price for r in clean) / n}


def unit(price, variable_cost, tax_rate=0.0, includes_tax=False):
    """Net price, tax collected and contribution for one unit. Tax is not revenue."""
    if not 0 <= tax_rate <= 1:
        raise PricingError("tax rate must be between 0 and 1 (got %s)" % tax_rate)
    if includes_tax:
        gross, net = price, price / (1 + tax_rate)
    else:
        gross, net = price * (1 + tax_rate), price
    contribution = net - variable_cost
    return {"gross": gross, "net": net, "tax_collected": gross - net, "variable_cost": variable_cost,
            "contribution": contribution, "margin": (contribution / net) if net else None,
            "below_variable_cost": net < variable_cost}


def sample(n=50, seed=17):
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        a = max(20.0, rng.gauss(80, 20))
        out.append({"too_cheap": round(max(5.0, a * rng.uniform(.3, .5)), 2), "bargain": round(a * rng.uniform(.6, .85), 2),
                    "getting_expensive": round(a * rng.uniform(.95, 1.15), 2), "too_expensive": round(a * rng.uniform(1.3, 1.8), 2)})
    return out


def build(a):
    if a.sample:
        rs, src = sample(), None
    else:
        rs, src = load_source(a.input, a.csv, a.dir, a.currency)
    pcur, ptax, pfile = panel_meta(a.dir) if a.dir else (None, None, None)
    if a.currency and pcur and a.currency != pcur:
        raise PricingError("--currency %s differs from the panel currency %s (%s)" % (a.currency, pcur, pfile))
    cur = a.currency or src or pcur
    r = analyze(rs, cur)
    if r["n"] == 0:
        raise PricingError("no usable respondents (%s)" % "; ".join(r["warnings"]))
    r["currency"] = cur
    r["notes"], r["flags"] = [], []
    clean = screen(rs, cur)[0]
    if a.price is not None:
        r["candidate"] = place(r, clean, a.price)
    if a.variable_cost is not None:
        rate, includes = a.tax_rate, a.price_includes_tax
        if rate is None and ptax and isinstance(ptax.get("rate"), (int, float)):
            rate, includes = float(ptax["rate"]), bool(ptax.get("price_includes_tax"))
            r["notes"].append("tax from the panel plan.json (%s): %s %s, %s the price; confirm the rate"
                              % (pfile, ptax.get("kind"), rate, "included in" if includes else "added to"))
        elif rate is None and cur == "TRY":
            rate, includes = 0.20, True
            r["notes"].append("tax rate not given: KDV 0.20 included in the shelf price assumed (contract default for "
                              "TRY B2C; reduced rates 0.10 and 0.01 exist). For net B2B prices pass --tax-rate 0. "
                              "Confirm the rate for this product.")
        elif rate is None:
            r["notes"].append("tax rate not given: prices treated as net (tax 0). If the price includes VAT or "
                              "sales tax, pass --tax-rate and --price-includes-tax; confirm the rate")
        elif rate:
            r["notes"].append("tax rate %s %s the price; confirm the rate for this product and market"
                              % (rate, "included in" if includes else "added to"))
        rate = rate or 0.0
        econ = {}
        for label, p in (("price", a.price), ("pmc", r.get("pmc")), ("pme", r.get("pme"))):
            if p is not None:
                econ[label] = unit(p, a.variable_cost, rate, includes)
                if econ[label]["below_variable_cost"]:
                    r["flags"].append("%s %s (net %s) is below variable cost %s: each sale loses %s" % (
                        label.upper() if label != "price" else "candidate price", fmt_money(p, cur),
                        fmt_money(econ[label]["net"], cur), fmt_money(a.variable_cost, cur),
                        fmt_money(-econ[label]["contribution"], cur)))
        r["economics"] = econ
    return r


def text(r):
    cur = r.get("currency")
    m = lambda v: fmt_money(v, cur)
    lines = ["N=%s" % r["n"]]
    for k in ("pmc", "opp", "idp", "pme"):
        lines.append("%s  %s" % (k.upper(), m(r.get(k))))
    lines.append("range of acceptable prices: %s to %s" % tuple(m(x) for x in r["range_of_acceptable_prices"]))
    c = r.get("candidate")
    if c:
        lines.append("candidate %s is %s the range%s; %.0f%% call it too expensive, %.0f%% too cheap" % (
            m(c["price"]), c["position"], " (optimal zone)" if c["in_optimal_zone"] else "",
            100 * c["share_too_expensive"], 100 * c["share_too_cheap"]))
    for label, u in (r.get("economics") or {}).items():
        lines.append("%s: net %s, tax %s, contribution %s per unit" % (
            label, m(u["net"]), m(u["tax_collected"]), m(u["contribution"])))
    for f in r["flags"]:
        lines.append("flag: " + f)
    for w in r["warnings"]:
        lines.append("warning: " + w)
    for note in r["notes"]:
        lines.append("note: " + note)
    lines.append("Test the range in market; do not anchor on one intersection.")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--input", help="JSON survey: a list or {\"respondents\": [...]}")
    src.add_argument("--csv", help="CSV, one row per respondent")
    src.add_argument("--dir", help="panel answers folder, a panel folder with answers/, or tally.json")
    src.add_argument("--sample", action="store_true", help="demo data")
    ap.add_argument("--price", type=float, help="candidate price to place on the range")
    ap.add_argument("--currency", choices=CURRENCIES, help="display currency")
    ap.add_argument("--variable-cost", type=float, help="net variable cost per unit (tax excluded)")
    ap.add_argument("--tax-rate", type=float, help="KDV, VAT or sales tax rate between 0 and 1")
    ap.add_argument("--price-includes-tax", action="store_true", help="answers are shelf prices with tax inside")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if not (a.sample or a.input or a.csv or a.dir):
        ap.error("provide --input, --csv, --dir or --sample")
    try:
        r = build(a)
    except PricingError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    sys.stdout.write(json.dumps(r, indent=2, ensure_ascii=False) + "\n" if a.json else text(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
