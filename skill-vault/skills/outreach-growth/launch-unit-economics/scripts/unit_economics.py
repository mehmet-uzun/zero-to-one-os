#!/usr/bin/env python3
"""Launch unit economics for a product or service before money is spent.

Standard library only, no network. Reads one input JSON (see assets/example.tr.json
and assets/example.us.json) and returns the launch-unit-economics/1 schema:
what one unit earns after tax and variable cost, break-even units a day, a
12-month ramp with fixed costs, year 1 result after the startup spend, the cash
needed before it pays for itself, the payback month, a sensitivity table and red
flags. Every number comes from the input; missing or contradictory input is
refused with exit code 2, never guessed.

    python3 unit_economics.py inputs.json                 # numbers.md to stdout
    python3 unit_economics.py inputs.json --json          # numbers.json to stdout
    python3 unit_economics.py inputs.json --out-dir founder/acme
    python3 unit_economics.py inputs.json --json --price 108 --volume 0.8

Input fields:

    business, unit          names for the report
    currency                TRY, USD or auto (auto: market TR gives TRY, else USD)
    market                  country code: TR, US, GB, DE ...
    segment                 B2C (default) or B2B
    tax                     optional override {kind, rate, price_includes_tax, as_of, note}
    fx                      {"USD_TRY": 41.5, "as_of": "YYYY-MM-DD", "source": ""}
                            required when any cost line has another currency
    price                   price per unit as the customer sees it (tax per tax object)
    skus                    instead of price: [{name, price, mix, variable: [...]}],
                            mix weights are normalised; top-level variable is shared
    variable                [{label, cost, currency?, cost_includes_tax?, tax_rate?, source}]
                            cost of ONE unit, excluding recoverable KDV/VAT unless
                            cost_includes_tax is true
    fixed_monthly, startup  [{label, cost, currency?, source}]
    days_per_month          number or 12 numbers (selling days in each month)
    capacity_per_day        optional hard limit; months above it are capped
    plan_per_day            steady volume; or
    ramp_per_day            12 numbers, units a day in each month of year 1
    source labels           measured, quote, comparable, estimate (see
                            references/provenance-ladder.md)
"""

import argparse
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import money  # noqa: E402

SCHEMA = "launch-unit-economics/1"
PROVENANCE = ("measured", "quote", "comparable", "estimate")
RECOVERABLE = ("KDV", "VAT")
IMPLAUSIBLE_MARGIN = 0.95  # above this, a missing cost line or a unit error is likelier than a real figure
TAX_LABEL = {"KDV": "KDV", "VAT": "VAT", "sales_tax": "sales tax", "none": "tax"}


class NumbersError(Exception):
    """Input the tool refuses to guess about."""


def _r2(v):
    return round(float(v), 2)


def _r4(v):
    return round(float(v), 4)


def _number(value, where, positive=False):
    if isinstance(value, bool):
        raise NumbersError("%s is not a number: %r" % (where, value))
    try:
        v = float(value)
    except (TypeError, ValueError):
        raise NumbersError("%s is not a number: %r" % (where, value))
    if v != v or v in (float("inf"), float("-inf")):
        raise NumbersError("%s is not a finite number" % where)
    if positive and v <= 0:
        raise NumbersError("%s must be above zero (got %r)" % (where, value))
    if v < 0:
        raise NumbersError("%s cannot be negative (got %r)" % (where, value))
    return v


class _Ctx(object):
    def __init__(self, currency, tax, fx, fx_shock):
        self.currency = currency
        self.tax = tax
        self.fx = fx
        self.fx_shock = fx_shock
        self.mixed = False
        self.labels = {k: 0 for k in PROVENANCE}
        self.unlabelled = []
        self.not_deducted = []


