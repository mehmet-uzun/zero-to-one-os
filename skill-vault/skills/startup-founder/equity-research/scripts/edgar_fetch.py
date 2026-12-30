#!/usr/bin/env python3
"""edgar_fetch.py -- minimal, throttled client for the US SEC EDGAR public JSON endpoints.

Three read-only lookups, no API key:
  cik      ticker -> zero-padded 10-digit CIK      (https://www.sec.gov/files/company_tickers.json)
  filings  recent filings with primary-document URLs (https://data.sec.gov/submissions/CIK##########.json)
  facts    one XBRL us-gaap concept series           (https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json)

Fair-access rules this client enforces:
  * a descriptive User-Agent with a contact e-mail is REQUIRED: pass --user-agent
    "Your Name your@email" or set SEC_USER_AGENT. Requests without it are refused here
    rather than sent (the SEC blocks anonymous bursts by IP);
  * at least 0.12 s between requests (raise with --min-interval);
  * GET only, to the two SEC hosts above; nothing is written unless --out is given.

United States registrants only (including foreign private issuers that file on EDGAR).

Usage:
    python3 edgar_fetch.py --user-agent "Jane Analyst jane@example.com" cik ACME
    python3 edgar_fetch.py --user-agent "..." filings ACME --form 10-K --limit 5
    python3 edgar_fetch.py --user-agent "..." facts 1234567 --concept Revenues --limit 8
    python3 edgar_fetch.py url 1234567 0001234567-25-000001 primary-doc.htm     # offline URL build
    python3 edgar_fetch.py --selftest                                          # offline checks

Exit codes: 0 ok, 1 not found / empty, 2 usage or network error.
Standard library only. Python 3.8+.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"
FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
ARCHIVE_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{doc}"
ALLOWED_HOSTS = ("https://www.sec.gov/", "https://data.sec.gov/")
MIN_INTERVAL_FLOOR = 0.12

_last_request = [0.0]


class FetchError(RuntimeError):
    """Raised for any network, HTTP or decoding failure."""


def pad_cik(value: Any) -> str:
    """Normalise an int, padded string or 'CIK'-prefixed string to 10 digits."""
    digits = re.sub(r"\D", "", str(value))
    if not digits:
        raise ValueError("CIK has no digits: %r" % (value,))
    return digits.zfill(10)


def unpad_cik(value: Any) -> str:
    return pad_cik(value).lstrip("0") or "0"


def document_url(cik: Any, accession: str, primary_doc: str) -> str:
    """Archive URL: un-padded CIK, accession without dashes, primary document file name."""
    return ARCHIVE_URL.format(cik=unpad_cik(cik), acc=accession.replace("-", ""), doc=primary_doc)


def _get_json(url: str, user_agent: str, min_interval: float, timeout: float = 30.0) -> Any:
    if not url.startswith(ALLOWED_HOSTS):
        raise FetchError("refusing non-SEC URL: %s" % url)
    wait = max(min_interval, MIN_INTERVAL_FLOOR) - (time.monotonic() - _last_request[0])
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, headers={"User-Agent": user_agent, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
    except urllib.error.HTTPError as exc:
        raise FetchError("HTTP %s for %s" % (exc.code, url))
    except urllib.error.URLError as exc:
        raise FetchError("network error for %s: %s" % (url, exc.reason))
    finally:
        _last_request[0] = time.monotonic()
    try:
        return json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise FetchError("undecodable response from %s: %s" % (url, exc))


def resolve_cik(ident: str, ua: str, interval: float) -> Optional[str]:
    """A numeric identifier is treated as a CIK; anything else as a ticker."""
    if re.fullmatch(r"(?i)(CIK)?\d{1,10}", ident.strip()):
        return pad_cik(ident)
    table = _get_json(TICKERS_URL, ua, interval)
    want = ident.strip().upper()
    for row in (table.values() if isinstance(table, dict) else []):
        if isinstance(row, dict) and str(row.get("ticker", "")).upper() == want:
            return pad_cik(row.get("cik_str"))
    return None


def recent_filings(cik: str, ua: str, interval: float, form: Optional[str], limit: int) -> Dict[str, Any]:
    sub = _get_json(SUBMISSIONS_URL.format(cik=cik), ua, interval)
    recent = (sub.get("filings") or {}).get("recent") or {}
    forms = recent.get("form") or []
    out: List[Dict[str, Any]] = []
    for i, f in enumerate(forms):
        if form and str(f).strip().upper() != form.strip().upper():
            continue
        acc = (recent.get("accessionNumber") or [None] * len(forms))[i]
        doc = (recent.get("primaryDocument") or [None] * len(forms))[i]
        out.append({
            "form": f,
            "filing_date": (recent.get("filingDate") or [None] * len(forms))[i],
            "report_date": (recent.get("reportDate") or [None] * len(forms))[i],
            "accession_number": acc,
            "primary_document": doc,
            "document_url": document_url(cik, acc, doc) if acc and doc else None,
        })
        if len(out) >= limit:
            break
    return {"cik": cik, "name": sub.get("name"), "fiscal_year_end": sub.get("fiscalYearEnd"),
            "filings": out}


def concept_series(cik: str, ua: str, interval: float, concept: str, unit: Optional[str],
                   limit: int) -> Dict[str, Any]:
    facts = _get_json(FACTS_URL.format(cik=cik), ua, interval)
    block = ((facts.get("facts") or {}).get("us-gaap") or {}).get(concept)
    if not isinstance(block, dict):
        return {"cik": cik, "concept": concept, "unit": None, "points": []}
    units = block.get("units") or {}
    if unit and unit in units:
        chosen, rows = unit, units[unit]
    else:
        chosen, rows = None, []
        for name, cand in units.items():
            if isinstance(cand, list) and len(cand) >= len(rows):
                chosen, rows = name, cand
    points = [{"end": r.get("end"), "val": r.get("val"), "fy": r.get("fy"), "fp": r.get("fp"),
               "form": r.get("form"), "accession": r.get("accn"), "filed": r.get("filed")}
              for r in rows if isinstance(r, dict)]
    return {"cik": cik, "concept": concept, "label": block.get("label"), "unit": chosen,
            "points": points[-limit:] if limit > 0 else points}


def selftest() -> int:
    checks = [
        ("pad int", pad_cik(1234567) == "0001234567"),
        ("pad prefixed", pad_cik("CIK0001234567") == "0001234567"),
        ("unpad", unpad_cik("0001234567") == "1234567"),
        ("doc url", document_url("0001234567", "0001234567-25-000001", "doc.htm")
         == "https://www.sec.gov/Archives/edgar/data/1234567/000123456725000001/doc.htm"),
        ("refuse non-SEC host", _refuses("https://example.com/x.json")),
        ("ua must carry contact", not _valid_ua("anonymous") and _valid_ua("Jane jane@example.com")),
    ]
    for name, ok in checks:
        print("[%s] %s" % ("OK" if ok else "FAIL", name))
    return 0 if all(ok for _, ok in checks) else 1


def _refuses(url: str) -> bool:
    try:
        _get_json(url, "Jane jane@example.com", MIN_INTERVAL_FLOOR)
    except FetchError:
        return True
    return False


def _valid_ua(ua: Optional[str]) -> bool:
    return bool(ua) and "@" in ua and len(ua.strip()) >= 6


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="edgar_fetch.py", description="Throttled read-only SEC EDGAR lookups.")
    ap.add_argument("--user-agent", default=os.environ.get("SEC_USER_AGENT", ""),
                    help='"Name contact@email" (or env SEC_USER_AGENT); required for network calls')
    ap.add_argument("--min-interval", type=float, default=MIN_INTERVAL_FLOOR,
                    help="seconds between requests (floor %.2f)" % MIN_INTERVAL_FLOOR)
    ap.add_argument("--out", help="also write the JSON result to this file")
    ap.add_argument("--selftest", action="store_true", help="offline checks, no network")
    sub = ap.add_subparsers(dest="cmd")
    p_cik = sub.add_parser("cik", help="ticker -> 10-digit CIK")
    p_cik.add_argument("ticker")
    p_f = sub.add_parser("filings", help="recent filings with document URLs")
    p_f.add_argument("ident", help="ticker or CIK")
    p_f.add_argument("--form", help="form type filter, e.g. 10-K, 10-Q, 8-K, DEF 14A, 4")
    p_f.add_argument("--limit", type=int, default=10)
    p_x = sub.add_parser("facts", help="one us-gaap XBRL concept series")
    p_x.add_argument("ident", help="ticker or CIK")
    p_x.add_argument("--concept", required=True, help="exact us-gaap element, e.g. Revenues")
    p_x.add_argument("--unit", help="unit bucket, e.g. USD or USD/shares (default: largest)")
    p_x.add_argument("--limit", type=int, default=8)
    p_u = sub.add_parser("url", help="build a primary-document URL offline")
    p_u.add_argument("cik")
    p_u.add_argument("accession")
    p_u.add_argument("primary_document")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()
    if args.cmd == "url":
        print(document_url(args.cik, args.accession, args.primary_document))
        return 0
    if not args.cmd:
        ap.print_help()
        return 2
    if not _valid_ua(args.user_agent):
        sys.stderr.write("edgar_fetch.py: a User-Agent with a contact e-mail is required "
                         '(--user-agent "Name you@example.com" or SEC_USER_AGENT)\n')
        return 2
    try:
        if args.cmd == "cik":
            cik = resolve_cik(args.ticker, args.user_agent, args.min_interval)
            result: Dict[str, Any] = {"ticker": args.ticker.upper(), "cik": cik}
            found = cik is not None
        else:
            cik = resolve_cik(args.ident, args.user_agent, args.min_interval)
            if cik is None:
                result, found = {"ident": args.ident, "error": "not in the SEC ticker table (US only)"}, False
            elif args.cmd == "filings":
                result = recent_filings(cik, args.user_agent, args.min_interval, args.form, args.limit)
                found = bool(result["filings"])
            else:
                result = concept_series(cik, args.user_agent, args.min_interval, args.concept, args.unit, args.limit)
                found = bool(result["points"])
    except (FetchError, ValueError) as exc:
        sys.stderr.write("edgar_fetch.py: %s\n" % exc)
        return 2
    text = json.dumps(result, indent=2)
    print(text)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    return 0 if found else 1


if __name__ == "__main__":
    sys.exit(main())
