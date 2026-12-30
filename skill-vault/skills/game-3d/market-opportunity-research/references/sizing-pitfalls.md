# Sizing pitfalls checklist (22 items)

Run this before a TAM/SAM/SOM figure leaves the workspace: a deck, an investor memo, a board pack or a go/no-go decision. Score every item `pass`, `fail` or `n/a` with a one-line reason. `n/a` needs a reason too ("no forecast in scope"). An item with no evidence in the inputs is a `fail`, not `n/a`: absence of a GTM plan is a finding, not a gap in the review.

A passing script run (`calculate_market_sizing.py`, `forecast_sensitivity.py`, `audit_claim_citations.py`, `check_unit_consistency.py`) proves structure and declared consistency only. Items 7-12 still need a human or agent to read the sources.

## A. Structure (2)

| # | Item | Pass when | Fail when |
|---|---|---|---|
| 1 | Nesting holds | SOM <= SAM <= TAM in every scenario and method. | Any scenario breaks the order; the definitions are being mixed up. |
| 2 | Terms mean what they say | TAM is the whole in-scope market at full share, SAM the part the offer can actually serve (geography, channel, segment, regulation), SOM the part it can realistically win in the stated horizon. | SAM is used as "the market we like", or SOM is a revenue target relabeled. |

## B. TAM scope (2)

| # | Item | Pass when | Fail when |
|---|---|---|---|
| 3 | TAM fits the product | The TAM covers the buyers the product is built for (an SMB tool sized on the SMB slice, not on the whole industry including enterprise and public sector). | A headline industry total is used because a segment figure was hard to find. If only the total exists, size bottom-up and quote the total as context only. |
| 4 | Source segments match | Every cited size, share or growth rate matches the product's segment, geography and period. | A global or adjacent-segment figure stands in for the target segment without an explicit mismatch note. |

## C. SOM realism (3)

| # | Item | Pass when | Fail when |
|---|---|---|---|
| 5 | Share is defensible | Year-1 to year-3 share is plausible for the stage and market structure; a high share in a concentrated niche (few buyers) is argued, not assumed. | Above roughly 5% of SAM in a broad, fragmented market in the first years without evidence; 10% or more is a red flag. The method's own sanity checks (1-2% first-year entrant share) still apply. |
| 6 | Share follows the go-to-market plan | SOM traces to a channel plan, funnel rates or a comparable company's ramp. | A percentage with no acquisition path behind it. No GTM evidence in the inputs counts as fail. |
| 7 | SOM fits the operating plan | The revenue implied by SOM is reachable with the planned team, sales capacity and spend. | SOM implies revenue the hiring plan or budget cannot carry. This is separate from item 6: GTM is how buyers are acquired, this is whether the company can serve and fund that volume. |

## D. Data quality (6)

| # | Item | Pass when | Fail when |
|---|---|---|---|
| 8 | Data is current | Figures are about two years old or newer; older benchmark data in slow, regulated sectors is allowed with its age and the reason it still applies stated. | Stale data in a fast-moving sector, or no as-of date at all. |
| 9 | Sources are credible | Market baselines come from official statistics, regulators, filings, industry bodies or analysts with a disclosed method (see the evidence ladder in SKILL.md step 2). | A vendor blog or press release is the baseline for the market size. |
| 10 | Key figures are triangulated | Each headline input is confirmed by two or more independent sources. | A headline input exists in one place only and is not marked weakly supported. |
| 11 | Unsupported figures are flagged | Any number with no external source is labeled `agent estimate` (or `unsupported`) with its reasoning. | Estimates are presented as facts. |
| 12 | "Validated" is used precisely | "Validated" appears only for a figure that two or more independent sources confirm; one source is "partially supported", none is "unsupported". Sources that share an original producer, or an aggregator and its source, count once. | "All figures validated" while some rest on one source. `audit_claim_citations.py` fails a claim that says validated with fewer than two independent origins; `forecast_sensitivity.py` refuses `evidence_status: validated` with fewer than two source IDs. |
| 13 | Every assumption has a tier | Each input is tagged `sourced` (citation), `derived` (formula from sourced inputs) or `agent_estimate` (no source, flagged). | Untagged inputs, or everything tagged sourced. The tag sets the minimum sensitivity range (section I). |

## E. Method (3)

| # | Item | Pass when | Fail when |
|---|---|---|---|
| 14 | Two methods where data allows | Top-down and bottom-up are both built, with disjoint coverage keys. | Only one method, with no stated reason why the other is impossible. |
| 15 | The gap is explained | The reconciliation names the inputs that drive the difference between methods, whatever its size. | The gap is left unexplained, or a close match is offered as proof. Two builds that rest on the same underlying figure will agree without confirming anything. |
| 16 | Growth is considered | A CAGR or growth path is given, with a note on whether the market is growing, flat, shrinking or being displaced. | Static figures only. |

## F. Market understanding (3)

| # | Item | Pass when | Fail when |
|---|---|---|---|
| 17 | SAM is built from segments | SAM comes from named filters (geography, customer type, use case, channel), each with its own source. | SAM is an unexplained percentage of TAM. |
| 18 | Competition is in the SOM | SOM accounts for named incumbents and substitutes (see `competitive-intelligence`). | "No competitors", or competition never mentioned. |
| 19 | SAM can grow | The analysis states how SAM could expand (new geography, segment, product line) and what that depends on. | No expansion path. |

## G. Presentation (3)

| # | Item | Pass when | Fail when |
|---|---|---|---|
| 20 | Assumptions are visible | Every key assumption is stated where a reader can challenge it one by one. | Assumptions are buried in a spreadsheet or prose. |
| 21 | Formulas are shown | Each figure shows its calculation (TAM = customers x annual spend), not only the result. | Final numbers only. |
| 22 | Every figure is cited | Each external data point carries a source ID and as-of date. | Numbers without attribution. |

## H. Sizing basis

Declare `sizing_basis` for every headline figure. The same source set gives very different TAMs depending on whether the current-year or a projected-year value is used, and a report rarely says which.

| Value | Meaning |
|---|---|
| `current_year` | Every input reflects the market in its stated base year. The usual choice. |
| `forecast_year` | Every input is a projection for one stated future year, used only when the SOM target and the TAM/SAM inputs share that horizon. |
| `mixed` | Inputs knowingly combine horizons. Requires `sizing_basis_note` naming which input uses which year. |

An undeclared basis is reported as `not-declared`, never defaulted. `calculate_market_sizing.py` echoes it; `forecast_sensitivity.py` warns when the driver block omits it.

## I. Minimum sensitivity range by tier

| Tier | Minimum range | Note |
|---|---|---|
| `sourced` | none | The declared range is used as given. |
| `derived` | +/-30% | Narrower declared ranges are widened. |
| `agent_estimate` | +/-50% | Narrower declared ranges are widened. |

Wider declared ranges are never narrowed. Run the driver block of `forecast_sensitivity.py` (or `--markdown` for the table) and lead the sensitivity section with the top-ranked drivers: they are the assumptions a reader should attack first. Fewer than three drivers usually means hidden assumptions.

## J. Currency and units

- Keep every monetary driver in the report currency (`TRY` or `USD`; another ISO code where the market requires it). Convert first with a recorded FX rate, source and as-of date, then list both rows in the consistency CSV and run `check_unit_consistency.py`.
- One money driver per product: customers x share x annual spend is a money figure; customers x price x fee is not a unit.
- State whether prices include tax (KDV, VAT, sales tax). Market spend measured with tax and a bottom-up build without tax do not reconcile.