def _items(items, field, ctx, factor=1.0):
    """Sum cost lines in the sale currency. Returns (total, [(label, amount)])."""
    if items is None:
        return 0.0, []
    if not isinstance(items, list):
        raise NumbersError("%s must be a list of {label, cost}" % field)
    total = 0.0
    lines = []
    for i, it in enumerate(items):
        where = "%s[%d]" % (field, i)
        if not isinstance(it, dict) or "cost" not in it:
            raise NumbersError("%s needs a 'cost'" % where)
        label = str(it.get("label") or where)
        cost = _number(it["cost"], where + ".cost")
        src = it.get("source")
        if src is None or src == "":
            ctx.unlabelled.append(label)
        elif src not in PROVENANCE:
            raise NumbersError("%s.source must be one of %s (got %r)" % (where, ", ".join(PROVENANCE), src))
        else:
            ctx.labels[src] += 1
        if it.get("cost_includes_tax"):
            if ctx.tax["kind"] in RECOVERABLE:
                rate = _number(it.get("tax_rate", ctx.tax["rate"]), where + ".tax_rate")
                if rate > 1:
                    raise NumbersError("%s.tax_rate must be between 0 and 1" % where)
                cost = cost / (1.0 + rate)
            else:
                ctx.not_deducted.append(label)
        cur = it.get("currency") or ctx.currency
        try:
            cur = money.resolve_currency(cur)
            if cur != ctx.currency:
                ctx.mixed = True
                cost = money.convert(cost, cur, ctx.currency, ctx.fx) * ctx.fx_shock
        except money.MoneyError as e:
            raise NumbersError("%s: %s" % (where, e))
        cost *= factor
        total += cost
        lines.append((label, cost))
    return total, lines


def _days(spec):
    raw = spec.get("days_per_month", 30)
    vals = raw if isinstance(raw, list) else [raw] * 12
    if len(vals) != 12:
        raise NumbersError("days_per_month needs one number or 12 numbers (got %d)" % len(vals))
    out = []
    for i, d in enumerate(vals):
        v = _number(d, "days_per_month[%d]" % i, positive=True)
        if v > 31:
            raise NumbersError("days_per_month[%d] is above 31 (got %r)" % (i, d))
        out.append(v)
    return raw if isinstance(raw, list) else _number(raw, "days_per_month"), out


def _ramp(spec, volume_factor):
    if "plan_per_day" not in spec and "ramp_per_day" not in spec:
        raise NumbersError("give 'plan_per_day' or 'ramp_per_day' (12 numbers)")
    plan = None
    if "plan_per_day" in spec:
        plan = _number(spec["plan_per_day"], "plan_per_day")
    ramp = spec.get("ramp_per_day")
    if ramp is None:
        ramp = [plan] * 12
    else:
        if not isinstance(ramp, list) or len(ramp) != 12:
            raise NumbersError("ramp_per_day needs 12 numbers, one per month (got %s)"
                               % (len(ramp) if isinstance(ramp, list) else type(ramp).__name__))
        ramp = [_number(v, "ramp_per_day[%d]" % i) for i, v in enumerate(ramp)]
    if plan is None:
        plan = ramp[-1]
    return plan * volume_factor, [v * volume_factor for v in ramp]


def _context(spec):
    if not isinstance(spec, dict):
        raise NumbersError("input must be a JSON object")
    market = spec.get("market")
    try:
        currency = money.resolve_currency(spec.get("currency", "auto"), market)
        tax = money.resolve_tax(spec.get("tax"), currency, market, spec.get("segment", "B2C"))
    except money.MoneyError as e:
        raise NumbersError(str(e))
    fx = spec.get("fx")
    if fx is not None and not isinstance(fx, dict):
        raise NumbersError("fx must be an object like {\"USD_TRY\": 41.5, \"as_of\": \"YYYY-MM-DD\"}")
    return currency, tax, fx


