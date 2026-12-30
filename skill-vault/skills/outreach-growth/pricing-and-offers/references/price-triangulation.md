# Price triangulation (launch price from three checkable inputs)

Use when a new product or offer needs a first price and there is buyer evidence to work from (a real survey or a simulated buyer panel). The price comes from three inputs you can check, never from one of them alone:

1. **What buyers said**: the Van Westendorp acceptable range (PMC to PME) and the optimal zone (OPP to IDP).
2. **What substitutes cost**: the like-for-like price band of the nearest alternatives for the same job.
3. **What the business needs**: net price, variable cost and contribution margin at each candidate price.

Output: `pricing.md` (the reasoning) and `pricing.json` (the numbers), a candidate pair to test, and the flags. A human picks the number.

## Inputs

| Input | Typical file | Tool |
|---|---|---|
| Price answers | `panel/answers/*.json`, `panel/tally.json`, or a survey CSV | `python3 scripts/wtp_analyzer.py --dir panel --currency TRY --json` or `--csv survey.csv` |

With `--dir`, currency and tax come from the panel's `plan.json` (or `tally.json`) in that folder or its parent when no `--currency` or `--tax-rate` is given; a `--currency` that differs from the panel is refused. Without any tax source, TRY falls back to KDV 0.20 included and other currencies are treated as net with a note.
| Competitor prices | `competitors.csv` or `competitors.md` (public price pages, with links and date) | read, then normalize to one tax basis |
| Unit economics | `numbers.json` (variable cost, fixed cost, break-even) | the launch unit economics method, run at two or three candidate prices |

If there are no price answers, say so and stop: run the panel or a survey first. Do not invent a range. Real survey answers beat simulated ones every time; simulated answers only choose what to test.

## Shelf price vs net price (TRY and USD)

Every price in this method has a currency (`TRY` or `USD`) and a tax basis. Mixing bases is the most common silent error.

| Market | Tax | Shelf price shown to the buyer | Net price used for margin |
|---|---|---|---|
| TRY, B2C | KDV, general rate 0.20 (reduced 0.10 or 0.01 for some goods) | includes KDV | shelf / (1 + rate) |
| TRY, B2B | KDV | quoted excluding KDV | the quoted price |
| USD, US | sales tax, rate set by the state (0 unless the seller collects it) | excludes tax | the listed price |
| USD, EU or UK | VAT, rate from the country table | B2C includes VAT, B2B reverse charge excludes it | B2C shelf / (1 + rate) |

Rules:
- Buyers answer in shelf prices. For TRY B2C run `wtp_analyzer.py --variable-cost C --tax-rate 0.20 --price-includes-tax` so the range is converted to net before it meets the cost. The script notes it when the tax rate is missing for TRY.
- Tax collected is not revenue. Show it as its own line (`tax_collected`), never inside revenue or margin.
- Variable cost is entered excluding deductible KDV or VAT unless stated otherwise.
- Compare competitors on the same basis as your own price: gross with gross, net with net. A competitor's B2B list price (excluding KDV) is not comparable with your B2C shelf price.
- An imported cost line keeps its own currency (for example USD inputs for a TRY product). Convert it with an explicit `fx` rate, its date and its source; without `fx` refuse to compute rather than guess a rate. Add an `fx +15%` row to the sensitivity when currencies are mixed.
- Every default rate carries "confirm the rate" and an `as_of` date in the output. Rates change; the method does not hard-code them as truth.
- Display format: `TRY` as `₺12.345,67`, `USD` as `$12,345.67`. JSON keeps raw numbers next to `currency`.

## Steps

1. **Range.** Run the analyzer on the answers with `--price <current or first guess>`. Record N, the drop counts (missing, out of order, unreadable), PMC, OPP, IDP, PME. N under 30 makes the range directional; segment before pooling (a pooled curve hides two markets).
2. **Competitor band.** For the three to five nearest substitutes, record the price, what it includes, the tax basis, the source link and the date seen. Normalize to your basis and unit (per month, per serving, per seat). Note the band low, median and high.
3. **Margin at candidates.** Pick two or three candidate prices inside the range. For each, compute net price, contribution per unit and margin, and the break-even units per day from the unit economics method.
4. **Triangulate.** Fill one table:

   | Candidate (shelf) | Net | Position in range | Optimal zone | vs competitor median | Contribution | Margin | Break-even per day | Flags |
   |---|---|---|---|---|---|---|---|---|

