#!/usr/bin/env python3
"""Validate a 10-dimension iOS design review score file and render the report.

Standard library only. The input is a JSON file (see templates/scores.example.json):

  {"app": "...", "build": "...", "device": "...", "date": "YYYY-MM-DD", "capture": "simulator|device|preview",
   "screens": [{"name": "Home",
                "screenshots": {"default": "shots/home.png", "dark": "...", "ax-xxxl": "..."},
                "scores": {"typography": {"score": 8, "evidence": "...", "to_ten": "..."},
                           "motion": {"na": "static screen, nothing animates"}, ...}}]}

Dimensions (all ten are required per screen; use {"na": "<reason>"} when one does not apply):
  typography spacing color touch_targets states accessibility motion idiom density generic_patterns

Rules (errors, exit 1):
  - score is an integer 0..10
  - score < 10 needs "to_ten" (what would make it a 10)
  - score < 7 needs "evidence" and "fix" ("tradeoff" is optional and shown when present)
  - every screen has a name and a "default" screenshot
  - with --check-files, every screenshot path (relative to the JSON file) exists
Warnings (reported, exit unaffected): a screen lacks one of the --states captures
(default: default,dark,ax-xxxl); those states are listed as not verified.

Usage:
  python3 ios_review_report.py scores.json [--out report.md] [--json] [--check-files] [--states default,dark,ax-xxxl]

Exit codes: 0 valid, 1 validation errors, 2 unreadable input or usage error.
"""
import argparse
import json
import os
import sys

DIMENSIONS = [
    ("typography", "Typography"),
    ("spacing", "Spacing"),
    ("color", "Color"),
    ("touch_targets", "Touch targets"),
    ("states", "Loading/empty/error"),
    ("accessibility", "Accessibility"),
    ("motion", "Motion"),
    ("idiom", "iOS idiom"),
    ("density", "Density"),
    ("generic_patterns", "Generic patterns"),
]
DEFAULT_STATES = ["default", "dark", "ax-xxxl"]


def _text(entry, key):
    value = entry.get(key)
    return value.strip() if isinstance(value, str) else ""


def summarize(data, states=None, base_dir=None, check_files=False):
    states = DEFAULT_STATES if states is None else states
    errors, warnings, decisions = [], [], []
    per_dim = {key: [] for key, _ in DIMENSIONS}
    screens = data.get("screens") if isinstance(data, dict) else None
    if not isinstance(screens, list) or not screens:
        return {"valid": False, "errors": ["no screens"], "warnings": [], "dimensions": {}, "leverage": [], "decisions": []}
    for idx, scr in enumerate(screens):
        name = _text(scr, "name") or f"screen #{idx + 1}"
        if not _text(scr, "name"):
            errors.append(f"{name}: missing name")
        shots = scr.get("screenshots")
        if not isinstance(shots, dict) or not _text(shots, "default"):
            errors.append(f"{name}: missing default screenshot")
            shots = shots if isinstance(shots, dict) else {}
        missing_states = [s for s in states if not _text(shots, s)]
        if missing_states:
            warnings.append(f"{name}: no capture for {', '.join(missing_states)} (not verified)")
        if check_files:
            for state, rel in sorted(shots.items()):
                if isinstance(rel, str) and rel and not os.path.exists(os.path.join(base_dir or ".", rel)):
                    errors.append(f"{name}: {state} screenshot not found: {rel}")
        scores = scr.get("scores") if isinstance(scr.get("scores"), dict) else {}
        for key, label in DIMENSIONS:
            entry = scores.get(key)
            if not isinstance(entry, dict):
                errors.append(f"{name}: dimension {key} missing")
                continue
            if "na" in entry:
                if not _text(entry, "na"):
                    errors.append(f"{name}: {key} marked na without a reason")
                continue
            score = entry.get("score")
            if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= 10:
                errors.append(f"{name}: {key} score must be an integer 0..10, got {score!r}")
                continue
            if score < 10 and not _text(entry, "to_ten"):
                errors.append(f"{name}: {key} score {score} needs to_ten")
            if score < 7:
                for field in ("evidence", "fix"):
                    if not _text(entry, field):
                        errors.append(f"{name}: {key} score {score} needs {field}")
                decisions.append({"screen": name, "dimension": key, "score": score,
                                  "evidence": _text(entry, "evidence"), "fix": _text(entry, "fix"),
                                  "tradeoff": _text(entry, "tradeoff")})
            per_dim[key].append((score, name, _text(entry, "to_ten"), _text(entry, "fix")))
    dims = {}
    for key, label in DIMENSIONS:
        rows = per_dim[key]
        if not rows:
            dims[key] = {"label": label, "n": 0, "min": None, "mean": None, "lowest_screen": None, "next_step": ""}
            continue
        low = min(rows, key=lambda r: r[0])
        dims[key] = {"label": label, "n": len(rows), "min": low[0],
                     "mean": round(sum(r[0] for r in rows) / float(len(rows)), 2),
                     "lowest_screen": low[1], "next_step": low[3] or low[2]}
    scored = [k for k, _ in DIMENSIONS if dims[k]["n"]]
    leverage = sorted(scored, key=lambda k: (dims[k]["mean"], dims[k]["min"]))
    decisions.sort(key=lambda d: (d["score"], d["screen"], d["dimension"]))
    return {"valid": not errors, "errors": errors, "warnings": warnings, "dimensions": dims,
            "leverage": leverage, "decisions": decisions}


