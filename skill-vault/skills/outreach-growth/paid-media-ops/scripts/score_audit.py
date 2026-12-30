#!/usr/bin/env python3
"""Deterministic ad-audit scoring and run verification (stdlib only).

Scores are never computed in a prompt: workers return findings, this script
computes health, evidence coverage, portfolio health, regulatory exposure and
the completeness label.

Commands:
  score_audit.py score <bundle.json> [--out result.json]   score a bundle
  score_audit.py verify <run_dir>                          check a finished run directory
  score_audit.py demo                                      print a sample bundle result

Rules
  severity weights: critical 5, high 3, medium 1, info 0
  results: pass | fail | unknown | not_applicable
  not_applicable: removed from health and coverage
  unknown: no health effect, lowers coverage
  coverage >= 80 normal, 60-79 provisional, < 60 insufficient_evidence (health withheld)
  category health = 100 * pass weight / known weight; platform health = category weights
  (equal weights over scored categories unless the bundle gives category_weights summing to 100)
  portfolio: same-window spend weights; equal provisional weights only when NO platform has spend;
  mixed or mismatched spend/window withholds the portfolio score
  a failed platform is excluded from the portfolio (never zero) and the bundle becomes partial

Bundle (JSON object):
  requested_platforms: [name]            platforms the operator asked for
  required_slices: [tracking|budget|creative|policy|regulatory]   cross slices that must succeed
  platforms: {name: {status: ok|failed, spend, window{start,end}, category_weights,
              findings[], expected_controls[], unscored_opportunities[]}}
  slices:    {name: {status: ok|failed, category_weights, findings[], expected_controls[]}}
  stale_claims: [{id, load_bearing}]     claims past their refresh date
Finding: {control_id, category, severity, result, confidence, ...}
Exit code: 0 ok, 1 verify found issues, 2 invalid input.
"""
import json
import os
import re
import sys
from decimal import Decimal, ROUND_HALF_UP

WEIGHTS = {"critical": Decimal(5), "high": Decimal(3), "medium": Decimal(1), "info": Decimal(0), "informational": Decimal(0)}
RESULTS = {"pass", "fail", "unknown", "not_applicable"}
EXPOSURE_SLICES = {"policy", "regulatory"}
NORMAL, PROVISIONAL = Decimal(80), Decimal(60)


class ScoreError(ValueError):
    pass


