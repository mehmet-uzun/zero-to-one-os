#!/usr/bin/env python3
"""Audit an alert rule set for noise, duplicates, coverage gaps and missing runbooks.

Report first, change second: run without --output, review the report with the
on-call team, then run with --output to write a conservatively adjusted copy.
The adjusted copy only (a) adds `for: 5m` where an alert has no `for`,
(b) drops exact duplicates, (c) adds a `review` annotation listing the findings.
Thresholds and severities are never changed automatically.

Input: Prometheus-style rule groups as JSON ({"groups":[{"name":..,"rules":[..]}]})
or a flat {"alerts":[..]} list. YAML is read when PyYAML is installed; otherwise
convert first with any YAML tool, for example:
  yq -o=json '.' rules.yml > rules.json
  ruby -ryaml -rjson -e 'puts JSON.pretty_generate(YAML.load_file(ARGV[0]))' rules.yml > rules.json
Optional --history JSON: {"AlertName": {"fires_per_day": 12, "false_positive_rate": 0.4, "actioned_rate": 0.2}}

Usage:
  python3 alert_optimizer.py --input rules.json                       # report only
  python3 alert_optimizer.py --input rules.json --history hist.json --format json > report.json
  python3 alert_optimizer.py --input rules.json --output rules.optimized.json
  python3 alert_optimizer.py --self-test
Exit: 1 if any HIGH finding (missing error or latency coverage for a service, or a paging alert that is
mostly noise), else 0; 2 input error.
"""
import argparse
import copy
import json
import re
import sys
from collections import defaultdict

PAGE = {"critical", "page", "high", "sev1", "p1"}
SIGNALS = {
    "latency": re.compile(r"duration|latency|_bucket|response_time|_seconds_(sum|count)\b", re.I),
    "errors": re.compile(r"5\.\.|5xx|error|fail|exception", re.I),
    "traffic": re.compile(r"requests_total|_requests\b|rps|qps|throughput", re.I),
    "saturation": re.compile(r"cpu|memory|mem_|disk|filesystem|queue|connections|saturation|lag", re.I),
}
CAUSE = re.compile(r"\b(cpu|memory|mem|load|disk_io|goroutines|threads)\w*", re.I)


def load(path):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    try:
        return json.loads(text)
    except ValueError:
        try:
            import yaml  # optional
        except ImportError:
            raise ValueError("input is not JSON and PyYAML is not installed; convert the YAML to JSON first (see --help)")
        return yaml.safe_load(text)


def flatten(doc):
    """Return [(group, rule)] for alerting rules only."""
    out = []
    if isinstance(doc, dict) and "groups" in doc:
        for g in doc["groups"] or []:
            for r in g.get("rules", []) or []:
                if "alert" in r:
                    out.append((g.get("name", "-"), r))
    elif isinstance(doc, dict):
        for r in doc.get("alerts", doc.get("rules", [])) or []:
            if "alert" in r or "name" in r:
                out.append(("-", r))
    return out


def seconds(d):
    m = re.fullmatch(r"\s*(\d+)\s*([smhd])\s*", str(d or ""))
    return int(m.group(1)) * {"s": 1, "m": 60, "h": 3600, "d": 86400}[m.group(2)] if m else 0


def service_of(rule):
    labels = rule.get("labels", {}) or {}
    if labels.get("service"):
        return labels["service"]
    m = re.search(r'(?:service|job|app)\s*=~?\s*"([^"]+)"', rule.get("expr", ""))
    return m.group(1) if m else "unknown"


def analyze(rules, history):
    findings = []
    name = lambda r: r.get("alert") or r.get("name") or "?"

    def add(level, code, alert, msg):
        findings.append({"level": level, "code": code, "alert": alert, "message": msg})

    signatures = defaultdict(list)
    coverage = defaultdict(set)
    pages = 0
    for group, r in rules:
        expr = re.sub(r"\s+", " ", str(r.get("expr", ""))).strip()
        sev = str((r.get("labels") or {}).get("severity", "")).lower()
        ann = r.get("annotations") or {}
        n = name(r)
        burn_alert = bool(re.search(r"slo:|burn|error_?budget", expr + " " + n, re.I))
        if sev in PAGE and not burn_alert:
            pages += 1
        if seconds(r.get("for")) == 0 and "absent(" not in expr and not burn_alert:
            add("MEDIUM", "no_for", n, "no `for:`; a single bad scrape fires it (flapping). Add `for: 5m` or use multi-window burn-rate logic")
        elif 0 < seconds(r.get("for")) < 60:
            add("LOW", "short_for", n, f"`for: {r.get('for')}` is under 1 minute")
        if not sev:
            add("MEDIUM", "no_severity", n, "no severity label; routing cannot decide page vs ticket")
        if not ann.get("runbook_url") and not ann.get("runbook"):
            add("MEDIUM", "no_runbook", n, "no runbook link; every alert needs a first action")
        if not (ann.get("summary") or ann.get("description")):
            add("LOW", "no_summary", n, "no summary/description annotation")
        if sev in PAGE and CAUSE.search(expr) and not SIGNALS["errors"].search(expr) and "predict_linear" not in expr:
            add("MEDIUM", "cause_based_page", n, "pages on a cause (CPU, memory, load) rather than a user-facing symptom; make it a ticket or dashboard panel")
        h = history.get(n, {})
        fpr, fpd, acted = h.get("false_positive_rate"), h.get("fires_per_day"), h.get("actioned_rate")
        if fpr is not None and fpr > 0.3:
            add("HIGH" if sev in PAGE else "MEDIUM", "false_positives", n, f"{fpr:.0%} false positives")
        if fpd is not None and fpd > 10:
            add("HIGH" if sev in PAGE else "MEDIUM", "too_frequent", n, f"fires {fpd} times per day")
        if acted is not None and acted < 0.5:
            add("MEDIUM", "not_actionable", n, f"only {acted:.0%} of firings led to an action")
        labels = {k: v for k, v in (r.get("labels") or {}).items() if k in ("service", "severity", "team")}
        signatures[f"{expr}|{json.dumps(labels, sort_keys=True)}"].append(n)
        svc = service_of(r)
        for sig, rx in SIGNALS.items():
            if rx.search(expr) or rx.search(n):
                coverage[svc].add(sig)
    for sig, names in signatures.items():
        if len(names) > 1:
            add("MEDIUM", "duplicate", ", ".join(names), "identical expression and key labels; keep one")
    for svc, sigs in sorted(coverage.items()):
        for missing in ("errors", "latency"):
            if missing not in sigs and svc != "unknown":
                add("HIGH", f"no_{missing}_alert", svc, f"service `{svc}` has no {missing} alert (golden signal)")
    if len(rules) >= 5 and pages / len(rules) > 0.3:
        add("MEDIUM", "too_many_pages", "-", f"{pages} of {len(rules)} alerts page; reserve paging for user-facing urgency")
    if rules and not any(re.search(r"burn|slo:|error_budget", str(r.get("expr", "")) + name(r), re.I) for _, r in rules):
        add("LOW", "no_slo_burn_alerts", "-", "no SLO burn-rate alerts; consider replacing threshold alerts on error rate with them")
    return findings, {k: sorted(v) for k, v in coverage.items()}


