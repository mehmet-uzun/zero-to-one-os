# Scoring discipline, comparability and bias controls

Scoring is optional. Use it when a decision needs comparable numbers; skip it for a narrative landscape. When used, these rules apply.

## Comparability

- All competitors measured on the same period (same fiscal year or the same trailing window); flag exceptions.
- Same metric definition for everyone; if definitions differ, say so in the table.
- Convert currencies with the rate source and date recorded.
- Missing data shows as `-`; estimates carry `[E]`. Never leave a cell blank or fill it silently.
- Every number carries "Company, document, date".
- Pick the 3-5 metrics the sector actually runs on (examples: subscription software uses recurring revenue, net retention, payback period; marketplaces use transaction volume, take rate, repeat rate; retail uses same-store sales and inventory turns; logistics uses cost per unit and on-time rate) and use them for every competitor.

## Source hierarchy when sources conflict

1. Audited annual reports and regulatory filings.
2. Management presentations and earnings commentary.
3. Independent analyst estimates (useful for private-company sizing, mark [E]).
4. Sector reports.
5. News, for recent events only, verified against primary sources.

Marketing copy is an assertion, not a fact. Cross-check scale claims against independent signals (for example a "10,000 customers" claim against traffic, hiring and review volume).

## Evidence method label (per score or claim)

- TESTED: you used the product or flow yourself and measured it.
- PARTIAL: some parts tested, the rest read from documentation.
- INFERRED: derived from public artifacts only.

Never present an INFERRED score as measured. Where possible compare a planned score with a measured one (for example claimed setup time vs measured time to first working result).

## 1-5 rubric

Anchor every score to observable evidence. The level meaning stays constant across dimensions and competitors:

| Score | Meaning |
|---|---|
| 1 | Absent or generic, indistinguishable from a template |
| 2 | Below par: inconsistent, derivative or unconvincing |
| 3 | Competent, table stakes, ownable by nobody |
| 4 | Strong, clearly above peers, a buyer would cite it |
| 5 | Category-defining, hard to imitate |

Rules:

- Score per dimension, each with a one-line justification and a source. No score without evidence.
- No single composite score. A weighted average hides the asymmetry that matters. Report dimensions separately.
- When the strategy is a tension between two poles (for example distinctiveness and credibility), score each pole separately and plot both; the gap is the finding. Never average them.
- Dimensions are chosen from what buyers decide on, not a fixed list. Typical candidates: features, pricing clarity, ease of use, performance and reliability, documentation, support, integrations, security posture, scalability, brand, community, release cadence.

## Bias controls

- Asserted vs proven: downgrade evidence and credibility scores for self-reported claims without corroboration.
- Aesthetic affinity: do not over-score rivals whose look you like or under-score a plain site that wins bigger customers; score craft and credibility independently.
- Recency and flashiness: showpiece work or awards may hide thin commercial depth; verify with customers and directories.
- Survivorship: the visible, well-marketed players are not the whole market; note strong quiet operators found through directories and reviews.
- Calibration: before finalizing, re-read all scores side by side; a 4 must mean the same for every competitor. Adjust outliers.
- Verify attributes across at least two independent sources before treating them as fact.
- Sample check: verify three randomly chosen competitor claims against public evidence.

## Moat versus surface advantage

Rate each competitor Strong, Moderate or Weak on:

| Moat | What to assess |
|---|---|
| Network effects | Flywheel strength, cross-side vs same-side |
| Switching costs | Integration depth, contracts, habits, ecosystem lock-in |
| Scale economies | Unit-cost advantage at volume |
| Data or technical advantage | Proprietary data, hard-to-replicate technology |
| Intangibles | Brand, licenses, patents |

Test for a suspected advantage: "could a competitor match this in under two years with moderate investment?" If yes it is a surface advantage. Report durable advantages, structural vulnerabilities (hard to fix), and current state versus trajectory.

For a full rating (six types plus custom, five-level status, trajectory, the moat_count, strongest_moat and overall_defensibility aggregates, the vanity axis rule, the substitution test and the claim stress test) use [moat-definitions.md](moat-definitions.md).

## Product experience audit (optional, for product-heavy markets)

Act as a new user: sign up (no real credentials of others, no payment details), time each step to the first working result, record friction points and error messages, and compare with documented claims. Looking at a page is not permission to act on it: no credential entry on behalf of the user, no purchases, no form submissions to third parties.
