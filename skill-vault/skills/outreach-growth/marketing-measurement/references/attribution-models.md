# Attribution models

Six rule-based credit rules on one journey, and data-driven attribution without the black box. Every model is an opinion about who deserves credit, not a measurement of cause. Run `scripts/attribution.py` on journey data to reproduce the table below (`examples/journeys.json`, the first journey).

**Availability:** Google Ads and GA4 retired first-click, linear, time-decay and position-based as selectable reporting models (2023); their reports offer data-driven and last-click only. Treat the rules below as concepts and as models you compute on your own path data (CRM, warehouse, first-party journeys, `scripts/attribution.py`), not as dropdown options there.

## Worked journey

One B2B deal of 12,000 over 38 days, five touches:

| Touch | Day | Channel | Story |
|---|---|---|---|
| T1 | 0 | Paid social | Discovered you |
| T2 | 5 | Organic search | Came back to learn |
| T3 | 12 | Retargeting (paid social) | Nudged mid-consideration |
| T4 | 30 | Branded paid search | Searched your name |
| T5 | 38 | Direct, demo request | Converted |

| Touch | First | Last | Last non-direct | Linear | Time-decay (7-day half-life) | Position (40/40/20) |
|---|---|---|---|---|---|---|
| T1 paid social | 12,000 | 0 | 0 | 2,400 | 175 | 4,800 |
| T2 organic | 0 | 0 | 0 | 2,400 | 290 | 800 |
| T3 paid social | 0 | 0 | 0 | 2,400 | 575 | 800 |
| T4 branded search | 0 | 0 | 12,000 | 2,400 | 3,415 | 800 |
| T5 direct | 0 | 12,000 | 0 | 2,400 | 7,545 | 4,800 |

Time-decay weight = 0.5 ^ (days before conversion / half-life), normalized. On a 38-day journey it concentrates on the last two touches, so it behaves like last-touch on long cycles. Position-based splits the middle 20% evenly.

## How each model lies

| Model | Credit rule | Good for | Lies by |
|---|---|---|---|
| First-touch | 100% to the first touch | Valuing demand creation; short cycles | Ignores what closed the deal; over-credits awareness |
| Last-touch | 100% to the last touch | Direct response, quick purchases | Over-credits bottom funnel, branded search and direct; ignores what created demand |
| Last non-direct | Last touch, skipping direct | Cheap fix for direct pollution | Still single-touch; moves the blind spot |
| Linear | Equal | Long journeys where every step matters | Treats a throwaway visit like a demo; flatters frequent channels |
| Time-decay | More credit near conversion | Longer cycles where recency matters | Under-credits the top of funnel |
| Position-based | 40% first, 40% last, 20% middle | B2B with clear "created" and "closed" moments | The split is arbitrary; middle touches shortchanged |
| Data-driven | Modeled marginal contribution | High volume, mostly digital journeys | Black box; needs volume; blind to offline and dark touches |

## Read the disagreement
- First-touch credits the ad that started it; last-touch credits direct, which is "we do not know". The gap between them is the insight: paid social creates demand that later shows up as direct or branded search.
- Last non-direct credits branded search, which only happened because earlier channels created the demand.
- Linear is honest that all five mattered and useless for deciding what to cut.
- Position-based credits the two decisions you actually make (what created the deal, what closed it) and is usually the most defensible single model for B2B.

Report first-touch and last-touch side by side for any long cycle. Pick one primary model, stay consistent, and pair it with an out-of-model check (self-reported source, a holdout). Switching models to make a channel look good destroys trust in the program.

## Data-driven attribution, plainly
It asks a counterfactual: how much does each touch change the probability of conversion? The engine is the Shapley value from cooperative game theory: treat touches as players, compare converting and non-converting journeys that do and do not contain a touch across every combination of the other touches; credit is the average marginal lift. A touch that changes nothing earns about zero even if it sits on every path.

Worth it only with volume (enough conversions for stable counterfactuals; below that it is noise dressed as science) and mostly tracked digital journeys. Google Ads dropped its hard minimums and made data-driven the default, but still recommends roughly 200 conversions and 2,000 ad interactions in 30 days for quality; below that it drifts toward last-click. When thin on Google or GA4, use last-click or accept noisy data-driven; on your own data compute position-based or first and last side by side. Limits: a black box that is hard to defend to a finance lead; correlation, not causation (validate with an experiment); it inherits every blind spot in the tracking, so half-blind data gives confidently split credit on half the story.

## Choosing
- Short cycle, few touches, small volume: last non-direct plus a self-reported survey. Do not over-model.
- Long B2B cycle with created and closed moments: position-based primary on your own path data (not a Google Ads picker option), first and last shown alongside.
- High volume, mostly digital, daily allocation: data-driven, validated periodically by an experiment.
- Offline and brand heavy, real budget: no user-level model; mix modeling plus incrementality ([measurement-paradigms.md](measurement-paradigms.md)).

Some analytics products expose only a subset of these models in their reports. Confirm which report and model the user is actually looking at before presenting a six-model comparison as if all were selectable there; the script computes them from raw journeys.