def _sale(spec, ctx, price_factor, cost_factor):
    """Blended gross price as entered and blended variable cost per unit."""
    shared_var, shared_lines = _items(spec.get("variable"), "variable", ctx, cost_factor)
    skus = spec.get("skus")
    if skus is None:
        if "price" not in spec:
            raise NumbersError("'price' is missing (or give 'skus')")
        price = _number(spec["price"], "price", positive=True)
        return price * price_factor, shared_var, shared_lines, []
    if "price" in spec:
        raise NumbersError("give either 'price' or 'skus', not both")
    if not isinstance(skus, list) or not skus:
        raise NumbersError("skus must be a non-empty list")
    weights = []
    for i, s in enumerate(skus):
        if not isinstance(s, dict):
            raise NumbersError("skus[%d] must be an object" % i)
        weights.append(_number(s.get("mix"), "skus[%d].mix" % i, positive=True))
    wsum = sum(weights)
    price = 0.0
    var = shared_var
    breakdown = []
    for i, s in enumerate(skus):
        w = weights[i] / wsum
        p = _number(s.get("price"), "skus[%d].price" % i, positive=True) * price_factor
        v, _ = _items(s.get("variable"), "skus[%d].variable" % i, ctx, cost_factor)
        price += w * p
        var += w * v
        breakdown.append({"name": str(s.get("name") or "sku %d" % (i + 1)), "share": w,
                          "price": p, "variable": v + shared_var})
    return price, var, shared_lines, breakdown


def analyse(spec, price_factor=1.0, volume_factor=1.0, cost_factor=1.0, fx_shock=1.0):
    """Return (result without sensitivity, detail for the report). Pure."""
    currency, tax, fx = _context(spec)
    ctx = _Ctx(currency, tax, fx, fx_shock)
    gross_in, var, var_lines, skus = _sale(spec, ctx, price_factor, cost_factor)
    fixed, fixed_lines = _items(spec.get("fixed_monthly"), "fixed_monthly", ctx)
    startup, startup_lines = _items(spec.get("startup"), "startup", ctx)
    days_out, days = _days(spec)
    plan, ramp = _ramp(spec, volume_factor)
    cap = spec.get("capacity_per_day")
    if cap is not None:
        cap = _number(cap, "capacity_per_day", positive=True)

    net = money.net_from_price(gross_in, tax)
    gross = money.gross_from_net(net, tax)
    tax_unit = gross - net
    contribution = net - var
    margin = contribution / net
    avg_days = sum(days) / 12.0
    break_even = fixed / (contribution * avg_days) if contribution > 0 else None

    monthly = []
    cumulative = -startup
    payback = None
    capped = False
    year_units = 0.0
    for i in range(12):
        per_day = ramp[i]
        if cap is not None and per_day > cap:
            per_day = cap
            capped = True
        units = per_day * days[i]
        year_units += units
        contrib_m = units * contribution
        profit = contrib_m - fixed
        cumulative += profit
        if payback is None and cumulative >= 0:
            payback = i + 1
        monthly.append({"month": i + 1, "units": _r2(units), "revenue_net": _r2(units * net),
                        "contribution": _r2(contrib_m), "fixed": _r2(fixed),
                        "profit": _r2(profit), "cumulative": _r2(cumulative)})
    year1_profit = sum(m["profit"] for m in monthly)
    lowest = min([-startup] + [m["cumulative"] for m in monthly])

    flags = []
    if contribution <= 0:
        flags.append("Each unit loses money before fixed costs: net price %s is not above variable cost %s."
                     % (money.fmt(net, currency), money.fmt(var, currency)))
    if margin > IMPLAUSIBLE_MARGIN:
        flags.append("Contribution margin %.0f%% is implausible for a launch: a cost line or the unit is probably missing."
                     % (margin * 100))
    if cap is not None and break_even is not None and break_even > cap:
        flags.append("Break-even needs %.1f units a day but capacity is %g." % (break_even, cap))
    if capped:
        flags.append("The volume plan (up to %g a day) is above capacity (%g); those months are capped at capacity."
                     % (max(ramp), cap))
    if year1_profit < 0:
        flags.append("Year 1 loses money on operations (%s)." % money.fmt(year1_profit, currency, 0))
    if payback is None:
        flags.append("The startup spend is not earned back within 12 months.")
    if ctx.unlabelled:
        flags.append("%d inputs have no source label (measured, quote, comparable, estimate): %s."
                     % (len(ctx.unlabelled), ", ".join(ctx.unlabelled)))
    labelled = sum(ctx.labels.values())
    if labelled and ctx.labels["estimate"] * 2 > labelled + len(ctx.unlabelled):
        flags.append("%d of %d inputs are estimates; get quotes or measurements before spending."
                     % (ctx.labels["estimate"], labelled + len(ctx.unlabelled)))
    if ctx.mixed and not (fx or {}).get("as_of"):
        flags.append("fx has no as_of date; record when the rate was taken.")
    if tax["kind"] == "KDV" and round(tax["rate"], 4) not in KDV_RATES_ROUNDED:
        flags.append("KDV rate %g%% is not one of 20%%, 10%%, 1%%: confirm it." % (tax["rate"] * 100))
    if ctx.not_deducted:
        flags.append("Input tax on %s is not deducted under %s; cost kept as entered."
                     % (", ".join(ctx.not_deducted), TAX_LABEL[tax["kind"]]))

    result = {
        "schema": SCHEMA,
        "currency": currency,
        "tax": tax,
        "fx": copy.deepcopy(fx) if fx is not None else None,
        "unit": {"gross_price": _r2(gross), "net_price": _r2(net), "variable_cost": _r2(var),
                 "contribution": _r2(contribution), "margin": _r4(margin), "tax_collected": _r2(tax_unit)},
        "fixed_monthly": _r2(fixed),
        "startup_cost": _r2(startup),
        "break_even_units_per_day": None if break_even is None else _r4(break_even),
        "days_per_month": copy.deepcopy(days_out),
        "monthly": monthly,
        "year1_profit": _r2(year1_profit),
        "year1_after_startup": _r2(year1_profit - startup),
        "cash_needed": _r2(-lowest),
        "payback_months": payback,
        "red_flags": flags,
        "inputs": copy.deepcopy(spec),
    }
    detail = {"var_lines": var_lines, "fixed_lines": fixed_lines, "startup_lines": startup_lines,
              "skus": skus, "mixed": ctx.mixed, "labels": dict(ctx.labels),
              "unlabelled": list(ctx.unlabelled), "year_units": year_units, "plan": plan,
              "capacity": cap, "unit_name": str(spec.get("unit") or "unit"),
              "business": str(spec.get("business") or "")}
    return result, detail


