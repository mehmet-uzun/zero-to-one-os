# Data contract and state files

A dashboard directory holds five files. `dashboard.json` is the single source of truth; `index.html` is always regenerated from it and never edited by hand.

| File | Written by | Purpose |
|---|---|---|
| `dashboard.json` | agent at setup, `dashboard.py tick` afterwards | Contract (purpose, KPIs, columns, entities, rules) and state (values, history, attention, recent changes) |
| `provenance.json` | agent at setup, `tick` updates read status | Sources: kind, non-secret locator, read-only access, verification time, last good and last failed read; transformation notes |
| `template.html` | copied at `init`, restyle freely | Presentation with placeholders `{{title}}`, `{{purpose}}`, `{{status_line}}`, `{{attention}}`, `{{kpis}}`, `{{table}}`, `{{changes}}`, `{{method}}` |
| `index.html` | `tick` and `render` only | Derived, self-contained page (no scripts, no external requests) |
| `changes.jsonl` | `tick` (append-only) | Full change history; replays the dashboard's past from the files alone |

A complete, valid example is `assets/example-dashboard.json` (it holds both `dashboard` and `provenance` objects).

## dashboard.json fields

| Field | Required | Meaning |
|---|---|---|
| `schema` | yes | `1` |
| `slug` | yes | `[a-z0-9][a-z0-9_-]*`, also the directory name |
| `title`, `purpose` | purpose yes | One-line purpose: the question the page answers |
| `audience`, `level` | level yes | `strategic`, `tactical` or `operational` (sets cadence expectations, see kpi-design.md) |
| `cadence` | yes | Cron expression or plain text, matching how often the sources change and their rate limits |
| `notify` | no | `material-change` (default: silent unless something material happened) or `digest` (always summarize) |
| `stale_after_failures` | no | Consecutive failed reads before a stale value becomes a needs-attention item (default 2) |
| `history_points` | no | Readings kept per KPI for sparklines and sigma rules (default 90, max 500) |
| `kpis[]` | at least one KPI or column | `id`, `label`, `unit`, `decimals`, `formula` (shown on the card), `source`, `direction` (`higher_is_better`, `lower_is_better`, `neutral`), `material_abs` and/or `material_pct`, optional `target` |
| `table.entity_label`, `table.columns[]` | | Columns of the tracked-items table: `id`, `label`, `source`, `decimals`, `unit`, `material` (false for values that change every tick, such as "days open") |
| `entities[]` | | Rows: `id`, `label`. The grain must match what the user means ("per application", not "per email thread") |
| `attention_rules[]` | | See below |
| `state` | managed | `tick`, `updated_at`, `values`, `history`, `needs_attention`, `recent_changes` (last 200) |

At most 7 headline KPIs; `validate` rejects more. Every KPI and column names a source that exists in `provenance.json`.

### Value keys

- KPI: `kpi:<kpi id>`
- Table cell: `cell:<entity id>:<column id>`

Each value record holds `value`, `source`, `retrieved_at`, `stale`, `stale_since`, `failures`, `error`. A failed read never overwrites `value`.

## provenance.json fields

```json
{"sources": [{"id": "orders-export", "kind": "file", "locator": "exports/orders-latest.csv",
              "access": "read-only", "verified_at": "2026-10-01T07:55:00Z", "notes": "one row per order"}],
 "transformations": ["Test orders (prefix T-) are excluded before counting."]}
```

`kind` is `file`, `web`, `connector`, `command` or `database`. `access` must be `read-only`: a refresh never writes to a source, and tools that create, update, send, post or delete are never refresh sources. `locator` names the path, public URL, connector tool or query name, never a credential. `verified_at` is set after the one live read at setup; `validate` warns while it is missing. `tick` maintains `last_ok_at`, `last_error_at`, `last_error`.

## Readings file (one per tick)

`python3 scripts/dashboard.py plan DIR` prints the keys to read, their sources and the expected shape. The agent reads each source with its own tools and writes:

```json
{"based_on_tick": 4,
 "read_at": "2026-10-05T08:00:03Z",
 "entities": [{"id": "A-1001", "label": "A-1001"}, {"id": "A-1003", "label": "A-1003"}],
 "values": {
   "kpi:open_orders": {"value": 126},
   "kpi:on_time_rate": {"error": "HTTP 503 from status page"},
   "cell:A-1001:status": {"value": "shipped"}}}
```

- `based_on_tick` must equal the state's current tick; otherwise `tick` exits 4 (a newer refresh already committed, so stale readings never overwrite newer data).
- `entities` is optional: include the full current list when a source enumerates the items; added and removed items are logged and count as material.
- Every expected key gets either `{"value": scalar}` or `{"error": "short reason"}`; a missing key counts as a failed read. Values are strings, numbers, booleans or null, already normalized (no raw responses, no HTML).
- Delete the readings file after the tick if it held anything sensitive; it is not part of the dashboard.

## What counts as material

| Change | Material when |
|---|---|
| KPI, numbers | `abs(new - old) >= material_abs`, or `>= material_pct` % of the old value; any change if neither is set |
| KPI, text | Any change |
| Table cell | Any change, unless the column has `"material": false` |
| Entity added or removed | Always |
| Needs-attention item | A new item (rule and key not present last tick) |
| First population (tick 0 to 1) | Never: the user is watching setup |

`tick` prints `[SILENT]` when nothing is material (and `notify` is `material-change`), otherwise `NOTIFY: <purpose> | changed: ... | needs attention: ...`.

## Attention rules

```json
{"id": "late", "label": "Open more than 14 days", "target": "column:days_open", "op": ">", "value": 14}
{"id": "open-high", "label": "Open orders above target", "target": "kpi:open_orders", "op": ">", "value": 120}
{"id": "open-unusual", "label": "Open orders unusual vs recent baseline", "target": "kpi:open_orders", "op": "sigma", "k": 2, "window": 30}
```

- Comparisons: `>`, `>=`, `<`, `<=` (numbers only), `==`, `!=` (any scalar).
- `sigma`: fires when the current reading differs from the mean of the previous `window` readings by more than `k` population standard deviations; needs at least 7 earlier readings and a non-zero spread. Prefer it to a static threshold for metrics with a stable baseline.
- Built-in `stale` items appear after `stale_after_failures` consecutive failed reads of a key.
- Items keep their original `since` time while they persist; resolved items are reported once in the tick summary.

## Commands

```bash
python3 scripts/dashboard.py init dashboards/acme-fulfilment --slug acme-fulfilment --purpose "Is order fulfilment on track this week?"
python3 scripts/dashboard.py validate dashboards/acme-fulfilment
python3 scripts/dashboard.py plan dashboards/acme-fulfilment > /tmp/plan.json
python3 scripts/dashboard.py tick dashboards/acme-fulfilment --readings /tmp/readings.json
python3 scripts/dashboard.py render dashboards/acme-fulfilment
python3 scripts/dashboard.py serve dashboards/acme-fulfilment        # optional local preview
python3 scripts/dashboard.py self-test
```

Exit codes: 0 ok, 2 invalid contract or readings, 3 another tick holds the lock (`.tick.lock`, taken over after one hour), 4 readings planned against an older tick.
