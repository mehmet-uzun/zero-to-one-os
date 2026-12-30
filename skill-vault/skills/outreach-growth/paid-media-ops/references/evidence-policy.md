# Evidence policy

Shared by every mode and by the audit workflow. The point: a number or a platform rule is only as good as its source and its date.

## Source priority
1. Official platform, API, regulator or standards-body material.
2. Primary account exports, API responses and controlled experiment data.
3. Dated practitioner evidence with a disclosed method.
4. Community posts and public repositories (license review first).

## Classification
Source support (per claim): `evidence_based`, `practitioner`, `contested`, `folklore`.
Finding confidence (per result): `high`, `medium`, `low`, `none`. They are independent: a practitioner claim can be observed with high confidence in this account.
Show contradictions side by side. Do not average them away.

## Freshness
- A precise platform, policy, benchmark or API claim needs: source, retrieval date, confidence, refresh date.
- `claim-registry.json` lists the mutable claims this skill family leans on. `last_verified + stale_after_days` in the past, or `last_verified: null`, means the claim is a hypothesis.
- Re-verify from an eligible current source. If that is impossible (no web access, no account access), demote the dependent result to `provisional`, name what was missing, and never call it current. Tool unavailability does not make a stale claim fresh.
- Vendor benchmarks are labeled vendor-supplied. Check objective, geography, sample, method and window before using one against an account.

## Heuristics are not rules
These are optional starting points; never present them as universal or as authorization to change an account.

| Heuristic | Use only when |
|---|---|
| 70/20/10 or similar fixed budget splits | the operator wants a starting frame and marginal evidence is thin |
| Fixed CPA multiple triggers a pause | never alone; needs volume, lag, role of the campaign |
| Fixed budget-to-CPA ratios | never as an account rule |
| Scale budget about 20% per step, wait 3 to 5 days | a delivery unit is out of learning and the metric is stable |
| LTV:CAC 3:1, CAC below one third of LTV | LTV is measured, not assumed; prefer payback |
| Frequency above about 3 with rising CPM suggests fatigue | prospecting, same audience, 7+ day trend |
| Server-side match score below about 7 starves optimization | the platform documents that scale (see registry) |
| Reported platform ROAS overstates true ROAS by 20 to 40% | ecommerce with a second source to compare |

## Cold-start evidence contract
Collect three dimensions separately; never infer one from another:
- Account: status, first-spend date, prior delivery and spend history.
- Event source: identifier, install or connect date, first and last valid event, diagnostics.
- Conversion signal: accepted optimization event, first and last accepted conversion, lag-mature history, attribution window.

Label a dimension `cold` only when evidence confirms no history; if evidence is missing or contradictory, keep `unknown`. A new account does not prove a new event source; raw events do not prove conversion maturity. When any dimension is cold: plan measurement validation, explicit creative hypotheses and staged reversible tests; do not apply mature-account benchmarks, consolidation rules or confident forecasts. Never call creative bad merely because the event source is new.

## Claim ledger row
`claim | source | retrieved | confidence | class | refresh_by | status(current|provisional|unsupported)`
