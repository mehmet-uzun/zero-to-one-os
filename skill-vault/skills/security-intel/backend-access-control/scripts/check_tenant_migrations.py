#!/usr/bin/env python3
"""CI gate for multi-tenant schemas: every table a SQL migration creates must be classified in a
tenancy manifest, tenant-scoped tables must carry the tenant column and, with --require-rls, must
have both ENABLE and FORCE ROW LEVEL SECURITY somewhere in the migration history.

Usage
  python3 check_tenant_migrations.py --manifest tenancy.json migrations/
  python3 check_tenant_migrations.py --manifest tenancy.json --require-rls --json db/migrate/*.sql
  python3 check_tenant_migrations.py --self-test

Manifest (JSON)
  {"tenant_column": "tenant_id",
   "global": ["tenants", "plans", "feature_flags"],
   "tenant": ["projects", "invoices"]}

Files are read in sorted path order (migration order). Only plain SQL is parsed; for ORM migrations
emit SQL first and point the checker at that output. Temporary tables are ignored; partitions
inherit their parent's classification. Requirements: Python 3.9+, stdlib only.
Exit codes: 0 clean, 1 violations, 2 usage error.
"""
import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

IDENT = r'(?:"[^"]+"|[A-Za-z_][\w$]*)'
QNAME = rf"{IDENT}(?:\s*\.\s*{IDENT})*"
CREATE_RE = re.compile(
    rf"\bCREATE\s+(?:(?:GLOBAL|LOCAL)\s+)?(?P<kind>TEMP(?:ORARY)?\s+|UNLOGGED\s+)?TABLE\s+"
    rf"(?:IF\s+NOT\s+EXISTS\s+)?(?P<name>{QNAME})\s*(?P<rest>\(|PARTITION\s+OF\s+(?P<parent>{QNAME})|AS\b|OF\b)?",
    re.I)
ALTER_RE = re.compile(rf"\bALTER\s+TABLE\s+(?:IF\s+EXISTS\s+)?(?:ONLY\s+)?(?P<name>{QNAME})\s+(?P<action>[^;]*)", re.I)
DROP_RE = re.compile(rf"\bDROP\s+TABLE\s+(?:IF\s+EXISTS\s+)?(?P<names>{QNAME}(?:\s*,\s*{QNAME})*)", re.I)


def norm(qname):
    """Last identifier of a possibly schema-qualified, possibly quoted name, lowercased."""
    last = re.findall(IDENT, qname)[-1]
    return (last[1:-1] if last.startswith('"') else last).lower()


def blank_noise(sql):
    """Replace comments, string literals and dollar-quoted bodies with spaces, keeping offsets and newlines."""
    out, i, n = list(sql), 0, len(sql)

    def blank(a, b):
        for k in range(a, min(b, n)):
            if out[k] != "\n":
                out[k] = " "

    while i < n:
        if sql.startswith("--", i):
            j = sql.find("\n", i)
            j = n if j < 0 else j
            blank(i, j)
            i = j
        elif sql.startswith("/*", i):
            j = sql.find("*/", i + 2)
            j = n if j < 0 else j + 2
            blank(i, j)
            i = j
        elif sql[i] == "'":
            j = i + 1
            while j < n:
                if sql[j] == "'" and j + 1 < n and sql[j + 1] == "'":
                    j += 2
                elif sql[j] == "'":
                    break
                else:
                    j += 1
            blank(i, j + 1)
            i = j + 1
        elif sql[i] == "$":
            m = re.match(r"\$[A-Za-z_]*\$", sql[i:])
            if m:
                tag = m.group(0)
                j = sql.find(tag, i + len(tag))
                j = n if j < 0 else j + len(tag)
                blank(i, j)
                i = j
            else:
                i += 1
        else:
            i += 1
    return "".join(out)


def paren_body(text, open_idx):
    depth = 0
    for k in range(open_idx, len(text)):
        if text[k] == "(":
            depth += 1
        elif text[k] == ")":
            depth -= 1
            if depth == 0:
                return text[open_idx + 1:k]
    return text[open_idx + 1:]


def top_level_items(body):
    items, depth, start = [], 0, 0
    for k, ch in enumerate(body):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "," and depth == 0:
            items.append(body[start:k])
            start = k + 1
    items.append(body[start:])
    return [x.strip() for x in items if x.strip()]


def first_ident(item):
    m = re.match(IDENT, item)
    if not m:
        return ""
    tok = m.group(0)
    return (tok[1:-1] if tok.startswith('"') else tok).lower()


