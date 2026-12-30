#!/usr/bin/env python3
"""Backward-compatibility gate for database schema or API contract changes.

During a rolling, canary or blue-green deploy the old and new application
versions run at the same time against the same schema and clients, so every
change must be readable by both. This tool diffs a before/after snapshot and
classifies each change as breaking, potentially breaking or safe, with the
expand-contract step that makes it safe.

Input formats (JSON):
  database: {"tables": {"<table>": {"columns": {"<col>": {"type": "varchar", "nullable": true,
             "default": null, "length": 255}}, "constraints": {"primary_key": [...],
             "unique": [...], "foreign_key": [...], "check": [...]}}}}
  api:      an OpenAPI-like document: {"paths": {"/x": {"get": {"parameters": [...],
             "responses": {...}}}}, "components": {"schemas": {...}}}

Usage:
  python3 compatibility_checker.py --before before.json --after after.json --type database
  python3 compatibility_checker.py --before old-openapi.json --after new-openapi.json --type api --format json
  python3 compatibility_checker.py ... --accepted accepted.json   # owner-approved field paths (JSON list)
Exit (CI gate): 0 compatible, 1 potentially breaking, 2 breaking, 3 input error.
Items listed in --accepted are reported but do not affect the exit code.
"""
import argparse
import json
import sys
from difflib import SequenceMatcher

SQL_TYPES = {
    "varchar": {"text": "safe", "nvarchar": "safe", "char": "potential"},
    "char": {"varchar": "safe", "text": "safe"},
    "text": {"varchar": "potential"},
    "smallint": {"int": "safe", "integer": "safe", "bigint": "safe", "decimal": "safe"},
    "int": {"bigint": "safe", "decimal": "safe", "smallint": "potential", "float": "potential"},
    "integer": {"bigint": "safe", "decimal": "safe", "smallint": "potential", "float": "potential"},
    "bigint": {"decimal": "safe", "int": "potential", "integer": "potential"},
    "decimal": {"float": "potential", "int": "potential", "bigint": "potential"},
    "float": {"double": "safe", "decimal": "potential"},
    "datetime": {"timestamp": "safe", "timestamptz": "safe", "date": "potential"},
    "timestamp": {"timestamptz": "potential", "datetime": "safe", "date": "potential"},
    "boolean": {"tinyint": "safe"},
}
JSON_TYPES = {"integer": {"number": "safe"}, "number": {"integer": "potential"}}


def severity_of_type_change(table, before, after):
    if before == after:
        return None
    return table.get(before, {}).get(after, "breaking")


class Report:
    def __init__(self):
        self.items = []

    def add(self, severity, path, description, fix):
        self.items.append({"severity": severity, "path": path, "description": description, "fix": fix})


