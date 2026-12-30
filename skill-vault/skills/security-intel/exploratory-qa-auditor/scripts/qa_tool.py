#!/usr/bin/env python3
"""qa_tool.py: deterministic helpers for the exploratory-qa-auditor recipe.

Standard library only. No network. Writes only where a command is told to write
(a new run directory, a baseline file, a lock file).

Commands
  init-run --root DIR
        Create a fresh run-YYYYMMDDTHHMMSSZ directory (suffix -2, -3 on collision) with a
        screenshots/ subdirectory and print its path. Earlier runs are never reused.
  score FINDINGS.json [--json] [--baseline-out FILE --url URL]
        Weighted health score, per-category scores and the ship verdict.
        --baseline-out writes this run's baseline.json (refuses to overwrite).
  compare BASELINE.json CURRENT.json [--json]
        Fixed, new and persisting issues between two baseline files; score delta only when
        both runs tested the same categories.
  perf-compare --current FILE [--baseline FILE] [--budget FILE] [--json]
        Per-page regression thresholds against a baseline and a budget check.
        Exit 1 when any metric is a REGRESSION or a budget FAIL.
  check-evidence REPORT.md
        Every relative link in the report resolves to a file; absolute local paths fail; every
        "### ISSUE-NNN" section carries a screenshot or a "screenshot not retained" note.
  leak-scan PATH [PATH ...]
        Local absolute paths, JWTs, token-shaped strings, bearer and cookie headers,
        credentials in URLs, private key headers. Prints file:line:kind, never the value.
  lock {claim,heartbeat,release,status} --file FILE [--holder NAME] [--intent TEXT]
       [--stale-min N] [--force]
        Shared-host test lock with a heartbeat for agents that test against the same host.

Exit codes: 0 ok; 1 finding (leak, missing evidence, lock held by someone else, perf
regression or budget fail); 2 usage or input error. A DO NOT SHIP verdict is not an error.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

CATEGORIES = ["console", "links", "visual", "functional", "ux", "performance", "content", "accessibility"]
WEIGHTS = {
    "console": 0.15, "links": 0.10, "visual": 0.10, "functional": 0.20,
    "ux": 0.15, "performance": 0.10, "content": 0.05, "accessibility": 0.15,
}
SEVERITIES = ["critical", "high", "medium", "low"]
DEDUCT = {"critical": 25, "high": 15, "medium": 8, "low": 3}
FLOW_STATUSES = {"pass", "fail", "blocked", "not-run"}


class InputError(Exception):
    pass


def utc_now():
    return datetime.now(timezone.utc)


def round_half_up(x):
    return int(math.floor(x + 0.5))


def load_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        raise InputError(f"file not found: {path}")
    except ValueError as exc:
        raise InputError(f"invalid JSON in {path}: {exc}")


# ---------------------------------------------------------------- init-run

def cmd_init_run(args):
    root = Path(args.root)
    root.mkdir(parents=True, exist_ok=True)
    stamp = utc_now().strftime("run-%Y%m%dT%H%M%SZ")
    run = root / stamp
    n = 2
    while True:
        try:
            run.mkdir()
            break
        except FileExistsError:
            run = root / f"{stamp}-{n}"
            n += 1
    (run / "screenshots").mkdir()
    warn = git_ignore_warning(root)
    if warn:
        print(warn, file=sys.stderr)
    print(run.resolve())
    return 0


def git_ignore_warning(root):
    """Warn when the output root sits inside a git work tree and is not ignored."""
    try:
        inside = subprocess.run(["git", "-C", str(root), "rev-parse", "--is-inside-work-tree"],
                                capture_output=True, text=True, timeout=3)
        if inside.returncode != 0 or inside.stdout.strip() != "true":
            return ""
        ignored = subprocess.run(["git", "-C", str(root), "check-ignore", "-q", "."],
                                 capture_output=True, text=True, timeout=3)
        if ignored.returncode == 0:
            return ""
        return ("WARN: the output root is inside a git work tree and not ignored; screenshots and "
                "reports could be committed. Add it to .gitignore or use a directory outside the repo.")
    except (OSError, subprocess.SubprocessError):
        return ""


# ---------------------------------------------------------------- score

def _norm_list(values, allowed, what):
    out = []
    for v in values or []:
        v2 = str(v).strip().lower()
        if v2 not in allowed:
            raise InputError(f"unknown {what}: {v!r} (allowed: {', '.join(sorted(allowed))})")
        out.append(v2)
    return out


def console_score(n):
    if n <= 0:
        return 100
    if n <= 3:
        return 70
    if n <= 10:
        return 40
    return 10


def links_score(n):
    return max(0, 100 - 15 * n)


def compute_score(data):
    if not isinstance(data, dict):
        raise InputError("findings must be a JSON object")
    tested = set(_norm_list(data.get("tested"), set(CATEGORIES), "category"))
    vision = bool(data.get("vision", True))
    notes = []
    issues = []
    for i, raw in enumerate(data.get("issues") or []):
        if not isinstance(raw, dict):
            raise InputError(f"issue #{i + 1} is not an object")
        sev = str(raw.get("severity", "")).strip().lower()
        cat = str(raw.get("category", "")).strip().lower()
        if sev not in SEVERITIES:
            raise InputError(f"issue {raw.get('id', i + 1)}: unknown severity {raw.get('severity')!r}")
        if cat not in CATEGORIES:
            raise InputError(f"issue {raw.get('id', i + 1)}: unknown category {raw.get('category')!r}")
        issues.append({**raw, "severity": sev, "category": cat})

    incidental = sorted({i["category"] for i in issues} - tested)
    if not vision:
        incidental = [c for c in incidental if c != "visual"]
    if incidental:
        tested.update(incidental)
        notes.append("categories with findings but not in 'tested' were scored as partial: "
                     + ", ".join(incidental))
    if not vision and "visual" in tested:
        tested.discard("visual")
        notes.append("visual excluded: the run had no image access, visual items are not verified")

    console_n = data.get("console_errors")
    if console_n is None:
        console_n = sum(1 for i in issues if i["category"] == "console")
    links_n = data.get("broken_links")
    if links_n is None:
        links_n = sum(1 for i in issues if i["category"] == "links")
    try:
        console_n, links_n = int(console_n), int(links_n)
    except (TypeError, ValueError):
        raise InputError("console_errors and broken_links must be integers")

    cat_scores = {}
    for c in CATEGORIES:
        if c not in tested:
            cat_scores[c] = None
        elif c == "console":
            cat_scores[c] = console_score(console_n)
        elif c == "links":
            cat_scores[c] = links_score(links_n)
        else:
            cat_scores[c] = max(0, 100 - sum(DEDUCT[i["severity"]] for i in issues if i["category"] == c))

    if tested:
        total_w = sum(WEIGHTS[c] for c in tested)
        final = round_half_up(sum(cat_scores[c] * WEIGHTS[c] for c in tested) / total_w)
    else:
        final = None
    provisional = final is not None and len(tested) < len(CATEGORIES)

    flows = []
    for f in data.get("flows") or []:
        status = str(f.get("status", "")).strip().lower()
        if status not in FLOW_STATUSES:
            raise InputError(f"flow {f.get('name')!r}: unknown status {f.get('status')!r}")
        flows.append({"name": f.get("name", "?"), "status": status, "critical": bool(f.get("critical", True))})

    verdict, reasons = decide_verdict(issues, flows, tested, data)
    counts = {s: sum(1 for i in issues if i["severity"] == s) for s in SEVERITIES}
    unconfirmed = [i.get("id", "?") for i in issues
                   if i["severity"] in ("critical", "high") and not i.get("confirmed", False)]
    if unconfirmed:
        notes.append("blocking findings not replay-confirmed: " + ", ".join(map(str, unconfirmed)))
    return {
        "healthScore": final,
        "provisional": provisional,
        "tested": [c for c in CATEGORIES if c in tested],
        "untested": [c for c in CATEGORIES if c not in tested],
        "categoryScores": cat_scores,
        "consoleErrors": console_n,
        "brokenLinks": links_n,
        "severityCounts": counts,
        "flows": flows,
        "verdict": verdict,
        "reasons": reasons,
        "notes": notes,
        "issues": issues,
    }


def decide_verdict(issues, flows, tested, data):
    blockers = [i for i in issues if i["severity"] in ("critical", "high")]
    failed_critical = [f["name"] for f in flows if f["critical"] and f["status"] == "fail"]
    if blockers or failed_critical:
        reasons = []
        if blockers:
            reasons.append(f"{len(blockers)} critical/high finding(s): "
                           + ", ".join(str(i.get("id", "?")) for i in blockers))
        if failed_critical:
            reasons.append("critical path failed: " + ", ".join(failed_critical))
        return "DO NOT SHIP", reasons
    gaps = []
    if not tested:
        gaps.append("no category was tested")
    open_critical = [f"{f['name']} ({f['status']})" for f in flows
                     if f["critical"] and f["status"] in ("blocked", "not-run")]
    if open_critical:
        gaps.append("critical path not exercised: " + ", ".join(open_critical))
    if data.get("baseline_required") and not data.get("baseline_available"):
        gaps.append("comparison requested but no baseline exists")
    if gaps:
        return "INCONCLUSIVE", gaps
    mediums = [i for i in issues if i["severity"] == "medium"]
    failed_other = [f["name"] for f in flows if not f["critical"] and f["status"] == "fail"]
    if mediums or failed_other:
        reasons = []
        if mediums:
            reasons.append(f"{len(mediums)} medium finding(s), no blockers")
        if failed_other:
            reasons.append("non-critical flow failed: " + ", ".join(failed_other))
        return "SHIP WITH FIXES", reasons
    lows = sum(1 for i in issues if i["severity"] == "low")
    return "SHIP", [f"no blocking or medium findings ({lows} low)"]


def format_score(res):
    lines = []
    if res["healthScore"] is None:
        lines.append("Health score: not scored (no category tested)")
    else:
        prov = f" (provisional: tested {len(res['tested'])} of {len(CATEGORIES)} categories)" if res["provisional"] else ""
        lines.append(f"Health score: {res['healthScore']}/100{prov}")
    lines.append(f"Verdict: {res['verdict']}")
    for r in res["reasons"]:
        lines.append(f"  - {r}")
    lines.append("")
    lines.append("| Category | Weight | Score |")
    lines.append("|---|---|---|")
    for c in CATEGORIES:
        s = res["categoryScores"][c]
        lines.append(f"| {c} | {int(WEIGHTS[c] * 100)}% | {'not tested' if s is None else s} |")
    sc = res["severityCounts"]
    lines.append("")
    lines.append(f"Findings: critical {sc['critical']}, high {sc['high']}, medium {sc['medium']}, low {sc['low']}; "
                 f"console errors {res['consoleErrors']}; broken links {res['brokenLinks']}")
    for f in res["flows"]:
        lines.append(f"Flow {f['name']} ({'critical' if f['critical'] else 'secondary'}): {f['status']}")
    for n in res["notes"]:
        lines.append(f"Note: {n}")
    return "\n".join(lines)


def cmd_score(args):
    data = load_json(args.findings)
    res = compute_score(data)
    if args.baseline_out:
        out = Path(args.baseline_out)
        if out.exists():
            raise InputError(f"refusing to overwrite existing baseline: {out}")
        baseline = {
            "date": utc_now().strftime("%Y-%m-%d"),
            "url": args.url or data.get("url", ""),
            "healthScore": res["healthScore"],
            "tested": res["tested"],
            "categoryScores": res["categoryScores"],
            "issues": [{k: i.get(k) for k in ("id", "title", "severity", "category", "key") if i.get(k) is not None}
                       for i in res["issues"]],
        }
        out.write_text(json.dumps(baseline, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    public = {k: v for k, v in res.items() if k != "issues"}
    print(json.dumps(public, indent=2, ensure_ascii=False) if args.json else format_score(res))
    return 0


# ---------------------------------------------------------------- compare

def issue_key(issue):
    if issue.get("key"):
        return str(issue["key"]).strip().lower()
    title = re.sub(r"\s+", " ", str(issue.get("title", "")).strip().lower())
    return f"{str(issue.get('category', '')).lower()}|{title}"


def compare_baselines(old, new):
    old_issues = {issue_key(i): i for i in old.get("issues") or []}
    new_issues = {issue_key(i): i for i in new.get("issues") or []}
    fixed = [old_issues[k] for k in old_issues if k not in new_issues]
    added = [new_issues[k] for k in new_issues if k not in old_issues]
    persisting = [new_issues[k] for k in new_issues if k in old_issues]
    same_cov = sorted(old.get("tested") or []) == sorted(new.get("tested") or [])
    if same_cov and old.get("healthScore") is not None and new.get("healthScore") is not None:
        delta = new["healthScore"] - old["healthScore"]
        score_line = f"{old['healthScore']} -> {new['healthScore']} ({delta:+d})"
    else:
        delta = None
        score_line = ("not comparable: tested categories differ "
                      f"({', '.join(old.get('tested') or []) or '-'} vs {', '.join(new.get('tested') or []) or '-'})")
    return {"fixed": fixed, "new": added, "persisting": persisting, "scoreDelta": delta, "score": score_line}


def cmd_compare(args):
    res = compare_baselines(load_json(args.baseline), load_json(args.current))
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    def fmt(items):
        return [f"  - {i.get('id', '?')}: {i.get('title', '')} ({i.get('severity', '?')}, {i.get('category', '?')})"
                for i in items] or ["  - none"]

    out = [f"Health score: {res['score']}", f"Fixed since baseline: {len(res['fixed'])}"] + fmt(res["fixed"])
    out += [f"New since baseline: {len(res['new'])}"] + fmt(res["new"])
    out += [f"Still open: {len(res['persisting'])}"] + fmt(res["persisting"])
    print("\n".join(out))
    return 0


# ---------------------------------------------------------------- perf-compare

# kind, default budget (None = no budget). Budgets follow web.dev Core Web Vitals "good"
# thresholds and app-shell resource budgets; pass --budget for stricter content-page values.
PERF_METRICS = {
    "ttfb_ms": ("timing", 800),
    "fcp_ms": ("timing", 1800),
    "lcp_ms": ("timing", 2500),
    "inp_ms": ("timing", 200),
    "dom_interactive_ms": ("timing", None),
    "full_load_ms": ("timing", None),
    "cls": ("ratio", 0.1),
    "total_requests": ("count", 50),
    "total_transfer_bytes": ("size", 2_000_000),
    "js_bytes": ("size", 500_000),
    "css_bytes": ("size", 100_000),
}


def _pages(doc):
    if not isinstance(doc, dict):
        raise InputError("perf file must be a JSON object")
    pages = doc.get("pages") if "pages" in doc else {"(page)": doc}
    if not isinstance(pages, dict):
        raise InputError("'pages' must be an object of page -> metrics")
    return pages


def _num(v):
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise InputError(f"metric value must be a number or null, got {v!r}")
    return v


def compare_metric(kind, base, cur):
    if base is None or cur is None:
        return "N/A", None, None
    delta = cur - base
    pct = None if base == 0 else delta / base * 100.0
    if kind == "ratio":
        return "DELTA", delta, pct
    if delta < 0:
        return "IMPROVED", delta, pct
    if kind == "timing":
        if (pct is not None and pct > 50) or delta > 500:
            return "REGRESSION", delta, pct
        if pct is not None and pct > 20:
            return "WARNING", delta, pct
    elif kind == "size":
        if pct is not None and pct > 25:
            return "REGRESSION", delta, pct
        if pct is not None and pct > 10:
            return "WARNING", delta, pct
    elif kind == "count":
        if pct is not None and pct > 30:
            return "WARNING", delta, pct
    return "OK", delta, pct


def budget_status(cur, budget):
    if cur is None or budget is None:
        return "N/A"
    if cur >= budget:
        return "FAIL"
    if cur >= 0.9 * budget:
        return "WARNING"
    return "PASS"


def grade(statuses):
    measured = [s for s in statuses if s != "N/A"]
    if not measured:
        return "N/A"
    ok = sum(1 for s in measured if s in ("PASS", "WARNING"))
    ratio = ok / len(measured)
    if ratio == 1:
        return "A"
    if ratio >= 2 / 3:
        return "B"
    if ratio >= 1 / 2:
        return "C"
    return "D"


def perf_compare(current, baseline=None, budget=None):
    budgets = {k: v[1] for k, v in PERF_METRICS.items()}
    if budget:
        for k, v in budget.items():
            if k not in PERF_METRICS:
                raise InputError(f"unknown budget metric: {k}")
            budgets[k] = _num(v)
    cur_pages = _pages(current)
    base_pages = _pages(baseline) if baseline else {}
    result = {"comparison": "available" if baseline else "unavailable: no baseline, run once to create one",
              "pages": {}}
    for page, metrics in cur_pages.items():
        base_metrics = base_pages.get(page) if baseline else None
        rows = []
        for name, (kind, _) in PERF_METRICS.items():
            cur = _num((metrics or {}).get(name))
            base = _num(base_metrics.get(name)) if base_metrics else None
            if cur is None and base is None:
                continue
            if baseline is None:
                status, delta, pct = "-", None, None
            elif base_metrics is None:
                status, delta, pct = "N/A", None, None
            else:
                status, delta, pct = compare_metric(kind, base, cur)
            rows.append({"metric": name, "baseline": base, "current": cur, "delta": delta,
                         "pct": None if pct is None else round(pct, 1), "status": status,
                         "budget": budgets.get(name), "budgetStatus": budget_status(cur, budgets.get(name))})
        result["pages"][page] = {"rows": rows, "grade": grade([r["budgetStatus"] for r in rows]),
                                 "baselinePage": base_metrics is not None}
    return result


def _fmt(v):
    if v is None:
        return "N/A"
    if isinstance(v, float):
        return f"{v:.3f}".rstrip("0").rstrip(".")
    return str(v)


def cmd_perf_compare(args):
    res = perf_compare(load_json(args.current),
                       load_json(args.baseline) if args.baseline else None,
                       load_json(args.budget) if args.budget else None)
    bad = any(r["status"] == "REGRESSION" or r["budgetStatus"] == "FAIL"
              for p in res["pages"].values() for r in p["rows"])
    if args.json:
        print(json.dumps(res, indent=2))
        return 1 if bad else 0
    out = [f"Comparison: {res['comparison']}"]
    for page, pr in res["pages"].items():
        out.append("")
        note = "" if pr["baselinePage"] or res["comparison"] != "available" else " (page missing from baseline)"
        out.append(f"Page {page}{note}  budget grade: {pr['grade']}")
        out.append("| Metric | Baseline | Current | Delta | Change | Status | Budget | Budget status |")
        out.append("|---|---|---|---|---|---|---|---|")
        for r in pr["rows"]:
            pct = "N/A" if r["pct"] is None else f"{r['pct']:+.1f}%"
            delta = "N/A" if r["delta"] is None else _fmt(r["delta"])
            out.append(f"| {r['metric']} | {_fmt(r['baseline'])} | {_fmt(r['current'])} | {delta} | {pct} | "
                       f"{r['status']} | {_fmt(r['budget'])} | {r['budgetStatus']} |")
    print("\n".join(out))
    return 1 if bad else 0


# ---------------------------------------------------------------- check-evidence

LINK_RE = re.compile(r"(!?)\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
ABS_RE = re.compile(r"^(/|~|[A-Za-z]:[\\/])")
ISSUE_HEAD_RE = re.compile(r"^###\s+(ISSUE-\d+)\b")
NOT_RETAINED_RE = re.compile(r"screenshot not retained", re.IGNORECASE)


def issues_without_evidence(text):
    """IDs of '### ISSUE-NNN' sections with neither an image link nor a 'screenshot not retained' note."""
    missing, current, has = [], None, False
    for line in text.splitlines():
        if line.startswith("## ") or line.startswith("### "):
            if current and not has:
                missing.append(current)
            m = ISSUE_HEAD_RE.match(line)
            current, has = (m.group(1) if m else None), False
            continue
        if current and ("![" in line or NOT_RETAINED_RE.search(line)):
            has = True
    if current and not has:
        missing.append(current)
    return missing


def check_evidence(report):
    report = Path(report)
    if not report.is_file():
        raise InputError(f"report not found: {report}")
    base = report.parent
    text = report.read_text(encoding="utf-8", errors="replace")
    missing, absolute, images, others = [], [], [], []
    for lineno, line in enumerate(text.splitlines(), 1):
        for bang, target in LINK_RE.findall(line):
            if target.startswith("#") or (SCHEME_RE.match(target) and not re.match(r"^[A-Za-z]:[\\/]", target)):
                continue
            if ABS_RE.match(target):
                absolute.append((lineno, target))
                continue
            path = target.split("#", 1)[0].split("?", 1)[0]
            (images if bang else others).append(path)
            if not (base / path).exists():
                missing.append((lineno, path))
    shots = base / "screenshots"
    referenced = {str((base / p).resolve()) for p in images}
    unreferenced = []
    if shots.is_dir():
        for f in sorted(shots.iterdir()):
            if f.is_file() and str(f.resolve()) not in referenced:
                unreferenced.append(f.name)
    return {"images": len(images), "links": len(others), "missing": missing,
            "absolute": absolute, "unreferenced": unreferenced,
            "noEvidence": issues_without_evidence(text)}


def cmd_check_evidence(args):
    res = check_evidence(args.report)
    print(f"Referenced images: {res['images']}, other local links: {res['links']}")
    for lineno, p in res["missing"]:
        print(f"MISSING line {lineno}: {p}")
    for lineno, p in res["absolute"]:
        print(f"ABSOLUTE PATH line {lineno}: use a path relative to the report")
    for issue in res["noEvidence"]:
        print(f"NO EVIDENCE: {issue} has no screenshot and no 'screenshot not retained' note")
    if res["unreferenced"]:
        print(f"Info: {len(res['unreferenced'])} screenshot(s) not referenced in the report: "
              + ", ".join(res["unreferenced"][:20]))
    ok = not res["missing"] and not res["absolute"] and not res["noEvidence"]
    print("OK" if ok else "FAIL")
    return 0 if ok else 1


# ---------------------------------------------------------------- leak-scan

LEAK_PATTERNS = [
    ("local-path", re.compile(r"(?<![A-Za-z0-9_.-])(?:/Users/|/home/|/root/|/private/|/var/folders/|/tmp/|~/|"
                              r"[A-Za-z]:\\Users\\)[A-Za-z0-9._-]")),
    ("jwt", re.compile(r"eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}")),
    ("api-token", re.compile(r"(?<![A-Za-z0-9])(?:sk-[A-Za-z0-9_-]{16,}|[sr]k_(?:live|test)_[A-Za-z0-9]{16,}|"
                             r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|xox[abprs]-[A-Za-z0-9-]{10,}|"
                             r"AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,})")),
    ("bearer", re.compile(r"[Bb]earer\s+[A-Za-z0-9._~+/=-]{20,}")),
    ("cookie-header", re.compile(r"(?i)(?:^|[\s\"'])(?:set-)?cookie\s*:\s*[^=\s;]+=[^;\s]{8,}")),
    ("url-credentials", re.compile(r"\b[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s@]+@")),
    ("private-key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE" r" KEY-----")),
]
TEXT_SUFFIXES = {".md", ".markdown", ".txt", ".log", ".json", ".jsonl", ".html", ".htm", ".csv", ".yml",
                 ".yaml", ".xml", ".har", ".js", ".ts", ""}
MAX_SCAN_BYTES = 5 * 1024 * 1024


def iter_files(paths):
    for p in paths:
        p = Path(p)
        if p.is_file():
            yield p
        elif p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file():
                    yield f
        else:
            raise InputError(f"path not found: {p}")


def leak_scan(paths):
    hits = []
    for f in iter_files(paths):
        if f.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            if f.stat().st_size > MAX_SCAN_BYTES:
                hits.append((str(f), 0, "too-large-to-scan"))
                continue
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            for kind, rx in LEAK_PATTERNS:
                if rx.search(line):
                    hits.append((str(f), lineno, kind))
    return hits


def cmd_leak_scan(args):
    hits = leak_scan(args.paths)
    for f, lineno, kind in hits:
        print(f"{f}:{lineno}: {kind}")
    print(f"{len(hits)} finding(s)" if hits else "0 findings")
    return 1 if hits else 0


# ---------------------------------------------------------------- lock

TS_FMT = "%Y-%m-%dT%H:%M:%SZ"


def read_lock(path):
    data = {}
    try:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                data[k.strip()] = v.strip()
    except FileNotFoundError:
        return None
    return data


def lock_age_min(data, now):
    try:
        hb = datetime.strptime(data.get("heartbeat", ""), TS_FMT).replace(tzinfo=timezone.utc)
    except ValueError:
        return float("inf")
    return (now - hb).total_seconds() / 60.0


def write_lock(path, data, exclusive=False):
    body = "".join(f"{k}={v}\n" for k, v in data.items())
    path = Path(path)
    if exclusive:
        fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(body)
        return
    tmp = path.with_name(path.name + f".tmp{os.getpid()}")
    tmp.write_text(body, encoding="utf-8")
    os.replace(tmp, path)


def cmd_lock(args):
    path = Path(args.file)
    now = utc_now()
    stamp = now.strftime(TS_FMT)
    data = read_lock(path)
    if args.action == "status":
        if data is None:
            print("free")
        else:
            age = lock_age_min(data, now)
            state = "stale" if age > args.stale_min else "held"
            print(f"{state}: holder={data.get('holder', '?')} intent={data.get('intent', '')} "
                  f"heartbeat_age_min={age:.1f}")
        return 0
    if not args.holder:
        raise InputError("--holder is required for claim, heartbeat and release")
    if args.action == "claim":
        if data is not None and data.get("holder") != args.holder:
            age = lock_age_min(data, now)
            if age <= args.stale_min:
                print(f"HELD by {data.get('holder', '?')} ({data.get('intent', '')}), "
                      f"heartbeat {age:.1f} min ago; retry after it is released or "
                      f"older than {args.stale_min} min")
                return 1
            print(f"WARN: reclaiming stale lock of {data.get('holder', '?')} "
                  f"(heartbeat {age:.1f} min ago)")
        record = {"holder": args.holder, "pid": os.getpid(), "started": stamp, "heartbeat": stamp,
                  "intent": (args.intent or "").replace("\n", " ")}
        if data is None:
            try:
                write_lock(path, record, exclusive=True)
            except FileExistsError:
                print("HELD: another agent claimed the lock at the same moment; retry")
                return 1
        else:
            write_lock(path, record)
        print(f"claimed {path}")
        return 0
    if args.action == "heartbeat":
        if data is None or data.get("holder") != args.holder:
            print("LOST: the lock is not held by this holder; stop probing and re-claim")
            return 1
        data["heartbeat"] = stamp
        write_lock(path, data)
        print("heartbeat " + stamp)
        return 0
    if args.action == "release":
        if data is None:
            print("already free")
            return 0
        if data.get("holder") != args.holder and not args.force:
            print(f"NOT RELEASED: held by {data.get('holder', '?')}; pass --force only for your own stale lock")
            return 1
        path.unlink()
        print(f"released {path}")
        return 0
    raise InputError(f"unknown lock action: {args.action}")


# ---------------------------------------------------------------- main

def build_parser():
    p = argparse.ArgumentParser(prog="qa_tool.py", description="Helpers for the exploratory-qa-auditor recipe.")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("init-run", help="create a fresh run directory")
    s.add_argument("--root", required=True)
    s.set_defaults(fn=cmd_init_run)
    s = sub.add_parser("score", help="health score and verdict from findings.json")
    s.add_argument("findings")
    s.add_argument("--json", action="store_true")
    s.add_argument("--baseline-out")
    s.add_argument("--url")
    s.set_defaults(fn=cmd_score)
    s = sub.add_parser("compare", help="compare two baseline.json files")
    s.add_argument("baseline")
    s.add_argument("current")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_compare)
    s = sub.add_parser("perf-compare", help="performance regression and budget check")
    s.add_argument("--current", required=True)
    s.add_argument("--baseline")
    s.add_argument("--budget")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_perf_compare)
    s = sub.add_parser("check-evidence", help="verify local links in a report")
    s.add_argument("report")
    s.set_defaults(fn=cmd_check_evidence)
    s = sub.add_parser("leak-scan", help="scan files for local paths and secrets")
    s.add_argument("paths", nargs="+")
    s.set_defaults(fn=cmd_leak_scan)
    s = sub.add_parser("lock", help="shared-host test lock")
    s.add_argument("action", choices=["claim", "heartbeat", "release", "status"])
    s.add_argument("--file", required=True)
    s.add_argument("--holder")
    s.add_argument("--intent")
    s.add_argument("--stale-min", type=float, default=10.0)
    s.add_argument("--force", action="store_true")
    s.set_defaults(fn=cmd_lock)
    return p


def main(argv=None):
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    try:
        return args.fn(args)
    except InputError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
