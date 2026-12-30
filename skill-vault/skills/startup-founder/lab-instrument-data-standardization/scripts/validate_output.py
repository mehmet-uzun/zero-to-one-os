#!/usr/bin/env python3
"""Structurally validate a document from convert_instrument_data.py.
Exit 0 pass, 1 errors (or warnings with --strict), 2 unreadable."""
import argparse
import json
import sys
from pathlib import Path


def validate(doc):
    errors, warnings = [], []
    for k in ("asm_like", "tier", "source_file", "measurement_documents"):
        if k not in doc:
            errors.append(f"missing top-level field: {k}")
    tier = doc.get("tier")
    if tier == "native":
        if "allotropy_document" not in doc:
            errors.append("native document without allotropy_document")
        return errors, warnings
    if tier != "fallback":
        warnings.append(f"unrecognized tier: {tier!r}")
    elif "note" not in doc:
        warnings.append("fallback document missing 'note'")
    if doc.get("skipped_cells"):
        warnings.append(f"{doc['skipped_cells']} non-numeric cell(s) were skipped")
    ms = doc.get("measurement_documents", [])
    if not isinstance(ms, list):
        return errors + ["measurement_documents must be a list"], warnings
    if not ms:
        warnings.append("no measurements extracted")
    seen = set()
    for i, m in enumerate(ms):
        mid = m.get("measurement_identifier")
        if not mid:
            errors.append(f"measurement_documents[{i}] missing measurement_identifier")
        elif mid in seen:
            errors.append(f"duplicate measurement_identifier: {mid}")
        else:
            seen.add(mid)
        raw = m.get("raw_measurements", {})
        if not isinstance(raw, dict):
            errors.append(f"measurement_documents[{i}].raw_measurements must be an object")
            continue
        for f, v in raw.items():
            if not isinstance(v, dict) or "value" not in v:
                errors.append(f"raw_measurements[{f!r}] in {mid} needs a 'value'")
                continue
            if v["value"] is not None and (isinstance(v["value"], bool) or not isinstance(v["value"], (int, float))):
                errors.append(f"raw_measurements[{f!r}] in {mid} is not numeric: {v['value']!r}")
            if v.get("unit") is None:
                warnings.append(f"raw_measurements[{f!r}] in {mid} has no unit")
    for i, c in enumerate(doc.get("calculated_data_aggregate_document", {}).get("calculated_data_document", [])):
        if "value" not in c.get("calculated_result", {}):
            errors.append(f"calculated_data_document[{i}] missing calculated_result.value")
        src = c.get("data_source_aggregate_document", {}).get("data_source_document", [])
        if not src:
            errors.append(f"calculated_data_document[{i}] ({c.get('calculated_data_name')}) has no data source: calculated values must be traceable")
        for s in src:
            if s.get("data_source_identifier") not in seen:
                errors.append(f"calculated_data_document[{i}] references unknown measurement {s.get('data_source_identifier')!r}")
            else:
                m = next(x for x in ms if x["measurement_identifier"] == s["data_source_identifier"])
                if s.get("data_source_feature") not in m.get("raw_measurements", {}):
                    errors.append(f"calculated_data_document[{i}] references missing raw feature {s.get('data_source_feature')!r}")
    return errors, warnings


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input_json", type=Path)
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    try:
        doc = json.loads(a.input_json.read_text())
    except (OSError, json.JSONDecodeError) as e:
        print(f"FAIL: cannot read JSON: {e}")
        sys.exit(2)
    errors, warnings = validate(doc)
    for w in warnings:
        print(f"WARN: {w}")
    for e in errors:
        print(f"ERROR: {e}")
    if errors or (warnings and a.strict):
        print(f"FAIL: {len(errors)} error(s), {len(warnings)} warning(s)")
        sys.exit(1)
    print(f"PASS: 0 errors, {len(warnings)} warning(s)")


if __name__ == "__main__":
    main()
