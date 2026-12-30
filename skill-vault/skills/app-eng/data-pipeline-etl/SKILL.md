---
name: data-pipeline-etl
description: "Design and build a new ETL/ELT pipeline into an analytics store: incremental load, CDC, watermark, schema evolution, idempotent tasks, quality gates, orchestration, batch vs streaming. Veri hattı tasarımı, artımlı yükleme, şema evrimi, kalite kapısı."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Data pipeline (ETL/ELT) design and build

Design and write pipelines that extract from heterogeneous sources into an analytical store with idempotent tasks, schema-evolution handling, quality gates before load and observable runs, and prove correctness with reconciliation and rerun tests.

## When to use
- A new pipeline from one or more sources (database, API, file drop, event stream) into a warehouse, lakehouse or analytics database.
- Choosing incremental strategy (watermark, CDC, full refresh), batch vs streaming, or ETL vs ELT.
- Adding quality gates, schema-change handling, backfill support or orchestration to a pipeline.

## When not to use
- An existing job is slow: use `bulk-data-movement-tuning`.
- Profiling or cleaning a dataset at hand: use `data-profiling-quality` or `data-wrangling`.
- Designing the source or application schema: use `data-modeling`; migrating an OLTP schema: `safe-schema-migrations`.

## Steps
1. **Catalog sources.** For each entity record schema, types, update frequency, access path (API, replication, file drop), SLA and the authoritative source. Write it down before coding.
2. **Pick the shape** with [references/architecture-decisions.md](references/architecture-decisions.md): ETL or ELT, batch or streaming, Lambda or Kappa, warehouse or lakehouse. State the choice and the deciding criterion.
3. **Choose the incremental method per source** (see [references/incremental-and-schema-evolution.md](references/incremental-and-schema-evolution.md)): CDC for databases that expose a change log, watermark column for APIs and tables with a reliable `updated_at`, file-arrival listing for drop zones. Full extract only when the source cannot do incremental reads or the table is small reference data. Plan deletes explicitly (tombstones, soft-delete flag or periodic key diff); a watermark alone never sees them.
4. **Layer the transforms:** staging (source-conformed, typed, deduplicated), intermediate (business logic), marts (consumption-ready). Keep lineage from each output column to its source columns.
5. **Make every task idempotent:** deterministic partition keys, dedupe on natural keys, load with `MERGE`/upsert or partition overwrite, never blind append for re-runnable tasks. Append-only is right for immutable event streams; full refresh for small reference tables.
6. **Handle schema evolution at extraction:** additive changes (new nullable column, widened type) pass automatically; breaking changes (drop, rename, type narrowing) halt the pipeline and alert. Record the schema version with each batch.
7. **Put quality gates before the load.** Run null-rate, uniqueness, referential, range and row-count anomaly checks on the staged batch; a failed gate blocks downstream consumption. Route invalid records to a dead-letter store with the reason instead of dropping them. Stdlib validator: `scripts/data_quality_validator.py` (see References).
8. **Orchestrate:** explicit task dependencies, retries with exponential backoff, run-level parameters (date range, partition scope) so a backfill is a parameter change, SLA alerts that carry enough context to diagnose.
9. **Standards that apply everywhere:** timestamps in UTC with the source timezone preserved; PII masked or encrypted during transformation per the classification policy; connection strings, schedules and thresholds externalized (environment variables or secret store, never in code); metadata columns (`_extracted_at`, `_source`, `_batch_id`).
10. **Observe:** per stage record count, rejected count, duration, data freshness (time since last successful load) and quality pass rate; alert on deviation from the historical baseline.
11. **Optional in-pipeline model inference:** see [references/batch-model-inference.md](references/batch-model-inference.md).

## Verification
Pipeline is done only when each of these has been run and its output seen:
1. **Reconciliation:** source vs target counts and key sets, accounting for expected filter and dedupe drops: `python3 scripts/pipeline_checks.py reconcile source.csv target.csv --key id --expected-drop N`.
2. **Idempotency:** run the same input twice; the outputs must match with no duplicate keys: `python3 scripts/pipeline_checks.py rerun-diff run1.jsonl run2.jsonl --key id`.
3. **Schema evolution:** add a nullable column in a test source and confirm the pipeline adapts; make a breaking change and confirm it halts with an alert.
4. **Incremental capture:** change and delete rows in a test source and confirm the next incremental run reflects both.
5. **Gate effect:** feed a bad batch and confirm it never reaches the consumption layer and the alert names the failed check.
6. **Freshness alert:** `python3 scripts/pipeline_checks.py freshness out.csv --column updated_at --max-age-hours H` and confirm the SLA alert fires when the limit is exceeded.

## Pitfalls
- Watermark on a column that is not monotonic or is backfilled (late-arriving rows): use an overlap window (re-read the last N hours) with merge semantics.
- Using processing time as event time; late data lands in the wrong partition.
- Append on retry: a rerun after partial failure duplicates rows.
- Schema inferred from the first file; a later file with a new type silently coerces.
- Dead-letter store with no alert or no owner: invalid records pile up unseen.
- Backfill that reuses production orchestration limits and starves the daily run: parameterize and throttle.
- Secrets in DAG files or config committed to the repository.

## Requirements
No paid service is needed. Orchestrator (Airflow, Dagster, Prefect, cron), transform framework (dbt, Spark, plain SQL), quality framework (Great Expectations, dbt tests) and target store are interchangeable and optional; the guidance is tool-agnostic. The bundled scripts need only `python3` (standard library).

## References
- [references/architecture-decisions.md](references/architecture-decisions.md): decision tables and trees.
- [references/incremental-and-schema-evolution.md](references/incremental-and-schema-evolution.md): watermark and dead-letter pattern, CDC, schema change policy, storage layout.
- [references/batch-model-inference.md](references/batch-model-inference.md): optional batch inference inside a pipeline.
- `scripts/data_quality_validator.py`: schema, null, uniqueness, range, pattern and anomaly checks, profiling, data contracts. `python3 scripts/data_quality_validator.py validate data.csv --schema schema.json` (CSV, JSON, JSONL; exits 1 on failed error-level checks); `profile`, `schema` (infer a schema from data), `contract` and `generate-suite` subcommands exist.
- `scripts/pipeline_checks.py`: `reconcile`, `rerun-diff`, `freshness`; `--self-test`.
