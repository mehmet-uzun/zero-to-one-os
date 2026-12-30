# Pricing page teardown

Audit a live pricing page on two axes: the human buyer's experience and AI-agent readiness (assistants that shortlist and compare tools need to read and quote your prices). Deliverable: two sub-scores plus a prioritized fix list, not one vanity number.

## Paste test (30 seconds)
Give the URL (or the rendered text) to a browsing-capable assistant and ask "what are the plans and prices?" A clean miss means agents fetching the page will struggle too. It is a heuristic, not proof.

## Axis 1: human buyer (Pass / Partial / Gap each)
| # | Dimension | Pass looks like | Common gaps |
|---|---|---|---|
| 1 | Value-prop clarity | Above the fold: what you get and why, in the buyer's words | Feature list with no outcome |
| 2 | Plan differentiation | Obvious who each plan is for and how plans differ | Feature soup, blurred tiers, no "who it is for" |
| 3 | Cognitive load | A buyer decides in under 30 seconds | 5+ tiers, jargon |
| 4 | Trust | Logos, testimonials, compliance, guarantee near the CTA | Proof buried below the fold |
| 5 | Pricing psychology | Recommended tier, sensible anchoring, consistent price endings | No recommended tier, random endings |
| 6 | Transparency | Real prices, clear inclusions, no surprise fees | "Contact us" on every tier, hidden overages, limits omitted |

## Axis 2: AI-agent readiness
| # | Dimension | Pass looks like | Common gaps |
|---|---|---|---|
| 7 | Machine-readable pricing | Real numbers in the HTML text | Price in an image, script-only render or PDF; no public number to quote |
| 8 | FAQ and objection coverage | Extractable answers: limits, cancellation, trial, "does it do X" | No FAQ, or only in a support portal |
| 9 | Per-tier depth in text | Inclusions, limits and quotas stated in words | Differences only as check marks in an image |
| 10 | Structured data and access | Product and Offer JSON-LD, semantic HTML, AI search crawlers allowed in robots rules | No markup, price behind interaction or login, search crawlers blocked |
Note: blocking a training crawler does not block search-answer crawlers; check which bots robots.txt actually blocks. Fixes for 7 and 10 are usually high impact, low effort (prices in text, Offer markup); hand implementation to schema and AI-visibility skills.

## Run
1. Load positioning context so clarity is judged against the right buyer. 2. Fetch rendered text as an agent would (screenshots do not count). 3. Paste test, record misses. 4. Score the 10 dimensions with a one-line reason. 5. Prioritize by impact times effort.

Output: scores per axis, paste-test result, dimension table, prioritized fixes, "the one thing" (often: put actual prices in text and add Offer markup).

## Failure patterns
Image-only prices; "contact us" on every tier (show at least a starting price or range); check-mark-only tables with unnamed limits; script-only or login-gated prices; pricing page conversion mechanics belong to conversion-optimization.

## Price page practices
Above the fold: tier comparison, recommended tier highlighted, monthly/annual toggle, a CTA per tier. Also: feature comparison, who each tier is for, FAQ, annual discount callout (typically 17-20%), guarantee, trust signals. Anchoring (higher option first), decoy (middle tier is best value), charm endings (49) for value products, round (50) for premium.
