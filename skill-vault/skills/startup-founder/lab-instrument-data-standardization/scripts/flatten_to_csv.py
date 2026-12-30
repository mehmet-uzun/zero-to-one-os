#!/usr/bin/env python3
"""Regenerate the flat CSV from a fallback-tier JSON produced by convert_instrument_data.py."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from convert_instrument_data import flatten, write_csv  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input_json", type=Path)
    ap.add_argument("-o", "--output", type=Path)
    a = ap.parse_args()
    if not a.input_json.is_file():
        sys.exit(f"ERROR: {a.input_json} not found")
    doc = json.loads(a.input_json.read_text())
    if doc.get("tier") == "native":
        sys.exit("ERROR: native allotropy documents need allotropy's own flattening utilities")
    out = a.output or a.input_json.with_name(a.input_json.stem.replace("_asm", "") + "_flat.csv")
    rows = flatten(doc)
    write_csv(rows, out)
    print(f"Wrote {out} ({len(rows)} row(s))")


if __name__ == "__main__":
    main()
