---
name: bulk-data-movement-tuning
description: "Existing ingestion, backfill job, export, ETL or table sync is too slow and must get faster with proof of correctness: bottleneck split, benchmark, batch size, row-count reconciliation. Yavaş toplu veri taşıma, hızlandırma, darboğaz, sayım mutabakatı."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Bulk data movement tuning

Make large data movement (ingestion, backfill, export, ETL, warehouse loading, manifest catch-up, table synchronization) faster without losing correctness. The goal is faster, correct data landing in the right place, with an accounting block as proof. Schema-change backfills inside a migration belong to the `safe-schema-migrations` recipe; this one targets existing jobs that are too slow.

## When to use
- A pipeline, backfill, export or table sync runs too long and must be sped up.
- A target table or manifest keeps lagging behind the source.
- You must choose between batch size, worker count, in-database SQL, file grouping or staging shape and want evidence, not guesses.

## When not to use
- Designing a new schema or a one-off migration (use `data-modeling` or `safe-schema-migrations`).
- Tuning a single slow query (use `sql-query-writing-tuning`).
- The job is already fast enough and only needs monitoring.

## Steps
1. **Split the bottleneck** before touching anything. Time each stage separately:
   - source extraction or read speed
   - network transfer
   - load or write speed on the target
   - transform speed
   - serving-table freshness
   - live tail growth: new data arriving while the job runs (a fast job can still look behind if input grows faster than the final catch-up window)
2. **Read the contracts**: source, target, manifest or checkpoint format, uniqueness keys, ordering guarantees.
3. **Measure the backlog**: external files or partitions, manifest rows, raw rows, derived rows, min/max timestamps, unprocessed count. Save these numbers; they are the "before".
4. **Benchmark on a safe sample or a bounded catch-up window**, never first on the full production target. Compare one variable at a time:
   - batch size and worker or connection count
   - database-side SQL versus application-side processing
   - file grouping (many small files into fewer larger ones)
   - staging format and manifest update method
5. **Apply the fast-path heuristics** that fit the measured bottleneck:
   - Move compute to where the data already is: prefer database or warehouse scans, joins and appends over pulling rows into the application. Use `INSERT ... SELECT` and `UPDATE ... FROM`; filter early in SQL, and fall back to batched application code only when SQL cannot express the transform.
   - Skip completed work with manifests or checkpoints (files, partitions, offsets).
   - Make writes idempotent: unique keys, `ON CONFLICT`, manifest rows or replaceable staging tables, so a retry never duplicates.
   - Batch small files, requests and writes; align partitioning and clustering with the read and append pattern.
   - Keep raw, derived and serving tables separately accountable.
6. **Promote only the fastest variant that keeps counts and timestamps coherent.** A faster run that fails reconciliation is rejected.
7. **Codify** the chosen path as a CLI, scheduled job, workflow or runbook (with the measured settings and the reason for each).
8. **Re-run the accounting after the codified path executes**, not after the experiment.

## Database-side fast path (PostgreSQL notes)
- Load with `COPY` or multi-row `INSERT` (about 1000 rows per statement), never single-row inserts in a loop.
- Use an `UNLOGGED` table for staging that can be rebuilt; it is faster but not crash-safe, so never for the only copy of data.
- For a large initial load, drop non-essential indexes, load, then recreate them; keep only indexes the queries really use, since every index slows inserts.
- Wrap each batch in a short transaction; do not hold locks across external calls.
- When copying between tables, compare source and target counts before swapping or cutting over, and stop on mismatch. Silent row loss during a copy is the worst failure mode.
- When insertion order is observable downstream (identity values, default sort), add an explicit `ORDER BY` to the source select.

## Verification
Finish with a hard accounting block that proves rows and timestamps cohere:

```text
Data throughput result:
- Source files discovered: <n>
- Files processed this run: <n>
- Raw rows added: <n>
- Derived rows added: <n>
- Remaining tail: <n> files at readback time
- Runtime: <before> -> <after>
- Correctness gate: manifest counts and table max timestamps match (yes/no)
```
The pipeline is complete only when target tables and manifest agree. If the gate says "no", report that instead of declaring success.

## Pitfalls
- Do not delete raw data to make a metric look better.
- Do not skip failed files silently; list them in the accounting block.
- Do not mix historical backfill status with live-tail freshness; report them separately.
- Do not benchmark on production first, and do not compare variants that changed more than one variable.
- For finance, healthcare or other regulated or customer-impacting data, preserve replay evidence and keep an approval gate before re-running a load.
- Tuning is complete only after the codified path has run once end to end.
