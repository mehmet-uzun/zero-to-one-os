# Slice: budget and finance (cross-platform)

Domain `budget`. Categories: `sufficiency`, `pacing`, `bidding`, `economics`, `allocation`.
Do not turn a benchmark, vendor recommendation or fixed budget ratio into an account rule. Thresholds below come from the operator's targets, margin and measured volume.

| ID | Category | Sev | Check | Pass when | Evidence |
|---|---|---|---|---|---|
| BUD-01 | economics | critical | Targets derive from economics | target CPA or ROAS is set from margin or payback, not copied from a benchmark | operator economics, targets |
| BUD-02 | economics | high | Efficiency is judged on margin-adjusted return | break-even ROAS or CPA computed; performance compared to it, with window and attribution stated | calculator output |
| BUD-03 | sufficiency | high | Budget gives each learning unit enough events to optimize | event volume per unit supports the chosen bid strategy (per registry claim `bidding-minimum-volume`); no fragmentation across many tiny units | unit-level volume |
| BUD-04 | pacing | medium | Spend tracks the declared period budget | pacing within the operator's tolerance; underspend and overspend explained | pacing table |
| BUD-05 | bidding | high | Bid strategy matches the objective and volume | automated bidding only with sufficient clean conversions; manual or capped bids where volume is thin | strategy list, conversion counts |
| BUD-06 | allocation | high | Allocation follows marginal return | last-increment return compared across campaigns; no budget capped on an efficient unit while an inefficient one is uncapped | marginal data or stated absence |
| BUD-07 | allocation | medium | No single unit carries a fragile share | one delivery unit carrying most of a campaign is flagged as fragility, not praised as concentration | share table |
| BUD-08 | economics | medium | Blended view exists | blended CAC or MER reported next to platform CPA; LTV:CAC flagged modeled vs observed; payback preferred | finance extract |
| BUD-09 | sufficiency | medium | Experiments carry a defined budget and a stop rule | experiments separate from baseline, with hypothesis, window, stop condition | plan |
| BUD-10 | economics | high | Scale gate respected | no scale recommendation while TRK-01, TRK-04 or TRK-07 fails | tracking slice result or stated unknown |

Pulse metrics for the report: monthly waste (spend with no qualified outcome after tracking is verified), share of demand captured where impression share is available, CPA, each with a named contributor.
