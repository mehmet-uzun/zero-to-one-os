#!/usr/bin/env python3
"""term_sheet_analyzer.py - score a priced-round term sheet from the company (founder) side.

Standard library only, deterministic. Each dimension is scored 0-100 and the
average gives a grade: COMPANY_FRIENDLY (>= 85), NEGOTIATE (65-84), HOSTILE (< 65).
Every clause gets OK / WARN / CRITICAL with a short pushback line.

Not legal advice: it prepares the conversation with venture or securities counsel.

Input JSON (all keys optional; missing keys fall back to market-standard values
and are listed under "assumed"):
{
  "round": "Series A",
  "pre_money": 30000000,
  "raise_amount": 8000000,
  "liquidation_preference": {"multiple": 1.0, "participating": false, "cap": null},
  "anti_dilution": "broad_based_weighted_average",   # | narrow_based_weighted_average | full_ratchet | none
  "option_pool": {"size_pct": 12.0, "pre_money": true},
  "board_composition": {"investor_seats": 1, "founder_seats": 2, "independent_seats": 1},
  "vesting": {"standard_years": 4, "cliff_months": 12,
              "single_trigger_acceleration": false, "double_trigger_acceleration": true},
  "pro_rata": true,
  "drag_along": {"exists": true, "founder_consent_required": true, "price_floor_multiple": null},
  "protective_provisions": "standard",               # | aggressive
  "information_rights": "standard",                  # | aggressive
  "dividends": "none",                               # | non_cumulative_when_declared | cumulative
  "no_shop_days": 45
}

Usage:
    python3 term_sheet_analyzer.py term_sheet.json
    python3 term_sheet_analyzer.py term_sheet.json --format json
    python3 term_sheet_analyzer.py --sample
Exit codes: 0 analysed, 2 usage or input error.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

SAMPLE: dict[str, Any] = {
    "round": "Series A",
    "pre_money": 30_000_000,
    "raise_amount": 8_000_000,
    "liquidation_preference": {"multiple": 1.0, "participating": False, "cap": None},
    "anti_dilution": "broad_based_weighted_average",
    "option_pool": {"size_pct": 12.0, "pre_money": True},
    "board_composition": {"investor_seats": 1, "founder_seats": 2, "independent_seats": 1},
    "vesting": {"standard_years": 4, "cliff_months": 12,
                "single_trigger_acceleration": False, "double_trigger_acceleration": True},
    "pro_rata": True,
    "drag_along": {"exists": True, "founder_consent_required": True},
    "protective_provisions": "standard",
    "information_rights": "standard",
    "dividends": "none",
    "no_shop_days": 45,
}

DEFAULTS: dict[str, Any] = {
    "liquidation_preference": {"multiple": 1.0, "participating": False, "cap": None},
    "anti_dilution": "broad_based_weighted_average",
    "option_pool": {"size_pct": 10.0, "pre_money": True},
    "board_composition": {},
    "vesting": {"standard_years": 4, "cliff_months": 12,
                "single_trigger_acceleration": False, "double_trigger_acceleration": False},
    "pro_rata": True,
    "drag_along": {},
    "protective_provisions": "standard",
    "information_rights": "standard",
    "dividends": "none",
}


def _f(clause: str, severity: str, msg: str) -> dict[str, str]:
    return {"clause": clause, "severity": severity, "message": msg}


def score(ts: dict[str, Any]) -> tuple[int, list[dict[str, str]], list[str]]:
    assumed = [k for k in DEFAULTS if k not in ts]
    get = lambda k: ts.get(k, DEFAULTS[k])  # noqa: E731
    findings: list[dict[str, str]] = []
    scores: list[int] = []

    # 1. Liquidation preference
    lp = get("liquidation_preference") or {}
    mult = float(lp.get("multiple", 1.0) or 1.0)
    part = bool(lp.get("participating", False))
    cap = lp.get("cap")
    if mult > 1.0:
        s = 10
        findings.append(_f("liquidation_preference", "CRITICAL",
                           f"{mult:g}x preference{' and participating' if part else ''}: investors take {mult:g}x back before "
                           "common sees anything. Only defensible in a distressed round; push to 1x non-participating."))
    elif not part:
        s = 100
        findings.append(_f("liquidation_preference", "OK", "1x non-participating: market standard."))
    elif cap is not None and float(cap) <= 3:
        s = 55
        findings.append(_f("liquidation_preference", "WARN",
                           f"1x participating capped at {float(cap):g}x: investors double-dip up to the cap. "
                           "Push for non-participating; if refused, keep the cap at or below 3x."))
    elif cap is not None:
        s = 35
        findings.append(_f("liquidation_preference", "CRITICAL",
                           f"1x participating with a {float(cap):g}x cap behaves close to uncapped in most exits. "
                           "Push for non-participating or a cap at or below 3x."))
    else:
        s = 25
        findings.append(_f("liquidation_preference", "CRITICAL",
                           "1x participating, uncapped: investors get their money back and a pro-rata share of the rest. "
                           "Push to non-participating, or at minimum a 2x cap."))
    scores.append(s)

    # 2. Anti-dilution
    ad = get("anti_dilution")
    table = {
        "broad_based_weighted_average": (100, "OK", "Broad-based weighted average: market standard."),
        "none": (100, "OK", "No anti-dilution: unusual but company-friendly."),
        "narrow_based_weighted_average": (70, "WARN", "Narrow-based weighted average dilutes common more in a down round. "
                                                      "Push to broad-based."),
        "full_ratchet": (10, "CRITICAL", "Full ratchet resets the investor price to any lower future price. Reject."),
    }
    s, sev, msg = table.get(ad, (50, "WARN", f"Unrecognised anti-dilution type '{ad}'. Verify with counsel."))
    findings.append(_f("anti_dilution", sev, msg))
    scores.append(s)

    # 3. Option pool
    op = get("option_pool") or {}
    size = float(op.get("size_pct", 10.0))
    if not op.get("pre_money", True):
        s, sev, msg = 100, "OK", f"{size:g}% pool sits post-money: everyone dilutes pro rata."
    elif size <= 10.0:
        s, sev, msg = 70, "WARN", (f"{size:g}% pool pre-money comes out of existing holders. Size it to an 18-month "
                                    "hiring plan, or move the top-up post-money.")
    else:
        s, sev, msg = 30, "CRITICAL", (f"{size:g}% pool pre-money (the option pool shuffle) lowers the effective pre-money "
                                        f"by roughly {size:g}%. Justify size with a hiring plan or push post-money.")
    findings.append(_f("option_pool", sev, msg))
    scores.append(s)

    # 4. Board
    bc = get("board_composition") or {}
    inv, fnd, ind = (int(bc.get(k, 0)) for k in ("investor_seats", "founder_seats", "independent_seats"))
    if inv + fnd + ind == 0:
        s, sev, msg = 50, "WARN", "Board composition not stated. Get it in the term sheet."
    elif fnd > inv and ind >= 1:
        s, sev, msg = 100, "OK", f"{fnd} founder / {inv} investor / {ind} independent: founders keep control with a tie-breaker."
    elif fnd == inv and ind >= 1:
        s, sev, msg = 75, "OK", f"{fnd}/{inv}/{ind}: balanced; the independent seat and how it is chosen are critical."
    elif inv > fnd:
        s, sev, msg = 30, "CRITICAL", (f"{fnd} founder / {inv} investor / {ind} independent: investor-controlled board. "
                                        "Premature at early rounds; keep founder control with an independent tie-breaker.")
    else:
        s, sev, msg = 50, "WARN", f"{fnd}/{inv}/{ind} with no independent seat: add one to break deadlocks."
    findings.append(_f("board_composition", sev, msg))
    scores.append(s)

    # 5. Founder vesting and acceleration
    v = get("vesting") or {}
    years, cliff = float(v.get("standard_years", 4)), int(v.get("cliff_months", 12))
    single, double = bool(v.get("single_trigger_acceleration")), bool(v.get("double_trigger_acceleration"))
    if years > 4:
        s, sev, msg = 20, "CRITICAL", f"{years:g}-year vesting is off-market. Four years is the norm; ask for credit for time served."
    elif single:
        s, sev, msg = 90, "OK", "Single-trigger acceleration is company-friendly; expect investor pushback toward double-trigger."
    elif double:
        s, sev, msg = 100, "OK", f"{years:g}y/{cliff}m cliff with double-trigger acceleration: market standard."
    else:
        s, sev, msg = 60, "WARN", ("No acceleration. Ask for double-trigger (change of control plus termination without cause "
                                    "within a set window).")
    findings.append(_f("vesting", sev, msg))
    scores.append(s)

    # 6. Pro-rata
    if get("pro_rata"):
        s, sev, msg = 100, "OK", "Pro-rata for lead and major investors: normal. Limit to 'major investors' by ownership threshold."
    else:
        s, sev, msg = 60, "WARN", "No pro-rata rights: unusual; ask what it signals about investor conviction."
    findings.append(_f("pro_rata", sev, msg))
    scores.append(s)

    # 7. Drag-along
    drag = get("drag_along") or {}
    if drag.get("exists") and (drag.get("founder_consent_required") or drag.get("price_floor_multiple")):
        s, sev, msg = 100, "OK", "Drag-along with founder consent or a price floor: balanced."
    elif drag.get("exists"):
        s, sev, msg = 40, "CRITICAL", ("Drag-along without founder consent or price floor: investors can force a sale at any price. "
                                        "Ask for consent or a floor (for example above 3x the preference).")
    else:
        s, sev, msg = 80, "OK", "No drag-along: neutral at early stages."
    findings.append(_f("drag_along", sev, msg))
    scores.append(s)

    # 8. Protective provisions
    pp = get("protective_provisions")
    s, sev, msg = {
        "standard": (100, "OK", "Protective provisions limited to fundamental changes (new senior stock, charter, sale, "
                                "board size, dividends, major debt)."),
        "aggressive": (40, "CRITICAL", "Consent rights over budget, hiring, compensation or individual contracts. Push back "
                                       "to fundamental corporate changes only."),
    }.get(pp, (70, "WARN", f"Protective provisions '{pp}': list them and compare with the market-standard set."))
    findings.append(_f("protective_provisions", sev, msg))
    scores.append(s)

    # 9. Information rights
    ir = get("information_rights")
    s, sev, msg = {
        "standard": (100, "OK", "Quarterly and annual financials plus budget: standard."),
        "aggressive": (60, "WARN", "Monthly financials, observer or inspection-at-will rights: push to quarterly at this stage."),
    }.get(ir, (75, "WARN", f"Information rights '{ir}': verify scope."))
    findings.append(_f("information_rights", sev, msg))
    scores.append(s)

    # 10. Dividends
    div = get("dividends")
    s, sev, msg = {
        "none": (100, "OK", "No dividend obligation."),
        "non_cumulative_when_declared": (80, "OK", "Non-cumulative, when declared: acceptable, rarely paid."),
        "cumulative": (30, "CRITICAL", "Cumulative dividends accrue every year and are paid at exit: a hidden, growing preference. "
                                       "Push to non-cumulative or none."),
    }.get(div, (60, "WARN", f"Dividend type '{div}': verify."))
    findings.append(_f("dividends", sev, msg))
    scores.append(s)

    # 11. Round dilution
    pre, raise_amt = float(ts.get("pre_money", 0) or 0), float(ts.get("raise_amount", 0) or 0)
    if pre > 0 and raise_amt > 0:
        dil = raise_amt / (pre + raise_amt) * 100
        if dil > 30:
            s, sev = 40, "CRITICAL"
        elif dil > 25:
            s, sev = 70, "WARN"
        else:
            s, sev = 100, "OK"
        findings.append(_f("valuation", sev, f"Round dilution {dil:.1f}% (raise {raise_amt:,.0f} on {pre:,.0f} pre). "
                                             "Typical range 15-25%; above 30% in one round is heavy."))
        scores.append(s)

    # 12. No-shop (informational, not scored)
    ns = ts.get("no_shop_days")
    if ns is not None:
        sev = "OK" if int(ns) <= 45 else "WARN"
        findings.append(_f("no_shop", sev, f"No-shop {int(ns)} days. 30-45 is normal; push back above 60 or if it survives "
                                           "past signing of definitive documents."))

    crit = sum(1 for f in findings if f["severity"] == "CRITICAL")
    if crit >= 3:
        findings.append(_f("holistic", "CRITICAL", f"{crit} critical flags: do not sign as-is. Renegotiate the worst three or walk."))
    elif crit:
        findings.append(_f("holistic", "WARN", f"{crit} critical flag(s): resolve before signing; the rest is negotiable."))
    else:
        findings.append(_f("holistic", "OK", "No critical flags."))

    total = round(sum(scores) / len(scores)) if scores else 0
    return total, findings, assumed


def grade(total: int) -> str:
    return "COMPANY_FRIENDLY" if total >= 85 else "NEGOTIATE" if total >= 65 else "HOSTILE"


def render_text(total: int, findings: list[dict[str, str]], assumed: list[str], source: str) -> str:
    out = ["TERM SHEET ANALYSIS", f"Source: {source}", f"Score: {total}/100  Grade: {grade(total)}", ""]
    if assumed:
        out.append("Assumed market-standard values for missing keys: " + ", ".join(assumed))
        out.append("")
    for f in findings:
        out.append(f"[{f['severity']:>8}] {f['clause']}: {f['message']}")
    out.append("")
    out.append("Pick the top three items to negotiate; do not fight every clause. Not legal advice: "
               "venture or securities counsel reviews before signing.")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score a term sheet from the company side.",
                                     formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    parser.add_argument("path", nargs="?", help="term sheet JSON file")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--sample", action="store_true", help="analyse the embedded sample")
    args = parser.parse_args(argv)

    if args.sample:
        ts, source = SAMPLE, "<embedded sample>"
    elif args.path:
        try:
            with open(args.path, "r", encoding="utf-8") as fh:
                ts = json.load(fh)
        except (OSError, json.JSONDecodeError) as exc:
            print(f"error: cannot read {args.path}: {exc}", file=sys.stderr)
            return 2
        if not isinstance(ts, dict):
            print("error: term sheet JSON must be an object", file=sys.stderr)
            return 2
        source = args.path
    else:
        parser.print_usage(sys.stderr)
        print("error: give a JSON path or --sample", file=sys.stderr)
        return 2

    total, findings, assumed = score(ts)
    if args.format == "json":
        print(json.dumps({"source": source, "score": total, "grade": grade(total), "assumed": assumed,
                          "findings": findings}, indent=2))
    else:
        print(render_text(total, findings, assumed, source))
    return 0


if __name__ == "__main__":
    sys.exit(main())
