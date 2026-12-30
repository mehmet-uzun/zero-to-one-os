# Database operations pattern

Skeleton: `Trigger -> [Query] -> [Transform] -> [Write] -> [Verify or log]`.

## Rules first

1. **Parameterized queries only.** Pass values as query parameters (`$1`, `?`), never by interpolating expressions into the SQL text.
   ```
   query:  SELECT id, name, email FROM users WHERE updated_at > $1 ORDER BY updated_at LIMIT $2
   params: {{$json.since}}, 1000
   ```
2. **Always bound the result**: LIMIT plus a stable ORDER BY, batch the rest.
3. **Least privilege**: a dedicated database user per workflow with only the grants needed; read-only for anything an AI agent can reach.
4. **Idempotent writes**: upsert (`INSERT ... ON CONFLICT (id) DO UPDATE ...`) so reruns do no harm.
5. **Verify**: check rows affected, or re-query the destination, and log counts.

## Node operations

- Postgres or MySQL: `executeQuery` for custom SQL; insert, update (with an update key), upsert operations for table work. Map columns explicitly.
- MongoDB: find with a query document, insert, update with `$set`.
- Bulk insert: pass many items to one insert node rather than a loop of single inserts.

## Typical flows

- Incremental sync: Schedule -> read `last_sync` -> `SELECT ... WHERE updated_at > $1 ORDER BY updated_at LIMIT 1000` -> IF any -> Set (map schema) -> upsert into target -> update `last_sync` only after the write succeeded -> notify counts.
- ETL: parallel reads (orders, customers, products) -> Merge -> Code (to warehouse schema) -> insert -> summary.
- Validation and cleanup: find invalid rows -> mark or archive -> delete only the archived ids, in a bounded batch. Deletes are irreversible: show counts first and get approval for large ones (`staged-action-queue`).
- Archive: select old rows -> write file -> upload -> verify upload -> then delete.
- Real-time update: Webhook -> UPDATE ... WHERE id = $1 -> IF rows affected is 0 -> alert -> Respond.

## Batching and pagination

- Split in Batches (for example 100) -> transform -> write -> loop.
- Keyset pagination beats OFFSET on large tables: `WHERE id > $last_id ORDER BY id LIMIT 1000`, carry `last_id` to the next round.

## Transactions

Separate BEGIN, INSERT and COMMIT nodes are unreliable: each node may use a different pooled connection. Keep multi-step atomic work in one statement (a CTE, a stored procedure, or a single multi-row insert), or use compensating actions in an Error Trigger workflow (delete what the failed run inserted, keyed by a run id). Atomic counters: `INSERT ... ON CONFLICT DO UPDATE SET quantity = inventory.quantity + $2`.

## Transformation snippets (Code node, JavaScript)

```javascript
return $input.all().map(i => ({ json: {
  user_id: Number(i.json.id),
  full_name: `${i.json.first_name} ${i.json.last_name}`,
  registered_at: new Date(i.json.created_at).toISOString(),
  is_premium: i.json.plan_type === 'pro',
  status: i.json.status ?? 'active',
}}));
```

Aggregation by day: reduce into a map keyed by date and return one item per key. Validate input (email shape, name length) and throw or route to a reject branch before writing.

## Errors

- Rows affected is 0: alert "record not found".
- Constraint violation (duplicate key): continue on fail, then branch: skip silently if expected, alert otherwise.
- Failure after a partial write: Error Trigger workflow performs the compensating action.

## Security

- Parameterized queries; validated input; encryption of sensitive fields done with a vetted method and a key from credentials (never invented in the Code node).
- No raw personal data in logs; mask in notifications.

## Performance

- Indexes on sync and lookup columns (`updated_at`, foreign keys).
- Batch writes; avoid per-row round trips; sensible pool size in the credential.

## Checklist

- [ ] Query bounded and parameterized
- [ ] Idempotent write path; sync marker advanced only after success
- [ ] Batching for large sets
- [ ] Least-privilege database user
- [ ] Verification step and execution logging
