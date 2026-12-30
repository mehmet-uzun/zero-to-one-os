#!/usr/bin/env python3
"""Numeric ledger check for a pitch deck: every figure tied to a quote and a slide.

Inputs
  --deck deck.md         extracted deck text, one section per slide ("## Slide 3" or "Slide 3: ...")
  --ledger ledger.json   figures an agent recorded: {"figures": [{"id", "slide", "raw", "value",
                         "quote", "metric"?, "unit_kind"?, "currency"?, "period"?, "ref"?}]}
  --numbers numbers.json optional reference figures: a launch-unit-economics numbers.json (figure
                         "ref" is a dotted path such as "unit.gross_price" or "monthly.11.cumulative")
                         or {"figures": [{"id", "value", "currency"}]} (ref is the id)
  --second-read file     optional ledger-blind transcript of the figure slides, same slide markers

What it checks
  1. raw vs value: "$493K" recorded as 493 is a scale slip (value_mismatch_raw).
  2. quote: found on the stated slide (verified), on another slide (wrong_slide), or nowhere.
  3. second read: the quote is also in the blind transcript (confirmed / not_confirmed / not_covered).
  4. contradictions: figures sharing a "metric" disagree beyond the rounding their raw text allows.
  5. reference: a figure with "ref" disagrees with numbers.json (mismatch); different currencies are
     never converted here (not_comparable).
  6. coverage: numbers in the deck text that no ledger figure on that slide records (unrecorded).

Without --ledger it prints a draft ledger built from the deck text for an agent to complete.
Exit codes: 0 done (findings are in the output), 1 with --fail-on-conflict when the verdict is fail,
2 bad input. Python 3 standard library only.
"""
import argparse
import json
import re
import sys

SCHEMA = "pitch-deck-review/reconcile/1"
CAP = 0.05  # rounding tolerance never exceeds 5 percent of the figure

CURRENCY = {"$": "USD", "US$": "USD", "USD": "USD", "€": "EUR", "EUR": "EUR", "£": "GBP",
            "₺": "TRY", "TL": "TRY", "TRY": "TRY"}
SCALE = {"k": 1e3, "thousand": 1e3, "bin": 1e3, "m": 1e6, "mn": 1e6, "million": 1e6, "milyon": 1e6,
         "b": 1e9, "bn": 1e9, "billion": 1e9, "milyar": 1e9}

TOKEN = re.compile(
    r"(?P<pre>US\$|\$|€|£|₺|\b(?:USD|EUR|TRY|TL)\s?)?"
    r"(?<![\w.,])(?P<num>\d{1,3}(?:[.,]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)"
    r"(?P<suf>\s?(?:(?i:milyar|milyon|bin|million|billion|thousand|bn|mn)|[kKMB]|m)(?![A-Za-z0-9]))?"
    r"(?P<post>\s?(?:%|x|X|×|TL|TRY|USD|EUR)(?![A-Za-z0-9]))?"
)
MARKER_MD = re.compile(r"^\s*#{1,6}\s*(?:Slide|Slayt)\s+(\d+)\b.*$", re.I)
MARKER_PLAIN = re.compile(r"^\s*(?:Slide|Slayt)\s+(\d+)\s*[:.)-]\s?(.*)$", re.I)
LIST_NUMBER = re.compile(r"^\s*\d+[.)]\s")
# smart quotes, en and em dash, no-break space folded to plain characters (code points, not literals)
QUOTES = {0x201C: '"', 0x201D: '"', 0x2018: "'", 0x2019: "'", 0x2013: "-", 0x2014: "-", 0x00A0: " "}


class InputError(Exception):
    pass


def num(x):
    """Integral floats print as ints; others are rounded to 6 places."""
    if isinstance(x, float):
        if x.is_integer():
            return int(x)
        return round(x, 6)
    return x