def check_database(before, after, rep):
    bt, at = before.get("tables", {}), after.get("tables", {})
    for t in sorted(set(bt) - set(at)):
        rep.add("breaking", f"tables.{t}", f"table `{t}` removed",
                "Stop all reads and writes in a release first; drop the table in a later release once no running version uses it.")
    for t in sorted(set(at) - set(bt)):
        rep.add("safe", f"tables.{t}", f"table `{t}` added", "Additive; create it before the code that uses it ships.")
    for t in sorted(set(bt) & set(at)):
        bc, ac = bt[t].get("columns", {}), at[t].get("columns", {})
        removed, added = set(bc) - set(ac), set(ac) - set(bc)
        for c in sorted(removed):
            hint = ""
            candidates = [a for a in sorted(added) if ac[a].get("type") == bc[c].get("type")]
            best = max(candidates, key=lambda a: SequenceMatcher(None, a, c).ratio(), default=None)
            if best and SequenceMatcher(None, best, c).ratio() >= 0.5:
                hint = f" Looks like a rename to `{best}`: add the new column, dual-write, backfill, switch reads, then drop the old one."
            rep.add("breaking", f"tables.{t}.columns.{c}", f"column `{t}.{c}` removed",
                    "Expand-contract: keep the column until no deployed version reads or writes it, then drop it in a later release." + hint)
        for c in sorted(added):
            col = ac[c]
            if col.get("nullable", True) is False and col.get("default") is None:
                rep.add("breaking", f"tables.{t}.columns.{c}", f"required column `{t}.{c}` added without default",
                        "Old code inserts without it and fails. Add it nullable (or with a default), backfill in batches, enforce NOT NULL in a later release.")
            else:
                rep.add("safe", f"tables.{t}.columns.{c}", f"column `{t}.{c}` added", "Additive.")
        for c in sorted(set(bc) & set(ac)):
            b, a = bc[c], ac[c]
            sev = severity_of_type_change(SQL_TYPES, str(b.get("type", "")).lower(), str(a.get("type", "")).lower())
            if sev and sev != "safe":
                rep.add("breaking" if sev == "breaking" else "potentially_breaking", f"tables.{t}.columns.{c}.type",
                        f"`{t}.{c}` type {b.get('type')} -> {a.get('type')}",
                        "Add a new column of the new type, dual-write, backfill, switch reads, drop the old column later; check every existing value converts.")
            elif sev == "safe":
                rep.add("safe", f"tables.{t}.columns.{c}.type", f"`{t}.{c}` widened {b.get('type')} -> {a.get('type')}", "Widening; confirm the migration does not rewrite or lock a large table.")
            if b.get("nullable", True) and a.get("nullable", True) is False:
                rep.add("breaking", f"tables.{t}.columns.{c}.nullable", f"`{t}.{c}` becomes NOT NULL",
                        "Backfill NULLs first, make every writer set the value, then add the constraint (validate separately where the database supports it).")
            bl, al = b.get("length"), a.get("length")
            if bl and al and al < bl:
                rep.add("potentially_breaking", f"tables.{t}.columns.{c}.length", f"`{t}.{c}` length {bl} -> {al}",
                        "Verify no existing value exceeds the new length (SELECT max(length(col))) before shrinking.")
        bcon, acon = bt[t].get("constraints", {}), at[t].get("constraints", {})
        for kind in ("primary_key", "unique", "foreign_key", "check"):
            bset = {json.dumps(x, sort_keys=True) for x in (bcon.get(kind) or [])}
            aset = {json.dumps(x, sort_keys=True) for x in (acon.get(kind) or [])}
            for x in sorted(aset - bset):
                sev = "breaking" if kind == "primary_key" else "potentially_breaking"
                rep.add(sev, f"tables.{t}.constraints.{kind}", f"{kind} {x} added on `{t}`",
                        "Existing rows or old code may violate it: validate data first, add the constraint without a long lock, roll out after all writers comply.")
            for x in sorted(bset - aset):
                sev = "breaking" if kind == "primary_key" else ("potentially_breaking" if kind == "foreign_key" else "safe")
                rep.add(sev, f"tables.{t}.constraints.{kind}", f"{kind} {x} removed from `{t}`",
                        "Relaxing; make sure the application still enforces what the constraint guaranteed.")


def params_by_name(op):
    return {p.get("name"): p for p in op.get("parameters", []) if isinstance(p, dict) and p.get("name")}


def response_schema(resp):
    return (resp or {}).get("content", {}).get("application/json", {}).get("schema", {})


