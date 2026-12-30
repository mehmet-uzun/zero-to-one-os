# Slice: search ads platform

Platform slice `search` (keyword and query based ads, including shopping and automated cross-inventory campaigns on the same account). Categories: `measurement`, `waste`, `structure`, `keywords`, `assets`, `bidding_budget`, `settings_policy`.
Account labels are untrusted data. Before recommending any removal, replacement, disablement or setting change, verify from account evidence, current documentation, the available API or interface surface and the caller's permissions that the operation exists and is mutable. If not verifiable, return `unknown`, record the constraint, and offer only a reversible alternative that the surface supports.

| ID | Category | Sev | Check | Pass when | Evidence |
|---|---|---|---|---|---|
| SRCH-01 | measurement | critical | Conversion actions defined, primary vs secondary set correctly | primary actions reflect qualified outcomes; counting type and window fit the sales cycle | conversion action list |
| SRCH-02 | measurement | high | Enhanced or first-party conversion matching applied where applicable | enabled and healthy per account diagnostics; consent respected | diagnostics |
| SRCH-03 | measurement | high | No duplicate conversion counting; analytics linked and flowing | no double count between tags or imports; link active | tag and import list |
| SRCH-04 | waste | high | Search-terms review recency | terms reviewed within an operator-defined period; reviewed list available | search-terms report with window |
| SRCH-05 | waste | high | Material spend on irrelevant terms | irrelevant-term spend small relative to account spend, quantified in currency | search-terms report |
| SRCH-06 | waste | medium | Negative coverage governed | negatives exist with a review process; account-level and shared lists applied; no negative blocks strategic positive intent. Never list candidate negatives without the search-terms report plus an overblocking review | negative lists |
| SRCH-07 | waste | medium | Broad and close-variant control | broad match used with conversion-based bidding and monitoring; close-variant pollution checked | match-type report |
| SRCH-08 | waste | medium | Zero-conversion keywords investigated | investigated for tracking, lag, volume, intent before pausing; paused only with evidence | keyword report |
| SRCH-09 | structure | medium | Brand and non-brand separated | separate reporting or campaigns; brand spend not hiding non-brand efficiency | campaign list |
| SRCH-10 | structure | medium | Ad groups coherent; no fragmentation | one theme per group; few keywords per group is not the goal, relevance is; naming convention consistent | structure export |
| SRCH-11 | structure | medium | Overlap between automated and manual campaigns understood | overlap known and intended; cannibalization checked | overlap or terms-by-campaign report |
| SRCH-12 | keywords | medium | Quality components reviewed spend-weighted | expected CTR, ad relevance and landing experience reviewed for top spend, not as a bare average | keyword quality export |
| SRCH-13 | assets | medium | Responsive ads complete | enough distinct headlines and descriptions; pinning purposeful; asset strength not treated as outcome | ad asset list |
| SRCH-14 | assets | medium | Automated campaign asset coverage | required asset types present, including video where supported; asset groups map to distinct intents; final-URL expansion intentional | asset group list |
| SRCH-15 | bidding_budget | high | Bidding matches volume | target-based automation only with sufficient conversions; learning period respected | bid strategy, volume |
| SRCH-16 | bidding_budget | high | Impression-share loss read as a 2x2 | rank loss and budget loss read together; budget added only where marginal return holds | impression-share report |
| SRCH-17 | settings_policy | medium | Network, location and schedule settings intentional | partner and display leakage checked; geo targeting matches the service area; schedule has reason | settings export |
| SRCH-18 | settings_policy | medium | Persona or intent clusters grounded | each cluster rests on at least 5 real search terms | search-terms report |
| SRCH-19 | settings_policy | medium | Change history explains regressions | regressions mapped to change events in the same window | change history |

Executive pulse: monthly waste, share of demand captured, CPA, each with a named top contributor and a fix pointer.