def to_float(text, locale):
    """Parse a numeral using the locale rule; returns (value, decimals_text, integer_digits)."""
    dot, comma = "." in text, "," in text
    if dot and comma:
        dec = "." if text.rfind(".") > text.rfind(",") else ","
    elif dot or comma:
        sep = "." if dot else ","
        parts = text.split(sep)
        if len(parts) > 2:
            dec = None
        elif locale == "tr":
            dec = "," if sep == "," else (None if len(parts[1]) == 3 else ".")
        else:
            dec = "." if sep == "." else (None if len(parts[1]) == 3 else ",")
    else:
        dec = None
    if dec is None:
        intpart, frac = re.sub(r"[.,]", "", text), ""
    else:
        thou = "," if dec == "." else "."
        head, frac = text.rsplit(dec, 1)
        intpart = head.replace(thou, "")
    value = float(intpart + ("." + frac if frac else ""))
    return value, frac, intpart


def _figure_from_match(m, locale, currency_hint=None):
    pre = (m.group("pre") or "").strip()
    post = (m.group("post") or "").strip()
    suf = (m.group("suf") or "").strip()
    currency = CURRENCY.get(pre) or CURRENCY.get(post) or currency_hint
    loc = "tr" if currency == "TRY" else locale
    value, frac, intpart = to_float(m.group("num"), loc)
    mult = 1.0
    if suf:
        key = suf if suf in ("M", "B", "K") else suf.lower()
        key = key.lower()
        if suf == "m" and not currency:
            key = None  # bare lowercase m is a unit such as metres, not millions
        if key:
            mult = SCALE[key]
    value *= mult
    if frac:
        half = 0.5 * 10 ** -len(frac)
    else:
        zeros = len(intpart) - len(intpart.rstrip("0")) if intpart.strip("0") else 0
        half = 0.5 * 10 ** zeros
    half *= mult
    tol = min(half, CAP * abs(value)) if value else half
    if post == "%":
        kind = "percent"
    elif post in ("x", "X", "×"):
        kind = "multiple"
    elif currency:
        kind = "money"
    elif not suf and not frac and 1900 <= value <= 2100 and len(intpart) == 4:
        kind = "year"
    else:
        kind = "count"
    return {"value": value, "unit_kind": kind, "currency": currency if kind == "money" else None,
            "tolerance": tol}


def parse_figure(raw, locale="us", currency=None):
    """Parse the first figure in a raw string. None when it holds no number."""
    if not isinstance(raw, str):
        return None
    m = TOKEN.search(raw)
    if not m:
        return None
    return _figure_from_match(m, locale, currency)


def split_slides(text):
    slides, current = {}, None
    for line in text.splitlines():
        md = MARKER_MD.match(line)
        plain = None if md else MARKER_PLAIN.match(line)
        if md or plain:
            n = int((md or plain).group(1))
            if n in slides:
                raise InputError("duplicate slide marker: slide %d" % n)
            slides[n] = []
            current = n
            if plain and plain.group(2).strip():
                slides[n].append(plain.group(2))
            continue
        if current is not None:
            slides[current].append(line)
    if not slides:
        raise InputError("no slide markers found: mark each slide with '## Slide N' or 'Slide N:'")
    return {n: "\n".join(lines) for n, lines in slides.items()}


def extract_numbers(text, locale="us"):
    out = []
    for line in text.splitlines():
        lm = LIST_NUMBER.match(line)
        skip_to = lm.end() if lm else 0
        for m in TOKEN.finditer(line):
            if m.start("num") < skip_to:
                continue
            f = _figure_from_match(m, locale)
            if f["unit_kind"] == "year":
                continue
            out.append({"raw": m.group(0).strip(), "value": f["value"], "unit_kind": f["unit_kind"],
                        "currency": f["currency"], "tolerance": f["tolerance"], "line": line.strip()})
    return out


def normalize(s):
    s = s.translate(QUOTES)
    return re.sub(r"\s+", " ", s).strip().casefold()


def compact(s):
    return re.sub(r"[\W_]", "", s or "").casefold()


def quote_in(quote, text):
    return normalize(quote) in normalize(text) or (compact(quote) and compact(quote) in compact(text))


def lookup(data, path):
    cur = data
    for part in str(path).split("."):
        if isinstance(cur, dict):
            cur = cur.get(part)
        elif isinstance(cur, list) and part.isdigit():
            i = int(part)
            cur = cur[i] if i < len(cur) else None
        else:
            return None
        if cur is None:
            return None
    return cur


