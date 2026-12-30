---
name: sales-channel-economics
description: "Use to compare sales or distribution channels: fully loaded cost-to-serve per channel, partner discounts and MDF, three-lens channel ROI, constrained channel mix. TR: kanal ekonomisi, doğrudan mı iş ortağı mı, kanal karması, kanal başına hizmet maliyeti."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Sales channel economics

Answer "which channel actually makes money, direct or partner?" with fully loaded cost-to-serve per channel, ROI under three lenses with a deterministic verdict (DOUBLE-DOWN / MAINTAIN / DEFUND / EXIT), and a sensitivity-tested channel mix under strategic constraints. The skill recommends; a person decides.

## When to use

- Periodic channel review when pipeline is mixed (for example 60% direct, 40% partner) and nobody knows which channel is profitable after CAC, support load, partner discount, MDF, deal velocity, retention differences and overhead are loaded.
- Deciding whether a channel can carry a new channel-manager hire.
- "We spent X on MDF; what did we get?" partner-program ROI questions.
- A segment is served by one channel only and mix dogma may be blocking the other.
- Entering a new region: direct-first or partner-first.
- Diligence on a claim such as "partner-led at 70% gross margin".

## When not to use

- Company-level SaaS health (MRR, churn, NRR, LTV:CAC) or CAC split by marketing source (paid search vs organic): saas-unit-economics.
- Bookings or ARR forecasts from pipeline: revenue-forecast.
- Lead scoring, MQL/SQL definitions, routing and CRM hygiene: revenue-operations.
- Choosing marketing or growth channels for demand generation: growth-strategy.
- Price levels, tiers and the value metric: pricing-and-offers (prices are an input here).
- Pre-launch unit economics of one product or shop (contribution, break-even per day, payback): launch-unit-economics.
- Designing partner tiers, revenue-share splits or joint go-to-market motions; per-deal discount approval; historical channel P&L for statutory reporting. These are out of scope: this skill tells you whether the program pays, not how to build it or how to book it.

## Requirements

- Python 3 standard library only. No network, no paid service.
- Per-channel data from the user's CRM and finance (template below). Missing values are surfaced, not invented.

## Steps

1. **Walk the forcing questions one at a time, depth-first.** Lock 1-3 before opening 4-7; never bundle them. Each has a recommended answer.
   1. *What is the fully loaded cost-to-serve per channel, including channel-manager headcount, MDF, partner enablement time and overhead allocation?* Load all four. Teams usually load the partner discount and forget the channel manager and enablement time, inflating partner margin by 8-15 points. Activity-based costing exists because channel costs hide in overhead.
   2. *What is the retention differential between direct-sourced and partner-sourced customers?* Measure it per channel before running ROI; a 5-point retention gap moves LTV by 30-50%.
   3. *What share of "channel-sourced" pipeline did the partner actually originate?* If your AE already had the account it is channel-influenced, not sourced. Keep the two on separate lines.
   4. *What is the marginal ROI of the next dollar in the partner program vs direct?* Average ROI can be 2x while the next dollar earns 0.3x; decide on the marginal curve.
   5. *What is the MDF-to-attributable-pipeline ratio over the last four quarters?* Target at least 5 dollars of attributable pipeline per MDF dollar within two quarters; below 3 is undisciplined discounting.
   6. *Is channel-mix dogma ("we are partner-first", "no direct in SMB") blocking a profitable segment?* Say the dogma out loud; mix should follow segment math.
   7. *Which overhead-allocation method is used, and is it identical for direct and partner?* Same method, same denominator, every channel. Otherwise every conclusion is contaminated.

2. **Fill the intake.** Use [assets/channel_data_template.md](assets/channel_data_template.md) (about 20 minutes): per channel deal count and ARR (TTM), average deal size, product gross margin, CAC, sales cycle, per-channel retention and expansion, partner discount, every attributable cost line, overhead % and basis, MDF-attributable pipeline, influenced ARR. Run the intake checklist first.

