# Forecasting and retrospective notes

## Monte Carlo in one paragraph
Each simulated run samples past per-period results with replacement until the remaining work is done and records the number of periods. The percentiles of those counts are the forecast. p50 is the coin flip, p70 the commitment ceiling, p85 and p95 the cautious ranges. Zero-result periods must stay in the sample or the forecast is optimistic.

## Reading the numbers
- CV below 15% is low volatility; 15-25% moderate; above 25% high (give wide ranges).
- Trend over recent sprints: improving, stable, declining. A declining trend means plan to the lower recent values, not the long mean.
- Outliers beyond 2 standard deviations: ask what happened (holiday, incident) before keeping or dropping them.

## Retro formats
Start/Stop/Continue, 4Ls (liked, learned, lacked, longed for), sailboat. Pick by problem: stuck process, Start/Stop/Continue; low energy, sailboat; repeated themes, 4Ls plus the analyzer's persistent issues. Every action item: owner, deadline, measurable success criterion, tracked next sprint.

## Maturity stage and focus
Forming: structure and trust. Storming: conflict facilitation and psychological safety. Norming: hand over process ownership. Performing: introduce challenge. If scores plateau or regress for 2 sprints, change the intervention, not the metric.

## Definition of done (default)
Code reviewed, tests passing, acceptance criteria verified, documentation updated, deployed to staging, product owner accepted, no critical bugs open.
