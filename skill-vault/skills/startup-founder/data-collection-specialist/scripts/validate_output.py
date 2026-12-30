#!/usr/bin/env python3
"""Delivery gate for collected data. Stdlib only.

Usage: validate_output.py FILE [--required f1,f2] [--key id] [--min-rows N] [--json]
Exit 0 = ok (deliver). Exit 1 = warning or error (fix and re-collect).
Supports .json (list or {"items": [...]}), .jsonl, .csv, .md/.txt (non-empty check only).
"""
import argparse, csv, json, os, sys


def load_rows(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".json":
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            for k in ("items", "rows", "data", "results", "records"):
                if isinstance(data.get(k), list):
                    return data[k]
            return [data] if data else []
        return data if isinstance(data, list) else [data]
    if ext == ".jsonl":
        with open(path, encoding="utf-8") as f:
            return [json.loads(l) for l in f if l.strip()]
    if ext == ".csv":
        with open(path, encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))
    with open(path, encoding="utf-8") as f:
        text = f.read()
    return [{"text": text}] if text.strip() else []


def check(args):
    if not os.path.exists(args.file):
        return {"status": "error", "message": "file not found: " + args.file}
    try:
        rows = load_rows(args.file)
    except (ValueError, OSError, csv.Error) as e:
        return {"status": "error", "message": "unreadable or malformed: %s" % e}
    n = len(rows)
    if n == 0:
        return {"status": "warning", "message": "no rows", "rows": 0}
    if n < args.min_rows:
        return {"status": "warning", "message": "only %d rows, expected at least %d" % (n, args.min_rows), "rows": n}
    dicts = [r for r in rows if isinstance(r, dict)]
    empty, problems = {}, []
    fields = set()
    for r in dicts:
        fields.update(r.keys())
    for f in sorted(fields):
        e = sum(1 for r in dicts if r.get(f) in (None, "", [], {}))
        if e:
            empty[f] = e
    for f in [x for x in (args.required or "").split(",") if x]:
        if f not in fields:
            problems.append("required field missing: " + f)
        elif empty.get(f):
            problems.append("required field %s empty in %d rows" % (f, empty[f]))
    dup = 0
    if args.key:
        seen = set()
        for r in dicts:
            k = str(r.get(args.key))
            dup += k in seen
            seen.add(k)
        if dup:
            problems.append("%d duplicate values of key %s" % (dup, args.key))
    out = {"status": "error" if problems else "ok", "rows": n, "empty_values": empty, "duplicates": dup}
    if problems:
        out["message"] = "; ".join(problems)
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("file")
    p.add_argument("--required")
    p.add_argument("--key")
    p.add_argument("--min-rows", type=int, default=1)
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    r = check(a)
    print(json.dumps(r, ensure_ascii=False, indent=2) if a.json else "[%s] %s" % (r["status"].upper(), r))
    sys.exit(0 if r["status"] == "ok" else 1)


if __name__ == "__main__":
    main()
