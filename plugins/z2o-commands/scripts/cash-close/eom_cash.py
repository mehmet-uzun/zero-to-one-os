#!/usr/bin/env python3
"""
eom_cash.py - end-of-month cash by the transaction-sum method, with reconciliation gates.

Never walks back from a balance snapshot. For every cash account:
  1. sum ALL transactions (+ any documented pre-history baseline)
  2. the sum must equal the account's current balance to the cent, else STOP (exit 1)
  3. balance at date T = baseline + sum of transactions posted on or before T
Then for the target month, on cash accounts only:
  - inflow, outflow and net by category, internal transfers excluded
  - internal transfers must net to zero across cash accounts
  - actual intramonth low (lowest end-of-day total cash) and its date
  - with --history-dir: the prior month's reported EOM + this month's net change must equal
    this month's EOM (else a past month was restated: STOP), and a month-over-month diff

Credit card and other non-cash accounts are ignored for cash (their autopay debit from a
cash account is the cash outflow; counting card charges too would double-count).

Transactions file: CSV, JSON list or JSONL. Column names are matched case-insensitively:
  date:     date, posted_date, posting_date, transaction_date, booking_date, value_date
  amount:   amount, signed_amount, value   (or debit + credit columns; debit = outflow)
  account:  account, account_id, account_name   (or --account for a single-account file)
  optional: category, kind/type, counterparty, description/memo
A transaction is internal when kind/type/category is internal_transfer or internal, or when
counterparty names one of your own CASH accounts. A card payment is not internal: it is the
cash outflow for the card spend. A plain "transfer" label is not enough (external wires use it).

Accounts file (JSON list):
  [{"id": "operating", "type": "cash", "current_balance": 41234.56, "baseline": 0,
    "currency": "USD", "aliases": ["Checking 1234"]},
   {"id": "card", "type": "credit"}]

Usage:
  python3 eom_cash.py --transactions tx.csv --accounts accounts.json --month 2026-09
      [--decimal-comma] [--history-dir DIR] [--format md|json] [--output FILE]
Exit codes: 0 reconciled, 1 reconciliation failed (do not write the report), 2 input error.

Stdlib only.
"""

from __future__ import annotations

import argparse
import calendar
import csv
import json
import re
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

CENT = 0.005
DATE_KEYS = ["date", "posted_date", "posting_date", "transaction_date", "booking_date", "value_date", "posted"]
AMOUNT_KEYS = ["amount", "signed_amount", "value"]
ACCOUNT_KEYS = ["account", "account_id", "account_name"]
INTERNAL_KINDS = {"internal_transfer", "internaltransfer", "internal"}


class InputError(Exception):
    pass


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(s).strip().lower()).strip("_")


def parse_money(v, decimal_comma: bool) -> float:
    if v is None or v == "":
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip()
    neg = s.startswith("(") and s.endswith(")")
    s = re.sub(r"[^\d,.\-]", "", s)
    if decimal_comma:
        s = s.replace(".", "").replace(",", ".")
    else:
        s = s.replace(",", "")
    if s.count("-") > 1 or s in ("", "-", "."):
        raise InputError(f"cannot parse amount {v!r}")
    x = float(s)
    return -abs(x) if neg else x


def parse_date(v) -> date:
    s = str(v).strip()[:10]
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    raise InputError(f"cannot parse date {v!r}; use YYYY-MM-DD")


