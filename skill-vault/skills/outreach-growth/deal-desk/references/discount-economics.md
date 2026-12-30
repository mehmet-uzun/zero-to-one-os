# Discount economics

What a discount actually costs. A list-price reduction is described as a percentage, but its real impact is on gross margin dollars and lifetime value, and it compounds across the customer base.

## Fixed-cost model

Discounting the price does not shrink the cost of delivering the product. At list price P with gross margin G%, delivery cost is (1 - G/100) x P and stays fixed when the price drops to (1 - D/100) x P:

    net_margin_pct               = (G - D) / (100 - D) * 100
    margin_dollars_destroyed_pct = D / G * 100

Every discounted unit of currency comes straight out of margin.

| Discount | Gross margin | Margin dollars destroyed | Net margin % |
|---|---|---|---|
| 10% | 80% | 12.5% | 77.8% |
| 20% | 80% | 25.0% | 75.0% |
| **30%** | **80%** | **37.5%** | **71.4%** |
| 30% | 60% | 50.0% | 42.9% |
| 40% | 80% | 50.0% | 66.7% |
| 50% | 80% | 62.5% | 60.0% |

The margin percentage looks only mildly hurt (80% to 71.4%); the dollars that fund the business fall by more than a third. The lower the starting margin, the worse it gets. That is why `deal_scorer.py` scores margin as the minimum of the post-discount position and the destruction share.

## Lifetime impact

    lifetime_margin_given_up = (D / 100) * list_arr * (term_months / 12)

Example: list ARR 200,000, 30% discount, 24 months -> 0.30 x 200,000 x 2 = 120,000 of gross margin given up, which is 37.5% of the 320,000 margin the deal would have carried at 80%. Repeated across fifty deals a quarter, the same terms sign away tens of millions a year in contracted margin.

## Discount creep

Industry surveys repeatedly show median discounts rising year over year unless a desk defends price. Typical causes:

1. Rep compensation on bookings, not margin.
2. Multi-year deals that trade discount for term, where term does not recover the margin if churn risk is non-zero.
3. Competitive matches that spread to non-competitive deals through MFN clauses or rep precedent.
4. Retention discounts that anchor the next renewal lower.

Treat "discount to close" as a leading indicator of weak expansion, not a one-deal problem: companies with strong net revenue retention tend to discount less up front because they do not need to buy the logo.

## When a discount can be justified

At least one of these, quantified and in writing:

1. **Strategic logo:** a reference-quality customer that measurably shortens future cycles; logo value at least the discount amount.
2. **Expansion lock-in:** discount paired with a multi-year plus expansion commitment that recovers the margin over the term.
3. **Competitive displacement:** displacing an incumbent where lifetime value exceeds the displacement cost.
4. **Cash acceleration:** upfront payment where the cash value recovers the margin given up.

The scorer's strategic flags (logo, reference, expansion, renewal) carry this; with none set, an above-band discount is presumptively unjustified.

## Payment terms cost

Long terms are free financing for the buyer. A rule of thumb used in deal reviews: every additional 15 days of payment terms costs on the order of 2% of effective deal value once cost of capital and collection risk are included. Quantify it rather than waving it through.

## What to show in any margin review

- Pre-discount gross margin and post-discount net margin, in percentage points.
- Lifetime margin given up over the term, in money.
- Which strategic flags justify the discount, with the written evidence.
- Whether upfront payment is offered in exchange.
- Comparison with your median deal discount (drift signal).