def _is_number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _validate_ledger(ledger):
    if not isinstance(ledger, dict) or not isinstance(ledger.get("figures"), list):
        raise InputError("ledger must be an object with a 'figures' list")
    seen = set()
    for i, f in enumerate(ledger["figures"]):
        if not isinstance(f, dict):
            raise InputError("figures[%d] must be an object" % i)
        for key in ("id", "raw"):
            if not isinstance(f.get(key), str) or not f[key].strip():
                raise InputError("figures[%d].%s must be a non-empty string" % (i, key))
        if not _is_number(f.get("value")):
            raise InputError("figures[%d].value must be a number" % i)
        s = f.get("slide")
        if isinstance(s, bool) or not isinstance(s, int) or s < 1:
            raise InputError("figures[%d].slide must be a positive integer" % i)
        if f["id"] in seen:
            raise InputError("duplicate figure id: %s" % f["id"])
        seen.add(f["id"])


def _compare(a, b, tol):
    diff = abs(a - b)
    if diff <= 1e-9:
        return "match", diff
    if diff <= tol + 1e-9:
        return "rounding", diff
    return None, diff


def reconcile(deck_text, ledger, numbers=None, second_read=None, locale="us"):
    _validate_ledger(ledger)
    slides = split_slides(deck_text)
    second = split_slides(second_read) if second_read else None
    rows, parsed = [], {}
    for f in ledger["figures"]:
        p = parse_figure(f["raw"], locale, f.get("currency"))
        parsed[f["id"]] = p
        kind = f.get("unit_kind") or (p["unit_kind"] if p else None)
        cur = f.get("currency") or (p["currency"] if p else None)
        row = {"id": f["id"], "slide": f["slide"], "raw": f["raw"], "value": num(f["value"]),
               "unit_kind": kind, "currency": cur, "status": None, "second_read": "not_run", "notes": []}
        quote = f.get("quote")
        if p is None:
            row["status"] = "raw_unparsed"
        elif abs(f["value"] - p["value"]) > p["tolerance"] + 1e-9:
            row["status"] = "value_mismatch_raw"
            row["notes"].append("raw reads %s" % num(p["value"]))
        elif not isinstance(quote, str) or not quote.strip():
            row["status"] = "missing_quote"
        elif f["slide"] in slides and quote_in(quote, slides[f["slide"]]):
            row["status"] = "verified"
        else:
            found = sorted(n for n, t in slides.items() if quote_in(quote, t))
            if found:
                row["status"] = "wrong_slide"
                row["found_on"] = found
            else:
                row["status"] = "quote_not_found"
        if isinstance(quote, str) and quote.strip():
            if compact(quote) == compact(f["raw"]):
                row["notes"].append("quote_not_identifying")
            elif compact(f["raw"]) not in compact(quote):
                row["notes"].append("raw_not_in_quote")
            if second is not None:
                if f["slide"] not in second:
                    row["second_read"] = "not_covered"
                else:
                    row["second_read"] = "confirmed" if quote_in(quote, second[f["slide"]]) else "not_confirmed"
        rows.append(row)

    by_id = {r["id"]: r for r in rows}
    figs = {f["id"]: f for f in ledger["figures"]}
    comparisons, conflicts = [], []
    usable = [f for f in ledger["figures"] if f.get("metric")
              and by_id[f["id"]]["status"] not in ("value_mismatch_raw", "raw_unparsed")]
    for i, a in enumerate(usable):
        for b in usable[i + 1:]:
            if a["metric"] != b["metric"]:
                continue
            ra, rb = by_id[a["id"]], by_id[b["id"]]
            entry = {"metric": a["metric"], "ids": [a["id"], b["id"]], "slides": [a["slide"], b["slide"]],
                     "values": [num(a["value"]), num(b["value"])]}
            reason = None
            if ra["unit_kind"] != rb["unit_kind"]:
                reason = "unit"
            elif ra["currency"] and rb["currency"] and ra["currency"] != rb["currency"]:
                reason = "currency"
            elif a.get("period") and b.get("period") and a["period"] != b["period"]:
                reason = "period"
            if reason:
                entry.update(status="not_comparable", reason=reason)
            else:
                tol = max(parsed[a["id"]]["tolerance"], parsed[b["id"]]["tolerance"])
                status, diff = _compare(a["value"], b["value"], tol)
                entry.update(diff=num(diff), tolerance=num(tol), status=status or "contradiction")
                if status is None:
                    conflicts.append(dict(entry, kind="contradiction"))
            comparisons.append(entry)

    ref_checks = []
    if numbers is not None:
        if not isinstance(numbers, dict):
            raise InputError("numbers file must be a JSON object")
        table = None
        if isinstance(numbers.get("figures"), list):
            table = {e.get("id"): e for e in numbers["figures"] if isinstance(e, dict)}
        for f in ledger["figures"]:
            ref = f.get("ref")
            if not ref:
                continue
            if table is not None:
                e = table.get(ref) or {}
                ref_val, ref_cur = e.get("value"), e.get("currency", numbers.get("currency"))
            else:
                ref_val, ref_cur = lookup(numbers, ref), numbers.get("currency")
            row = by_id[f["id"]]
            entry = {"id": f["id"], "ref": ref, "deck_value": num(f["value"]),
                     "ref_value": num(ref_val) if _is_number(ref_val) else None, "currency": row["currency"]}
            if not _is_number(ref_val):
                entry["status"] = "missing_ref"
            elif row["unit_kind"] == "money" and row["currency"] and ref_cur and row["currency"] != ref_cur:
                entry.update(status="not_comparable", reason="currency %s vs %s" % (row["currency"], ref_cur))
            else:
                p = parsed[f["id"]]
                tol = p["tolerance"] if p else 0.0
                status, diff = _compare(f["value"], ref_val, tol)
                entry.update(diff=num(diff), tolerance=num(tol), status=status or "mismatch")
            ref_checks.append(entry)

    unrecorded, total = [], 0
    for n in sorted(slides):
        on_slide = [(figs[r["id"]], parsed[r["id"]]) for r in rows if r["slide"] == n]
        for t in extract_numbers(slides[n], locale):
            total += 1
            hit = False
            for f, p in on_slide:
                if compact(f["raw"]) == compact(t["raw"]):
                    hit = True
                elif p and p["unit_kind"] == t["unit_kind"] and \
                        abs(p["value"] - t["value"]) <= max(p["tolerance"], t["tolerance"]) + 1e-9:
                    hit = True
                if hit:
                    break
            if not hit:
                unrecorded.append({"slide": n, "raw": t["raw"], "value": num(t["value"]),
                                   "unit_kind": t["unit_kind"], "line": t["line"]})

    problems = [r for r in rows if r["status"] != "verified"]
    ref_bad = [c for c in ref_checks if c["status"] == "mismatch"]
    ran = [c for c in comparisons + ref_checks if c["status"] in ("match", "rounding")]
    if any(r["status"] == "value_mismatch_raw" for r in rows) or conflicts or ref_bad:
        verdict = "fail"
    elif problems or any(r["second_read"] == "not_confirmed" for r in rows):
        verdict = "warn"
    elif ran:
        verdict = "pass"
    else:
        verdict = "not_applicable"
    return {
        "schema": SCHEMA, "locale": locale, "figures": rows, "comparisons": comparisons,
        "conflicts": conflicts, "reference_checks": ref_checks, "unrecorded": unrecorded,
        "summary": {"slides": len(slides), "figures": len(rows),
                    "verified": len(rows) - len(problems), "problems": len(problems),
                    "comparisons": len(comparisons), "conflicts": len(conflicts),
                    "reference_checks": len(ref_checks), "reference_mismatches": len(ref_bad),
                    "deck_numbers": total, "unrecorded": len(unrecorded),
                    "coverage": round((total - len(unrecorded)) / total, 3) if total else 1.0},
        "numbers_consistent": verdict,
    }


