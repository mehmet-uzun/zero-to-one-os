#!/usr/bin/env python3
"""Compute the thesis health score from a living thesis file.

Formula (clamped to 1..10):
    10 - 3*broken - 2*impaired - 1*weakening - 5*red_lines_triggered

Reads the markdown tables under the "Assumptions" heading (Status column)
and the "Red lines" heading (Triggered column) of a thesis file built from
templates/thesis.md. Counts can also be passed directly with --counts.

Standard library only. Reads one local file; writes nothing.

Exit codes: 0 ok, 2 input problem (missing table, unknown status value).

Examples:
    python3 health_score.py notes/ACME.md
    python3 health_score.py notes/ACME.md --json
    python3 health_score.py --counts 0 1 2 0      # broken impaired weakening red_lines
    python3 health_score.py --self-test
"""

import argparse
import json
import re
import sys

STATUSES = ("holding", "weakening", "impaired", "broken")
TRIGGERED_YES = {"yes", "y", "triggered", "true", "1"}
TRIGGERED_NO = {"no", "n", "not triggered", "false", "0", "", "-"}

BANDS = [
    (9, 10, "Add", "All assumptions hold; thesis stronger than at entry."),
    (7, 8, "Hold", "Core assumptions hold, some weakening."),
    (5, 6, "Hold-alert", "1-2 assumptions impaired, core logic intact; shorten the check interval."),
    (3, 4, "Trim", "Several assumptions impaired; foundation shaken; full re-underwrite."),
    (1, 2, "Exit", "Red line triggered or core assumption broken."),
]


def score(broken, impaired, weakening, red_lines):
    raw = 10 - 3 * broken - 2 * impaired - 1 * weakening - 5 * red_lines
    return max(1, min(10, raw)), raw


def band_for(value):
    for low, high, name, meaning in BANDS:
        if low <= value <= high:
            return name, meaning
    raise ValueError(value)


def _cells(line):
    parts = line.strip().strip("|").split("|")
    return [p.strip() for p in parts]