def _q(value):
    return float(Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _coverage_status(cov):
    if cov >= NORMAL:
        return "normal"
    if cov >= PROVISIONAL:
        return "provisional"
    return "insufficient_evidence"


def _weights(category_weights, categories):
    if category_weights:
        total = Decimal(0)
        out = {}
        for k, v in category_weights.items():
            if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0:
                raise ScoreError("category_weights.%s must be a non-negative number" % k)
            out[k] = Decimal(str(v))
            total += out[k]
        if total != 100:
            raise ScoreError("category_weights must sum to exactly 100")
        for c in categories:
            if c not in out:
                raise ScoreError("finding category %r has no weight" % c)
        return out
    if not categories:
        return {}
    equal = Decimal(100) / Decimal(len(categories))
    return {c: equal for c in categories}


def score_findings(findings, expected_controls=None, category_weights=None):
    """Score one platform or slice. Returns a dict; health is None when withheld."""
    seen = {}
    for i, f in enumerate(findings or []):
        if not isinstance(f, dict):
            raise ScoreError("finding %d must be an object" % i)
        for key in ("control_id", "category", "severity", "result"):
            if not isinstance(f.get(key), str) or not f[key]:
                raise ScoreError("finding %d missing %s" % (i, key))
        if f["severity"] not in WEIGHTS:
            raise ScoreError("finding %s has invalid severity %r" % (f["control_id"], f["severity"]))
        if f["result"] not in RESULTS:
            raise ScoreError("finding %s has invalid result %r" % (f["control_id"], f["result"]))
        if f["control_id"] in seen:
            raise ScoreError("duplicate finding for control_id %s" % f["control_id"])
        seen[f["control_id"]] = f
    for e in expected_controls or []:
        cid = e.get("control_id")
        if cid and cid not in seen:
            seen[cid] = {"control_id": cid, "category": e.get("category", "uncategorized"),
                         "severity": e.get("severity", "medium"), "result": "unknown", "synthetic": True}

    categories = sorted({f["category"] for f in seen.values()})
    weights = _weights(category_weights, categories)
    cat_rows, raw_health = [], {}
    tot_app = tot_known = Decimal(0)
    for cat in categories:
        items = [f for f in seen.values() if f["category"] == cat and f["result"] != "not_applicable"]
        app_w = sum((WEIGHTS[f["severity"]] for f in items), Decimal(0))
        known = [f for f in items if f["result"] in ("pass", "fail")]
        known_w = sum((WEIGHTS[f["severity"]] for f in known), Decimal(0))
        pass_w = sum((WEIGHTS[f["severity"]] for f in known if f["result"] == "pass"), Decimal(0))
        health = None if known_w == 0 else pass_w / known_w * 100
        if health is not None:
            raw_health[cat] = health
        cov = Decimal(100) if app_w == 0 else known_w / app_w * 100
        tot_app += app_w
        tot_known += known_w
        cat_rows.append({
            "category": cat,
            "category_weight": _q(weights.get(cat, Decimal(0))),
            "health_score": None if health is None else _q(health),
            "evidence_coverage": _q(cov),
            "applicable": len(items),
            "known": len(known),
            "passed": sum(1 for f in known if f["result"] == "pass"),
            "failed": sum(1 for f in known if f["result"] == "fail"),
            "unknown": len(items) - len(known),
        })
    coverage = Decimal(100) if tot_app == 0 else tot_known / tot_app * 100
    status = "insufficient_evidence" if tot_app == 0 else _coverage_status(coverage)
    health = None
    active = [c for c in raw_health if weights.get(c, 0) > 0]
    if status != "insufficient_evidence" and active:
        wsum = sum((weights[c] for c in active), Decimal(0))
        health = _q(sum((raw_health[c] * weights[c] for c in active), Decimal(0)) / wsum)
    return {"health_score": health, "evidence_coverage": _q(coverage), "status": status, "categories": cat_rows}


def score_portfolio(entries):
    """entries: [{name, health_score, spend, window}] for successfully scored platforms."""
    if not entries:
        return {"health_score": None, "status": "insufficient_evidence", "weighting": "none", "accounts": [],
                "reason": "no successfully scored platform"}
    spends = [e.get("spend") for e in entries]
    windows = [json.dumps(e.get("window"), sort_keys=True) if e.get("window") else None for e in entries]
    all_spend = all(isinstance(s, (int, float)) and not isinstance(s, bool) and s >= 0 for s in spends)
    no_spend = all(s is None for s in spends)
    same_window = all(w is not None for w in windows) and len(set(windows)) == 1
    total = sum(Decimal(str(s)) for s in spends) if all_spend else Decimal(0)
    if all_spend and same_window and total > 0:
        weighting = "spend"
        ws = [Decimal(str(s)) / total for s in spends]
    elif no_spend:
        weighting = "equal_provisional"
        ws = [Decimal(1) / Decimal(len(entries))] * len(entries)
    else:
        return {"health_score": None, "status": "withheld", "weighting": "none",
                "accounts": [{"name": e["name"], "health_score": e["health_score"]} for e in entries],
                "reason": "spend missing for some platforms, zero total spend, or windows differ: no defensible weights"}
    agg = sum((Decimal(str(e["health_score"])) * w for e, w in zip(entries, ws)), Decimal(0))
    accounts = [{"name": e["name"], "health_score": e["health_score"], "weight": _q(w * 100), "spend": e.get("spend")}
                for e, w in zip(entries, ws)]
    statuses = {e.get("status", "normal") for e in entries}
    status = "normal" if weighting == "spend" and statuses == {"normal"} else "provisional"
    return {"health_score": _q(agg), "status": status, "weighting": weighting, "accounts": accounts}


def _exposure(findings, source):
    rows = []
    for f in findings or []:
        if f.get("result") == "fail" and f.get("severity") in ("critical", "high"):
            rows.append({"source": source, "control_id": f["control_id"], "level": "P0" if f["severity"] == "critical" else "P1",
                         "observation": f.get("observation", "")})
    return rows


def score_bundle(bundle):
    if not isinstance(bundle, dict):
        raise ScoreError("bundle must be an object")
    requested = list(bundle.get("requested_platforms") or list((bundle.get("platforms") or {}).keys()))
    required_slices = list(bundle.get("required_slices") or [])
    platforms_in = bundle.get("platforms") or {}
    slices_in = bundle.get("slices") or {}
    reasons, result = [], {"platforms": {}, "slices": {}, "regulatory_exposure": [], "opportunities": []}
    portfolio_entries = []
    partial = False

    for name in requested:
        p = platforms_in.get(name)
        if not p or p.get("status") != "ok":
            result["platforms"][name] = {"status": "failed", "health_score": None, "evidence_coverage": 0.0}
            reasons.append("platform %s failed or missing: excluded from portfolio, not scored as zero" % name)
            partial = True
            continue
        sc = score_findings(p.get("findings"), p.get("expected_controls"), p.get("category_weights"))
        result["platforms"][name] = sc
        result["opportunities"].extend({"source": name, **o} for o in (p.get("unscored_opportunities") or []))
        result["regulatory_exposure"].extend(_exposure(p.get("findings"), name))
        if sc["health_score"] is not None:
            portfolio_entries.append({"name": name, "health_score": sc["health_score"], "spend": p.get("spend"),
                                      "window": p.get("window"), "status": sc["status"]})
        if sc["status"] == "insufficient_evidence":
            reasons.append("platform %s has insufficient evidence coverage (%s%%)" % (name, sc["evidence_coverage"]))
        elif sc["status"] == "provisional":
            reasons.append("platform %s is provisional (coverage %s%%)" % (name, sc["evidence_coverage"]))

    for name in sorted(set(required_slices) | set(slices_in)):
        s = slices_in.get(name)
        if not s or s.get("status") != "ok":
            if name in required_slices:
                partial = True
                reasons.append("required slice %s failed or missing" % name)
            result["slices"][name] = {"status": "failed"}
            continue
        sc = score_findings(s.get("findings"), s.get("expected_controls"), s.get("category_weights"))
        if name in EXPOSURE_SLICES:
            sc["health_score"] = None
            sc["note"] = "exposure slice: coverage only, health is not reported"
            result["regulatory_exposure"].extend(_exposure(s.get("findings"), name))
        result["slices"][name] = sc
        result["opportunities"].extend({"source": name, **o} for o in (s.get("unscored_opportunities") or []))
        if sc["status"] == "insufficient_evidence" and name in required_slices:
            reasons.append("slice %s has insufficient evidence coverage" % name)

    result["portfolio"] = score_portfolio(portfolio_entries)
    if result["portfolio"]["status"] == "withheld":
        reasons.append("portfolio score withheld: " + result["portfolio"]["reason"])
    stale = [c for c in (bundle.get("stale_claims") or []) if c.get("load_bearing")]
    if stale:
        reasons.append("%d load-bearing claim(s) past refresh date: result is provisional" % len(stale))

    statuses = [v.get("status") for v in result["platforms"].values()]
    if partial:
        label = "partial"
    elif "insufficient_evidence" in statuses:
        label = "insufficient_evidence"
    elif "provisional" in statuses or stale or result["portfolio"]["status"] in ("provisional", "withheld"):
        label = "provisional"
    else:
        label = "complete"
    result["completeness"] = label
    result["completeness_reasons"] = reasons
    return result


SECRET_RE = re.compile(r"(AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9_-]{24,}|gh[pousr]_[A-Za-z0-9]{30,}|xox[baprs]-[A-Za-z0-9-]{16,}|"
                       r"-----BEGIN [A-Z ]*PRIVATE KEY-----|(?i:bearer\s+[A-Za-z0-9._-]{24,}))")
PATH_RE = re.compile(r"(/Users/[A-Za-z0-9._-]+|/home/[A-Za-z0-9._-]+|[A-Za-z]:\\Users\\)")
PROMO_RE = re.compile(r"(?i)\b(star us on|follow us|join our community|powered by)\b")


def verify_run(run_dir):
    issues = []
    required = ["manifest.json", "audit.json", "action-plan.json", "report.md"]
    for name in required:
        if not os.path.isfile(os.path.join(run_dir, name)):
            issues.append("missing file: " + name)
    audit = {}
    for name in ("manifest.json", "audit.json", "action-plan.json"):
        path = os.path.join(run_dir, name)
        if os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8") as fh:
                    data = json.load(fh)
                if name == "audit.json":
                    audit = data
            except ValueError as exc:
                issues.append("invalid JSON in %s: %s" % (name, exc))
    label = audit.get("completeness") if isinstance(audit, dict) else None
    report_path = os.path.join(run_dir, "report.md")
    if os.path.isfile(report_path):
        with open(report_path, "r", encoding="utf-8") as fh:
            report = fh.read()
        if label and label != "complete" and label not in report:
            issues.append("report.md does not state the completeness label %r" % label)
    for root, _dirs, files in os.walk(run_dir):
        for fn in files:
            if not fn.endswith((".json", ".md", ".html", ".txt", ".csv")):
                continue
            path = os.path.join(root, fn)
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                text = fh.read()
            rel = os.path.relpath(path, run_dir)
            if SECRET_RE.search(text):
                issues.append("credential-like text in " + rel)
            if PATH_RE.search(text):
                issues.append("personal path in " + rel)
            if fn.startswith("report") and PROMO_RE.search(text):
                issues.append("promotional text in " + rel)
    return {"ok": not issues, "completeness": label, "issues": issues}


DEMO_BUNDLE = {
    "requested_platforms": ["search", "social"],
    "required_slices": ["tracking"],
    "platforms": {
        "search": {"status": "ok", "spend": 6000, "window": {"start": "2026-01-01", "end": "2026-01-28"}, "findings": [
            {"control_id": "S-01", "category": "measurement", "severity": "critical", "result": "pass", "confidence": "high"},
            {"control_id": "S-02", "category": "measurement", "severity": "high", "result": "fail", "confidence": "medium"},
            {"control_id": "S-03", "category": "waste", "severity": "medium", "result": "unknown", "confidence": "none"},
            {"control_id": "S-04", "category": "waste", "severity": "high", "result": "pass", "confidence": "high"}]},
        "social": {"status": "ok", "spend": 4000, "window": {"start": "2026-01-01", "end": "2026-01-28"}, "findings": [
            {"control_id": "F-01", "category": "creative", "severity": "high", "result": "pass", "confidence": "high"},
            {"control_id": "F-02", "category": "creative", "severity": "medium", "result": "not_applicable", "confidence": "none"}]},
    },
    "slices": {"tracking": {"status": "ok", "findings": [
        {"control_id": "T-01", "category": "events", "severity": "critical", "result": "pass", "confidence": "high"}]}},
}


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd = argv[1]
    try:
        if cmd == "demo":
            print(json.dumps(score_bundle(DEMO_BUNDLE), indent=2))
            return 0
        if cmd == "score" and len(argv) >= 3:
            with open(argv[2], "r", encoding="utf-8") as fh:
                bundle = json.load(fh)
            out = json.dumps(score_bundle(bundle), indent=2)
            if "--out" in argv:
                with open(argv[argv.index("--out") + 1], "w", encoding="utf-8") as fh:
                    fh.write(out + "\n")
            print(out)
            return 0
        if cmd == "verify" and len(argv) >= 3:
            res = verify_run(argv[2])
            print(json.dumps(res, indent=2))
            return 0 if res["ok"] else 1
    except (ScoreError, OSError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
