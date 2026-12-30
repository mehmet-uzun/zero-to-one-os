#!/usr/bin/env python3
"""Backlink report gate (stdlib only). Run BEFORE showing any backlink report.

Usage: python3 validate_backlink_report.py --report report.json [--json]
Exit code: 0 for PASS or REVIEW, 1 for FAIL (do not present the report), 2 for unreadable input.

Report JSON keys (all optional except where a rule needs them):
  paid_index_data, metrics_api_data, search_console_data, export_data:  scoreable sources (dict with data, or list)
  crawl_graph_data:   open web-graph rank/presence signals (NOT scoreable)
  verify_data:        output of verify_backlinks.py --json
  outbound_domains:   domains the audited site links to (for reciprocal detection)
  scoring_factors:    {"total_factors": 7, "factors_with_data": N, "score": number|null}
  findings:           [{"title", "source", "confidence", "score"?, "value"?}]
Rules enforced:
  1. numeric score needs >= 4 of 7 factors with data
  2. numeric score needs at least one scoreable source (open graph alone is never enough)
  3. findings with source "not-assessed" carry no number
  4. verify summary matches the result rows; social or JS pages are never "link_removed"
  5. every finding names a source (warning when missing)
  6. reciprocal links (site links out AND the domain links back) are flagged
"""
import argparse
import json
import sys
from urllib.parse import urlparse

SCOREABLE = ("paid_index_data", "metrics_api_data", "search_console_data", "export_data")
UNMEASURED = ("not-assessed", "not_assessed")
SOCIAL = ("instagram.com", "facebook.com", "twitter.com", "x.com", "tiktok.com", "linkedin.com", "pinterest.com", "youtube.com", "reddit.com")


def is_num(v):
    if v is None or isinstance(v, bool):
        return False
    if isinstance(v, (int, float)):
        return True
    try:
        float(str(v).strip())
        return True
    except ValueError:
        return False


def issue(sev, field, msg, fix=None):
    d = {"severity": sev, "field": field, "message": msg}
    if fix:
        d["fix"] = fix
    return d


def check_factors(sf):
    out = []
    if isinstance(sf, dict) and is_num(sf.get("score")) and sf.get("factors_with_data", 0) < 4:
        out.append(issue("error", "health_score", "numeric score %s with only %s/%s factors measured" % (
            sf.get("score"), sf.get("factors_with_data", 0), sf.get("total_factors", 7)),
            "report INSUFFICIENT DATA and list the factors that were measured"))
    return out


def check_sources(rep):
    out = []
    score = (rep.get("scoring_factors") or {}).get("score")
    present = [k for k in SCOREABLE if rep.get(k)]
    if is_num(score) and not present:
        out.append(issue("error", "health_score",
                         "numeric score %s but no scoreable source supplied data (open web graph alone supplies rank/presence only)" % score,
                         "set score to null and write Not Assessed"))
    for i, f in enumerate(rep.get("findings") or []):
        if not isinstance(f, dict):
            continue
        src = str(f.get("source", "")).strip().lower()
        if not src:
            out.append(issue("warning", "findings[%d]" % i, "finding '%s' has no source label" % f.get("title", "untitled")))
        if src in UNMEASURED:
            for k in ("score", "value", "health_score"):
                if is_num(f.get(k)):
                    out.append(issue("error", "findings[%d].%s" % (i, k),
                                     "finding '%s' is not-assessed but carries a number (%s)" % (f.get("title", "untitled"), f[k]),
                                     "remove the number"))
    return out


def check_verify(vd):
    out = []
    data = (vd or {}).get("results") if isinstance(vd, dict) else None
    if data is None:
        return out
    summary = vd.get("summary", {})
    counted = {}
    for r in data:
        counted[r.get("status", "unknown")] = counted.get(r.get("status", "unknown"), 0) + 1
    for st, n in counted.items():
        if summary.get(st, 0) != n:
            out.append(issue("error", "verify_data.summary", "summary says %s=%s but rows count %s" % (st, summary.get(st, 0), n)))
    for r in data:
        host = urlparse(r.get("source_url", "")).netloc.lower()
        if r.get("status") == "link_removed" and any(host == s or host.endswith("." + s) for s in SOCIAL):
            out.append(issue("error", "verify[%s]" % r.get("source_url"), "social platform marked link_removed; use unverifiable_js"))
    return out


def check_crawl_graph(cg):
    out = []
    d = cg.get("data", cg) if isinstance(cg, dict) else {}
    if d.get("in_crawl") is False and d.get("in_rankings") is False:
        out.append(issue("info", "crawl_graph_data", "domain absent from the web graph: it means not crawled yet, not 'low authority'"))
    if d.get("in_crawl") is True and d.get("in_rankings") is False:
        out.append(issue("info", "crawl_graph_data", "present but below the ranking threshold: do not call it 'no authority'"))
    return out


def check_reciprocal(rep):
    out = []
    outb = {d.lower().removeprefix("www.") for d in rep.get("outbound_domains") or []}
    rows = (rep.get("verify_data") or {}).get("results", []) if isinstance(rep.get("verify_data"), dict) else []
    inb = {urlparse(r["source_url"]).netloc.lower().removeprefix("www.") for r in rows if r.get("status") == "verified"}
    both = sorted(outb & inb)
    if both:
        out.append(issue("warning", "reciprocal_links", "reciprocal pattern with %d domain(s): %s" % (len(both), ", ".join(both))))
    return out


def validate(rep):
    issues = []
    issues += check_factors(rep.get("scoring_factors"))
    issues += check_sources(rep)
    issues += check_verify(rep.get("verify_data"))
    if rep.get("crawl_graph_data"):
        issues += check_crawl_graph(rep["crawl_graph_data"])
    issues += check_reciprocal(rep)
    errs = [i for i in issues if i["severity"] == "error"]
    warns = [i for i in issues if i["severity"] == "warning"]
    status = "FAIL" if errs else ("REVIEW" if warns else "PASS")
    return {"status": status, "errors": len(errs), "warnings": len(warns), "issues": issues}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--report", required=True, help="JSON file, or - for stdin")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        rep = json.load(sys.stdin if a.report == "-" else open(a.report, encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        print("cannot read report: %s" % e, file=sys.stderr)
        sys.exit(2)
    res = validate(rep)
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        print("Validation: %s (errors %d, warnings %d)" % (res["status"], res["errors"], res["warnings"]))
        for i in res["issues"]:
            print("  [%s] %s: %s" % (i["severity"].upper(), i["field"], i["message"]))
    sys.exit(1 if res["status"] == "FAIL" else 0)


if __name__ == "__main__":
    main()
