#!/usr/bin/env python3
"""route_doctype.py: deterministic routing check before converting a markdown file.

Decides whether the file is a plain document (convert here), a slide deck (route to the HTML
slides method) or a code-review/diff writeup (route to a code-review method). Filename hint = 2
points, each content signal = 1 point (capped at 5 hits per signal). Silent route when the winner
has at least 3 points and the runner-up has 0 or the winner has at least twice the runner-up;
otherwise "ask" with a recommended answer. Short files (under 100 lines) get an advisory, not a refusal.

Stdlib only, no network.

Usage:
    python3 route_doctype.py --input doc.md [--output json|human]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

MIN_LINES = 100
FILENAME = {
    "document": [r"report", r"spec", r"^rfc-", r"analysis", r"explainer", r"guide", r"plan", r"readme"],
    "review": [r"review", r"-pr-", r"\.diff", r"pr-writeup"],
    "slides": [r"deck", r"slides", r"-talk", r"presentation", r"keynote"],
}
CONTENT = {
    "document": [(r"^## (Table of )?Contents", 2), (r"^# .{3,}$", 1), (r"^## .{3,}$", 1), (r"^\|.+\|.+\|$", 1),
                 (r"^> \[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]", 1)],
    "review": [(r"^```diff\b", 2), (r"^[-+]{3} \S", 2), (r"^@@ .* @@", 2), (r"^> \[!(BLOCKER|MAJOR|MINOR|NIT)\]", 2),
               (r"\bLGTM\b|\bnit:|\bblocker:", 1)],
    "slides": [(r"^---\s*$", 1), (r"<!--\s*notes:", 2), (r"^# .{3,}$", 1)],
}


def classify(path: Path | None, text: str) -> dict:
    scores = {k: 0 for k in FILENAME}
    evidence = {k: [] for k in FILENAME}
    if path:
        name = path.name.lower()
        for cls, pats in FILENAME.items():
            if any(re.search(p, name) for p in pats):
                scores[cls] += 2
                evidence[cls].append("filename")
    for cls, sigs in CONTENT.items():
        for pat, w in sigs:
            n = len(re.findall(pat, text, re.M))
            if n:
                scores[cls] += w * min(n, 5)
                evidence[cls].append(f"{pat[:24]} x{n}")
    if len(re.findall(r"^---\s*$", text, re.M)) >= 3:
        scores["slides"] += 2
        evidence["slides"].append("3+ horizontal-rule boundaries")
    lines = text.splitlines()
    h1 = [i for i, ln in enumerate(lines) if re.match(r"^# .{3,}$", ln)]
    if len(h1) >= 5:
        gaps = [h1[i + 1] - h1[i] for i in range(len(h1) - 1)]
        if sum(g <= 12 for g in gaps) / len(gaps) >= 0.6:
            scores["slides"] += 2
            evidence["slides"].append("dense H1 cadence")
    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    (win, ws), (run, rs) = ranked[0], ranked[1]
    if ws >= 3 and (rs == 0 or ws >= 2 * rs):
        verdict, action = win, "route"
    elif ws == 0:
        verdict, action = "document", "ask"  # recommended default
    else:
        verdict, action = win, "ask"
    target = {"document": "convert here", "slides": "html slides method", "review": "code-review method"}[verdict]
    return {"verdict": verdict, "action": action, "scores": scores, "evidence": evidence,
            "line_count": len(lines), "below_100_lines": len(lines) < MIN_LINES,
            "recommendation": f"{verdict} ({target}); " + (
                "silent route" if action == "route" else f"ask one question, recommended answer: {verdict}"),
            "advisory": ("under 100 lines: plain markdown is usually enough, convert only if the user wants HTML"
                         if len(lines) < MIN_LINES else "")}


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", choices=["json", "human"], default="json")
    a = ap.parse_args(argv)
    p = Path(a.input)
    if not p.exists():
        print(f"error: input not found: {p}", file=sys.stderr)
        return 2
    res = classify(p, p.read_text(encoding="utf-8"))
    if a.output == "json":
        print(json.dumps(res, indent=2))
    else:
        print(f"{res['recommendation']}\nscores: {res['scores']}\nlines: {res['line_count']} {res['advisory']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
