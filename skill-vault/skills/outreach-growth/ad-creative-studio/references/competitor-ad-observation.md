# Competitor ad observation

Research competitors' paid presence from public, terms-compliant sources only: official transparency libraries, ads seen in the wild, auction data the operator supplies, user screenshots. A scraper is not required.

## Rules
- Confirm named competitors, market, geography, customer, objective and the decision the research serves.
- Do not bypass authentication, robots or access controls, and do not collect private account surfaces.
- Do not copy protected creative or text. Take themes, structures and vocabulary; write original creative.
- Separate observation from inference: an ad's existence and wording are observed; its audience, spend, performance and strategy are inferred. Never present estimated spend or performance as fact.
- Respect copyright, trademark and privacy.

## Observation record (one row per ad)

| Field | Content |
|---|---|
| Capture date | When seen |
| Competitor, platform, placement | |
| Observed message | Copy, hook, offer, format, as observed |
| Landing destination | URL and what the page continues |
| Source URL or file | Library link or screenshot path |
| Run length | If the library shows start date (presumption of working: 60+ days, a hypothesis only) |

Store as `competitor-ads/<name>/<capture date>.csv` plus screenshots.

## Theme report
- Share of ads by theme (pain point, outcome, proof, comparison, offer), by format and by CTA, with counts.
- Pain points highlighted, with an example line and why it may work (labeled inference).
- Creative patterns (before/after, feature showcase, social proof), CTA patterns, audience signals from variations.
- Gaps: angles nobody uses that your evidence supports.
- Evolution: repeat the capture monthly and compare themes between periods.
- Output: opportunities, risks, experiments (each tied to a concept card), source records.

Feed the report into the strategy loop as evidence tier 3.
