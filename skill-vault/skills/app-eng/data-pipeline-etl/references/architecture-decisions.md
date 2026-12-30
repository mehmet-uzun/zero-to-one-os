# Architecture decisions

## Batch vs streaming

| Criterion | Batch | Streaming |
|---|---|---|
| Latency requirement | Hours to days | Seconds to minutes |
| Data volume | Large historical sets | Continuous event streams |
| Processing complexity | Complex transforms, model training | Simple aggregation, filtering, enrichment |
| Cost | Cheaper | Higher standing infrastructure cost |
| Error handling | Easy to reprocess | Needs replay, offsets and dedupe design |

```
Is real-time insight required?
+-- yes -> streaming
|     +-- exactly-once needed? yes -> transactional log + stream processor with checkpointed state
|                              no  -> log + consumer groups, at-least-once with idempotent sink
+-- no  -> batch
      +-- more than ~1 TB per day? yes -> distributed engine
                                   no  -> SQL transforms inside the warehouse
```

## Lambda vs Kappa

| Aspect | Lambda | Kappa |
|---|---|---|
| Codebases | Two (batch and speed layer) | One (stream) |
| Maintenance | Higher: logic must stay in sync | Lower |
| Reprocessing | Native batch layer | Replay the log from the source |
| Fits | Model training on history plus real-time serving | Event-sourced, everything expressible as stream operations |

Choose Lambda when batch-only transformations or existing batch infrastructure exist; Kappa when starting fresh and the log retains enough history to replay.

## ETL vs ELT
- ELT (load raw, transform in the store): default when the target has cheap elastic SQL compute; keeps raw data for reprocessing.
- ETL (transform before load): when data must be masked or reduced before it may enter the store, or the target cannot transform.

## Warehouse vs lakehouse

| Feature | Warehouse | Lakehouse (open table format on object storage) |
|---|---|---|
| Best for | BI and SQL analytics | ML, semi- and unstructured data |
| Storage cost | Higher (managed format) | Lower (open files) |
| Schema | On write | On read, or enforced by the table format |
| Performance | Excellent for SQL | Good, depends on file layout |

Layout rules for object storage: partition by date or entity, avoid over-partitioning (keep partitions above about 1 GB), Parquet files of 512 MB to 1 GB, compact small files, expire old snapshots, lifecycle tiering for cold data.

## Load strategy by data kind
| Data | Strategy |
|---|---|
| Slowly changing dimension | Upsert / merge (type 1) or versioned rows (type 2) |
| Immutable events | Append-only, partitioned by event date |
| Small reference table | Full refresh |
| Large mutable table | CDC or watermark + merge, periodic key diff for deletes |
