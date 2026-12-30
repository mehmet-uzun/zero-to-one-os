#!/usr/bin/env python3
"""max_cac.py - the most a launch campaign can pay to win one customer.

Formula: max CAC = contribution per unit x purchases per buyer.
Contribution is computed from the NET price (tax removed when the price includes it)
minus the variable cost (tax excluded). Tax collected is not revenue.

Examples:
    python3 max_cac.py --contribution 120 --purchases 2.5 --currency TRY
    python3 max_cac.py --price 240 --tax-rate 0.20 --price-includes-tax \
        --variable-cost 80 --purchases 2 --currency TRY --json
    python3 max_cac.py --numbers founder/acme/numbers.json --purchases 1.5 \
        --purchases-source simulated --channel search=60 --channel creators=140

Exit code 2 on invalid input (message on stderr). Standard library only.
"""
import argparse
import math
import json
import sys

SCHEMA = "growth-strategy/max-cac/1"
CURRENCIES = ("TRY", "USD")
SOURCES = ("real", "simulated", "assumed")
LABELS = {
    "real": "from a real test with paying buyers",
    "simulated": "simulated upper bound, not customers; recalibrate after the real test",
    "assumed": "assumption; replace with a real test result",
}


class InputError(Exception):
    pass


def fmt(value, currency):
    """TRY -> ₺12.345,67 ; USD -> $12,345.67"""
    sign = "-" if value < 0 else ""
    s = "{:,.2f}".format(abs(value))
    if currency == "TRY":
        s = s.replace(",", "_").replace(".", ",").replace("_", ".")
        return sign + "₺" + s
    return sign + "$" + s


def _num(name, raw):
    try:
        v = float(raw)
    except (TypeError, ValueError):
        raise InputError("%s must be a number, got %r" % (name, raw))
    if not math.isfinite(v):
        raise InputError("%s must be a finite number, got %r" % (name, raw))
    return v


