# SLAs and service credits

## SLI, SLO, SLA

- **SLI:** what is measured (request success rate, monthly uptime, P90 first response).
- **SLO:** an internal target with no money attached (for example 99.9% over 28 days).
- **SLA:** an external, contractual commitment with consequences, usually service credits.

The vendor's SLA is your floor, not your target. Your own SLOs for the services built on the vendor must account for it.

## What makes an SLA usable

- Measurable: "best effort" is unenforceable.
- Defined measurement: clock time or business hours, measurement window (monthly is common), who measures, which endpoints count.
- Explicit exclusions: planned maintenance (with notice), force majeure, customer-caused outages. Unbounded maintenance exclusions empty the SLA.
- Tiered by criticality: the commitment should match the workload that depends on it.
- Separate response, resolution and uptime commitments. Vendors often meet "response" while "resolution" is what hurt you.
- Credits typically 10-30% of the monthly fee per breach band. A cap below 10% on a tier-1 dependency is a negotiation point; a "100% uptime" promise is a red flag (the credit terms behind it are usually unworkable).
- An internal operational agreement mirroring the SLA (who watches, who files) is often missing, which is why credits go unclaimed.
- Avoid the "watermelon SLA": green on the vendor's report, red in the user experience. Measure what users experience.

## Measurement trust order

1. Your own monitoring of the endpoints you use.
2. A third-party probe.
3. The vendor's status page or self-report (least trustworthy; the tracker flags SLAs measured only this way).

## Credit rule used by the tracker

A credit is flagged as claimable when either:

- 2 or more breaches in the last 12 months, or
- the trailing quarter misses the target by more than `credit_delta` (default 0.5 percentage points for uptime; set a sensible value for hour-based metrics).

State per SLA: higher-is-better MET at or above target, AT-RISK within 0.25 below, BREACHED otherwise; lower-is-better MET at or below target, AT-RISK within 10% above, BREACHED otherwise. Trend compares the last month with the trailing quarter.

## Filing a claim

1. Map the SLI the vendor commits to and its target from the contract.
2. Confirm the measurement method and collect your evidence (timestamps, durations, affected endpoints, tickets).
3. Count breaches over 12 months; repeated breaches point to a systemic problem.
4. File within the contractual window (often 30-90 days after the month ends); late claims are forfeited regardless of the breach.
5. Record the claim, the vendor's answer and the credit received; feed the result into the next scorecard.

The tracker never files a claim; filing is a human step, and sending it to the vendor needs the user's approval.

## Questions to ask in the review

- When was the SLA last invoked? If never, are the terms weak or breaches going unreported?
- Does the SLA cover the parts of the service you actually depend on?
- Is the maintenance exclusion bounded (hours per month, notice period)?
- What happens after repeated breaches: termination right without penalty?