KDV_RATES_ROUNDED = tuple(round(r, 4) for r in money.KDV_RATES)


def sensitivity(spec, mixed):
    cases = [("base", {}), ("price -10%", {"price_factor": 0.9}), ("volume -20%", {"volume_factor": 0.8}),
             ("variable cost +15%", {"cost_factor": 1.15})]
    if mixed:
        cases.append(("fx +15%", {"fx_shock": 1.15}))
    rows = []
    for name, kw in cases:
        r, _ = analyse(spec, **kw)
        rows.append({"case": name, "year1_after_startup": r["year1_after_startup"]})
    return rows


ORDER = ("schema", "currency", "tax", "fx", "unit", "fixed_monthly", "startup_cost",
         "break_even_units_per_day", "days_per_month", "monthly", "year1_profit",
         "year1_after_startup", "cash_needed", "payback_months", "sensitivity", "red_flags", "inputs")


def build(spec):
    """Full numbers.json dict in contract order."""
    r, d = analyse(spec)
    r["sensitivity"] = sensitivity(spec, d["mixed"])
    if r["year1_after_startup"] >= 0:
        weak = [row["case"] for row in r["sensitivity"] if row["year1_after_startup"] < 0]
        if weak:
            r["red_flags"].append("Year 1 after startup turns negative under %s: the plan has little room."
                                  % ", ".join(weak))
    return {k: r[k] for k in ORDER}