def scan(files, column):
    tables = {}  # name -> state

    def state(name, where):
        return tables.setdefault(name, {"where": where, "has_col": False, "enable": False, "force": False,
                                         "parent": None, "unverifiable": True, "created": False})

    for path in files:
        raw = path.read_text(encoding="utf-8", errors="replace")
        text = blank_noise(raw)
        events = []
        for m in CREATE_RE.finditer(text):
            events.append((m.start(), "create", m))
        for m in ALTER_RE.finditer(text):
            events.append((m.start(), "alter", m))
        for m in DROP_RE.finditer(text):
            events.append((m.start(), "drop", m))
        for pos, kind, m in sorted(events, key=lambda e: e[0]):
            where = f"{path}:{text.count(chr(10), 0, pos) + 1}"
            if kind == "create":
                if m.group("kind") and m.group("kind").strip().upper().startswith("TEMP"):
                    continue
                name = norm(m.group("name"))
                st = state(name, where)
                st["where"] = where
                st["created"] = True
                st["unverifiable"] = False
                rest = (m.group("rest") or "").strip().upper()
                if rest == "(":
                    cols = {first_ident(item) for item in top_level_items(paren_body(text, m.end() - 1))}
                    st["has_col"] = st["has_col"] or column in cols
                    if "like" in cols:
                        st["unverifiable"] = True
                elif rest.startswith("PARTITION"):
                    st["parent"] = norm(m.group("parent"))
                else:
                    st["unverifiable"] = True
            elif kind == "alter":
                name = norm(m.group("name"))
                action = m.group("action")
                if re.match(r"RENAME\s+TO\s+", action, re.I):
                    new = norm(re.sub(r"(?is)^RENAME\s+TO\s+", "", action).strip().split()[0])
                    if name in tables:
                        tables[new] = tables.pop(name)
                    continue
                st = state(name, where)
                if re.search(rf"\bADD\s+(?:COLUMN\s+)?(?:IF\s+NOT\s+EXISTS\s+)?\"?{re.escape(column)}\"?\b", action, re.I):
                    st["has_col"] = True
                if re.search(r"\bENABLE\s+ROW\s+LEVEL\s+SECURITY\b", action, re.I):
                    st["enable"] = True
                if re.search(r"\bNO\s+FORCE\s+ROW\s+LEVEL\s+SECURITY\b", action, re.I):
                    st["force"] = False
                elif re.search(r"\bFORCE\s+ROW\s+LEVEL\s+SECURITY\b", action, re.I):
                    st["force"] = True
                if re.search(r"\bDISABLE\s+ROW\s+LEVEL\s+SECURITY\b", action, re.I):
                    st["enable"] = False
                if re.search(rf"\bDROP\s+(?:COLUMN\s+)?(?:IF\s+EXISTS\s+)?\"?{re.escape(column)}\"?\b", action, re.I):
                    st["has_col"] = False
            else:
                for part in re.split(r"\s*,\s*", m.group("names")):
                    tables.pop(norm(part), None)
    return tables


def check(tables, manifest, require_rls):
    column = manifest.get("tenant_column", "tenant_id")
    glob = {t.lower() for t in manifest.get("global", [])}
    ten = {t.lower() for t in manifest.get("tenant", [])}
    errors, warnings = [], []
    for both in sorted(glob & ten):
        errors.append(("manifest", both, "listed as both global and tenant"))

    def classify(name, seen=()):
        st = tables.get(name)
        if st and st["parent"] and name not in glob and name not in ten and st["parent"] not in seen:
            return classify(st["parent"], seen + (name,))
        return "global" if name in glob else "tenant" if name in ten else None

    for name, st in sorted(tables.items()):
        cls = classify(name)
        if cls is None:
            errors.append((st["where"], name, "table is not classified in the manifest (add it to 'global' or 'tenant')"))
            continue
        if st["parent"]:
            continue
        if cls == "tenant":
            if not st["has_col"]:
                msg = f"tenant-scoped table has no '{column}' column"
                (warnings if st["unverifiable"] else errors).append(
                    (st["where"], name, msg + (" (not created by a plain column list here: verify manually)"
                                               if st["unverifiable"] else "")))
            if require_rls and not (st["enable"] and st["force"]):
                missing = [w for w, ok in (("ENABLE", st["enable"]), ("FORCE", st["force"])) if not ok]
                errors.append((st["where"], name, f"tenant-scoped table lacks {' and '.join(missing)} ROW LEVEL SECURITY"))
        elif cls == "global" and st["has_col"]:
            warnings.append((st["where"], name, f"global table has a '{column}' column: should it be tenant-scoped?"))
    for name in sorted(ten - set(tables)):
        warnings.append(("manifest", name, "tenant table never created in the scanned migrations"))
    return errors, warnings


def collect(paths):
    files = []
    for p in map(Path, paths):
        files += sorted(p.rglob("*.sql")) if p.is_dir() else [p]
    return sorted(set(files))


