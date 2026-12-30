# Channel anti-patterns

Most channel-economics decisions fail because of these patterns, not because the arithmetic is wrong.

## 1. Partner attached to your own pipeline

**Pattern:** your AE sources, qualifies and scopes the deal; a partner is attached at contract stage and takes margin; the deal is reported as channel-sourced.
**Why it hurts:** you paid full direct cost and gave away partner margin. The deal looks profitable as channel-led and destroys value in reality.
**Detect:** require first-touch attribution in the CRM. Internal first touch + channel-sourced close = flag. Estimates put 25-40% of "channel-sourced" deals in this bucket.

## 2. No or uneven overhead allocation

**Pattern:** partner shows 75% margin, direct 60%; direct carries 25% overhead, partner 5%.
**Why it hurts:** the apparent partner-margin lift drives over-investment; honest allocation later removes 8-15 points of partner margin.
**Detect:** overhead % and basis consistent across channels; partner below half of direct is flagged by `cost_to_serve_calculator.py`.

## 3. Enablement time not counted

**Pattern:** AEs co-sell 4 hours a week, SEs enable partners 6 hours a week, your CS absorbs the tier-2 support partners hand back. None of it is loaded.
**Why it hurts:** enablement time is often 15-30% of true channel cost.
**Detect:** `partner_enablement_time` and `certification_investment` at $0 on a partner channel are flagged.

## 4. MDF without ROI tracking

**Pattern:** MDF is disbursed; the partner runs an event; no pipeline traces back to it.
**Why it hurts:** untracked MDF is a partner discount in disguise. Target at least 5:1 attributable pipeline per MDF dollar; below 3:1 is undisciplined.
**Detect:** MDF requests commit to pipeline targets before disbursement; `channel_roi_analyzer.py` flags MDF with no `mdf_attributable_pipeline` or a low ratio.

## 5. Channel-mix dogma

**Pattern:** "we are partner-first", "we never sell direct in SMB" overrides segment economics.
**Why it hurts:** profitable segments starve; single-channel dogma is often estimated to forfeit 15-25% of mid-market opportunity.
**Detect:** make the dogma explicit: "Which segment do we not sell into, and why?"

## 6. Influenced counted as sourced

**Pattern:** a partner appears somewhere in the cycle, sometimes only at signature, and the deal counts as channel-sourced.
**Why it hurts:** partner contribution is inflated, investment is misallocated, program ROI becomes uninterpretable.
**Detect:** strict definition: channel-sourced = the partner originated the opportunity and brought it unqualified. Report influenced ARR separately (`influenced_arr`).

## 7. Channel-manager headcount hidden

**Pattern:** the channel manager's loaded cost (often 150-250k) sits in G&A or sales overhead instead of the channel it manages.
**Why it hurts:** a 200k channel manager on 4M partner ARR is 50 dollars per 1k ARR, enough to change a verdict.
**Detect:** `channel_manager_attribution` at $0 on a partner channel is flagged.

## 8. ROI without retention differential

**Pattern:** one pooled retention rate (say 90%) for all channels when partner-sourced customers retain at 84% and direct at 92%.
**Why it hurts:** a 5-point retention gap moves LTV by 30-50%; the wrong retention produces the wrong investment decision.
**Detect:** per-channel retention is mandatory; `channel_mix_optimizer.py` refuses a channel without `retention_rate`.

## 9. "We will figure out attribution later"

**Pattern:** a channel program launches without an attribution model; six quarters later nobody can say whether it worked.
**Why it hurts:** retroactive attribution is always contested.
**Detect:** the attribution model is written down before launch.

## Detection map

| Anti-pattern | Mechanism |
|---|---|
| 1, 6 | Forcing question 3 (source vs influence), `influenced_arr` |
| 2 | Allocation consistency check in `cost_to_serve_calculator.py` |
| 3, 7 | Hidden-cost flags in `cost_to_serve_calculator.py` |
| 4 | Forcing question 5, MDF ratio in `channel_roi_analyzer.py` |
| 5 | Forcing question 6 |
| 8 | Forcing question 2, required `retention_rate` |
| 9 | Pre-launch attribution checklist in the intake template |
