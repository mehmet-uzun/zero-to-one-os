#!/usr/bin/env python3
"""
Core Web Vitals reader: PageSpeed Insights v5 (lab) plus the field data it embeds (CrUX, 75th percentile).

Usage:
    python3 pagespeed_check.py <url> [--strategy mobile|desktop] [--psi-only] [--json]

An API key is optional but avoids the shared anonymous quota. Set it in the
environment (PAGESPEED_API_KEY or GOOGLE_API_KEY); it is sent as a header,
never in the URL, and is redacted from error text.

Output JSON shape (also what drift_baseline.py stores):
    {"psi": {"<strategy>": {"lighthouse_version", "lighthouse_scores", "lab_metrics",
                            "field_metrics", "error"}}}
Field metrics are keyed "url_<metric>" or "origin_<metric>" with "p75" and "rating".
INP is the interactivity metric; FID is retired and never reported.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

try:
    import requests
except ImportError:
    print("Error: requests is required. Install with: pip install requests")
    sys.exit(1)

_SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)
from url_safety import validate_url  # noqa: E402

PSI_ENDPOINT = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"

# Thresholds: good / poor boundaries (75th percentile of real visits must be "good").
CWV_THRESHOLDS = {
    "largest_contentful_paint": {"good": 2500, "poor": 4000, "unit": "ms", "label": "LCP"},
    "interaction_to_next_paint": {"good": 200, "poor": 500, "unit": "ms", "label": "INP"},
    "cumulative_layout_shift": {"good": 0.1, "poor": 0.25, "unit": "", "label": "CLS"},
}

PSI_METRIC_MAP = {
    "LARGEST_CONTENTFUL_PAINT_MS": "largest_contentful_paint",
    "INTERACTION_TO_NEXT_PAINT": "interaction_to_next_paint",
    "CUMULATIVE_LAYOUT_SHIFT_SCORE": "cumulative_layout_shift",
    "FIRST_CONTENTFUL_PAINT_MS": "first_contentful_paint",
    "EXPERIMENTAL_TIME_TO_FIRST_BYTE": "experimental_time_to_first_byte",
}

LAB_AUDITS = (
    "first-contentful-paint", "largest-contentful-paint", "total-blocking-time",
    "cumulative-layout-shift", "speed-index",
)

_KEY_RE = re.compile(r"AIza[0-9A-Za-z_\-]{20,}")
_KEY_QS_RE = re.compile(r"([?&]key=)[^&\s]+")


def api_key():
    return os.environ.get("PAGESPEED_API_KEY") or os.environ.get("GOOGLE_API_KEY") or None


def redact(value) -> str:
    text = str(value)
    text = _KEY_QS_RE.sub(r"\1REDACTED", text)
    return _KEY_RE.sub("KEY_REDACTED", text)


def rate(metric: str, value: float) -> str:
    t = CWV_THRESHOLDS.get(metric)
    if not t or value is None:
        return "unknown"
    if value <= t["good"]:
        return "good"
    return "needs-improvement" if value <= t["poor"] else "poor"


def run_psi(url: str, strategy: str = "mobile", key=None) -> dict:
    result = {
        "url": url, "strategy": strategy, "lighthouse_version": None,
        "lighthouse_scores": {}, "lab_metrics": {}, "field_metrics": {},
        "opportunities": [], "analysis_timestamp": None, "error": None,
    }
    if not validate_url(url):
        result["error"] = "Invalid URL. Only http/https URLs to public hosts are accepted."
        return result
    params = {"url": url, "strategy": strategy.upper(), "category": "PERFORMANCE"}
    headers = {"X-Goog-Api-Key": key} if key else None
    try:
        resp = requests.get(PSI_ENDPOINT, params=params, headers=headers, timeout=120)
    except (requests.exceptions.RequestException, OSError) as exc:
        result["error"] = redact(f"PSI request failed: {exc}")
        return result
    if resp.status_code != 200:
        hint = " Set PAGESPEED_API_KEY to avoid the shared quota." if resp.status_code == 429 else ""
        result["error"] = redact(f"PSI returned HTTP {resp.status_code}: {resp.text[:200]}{hint}")
        return result
    try:
        data = resp.json()
    except ValueError:
        result["error"] = "PSI returned a body that is not JSON."
        return result

    lhr = data.get("lighthouseResult", {}) or {}
    result["analysis_timestamp"] = data.get("analysisUTCTimestamp")
    result["lighthouse_version"] = lhr.get("lighthouseVersion")
    for name, cat in (lhr.get("categories", {}) or {}).items():
        score = cat.get("score")
        if score is not None:  # null means the category could not be evaluated
            result["lighthouse_scores"][name] = round(score * 100)

    audits = lhr.get("audits", {}) or {}
    for audit_id in LAB_AUDITS:
        a = audits.get(audit_id, {})
        if a.get("numericValue") is not None:
            result["lab_metrics"][audit_id] = {
                "value": a["numericValue"], "display": a.get("displayValue", ""), "score": a.get("score"),
            }
    for audit_id, a in audits.items():
        details = a.get("details", {}) or {}
        savings = details.get("overallSavingsMs") if details.get("type") == "opportunity" else None
        if savings and savings > 0:
            result["opportunities"].append({"id": audit_id, "title": a.get("title", audit_id), "savings_ms": savings})
    result["opportunities"].sort(key=lambda o: o["savings_ms"], reverse=True)

    for exp_key, source in (("loadingExperience", "url"), ("originLoadingExperience", "origin")):
        metrics = (data.get(exp_key) or {}).get("metrics") or {}
        for psi_name, name in PSI_METRIC_MAP.items():
            m = metrics.get(psi_name) or {}
            p75 = m.get("percentile")
            if p75 is None:
                continue
            if name == "cumulative_layout_shift":
                p75 = p75 / 100  # PSI sends CLS as an integer, times 100
            result["field_metrics"][f"{source}_{name}"] = {
                "p75": p75,
                "rating": str(m.get("category", "NONE")).lower().replace("_", "-"),
                "source": f"PSI {source}-level field data",
            }
    return result


def summarize(entry: dict) -> str:
    if entry.get("error"):
        return f"[{entry['strategy']}] error: {entry['error']}"
    lines = [f"[{entry['strategy']}] Lighthouse {entry.get('lighthouse_version')}, performance "
             f"{entry['lighthouse_scores'].get('performance', 'n/a')}"]
    if entry["field_metrics"]:
        for key, m in sorted(entry["field_metrics"].items()):
            lines.append(f"  field {key}: p75={m['p75']} ({m['rating']})")
    else:
        lines.append("  PSI returned no field data (low traffic or not provided); lab values below are a single run, not a pass/fail verdict")
    for audit_id, m in entry["lab_metrics"].items():
        lines.append(f"  lab {audit_id}: {m['display'] or m['value']}")
    return "\n".join(lines)


def main() -> None:
    p = argparse.ArgumentParser(description="PageSpeed Insights reader (lab plus embedded field data)")
    p.add_argument("url")
    p.add_argument("--strategy", choices=["mobile", "desktop"], default="mobile")
    p.add_argument("--psi-only", action="store_true", help="accepted for compatibility; PSI is the only source")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()

    entry = run_psi(args.url, args.strategy, api_key())
    out = {"psi": {args.strategy: entry}}
    if args.json:
        print(json.dumps(out, indent=2))
    else:
        print(summarize(entry))
    sys.exit(1 if entry.get("error") else 0)


if __name__ == "__main__":
    main()
