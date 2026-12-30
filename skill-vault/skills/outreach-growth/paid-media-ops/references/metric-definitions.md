# Metric definitions

Use comparable units before comparing channels or periods. Every figure in a report carries its qualifier.

| Metric | Definition | Required qualifier |
|---|---|---|
| CPA | spend / named qualified conversions | conversion definition, attribution window |
| CPL | spend / leads | lead definition, qualified or raw |
| ROAS | attributed revenue / spend | attribution source and window, gross or net revenue |
| MER | total business revenue / total marketing spend | same period, includes all channels |
| ACoS | ad spend / attributed ad revenue | break-even ACoS from margin |
| CTR | link clicks / impressions | link clicks, not all clicks; placement or channel |
| CVR | conversions / clicks | which click and conversion definitions |
| Frequency | impressions / reached people | window and audience segment |
| Pacing | spend to date / expected spend for elapsed period | budget period, currency, days elapsed |
| Break-even ROAS | 1 / gross margin rate | margin definition (gross or contribution) |
| Break-even CPA | revenue per conversion x margin rate | same revenue basis |
| Margin-adjusted return | revenue x margin rate / spend | margin source |
| Payback (months) | CAC / (monthly ARPU x gross margin) | ARPU and margin source; prefer to LTV:CAC when LTV is assumed |
| LTV:CAC | LTV / CAC | whether LTV is observed or modeled; modeled LTV is a hypothesis |

## Rules
- Compare complete equivalent windows (last 7 completed days vs the 7 before; or 28 vs prior 28). Exclude the current partial day.
- Never add conversions from different attribution windows or definitions (for example a 7-day count from one platform plus a 30-day count from another). Report side by side until reconciled.
- Do not average platform CPAs or ROAS. A cross-channel aggregate needs a stated consistent definition, source, spend-weighted formula and included channels.
- Keep four revenue bases apart: platform-attributed, blended business, cash flow, contribution margin.
- Brand and non-brand are separate series; blended is the top-line health number, targets and bids use non-brand (see reading-ad-data.md).
- Small denominators: below roughly 30 conversions treat ratios as directional; do not alert on percentage moves with trivial counts.
- Currency: one currency per table; state the account currency and timezone. Reporting can lag hours to days; conversion cohorts mature later.

## Search impression-share reading (rank lost vs budget lost)
| Lost to rank | Lost to budget | Reading | First lever |
|---|---|---|---|
| high | low | relevance, bid or quality problem | message, landing page, bid |
| low | high | capped by budget while efficient | budget, only if marginal return holds |
| high | high | both: fix efficiency before adding budget | quality first |
| low | low | demand-limited | expand reach or accept |
