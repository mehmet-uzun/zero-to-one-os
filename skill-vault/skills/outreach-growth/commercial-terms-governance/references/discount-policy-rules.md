# Discount policy rules

Discount policy drifts by mechanism, not malice. The job is to make the drift mechanism visible so leadership can decide whether to accept it. Treat any benchmark figure quoted in the sources as unverified; use your own deal corpus.

## Forcing questions (one at a time, with the recommended answer)

1. What is the observed discount distribution over the last 4 quarters, and is the median inside the current matrix? Pull the corpus before designing any band; if the median is outside the matrix, the matrix is rhetoric.
2. What are the win rate and the 12-month NRR for deals at the current maximum band? Both, not one: high win rate with low NRR buys logos with leaky retention.
3. Who owns the margin floor and who owns the band cap, and are they the same person? Floor with finance, cap with the deal desk or sales leader. Separate accountability.
4. How is "strategic value" defined: concrete tests or adjectives? Concrete: "named account in the 2026 target list" is a test, "important customer" is not.
5. For exceptions above the matrix maximum, which compensating commitments are required, and are they in writing before the approver signs?
6. Has the same kind of exception been approved 3 or more times in the trailing quarter? Then the band is mispriced; rebuild.
7. When was the matrix last rerun against the previous 4 quarters? Quarterly, not annually.
8. Is every exception from last quarter in a machine-readable audit record, or in chat and email?

Walk depth-first: lock 1-4 before opening 5-8. Then run builder, linter, router in that order.

## Anti-patterns, with the tool that catches each

| # | Anti-pattern | Caught by | Lint |
|---|---|---|---|
| 1 | Precedent sets policy: an exception is quoted as the new normal | `exception_router.py` precedent check (3+ similar in the trailing quarter, discounts within 5 points and same strategic tier) | none, flow-level |
| 2 | No data backing: bands set by negotiation room | `data_backing` per cell (n deals, win rate, NRR; THIN under 5) | L08 |
| 3 | No compensating commitments on exceptions | `COMPENSATING_LIBRARY` by severity | L10 |
| 4 | Approver tiers misaligned with margin floor | `margin_floor_pct` next to approver per cell | L03 |
| 5 | No audit trail | `audit_trail` JSON block (deal id, requester, time, justification, commitments, approver chain) | none, flow-level |
| 6 | Cliff edges at round-number thresholds | smoothed bands; adjacent-cell delta check | L05 |
| 7 | Undefined "strategic value" | `strategic_value_definitions_supplied` flag | L06 |
| 8 | No quarterly review | cells with 0 observed deals and NRR below target | L09 |

Pair 1 with the policy-review signals: a rising median discount is an early indicator of weak positioning, and a pipeline that is more than 80% from one source is a concentration risk to flag.

## Matrix dimensions (as built by `discount_matrix_builder.py`)

- ARR band: smb under 25k, mid 25k-100k, enterprise 100k-500k, strategic 500k+.
- Term: annual up to 12 months, two-year 13-24, multi-year 25+.
- Payment terms: net 30 or prepay, net 45, net 60 or longer.
- Strategic tier: standard, logo, expansion, lighthouse (each with a written test).
- Per cell: discount band (min, max), approver tier (AE, Sales Manager, Director, VP, CFO plus CRO), margin floor, exception flag.
- Inputs: `target_constraints` = `min_margin_pct`, `max_discount_pct_without_exception`, `target_nrr`. Profile base maxima and bonuses can be overridden in the intake JSON for unusual economics.

## Exception severity and required commitments

Severity = requested discount minus the maximum without exception.

| Points over | Minimum compensating commitments |
|---|---|
| 0-5 | multi-year term of 24+ months, annual prepay |
| 5-10 | 36+ months, prepay, named expansion path in writing |
| 10-20 | prepay of years 1 and 2, expansion path, reference commitment, contract tightening (auto-renewal, most-favored-customer protection, indemnity cap) |
| 20+ | all of the above plus quantified expansion ARR target, co-marketing, customer executive sponsor signature, and a kill-switch: renewal reverts to list if the expansion target is missed by end of year 2 |

## Arithmetic worth showing in the policy doc

- Gross profit after discount d on margin m: new margin dollars = (1 - d) - (1 - m), relative to m. Example: m = 0.80, d = 0.30 gives 0.50 vs 0.80, a 37.5% cut.
- Payment-term cost = days x annual cost of capital / 365, applied to deal value.
- End-of-quarter pressure produces deeper discounts; if your corpus shows it, add a week-of-quarter column to the intake and look.
