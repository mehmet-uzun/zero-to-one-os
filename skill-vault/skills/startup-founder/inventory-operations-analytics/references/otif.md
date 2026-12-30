# OTIF delivery audit

Most delivery problems are measurement problems first. Establish the honest number and the definition choices that inflate the reported one before recommending any operational fix.

## Required data

Order-level rows: `order_id`, `requested_delivery_date` (what the customer asked for), `promised_delivery_date` (what was confirmed), `actual_delivery_date`, completeness (lines or quantity ordered vs delivered), and a status or cancelled flag. Useful cuts: carrier, region, customer, product family.

If the requested date is missing, say so: only the promised-date rungs are computable and the analysis cannot see sales padding. Recommend capturing it from now on.

## Steps

1. **Validate before computing.** Count duplicated order rows, flag impossible dates (actual before order date), count cancelled orders and state how they are treated. Report these counts. An audit that silently cleans data is not an audit.
2. **Compute the metric ladder** on the same population, strictest last:

| Rung | Definition | Typical drop cause |
|---|---|---|
| L1 | On time vs promised date, with the tolerance window in use (ask; if unknown show +3 days and label it) | baseline |
| L2 | On time vs promised date, zero tolerance | tolerance window |
| L3 | On time vs requested date, zero tolerance | sales padding |
| L4 | OTIF: on time vs requested AND order complete (all lines, full quantity) | partial deliveries |
| L5 | OTIF with cancelled orders kept in the denominator | cancellations |

   In-full is judged at order level: a 9-of-10-lines delivery is one incomplete order, not 90% on time. Present the ladder with the delta and cause of each drop.
3. **Decompose the gap.** For the dimension with the largest spread (carrier, region, month, customer, product family) show OTIF per segment. Name the concentrated driver, not only the average.
4. **Analyze the tail, not the mean.** Report the share of orders 4+ days late and the worst decile: those are the orders customers remember.
5. **Measure padding.** Average (promised - requested) days. If above 0.5, quantify its effect on the KPI.
6. **Reconcile.** Recompute the headline OTIF once more directly from raw rows in a single pass with no intermediate tables. If it does not match, stop and find out why.

## Pitfalls

- Anchor choice: promised-date metrics hide sales padding.
- Tolerance windows are policy, not truth. Show the tolerance-sensitivity curve if the tolerance is contested.
- Cancelled orders quietly leaving the denominator flatter the metric.
- Line-level averaging overstates performance compared with order-level in-full.

## Output

1. The ladder table (definition, result %, delta, cause).
2. Three finding sentences, each stating what moved, where it concentrates, and what decision it needs.
3. A definitions footnote: anchor date, tolerance, in-full rule, cancellation treatment, so the number cannot be misread.
