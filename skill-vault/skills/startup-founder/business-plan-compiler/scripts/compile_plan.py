#!/usr/bin/env python3
"""Compile a founder workspace into business-plan.md, summary.md and verdict.json.

Python 3 standard library only, no network, no imports from other skills. The
verdict comes from code, never from a model:

    Incomplete              a required file (idea.md, numbers.json) is missing
    Not yet                 a gate fails, or available cash was not given
    Not yet (unvalidated)   every known gate passes but there is no buyer panel
    Profitable              every gate passes, panel included

Gates (defaults, change with flags plus --threshold-reason):
    year1_after_startup > 0          numbers.json
    payback_months <= 12             numbers.json (null fails)
    cash_needed <= --available-cash  numbers.json (unknown without the flag)
    panel buy_rate >= 0.25           panel/tally.json
    panel n_valid >= 20              panel/tally.json

Examples:
    python3 compile_plan.py --dir founder/acme --check
    python3 compile_plan.py --dir founder/acme --available-cash 200000
    python3 compile_plan.py --slug acme --max-payback 6 --threshold-reason "lender wants the fit-out back in 6 months"

Existing outputs are moved to <dir>/_versions/<DDMMYY>-<n>/ before a new write;
an identical rerun writes nothing. Exit codes: 0 written or Profitable on --check,
1 not Profitable on --check, 2 bad input.
"""

import argparse
import datetime
import json
import math
import os
import re
import sys

NUMBERS_SCHEMA = "launch-unit-economics/1"
PANEL_SCHEMA = "synthetic-buyer-panel/1"
CURRENCIES = ("TRY", "USD")
REQUIRED = ("idea.md", "numbers.json")
OUTPUTS = ("business-plan.md", "summary.md", "verdict.json")
PANEL_LABEL = "simulated upper bound, not customers"

RANK = {"Incomplete": 0, "Not yet": 1, "Not yet (unvalidated)": 2, "Profitable": 3}

# (file in the workspace, heading, stage and method that writes it)
SECTIONS = [
    ("board.md", "What the board said", "stage board: idea-stress-test lens board"),
    ("competitors.md", "The competition", "stage evidence: competitive-intelligence landscape"),
    ("panel/tally.json", "The buyer panel", "stage evidence: synthetic-buyer-panel"),
    ("pricing.md", "Pricing", "stage numbers: pricing-and-offers triangulation"),
    ("offer.md", "The offer", "stage numbers: offer loop with the same seed"),
    ("numbers.md", "The numbers", "stage numbers: launch-unit-economics"),
    ("launch.md", "Launch plan", "stage go: growth-strategy launch"),
    ("ops.md", "Operations", "stage go: ops-flow-capacity launch-day ops"),
    ("brand.md", "Brand", "stage go: brand and name check"),
]
REQUIRED_SOURCE = {
    "idea.md": "stage idea",
    "numbers.json": "stage numbers: launch-unit-economics",
}

DISCLAIMER = ("_The buyer panel is simulated (an upper bound, not customers) and the numbers are projections "
              "from your inputs. Confirm demand with real customers and costs with real quotes before you spend. "
              "Not financial, legal or tax advice._")


class InputError(Exception):
    """Bad input: reported with exit code 2."""


class Thresholds(object):
    DEFAULTS = {"min_year1_after_startup": 0.0, "max_payback_months": 12, "min_buy_rate": 0.25, "min_panel_n": 20}

    def __init__(self, min_year1_after_startup=0.0, max_payback_months=12, min_buy_rate=0.25, min_panel_n=20,
                 reason=""):
        self.min_year1_after_startup = float(min_year1_after_startup)
        self.max_payback_months = int(max_payback_months)
        self.min_buy_rate = float(min_buy_rate)
        self.min_panel_n = int(min_panel_n)
        self.reason = reason or ""
        if not 1 <= self.max_payback_months <= 12:
            raise InputError("--max-payback must be 1 to 12 months: numbers.json covers 12 months and a later payback is null")
        if not 0.0 <= self.min_buy_rate <= 1.0:
            raise InputError("--min-buy-rate must be between 0 and 1")
        if self.min_panel_n < 1:
            raise InputError("--min-panel-n must be at least 1")
        if not math.isfinite(self.min_year1_after_startup):
            raise InputError("--min-year1 must be a finite number")

    def changed(self):
        return [k for k, v in self.DEFAULTS.items() if getattr(self, k) != v]

    def as_dict(self):
        d = {k: getattr(self, k) for k in self.DEFAULTS}
        d["reason"] = self.reason
        return d


