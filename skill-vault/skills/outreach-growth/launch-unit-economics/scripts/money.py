#!/usr/bin/env python3
"""Currency, tax, fx and money formatting for launch unit economics.

Standard library only, no network. This file is the single source of the
currency and tax contract (TRY and USD; KDV, VAT, US sales tax). Other tools
do not import it: they carry their own display flag or read numbers.json.

    python3 money.py tax --currency auto --market TR --segment B2C --json
    python3 money.py fmt 12345.67 TRY
    python3 money.py convert 10 USD TRY --usd-try 41.5

Defaults are starting points, never facts: every tax object carries an
as_of date and a note telling the user to confirm the rate.
"""

import argparse
import json
import sys

SUPPORTED_CURRENCIES = ("TRY", "USD")
TAX_KINDS = ("KDV", "VAT", "sales_tax", "none")
SEGMENTS = ("B2C", "B2B")
# KDV: general 20%, list (II) 10%, list (I) 1%. as_of 2026-10-21, source: GIB
# consolidated KDV rate decree (Decree 7346 from 2023-07-10), see references/tax-currency.md.
KDV_RATES = (0.20, 0.10, 0.01)
KDV_DEFAULT = 0.20
# Date the default table below was written. Rates change: confirm before use.
TAX_DEFAULTS_AS_OF = "2026-10-21"

EU_MARKETS = {
    "AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE",
    "IT", "LV", "LT", "LU", "MT", "NL", "PL", "PT", "RO", "SK", "SI", "ES", "SE",
}
UK_ALIASES = {"UK": "GB", "GB": "GB"}

SYMBOLS = {"TRY": "₺", "USD": "$"}


class MoneyError(ValueError):
    """Bad or missing money input. The caller exits with code 2."""


def norm_market(market):
    if market is None or market == "":
        return None
    m = str(market).strip().upper()
    return UK_ALIASES.get(m, m)


def is_vat_market(market):
    m = norm_market(market)
    return m in EU_MARKETS or m == "GB"


def resolve_currency(currency, market=None):
    """'auto' means TRY for market TR, USD elsewhere."""
    cur = str(currency or "auto").strip().upper()
    if cur == "AUTO":
        m = norm_market(market)
        if m is None:
            raise MoneyError("currency 'auto' needs a market country code (e.g. TR, US, GB)")
        return "TRY" if m == "TR" else "USD"
    if cur not in SUPPORTED_CURRENCIES:
        raise MoneyError("currency must be TRY, USD or auto (got %r)" % currency)
    return cur


def _segment(segment):
    seg = str(segment or "B2C").strip().upper()
    if seg not in SEGMENTS:
        raise MoneyError("segment must be B2C or B2B (got %r)" % segment)
    return seg


def default_tax(currency, market=None, segment="B2C"):
    """Default tax object for a currency, market and segment.

    Returns rate None for EU and UK VAT: the rate must come from the user.
    """
    cur = resolve_currency(currency, market)
    seg = _segment(segment)
    m = norm_market(market)
    base = {"as_of": TAX_DEFAULTS_AS_OF}
    if cur == "TRY":
        base.update(kind="KDV", rate=KDV_DEFAULT, price_includes_tax=(seg == "B2C"),
                    note="Default KDV general rate 20% (reduced 10% and 1% exist). Confirm the rate for this product.")
    elif m == "US":
        base.update(kind="sales_tax", rate=0.0, price_includes_tax=False,
                    note="US sales tax varies by state and city; 0 until the user gives a collected rate. Confirm the rate.")
    elif is_vat_market(m):
        base.update(kind="VAT", rate=None, price_includes_tax=(seg == "B2C"),
                    note="VAT rate comes from the user (country table in references/tax-currency.md). B2B reverse charge is priced net. Confirm the rate.")
    else:
        base.update(kind="none", rate=0.0, price_includes_tax=False,
                    note="No default for this market; tax treated as zero. Confirm local tax rules.")
    return base


