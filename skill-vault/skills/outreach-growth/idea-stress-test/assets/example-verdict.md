# Worked example (illustrative, fictional)

Brief: An assistant that drafts grant applications for small nonprofits from a 10-minute intake call. Buyer: 1-3 person nonprofits with no grant writer. Money: $99 per month subscription. Edge: the builder ran a nonprofit for eight years and wrote 40+ grants. Constraint: bootstrapped, first paying customer within 30 days.

Panel scores: Critic 4, Champion 8, Analyst 7, Investigator 5, Customer 6.

```
python3 scripts/verdict_synthesizer.py --critic 4 --champion 8 --analyst 7 --investigator 5 --customer 6
Composite 5.65   VERDICT RESHAPE   Confidence medium
Tension: Champion 8 versus Critic 4, a 4-point split. Resolve, do not average.
```

## VERDICT: RESHAPE
Confidence: medium

The call in one line: there is a real, painful job, but not at a flat subscription for six applications a year, and not if only the writing is automated.

Why: the Champion sees a platform; the Critic points out that prose is not the bottleneck (relationships and track record win grants) and the market is crowded. The Customer breaks the tie: they would pay a lot for a won grant but balk at a flat monthly fee for drafts.

Biggest risk: automating the cheap part and leaving the expensive part untouched, so churn is brutal after the first unsuccessful cycle.
Biggest upside: a dataset of what actually wins grants that compounds into a back-office platform.
Strongest dissent: the Critic's claim that the draft is not the bottleneck; it stays open until the test below reports.

Money read: flat $99 is the weak point; per-application or success-aligned pricing matches how value is experienced. First dollar inside 30 days is realistic through pre-sales to the builder's network.

Cheapest test (risk: price, `scripts/cheapest_test_designer.py --risk price --price 49`): offer 10 nonprofits a $49 "we draft your next application" deal with real payment up front, delivered by hand. PASS: at least 2 strangers prepay. FAIL: everyone says it sounds great and nobody pays. Time box: 48 hours of outreach.

If RESHAPE: drop the flat subscription framing; sell outcomes per application, deliver the first by hand to prove the win rate moves, and let the dataset be the moat.

Scores: Critic 4/10 | Champion 8/10 | Analyst 7/10 | Investigator 5/10 | Customer 6/10
