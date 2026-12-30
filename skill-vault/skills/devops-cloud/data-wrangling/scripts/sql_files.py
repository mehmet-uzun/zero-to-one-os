#!/usr/bin/env python3
"""Run read-only SQL over CSV and multi-sheet XLSX files with DuckDB.

Local only. No package installation at runtime, no network, no extensions.
Inputs must be regular files inside --root. After loading, the connection is
locked (external access disabled, configuration locked), so SQL cannot read or
write any other file. Only single read-only statements are accepted.

Requirements: Python 3.10+, duckdb, openpyxl (for .xlsx).

    python3 sql_files.py --root . --files orders.csv customers.xlsx --action inspect
    python3 sql_files.py --root . --files orders.csv --action query \
        --sql "SELECT region, COUNT(*) n FROM orders GROUP BY region"
    python3 sql_files.py --root . --files orders.csv --action summary --table orders
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path

SCRIPT_VERSION = "1"
MAX_FILE_BYTES = 512 * 1024 * 1024
MAX_SHEET_ROWS = 1_000_000
ALLOWED_FIRST_WORDS = {"select", "with", "from", "describe", "show", "summarize", "pivot", "values", "explain"}
SUFFIXES = {".csv", ".tsv", ".xlsx"}


def fail(message: str):
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(2)


def checked_file(raw: str, root: Path) -> Path:
    if "://" in raw or raw.startswith("~") or ".." in Path(raw).parts:
        fail("URLs, '~' and '..' are not accepted as input paths")
    path = Path(raw)
    if not path.is_absolute():
        path = root / path
    if path.is_symlink():
        fail("symlinks are not accepted")
    try:
        resolved = path.resolve(strict=True)
        info = resolved.stat()
    except OSError:
        fail("an input file is not accessible")
    try:
        resolved.relative_to(root)
    except ValueError:
        fail("an input file is outside --root")
    if not stat.S_ISREG(info.st_mode):
        fail("inputs must be regular files")
    if info.st_size > MAX_FILE_BYTES:
        fail(f"input exceeds the {MAX_FILE_BYTES} byte limit")
    if resolved.suffix.lower() not in SUFFIXES:
        fail("supported inputs: .csv .tsv .xlsx")
    return resolved


def sanitize(name: str, fallback: str) -> str:
    cleaned = re.sub(r"\W", "_", str(name).strip()) or fallback
    return f"t_{cleaned}" if cleaned[0].isdigit() else cleaned


def unique(name: str, used: set[str]) -> str:
    candidate, i = name, 1
    while candidate.casefold() in used:
        candidate = f"{name}_{i}"
        i += 1
    used.add(candidate.casefold())
    return candidate


def q(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def lit(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def files_hash(paths: list[Path]) -> str:
    h = hashlib.sha256(SCRIPT_VERSION.encode())
    for p in sorted(paths, key=str):
        h.update(p.name.encode())
        with p.open("rb") as handle:
            while chunk := handle.read(1 << 20):
                h.update(chunk)
    return h.hexdigest()


def column_type(values: list) -> str:
    present = [v for v in values if v is not None]
    if not present:
        return "VARCHAR"
    if all(isinstance(v, bool) for v in present):
        return "BOOLEAN"
    if all(isinstance(v, int) and not isinstance(v, bool) for v in present):
        return "BIGINT"
    if all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in present):
        return "DOUBLE"
    if all(isinstance(v, dt.datetime) for v in present):
        return "TIMESTAMP"
    if all(isinstance(v, dt.date) and not isinstance(v, dt.datetime) for v in present):
        return "DATE"
    return "VARCHAR"


def load_xlsx(con, path: Path, tables: dict[str, str], used: set[str]) -> None:
    try:
        import openpyxl
    except ImportError:
        fail("openpyxl is required for .xlsx inputs (install it before running)")
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        for ws in wb.worksheets:
            rows = []
            for i, row in enumerate(ws.iter_rows(values_only=True)):
                if i > MAX_SHEET_ROWS:
                    fail(f"sheet exceeds {MAX_SHEET_ROWS} rows; convert to CSV or Parquet and use an out-of-core engine")
                rows.append(row)
            while rows and all(v is None for v in rows[-1]):
                rows.pop()
            if not rows:
                continue
            width = max(len(r) for r in rows)
            header_used: set[str] = set()
            header = [
                unique(sanitize(rows[0][j] if j < len(rows[0]) and rows[0][j] is not None else "", f"col{j + 1}"), header_used)
                for j in range(width)
            ]
            body = [tuple((r[j] if j < len(r) else None) for j in range(width)) for r in rows[1:]]
            body = [tuple(None if v == "" else v for v in r) for r in body]
            types = [column_type([r[j] for r in body]) for j in range(width)]
            body = [
                tuple(str(v) if (types[j] == "VARCHAR" and v is not None and not isinstance(v, str)) else v for j, v in enumerate(r))
                for r in body
            ]
            table = unique(sanitize(ws.title, "sheet"), used)
            cols = ", ".join(f"{q(h)} {t}" for h, t in zip(header, types))
            con.execute(f"CREATE TABLE {q(table)} ({cols})")
            if body:
                con.executemany(f"INSERT INTO {q(table)} VALUES ({', '.join('?' for _ in header)})", body)
            tables[table] = f"{path.name}:{ws.title}"
    finally:
        wb.close()


def load_csv(con, path: Path, tables: dict[str, str], used: set[str]) -> None:
    table = unique(sanitize(path.stem, "table"), used)
    delim = "\t" if path.suffix.lower() == ".tsv" else ","
    con.execute(
        f"CREATE TABLE {q(table)} AS SELECT * FROM read_csv_auto({lit(str(path))}, delim={lit(delim)}, header=true)"
    )
    tables[table] = path.name


def build(con, paths: list[Path]) -> dict[str, str]:
    tables: dict[str, str] = {}
    used: set[str] = set()
    for p in paths:
        if p.suffix.lower() == ".xlsx":
            load_xlsx(con, p, tables, used)
        else:
            load_csv(con, p, tables, used)
    if not tables:
        fail("no tables were loaded")
    return tables


def lock(con) -> None:
    con.execute("SET enable_external_access=false")
    con.execute("SET lock_configuration=true")


def check_sql(sql: str) -> str:
    text = sql.strip().rstrip(";").strip()
    if not text or ";" in text:
        fail("exactly one statement is accepted")
    first = re.match(r"\s*(?:\(\s*)*([A-Za-z]+)", text)
    if not first or first.group(1).lower() not in ALLOWED_FIRST_WORDS:
        fail("only read-only statements are accepted (SELECT, WITH, FROM, DESCRIBE, SHOW, SUMMARIZE, PIVOT, VALUES, EXPLAIN)")
    return text


def show(columns: list[str], rows: list[tuple], limit: int) -> None:
    shown = rows[:limit]
    widths = [min(40, max([len(str(c))] + [len(str(r[i])) for r in shown])) for i, c in enumerate(columns)]
    print(" | ".join(str(c).ljust(widths[i]) for i, c in enumerate(columns)))
    print("-+-".join("-" * w for w in widths))
    for r in shown:
        print(" | ".join(str(v)[:40].ljust(widths[i]) for i, v in enumerate(r)))
    note = f" (showing first {limit})" if len(rows) > limit else ""
    print(f"\n{len(rows)} rows{note}")


def export(columns: list[str], rows: list[tuple], target: str, root: Path, force: bool) -> None:
    out = Path(target)
    out = out if out.is_absolute() else root / out
    out = Path(os.path.abspath(out))
    try:
        out.relative_to(root)
    except ValueError:
        fail("--output-file must be inside --root")
    if out.exists() and not force:
        fail("output exists; pass --force to replace it (write to a new path by default)")
    out.parent.mkdir(parents=True, exist_ok=True)
    ext = out.suffix.lower()
    if ext == ".csv":
        with out.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(columns)
            w.writerows(rows)
    elif ext == ".json":
        recs = [{c: (v.isoformat() if hasattr(v, "isoformat") else v) for c, v in zip(columns, r)} for r in rows]
        out.write_text(json.dumps(recs, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    elif ext == ".md":
        lines = ["| " + " | ".join(columns) + " |", "| " + " | ".join("---" for _ in columns) + " |"]
        lines += ["| " + " | ".join(str(v).replace("|", "\\|") for v in r) + " |" for r in rows]
        out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    else:
        fail("output format must be .csv, .json or .md")
    # reopen and reconcile
    if ext == ".csv":
        with out.open(newline="", encoding="utf-8") as f:
            written = sum(1 for _ in csv.reader(f)) - 1
        if written != len(rows):
            fail(f"reconciliation failed: wrote {written} rows, expected {len(rows)}")
    print(f"exported {len(rows)} rows to {out.name}")


def main() -> int:
    p = argparse.ArgumentParser(description="Read-only SQL over CSV/TSV/XLSX files (DuckDB).")
    p.add_argument("--root", default=".", help="Directory that bounds all input and output paths")
    p.add_argument("--files", nargs="+", required=True)
    p.add_argument("--action", choices=["inspect", "query", "summary"], required=True)
    p.add_argument("--sql")
    p.add_argument("--table")
    p.add_argument("--sample", type=int, default=0, help="inspect: also print N sample rows (default 0; rows may be sensitive)")
    p.add_argument("--max-print-rows", type=int, default=200)
    p.add_argument("--expect-rows", type=int, help="query: fail if the result row count differs (join reconciliation)")
    p.add_argument("--output-file", help="query: .csv, .json or .md under --root")
    p.add_argument("--force", action="store_true")
    p.add_argument("--no-cache", action="store_true", help="Do not keep a content-hashed database under <root>/.cache/data-wrangling/")
    a = p.parse_args()

    try:
        import duckdb
    except ImportError:
        fail("duckdb is required (pip install duckdb in your own environment; this script never installs packages)")

    root = Path(a.root).resolve(strict=True)
    paths = [checked_file(f, root) for f in a.files]
    if a.action == "query" and not a.sql:
        fail("--sql is required for query")
    if a.action == "summary" and not a.table:
        fail("--table is required for summary")

    if a.no_cache:
        con = duckdb.connect(":memory:")
        tables = build(con, paths)
    else:
        cache_dir = root / ".cache" / "data-wrangling"
        digest = files_hash(paths)
        db_path, map_path = cache_dir / f"{digest}.duckdb", cache_dir / f"{digest}.tables.json"
        if not (db_path.exists() and map_path.exists()):
            cache_dir.mkdir(parents=True, exist_ok=True)
            tmp = cache_dir / f"{digest}.building.duckdb"
            if tmp.exists():
                tmp.unlink()
            builder = duckdb.connect(str(tmp))
            tables = build(builder, paths)
            builder.close()
            tmp.replace(db_path)
            map_path.write_text(json.dumps(tables), encoding="utf-8")
        else:
            tables = json.loads(map_path.read_text(encoding="utf-8"))
        con = duckdb.connect(str(db_path), read_only=True)
    lock(con)

    if a.action == "inspect":
        for table, origin in tables.items():
            cols = con.execute(f"DESCRIBE {q(table)}").fetchall()
            n = con.execute(f"SELECT COUNT(*) FROM {q(table)}").fetchone()[0]
            print(f"\nTable {table}  (from {origin})  rows={n}")
            for c in cols:
                nn = con.execute(f"SELECT COUNT({q(c[0])}) FROM {q(table)}").fetchone()[0]
                print(f"  {c[0]:<30} {c[1]:<12} non-null {nn}/{n}")
            if a.sample > 0:
                print("  sample rows (may contain sensitive values):")
                for r in con.execute(f"SELECT * FROM {q(table)} LIMIT {int(a.sample)}").fetchall():
                    print("   ", r)
    elif a.action == "summary":
        if a.table not in tables:
            fail("unknown table; run inspect to list SQL table names: " + ", ".join(tables))
        res = con.execute(f"SUMMARIZE {q(a.table)}")
        show([d[0] for d in res.description], res.fetchall(), a.max_print_rows)
    else:
        text = check_sql(a.sql)
        try:
            res = con.execute(text)
            cols = [d[0] for d in res.description]
            rows = res.fetchall()
        except Exception as exc:  # report with available tables, no data values
            names = "; ".join(f"{t}({', '.join(c[0] for c in con.execute('DESCRIBE ' + q(t)).fetchall())})" for t in tables)
            fail(f"SQL error: {exc}\navailable tables: {names}")
        if a.expect_rows is not None and len(rows) != a.expect_rows:
            fail(f"row reconciliation failed: expected {a.expect_rows}, got {len(rows)}")
        if a.output_file:
            export(cols, rows, a.output_file, root, a.force)
        else:
            show(cols, rows, a.max_print_rows)
    con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
