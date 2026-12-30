# Reconciling conflicting numbers

The request behind most attribution work: "platform A says 50, platform B says 40, analytics says 60, the CRM says 35. Who is right?" Nobody. Shrink and explain the gap; do not force it to tie out.

## Comparability gate
Reject aggregation until the sources share, or are explicitly normalized to, the same:
conversion event and value definition, attribution window, click and view scope, counting method, deduplication identity, timezone, currency, attribution model, and treatment of modeled data.
Until then, report values side by side with their definitions and compute no total. Example: a 7-day conversion count and a 30-day conversion count are not addable; align windows and definitions, then aggregate the newly comparable data.
`scripts/reconcile.py` applies the gate: exit 2 means "not comparable, side by side only"; exit 0 means totals and overlap against the source of truth were computed. A missing definition counts as unknown, and unknown never equals anything. No platform is the source of truth by default.

## Why each source lies

| Source | Biased toward | Because |
|---|---|---|
| Ad platforms | Over-counting themselves | Claim view-through and click conversions in their own window; every platform claims the same sale |
| Web analytics | Last non-direct click | Loses cross-device and cookie-blocked users; dumps the unknown into direct |
| CRM | Whatever the rep typed or the form captured | Human entry, source overwrites, offline deals with no digital trail |
| Self-reported survey | The memorable touch | Recall bias; under-counts boring real touches such as retargeting |

## Triangulate
1. Pick one source of truth for the conversion count (CRM or backend, where money is real). Others explain where conversions came from; they do not redefine how many.
2. Never sum across platforms. Two claimants for one conversion is one conversion.
3. Read directional agreement, not absolute match: if every source says paid search is up and organic down, trust the trend.
4. Tiebreakers: self-reported source, and an incrementality test when the stakes justify it.
5. Budget for the gap and report it: "platforms claim N; we can verify M; the delta is over-claiming, view-through and untracked."
The output is an honest allocation with confidence levels, not a false reconciliation to the decimal.

## Blind spots
- **Direct**: the junk drawer (bookmarks, but also stripped referrers, app-to-web, dark social, dropped touches). A large direct share is a measurement problem, not a channel.
- **Branded search**: people who found you elsewhere and typed your name. Segment branded and non-branded or you will defund the top of funnel.
- **Dark social**: shares without a referrer (messages, chat communities, podcasts, newsletters, screenshots). Only self-reported source sees it.
- **AI assistant traffic**: assistants influence buyers who later arrive by branded search or direct; the touch is invisible in analytics. Name it; do not over-claim it.
When direct and branded search dominate, the top of funnel is working and attribution is hiding it. Say that explicitly; it is the most common misread in marketing.

## Self-reported attribution
Ask at the moment of conversion, open text plus a short pick-list of known channels. Treat it as a triangulation input, not gospel: people credit the memorable touch, not the first. It is the out-of-model check that keeps tracked models honest.

## Readout format

```markdown
# Attribution readout: <period>
## The question           what decision this informs
## Source of truth        which system defines the count, and why
## What each source says  channel | platform-reported | analytics | CRM | self-reported | our read   (de-duplicated, not summed)
## Model comparison       first-touch vs last-touch side by side (long cycles); the gap is the insight
## Confidence and gaps    attribution gap, blind spots, what cannot be seen
## Recommendation         allocation call with confidence; the tiebreaker test worth running
```

Never present estimated, modeled or placeholder figures as confirmed results. Use only real exports.