def optimize(doc, findings):
    out = copy.deepcopy(doc)
    by_alert = defaultdict(list)
    for f in findings:
        by_alert[f["alert"]].append(f["code"])
    seen = set()

    def fix(rules):
        kept = []
        for r in rules:
            if "alert" not in r:
                kept.append(r)
                continue
            sig = (re.sub(r"\s+", " ", str(r.get("expr", ""))), json.dumps(r.get("labels", {}), sort_keys=True))
            if sig in seen:
                continue
            seen.add(sig)
            is_burn = re.search(r"slo:|burn|error_?budget", str(r.get("expr", "")) + " " + r["alert"], re.I)
            if seconds(r.get("for")) == 0 and "absent(" not in str(r.get("expr", "")) and not is_burn:
                r["for"] = "5m"
            codes = by_alert.get(r["alert"])
            if codes:
                r.setdefault("annotations", {})["review"] = "alert_optimizer: " + ", ".join(sorted(set(codes)))
            kept.append(r)
        return kept

    if "groups" in out:
        for g in out["groups"]:
            g["rules"] = fix(g.get("rules", []))
    else:
        key = "alerts" if "alerts" in out else "rules"
        out[key] = fix(out.get(key, []))
    return out


SELF_TEST = {"groups": [{"name": "t", "rules": [
    {"alert": "HighCPU", "expr": "cpu_usage_percent > 70", "labels": {"severity": "critical", "service": "api"}},
    {"alert": "HighCPU2", "expr": "cpu_usage_percent > 70", "labels": {"severity": "critical", "service": "api"}},
    {"alert": "ApiErrors", "expr": 'sum(rate(http_requests_total{service="api",code=~"5.."}[5m])) / sum(rate(http_requests_total{service="api"}[5m])) > 0.01',
     "for": "5m", "labels": {"severity": "page", "service": "api"}, "annotations": {"summary": "x", "runbook_url": "https://runbooks.example.com/api-errors"}},
]}]}


def self_test():
    rules = flatten(SELF_TEST)
    findings, _ = analyze(rules, {"HighCPU": {"false_positive_rate": 0.6}})
    codes = {f["code"] for f in findings}
    expected = {"no_for", "no_runbook", "cause_based_page", "duplicate", "no_latency_alert", "false_positives"}
    opt = optimize(SELF_TEST, findings)
    ok = expected <= codes and len(opt["groups"][0]["rules"]) == 2 and opt["groups"][0]["rules"][0]["for"] == "5m"
    print(f"codes: {sorted(codes)}")
    print("SELF-TEST PASS" if ok else f"SELF-TEST FAIL (missing {sorted(expected - codes)})")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", help="rule file (JSON, or YAML with PyYAML)")
    ap.add_argument("--history", help="JSON with per-alert firing history")
    ap.add_argument("--output", help="write the adjusted rule set here (after reviewing the report)")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.input:
        ap.error("--input is required")
    try:
        doc = load(args.input)
        history = json.load(open(args.history, encoding="utf-8")) if args.history else {}
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    rules = flatten(doc)
    findings, coverage = analyze(rules, history)
    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    findings.sort(key=lambda f: (order[f["level"]], f["code"], f["alert"]))
    if args.format == "json":
        print(json.dumps({"alerts": len(rules), "coverage": coverage, "findings": findings}, indent=2))
    else:
        print(f"Alert audit: {len(rules)} alerting rule(s), {len(findings)} finding(s)")
        for svc, sigs in sorted(coverage.items()):
            print(f"  coverage {svc}: {', '.join(sigs) or 'none'}")
        for f in findings:
            print(f"  [{f['level']}] {f['code']} {f['alert']}: {f['message']}")
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            json.dump(optimize(doc, findings), fh, indent=2)
        print(f"wrote {args.output} (only `for`, duplicates and review annotations changed)", file=sys.stderr)
    return 1 if any(f["level"] == "HIGH" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