5. **Read the table with the decision rules below**, then write the recommended candidate pair and why.

## Variable-cost floor flag

- A candidate whose net price is below the net variable cost is flagged red: every sale loses money. `wtp_analyzer.py --variable-cost` prints the flag for the candidate, PMC and PME.
- If PMC (net) is below the variable cost, the lower part of the acceptable range is loss-making; the candidates must sit above the cost line, not merely inside the range.
- If PME (net) is below the variable cost, buyers will not pay what the product costs to deliver. That is a cost or product problem, not a pricing problem: report it and stop.
- Pricing below variable cost on purpose (to buy early customers) is allowed only when stated openly, with the loss per unit, the volume cap and how many months the available cash covers it (from the unit economics cash need). Otherwise it is not a launch price.

## Decision rules

| Situation | Read | Action |
|---|---|---|
| Range above the competitor band, margin healthy | Buyers see more value than substitutes charge | Test the upper part of the range; do not discount down to the band |
| Range overlaps the band, margin healthy | Normal market | Test one price in the optimal zone and one near the upper end of the range |
| Range below the band | Value is not landing, or the comparison set is wrong | Fix the offer or the comparison set before pricing low; rerun the offer loop |
| Margin thin at every price in the range | Cost structure | Cut variable cost, change pack size or bundle, or raise perceived value; do not hide the problem with volume |
| Range below variable cost | No viable price | Stop and report; the product or the cost has to change |
| N under 30 or a heavy drop count | Weak evidence | Treat the whole table as a hypothesis; widen the test |

## Two-price real test

Simulated answers choose the two prices; real buyers decide between them.
- Pick two shelf prices inside the range and above the cost line, far enough apart to see a difference (for example one in the optimal zone and one near the upper end).
- Test with real buyers only: two landing pages with a pre-sale or deposit, a split of sales quotes, an alternating price on a menu board or market stall by day, two app store price tiers in different storefronts. Never show two prices for the same thing to the same person at the same time.
- Fix before starting: sample size or duration, the stop date, and the decision metric. Judge on net contribution per visitor (or per quote), not on conversion alone; a cheaper price that converts more can still earn less.
- Hand the test design and the statistics to the experiment program; this method sets the candidates and the economics.

## pricing.json (shape)

```json
{"schema": "pricing-and-offers/1", "currency": "TRY",
 "tax": {"kind": "KDV", "rate": 0.20, "price_includes_tax": true, "as_of": "YYYY-MM-DD", "note": "confirm the rate"},
 "range": {"n": 0, "dropped": {"total": 0, "missing": 0, "out_of_order": 0, "unreadable": 0},
           "pmc": 0, "opp": 0, "idp": 0, "pme": 0, "source": "panel|survey", "label": "simulated range, not customers"},
 "competitors": [{"name": "", "price": 0, "basis": "gross|net", "includes": "", "url": "", "seen": "YYYY-MM-DD"}],
 "candidates": [{"gross": 0, "net": 0, "tax_collected": 0, "contribution": 0, "margin": 0.0, "position": "inside", "in_optimal_zone": true}],
 "test": {"prices": [0, 0], "method": "", "metric": "net contribution per visitor", "stop": "YYYY-MM-DD"},
 "flags": [], "recommended": {"gross": 0, "why": ""}}
```
`label` stays on any range that came from a simulated panel. Numbers are raw; formatting happens in `pricing.md`.

## pricing.md (sections)

1. The candidate pair and the recommended one, with its position in the range, against the competitor band and the margin it gives (from the tool, not a guess).
2. The ladder, if the business can have one (see the tier decision table in pricing-models-tiers.md).
3. The opening offer: an introductory price or bonus with a real end date that does not train buyers to wait for discounts.
4. The two-price real test.
5. The top three price objections in the buyers' words, so marketing can answer them; label them simulated when they came from a panel.

## Pitfalls
- Treating the panel range as proof of demand. It picks what to test.
- Comparing a KDV-included shelf price with a net competitor price or a net cost.
- Counting collected KDV, VAT or sales tax as revenue.
- Converting an imported cost with a remembered exchange rate instead of a dated, sourced one.
- Fake anchors: a "was" price that was never charged.
- Pricing below variable cost without saying so.
