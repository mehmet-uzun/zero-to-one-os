# Guide template

Fill the skeleton in order. Replace `X` with the system name and `Y` with the familiar system the agent will assume.

## Skeleton

```markdown
# Using X

Verified against X <version> on <date>. Instructions for building an application against a running instance.
This is not the contributor guide; nothing here needs the source tree.

Three values parameterise every example: <address>, <credential>, <partition id>.
The literals used below are local-development defaults. For a deployed instance get the real values from the operator; nothing in the API discovers them.

Every behaviour below was verified on a running server. Where X differs from Y the difference is called out.

## What X is, in one paragraph
<what it stores, what it speaks, "Y-shaped" baseline, and the two sections where the time goes>

## Connecting
<table: purpose | address | endpoints>  health vs readiness (port, status code, body)
<per access path: install line + minimal call>

## Verify the connection before building anything
<smoke test below>

## Identity and idempotency
## Response shape
## Errors
## The dialect: what is rejected
## Worked examples
## Bulk writes
## Read consistency and paging
## Limits that look like bugs
## Transactions
## Checklist before you ship
```

## Smoke test

Throwaway ids outside your real range; write, read, clean up. State the single expected response.

```bash
TOKEN=<local-development-token>      # placeholder; never a real secret
URL=http://127.0.0.1:<port>/<endpoint>
call() { curl -sS -X POST "$URL" -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' --data "$1"; }

call '<write one throwaway record>'
call '<read it back>'              # must return exactly: <expected row>
call '<delete it>'
call '<delete the other end>'      # deleting an absent id is a harmless no-op
```

Run it twice. The second run must give the same output and leave nothing behind.

## Difference entry

```markdown
### <What the agent will assume>
Baseline (Y): <behaviour>.
X: <actual behaviour>, with the verified request and response.
Why it bites: <the wrong result the agent will compute and not notice>.
Do instead: <safe form>.
```

## Silent-failure entry

```markdown
**<Name of the trap>.**
Symptom: <what looks fine but is wrong, with status code>.
Cause: <one sentence>.
Detect: <compare contents / reconcile a count / check the field spelling>.
Defence: <code or query to write>.
```

Classes to look for: existence check always passes; counts inflated or deflated; unknown request field ignored with success; paging parameter forgotten and silently defaulted; fetch consumes state so retry skips data; result cap or budget hit looks like missing data; null cell without a value key; a third response envelope; different type tags in different places; list parameters rejected where scalars work.

## Error table

| Status | code | Meaning | Match on |
|---|---|---|---|
| 400 | `invalid_request` | parse error, unsupported construct, missing parameter | message substring |
| 401 | `unauthenticated` | missing or wrong credential | status |
| 422 | none | body could not be deserialized; neither success nor error shape | message prefix |
| 4xx | `resource_exhausted` | admission limit exceeded; message names the limit | limit name |
| 500 | `internal` | server failure; also an unknown partition id | status, then check the id |

Guard to include in client examples:

```python
if "error" in payload: raise RuntimeError(payload["error"])
if "rows" not in payload: raise RuntimeError(payload)   # the third envelope
```

## Checklist phrasing

One imperative line per trap, checkable in the agent's own code:

- Read optional cells with `.get("value")`.
- Resend the page size and parameters on every page.
- A fetch that consumes state is not retried; restart the scan.
- Chunk batches to the stated cap minus a margin.
- Anchor existence checks on a label or equivalent.
- Treat an empty mutation result as success.

## Replay prompt

Give a fresh agent only the guide and an instance, plus: "Using only this guide, <small task: seed N records, run three queries, verify counts>. List every point where the guide was missing, ambiguous or wrong." Fix those sentences and replay until the list is empty.