def draft_ledger(deck_text, locale="us"):
    slides = split_slides(deck_text)
    figures = []
    for n in sorted(slides):
        for k, t in enumerate(extract_numbers(slides[n], locale), 1):
            figures.append({"id": "s%d_n%d" % (n, k), "slide": n, "raw": t["raw"], "value": num(t["value"]),
                            "unit_kind": t["unit_kind"], "currency": t["currency"], "quote": t["line"],
                            "metric": "", "period": None, "ref": None})
    return {"schema": "pitch-deck-review/ledger-draft/1", "figures": figures,
            "note": "Draft from the deck text. Set metric and period, trim each quote to the sentence "
                    "that says what the number is, drop non-figures, then run again with --ledger."}


def fmt_money(value, currency):
    if currency == "TRY":
        s = "{:,.2f}".format(value).replace(",", "_").replace(".", ",").replace("_", ".")
        return "₺" + s
    if currency == "USD":
        return "${:,.2f}".format(value)
    return "%s %s" % (currency or "", "{:,.2f}".format(value))


def render_text(out):
    lines = ["Numeric ledger check (%s)" % out["schema"], ""]
    for r in out["figures"]:
        shown = fmt_money(r["value"], r["currency"]) if r["unit_kind"] == "money" else str(r["value"])
        extra = " found on %s" % r["found_on"] if r.get("found_on") else ""
        notes = " [%s]" % ", ".join(r["notes"]) if r["notes"] else ""
        lines.append("- %s slide %s: %s (%s) %s, second read %s%s%s" % (
            r["id"], r["slide"], r["raw"], shown, r["status"], r["second_read"], extra, notes))
    for c in out["conflicts"]:
        lines.append("CONFLICT %s: %s on slides %s, values %s, diff %s > tolerance %s" % (
            c["metric"], " vs ".join(c["ids"]), c["slides"], c["values"], c["diff"], c["tolerance"]))
    for c in out["reference_checks"]:
        lines.append("REF %s -> %s: deck %s, reference %s, %s" % (
            c["id"], c["ref"], c["deck_value"], c["ref_value"], c["status"]))
    if out["unrecorded"]:
        lines.append("")
        lines.append("Unrecorded numbers:")
        for u in out["unrecorded"]:
            lines.append("- slide %s: %s in \"%s\"" % (u["slide"], u["raw"], u["line"]))
    s = out["summary"]
    lines += ["", "figures %d, verified %d, conflicts %d, reference mismatches %d, coverage %s" % (
        s["figures"], s["verified"], s["conflicts"], s["reference_mismatches"], s["coverage"]),
        "numbers_consistent: %s" % out["numbers_consistent"]]
    return "\n".join(lines) + "\n"


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise InputError("cannot read %s: %s" % (path, e.strerror or e))


