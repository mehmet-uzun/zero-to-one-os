# Incremental load, dead letters, schema evolution

## Incremental methods
| Source | Method | Notes |
|---|---|---|
| Database with a change log | CDC (log-based capture) | Captures updates and deletes; needs log retention longer than the worst outage |
| Table or API with reliable `updated_at` | Watermark polling | Store the last successful watermark per source; deletes invisible |
| File drop zone | List new files since last marker | Record processed file names and checksums |
| Anything else | Full extract | Only for small tables |

## Watermark pattern
```python
last = state.get("orders")                      # persisted only after a successful load
rows = source.query(
    "SELECT * FROM orders WHERE updated_at >= %s ORDER BY updated_at", last - OVERLAP)
good, bad = validate(rows, schema)              # required fields, dtypes
dead_letter.write(bad, reason_column=True)      # keep rejected rows with the reason
stage.write(good, partition="load_date")        # then merge on the natural key
state.set("orders", max(r.updated_at for r in good))   # advance last, after the merge commits
```
- Advance the watermark only after the target commit; a crash then re-reads, and the merge makes that harmless.
- `OVERLAP` (for example 1 to 3 hours) covers late-arriving rows; merge on the natural key removes the duplicates it reads.
- Add `_extracted_at` and `_source` to every row.
- Retry extraction with exponential backoff and a cap.

## Deletes
Choose one: source tombstone or soft-delete flag; CDC delete events; periodic key diff (select all keys from source, anti-join against target, mark missing as deleted).

## Schema change policy
| Change | Action |
|---|---|
| New nullable column | Add to staging and target automatically, log it |
| Widened type (int to bigint, varchar longer) | Apply automatically |
| New required column, dropped column, rename, narrowed or incompatible type | Halt the pipeline, alert, require a human decision |

Detect by comparing the source schema fingerprint with the last recorded one at extraction time.

## Dead-letter store
Write invalid records with the failed rule, source, batch id and timestamp. Alert when the rejected share exceeds a threshold (for example 1 percent) and assign an owner to the review.

## Streaming specifics
Manual offset commit after the sink write, windowing for time aggregates with an allowed-lateness policy, idempotent sink writes (key-based upsert), a replay path from retained log.
