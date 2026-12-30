#!/usr/bin/env python3
"""Delivery gate for an extracted dataset (CSV, JSON array, JSON Lines).

Checks against a JSON Schema subset (stdlib only): type, required, enum,
pattern, minimum, maximum, minLength, maxLength, nullable via type lists.
Also checks duplicate keys, per-field empty ratio and row count.

Usage:
  python3 dogrula.py data.jsonl --schema schema.json [--key url,date]
         [--min-rows 1] [--max-empty 0.5] [--json]

Schema: {"type":"object","required":["name"],
         "properties":{"name":{"type":"string"},"price":{"type":["number","null"]}}}
(a bare {"properties":{...}} or a top-level "items" object schema also works).

Exit codes: 0 ok, 1 validation failed, 2 usage or unreadable input.
Without --schema only structure, duplicates, emptiness and row count are checked.
CSV cells are strings: empty cell = null; integer/number/boolean are coerced.
"""
import argparse
import csv
import json
import re
import sys
from collections import Counter


def load_rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        if path.lower().endswith(".csv"):
            return list(csv.DictReader(f)), True
        text = f.read()
    if path.lower().endswith(".jsonl"):
        rows = []
        for n, line in enumerate(text.splitlines(), 1):
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError as e:
                    raise ValueError(f"line {n}: invalid JSON: {e}")
        return rows, False
    data = json.loads(text)
    if isinstance(data, dict):
        for k in ("items", "data", "results", "records", "rows"):
            if isinstance(data.get(k), list):
                return data[k], False
        return [data], False
    return data, False


def coerce(value, types):
    """Coerce a CSV string to the first matching schema type."""
    if value is None or value == "":
        return None
    for t in types:
        try:
            if t == "integer":
                return int(value)
            if t == "number":
                return float(value)
            if t == "boolean" and value.lower() in ("true", "false"):
                return value.lower() == "true"
        except ValueError:
            continue
        if t == "string":
            return value
    return value


def type_ok(v, t):
    if t == "null":
        return v is None
    if t == "string":
        return isinstance(v, str)
    if t == "boolean":
        return isinstance(v, bool)
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    if t == "array":
        return isinstance(v, list)
    if t == "object":
        return isinstance(v, dict)
    return True


def is_empty(v):
    return v is None or v == "" or v == [] or v == {}


def check_field(name, v, spec, errs, idx):
    types = spec.get("type")
    if types:
        types = types if isinstance(types, list) else [types]
        if not any(type_ok(v, t) for t in types):
            errs.append(f"row {idx}: '{name}' expected {'/'.join(types)}, got {type(v).__name__} ({str(v)[:40]})")
            return
    if v is None:
        return
    if "enum" in spec and v not in spec["enum"]:
        errs.append(f"row {idx}: '{name}' not in enum {spec['enum']}")
    if isinstance(v, str):
        if "pattern" in spec and not re.search(spec["pattern"], v):
            errs.append(f"row {idx}: '{name}' does not match pattern")
        if "minLength" in spec and len(v) < spec["minLength"]:
            errs.append(f"row {idx}: '{name}' shorter than {spec['minLength']}")
        if "maxLength" in spec and len(v) > spec["maxLength"]:
            errs.append(f"row {idx}: '{name}' longer than {spec['maxLength']}")
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        if "minimum" in spec and v < spec["minimum"]:
            errs.append(f"row {idx}: '{name}' below minimum {spec['minimum']}")
        if "maximum" in spec and v > spec["maximum"]:
            errs.append(f"row {idx}: '{name}' above maximum {spec['maximum']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--schema")
    ap.add_argument("--key", help="comma-separated fields that identify a record (duplicate check)")
    ap.add_argument("--min-rows", type=int, default=1)
    ap.add_argument("--max-empty", type=float, default=None,
                    help="fail when a field's empty ratio exceeds this (0-1); default: report only")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    try:
        rows, is_csv = load_rows(a.file)
        schema = json.load(open(a.schema, encoding="utf-8")) if a.schema else {}
    except (OSError, ValueError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    if not isinstance(rows, list) or any(not isinstance(r, dict) for r in rows):
        print("ERROR: input must be a list of objects/rows", file=sys.stderr)
        return 2

    if "items" in schema and isinstance(schema["items"], dict):
        schema = schema["items"]
    props = schema.get("properties", {})
    required = schema.get("required", [])
    errs = []

    if is_csv:
        for r in rows:
            for k, spec in props.items():
                if k in r:
                    t = spec.get("type", "string")
                    r[k] = coerce(r[k], t if isinstance(t, list) else [t])
    for i, r in enumerate(rows, 1):
        for k in required:
            if k not in r or is_empty(r[k]):
                errs.append(f"row {i}: required '{k}' missing or empty")
        for k, spec in props.items():
            if k in r:
                check_field(k, r[k], spec, errs, i)
        if schema.get("additionalProperties") is False:
            for k in r:
                if k not in props:
                    errs.append(f"row {i}: unexpected field '{k}'")

    dup_keys = []
    if a.key:
        keys = [k.strip() for k in a.key.split(",")]
        c = Counter(tuple(str(r.get(k)) for k in keys) for r in rows)
        dup_keys = [list(k) for k, n in c.items() if n > 1]
        for k in dup_keys:
            errs.append(f"duplicate key {k}")

    fields = list(props) or sorted({k for r in rows for k in r})
    empty = {}
    for k in fields:
        empty[k] = round(sum(is_empty(r.get(k)) for r in rows) / len(rows), 3) if rows else 1.0
        if a.max_empty is not None and rows and empty[k] > a.max_empty:
            errs.append(f"field '{k}' empty ratio {empty[k]} exceeds {a.max_empty}")
    if len(rows) < a.min_rows:
        errs.append(f"row count {len(rows)} below minimum {a.min_rows}")

    result = {"status": "ok" if not errs else "fail", "rows": len(rows),
              "empty_ratio": empty, "duplicate_keys": len(dup_keys), "errors": errs[:50],
              "error_count": len(errs)}
    if a.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"[{result['status'].upper()}] rows={len(rows)} errors={len(errs)} duplicates={len(dup_keys)}")
        for k, r in empty.items():
            print(f"  empty {k}: {r}")
        for e in errs[:50]:
            print(f"  - {e}")
    return 0 if not errs else 1


if __name__ == "__main__":
    sys.exit(main())
