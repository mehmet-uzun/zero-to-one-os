#!/usr/bin/env python3
"""Read-only workbook scanner: prints findings as JSON. Never writes to the input file.

Usage:
  audit_xlsx.py book.xlsx                       # all sheets, static checks
  audit_xlsx.py book.xlsx --sheet Model         # one sheet
  audit_xlsx.py book.xlsx --recalc              # also recalc a COPY with LibreOffice and compare
  audit_xlsx.py book.xlsx --inventory           # sheets, hidden state, names, links, comments only

Requires: python3, openpyxl. Optional: soffice (only for --recalc, runs on a temp copy).
Exit code is 0 even when findings exist; read the JSON "summary". Exit 2 = could not open file.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict

try:
    from openpyxl import load_workbook
    from openpyxl.utils import get_column_letter, column_index_from_string
except ImportError:
    print(json.dumps({"error": "openpyxl is required: pip install openpyxl"}))
    sys.exit(2)

ERRORS = ("#REF!", "#VALUE!", "#N/A", "#DIV/0!", "#NAME?", "#NUM!", "#NULL!", "Err:5", "Err:4")
SAFE_LITERALS = {"0", "1", "2", "-1", "12", "100", "1000", "0.5", "365", "4", "10", "60", "24", "7"}
SPILL_FUNCS = ("XLOOKUP", "XMATCH", "SORT", "FILTER", "UNIQUE", "SEQUENCE", "LET", "LAMBDA")
XLFN_FUNCS = ("TEXTJOIN", "CONCAT", "IFS", "SWITCH", "MAXIFS", "MINIFS")
REF_RE = re.compile(r"(?:(?:'[^']+'|[A-Za-z0-9_\.]+)!)?\$?[A-Z]{1,3}\$?\d+(?::\$?[A-Z]{1,3}\$?\d+)?")
CELL_RE = re.compile(r"(\$?)([A-Z]{1,3})(\$?)(\d+)")
STR_RE = re.compile(r'"(?:[^"]|"")*"')
NUM_RE = re.compile(r"(?<![A-Za-z_\.\d!$])(\d+\.?\d*(?:[eE][+-]?\d+)?)(?![A-Za-z_\d!(])")
EXT_RE = re.compile(r"\[\d+\]")


def rel_form(formula, row, col):
    """Formula with cell refs converted to offsets, so copies down/across compare equal."""
    def sub(m):
        cabs, cl, rabs, rw = m.groups()
        c = column_index_from_string(cl)
        r = int(rw)
        cs = f"C{c}" if cabs else f"C[{c - col}]"
        rs = f"R{r}" if rabs else f"R[{r - row}]"
        return rs + cs
    return CELL_RE.sub(sub, STR_RE.sub('""', formula))


def is_formula(v):
    return isinstance(v, str) and v.startswith("=")


def color_of(cell):
    try:
        c = cell.font.color
        if c is not None and c.type == "rgb" and isinstance(c.rgb, str):
            return c.rgb[-6:].upper()
    except Exception:
        pass
    return None


def is_blue(hexs):
    if not hexs:
        return False
    r, g, b = int(hexs[0:2], 16), int(hexs[2:4], 16), int(hexs[4:6], 16)
    return b > 150 and r < 90 and g < 120


def scan_sheet(ws, wsv, out):
    name = ws.title
    forms = {}
    consts = {}
    for row in ws.iter_rows():
        for c in row:
            v = c.value
            if v is None:
                continue
            if is_formula(v):
                forms[(c.row, c.column)] = c
            elif isinstance(v, (int, float)) and not isinstance(v, bool):
                consts[(c.row, c.column)] = c

    def add(sev, cat, cell, msg):
        out.append({"sheet": name, "cell": cell, "severity": sev, "category": cat, "issue": msg})

    for (r, col), c in forms.items():
        f = c.value
        coord = c.coordinate
        body = STR_RE.sub('""', f)
        cached = wsv[coord].value if wsv is not None else None
        if any(e in f for e in ("#REF!",)):
            add("Critical", "broken-reference", coord, f"formula contains #REF!: {f[:80]}")
        if isinstance(cached, str) and cached.startswith(ERRORS):
            add("Critical", "formula-error", coord, f"cached value {cached}")
        elif wsv is not None and cached is None and not f.upper().startswith(("=\"\"", "=IF(")):
            add("Info", "no-cached-value", coord, "no cached result (never calculated, or result is empty text)")
        if EXT_RE.search(body):
            add("Warning", "external-link", coord, f"external workbook reference: {f[:80]}")
        # hardcoded literals
        stripped = REF_RE.sub("", body)
        lits = [n for n in NUM_RE.findall(stripped) if n not in SAFE_LITERALS]
        if lits:
            add("Warning", "hardcode-in-formula", coord, f"literal(s) {sorted(set(lits))[:4]} in {f[:80]}")
        up = body.upper()
        for fn in SPILL_FUNCS:
            if re.search(r"(?<![A-Z_.])" + fn + r"\(", up) or ("_XLFN._XLWS." + fn) in up:
                add("Info", "compat", coord, f"{fn} spills or is not evaluated by older engines; a recalc copy may truncate it")
        for fn in XLFN_FUNCS:
            if re.search(r"(?<![A-Z_.])" + fn + r"\(", up) and "_XLFN." + fn not in up:
                add("Warning", "compat", coord, f"{fn} without _xlfn. prefix evaluates to #NAME? when the file is written by a library")
        if re.search(r"(?<![A-Za-z_\.])[a-z]{3,}\(", body):
            add("Warning", "unparsed-formula", coord, f"lowercase function names suggest the engine could not parse: {f[:80]}")
        # SUM range that may miss an adjacent numeric row
        m = re.fullmatch(r"=SUM\(\$?([A-Z]{1,3})\$?(\d+):\$?([A-Z]{1,3})\$?(\d+)\)", f.replace(" ", ""))
        if m and m.group(1) == m.group(3):
            ci = column_index_from_string(m.group(1))
            a, b = int(m.group(2)), int(m.group(4))
            above = ws.cell(row=a - 1, column=ci).value if a > 1 else None
            if isinstance(above, (int, float)) and not isinstance(above, bool):
                add("Warning", "range-offset", coord, f"SUM starts at row {a} but row {a-1} holds a number just above the range")
            below = ws.cell(row=b + 1, column=ci)
            if isinstance(below.value, (int, float)) and not isinstance(below.value, bool) and (b + 1, ci) != (r, col):
                add("Warning", "range-offset", coord, f"SUM ends at row {b} but row {b+1} holds a number just below the range")
        # colour role conflicts
        if is_blue(color_of(c)):
            add("Info", "colour-role", coord, "blue (input colour) font on a formula cell")

    # inconsistent formulas along rows and columns
    def check_line(cells, axis):
        keyed = [(k, rel_form(forms[k].value, k[0], k[1])) for k in cells]
        for i in range(1, len(keyed) - 1):
            (k, f), (_, fp), (_, fn) = keyed[i], keyed[i - 1], keyed[i + 1]
            if fp == fn and f != fp:
                add("Warning", "inconsistent-formula", forms[k].coordinate,
                    f"breaks the {axis} pattern of its neighbours: {forms[k].value[:80]}")
    rows = defaultdict(list)
    cols = defaultdict(list)
    for (r, c) in sorted(forms):
        rows[r].append((r, c))
        cols[c].append((r, c))
    for r, lst in rows.items():
        lst = [k for k in lst]
        # only contiguous runs
        run = []
        for k in lst:
            if run and k[1] != run[-1][1] + 1:
                check_line(run, "row"); run = []
            run.append(k)
        check_line(run, "row")
    for c, lst in cols.items():
        run = []
        for k in lst:
            if run and k[0] != run[-1][0] + 1:
                check_line(run, "column"); run = []
            run.append(k)
        check_line(run, "column")

    # pasted-over: constant sitting between two formula neighbours in a row or column
    for (r, c), cell in consts.items():
        left, right = forms.get((r, c - 1)), forms.get((r, c + 1))
        up, down = forms.get((r - 1, c)), forms.get((r + 1, c))
        if (left and right) or (up and down):
            add("Warning", "pasted-over-formula", cell.coordinate, f"hardcoded value {cell.value} between formula cells")
        fmt = cell.number_format or ""
        if "%" in fmt and abs(cell.value) > 1.5:
            add("Warning", "unit-mismatch", cell.coordinate, f"{cell.value} formatted as percent (stored as whole number?)")

    # constants holding error text, cached errors on non-formula cells
    for row in ws.iter_rows():
        for c in row:
            if isinstance(c.value, str) and not is_formula(c.value) and c.value.startswith(ERRORS):
                add("Critical", "formula-error", c.coordinate, f"error text stored as a value: {c.value}")


def inventory(wb):
    inv = {"sheets": [], "defined_names": {}, "external_links": 0}
    for ws in wb.worksheets:
        hidden_rows = sum(1 for d in ws.row_dimensions.values() if d.hidden)
        hidden_cols = sum(1 for d in ws.column_dimensions.values() if d.hidden)
        notes = sum(1 for row in ws.iter_rows() for c in row if c.comment is not None)
        inv["sheets"].append({
            "name": ws.title, "state": ws.sheet_state, "dimensions": ws.dimensions,
            "merged": len(ws.merged_cells.ranges), "hidden_rows": hidden_rows, "hidden_cols": hidden_cols,
            "protected": bool(ws.protection.sheet), "comments": notes,
        })
    try:
        inv["defined_names"] = {n: d.attr_text for n, d in wb.defined_names.items()}
    except Exception:
        pass
    inv["external_links"] = len(getattr(wb, "_external_links", []))
    return inv


def checks_sheets(wb_v, out):
    for ws in wb_v.worksheets:
        if re.search(r"check", ws.title, re.I):
            for row in ws.iter_rows():
                for c in row:
                    if c.value is False or (isinstance(c.value, str) and c.value.upper() == "FALSE"):
                        out.append({"sheet": ws.title, "cell": c.coordinate, "severity": "Critical",
                                    "category": "failed-check", "issue": "check cell evaluates to FALSE"})


def recalc_compare(path, wb_f, out):
    soffice = shutil.which("soffice")
    if not soffice:
        return {"status": "skipped", "reason": "soffice not found; cached values may be stale and were not refreshed"}
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "in_" + os.path.basename(path))
        shutil.copy2(path, src)
        outdir = os.path.join(tmp, "out")
        os.makedirs(outdir)
        proc = subprocess.run([soffice, f"-env:UserInstallation=file://{tmp}/profile", "--headless", "--norestore",
                               "--convert-to", "xlsx", "--outdir", outdir, src],
                              capture_output=True, text=True, timeout=180)
        res = os.path.join(outdir, os.path.basename(src))
        if proc.returncode != 0 or not os.path.exists(res):
            return {"status": "failed", "reason": proc.stderr.strip()[:200]}
        new = load_workbook(res, data_only=True)
        old = load_workbook(path, data_only=True)
        stale = errs = 0
        for ws in wb_f.worksheets:
            if ws.title not in new.sheetnames or ws.title not in old.sheetnames:
                continue
            for row in ws.iter_rows():
                for c in row:
                    if not is_formula(c.value):
                        continue
                    nv, ov = new[ws.title][c.coordinate].value, old[ws.title][c.coordinate].value
                    if isinstance(nv, str) and nv.startswith(ERRORS):
                        errs += 1
                        out.append({"sheet": ws.title, "cell": c.coordinate, "severity": "Critical",
                                    "category": "formula-error", "issue": f"recalculated value {nv}"})
                    elif isinstance(nv, (int, float)) and isinstance(ov, (int, float)) and abs(nv - ov) > 1e-6 * max(1, abs(nv)):
                        stale += 1
                        if stale <= 50:
                            out.append({"sheet": ws.title, "cell": c.coordinate, "severity": "Warning",
                                        "category": "stale-cache", "issue": f"cached {ov} but recalculated {nv}"})
        return {"status": "ok", "recalc_errors": errs, "stale_cached_cells": stale}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--sheet")
    ap.add_argument("--recalc", action="store_true")
    ap.add_argument("--inventory", action="store_true")
    ap.add_argument("--max", type=int, default=300, help="max findings printed (default 300)")
    a = ap.parse_args()
    if not os.path.exists(a.file):
        print(json.dumps({"error": f"file not found: {a.file}"})); return 2
    try:
        keep = a.file.lower().endswith(".xlsm")
        wb_f = load_workbook(a.file, keep_vba=keep)
        wb_v = load_workbook(a.file, data_only=True)
    except Exception as e:
        print(json.dumps({"error": f"cannot open: {e}"})); return 2
    result = {"file": os.path.basename(a.file), "inventory": inventory(wb_f)}
    if a.inventory:
        print(json.dumps(result, indent=2, ensure_ascii=False)); return 0
    findings = []
    for ws in wb_f.worksheets:
        if a.sheet and ws.title != a.sheet:
            continue
        scan_sheet(ws, wb_v[ws.title], findings)
    checks_sheets(wb_v, findings)
    if any(s["state"] != "visible" for s in result["inventory"]["sheets"]):
        findings.append({"sheet": "*", "cell": "", "severity": "Warning", "category": "hidden-sheet",
                         "issue": "workbook has hidden or very hidden sheets"})
    if result["inventory"]["external_links"]:
        findings.append({"sheet": "*", "cell": "", "severity": "Warning", "category": "external-link",
                         "issue": f"{result['inventory']['external_links']} external workbook link(s); cached values are the only data if the source files are absent"})
    if a.recalc:
        result["recalc"] = recalc_compare(a.file, wb_f, findings)
    order = {"Critical": 0, "Warning": 1, "Info": 2}
    findings.sort(key=lambda x: (order[x["severity"]], x["sheet"], x["cell"]))
    summary = defaultdict(int)
    for f in findings:
        summary[f["severity"]] += 1
    result["summary"] = dict(summary)
    result["total_findings"] = len(findings)
    result["findings"] = findings[: a.max]
    if len(findings) > a.max:
        result["truncated"] = len(findings) - a.max
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
