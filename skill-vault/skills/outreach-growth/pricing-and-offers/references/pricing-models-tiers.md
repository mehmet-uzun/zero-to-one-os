# Pricing models, value metric and tiers

Three axes: packaging (what each tier includes), pricing metric (what you charge for), price point (how much). Price between the next best alternative (floor for differentiation) and the customer's perceived value (ceiling). Cost to serve is a floor, never the basis; matching a competitor copies their strategy, not their economics.

## First price: pick a price you can learn from
With nothing to go on, a first price is a bet whose job is learning. Start with the order of magnitude that matches who you serve: about 10 per month for individuals (high volume, low touch), about 100 for teams (the SMB default), about 1,000 for business-critical or sales-assisted products. Avoid the ultra-low trap: very cheap pricing creates false traction and is far harder to raise 5-10x later; the cheapest customers churn most. Round and slightly higher beats clever and cheap. If people pay without flinching, raise it; if nobody bites, you learned something.

## Value metric
What you charge for should scale with the value customers receive, be easy to understand, grow with the customer and be hard to game. Test: "as the customer uses more of this unit, do they get more value?" Yes: good metric.

| Metric | Fits |
|---|---|
| Per user or seat | Collaboration, value grows with headcount (otherwise seats punish adoption and teams share logins) |
| Per usage | Variable consumption that is easy to meter |
| Per feature or module | Modular products |
| Per contact or record | CRM and email-type tools |
| Per transaction | Payments, marketplaces |
| Flat fee | Simple products, one persona |

## Eight models
| Model | How | Best when |
|---|---|---|
| Flat rate | One price for all | Simple product, zero pricing friction; leaves money on the table at the top end |
| Usage-based | Pay for consumption | Value tracks volume; pair with caps or alerts against bill shock |
| Tier-based | Good, better, best packages | Distinct segments; default for self-serve |
| User-based | Per seat | Value rises with headcount |
| Feature-based | Gated capabilities | Clear willingness-to-pay differences; do not gate the feature that delivers core value |
| Credit-based | Prepaid credits spent on actions | Bursty usage, per-action cost (AI products) |
| Outcome-based | Pay per result | Outcome measurable and attributable to you; highest trust |
| Hybrid | Platform fee plus usage, seats plus credits, tiers plus per-user | One model mis-prices a real segment |
Pick the primary model from the value metric; add a second only if one model clearly mis-prices a segment. Run `scripts/model_picker.py` for a deterministic fit ranking; rule of thumb from usage variance across customers: top decile vs median above 10x favors usage, below 3x favors subscription, between suggests hybrid with overage.

Aim for roughly 10:1 perceived value to price; if you cannot articulate it the problem is usually offer or positioning, not the number. Low prices hurt retention (they attract the most price-sensitive buyers), and customers who negotiate a discount churn at about twice the rate of full-price customers; when in doubt price higher, because a price is easier to cut than to raise.

## Tier structure
Two tiers: clear SMB vs enterprise split. Three: the standard. Four or more: wide customer range, risk of paralysis.
- Good: entry, core features, limited usage, low price, removes barriers.
- Better: recommended, full features, reasonable limits, the anchor price where most land.
- Best: everything, advanced features, often 2-3x Better.
Differentiate by features, usage limits, support level, or access (API, SSO, branding). Every upgrade needs one named trigger (the single event: hit a limit, added a fifth seat, needed SSO). Run `scripts/packaging_check.py` to detect anti-patterns:
1. Decoy tier that fools no one (Best over 2x Better's price for under 1.5x the value).
2. Feature dump in Best (over 2x the features for under 1.5x the price: buyers stay on Better).
3. No upgrade trigger (Better's features less valuable than Good's).
4. Usage pricing hidden inside subscription tiers (two models pretending to be one).
5. Entry tier as loss leader (cost to serve over 80% of price).
6. Top tier "call us" with no anchor price (publish a starting-at number).
7. Same feature in all tiers with no scope difference (drop it or differentiate scope).

Persona-based packaging: define personas (size, needs, willingness to pay), map features to personas, price to value per persona. Example price bands are examples only, never defaults.

## Freemium vs trial
Freemium fits network effects, free users who add value, large markets, low marginal cost, and clear limits that trigger upgrades; risks: never-converting users, devalued product, support cost, harder price rises. Free trial fits products needing time to show value, setup investment, committees, higher prices: 7-14 days simple, 14-30 complex, full access, clear countdown. Requiring a card raises trial-to-paid (roughly 40-50% vs 15-25%) and lowers volume. Hybrids: free tier plus a premium trial; reverse trial (full access first, then drop to free). The free experience should hook, not satisfy. Activation-flow mechanics belong to conversion-optimization.

## Enterprise
Add "contact sales" when deals pass roughly 10k ARR, need custom contracts, implementation, security review or procurement. Table stakes: SSO, audit logs, admin controls, uptime commitment, security certifications. Value-adds: dedicated support, custom onboarding, training, custom integrations. Structures: volume discount per seat, platform fee plus usage, value-based contracts (share of outcome). Still publish a starting-at anchor.

## When to raise prices
Market signals (competitors raised, prospects do not flinch, "it's so cheap"); business signals (trial-to-paid above 40%, monthly churn under 3%, strong unit economics); product signals (substantial value added). Fix churn first if it is above 5% monthly. Unchanged for 2+ years: inflation alone justifies a 10-15% review.

## Tier decision table (structure from model and buyer)
Choose the structure from the model and the buyer; explain the choice in the output, do not ask the user to pick it.
| Condition | Structure | Typical rungs |
|---|---|---|
| Subscription, B2B | SaaS tiered | Starter, Pro, Business, plus Enterprise as "contact sales" with a starting-at anchor |
| Subscription, B2C | Consumer tiered | Free or Basic, Premium; a family or annual rung if it fits |
| Usage is the primary metric | Usage tiers | Base fee plus usage bands with a published overage price |
| One-time purchase | Package ladder | Good, Better, Best bundles (size, quantity, bundle) |
| Physical or local product | Product ladder | Single, bundle or larger size, subscription or membership |
| Freemium chosen | Freemium | A genuinely useful free tier plus two or three paid tiers |
| Mixed signals | Hybrid | Combine only where one structure clearly mis-prices a segment |
Constraints: four tiers at most; the middle tier is designed as the one most buyers choose; each rung has a named reason to step up; an annual price, when offered, is about 15-25% below twelve monthly payments and is a commitment discount, not an acquisition discount. Pre-revenue products may skip Enterprise or price it openly.

## No bare price
A price in a recommendation never stands alone. Each one carries:
- **Why this number**: its anchor (position in the willingness-to-pay range, the competitor band, value delivered) and the margin it gives at that price.
- **Who it is for** and **what is in and deliberately out** (the upgrade trigger).
- **Currency and tax basis**: `TRY` or `USD`, shelf (tax included) or net, and the tax kind and rate with "confirm the rate".
A number without these is a hypothesis and is labelled as one.
