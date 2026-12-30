# Assumption patterns

For each type: common failures, stress questions, and a concrete test.

## Revenue projections
- Failures: the bottom-up model assumes the whole pipeline converts; no allowance for slippage, churn or seasonality; a new channel assumed to work before it is tested at scale.
- Questions: what is the actual historical win rate? If the top three deals slip a quarter, what happens to the number? What if a new seller ramps in 4 months, not 2? If expansion does not appear, what is the growth rate?
- Test: rebuild the model from historical rates, not hoped-for ones.

## Market size
- Failures: top-down figure from reports with no bottom-up check; total market conflated with serviceable market; assuming all of the serviceable market is reachable.
- Questions: can you name the target accounts? What share of them already spends on any solution? What does "winning" imply in market share?
- Test: list the target accounts, count them, multiply by the realistic contract value.

## Competitive moat
- Failures: a technology lead that can be rebuilt in months; network effects that have not formed; a data advantage that needs scale you lack.
- Questions: if a funded competitor copied the best feature in 90 days, what do customers do? What is retention among customers who tried alternatives? Is the moat real today or only at scale? What would parity cost a competitor?
- Test: ask churned customers why they left and whether a competitor could have kept them.

## Hiring plan
- Failures: time to hire assumes a normal market; ramp time (often 3 to 6 months) not modeled; the plan depends on one specific hire.
- Questions: what if the key hire takes 5 months? What if only 70 percent of planned headcount arrives? Which single person leaving would hurt most? Is the plan feasible under a hiring freeze?
- Test: model the plan with zero net new hires; see what still works.

## Competitive response
- Failures: assuming incumbents will not react; underestimating the speed of response; ignoring resource asymmetry.
- Questions: if the leader copies you in 6 months, how does pricing move? What if a competitor raises a large round to attack your space? Which of your customers already buy from competitors?

## Customer behavior (retention, willingness to pay)
- Failures: stated intent treated as behavior; averages hiding a bimodal base; churn modeled as constant.
- Test: cohort the data; use observed payment, not survey intent.

## Qualitative assumptions (capability, culture, partner reliability)
- Ask: earliest observable sign it is wrong, how long you would take to notice, what happens between breaking and noticing, who would tell you.
