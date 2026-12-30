# Scheduled task pattern

Skeleton: `Schedule Trigger -> [Fetch] -> [Process] -> [Deliver] -> [Log or notify]`.

## Schedule modes

- Interval: every N minutes, hours, days.
- Days and hours: for example weekdays 09:00.
- Cron: `minute hour day-of-month month weekday`.

```
0 9 * * 1-5        weekdays 09:00
0 */6 * * *        every 6 hours
0 9,17 * * *       09:00 and 17:00
*/30 * * * *       every 30 minutes
0 0 1,15 * *       1st and 15th at midnight
*/15 9-17 * * 1-5  every 15 min in business hours on weekdays
```

**Set the workflow timezone explicitly** in workflow settings; a UTC schedule meant as "9 AM local" drifts by an hour across daylight-saving changes. Common identifiers: `Europe/London`, `Europe/Paris`, `America/New_York`, `Asia/Tokyo`, `UTC`.

## Typical flows

- Daily report: Schedule -> query yesterday (`WHERE date = CURRENT_DATE - INTERVAL '1 day'`) -> Code metrics (total, count, average, change vs previous day) -> format -> email or chat. Use dynamic dates, never hardcoded ones.
- Sync: read last sync marker -> fetch updated since -> IF any -> map -> write -> advance marker after success -> alert on error.
- Health check: HTTP with timeout and continue on fail -> IF down or slow -> check alert cooldown (store key with TTL) -> alert -> log the check.
- Cleanup: select old rows with LIMIT -> IF any -> archive to storage -> verify -> delete archived ids -> report counts. Deletion is irreversible: bound it and gate large ones.
- Enrichment: select incomplete rows (LIMIT 100) -> batches of 10 -> API call -> Wait between batches -> update -> summary.
- Backup: export -> compress -> upload -> prune old copies by retention -> verify upload before deleting any old copy -> alert on failure. Shell access from Code nodes is usually disabled: use a database or storage node, or run the dump outside n8n.
- Content publishing: read a queue (status pending and publish time due) -> post -> mark published -> notify. Publishing to public channels is Tier 2: draft and stage first (`staged-action-queue`).

## Error handling

1. Error Trigger workflow: extract workflow name, node, message; notify and log.
2. Retry with backoff: node retry on fail, or wait 5 min then 15 min, then alert.
3. Partial failure: process in batches with continue on fail, count successes and failures, report "95 of 100 done, 5 failed".

## Performance

- Batch large data (Split in Batches), parallel branches for independent work then Merge.
- **Prevent overlap**: when a run can outlast its interval, hold a lock (a row or static data with a timestamp and TTL); if locked, exit. Release the lock in success and error paths.
- Early exit when there is nothing to do.

## Monitoring

- Execution log table: workflow, started, finished, status, records processed, error text.
- Metrics (duration, records, success rate) sent to your monitoring system.
- A daily or weekly summary of runs; alert on consecutive failures.

## Testing

1. Build with a Manual Trigger, swap in the Schedule last.
2. Use a short interval for the first live tests, then the real one.
3. A dry-run flag (Set `dryRun: true`, IF) logs what would happen without acting.
4. Test timezone behavior and the overlap case.

## Advanced

- Dynamic scheduling: run hourly, Code decides if it is time (business hours, weekday).
- Chained workflows: A finishes, then triggers B through Execute Workflow.
- Feature-flag gating: fetch a flag, skip when off.

## Gotchas

- No timezone set; hardcoded dates; no error workflow; processing a million rows at once; overlapping executions; activation forgotten (a schedule only fires on an active workflow, and activation is the user's decision).

## Checklist

- [ ] Frequency and timezone set
- [ ] Early exit and batching
- [ ] Error workflow, retries, alerts
- [ ] Execution logging and summaries
- [ ] Overlap protection for long jobs
- [ ] Tested via manual trigger first