def run(manifest_path, paths, require_rls, as_json):
    try:
        manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        sys.stderr.write(f"cannot read manifest: {exc}\n")
        return 2
    files = collect(paths)
    if not files:
        sys.stderr.write("no .sql files found\n")
        return 2
    tables = scan(files, manifest.get("tenant_column", "tenant_id"))
    errors, warnings = check(tables, manifest, require_rls)
    if as_json:
        print(json.dumps({"files": len(files), "tables": len(tables),
                          "errors": [dict(zip(("where", "table", "message"), e)) for e in errors],
                          "warnings": [dict(zip(("where", "table", "message"), w)) for w in warnings]}, indent=2))
    else:
        for where, name, msg in errors:
            print(f"ERROR {where} {name}: {msg}")
        for where, name, msg in warnings:
            print(f"WARN  {where} {name}: {msg}")
        print(f"{len(files)} file(s), {len(tables)} table(s), {len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors else 0


def self_test():
    migrations = {
        "001_init.sql": """
            -- tenants root; comment mentions CREATE TABLE fake (x int)
            CREATE TABLE tenants (id uuid PRIMARY KEY, slug text NOT NULL);
            CREATE TABLE IF NOT EXISTS public."projects" (
              id uuid PRIMARY KEY,
              tenant_id uuid NOT NULL REFERENCES tenants(id),
              name text DEFAULT 'CREATE TABLE nope (a int)',
              CONSTRAINT uq UNIQUE (tenant_id, name)
            );
            ALTER TABLE projects ENABLE ROW LEVEL SECURITY;
            ALTER TABLE projects FORCE ROW LEVEL SECURITY;
            CREATE TEMP TABLE scratch (a int);
            CREATE FUNCTION f() RETURNS void LANGUAGE plpgsql AS $$ BEGIN CREATE TABLE inside_fn (a int); END $$;
        """,
        "002_invoices.sql": """
            CREATE TABLE invoices (id uuid PRIMARY KEY, amount_cents bigint NOT NULL);
            ALTER TABLE invoices ADD COLUMN tenant_id uuid NOT NULL;
            ALTER TABLE invoices ENABLE ROW LEVEL SECURITY;
            CREATE TABLE audit_events (id bigserial PRIMARY KEY, payload jsonb);
            CREATE TABLE notes (id uuid PRIMARY KEY, body text);
            CREATE TABLE events (id uuid, tenant_id uuid NOT NULL, at timestamptz) PARTITION BY RANGE (at);
            CREATE TABLE events_2026 PARTITION OF events FOR VALUES FROM ('2026-01-01') TO ('2027-01-01');
            ALTER TABLE events ENABLE ROW LEVEL SECURITY;
            ALTER TABLE events FORCE ROW LEVEL SECURITY;
            CREATE TABLE plans (id uuid PRIMARY KEY, tenant_id uuid);
            CREATE TABLE old_stuff (id int);
            DROP TABLE IF EXISTS old_stuff;
        """,
    }
    manifest = {"tenant_column": "tenant_id", "global": ["tenants", "plans"],
                "tenant": ["projects", "invoices", "notes", "events", "never_created"]}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, body in migrations.items():
            (root / name).write_text(body, encoding="utf-8")
        tables = scan(collect([str(root)]), "tenant_id")
        errors, warnings = check(tables, manifest, require_rls=True)
    got_errors = {(t, m.split(" (")[0]) for _, t, m in errors}
    expected_errors = {
        ("invoices", "tenant-scoped table lacks FORCE ROW LEVEL SECURITY"),
        ("audit_events", "table is not classified in the manifest"),
        ("notes", "tenant-scoped table has no 'tenant_id' column"),
        ("notes", "tenant-scoped table lacks ENABLE and FORCE ROW LEVEL SECURITY"),
    }
    got_warn = {t for _, t, _ in warnings}
    checks = [
        ("expected errors found", expected_errors <= got_errors),
        ("no unexpected errors", got_errors <= expected_errors),
        ("comment, string and function bodies ignored", not {"fake", "nope", "inside_fn"} & set(tables)),
        ("temp table ignored", "scratch" not in tables),
        ("dropped table ignored", "old_stuff" not in tables),
        ("partition inherits parent", "events_2026" not in {t for _, t, _ in errors}),
        ("quoted schema-qualified name parsed", tables.get("projects", {}).get("has_col") is True),
        ("global table with tenant column warns", "plans" in got_warn),
        ("missing tenant table warns", "never_created" in got_warn),
    ]
    for label, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {label}")
    if not all(ok for _, ok in checks):
        print("errors:", sorted(got_errors))
        print("warnings:", sorted(got_warn))
        return 1
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Tenancy manifest and RLS gate for SQL migrations")
    ap.add_argument("paths", nargs="*", help="migration files or directories (scanned for *.sql)")
    ap.add_argument("--manifest", help="JSON manifest with tenant_column, global, tenant")
    ap.add_argument("--require-rls", action="store_true", help="tenant tables need ENABLE and FORCE RLS")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--self-test", action="store_true", help="run built-in checks and exit")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.manifest or not args.paths:
        ap.print_usage(sys.stderr)
        return 2
    return run(args.manifest, args.paths, args.require_rls, args.json)


if __name__ == "__main__":
    sys.exit(main())