def check_api(before, after, rep):
    bp, ap = before.get("paths", {}), after.get("paths", {})
    for path in sorted(bp):
        for method in sorted(m for m in bp[path] if isinstance(bp[path][m], dict)):
            if path not in ap or method not in ap[path]:
                rep.add("breaking", f"paths.{path}.{method}", f"{method.upper()} {path} removed",
                        "Deprecate first (Deprecation/Sunset headers, docs), keep serving until consumers have moved, then remove.")
                continue
            bo, ao = bp[path][method], ap[path][method]
            bpar, apar = params_by_name(bo), params_by_name(ao)
            for name in sorted(set(apar) - set(bpar)):
                if apar[name].get("required"):
                    rep.add("breaking", f"paths.{path}.{method}.parameters.{name}", f"required parameter `{name}` added to {method.upper()} {path}",
                            "Make it optional with a server-side default; require it only in a new version.")
            for name in sorted(set(bpar) & set(apar)):
                if apar[name].get("required") and not bpar[name].get("required"):
                    rep.add("breaking", f"paths.{path}.{method}.parameters.{name}", f"parameter `{name}` became required", "Keep it optional; default on the server.")
            for code in sorted(set(bo.get("responses", {})) & set(ao.get("responses", {}))):
                if response_schema(bo["responses"][code]) != response_schema(ao["responses"][code]):
                    rep.add("potentially_breaking", f"paths.{path}.{method}.responses.{code}", f"{method.upper()} {path} {code} response schema changed",
                            "Only add fields; never remove or retype fields clients may read. Version the endpoint for anything else.")
    bs = before.get("components", {}).get("schemas", {})
    as_ = after.get("components", {}).get("schemas", {})
    for name in sorted(set(bs) & set(as_)):
        bprops, aprops = bs[name].get("properties", {}), as_[name].get("properties", {})
        for prop in sorted(set(bprops) - set(aprops)):
            rep.add("breaking", f"components.schemas.{name}.properties.{prop}", f"`{name}.{prop}` removed",
                    "Keep the field (mark deprecated) until consumers stop reading it.")
        for prop in sorted(set(as_[name].get("required", [])) - set(bs[name].get("required", []))):
            rep.add("breaking", f"components.schemas.{name}.required", f"`{name}.{prop}` became required",
                    "Old clients do not send it; default it server-side or require it only in a new version.")
        for prop in sorted(set(bprops) & set(aprops)):
            sev = severity_of_type_change(JSON_TYPES, bprops[prop].get("type"), aprops[prop].get("type"))
            if sev and sev != "safe":
                rep.add("breaking" if sev == "breaking" else "potentially_breaking", f"components.schemas.{name}.properties.{prop}.type",
                        f"`{name}.{prop}` type {bprops[prop].get('type')} -> {aprops[prop].get('type')}",
                        "Add a new field with the new type and deprecate the old one.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--before", required=True)
    ap.add_argument("--after", required=True)
    ap.add_argument("--type", choices=["database", "api"], default="database")
    ap.add_argument("--accepted", help="JSON list of field paths the owner accepted in writing")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    args = ap.parse_args()
    try:
        with open(args.before, encoding="utf-8") as fh:
            before = json.load(fh)
        with open(args.after, encoding="utf-8") as fh:
            after = json.load(fh)
        accepted = set()
        if args.accepted:
            with open(args.accepted, encoding="utf-8") as fh:
                accepted = set(json.load(fh))
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 3

    rep = Report()
    (check_database if args.type == "database" else check_api)(before, after, rep)
    for item in rep.items:
        item["accepted"] = item["path"] in accepted
    gating = [i for i in rep.items if not i["accepted"]]
    breaking = sum(1 for i in gating if i["severity"] == "breaking")
    potential = sum(1 for i in gating if i["severity"] == "potentially_breaking")
    verdict = "breaking" if breaking else ("potentially_breaking" if potential else "compatible")

    if args.format == "json":
        print(json.dumps({"verdict": verdict, "breaking": breaking, "potentially_breaking": potential, "items": rep.items}, indent=2))
    else:
        print(f"Compatibility ({args.type}): {verdict.upper()}  breaking={breaking} potentially_breaking={potential}")
        order = {"breaking": 0, "potentially_breaking": 1, "safe": 2}
        for i in sorted(rep.items, key=lambda x: order[x["severity"]]):
            tag = "ACCEPTED " if i["accepted"] else ""
            print(f"- [{tag}{i['severity']}] {i['description']}")
            if i["severity"] != "safe":
                print(f"    fix: {i['fix']}")
    return 2 if breaking else (1 if potential else 0)


if __name__ == "__main__":
    sys.exit(main())
