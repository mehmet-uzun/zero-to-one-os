# Cost review of a running environment

Read-only review of technical waste in an existing account. Subscriptions, vendors and contracts belong to `spend-audit`; a new design's estimate to the main steps.

## Inputs
Three months of billing by service and by tag; resource inventory; utilisation (CPU, memory, connections, IOPS, storage growth) over at least two weeks including the peak; availability and recovery targets; planned growth. Without utilisation data, findings are questions, not savings.

## Order of search
| Look for | Evidence | Typical fix | Risk |
|---|---|---|---|
| Orphans: unattached disks, old snapshots, idle addresses and load balancers | no attachment or traffic for 30 days | snapshot if needed, then delete with approval | low |
| Non-production running at night and weekends | schedule against usage | stop schedule | low |
| Log and metric volume, retention | ingest per service | sampling, shorter hot retention | low to medium; check audit duties |
| Oversized compute and databases | peak, not average, with headroom | one size down, watch, repeat | medium |
| Storage class and lifecycle | access age | lifecycle rule; check retrieval cost | low to medium |
| Data transfer and NAT | traffic by path | private endpoints, same-zone paths, CDN | medium |
| Commitments | stable baseline over months | commit to the floor only, after right-sizing | locks in; hard to undo |
| Architecture | cost per request or customer | separate project | high |

## Findings
`finding | evidence and period | monthly saving as a range | effort | risk | rollback | owner`

Show the arithmetic from the bill, not list price. Do not add savings that overlap (right-sizing and a commitment on the same machine). Rank by saving against risk and effort; do low-risk items first and measure on the next bill.

## Do not cut
Write this list too: backups and restore tests, the second zone where the target needs it, security logs, headroom for the known peak, staging that prevents failed releases. For each, name the failure it protects from.

## Unit cost and limits
Report cost per customer, request or device next to the total; a growing bill with a falling unit cost is not waste. The review changes nothing: deletions, resizes and purchases go through the change process with explicit approval. Prices and discount terms are read from the provider's current page.
