# Reading panel results

## What the numbers are

- `buy_rate` = `buy / n_valid`. It is an **upper bound**, labelled `simulated upper bound, not customers` in every tally. Language-model buyers lean agreeable even when told not to, they never face a real checkout, and they have no switching cost. Real conversion is lower, often by a wide margin.
- **No calibration exists.** There is no known factor that turns a panel buy rate into a real conversion rate. Do not invent one, do not multiply by a "realism discount" and present the result as a forecast.
- `maybe` is not half a buy. Report it separately; it tells you which objection is close to being answered.
- `n_dropped` buyers failed twice and are excluded. A high drop count (above 10% of `n_planned`) means the brief or the model tier is wrong; fix that before reading rates.
- `by_segment[...].thin` is true when a segment has fewer than 3 valid answers. Do not quote a rate for a thin segment; say "too few buyers to read".
- `reasons` counts `reason_code` over all valid answers. Read it next to the decision split: `price` among no answers is an objection, `price` among buy answers is a bargain signal.
- `price` lists feed `pricing-and-offers/scripts/wtp_analyzer.py --dir <panel folder>`. Under 30 answers the range is directional only.

## What the panel is good for

- Finding objections, missing information and confusing wording before spending money.
- Seeing which segment or behaviour reacts differently, as a lead for real interviews.
- Comparing two pitches on the same cards (same seed), as a lead for a real A/B test.

## What it is not

- Never a testimonial. Never quote a buyer as if a person said it: no "customers told us", no quote on a landing page, deck or ad.
- Never customer evidence in a plan, a funding application or an investor update. Write "simulated panel" next to any number you show.
- Not demand sizing and not a conversion forecast.

## Multi-seed variance

One seed is one draw of cards. Before trusting a buy rate, run the same pitch on 2 more seeds (for example 7, 11, 13) and read the spread:

```bash
python3 scripts/panel.py tally --spread seed7/tally.json seed11/tally.json seed13/tally.json
```

If the range is wider than the difference you are trying to read (for example a pitch change that moved 5 points while seeds spread 15 points), the difference is noise.

## Control pitch

Run a deliberately weaker control pitch on the same seed: the same product at a clearly worse price, or a bare description with no offer. If the control buys about as often as the real pitch, the panel is not discriminating and its rates mean little; tighten the customer profile or the brief before reading anything else.

## Same-seed comparison

```bash
python3 scripts/panel.py tally --compare panel/tally.json panel/tally-offer.json
```

`--compare` refuses tallies with different seeds, a different customer profile or a different currency, because then the cards differ and the delta mixes the pitch with the draw. Even with the same seed, a delta is a lead for a real test, not proof.

## Confirming with real people

Before a decision that costs money, test the biggest objection and the price with real buyers: a waitlist with a stated price, a pre-sale, a landing page with a price and a payment step, or 5 to 10 interviews. Put the real result next to the panel result; when they disagree, the real result wins.

## Report template

1. Headline: `X buy, Y maybe, Z no of N valid (D dropped), seed S. Simulated upper bound, not customers.`
2. Segments that differ most (skip thin ones).
3. Top three reasons among maybe and no, one quote each, labelled simulated.
4. Most repeated "would change my mind" answers.
5. Seed spread or control result if run.
6. The one change to make before spending money, and the real test that would confirm it.
