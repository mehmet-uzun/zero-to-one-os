"""Read-only SQLite MCP server template (FastMCP 3.x).

Requirements: python3, `pip install fastmcp` (only needed to run the server;
the query helpers below use the standard library and can be tested without it).

Environment:
  SQLITE_PATH      path to the database file (default ./app.db)
  SQLITE_MAX_ROWS  hard cap on returned rows (default 200)

Run:    python readonly_sqlite_server.py            (stdio)
Check:  fastmcp inspect readonly_sqlite_server.py:mcp
        fastmcp call readonly_sqlite_server.py list_tables --json
"""
from __future__ import annotations

import os
import re
import sqlite3
from typing import Any

DATABASE_PATH = os.getenv("SQLITE_PATH", "./app.db")
MAX_ROWS = int(os.getenv("SQLITE_MAX_ROWS", "200"))
TABLE_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _connect() -> sqlite3.Connection:
    # mode=ro: the database refuses writes even if a statement slips through.
    return sqlite3.connect(f"file:{DATABASE_PATH}?mode=ro", uri=True)


def _reject_mutation(sql: str) -> str:
    cleaned = sql.strip().rstrip(";").strip()
    if not cleaned.lower().startswith("select"):
        raise ValueError("Only SELECT queries are allowed")
    if ";" in cleaned:
        raise ValueError("Only a single statement is allowed")
    return cleaned


def _validate_table_name(table_name: str) -> str:
    if not TABLE_NAME_RE.fullmatch(table_name):
        raise ValueError("Invalid table name")
    return table_name


def list_tables() -> list[str]:
    """List user-defined tables. Read-only."""
    with _connect() as conn:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
    return [row[0] for row in rows]


def describe_table(table_name: str) -> list[dict[str, Any]]:
    """Describe the columns of one table. Read-only. Use list_tables first for valid names."""
    safe = _validate_table_name(table_name)
    with _connect() as conn:
        rows = conn.execute(f"PRAGMA table_info({safe})").fetchall()
    return [
        {"cid": r[0], "name": r[1], "type": r[2], "notnull": bool(r[3]), "default": r[4], "pk": bool(r[5])}
        for r in rows
    ]


def query(sql: str, limit: int = 50) -> dict[str, Any]:
    """Run one read-only SELECT and return column names and rows (at most `limit`, hard cap SQLITE_MAX_ROWS)."""
    cleaned = _reject_mutation(sql)
    safe_limit = max(0, min(limit, MAX_ROWS))
    with _connect() as conn:
        cursor = conn.execute(f"SELECT * FROM ({cleaned}) LIMIT {safe_limit}")
        columns = [c[0] for c in cursor.description or []]
        rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
    return {"limit": safe_limit, "columns": columns, "rows": rows, "truncated": len(rows) == safe_limit}


def build_server(name: str = "__SERVER_NAME__"):
    from fastmcp import FastMCP

    server = FastMCP(name)
    ro = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
    server.tool(annotations={"title": "List tables", **ro})(list_tables)
    server.tool(annotations={"title": "Describe table", **ro})(describe_table)
    server.tool(annotations={"title": "Run SELECT query", **ro})(query)
    return server


if __name__ == "__main__":
    build_server().run()
else:
    try:
        mcp = build_server()  # lets `fastmcp inspect file.py:mcp` find the object
    except ImportError:
        mcp = None