def resolve_tax(tax, currency, market=None, segment="B2C"):
    """Merge a user tax object over the defaults and validate it."""
    out = default_tax(currency, market, segment)
    if tax is not None:
        if not isinstance(tax, dict):
            raise MoneyError("tax must be an object")
        for key in ("kind", "rate", "price_includes_tax", "as_of", "note"):
            if key in tax and tax[key] is not None:
                out[key] = tax[key]
    if out["kind"] not in TAX_KINDS:
        raise MoneyError("tax.kind must be one of %s (got %r)" % (", ".join(TAX_KINDS), out["kind"]))
    if out["rate"] is None:
        raise MoneyError("tax.rate is required for %s in market %s (see references/tax-currency.md)"
                         % (out["kind"], norm_market(market)))
    try:
        rate = float(out["rate"])
    except (TypeError, ValueError):
        raise MoneyError("tax.rate is not a number: %r" % out["rate"])
    if not 0.0 <= rate <= 1.0:
        raise MoneyError("tax.rate must be between 0 and 1 (got %r); 20%% is 0.20" % out["rate"])
    out["rate"] = rate
    out["price_includes_tax"] = bool(out["price_includes_tax"])
    if "confirm" not in str(out.get("note", "")).lower():
        out["note"] = (str(out.get("note", "")) + " Confirm the rate.").strip()
    return out


def net_from_price(price, tax):
    """Price the business keeps before tax."""
    p = float(price)
    if tax.get("price_includes_tax"):
        return p / (1.0 + float(tax.get("rate", 0.0)))
    return p


def gross_from_net(net, tax):
    """Price the customer pays including tax."""
    return float(net) * (1.0 + float(tax.get("rate", 0.0)))


def fx_rate(from_cur, to_cur, fx):
    """Units of to_cur per one from_cur."""
    a = resolve_currency(from_cur)
    b = resolve_currency(to_cur)
    if a == b:
        return 1.0
    if not isinstance(fx, dict):
        raise MoneyError("costs in %s but sales in %s: give fx {\"USD_TRY\": rate, \"as_of\": \"YYYY-MM-DD\"}" % (a, b))
    direct = "%s_%s" % (a, b)
    inverse = "%s_%s" % (b, a)
    for key, invert in ((direct, False), (inverse, True)):
        if key in fx:
            try:
                r = float(fx[key])
            except (TypeError, ValueError):
                raise MoneyError("fx.%s is not a number: %r" % (key, fx[key]))
            if r <= 0:
                raise MoneyError("fx.%s must be above zero" % key)
            return 1.0 / r if invert else r
    raise MoneyError("fx has no %s or %s rate" % (direct, inverse))


def convert(amount, from_cur, to_cur, fx):
    return float(amount) * fx_rate(from_cur, to_cur, fx)


def fmt(amount, currency, decimals=2):
    """TRY: 12.345,67 with lira sign; USD: $12,345.67."""
    cur = resolve_currency(currency)
    v = float(amount)
    sign = "-" if round(v, decimals) < 0 else ""
    body = "{:,.{d}f}".format(abs(v), d=decimals)
    if cur == "TRY":
        body = body.replace(",", "\x00").replace(".", ",").replace("\x00", ".")
    return "%s%s%s" % (sign, SYMBOLS[cur], body)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Currency, tax and fx helper for launch unit economics.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("tax", help="show the default tax object")
    t.add_argument("--currency", default="auto")
    t.add_argument("--market")
    t.add_argument("--segment", default="B2C")
    t.add_argument("--rate", type=float, help="override rate (0.20 = 20%%)")
    t.add_argument("--json", action="store_true")
    f = sub.add_parser("fmt", help="format an amount")
    f.add_argument("amount", type=float)
    f.add_argument("currency")
    f.add_argument("--decimals", type=int, default=2)
    c = sub.add_parser("convert", help="convert between TRY and USD")
    c.add_argument("amount", type=float)
    c.add_argument("from_cur")
    c.add_argument("to_cur")
    c.add_argument("--usd-try", type=float, required=True, help="TRY per one USD")
    c.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "tax":
            user = {"rate": args.rate} if args.rate is not None else None
            cur = resolve_currency(args.currency, args.market)
            out = resolve_tax(user, cur, args.market, args.segment)
            if args.json:
                print(json.dumps(out, ensure_ascii=False, indent=1))
            else:
                print("%s %.2f%% (%s), as_of %s. %s" % (
                    out["kind"], out["rate"] * 100,
                    "price includes tax" if out["price_includes_tax"] else "price excludes tax",
                    out["as_of"], out["note"]))
        elif args.cmd == "fmt":
            print(fmt(args.amount, args.currency, args.decimals))
        else:
            v = convert(args.amount, args.from_cur, args.to_cur, {"USD_TRY": args.usd_try})
            if args.json:
                print(json.dumps({"amount": v, "currency": resolve_currency(args.to_cur)}))
            else:
                print(fmt(v, args.to_cur))
    except MoneyError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
