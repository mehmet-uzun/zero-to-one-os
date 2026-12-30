---
name: data-wrangling
description: "Use to query, join, reshape or convert CSV, XLSX and tabular files with the right engine: SQL over multi-sheet files, pivots, window functions, out-of-core large files, spatial and graph data. CSV sorgula, dosya birleştir, pivot, büyük dosya, mekânsal veri."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Data wrangling

Query, join, reshape and convert tables, multi-sheet workbooks, out-of-core files, spatial and graph data with the engine that fits the data's shape and size, without touching the raw files and with every join and export reconciled by row count.

Paths below (`references/...`, `scripts/...`, `assets/...`, `templates/...`) are relative to the directory that contains this SKILL.md, not to the project being worked on; run bundled scripts with that directory as prefix, for example `python3 <this directory>/scripts/<script>.py --help`.

## When to use
- "Query this CSV/XLSX", cross-file joins, pivots, window functions, top-N, monthly rollups.
- A file is too big for pandas (needs lazy or out-of-core processing).
- Vector geodata (points, polygons, spatial joins) or graph/network data.
- Converting between CSV, XLSX, JSON, Parquet.

## When not to use
- Judging whether data is fit for analysis (data-profiling-quality) or choosing a statistical test (statistical-analysis).
- Heavy production ETL orchestration (data-engineering method).

## Requirements
- Python 3.10+. SQL path: `duckdb` and `openpyxl` (install them in your own environment, for example `python3 -m pip install duckdb openpyxl`; the script never installs packages and exits with a clear error if one is missing). Optional engines: `polars`, `pandas`, `dask`, `vaex`, `geopandas` (with `shapely`, `pyproj`, `pyogrio`), `networkx`. No paid service. Exact API details: query current library docs (context7 or the library's own docs) instead of guessing.

## Engine choice
| Data | Engine |
|---|---|
| CSV/XLSX, multi-sheet, cross-file joins, ad hoc questions | DuckDB SQL via `scripts/sql_files.py` |
| Fits in RAM, pipeline code, speed matters | Polars (lazy) |
| Existing pandas code, small data, ecosystem glue | pandas |
| Bigger than RAM, keep pandas-style API | Polars streaming first; Dask if it must be parallel across files or machines |
| Single machine, billions of rows, memory-mapped HDF5/Arrow | Vaex |
| Points, polygons, spatial joins | GeoPandas, see [references/spatial.md](references/spatial.md) |
| Nodes and edges | NetworkX, see [references/graph.md](references/graph.md) |

Details, migration table and performance rules: [references/engines.md](references/engines.md).

## Steps
1. Identify inputs, shape and size (rows, sheets, bytes) and the question. Keep raw files read-only; write results to a new path under a working directory.
2. Inspect first: `python3 scripts/sql_files.py --root <dir> --files a.csv b.xlsx --action inspect`. It lists SQL table names (sheet and file names are sanitized: spaces become underscores, a leading digit gets `t_`), types, row counts and non-null counts. Sample rows are off unless `--sample N` (rows may be sensitive).
3. Query: `--action query --sql "SELECT ..."`; double-quote odd names (`"Column Name"`). Summaries: `--action summary --table orders` (DuckDB SUMMARIZE).
4. Before any join, state the expected cardinality (one-to-one, one-to-many, many-to-many) and check key uniqueness and null keys on each side; after the join compare row counts and unmatched or multiplied rows. Use `--expect-rows N` to fail on a mismatch.
5. Time series from different calendars or indexes: never pair them by position; reindex or inner-join on the timestamp first, and report how many points were dropped. Streams from different clocks (video frames, sensor logs, telemetry) first need a documented clock mapping: [references/clock-alignment.md](references/clock-alignment.md).
6. Export with `--output-file result.csv|json|md` (new path; `--force` to replace). The script reopens a CSV export and checks the row count. For other formats reopen and compare counts and dtypes yourself.
7. Larger-than-RAM or code-based work: choose from the engine table, read only the needed columns early, use lazy plans, and test on a head sample before the full run.
8. Report: question, tables used, join keys and cardinality, row counts at each stage, output path.

## SQL safety (scripts/sql_files.py)
- Inputs must be regular files inside `--root`; URLs, `~`, `..`, symlinks are rejected.
- Only one read-only statement (SELECT, WITH, FROM, DESCRIBE, SHOW, SUMMARIZE, PIVOT, VALUES, EXPLAIN). After loading, the connection disables external access and locks configuration, so SQL cannot read other files, attach databases, install extensions or write. (Behavior of the lock is documented DuckDB behavior; verify with your installed version.)
- Cache: a content-hashed database under `<root>/.cache/data-wrangling/` speeds repeat queries and holds a copy of the data; use `--no-cache` for sensitive files and delete the cache when done.

## Verification
- Row counts per source table, after each join, and in the export agree with the stated cardinality.
- Spot-check three aggregates against an independent computation (a second engine or a manual filter).
- Raw files unchanged (size and modified time).
- For spatial output: reopened file has the expected CRS, count and geometry types.

## Pitfalls
- Left join silently multiplying rows when the right key is not unique.
- Joining on keys with different types, case or whitespace; null keys never match.
- Excel dates stored as text, or the first row not being the header.
- `INSERT`/`CREATE`/`COPY` in SQL are rejected by design; write results through `--output-file`.
- Millions of tiny Dask tasks (about 1 ms overhead each) are slower than one Polars query.
- Mixing calendars, geographic degrees for distances, or unmatched CRS.
- Guessing a clock offset from similar-looking signals, or extrapolating a sync fit beyond the matched events.

## References
- [references/engines.md](references/engines.md): engine table, Polars and pandas mapping, Dask and Vaex notes, performance rules, tested versions.
- [references/spatial.md](references/spatial.md): eight correctness gates, CRS rules, join audit, local audit CLIs (`scripts/spatial/`).
- [references/graph.md](references/graph.md): NetworkX 3.x API changes, weight semantics and backends.
- [references/clock-alignment.md](references/clock-alignment.md): aligning two recording clocks with matched sync events.