3. **Compute cost-to-serve for all channels in one run.**
   ```bash
   python3 scripts/cost_to_serve_calculator.py --input channel-cts.json --output markdown
   ```
   Output: cost per deal and per dollar of ARR, direct lines separate from allocated overhead, margin after cost-to-serve, loaded contribution margin when product gross margin is given, hidden-cost flags for $0 partner lines, and the cross-channel allocation-consistency check. Resolve every consistency warning before going on.

4. **Compute ROI per channel under three lenses.**
   ```bash
   python3 scripts/channel_roi_analyzer.py --input channel-roi.json --profile saas --output markdown
   ```
   Output per channel: cash ROI (year 1), LTV ROI, marginal ROI, the inflection spend where the next dollar stops paying back, the MDF ratio, and the verdict. Supply two or more past spend/return points (`history`) so the spend elasticity is fitted from the user's data; otherwise the profile default is used and must be reported as an assumption. Verdict logic is deterministic and printed; people may override it, the script does not.

5. **Optimize the mix under constraints.**
   ```bash
   python3 scripts/channel_mix_optimizer.py --input channel-mix.json --profile saas --output markdown
   ```
   Use product gross margin (not the cost-to-serve margin) and per-channel retention, which is mandatory. LTV counts at most `ltv_horizon_years` (default 5) so high retention cannot imply a decade-long life. Set `max_share_pct` to the capacity each channel can absorb; the objective is linear, so without caps the best channel takes everything. Read the sensitivity table (direct CAC +20%, partner discount +5 points, retention -3 points): a recommendation that flips under one perturbation is fragile and must be presented as such.

6. **Report and hand over the decision.** Per channel: cost-to-serve, the three ROI numbers, verdict with its rationale, flags. Then the recommended mix, its sensitivity, the inflection points, and every assumption (profile defaults, missing fields). Close with the decisions the people in the room must make; do not reallocate anything automatically.

## Verification

- `python3 scripts/cost_to_serve_calculator.py --sample` flags the sample partner channel's 5% overhead as under half of direct's 15%, and its $0 enablement time.
- `python3 scripts/channel_roi_analyzer.py --sample` shows an MDF ratio flag (3.5x) and excludes 600,000 of influenced ARR for the partner channel.
- `python3 scripts/channel_mix_optimizer.py --sample` respects the 60% direct cap, the 30% direct floor and the 50% partner ceiling (direct 50%, partner-led 50%) and labels LTV as 5-year.
- Every channel in the report has its own retention value; no pooled retention.
- No allocation-consistency warning is left unexplained in the report.
- Every default the scripts applied (spend elasticity, gross margin, expansion) is listed as an assumption.

## Pitfalls

- Influenced deals reported as sourced: inflates partner ROI and direct CAC at the same time.
- Lower overhead % on partner channels "because the partner handles overhead": the channel manager, program, certification and MDF are in your P&L.
- Partner enablement time, certification and conflict overhead left at $0.
- MDF with no attributable pipeline: an unbudgeted discount.
- Pooled retention across channels.
- Feeding the cost-to-serve margin into the mix optimizer as gross margin: double-counts discount and sales cost.
- LTV from `1 / (1 - retention)` with no horizon: 92% retention becomes a 12.5-year customer and every channel passes the LTV/CAC floor.
- Reading a high average ROI as permission to spend more; check marginal ROI and the inflection.
- Revenue-based ROI compared with profit-based returns elsewhere: multiply by gross margin first.
- Channel-mix slogans overriding segment math.
- Launching a channel program without a written attribution model.

## References

- [references/channel_economics_principles.md](references/channel_economics_principles.md): per-channel LTV/CAC, margin after load, marginal vs average ROI, value flow, MDF discipline, source vs influence, maturity lens.
- [references/cost_to_serve_principles.md](references/cost_to_serve_principles.md): activity-based allocation, consistency, rolling allocation, where costs hide, direct vs allocated reporting.
- [references/channel_anti_patterns.md](references/channel_anti_patterns.md): nine anti-patterns with detection mechanisms.
- [assets/channel_data_template.md](assets/channel_data_template.md): JSON schemas and field guidance for the three scripts.