def _read_json(path):
    text = _read(path)
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise InputError("invalid JSON in %s: %s" % (path, e))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Tie every deck figure to a quote and a slide; report conflicts.")
    ap.add_argument("--deck", required=True, help="extracted deck text with slide markers")
    ap.add_argument("--ledger", help="ledger JSON; omit to print a draft ledger")
    ap.add_argument("--numbers", help="reference numbers JSON (launch-unit-economics or {figures: [...]})")
    ap.add_argument("--second-read", help="ledger-blind transcript of the figure slides")
    ap.add_argument("--locale", choices=["us", "tr"], default="us",
                    help="separator rule for numbers without a currency mark (default us)")
    ap.add_argument("--json", action="store_true", help="print JSON")
    ap.add_argument("--fail-on-conflict", action="store_true", help="exit 1 when the verdict is fail")
    ap.add_argument("-o", "--output", help="also write the JSON result to this file")
    args = ap.parse_args(argv)
    try:
        deck = _read(args.deck)
        if not args.ledger:
            out = draft_ledger(deck, args.locale)
            text = json.dumps(out, ensure_ascii=False, indent=2) + "\n"
            sys.stdout.write(text)
            if args.output:
                with open(args.output, "w", encoding="utf-8") as f:
                    f.write(text)
            return 0
        ledger = _read_json(args.ledger)
        numbers = _read_json(args.numbers) if args.numbers else None
        second = _read(args.second_read) if args.second_read else None
        out = reconcile(deck, ledger, numbers=numbers, second_read=second, locale=args.locale)
    except InputError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    payload = json.dumps(out, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(payload)
        except OSError as e:
            print("error: cannot write %s: %s" % (args.output, e), file=sys.stderr)
            return 2
    sys.stdout.write(payload if args.json else render_text(out))
    if args.fail_on_conflict and out["numbers_consistent"] == "fail":
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
