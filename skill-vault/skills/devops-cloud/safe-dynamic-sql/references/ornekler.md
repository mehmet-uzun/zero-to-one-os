# Implementation sketches

These are small and self-contained so you can adapt them to the project's driver. They are not a library.

## Python: provenance types, identifier quoting, LIKE escaping

```python
from typing import NewType

SafeSql = NewType("SafeSql", str)           # hardcoded or sanitized
UntrustedSql = NewType("UntrustedSql", str)  # anything an outsider can influence

def safe_literal_sql(text: str) -> SafeSql:
    """Wrap a hardcoded string. Call this only with constants in the source."""
    return SafeSql(text)

def untrusted(text: str) -> UntrustedSql:
    return UntrustedSql(text)

def quote_ident(name: str) -> SafeSql:
    if not name or len(name) > 63 or "\x00" in name:
        raise ValueError("invalid identifier")
    return SafeSql('"' + name.replace('"', '""') + '"')

SORT_COLUMNS = {"name": "name", "created": "created_at"}     # public name -> real column
SORT_DIRECTIONS = {"asc": SafeSql("ASC"), "desc": SafeSql("DESC")}

def order_by(field: str, direction: str) -> SafeSql:
    col = SORT_COLUMNS[field]                    # KeyError means reject the request
    return SafeSql(f"ORDER BY {quote_ident(col)} {SORT_DIRECTIONS[direction.lower()]}")

def escape_like(value: str, esc: str = "\\") -> str:
    return value.replace(esc, esc + esc).replace("%", esc + "%").replace("_", esc + "_")

def execute(conn, sql: SafeSql, params: tuple = ()):
    """The only function allowed to call the driver. Type checker rejects plain str and UntrustedSql."""
    return conn.execute(sql, params)

# usage: values are parameters, identifiers are quoted or allow-listed
q = safe_literal_sql("SELECT id, name FROM users WHERE name ILIKE %s ESCAPE '\\' ")
rows = execute(conn, SafeSql(q + order_by("name", "asc")), ("%" + escape_like(user_text) + "%",))
```

Note: the `NewType` is a static-only guarantee; run the project's type checker in CI and add a lint rule that forbids importing the driver outside the executor module (for example a `flake8` or `ruff` per-file import rule).

## TypeScript: branded fragments and a tagged template

```ts
declare const safe: unique symbol;
declare const untrustedBrand: unique symbol;
export type SafeSql = string & { readonly [safe]: true };
export type UntrustedSql = string & { readonly [untrustedBrand]: true };

export const untrusted = (s: string): UntrustedSql => s as UntrustedSql;

// Tagged template: only SafeSql interpolations compile.
export function safeSql(strings: TemplateStringsArray, ...parts: SafeSql[]): SafeSql {
  return strings.reduce((acc, s, i) => acc + s + (parts[i] ?? ''), '') as SafeSql;
}

export const ident = (name: string): SafeSql => {
  if (!name || name.length > 63 || name.includes('\0')) throw new Error('invalid identifier');
  return ('"' + name.replaceAll('"', '""') + '"') as SafeSql;
};
export const keyword = <K extends string>(v: string, allowed: Record<K, SafeSql>): SafeSql => {
  const hit = (allowed as Record<string, SafeSql>)[v.toLowerCase()];
  if (!hit) throw new Error('keyword not allowed');
  return hit;                                   // never returns the raw input
};

// The only execution boundary:
export async function executeSql(sql: SafeSql, params: unknown[] = []) { return pool.query(sql, params); }

// Promotion for arbitrary user-written SQL: call ONLY in an event handler or approval step.
export function acceptUntrusted(sql: UntrustedSql): SafeSql { return sql as unknown as SafeSql; }
```

Values still go through `params` (`$1`, `$2`), not through the template. The template is for structure (identifiers, keywords). Lint rule (ESLint `no-restricted-imports` or `no-restricted-syntax`): forbid importing the database driver or calling `pool.query`/`client.query` outside the file that exports `executeSql`; forbid the `as SafeSql` assertion outside the sanitizer module.

## Read-only text-to-SQL executor (PostgreSQL)

```python
import re
import psycopg  # or the project's driver

BLOCKED = re.compile(r";\s*\S")            # a second statement after a semicolon

def run_generated_query(dsn_readonly: str, sql: str, approved: bool, max_rows: int = 200):
    if not approved:
        raise PermissionError("show the SQL to the user and require explicit approval")
    if BLOCKED.search(sql.strip().rstrip(";")):
        raise ValueError("single statement only")
    head = sql.lstrip().lower()
    if not (head.startswith("select") or head.startswith("with")):
        raise ValueError("SELECT only")
    body = sql.strip().rstrip(";")
    wrapped = f"SELECT * FROM (\n{body}\n) AS q LIMIT {int(max_rows)}"   # newlines: a trailing -- comment cannot swallow the paren
    with psycopg.connect(dsn_readonly) as conn:          # a role with SELECT only
        with conn.transaction():
            conn.execute("SET TRANSACTION READ ONLY")
            conn.execute("SET LOCAL statement_timeout = '10s'")
            conn.execute("SET LOCAL idle_in_transaction_session_timeout = '30s'")
            return conn.execute(wrapped).fetchall()
```

These checks are defense in depth. The real boundary is the read-only role and the timeouts: a regex can be fooled, a role without `INSERT` or `DROP` cannot. For stronger guarantees parse the statement with a real SQL parser and allow-list node types.

Server-side defaults for such a role:

```sql
ALTER ROLE app_readonly SET statement_timeout = '10s';
ALTER ROLE app_readonly SET idle_in_transaction_session_timeout = '30s';
ALTER ROLE app_readonly CONNECTION LIMIT 5;
ALTER ROLE app_readonly SET default_transaction_read_only = on;
```

## Payload tests

```python
import pytest
PAYLOADS = ["' OR 1=1 --", "'; DROP TABLE users; --", 'x" OR "1"="1', "%", "_", "\\"]

@pytest.mark.parametrize("p", PAYLOADS)
def test_search_treats_input_as_data(conn, p):
    rows = search_users(conn, p)                 # the function under test
    assert isinstance(rows, list)                # no exception, no injected result shape
    assert table_exists(conn, "users")           # nothing was dropped
    assert len(rows) <= count_users(conn)        # the payload did not widen the result set

def test_sort_field_must_be_allowlisted():
    with pytest.raises(KeyError):
        order_by("name; DROP TABLE users", "asc")

def test_identifier_quote_doubles_quotes():
    assert quote_ident('we"ird') == '"we""ird"'
```