# ---------------------------------------------------------------- formatting

def _group(body, currency):
    if currency == "TRY":
        return body.replace(",", "\x00").replace(".", ",").replace("\x00", ".")
    return body


def fmt_money(amount, currency, decimals=2):
    """TRY: lira sign, dot thousands, comma decimals. USD: dollar sign, comma thousands."""
    v = round(float(amount), decimals)
    sign = "-" if v < 0 else ""
    body = _group("{:,.{d}f}".format(abs(v), d=decimals), currency)
    return "%s%s%s" % (sign, {"TRY": "₺", "USD": "$"}[currency], body)


def fmt_num(x, currency, decimals=2):
    v = round(float(x), decimals)
    return _group("{:,.{d}f}".format(v, d=decimals), currency)


def fmt_pct(x, currency, decimals=1):
    body = fmt_num(float(x) * 100, currency, decimals)
    return ("%%%s" % body) if currency == "TRY" else ("%s%%" % body)


# ---------------------------------------------------------------- reading

def _read(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read().strip()
    except FileNotFoundError:
        return None


def _load_json(path, label):
    raw = _read(path)
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except ValueError as exc:
        raise InputError("%s is not valid JSON: %s" % (label, exc))


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _need_num(d, key, label):
    if key not in d:
        raise InputError("%s: missing field %s" % (label, key))
    if not _is_num(d[key]):
        raise InputError("%s: field %s must be a finite number, got %r" % (label, key, d[key]))
    return float(d[key])


def validate_numbers(d):
    label = "numbers.json"
    if not isinstance(d, dict):
        raise InputError("%s must hold a JSON object" % label)
    if d.get("schema") != NUMBERS_SCHEMA:
        raise InputError("%s: schema must be %s, got %r" % (label, NUMBERS_SCHEMA, d.get("schema")))
    if d.get("currency") not in CURRENCIES:
        raise InputError("%s: currency must be TRY or USD, got %r" % (label, d.get("currency")))
    unit = d.get("unit")
    if not isinstance(unit, dict):
        raise InputError("%s: field unit must be an object" % label)
    for k in ("gross_price", "net_price", "variable_cost", "contribution", "margin", "tax_collected"):
        _need_num(unit, k, label + " unit")
    for k in ("fixed_monthly", "startup_cost", "year1_profit", "year1_after_startup", "cash_needed"):
        _need_num(d, k, label)
    be = d.get("break_even_units_per_day")
    if be is not None and not _is_num(be):
        raise InputError("%s: break_even_units_per_day must be a number or null" % label)
    pb = d.get("payback_months", "absent")
    if pb == "absent":
        raise InputError("%s: missing field payback_months (use null when not within 12 months)" % label)
    if pb is not None and (isinstance(pb, bool) or not isinstance(pb, int) or pb < 1):
        raise InputError("%s: payback_months must be a whole month >= 1 or null, got %r" % (label, pb))
    if "tax" in d and d["tax"] is not None and not isinstance(d["tax"], dict):
        raise InputError("%s: tax must be an object" % label)
    flags = d.get("red_flags", [])
    if not isinstance(flags, list) or not all(isinstance(f, str) for f in flags):
        raise InputError("%s: red_flags must be a list of strings" % label)
    sens = d.get("sensitivity", [])
    if not isinstance(sens, list):
        raise InputError("%s: sensitivity must be a list" % label)
    for row in sens:
        if not isinstance(row, dict) or not isinstance(row.get("case"), str) or not _is_num(
                row.get("year1_after_startup")):
            raise InputError("%s: each sensitivity row needs case and a numeric year1_after_startup" % label)
    return d


def validate_panel(d):
    label = "panel/tally.json"
    if not isinstance(d, dict):
        raise InputError("%s must hold a JSON object" % label)
    if d.get("schema") != PANEL_SCHEMA:
        raise InputError("%s: schema must be %s, got %r" % (label, PANEL_SCHEMA, d.get("schema")))
    for k in ("n_valid", "buy", "maybe", "no"):
        v = d.get(k)
        if isinstance(v, bool) or not isinstance(v, int) or v < 0:
            raise InputError("%s: %s must be a whole number >= 0, got %r" % (label, k, v))
    r = d.get("buy_rate")
    if not _is_num(r) or not 0.0 <= r <= 1.0:
        raise InputError("%s: buy_rate must be a number between 0 and 1, got %r" % (label, r))
    for k in ("by_segment", "reasons"):
        if k in d and not isinstance(d[k], dict):
            raise InputError("%s: %s must be an object" % (label, k))
    return d


# ---------------------------------------------------------------- gates

def _gate(name, status, value, threshold):
    return {"gate": name, "pass": status == "pass", "status": status, "value": value, "threshold": threshold}


def evaluate(d, thresholds=None, available_cash=None):
    """Return the verdict payload for workspace d. Raises InputError on bad input."""
    t = thresholds or Thresholds()
    if available_cash is not None and (not _is_num(available_cash) or available_cash < 0):
        raise InputError("--available-cash must be a number >= 0")
    missing = [f for f in REQUIRED if _read(os.path.join(d, f)) is None]
    numbers = _load_json(os.path.join(d, "numbers.json"), "numbers.json")
    if numbers is not None:
        validate_numbers(numbers)
    panel = _load_json(os.path.join(d, "panel", "tally.json"), "panel/tally.json")
    if panel is not None:
        validate_panel(panel)

    cur = numbers["currency"] if numbers else ""
    money = (lambda x: fmt_money(x, cur)) if numbers else (lambda x: "%g" % x)
    gates, warnings = [], []

    if numbers:
        y = float(numbers["year1_after_startup"])
        gates.append(_gate("year1_after_startup", "pass" if y > t.min_year1_after_startup else "fail",
                           money(y), "> %s" % money(t.min_year1_after_startup)))
        pb = numbers["payback_months"]
        if pb is None:
            gates.append(_gate("payback_months", "fail", "not within 12 months",
                               "<= %d months" % t.max_payback_months))
        else:
            gates.append(_gate("payback_months", "pass" if pb <= t.max_payback_months else "fail",
                               "month %d" % pb, "<= %d months" % t.max_payback_months))
        need = float(numbers["cash_needed"])
        if available_cash is None:
            gates.append(_gate("cash_needed", "unknown", "%s needed, available cash not given" % money(need),
                               "<= available cash (--available-cash)"))
        else:
            gates.append(_gate("cash_needed", "pass" if need <= float(available_cash) else "fail",
                               "%s needed" % money(need), "<= %s available" % money(float(available_cash))))
        if y > 0 and (pb is None or pb > 12):
            warnings.append("numbers.json looks inconsistent: year1_after_startup is positive but payback is %s; "
                            "rerun launch-unit-economics." % ("null" if pb is None else "month %d" % pb))
        if y <= 0 and pb is not None and pb <= 12:
            warnings.append("numbers.json looks inconsistent: payback is month %d but year1_after_startup is not "
                            "positive; rerun launch-unit-economics." % pb)
    else:
        for name in ("year1_after_startup", "payback_months", "cash_needed"):
            gates.append(_gate(name, "unknown", "numbers.json missing", ""))

    pct = (lambda x: fmt_pct(x, cur)) if cur else (lambda x: "%.1f%%" % (x * 100))
    if panel:
        r = float(panel["buy_rate"])
        gates.append(_gate("panel_buy_rate", "pass" if r >= t.min_buy_rate else "fail",
                           "%s (%s)" % (pct(r), PANEL_LABEL), ">= %s" % pct(t.min_buy_rate)))
        n = panel["n_valid"]
        gates.append(_gate("panel_n_valid", "pass" if n >= t.min_panel_n else "fail", str(n),
                           ">= %d" % t.min_panel_n))
        pc = panel.get("currency")
        if numbers and pc and pc != cur:
            warnings.append("panel currency %s differs from numbers currency %s." % (pc, cur))
    else:
        gates.append(_gate("panel_buy_rate", "unknown", "no panel/tally.json", ">= %s" % pct(t.min_buy_rate)))
        gates.append(_gate("panel_n_valid", "unknown", "no panel/tally.json", ">= %d" % t.min_panel_n))

    if missing:
        verdict = "Incomplete"
    else:
        verdict = "Profitable"

        def cap(v):
            return v if RANK[v] < RANK[verdict] else verdict

        if any(g["status"] == "fail" for g in gates):
            verdict = cap("Not yet")
        if any(g["status"] == "unknown" and not g["gate"].startswith("panel_") for g in gates):
            verdict = cap("Not yet")
        if panel is None:
            verdict = cap("Not yet (unvalidated)")

    return {"verdict": verdict, "gates": gates, "missing": missing, "currency": cur, "warnings": warnings,
            "thresholds": t.as_dict(), "_numbers": numbers, "_panel": panel}


def public(result):
    return {k: v for k, v in result.items() if not k.startswith("_")}


# ---------------------------------------------------------------- markdown

HEADING = re.compile(r"^(#{1,6})(\s)")
FENCE = re.compile(r"^\s*(```|~~~)")


def strip_h1(text, levels=1):
    """Drop a leading H1 and demote headings outside code fences by `levels`."""
    lines = text.splitlines()
    while lines and not lines[0].strip():
        lines.pop(0)
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
    out, fenced = [], False
    for line in lines:
        if FENCE.match(line):
            fenced = not fenced
            out.append(line)
            continue
        m = None if fenced else HEADING.match(line)
        if m:
            depth = min(6, len(m.group(1)) + levels)
            line = "#" * depth + line[len(m.group(1)):]
        out.append(line)
    return "\n".join(out).strip()


def _title(d, numbers):
    idea = _read(os.path.join(d, "idea.md"))
    if idea:
        first = idea.splitlines()[0]
        if first.startswith("# ") and first[2:].strip():
            return first[2:].strip()
    if numbers and isinstance(numbers.get("inputs"), dict) and numbers["inputs"].get("business"):
        return str(numbers["inputs"]["business"])
    return "Your business"


STATUS = {"pass": "pass", "fail": "FAIL", "unknown": "unknown"}


def _gate_table(result):
    rows = ["| Gate | Status | Value | Threshold |", "| --- | --- | --- | --- |"]
    for g in result["gates"]:
        rows.append("| %s | %s | %s | %s |" % (g["gate"], STATUS[g["status"]], g["value"], g["threshold"] or "-"))
    return rows


def _key_numbers(n):
    cur = n["currency"]
    u = n["unit"]
    unit_name = "unit"
    if isinstance(n.get("inputs"), dict) and n["inputs"].get("unit"):
        unit_name = str(n["inputs"]["unit"])
    tax = n.get("tax") or {}
    be = n.get("break_even_units_per_day")
    pb = n["payback_months"]
    rows = ["| Key number | Value |", "| --- | ---: |",
            "| Price per %s (gross) | %s |" % (unit_name, fmt_money(u["gross_price"], cur)),
            "| Price per %s (net of tax) | %s |" % (unit_name, fmt_money(u["net_price"], cur)),
            "| Variable cost per %s | %s |" % (unit_name, fmt_money(u["variable_cost"], cur)),
            "| Contribution per %s | %s (%s margin) |" % (unit_name, fmt_money(u["contribution"], cur),
                                                         fmt_pct(u["margin"], cur)),
            "| Tax collected per %s (not revenue) | %s |" % (unit_name, fmt_money(u["tax_collected"], cur)),
            "| Fixed cost per month | %s |" % fmt_money(n["fixed_monthly"], cur),
            "| Startup spend | %s |" % fmt_money(n["startup_cost"], cur),
            "| Break-even | %s |" % ("never at this price and cost" if be is None
                                     else "%s a day (unit: %s)" % (fmt_num(be, cur), unit_name)),
            "| Year 1 operating profit | %s |" % fmt_money(n["year1_profit"], cur),
            "| Year 1 after startup spend | %s |" % fmt_money(n["year1_after_startup"], cur),
            "| Cash needed before it pays for itself | %s |" % fmt_money(n["cash_needed"], cur),
            "| Startup spend earned back | %s |" % ("month %d" % pb if pb is not None else "not within 12 months")]
    out = rows + [""]
    if tax:
        rate = tax.get("rate")
        rate_txt = fmt_pct(rate, cur) if _is_num(rate) else "not given"
        out.append("Tax: %s at %s, price %s tax, rate as of %s. Confirm the rate for this product and market before "
                   "you rely on it." % (tax.get("kind", "?"), rate_txt,
                                        "includes" if tax.get("price_includes_tax") else "excludes",
                                        tax.get("as_of", "unknown date")))
        out.append("")
    sens = n.get("sensitivity") or []
    if sens:
        out += ["| Sensitivity case | Year 1 after startup |", "| --- | ---: |"]
        out += ["| %s | %s |" % (s["case"], fmt_money(s["year1_after_startup"], cur)) for s in sens]
        out.append("")
    return out


def _panel_section(d, panel, cur):
    L = ["Label: **%s**. These are model answers, never customer evidence or testimonials." % PANEL_LABEL, "",
         "| Panel | Count |", "| --- | ---: |",
         "| Valid answers | %d |" % panel["n_valid"],
         "| Buy | %d |" % panel["buy"], "| Maybe | %d |" % panel["maybe"], "| No | %d |" % panel["no"],
         "| Buy rate | %s |" % (fmt_pct(panel["buy_rate"], cur) if cur else "%.1f%%" % (panel["buy_rate"] * 100)),
         ""]
    seg = panel.get("by_segment") or {}
    if seg:
        L += ["| Segment | n | Buy |", "| --- | ---: | ---: |"]
        for name in sorted(seg):
            s = seg[name] if isinstance(seg[name], dict) else {}
            L.append("| %s%s | %s | %s |" % (name, " (thin)" if s.get("thin") else "", s.get("n", "?"),
                                             s.get("buy", "?")))
        L.append("")
    reasons = panel.get("reasons") or {}
    if reasons:
        top = sorted(reasons.items(), key=lambda kv: (-kv[1] if _is_num(kv[1]) else 0, kv[0]))[:5]
        L.append("Top reasons: " + ", ".join("%s (%s)" % (k, v) for k, v in top) + ".")
        L.append("")
    pitch = _read(os.path.join(d, "panel", "pitch.md"))
    if pitch:
        L += ["### The pitch the panel saw", "", strip_h1(pitch, levels=2), ""]
    return L


def _next_steps(result, not_done):
    steps = []
    for f in result["missing"]:
        steps.append("Create %s: run %s." % (f, REQUIRED_SOURCE[f]))
    for g in result["gates"]:
        if g["status"] == "fail":
            if g["gate"] in ("year1_after_startup", "payback_months"):
                steps.append("Gate %s fails (%s): rework price, cost, volume or startup spend in stage numbers, "
                             "then compile again." % (g["gate"], g["value"]))
            elif g["gate"] == "cash_needed":
                steps.append("Cash gap: %s against %s. Lower startup spend or raise the gap before launch."
                             % (g["value"], g["threshold"]))
            else:
                steps.append("Panel gate %s fails (%s): change the offer or pitch, rerun the panel with the same "
                             "seed, and plan a real test." % (g["gate"], g["value"]))
    if any(g["gate"] == "cash_needed" and g["status"] == "unknown" and result["_numbers"] for g in result["gates"]):
        steps.append("Give the cash you can put in: rerun with --available-cash.")
    if result["_panel"] is None:
        steps.append("Run the buyer panel (stage evidence: synthetic-buyer-panel); until then the verdict is "
                     "unvalidated.")
    for name, heading, source in not_done:
        if name == "panel/tally.json":
            continue
        steps.append("Fill %s (%s): run %s." % (heading, name, source))
    return steps


def build_documents(d, result):
    n, panel = result["_numbers"], result["_panel"]
    cur = result["currency"]
    title = _title(d, n)
    L = ["# %s: business plan" % title, "", "**Verdict: %s**" % result["verdict"], ""]
    L += _gate_table(result) + [""]
    t = result["thresholds"]
    if t.get("reason"):
        L += ["Thresholds changed from the defaults: %s. Reason: %s" % (
            ", ".join("%s=%s" % (k, t[k]) for k in Thresholds.DEFAULTS), t["reason"]), ""]
    for w in result["warnings"]:
        L.append("- Warning: %s" % w)
    if result["warnings"]:
        L.append("")
    if n:
        L += ["## Key numbers", ""] + _key_numbers(n)
        if n.get("red_flags"):
            L += ["Red flags from the numbers:", ""] + ["- %s" % f for f in n["red_flags"]] + [""]
    idea = _read(os.path.join(d, "idea.md"))
    if idea:
        L += ["## The idea", "", strip_h1(idea), ""]
    not_done = []
    for fname, heading, source in SECTIONS:
        if fname == "panel/tally.json":
            if panel:
                L += ["## %s" % heading, ""] + _panel_section(d, panel, cur)
            else:
                not_done.append((fname, heading, source))
            continue
        text = _read(os.path.join(d, fname))
        if text:
            L += ["## %s" % heading, "", strip_h1(text), ""]
        else:
            not_done.append((fname, heading, source))
    steps = _next_steps(result, not_done)
    if steps:
        L += ["## Not done yet", ""] + ["- %s" % s for s in steps] + [""]
    L.append(DISCLAIMER)
    plan = "\n".join(L) + "\n"

    S = ["# %s: summary" % title, "", "**Verdict: %s**" % result["verdict"], ""]
    order = {"fail": 0, "unknown": 1, "pass": 2}
    for g in sorted(result["gates"], key=lambda g: order[g["status"]]):
        S.append("- %s %s: %s (threshold %s)" % (STATUS[g["status"]], g["gate"], g["value"], g["threshold"] or "-"))
    S.append("")
    if n:
        u = n["unit"]
        S.append("Each unit earns %s before fixed costs (%s margin). Year 1 after startup spend: %s. Cash needed: %s."
                 % (fmt_money(u["contribution"], cur), fmt_pct(u["margin"], cur),
                    fmt_money(n["year1_after_startup"], cur), fmt_money(n["cash_needed"], cur)))
        S.append("")
        for f in (n.get("red_flags") or [])[:3]:
            S.append("- Red flag: %s" % f)
        if n.get("red_flags"):
            S.append("")
    if panel:
        S.append("Buyer panel: %d of %d simulated buyers buy (%s); this is a simulated upper bound, not customers."
                 % (panel["buy"], panel["n_valid"],
                    fmt_pct(panel["buy_rate"], cur) if cur else "%.1f%%" % (panel["buy_rate"] * 100)))
    else:
        S.append("No buyer panel yet: nothing here is validated, not even by simulated buyers.")
    S.append("")
    for w in result["warnings"]:
        S.append("- Warning: %s" % w)
    if result["warnings"]:
        S.append("")
    if steps:
        S += ["Next: %s" % steps[0], ""]
    S.append(DISCLAIMER)
    summary = "\n".join(S) + "\n"

    verdict_json = json.dumps(public(result), ensure_ascii=False, indent=1) + "\n"
    return {"business-plan.md": plan, "summary.md": summary, "verdict.json": verdict_json}


# ---------------------------------------------------------------- writing

def _check_date(s):
    if not re.match(r"^\d{6}$", s or ""):
        raise InputError("--date must be DDMMYY, got %r" % s)
    try:
        datetime.datetime.strptime(s, "%d%m%y")
    except ValueError:
        raise InputError("--date %s is not a real date (DDMMYY)" % s)
    return s


def write_outputs(d, docs, date):
    """Move existing outputs to _versions/<date>-<n>/, then write. Returns (status, version_dir)."""
    current = {name: _read(os.path.join(d, name)) for name in OUTPUTS}
    if all(current[name] is not None and current[name] == docs[name].strip() for name in OUTPUTS):
        return "unchanged", None
    vdir = None
    if any(v is not None for v in current.values()):
        base = os.path.join(d, "_versions")
        os.makedirs(base, exist_ok=True)
        taken = []
        for entry in os.listdir(base):
            m = re.match(r"^%s-(\d+)$" % re.escape(date), entry)
            if m:
                taken.append(int(m.group(1)))
        vdir = os.path.join(base, "%s-%d" % (date, max(taken) + 1 if taken else 1))
        os.makedirs(vdir)
        for name in OUTPUTS:
            if current[name] is not None:
                os.replace(os.path.join(d, name), os.path.join(vdir, name))
    for name in OUTPUTS:
        with open(os.path.join(d, name), "w", encoding="utf-8") as fh:
            fh.write(docs[name])
    return "written", vdir


# ---------------------------------------------------------------- cli

def build_parser():
    ap = argparse.ArgumentParser(description="Compile founder/<slug>/ into a business plan with a coded verdict.",
                                 epilog="Defaults: year1_after_startup > 0, payback <= 12 months, cash_needed <= "
                                        "available cash, panel buy_rate >= 0.25 with n_valid >= 20.")
    ap.add_argument("--dir", help="workspace folder, for example founder/acme")
    ap.add_argument("--slug", help="workspace slug under --root (used when --dir is not given)")
    ap.add_argument("--root", default="founder", help="root for --slug (default: founder)")
    ap.add_argument("--available-cash", type=float, default=None,
                    help="cash the founder can put in, same currency as numbers.json; without it the cash gate is "
                         "unknown and the verdict is at most Not yet")
    ap.add_argument("--min-year1", type=float, default=0.0, help="year1_after_startup must be above this (default 0)")
    ap.add_argument("--max-payback", type=int, default=12, help="payback month must be at most this, 1-12 (default 12)")
    ap.add_argument("--min-buy-rate", type=float, default=0.25, help="panel buy rate floor (default 0.25)")
    ap.add_argument("--min-panel-n", type=int, default=20, help="panel valid answers floor (default 20)")
    ap.add_argument("--threshold-reason", default="", help="required when any threshold differs from the default")
    ap.add_argument("--date", default=None, help="version folder date as DDMMYY (default: today)")
    ap.add_argument("--check", action="store_true", help="print the verdict only, write nothing; exit 0 if Profitable")
    ap.add_argument("--json", action="store_true", help="print the verdict payload as JSON")
    return ap


def main(argv=None):
    a = build_parser().parse_args(argv)
    try:
        d = a.dir or (os.path.join(a.root, a.slug) if a.slug else None)
        if not d:
            raise InputError("give --dir founder/<slug> or --slug <slug>")
        if not os.path.isdir(d):
            raise InputError("no workspace folder %s; run the earlier founder stages first" % d)
        t = Thresholds(a.min_year1, a.max_payback, a.min_buy_rate, a.min_panel_n, a.threshold_reason.strip())
        if t.changed() and not t.reason:
            raise InputError("thresholds changed (%s): add --threshold-reason with the reason"
                             % ", ".join(t.changed()))
        if a.available_cash is not None and (not math.isfinite(a.available_cash) or a.available_cash < 0):
            raise InputError("--available-cash must be a number >= 0")
        date = _check_date(a.date) if a.date else datetime.date.today().strftime("%d%m%y")
        result = evaluate(d, t, a.available_cash)
        docs = None if a.check else build_documents(d, result)
    except InputError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2

    if a.check:
        if a.json:
            print(json.dumps(public(result), ensure_ascii=False, indent=1))
        else:
            print("Verdict: %s" % result["verdict"])
            for g in result["gates"]:
                print("  %-7s %s: %s (threshold %s)" % (STATUS[g["status"]], g["gate"], g["value"],
                                                       g["threshold"] or "-"))
            for f in result["missing"]:
                print("  missing %s" % f)
            for w in result["warnings"]:
                print("  warning: %s" % w)
        return 0 if result["verdict"] == "Profitable" else 1

    status, vdir = write_outputs(d, docs, date)
    if a.json:
        print(json.dumps(public(result), ensure_ascii=False, indent=1))
    elif status == "unchanged":
        print("Verdict: %s. Outputs unchanged in %s" % (result["verdict"], d))
    else:
        print("Verdict: %s. Wrote %s%s" % (result["verdict"], ", ".join(os.path.join(d, n) for n in OUTPUTS),
                                           "; previous outputs in %s" % vdir if vdir else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