def report(result):
    """numbers.md for people. Recomputes the detail from result['inputs']."""
    _, d = analyse(result["inputs"])
    cur = result["currency"]
    tax = result["tax"]
    tl = TAX_LABEL[tax["kind"]]
    u = result["unit"]
    unit = d["unit_name"]

    def m(v, dec=2):
        return money.fmt(v, cur, dec)

    L = ["# Launch unit economics: %s" % (d["business"] or "the business"), ""]
    L.append("Currency: %s. Every number comes from the input file; nothing is looked up or guessed. "
             "Estimates and simulated results are not customer evidence." % cur)
    L += ["", "## Tax", "", "| item | value |", "| --- | --- |"]
    L.append("| Kind | %s |" % tl)
    L.append("| Rate | %g%% |" % (tax["rate"] * 100))
    L.append("| Price includes %s | %s |" % (tl, "yes" if tax["price_includes_tax"] else "no"))
    L.append("| As of | %s |" % tax.get("as_of", ""))
    L.append("| Note | %s |" % tax.get("note", ""))
    if result["fx"]:
        fx = result["fx"]
        rates = ", ".join("%s %s" % (k, v) for k, v in fx.items() if k not in ("as_of", "source"))
        L += ["", "FX: %s (as of %s, source: %s)." % (rates, fx.get("as_of", "not given"), fx.get("source", "not given"))]
    L += ["", "## One %s" % unit, "", "| line | per %s |" % unit, "| --- | ---: |"]
    L.append("| Price paid by the customer (incl. %s) | %s |" % (tl, m(u["gross_price"])))
    L.append("| %s collected (not revenue) | %s%s |" % (tl[0].upper() + tl[1:], "-" if u["tax_collected"] > 0 else "",
                                                         m(u["tax_collected"])))
    L.append("| Net price | %s |" % m(u["net_price"]))
    if d["skus"]:
        L.append("| Blended variable cost (SKU mix below) | -%s |" % m(u["variable_cost"]))
    else:
        for label, amount in d["var_lines"]:
            L.append("| %s | -%s |" % (label, m(amount)))
    L.append("| **Contribution** | **%s** (%.0f%% of net) |" % (m(u["contribution"]), u["margin"] * 100))
    if d["skus"]:
        L += ["", "| SKU | share | price as entered | variable |", "| --- | ---: | ---: | ---: |"]
        for s in d["skus"]:
            L.append("| %s | %.0f%% | %s | %s |" % (s["name"], s["share"] * 100, m(s["price"]), m(s["variable"])))
    L += ["", "## Fixed and startup", ""]
    L.append("- Fixed costs: %s a month (%s)." % (m(result["fixed_monthly"], 0), ", ".join(
        "%s %s" % (lb, m(a, 0)) for lb, a in d["fixed_lines"]) or "none given"))
    L.append("- Startup spend: %s (%s)." % (m(result["startup_cost"], 0), ", ".join(
        "%s %s" % (lb, m(a, 0)) for lb, a in d["startup_lines"]) or "none given"))
    be = result["break_even_units_per_day"]
    L.append("- **Break-even: %s %ss a day.**" % ("never (each unit loses money)" if be is None else "%.1f" % be, unit))
    if d["capacity"] is not None:
        L.append("- Capacity: %g a day." % d["capacity"])
    L += ["", "## Year 1, month by month", "",
          "| month | units | revenue (net) | contribution | fixed | profit | cumulative after startup |",
          "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for row in result["monthly"]:
        L.append("| %d | %s | %s | %s | %s | %s | %s |" % (
            row["month"], _count(row["units"], cur), m(row["revenue_net"], 0), m(row["contribution"], 0),
            m(row["fixed"], 0), m(row["profit"], 0), m(row["cumulative"], 0)))
    L += [""]
    L.append("- **Year 1 operating profit: %s.**" % m(result["year1_profit"], 0))
    L.append("- After the %s startup spend: %s." % (m(result["startup_cost"], 0), m(result["year1_after_startup"], 0)))
    pb = result["payback_months"]
    L.append("- Startup spend earned back: %s." % ("month %d" % pb if pb else "not within 12 months"))
    L.append("- Cash needed before it pays for itself: **%s**." % m(result["cash_needed"], 0))
    L.append("- %s collected in year 1 (passed to the tax office, not revenue): %s."
             % (tl[0].upper() + tl[1:], m(d["year_units"] * u["tax_collected"], 0)))
    L += ["", "## Sensitivity", "", "| case | year 1 after startup |", "| --- | ---: |"]
    for row in result["sensitivity"]:
        L.append("| %s | %s |" % (row["case"], m(row["year1_after_startup"], 0)))
    L += ["", "## Sources", ""]
    L.append("- Input labels: %s." % ", ".join("%s %d" % (k, d["labels"][k]) for k in PROVENANCE))
    if d["unlabelled"]:
        L.append("- No label: %s." % ", ".join(d["unlabelled"]))
    L += ["", "## Red flags", ""]
    if result["red_flags"]:
        L += ["- %s" % f for f in result["red_flags"]]
    else:
        L.append("None in these numbers. They are only as good as the inputs: check each cost against a quote.")
    L += ["", "Not financial, tax or legal advice. An accountant should confirm the tax rate and treatment before money moves."]
    return "\n".join(L) + "\n"


def _count(v, currency):
    body = "{:,.0f}".format(v)
    return body.replace(",", ".") if currency == "TRY" else body


def load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        raise NumbersError("no such file: %s" % path)
    except (OSError, ValueError) as e:
        raise NumbersError("%s could not be read as JSON: %s" % (path, e))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Launch unit economics (launch-unit-economics/1). Exit 2 on bad input.")
    ap.add_argument("inputs", help="input JSON (see assets/example.tr.json)")
    ap.add_argument("--json", action="store_true", help="print numbers.json to stdout")
    ap.add_argument("--out-dir", help="write numbers.json and numbers.md here")
    ap.add_argument("--force", action="store_true", help="overwrite existing numbers.json and numbers.md")
    ap.add_argument("--price", type=float, help="what-if: replace the price (as the customer sees it)")
    ap.add_argument("--volume", type=float, help="what-if: multiply every volume (0.8 = 20%% fewer)")
    args = ap.parse_args(argv)
    try:
        spec = load(args.inputs)
        if not isinstance(spec, dict):
            raise NumbersError("input must be a JSON object")
        if args.price is not None:
            if isinstance(spec, dict) and "skus" in spec:
                raise NumbersError("--price cannot be used with skus; edit the SKU prices")
            spec = dict(spec, price=args.price)
        if args.volume is not None:
            v = _number(args.volume, "--volume", positive=True)
            spec = dict(spec)
            if "plan_per_day" in spec:
                spec["plan_per_day"] = _number(spec["plan_per_day"], "plan_per_day") * v
            if isinstance(spec.get("ramp_per_day"), list):
                spec["ramp_per_day"] = [_number(x, "ramp_per_day") * v for x in spec["ramp_per_day"]]
        result = build(spec)
        md = report(result)
        if args.out_dir:
            jp = os.path.join(args.out_dir, "numbers.json")
            mp = os.path.join(args.out_dir, "numbers.md")
            if not args.force and (os.path.exists(jp) or os.path.exists(mp)):
                raise NumbersError("%s already has numbers.json or numbers.md; move the old files to _versions/ "
                                   "or pass --force" % args.out_dir)
            os.makedirs(args.out_dir, exist_ok=True)
            with open(jp, "w", encoding="utf-8") as fh:
                json.dump(result, fh, ensure_ascii=False, indent=1)
                fh.write("\n")
            with open(mp, "w", encoding="utf-8") as fh:
                fh.write(md)
    except NumbersError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=1))
    elif args.out_dir:
        print("wrote %s and %s" % (os.path.join(args.out_dir, "numbers.json"), os.path.join(args.out_dir, "numbers.md")))
    else:
        sys.stdout.write(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