def _is_separator(line):
    return bool(re.match(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$", line))


def find_tables(text):
    """Return a list of (heading, header_cells, rows) for every markdown table."""
    lines = text.splitlines()
    heading = ""
    tables = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.lstrip().startswith("#"):
            heading = line.lstrip("#").strip()
            i += 1
            continue
        if line.strip().startswith("|") and i + 1 < len(lines) and _is_separator(lines[i + 1]):
            header = [c.lower() for c in _cells(line)]
            rows = []
            j = i + 2
            while j < len(lines) and lines[j].strip().startswith("|"):
                rows.append(_cells(lines[j]))
                j += 1
            tables.append((heading, header, rows))
            i = j
            continue
        i += 1
    return tables


def _pick(tables, heading_word, column_names):
    for heading, header, rows in tables:
        if heading_word in heading.lower():
            for name in column_names:
                if name in header:
                    return header.index(name), rows
    return None, None


def counts_from_text(text):
    tables = find_tables(text)
    errors = []

    col, rows = _pick(tables, "assumption", ("current status", "status"))
    counts = {s: 0 for s in STATUSES}
    assumptions = 0
    skipped = 0
    if col is None:
        errors.append('no table with a "Status" column under an "Assumptions" heading')
    else:
        header = next(h for hd, h, r in tables if r is rows)
        text_col = header.index("assumption") if "assumption" in header else 1
        for row in rows:
            if len(row) <= col:
                continue
            value = row[col].strip().lower()
            if len(row) > text_col and not row[text_col].strip():
                skipped += 1  # unfilled template row
                continue
            if value not in counts:
                errors.append(f'unknown assumption status "{row[col]}" (use Holding, Weakening, Impaired, Broken)')
                continue
            counts[value] += 1
            assumptions += 1

    rcol, rrows = _pick(tables, "red line", ("triggered",))
    red = 0
    if rcol is None:
        errors.append('no table with a "Triggered" column under a "Red lines" heading')
    else:
        for row in rrows:
            if len(row) <= rcol:
                continue
            value = row[rcol].strip().lower()
            if value in TRIGGERED_YES:
                red += 1
            elif value not in TRIGGERED_NO:
                errors.append(f'unknown red-line value "{row[rcol]}" (use yes or no)')

    if col is not None and assumptions == 0:
        errors.append("no filled assumption rows (the Assumption cell is empty in every row)")
    elif skipped:
        errors.append(f"warning: {skipped} assumption rows without text were skipped")
    if assumptions and not 3 <= assumptions <= 7:
        errors.append(f"warning: {assumptions} assumptions; the method expects 3-7")
    return counts, red, assumptions, errors


def report(counts, red, assumptions=None):
    value, raw = score(counts["broken"], counts["impaired"], counts["weakening"], red)
    name, meaning = band_for(value)
    return {
        "broken": counts["broken"],
        "impaired": counts["impaired"],
        "weakening": counts["weakening"],
        "holding": counts.get("holding", 0),
        "assumptions": assumptions,
        "red_lines_triggered": red,
        "raw": raw,
        "health": value,
        "band": name,
        "meaning": meaning,
        "note": "Band maps to the user's own pre-committed rule; not investment advice.",
    }


SAMPLE = """# Thesis: ACME

## Assumptions

| # | Assumption | Side | How to verify | Frequency | Status |
|---|---|---|---|---|---|
| 1 | Organic growth above 10% | Left | Reported organic growth | Quarterly | Weakening |
| 2 | Gross margin above 45% | Left | Reported gross margin | Quarterly | Holding |
| 3 | Outperforms layer peers over 6 months | Right | Relative return | Monthly | Impaired |

## Red lines

| # | Red line | Severity | Pre-committed response | Triggered |
|---|---|---|---|---|
| 1 | Integrity problem | Fatal | Exit review | no |
| 2 | Core revenue down two quarters | Severe | Re-underwrite | no |
"""


def self_test():
    assert score(0, 0, 0, 0) == (10, 10)
    assert score(0, 0, 1, 0)[0] == 9
    assert score(1, 0, 0, 0)[0] == 7
    assert score(0, 0, 0, 1)[0] == 5
    assert score(2, 2, 2, 1)[0] == 1  # clamped
    assert band_for(10)[0] == "Add" and band_for(7)[0] == "Hold"
    assert band_for(5)[0] == "Hold-alert" and band_for(3)[0] == "Trim"
    assert band_for(1)[0] == "Exit"
    counts, red, n, errors = counts_from_text(SAMPLE)
    assert counts == {"holding": 1, "weakening": 1, "impaired": 1, "broken": 0}, counts
    assert red == 0 and n == 3 and not errors, (red, n, errors)
    out = report(counts, red, n)
    assert out["health"] == 7 and out["band"] == "Hold", out
    bad = SAMPLE.replace("| Impaired |", "| Shaky |")
    assert any("Shaky" in e for e in counts_from_text(bad)[3])
    trig = SAMPLE.replace("| Exit review | no |", "| Exit review | yes |")
    c2, r2, n2, e2 = counts_from_text(trig)
    assert r2 == 1 and report(c2, r2, n2)["health"] == 2
    print("self-test OK")


def main(argv=None):
    p = argparse.ArgumentParser(description="Thesis health score from a thesis file or counts.")
    p.add_argument("file", nargs="?", help="thesis markdown file")
    p.add_argument("--counts", nargs=4, type=int, metavar=("BROKEN", "IMPAIRED", "WEAKENING", "RED_LINES"),
                   help="pass counts directly instead of a file")
    p.add_argument("--json", action="store_true", help="print JSON")
    p.add_argument("--self-test", action="store_true", help="run built-in checks")
    a = p.parse_args(argv)

    if a.self_test:
        self_test()
        return 0

    if a.counts:
        b, i, w, r = a.counts
        if min(a.counts) < 0:
            print("counts must be non-negative", file=sys.stderr)
            return 2
        out = report({"broken": b, "impaired": i, "weakening": w, "holding": 0}, r)
        errors = []
    elif a.file:
        try:
            with open(a.file, encoding="utf-8") as fh:
                text = fh.read()
        except OSError as exc:
            print(f"cannot read {a.file}: {exc}", file=sys.stderr)
            return 2
        counts, red, n, errors = counts_from_text(text)
        hard = [e for e in errors if not e.startswith("warning")]
        if hard:
            for e in errors:
                print(f"ERROR: {e}" if not e.startswith("warning") else e.upper(), file=sys.stderr)
            return 2
        out = report(counts, red, n)
    else:
        p.print_help()
        return 2

    if a.json:
        print(json.dumps(out, indent=2))
    else:
        for e in errors:
            print(e.upper())
        print(f"Assumptions: broken {out['broken']}, impaired {out['impaired']}, "
              f"weakening {out['weakening']}, holding {out['holding']}")
        print(f"Red lines triggered: {out['red_lines_triggered']}")
        print(f"Health: {out['health']}/10 (raw {out['raw']}), band: {out['band']}")
        print(out["meaning"])
        print(out["note"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