def render(data, summary):
    lines = [f"# iOS design review: {data.get('app', 'app')}", ""]
    meta = [(k, data.get(k)) for k in ("build", "device", "capture", "date") if data.get(k)]
    lines += [f"- {k.capitalize()}: {v}" for k, v in meta] + [""]
    if summary["errors"]:
        lines += ["## Validation errors", ""] + [f"- {e}" for e in summary["errors"]] + [""]
    lines += ["## Scores", ""]
    header = ["Screen"] + [label for _, label in DIMENSIONS]
    lines.append("| " + " | ".join(header) + " |")
    lines.append("|" + "---|" * len(header))
    for scr in data.get("screens", []):
        scores = scr.get("scores") if isinstance(scr.get("scores"), dict) else {}
        cells = []
        for key, _ in DIMENSIONS:
            entry = scores.get(key) if isinstance(scores.get(key), dict) else {}
            cells.append("n/a" if "na" in entry else str(entry.get("score", "?")))
        lines.append(f"| {scr.get('name', '?')} | " + " | ".join(cells) + " |")
    lines += ["", "## Per dimension", "", "| Dimension | Min | Mean | Lowest screen |", "|---|---|---|---|"]
    for key, label in DIMENSIONS:
        d = summary["dimensions"].get(key, {})
        if d.get("n"):
            lines.append(f"| {label} | {d['min']} | {d['mean']} | {d['lowest_screen']} |")
        else:
            lines.append(f"| {label} | n/a | n/a | - |")
    lines += ["", "## Biggest leverage", ""]
    for key in summary["leverage"][:3]:
        d = summary["dimensions"][key]
        lines.append(f"- {d['label']} (mean {d['mean']}, lowest {d['min']} on {d['lowest_screen']}): {d['next_step']}")
    lines += ["", "## Decisions needed (score below 7)", ""]
    if summary["decisions"]:
        for dec in summary["decisions"]:
            row = f"- {dec['screen']} / {dec['dimension']} = {dec['score']}: {dec['evidence']}. Fix: {dec['fix']}."
            if dec["tradeoff"]:
                row += f" Tradeoff: {dec['tradeoff']}."
            lines.append(row)
    else:
        lines.append("- None.")
    lines += ["", "## Not verified", ""]
    lines += [f"- {w}" for w in summary["warnings"]] or ["- Every screen has all requested captures."]
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scores", help="score JSON file")
    ap.add_argument("--out", help="write the markdown report here (default: stdout)")
    ap.add_argument("--json", action="store_true", help="print the summary as JSON instead of markdown")
    ap.add_argument("--check-files", action="store_true", help="require every screenshot file to exist")
    ap.add_argument("--states", default=",".join(DEFAULT_STATES),
                    help="comma-separated capture states expected per screen (default default,dark,ax-xxxl)")
    args = ap.parse_args(argv)
    try:
        with open(args.scores, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    states = [s.strip() for s in args.states.split(",") if s.strip()]
    summary = summarize(data, states, os.path.dirname(os.path.abspath(args.scores)), args.check_files)
    if args.json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        report = render(data, summary)
        if args.out:
            with open(args.out, "w", encoding="utf-8") as fh:
                fh.write(report)
        else:
            sys.stdout.write(report)
    for err in summary["errors"]:
        print(f"error: {err}", file=sys.stderr)
    return 0 if summary["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