def load_numbers(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        raise InputError("cannot read numbers file %s: %s" % (path, exc))
    unit = data.get("unit") or {}
    if "contribution" not in unit:
        raise InputError("numbers file has no unit.contribution")
    return data.get("currency"), _num("unit.contribution", unit["contribution"]), unit


def compute(args):
    currency = args.currency
    net_price = None
    tax_collected = None
    given = [args.contribution is not None, args.price is not None, args.numbers is not None]
    if sum(given) != 1:
        raise InputError("give exactly one of --contribution, --price (with --variable-cost) or --numbers")

    if args.numbers is not None:
        file_currency, contribution, unit = load_numbers(args.numbers)
        if currency and file_currency and currency != file_currency:
            raise InputError("currency %s conflicts with numbers file currency %s" % (currency, file_currency))
        currency = currency or file_currency
        if "net_price" in unit:
            net_price = _num("unit.net_price", unit["net_price"])
        if "tax_collected" in unit:
            tax_collected = _num("unit.tax_collected", unit["tax_collected"])
    elif args.price is not None:
        if args.variable_cost is None:
            raise InputError("--price needs --variable-cost (tax excluded)")
        price = _num("--price", args.price)
        rate = _num("--tax-rate", args.tax_rate)
        if not 0.0 <= rate <= 1.0:
            raise InputError("--tax-rate must be between 0 and 1, got %s" % rate)
        if price <= 0:
            raise InputError("--price must be > 0")
        net_price = price / (1 + rate) if args.price_includes_tax else price
        tax_collected = price - net_price if args.price_includes_tax else net_price * rate
        contribution = net_price - _num("--variable-cost", args.variable_cost)
    else:
        contribution = _num("--contribution", args.contribution)

    if currency not in CURRENCIES:
        raise InputError("currency must be TRY or USD (use --currency or a numbers file)")
    if contribution <= 0:
        raise InputError("contribution per unit is %s; no room to pay for acquisition, fix price or cost first"
                         % round(contribution, 2))
    purchases = _num("--purchases", args.purchases)
    if purchases <= 0:
        raise InputError("--purchases (per buyer) must be > 0")

    max_cac = contribution * purchases
    channels = []
    for item in args.channel or []:
        if "=" not in item:
            raise InputError("--channel must look like NAME=CAC, got %r" % item)
        name, raw = item.split("=", 1)
        if not name.strip():
            raise InputError("--channel name is empty in %r" % item)
        cac = _num("--channel " + name, raw)
        if cac < 0:
            raise InputError("--channel %s CAC must be >= 0" % name)
        channels.append({"name": name.strip(), "cac": round(cac, 2),
                         "verdict": "within" if cac <= max_cac else "over",
                         "headroom": round(max_cac - cac, 2)})

    notes = ["max CAC is break-even on the purchases counted; it leaves nothing for fixed costs or profit"]
    if args.purchases_source == "simulated":
        notes.append("purchases per buyer came from a simulated panel: treat as a ceiling, never as customer evidence")
    if args.tax_rate and args.price is not None:
        notes.append("tax rate %s: confirm the current rate before use" % args.tax_rate)

    return {
        "schema": SCHEMA,
        "currency": currency,
        "net_price": None if net_price is None else round(net_price, 2),
        "tax_collected": None if tax_collected is None else round(tax_collected, 2),
        "contribution": round(contribution, 2),
        "purchases_per_buyer": purchases,
        "purchases_source": args.purchases_source,
        "label": LABELS[args.purchases_source],
        "max_cac": round(max_cac, 2),
        "channels": channels,
        "notes": notes,
    }


def render(res):
    c = res["currency"]
    lines = ["Max CAC (%s)" % c,
             "  contribution per unit : %s" % fmt(res["contribution"], c),
             "  purchases per buyer   : %s (%s)" % (res["purchases_per_buyer"], res["label"]),
             "  max CAC               : %s" % fmt(res["max_cac"], c)]
    if res["net_price"] is not None:
        lines.insert(1, "  net price             : %s" % fmt(res["net_price"], c))
    if res["tax_collected"]:
        lines.insert(2, "  tax collected (not revenue): %s" % fmt(res["tax_collected"], c))
    for ch in res["channels"]:
        lines.append("  channel %-14s: CAC %s -> %s (headroom %s)"
                     % (ch["name"], fmt(ch["cac"], c), ch["verdict"].upper(), fmt(ch["headroom"], c)))
    lines += ["  note: " + n for n in res["notes"]]
    return "\n".join(lines)


def parse(argv):
    p = argparse.ArgumentParser(description="Max CAC = contribution per unit x purchases per buyer.")
    p.add_argument("--contribution", help="net contribution per unit (net price minus variable cost)")
    p.add_argument("--price", help="unit price; use --price-includes-tax when tax is inside it")
    p.add_argument("--tax-rate", default="0", help="KDV, VAT or sales tax rate 0-1 (default 0)")
    p.add_argument("--price-includes-tax", action="store_true", help="price is gross (B2C KDV or VAT)")
    p.add_argument("--variable-cost", help="variable cost per unit, tax excluded")
    p.add_argument("--numbers", help="numbers.json from launch-unit-economics (reads unit.contribution, currency)")
    p.add_argument("--purchases", required=True, help="purchases per buyer in the window you count")
    p.add_argument("--purchases-source", choices=SOURCES, default="assumed")
    p.add_argument("--currency", choices=CURRENCIES, help="TRY or USD")
    p.add_argument("--channel", action="append", help="NAME=estimated CAC, repeatable")
    p.add_argument("--json", action="store_true", help="JSON output")
    return p.parse_args(argv)


def main(argv=None):
    args = parse(argv if argv is not None else sys.argv[1:])
    try:
        res = compute(args)
    except InputError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    print(json.dumps(res, ensure_ascii=False, indent=1) if args.json else render(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
