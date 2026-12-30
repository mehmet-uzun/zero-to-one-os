# Replenishment policy and method selection

Use after the safety stock stress test, when the question moves from "how much buffer" to "how and when to order". Thresholds are common defaults; state the ones you use.

## Inventory position and reorder logic

- Inventory position IP = on-hand + on-order - backorders - committed. Never reorder on on-hand alone: you will double-order while POs are in transit.
- **Min/max**: min = average demand during lead time + safety stock; max = min + EOQ. Order up to max when IP reaches min. Suits stable demand and stable lead times; does not adapt without manual review.
- **Reorder point and EOQ**: ROP = demand during lead time + safety stock. EOQ = sqrt(2DS/H) with D annual demand, S ordering cost, H holding cost per unit per year. Round to case pack, layer or pallet tier: a "perfect" 847 means nothing when the vendor ships in 24s.
- **Periodic review (R,S)**: review every R periods, order up to S = demand during (R + LT) + safety stock for that combined period. Fits fixed vendor delivery days. Safety stock then uses sqrt(LT + R), not sqrt(LT).
- **Review frequency by vendor spend**: top vendors weekly, middle tier every two weeks, tail monthly.

## Service level by segment

Moving from 95% to 99% nearly doubles safety stock: price the step before committing.

| Segment | Target | z | Reason |
|---|---|---|---|
| A-X | 97.5% | 1.96 | Value justifies the buffer, low variability keeps it moderate |
| A-Y | 95% | 1.65 | Variability makes higher targets prohibitively expensive |
| A-Z | 92 to 95% | 1.41 to 1.65 | Erratic demand; add expediting capability instead of more stock |
| B-X, B-Y | 95% | 1.65 | Standard |
| B-Z | 90% | 1.28 | Accept some stockout risk |
| C-X, C-Y | 90 to 92% | 1.28 to 1.41 | Low value |
| C-Z | 85% | 1.04 | Rationalization candidate |

## Forecast method by demand pattern

| Pattern | Primary | Fallback | Review trigger |
|---|---|---|---|
| Stable, no seasonality | Weighted moving average (4 to 8 periods) | Single exponential smoothing | WMAPE above 25% for 4 consecutive periods |
| Trending | Holt double exponential smoothing | Linear regression on recent 26 periods | Tracking signal beyond +-4 |
| Seasonal | Holt-Winters (multiplicative if the seasonal swing grows) | STL decomposition plus SES on the residual | Season-over-season correlation below 0.7 |
| Intermittent (over 25 to 30% zero periods) | Croston or Syntetos-Boylan approximation | Bootstrap on demand intervals | Mean inter-demand interval shifts by over 30% |
| Promotion-driven | Baseline plus promotion lift layer | Analogous-item lift | Post-promo actuals deviate over 40% |
| New item (0 to 12 periods) | Analogous-item profile with lifecycle curve | Category average decaying toward actuals | Own-data WMAPE below the analog WMAPE |

Tracking signal = cumulative error / MAD. Bias within +-5% is healthy; beyond 10% is structural. Forecast accuracy, WMAPE and forecast value added are scored in the `ml-model-evaluation` skill; this skill only consumes the demand class (smooth, erratic, intermittent, lumpy) it produces. A lumpy segment with WMAPE above about 100% needs a policy answer (buffers, make-to-order, lead-time cut), not a better model.

## Promotion and season rules of thumb

- Strip promotional volume from history before fitting a baseline; apply lift as a separate multiplicative layer.
- Typical lift: 15 to 40% for price cut only, 80 to 200% with display and feature, far higher for loss-leader events. Estimate from own history first, then analogs.
- Post-promo dip: default 40% of the incremental lift, spread 60/30/10 over three periods; longer for deep discounts on long-shelf-life goods, near zero for perishables.
- Cannibalization: 10 to 30% of lifted volume for close substitutes.
- Seasonal buys: commit 60 to 70% up front and keep 30 to 40% open for reorder against early sell-through.
- Markdown by sell-through at season midpoint: 80%+ of plan hold price; 60 to 79% take 20 to 25% off, no reorder; 40 to 59% take 30 to 40% off and cancel open POs; below 40% take 50%+ and flag the buying error.
- Slow-mover exit: flag when weeks of supply exceed 26, last-13-week velocity is under half the first 13 weeks, no promotion is planned, no contractual obligation exists and a substitute exists. Mark down, then set a hard exit date.

## Edge cases

- New item with no history: analog profile, conservative first buy (about 60% of the analog forecast), weekly auto-replenishment triggers, a 20 to 30% buffer for the first 8 weeks.
- Viral spike: do not chase it with 4 to 8 week lead times; allocate existing stock, revise the baseline only if demand holds 4+ weeks.
- Lead time doubles: recompute safety stock at once; if it doubles you cannot fill the gap from stock, so order the delta, split shipments, find a second source.
- Phantom inventory: suspect it when service drops despite "adequate" on-hand; cycle-count items with unexplained stockouts.
- Vendor MOQ above EOQ: consolidate across items to hit a value minimum, negotiate, or accept the overage if holding cost is lower than the alternative.
- Moving holidays: align to "periods relative to the holiday", not calendar weeks.

## Escalation triggers worth automating

Projected A-item stockout within 7 days; vendor lead time up more than 25%; promotion forecast miss over 40%; more than 26 weeks of supply on an A or B item; bias beyond +-10% for 4 periods; service level under 90% for a category.
