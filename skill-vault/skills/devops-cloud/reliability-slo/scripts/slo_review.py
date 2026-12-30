#!/usr/bin/env python3
"""Review SLO documents (markdown, YAML or JSON) for the common defects.

FAIL (definitely wrong):
  no_target            no target percentage found
  target_too_high      target >= 99.99% (needs multi-region failover and a team to run it; document the plan or lower it)
  window_too_short     window < 7 days (noise dominates)
  no_sli_definition    no numerator/denominator (or good/valid events) definition
  placeholder          `<must define>` or `<...>` placeholders still present
  no_owner             no owner field
  no_error_budget_policy  no policy link or policy section
  system_metric_as_sli CPU, memory or disk usage used as the SLI
WARN (probably wrong):
  target_too_low       target <= 99.0% (often the wrong SLI, or users will notice)
  no_window            no window found
  window_too_long      window > 90 days (feedback too slow)
  no_burn_rate_alerts  no burn-rate alerting mentioned

Usage:
  python3 slo_review.py --slo-doc docs/slos/
  python3 slo_review.py --slo-doc docs/slos/checkout.yaml --format json
  python3 slo_review.py --sample          # audits an intentionally flawed embedded document
Exit: 1 if any FAIL, else 0; 2 path not found.
"""
import argparse
import json
import os
import re
import sys

SYSTEM_METRICS = re.compile(r"\b(cpu|memory|mem|disk)[_ ]?(usage|utili[sz]ation|used|percent|util)\b", re.I)
PLACEHOLDER = re.compile(r"<(?!https?:)(must define|[a-z][^<>\n]{0,60})>", re.I)

SAMPLE = """# Checkout SLO
target: 99.995%
window_days: 28
sli: cpu_usage below 80%
owner: <must define>
"""


def find_target(text):
    m = re.search(r"target(?:_percent)?[\"']?\s*[:=]\s*[\"']?(\d+(?:\.\d+)?)", text, re.I) or \
        re.search(r"\btarget\b[^\n\d]{0,20}(\d{2}(?:\.\d+)?)\s*%", text, re.I)
    return float(m.group(1)) if m else None


def find_window(text):
    m = re.search(r"window[_ -]?days[\"']?\s*[:=]\s*[\"']?(\d+)", text, re.I) or \
        re.search(r"\b(\d+)[- ]?(?:day|d)\b[^\n]{0,20}window|window[^\n]{0,30}?\b(\d+)[- ]?(?:days?|d)\b", text, re.I)
    if not m:
        return None
    return int(next(g for g in m.groups() if g))


def sli_lines(text):
    return [ln for ln in text.splitlines() if re.search(r"\b(sli|numerator|denominator|good|valid)\b", ln, re.I)]


def audit_text(text):
    f = []
    target = find_target(text)
    window = find_window(text)
    if target is None:
        f.append(("FAIL", "no_target", "no target percentage found"))
    elif target >= 99.99:
        f.append(("FAIL", "target_too_high", f"target {target}% needs multi-region failover and dedicated operations; document that investment or lower the target"))
    elif target <= 99.0:
        f.append(("WARN", "target_too_low", f"target {target}% is low for a user-facing service; check the SLI choice"))
    if window is None:
        f.append(("WARN", "no_window", "no compliance window found (28 days is a good default)"))
    elif window < 7:
        f.append(("FAIL", "window_too_short", f"window {window}d < 7d: statistical noise dominates"))
    elif window > 90:
        f.append(("WARN", "window_too_long", f"window {window}d > 90d: feedback too slow for engineering decisions"))
    low = text.lower()
    if not re.search(r"numerator|denominator|good events|valid events", low):
        f.append(("FAIL", "no_sli_definition", "no SLI numerator/denominator (good events / valid events) definition"))
    if PLACEHOLDER.search(text):
        f.append(("FAIL", "placeholder", f"placeholder still present: {PLACEHOLDER.search(text).group(0)}"))
    if not re.search(r"\bowner\b\s*[:=-]", low):
        f.append(("FAIL", "no_owner", "no owner field"))
    if not re.search(r"policy(_doc)?\s*[:=]\s*\S|error budget policy", low) or re.search(r"policy(_doc)?\s*[:=]\s*[\"']?<", low):
        f.append(("FAIL", "no_error_budget_policy", "no error budget policy link or section (what changes when the budget burns?)"))
    if any(SYSTEM_METRICS.search(ln) for ln in sli_lines(text)):
        f.append(("FAIL", "system_metric_as_sli", "CPU, memory or disk usage used as the SLI: users do not feel CPU; measure requests, latency or freshness"))
    if not re.search(r"burn[ _-]?rate|error_budget_calculator|fast_burn", low):
        f.append(("WARN", "no_burn_rate_alerts", "no multi-window burn-rate alerting referenced"))
    return f


def walk(path):
    if os.path.isfile(path):
        yield path
        return
    for root, _, files in os.walk(path):
        for name in sorted(files):
            if name.endswith((".md", ".yaml", ".yml", ".json")):
                yield os.path.join(root, name)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--slo-doc", help="file or directory")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    ap.add_argument("--sample", action="store_true")
    args = ap.parse_args()
    if args.sample:
        results = [{"path": "<sample>", "findings": audit_text(SAMPLE)}]
    else:
        if not args.slo_doc:
            ap.error("--slo-doc is required (or --sample)")
        if not os.path.exists(args.slo_doc):
            print(f"ERROR: not found: {args.slo_doc}", file=sys.stderr)
            return 2
        results = []
        for p in walk(args.slo_doc):
            with open(p, encoding="utf-8", errors="replace") as fh:
                results.append({"path": p, "findings": audit_text(fh.read())})
    fails = sum(1 for r in results for x in r["findings"] if x[0] == "FAIL")
    if args.format == "json":
        print(json.dumps(results, indent=2))
    else:
        warns = sum(1 for r in results for x in r["findings"] if x[0] == "WARN")
        print(f"SLO review: {len(results)} document(s), {fails} FAIL, {warns} WARN")
        for r in results:
            if not r["findings"]:
                print(f"PASS {r['path']}")
                continue
            print(f"== {r['path']}")
            for level, code, msg in r["findings"]:
                print(f"   [{level}] {code}: {msg}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
