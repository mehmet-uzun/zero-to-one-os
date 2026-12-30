#!/usr/bin/env python3
"""Convert a lab instrument export (CSV/TSV/XLSX/PDF table) to an ASM-inspired
JSON document plus a flat CSV. Never invents a value: unparseable cells are
omitted and counted. Fallback output is always tagged tier="fallback".

Optional native tier: with --vendor and the `allotropy` package installed.
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

RAW_HINTS = re.compile(r"(abs(orbance)?|\bod\b|\bod\d|fluor|intensity|\bct\b|\bcq\b|count|area|height|signal|\braw\b)", re.I)
CALC_HINTS = re.compile(r"(conc(entration)?|%|percent|ratio|\bcv\b|fold|\brq\b|delta|normali[sz]ed|corrected|purity|viability|\bdin\b|\brin\b)", re.I)
ID_RE = re.compile(r"^(sample|well|specimen|tube)([\s_-]*(id|name|position|location|identifier))?$|^(sample|specimen)[\s_-]*(id|name)$", re.I)
UNIT_RE = re.compile(r"[\(\[]\s*([^\)\]]+?)\s*[\)\]]\s*$")
MISSING = {"", "na", "n/a", "nan", "none", "null", "-", "--"}


def try_import_allotropy():
    try:
        import allotropy  # noqa: F401
        from allotropy.parser_factory import Vendor  # noqa: F401
        return allotropy
    except ImportError:
        return None


def to_number(v, decimal="dot"):
    """Return (number or None, status) where status is ok, missing or bad."""
    if v is None:
        return None, "missing"
    if isinstance(v, bool):
        return None, "bad"
    if isinstance(v, (int, float)):
        if v != v:
            return None, "missing"
        return v, "ok"
    s = str(v).strip()
    if s.lower() in MISSING:
        return None, "missing"
    if decimal == "comma":
        s = s.replace(".", "").replace(",", ".") if re.fullmatch(r"-?\d{1,3}(\.\d{3})*(,\d+)?|-?\d+(,\d+)?", s) else s
    elif re.search(r"\d,\d", s):
        return None, "bad"  # ambiguous thousands or decimal comma: refuse
    try:
        return (int(s) if re.fullmatch(r"-?\d+", s) else float(s)), "ok"
    except ValueError:
        return None, "bad"


def split_unit(header):
    m = UNIT_RE.search(header)
    if m:
        return header[:m.start()].strip(), m.group(1)
    return header.strip(), None


def load_table(path, sheet=None, header_row=1):
    suffix = path.suffix.lower()
    if suffix in (".csv", ".tsv", ".txt"):
        with open(path, newline="", encoding="utf-8-sig") as f:
            text = f.read()
        lines = text.splitlines()
        sample = "\n".join(lines[header_row - 1:header_row + 20])
        delim = "\t" if suffix == ".tsv" else None
        if delim is None:
            try:
                delim = csv.Sniffer().sniff(sample, delimiters=",;\t").delimiter
            except csv.Error:
                delim = ","
        body = list(csv.reader(lines[header_row - 1:], delimiter=delim))
        if not body or not any(c.strip() for c in body[0]):
            raise ValueError(f"No header row at row {header_row} of {path.name}")
        headers = [c.strip() for c in body[0]]
        rows = [dict(zip(headers, r)) for r in body[1:] if any(c.strip() for c in r)]
        return headers, rows
    if suffix == ".xlsx":
        try:
            import openpyxl
        except ImportError:
            raise ValueError("openpyxl is required for .xlsx (python3 -m pip install openpyxl)")
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb[sheet] if sheet else wb.worksheets[0]
        data = [list(r) for r in ws.iter_rows(values_only=True)][header_row - 1:]
        if not data:
            raise ValueError("empty sheet")
        headers = [str(c).strip() if c is not None else "" for c in data[0]]
        rows = [dict(zip(headers, r)) for r in data[1:] if any(c is not None and str(c).strip() for c in r)]
        return headers, rows
    if suffix == ".pdf":
        try:
            import pdfplumber
        except ImportError:
            raise ValueError("pdfplumber is required for .pdf (python3 -m pip install pdfplumber)")
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                table = page.extract_table()
                if table and len(table) > 1:
                    headers = [str(c).strip() if c is not None else "" for c in table[0]]
                    return headers, [dict(zip(headers, r)) for r in table[1:]]
        raise ValueError("No extractable table (scanned PDF? export CSV or XLSX from the instrument software)")
    raise ValueError(f"Unsupported file type {suffix!r}; supported: .csv .tsv .txt .xlsx .pdf")


def classify(headers, rows, force_calc, force_raw, decimal):
    ids, wells, raw, calc, notes = [], [], [], [], {}
    for h in headers:
        base, _ = split_unit(h)
        if not h:
            continue
        if h in force_calc:
            calc.append(h); notes[h] = "user-declared calculated"
        elif h in force_raw:
            raw.append(h); notes[h] = "user-declared raw"
        elif re.fullmatch(r"(well)([\s_-]*(id|position|location|name))?", base, re.I):
            wells.append(h)
        elif ID_RE.match(base):
            ids.append(h)
        elif CALC_HINTS.search(base):
            calc.append(h); notes[h] = "likely calculated (header heuristic)"
        elif RAW_HINTS.search(base):
            raw.append(h); notes[h] = "likely raw (header heuristic)"
        elif any(to_number(r.get(h), decimal)[1] == "ok" for r in rows):
            raw.append(h); notes[h] = "numeric, unclassified: treated as raw"
    return ids, wells, raw, calc, notes


def fallback_convert(path, sheet, header_row, force_calc, force_raw, sources, decimal):
    headers, rows = load_table(path, sheet, header_row)
    ids, wells, raw_cols, calc_cols, notes = classify(headers, rows, set(force_calc), set(force_raw), decimal)
    skipped = 0
    meas, calcs = [], []
    for i, row in enumerate(rows, 1):
        mid = f"M{i:04d}"
        first = lambda cols: next((str(row[c]).strip() for c in cols if row.get(c) not in (None, "")), None)
        raw_m = {}
        for c in raw_cols:
            n, st = to_number(row.get(c), decimal)
            if st == "ok":
                base, unit = split_unit(c)
                raw_m[base or c] = {"value": n, "unit": unit}
            elif st == "bad":
                skipped += 1
        meas.append({"measurement_identifier": mid,
                     "sample_document": {"sample_identifier": first(ids), "well_location_identifier": first(wells)},
                     "raw_measurements": raw_m, "measurement_time": None})
        for j, c in enumerate(calc_cols, 1):
            n, st = to_number(row.get(c), decimal)
            if st == "bad":
                skipped += 1
            if st != "ok" or not raw_m:
                continue  # untraceable: not emitted as calculated
            base, unit = split_unit(c)
            declared = sources.get(c) or sources.get(base)
            feats = [split_unit(declared)[0]] if declared and split_unit(declared)[0] in raw_m else list(raw_m)
            calcs.append({"calculated_data_identifier": f"C{i:04d}_{j:02d}", "calculated_data_name": base or c,
                          "calculated_result": {"value": n, "unit": unit},
                          "link_basis": "user-declared" if declared else "same-row-heuristic",
                          "data_source_aggregate_document": {"data_source_document": [
                              {"data_source_identifier": mid, "data_source_feature": f} for f in feats]}})
    doc = {"asm_like": True, "tier": "fallback", "note": "not ASM-validated, best-effort structural parse",
           "source_file": path.name, "detected_instrument": "generic-tabular", "skipped_cells": skipped,
           "measurement_documents": meas,
           "calculated_data_aggregate_document": {"calculated_data_document": calcs}}
    return doc, notes


def native_convert(path, vendor_name):
    from allotropy.parser_factory import Vendor
    from allotropy.to_allotrope import allotrope_from_file
    asm = allotrope_from_file(str(path), Vendor[vendor_name])
    return {"asm_like": True, "tier": "native", "source_file": path.name,
            "detected_instrument": vendor_name, "allotropy_document": asm}


def flatten(doc):
    by_src = {}
    for c in doc.get("calculated_data_aggregate_document", {}).get("calculated_data_document", []):
        for s in c.get("data_source_aggregate_document", {}).get("data_source_document", []):
            by_src.setdefault(s["data_source_identifier"], {}).setdefault(c["calculated_data_identifier"], c)
    rows = []
    for m in doc.get("measurement_documents", []):
        sd = m.get("sample_document", {})
        base = {"measurement_identifier": m["measurement_identifier"], "sample_identifier": sd.get("sample_identifier"),
                "well_location_identifier": sd.get("well_location_identifier")}
        for name, v in m.get("raw_measurements", {}).items():
            rows.append({**base, "field": name, "value": v.get("value"), "unit": v.get("unit"), "kind": "raw", "sources": ""})
        for c in by_src.get(m["measurement_identifier"], {}).values():
            feats = [s["data_source_feature"] for s in c["data_source_aggregate_document"]["data_source_document"]
                     if s["data_source_identifier"] == m["measurement_identifier"]]
            rows.append({**base, "field": c["calculated_data_name"], "value": c["calculated_result"].get("value"),
                         "unit": c["calculated_result"].get("unit"), "kind": "calculated", "sources": ";".join(feats)})
    return rows


FIELDS = ["measurement_identifier", "sample_identifier", "well_location_identifier", "field", "value", "unit", "kind", "sources"]


def write_csv(rows, out):
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=Path)
    ap.add_argument("--output-dir", type=Path)
    ap.add_argument("--sheet")
    ap.add_argument("--header-row", type=int, default=1)
    ap.add_argument("--decimal", choices=["dot", "comma"], default="dot")
    ap.add_argument("--calculated", nargs="*", default=[], metavar="COL")
    ap.add_argument("--raw", nargs="*", default=[], metavar="COL")
    ap.add_argument("--source", nargs="*", default=[], metavar="CALC=RAW")
    ap.add_argument("--vendor")
    ap.add_argument("--force-fallback", action="store_true")
    ap.add_argument("--format", choices=["json", "csv", "both"], default="both")
    a = ap.parse_args()
    if not a.input.is_file():
        sys.exit(f"ERROR: input file not found: {a.input}")
    out_dir = a.output_dir or a.input.parent / f"{a.input.stem}_asm_results"
    out_dir.mkdir(parents=True, exist_ok=True)
    sources = dict(s.split("=", 1) for s in a.source if "=" in s)

    doc = None
    if a.vendor and not a.force_fallback:
        if try_import_allotropy() is None:
            print("allotropy is not installed: native tier unavailable (pip install allotropy==<pinned>, after approval). Using fallback.")
        else:
            try:
                doc = native_convert(a.input, a.vendor)
                print(f"Tier native (allotropy, vendor={a.vendor}) done.")
            except Exception as e:  # noqa: BLE001
                print(f"Native conversion failed ({e}); using fallback.")
    notes = {}
    if doc is None:
        try:
            doc, notes = fallback_convert(a.input, a.sheet, a.header_row, a.calculated, a.raw, sources, a.decimal)
        except ValueError as e:
            sys.exit(f"ERROR: {e}")
        nm = len(doc["measurement_documents"])
        nc = len(doc["calculated_data_aggregate_document"]["calculated_data_document"])
        print(f"Tier fallback (NOT ASM certified): {nm} measurement(s), {nc} calculated value(s), {doc['skipped_cells']} skipped cell(s).")
        for col, why in notes.items():
            print(f"  column {col!r}: {why}")
        if nm == 0:
            print("WARNING: 0 measurements extracted; nothing was fabricated. Check header row and delimiter.", file=sys.stderr)
    if a.format in ("json", "both"):
        p = out_dir / f"{a.input.stem}_asm.json"
        p.write_text(json.dumps(doc, indent=2, default=str))
        print(f"Wrote {p}")
    if a.format in ("csv", "both"):
        if doc["tier"] == "native":
            print("Flat CSV is only produced for fallback documents.")
        else:
            rows = flatten(doc)
            p = out_dir / f"{a.input.stem}_flat.csv"
            write_csv(rows, p)
            print(f"Wrote {p} ({len(rows)} row(s))")


if __name__ == "__main__":
    main()