def load_rows(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".json":
        rows = json.loads(text)
    elif path.suffix.lower() == ".jsonl":
        rows = [json.loads(line) for line in text.splitlines() if line.strip()]
    else:
        rows = list(csv.DictReader(text.splitlines()))
    return [{norm(k): v for k, v in r.items()} for r in rows]


def pick(row: dict, keys: list[str]):
    for k in keys:
        if k in row and row[k] not in (None, ""):
            return row[k]
    return None


def load_transactions(path: Path, decimal_comma: bool, default_account: str | None) -> list[dict]:
    rows = load_rows(path)
    if not rows:
        raise InputError("no transactions found")
    headers = set(rows[0])
    has_amount = any(k in headers for k in AMOUNT_KEYS)
    has_dc = "debit" in headers and "credit" in headers
    if not any(k in headers for k in DATE_KEYS) or not (has_amount or has_dc):
        raise InputError(f"unrecognized columns {sorted(headers)}; need a date column and amount "
                         "(or debit and credit) columns")
    out = []
    for i, r in enumerate(rows, 1):
        try:
            d = parse_date(pick(r, DATE_KEYS))
            if has_amount and pick(r, AMOUNT_KEYS) is not None:
                amt = parse_money(pick(r, AMOUNT_KEYS), decimal_comma)
            else:
                amt = parse_money(r.get("credit"), decimal_comma) - abs(parse_money(r.get("debit"), decimal_comma))
        except InputError as e:
            raise InputError(f"row {i}: {e}") from None
        acct = pick(r, ACCOUNT_KEYS) or default_account
        if not acct:
            raise InputError(f"row {i}: no account column; pass --account for a single-account file")
        out.append({"date": d, "amount": round(amt, 2), "account": str(acct).strip(),
                    "category": (r.get("category") or "uncategorized").strip() or "uncategorized",
                    "kind": norm(pick(r, ["kind", "type"]) or ""),
                    "counterparty": str(r.get("counterparty") or "").strip(),
                    "description": str(pick(r, ["description", "memo"]) or "")[:80]})
    return out


def resolve_accounts(accounts: list[dict], txs: list[dict]) -> dict[str, dict]:
    by_name = {}
    for a in accounts:
        a.setdefault("type", "cash")
        a.setdefault("baseline", 0.0)
        for name in [a["id"], *a.get("aliases", [])]:
            by_name[str(name).strip().lower()] = a
    unknown = sorted({t["account"] for t in txs if t["account"].lower() not in by_name})
    if unknown:
        raise InputError(f"transactions reference accounts missing from the accounts file: {unknown}")
    for t in txs:
        t["acct"] = by_name[t["account"].lower()]
    return by_name


def is_internal(t: dict, own_names: set[str]) -> bool:
    return (t["kind"] in INTERNAL_KINDS or norm(t["category"]) in INTERNAL_KINDS
            or (t["counterparty"] and t["counterparty"].lower() in own_names))


def month_bounds(month: str) -> tuple[date, date]:
    y, m = map(int, month.split("-"))
    return date(y, m, 1), date(y, m, calendar.monthrange(y, m)[1])


def prev_month(month: str) -> str:
    first, _ = month_bounds(month)
    p = first - timedelta(days=1)
    return f"{p.year:04d}-{p.month:02d}"


def analyze(txs, accounts, month: str) -> dict:
    cash_accts = [a for a in accounts if a["type"] == "cash"]
    own_names = {str(n).lower() for a in cash_accts for n in [a["id"], *a.get("aliases", [])]}
    if not cash_accts:
        raise InputError("no account with type 'cash'")
    currencies = {a.get("currency", "USD") for a in cash_accts}
    if len(currencies) > 1:
        raise InputError(f"cash accounts in several currencies {sorted(currencies)}; convert to the base "
                         "currency first (use the source amount, not the payout amount)")
    cur = currencies.pop()
    first, last = month_bounds(month)
    cash_tx = [t for t in txs if t["acct"]["type"] == "cash"]
    errors, warnings = [], []
    ignored = len(txs) - len(cash_tx)
    if ignored:
        warnings.append(f"{ignored} transaction(s) on non-cash accounts ignored (card autopay from a cash "
                        "account is the cash outflow)")

    recon = []
    for a in cash_accts:
        a_tx = [t for t in cash_tx if t["acct"] is a]
        total = round(a.get("baseline", 0.0) + sum(t["amount"] for t in a_tx), 2)
        bal = a.get("current_balance")
        if bal is None:
            errors.append(f"{a['id']}: current_balance missing; read it from the bank for the same moment "
                          "as the export")
            status = "NO BALANCE"
        elif abs(total - float(bal)) > CENT:
            errors.append(f"{a['id']}: transaction sum {total:,.2f} != current balance {float(bal):,.2f} "
                          f"(gap {float(bal) - total:+,.2f}). Check paging or limits, unknown accounts, a "
                          "pre-history opening deposit, pending vs posted.")
            status = "FAIL"
        else:
            status = "OK"
        latest = max((t["date"] for t in a_tx), default=None)
        recon.append({"account": a["id"], "transactions": len(a_tx), "baseline": a.get("baseline", 0.0),
                      "sum": total, "current_balance": bal, "status": status,
                      "latest": latest.isoformat() if latest else None})
    if max((t["date"] for t in cash_tx), default=first) < last:
        warnings.append(f"data ends before {last}; the month is not closed in this export")

    def balance_at(d: date) -> float:
        return round(sum(a.get("baseline", 0.0) for a in cash_accts)
                     + sum(t["amount"] for t in cash_tx if t["date"] <= d), 2)

    # EOM for the target month and the 3 before it
    eoms, m = [], month
    for _ in range(4):
        _, mlast = month_bounds(m)
        eoms.append({"month": m, "eom": balance_at(mlast)})
        m = prev_month(m)
    eoms.reverse()

    in_month = [t for t in cash_tx if first <= t["date"] <= last]
    internal = [t for t in in_month if is_internal(t, own_names)]
    external = [t for t in in_month if not is_internal(t, own_names)]
    internal_net = round(sum(t["amount"] for t in internal), 2)
    if abs(internal_net) > CENT:
        errors.append(f"internal transfers in {month} net to {internal_net:+,.2f}, not zero: one leg is "
                      "missing or a transfer went to a non-cash account (then it is not internal)")
    # untagged opposite pairs between own cash accounts on the same or next day
    for t in external:
        for u in external:
            if (t is not u and t["acct"] is not u["acct"] and t["amount"] < 0
                    and abs(t["amount"] + u["amount"]) <= CENT and abs((t["date"] - u["date"]).days) <= 1):
                warnings.append(f"possible untagged internal transfer {t['date']} {t['amount']:,.2f} "
                                f"{t['acct']['id']} -> {u['acct']['id']}")
                break
    by_cat: dict[str, dict[str, float]] = defaultdict(lambda: {"in": 0.0, "out": 0.0})
    for t in external:
        by_cat[t["category"]]["in" if t["amount"] > 0 else "out"] += t["amount"]
    inflow = round(sum(t["amount"] for t in external if t["amount"] > 0), 2)
    outflow = round(sum(t["amount"] for t in external if t["amount"] < 0), 2)
    net = round(inflow + outflow, 2)
    eom_now, eom_prev = eoms[-1]["eom"], eoms[-2]["eom"]
    if abs(eom_prev + net - eom_now) > CENT:
        errors.append(f"EOM chain broken: {eom_prev:,.2f} + net {net:+,.2f} != {eom_now:,.2f}")

    low_val, low_day, d = None, None, first
    while d <= last:
        b = balance_at(d)
        if low_val is None or b < low_val:
            low_val, low_day = b, d
        d += timedelta(days=1)
    return {"month": month, "currency": cur, "reconciliation": recon, "eoms": eoms,
            "inflow": inflow, "outflow": outflow, "net": net, "internal_transfers": len(internal),
            "by_category": {k: {"in": round(v["in"], 2), "out": round(v["out"], 2)}
                            for k, v in sorted(by_cat.items())},
            "intramonth_low": low_val, "intramonth_low_date": low_day.isoformat(),
            "eom": eom_now, "errors": errors, "warnings": warnings}


def compare_history(res: dict, hist_dir: Path) -> None:
    prior_file = hist_dir / f"{prev_month(res['month'])}.json"
    res["prior"] = None
    if not prior_file.exists():
        res["warnings"].append(f"no prior summary {prior_file.name}; month-over-month check skipped")
        return
    prior = json.loads(prior_file.read_text())
    res["prior"] = prior
    if abs(prior["eom"] + res["net"] - res["eom"]) > CENT:
        res["errors"].append(f"prior reported EOM {prior['eom']:,.2f} + net {res['net']:+,.2f} != "
                             f"{res['eom']:,.2f}: a past month changed (late-posted transaction or the "
                             "prior report was wrong). Rerun the affected months, do not patch one value.")


def fm(v) -> str:
    return "-" if v is None else f"{v:,.2f}"


def render(res: dict) -> str:
    cur = res["currency"]
    L = [f"# Cash close {res['month']} ({cur})\n"]
    status = "RECONCILED" if not res["errors"] else "NOT RECONCILED: do not write the report"
    L.append(f"**Status:** {status}\n")
    for e in res["errors"]:
        L.append(f"- ERROR: {e}")
    for w in res["warnings"]:
        L.append(f"- warning: {w}")
    L.append("\n## Reconciliation (transaction sum vs current balance)\n")
    L.append("| Account | Transactions | Baseline | Sum | Current balance | Latest | Status |")
    L.append("|---|---:|---:|---:|---:|---|---|")
    for r in res["reconciliation"]:
        L.append(f"| {r['account']} | {r['transactions']} | {fm(r['baseline'])} | {fm(r['sum'])} | "
                 f"{fm(r['current_balance'])} | {r['latest']} | {r['status']} |")
    L.append("\n## End-of-month cash (cash accounts)\n")
    L.append("| Month | EOM |")
    L.append("|---|---:|")
    for e in res["eoms"]:
        L.append(f"| {e['month']} | {fm(e['eom'])} |")
    L.append(f"\nIntramonth low: **{fm(res['intramonth_low'])}** on {res['intramonth_low_date']} "
             "(apply the cash floor to this, not to EOM).\n")
    L.append(f"## Cash in and out, {res['month']} (internal transfers excluded: {res['internal_transfers']})\n")
    L.append("| Category | In | Out |")
    L.append("|---|---:|---:|")
    for k, v in res["by_category"].items():
        L.append(f"| {k} | {fm(v['in'])} | {fm(v['out'])} |")
    L.append(f"| **Total** | **{fm(res['inflow'])}** | **{fm(res['outflow'])}** |")
    L.append(f"\nNet cash change: **{res['net']:+,.2f}**; ending balance **{fm(res['eom'])}**\n")
    prior = res.get("prior")
    if prior:
        L.append(f"## Month over month vs {prior['month']} (net flow per category)\n")
        L.append("| Category | Prior | Now | Change |")
        L.append("|---|---:|---:|---:|")
        cats = sorted(set(prior.get("by_category", {})) | set(res["by_category"]))
        for c in cats:
            pa = prior.get("by_category", {}).get(c, {})
            pb = res["by_category"].get(c, {})
            a = pa.get("in", 0.0) + pa.get("out", 0.0)
            b = pb.get("in", 0.0) + pb.get("out", 0.0)
            if not a and not b:
                continue
            pct = f"{(b - a) / abs(a) * 100:+.0f}%" if a else "new"
            L.append(f"| {c} | {fm(a)} | {fm(b)} | {pct} |")
        ok = abs(prior["eom"] + res["net"] - res["eom"]) <= CENT
        L.append(f"\nChain: prior reported EOM {fm(prior['eom'])} + net {res['net']:+,.2f} vs EOM "
                 f"{fm(res['eom'])}: {'OK' if ok else 'BROKEN'}\n")
    return "\n".join(L)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--transactions", required=True)
    p.add_argument("--accounts", required=True)
    p.add_argument("--month", required=True, help="YYYY-MM to close")
    p.add_argument("--account", help="account id for a single-account file without an account column")
    p.add_argument("--decimal-comma", action="store_true", help="amounts like 1.234,56")
    p.add_argument("--history-dir", help="read the prior month summary and save this month's when reconciled")
    p.add_argument("--format", choices=["md", "json"], default="md")
    p.add_argument("--output")
    a = p.parse_args(argv)
    if not re.fullmatch(r"\d{4}-\d{2}", a.month):
        print("error: --month must be YYYY-MM", file=sys.stderr)
        return 2
    try:
        accounts = json.loads(Path(a.accounts).read_text())
        txs = load_transactions(Path(a.transactions), a.decimal_comma, a.account)
        resolve_accounts(accounts, txs)
        res = analyze(txs, accounts, a.month)
    except (InputError, OSError, ValueError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    hist = Path(a.history_dir) if a.history_dir else None
    if hist:
        compare_history(res, hist)
    out = json.dumps(res, indent=2, default=str) if a.format == "json" else render(res)
    if a.output:
        try:
            Path(a.output).write_text(out)
        except OSError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
    else:
        print(out)
    if res["errors"]:
        return 1
    if hist:
        keep = {k: res[k] for k in ("month", "currency", "eom", "inflow", "outflow", "net", "by_category",
                                     "intramonth_low", "intramonth_low_date")}
        try:
            hist.mkdir(parents=True, exist_ok=True)
            (hist / f"{a.month}.json").write_text(json.dumps(keep, indent=2))
        except OSError as e:
            print(f"error: cannot save history: {e}", file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
