# Cheapest test: validate the riskiest assumption before building

A verdict is an opinion; a test turns the riskiest assumption into a number. Test only the one or two assumptions that are both load-bearing and unproven, with the smallest effort, and make a polite non-answer read as a fail.

## Risk to test map (also encoded in scripts/cheapest_test_designer.py)

| Risk | Test | PASS | FAIL |
|---|---|---|---|
| Demand | Smoke-test landing page with one email capture plus $50-100 of targeted traffic or one post where the buyer gathers | Visitor-to-signup at least 10-15% and cost per signup below target acquisition cost | Under 5%, or signups cost more than the customer is worth |
| Price | Pre-sell: a real payment link, paid pilot or counter-signed letter of intent with a number | At least one real prepayment from a stranger | Many "I would use it", zero wallets out |
| Feasibility | Concierge or hand-delivered service for 1-3 real users, no product behind it | You can deliver the outcome by hand and the user finds it worth paying for | Outcome weak even by hand, or too slow for the economics |
| Differentiation | Five head-to-head interviews with people using the incumbent or doing nothing | A repeated, specific reason to switch that the incumbent cannot copy fast | They shrug; "good enough" wins |
| Channel | Run one channel once (a cold batch, one community post, one creator message) | Repeatable response at a cost below acquisition target | Silence, or an unaffordable channel |
| Retention | One-week concierge probe, watch unprompted repeat use | Users return without a nudge or ask for the next session | One-and-done |

## Ladder from cheapest to costliest

Fake door or smoke test, then prototype, then MVP, then full build. Climb only as far as the evidence demands. A test that takes a month to set up is a mini-build, not a test.

## Rules for every test

- Name the test, the cost, the time box, the PASS line and the FAIL line before running it, and write down what you will do on each outcome.
- A real charge beats a survey; a stranger beats a friend; behavior beats opinion.
- Charge the real number: if a stranger will not pay it today, discounting later will not save the idea; fix the value, not the price.
- Talk about the person's life and past behavior, not about your idea; compliments and hypothetical promises are noise.
- Keep the run inside 48 hours of effort where possible so the answer arrives before money is committed or motivation fades.
- Risks that are not about the market (technical feasibility of a spike) go to a throwaway prototype question instead.
