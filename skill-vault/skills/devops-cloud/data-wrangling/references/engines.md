# Engine reference

## Choosing
1. Question over files and no pipeline code needed: DuckDB SQL (`scripts/sql_files.py`). Window functions, CTEs, pivots, cross-file joins all work.
2. Data fits in RAM and you write code: Polars (expressions, lazy plans, parallel by default).
3. Existing pandas code that works: keep pandas; migrate hot paths only.
4. Larger than RAM:
   - first try Polars `scan_*` + `collect(engine="streaming")` or DuckDB (columnar, spills to disk);
   - Dask when you must keep pandas/NumPy code and scale across files or a cluster (about 100 MB per chunk or partition);
   - Vaex when one machine holds memory-mapped HDF5 or Arrow files with billions of rows.
5. Convert large CSV once to Parquet (or HDF5 for Vaex); read the columnar copy afterwards.

## Polars rules
- Stay in the expression API; avoid `map_elements` and Python lambdas in hot paths.
- Use `scan_csv` / `scan_parquet` (lazy) and select columns and filters early so predicate and projection pushdown apply.
- Strict typing: cast explicitly; integers with nulls stay integers (no silent float promotion as in pandas).
- No index: use `group_by`, `over()` windows and joins instead of `set_index`.
- `with_columns(a=..., b=...)` computes expressions in parallel; they do not see each other's results (unlike sequential `assign` with lambdas). Chain a second `with_columns` for dependent columns.
- Use Categorical for low-cardinality strings, smaller integer widths, Date types for time.
- Streaming: `collect(engine="streaming")` still returns a DataFrame that must fit in RAM; for direct file output use `lf.sink_parquet("out.parquet")`. Some operations still need substantial memory.
- Pushdown can change results: a filter moved across an aggregation or outer join changes the answer; read `lf.explain()` and keep the filter's dependencies.
- `scan_*` schema inference can read the source; use `lf.collect_schema()` knowingly and pass `schema_overrides` for IDs (keep leading zeros as strings), units and time zones.
- Null is not NaN: `fill_null` does not repair NaN; count missing and non-finite values before excluding or imputing. `pl.len()` counts rows, `count()` skips nulls, `n_unique()` counts null. Declare `std(ddof=1)` and quantile interpolation.
- Check join cardinality with `join(..., validate="1:1")` or `"m:1"`; null keys never match.
- Compare eager and streaming results on a bounded fixture with `polars.testing.assert_frame_equal`, sorted by a stable ID.

### pandas to Polars
| Task | pandas | Polars |
|---|---|---|
| filter | `df[df.a > 1]`, `df.query()` | `df.filter(pl.col("a") > 1)` |
| add column | `df.assign(x=...)` | `df.with_columns(x=...)` |
| conditional | `np.where(c, a, b)` | `pl.when(c).then(a).otherwise(b)` |
| group | `df.groupby("k").agg(...)` | `df.group_by("k").agg(...)` |
| group size | `.size()` | `.agg(pl.len())` |
| window transform | `groupby().transform("mean")` | `pl.col("v").mean().over("k")` |
| merge | `df1.merge(df2, on="id", how="left")` | `df1.join(df2, on="id", how="left")` |
| concat rows / cols | `pd.concat(axis=0/1)` | `pl.concat(how="vertical"/"horizontal"/"diagonal")` |
| sort | `sort_values("a", ascending=False)` | `sort("a", descending=True)` |
| pivot / melt | `pivot(index, columns, values)` / `melt` | `pivot(on, index, values)` / `unpivot` |
| nulls | `isna()`, `fillna` | `is_null()`, `fill_null` |
| strings | `.str.upper()` | `pl.col("c").str.to_uppercase()` |
| IO | `read_csv`, `to_parquet` | `read_csv` / `scan_csv`, `write_parquet` |

## Dask
- Scheduler: threads for numeric work (lowest overhead), processes for pure-Python work (GIL), synchronous for debugging, distributed for dashboard or clusters (about 1 ms per task).
- Do not create millions of tiny tasks; size partitions around 100 MB; call `compute()` once on a combined graph, not repeatedly.
- Debug on `ddf.head(1000)` with the synchronous scheduler before scaling (`head` reads the first partition only and may return fewer rows).
- `compute()` and `client.gather()` materialize in client memory: reduce first or write partitioned output. `persist()` keeps partitions on workers and does not make an oversized gather safe; release persisted collections when done.

## Vaex
- Virtual columns cost no memory; materialize only when needed.
- Pass `delay=True` to batch several aggregations into one pass over the file, then `vaex.execute`.
- Prefer HDF5 or Arrow files (memory-mapped); convert CSV once.
- Out-of-core storage does not make every operation memory bounded: sort, join, large group-by dictionaries and `materialize()` need substantial RAM.
- Version fence: vaex-core 4.19 declares Python 3.9 to 3.12 and pandas below 3. Use a separate virtual environment pinned to Python 3.12 instead of the project default; do not raise its pins independently.
- Choose Polars instead when the data fits in RAM and in-memory speed is the goal.

## Tested versions (reviewed 2026-10)
polars 1.44, dask 2026.8 (pandas 2+, PyArrow 16+), vaex-core 4.19 (Python 3.9-3.12, separate venv), networkx 3.7, geopandas 1.2 (Python 3.11+, NumPy 2, Shapely 2.1+, pyproj 3.7+), numpy 2.5, pandas 3.0. Pin exact versions in your own environment and re-check against current docs before relying on a detail.

## Output hygiene
Write results to a new path; reopen and compare row count and dtypes; keep a one-line log of source, operation and counts. Do not commit large intermediates.
