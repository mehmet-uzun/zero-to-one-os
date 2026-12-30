# Slice: tracking and attribution (cross-platform)

Domain `tracking`. Categories: `taxonomy`, `collection`, `server_side`, `dedup_consent`, `reconciliation`.
Severity is the impact if the control fails. Return `unknown` when the evidence is absent and `not_applicable` when the surface does not exist (for example no app, no server-side pipeline planned).

| ID | Category | Sev | Check | Pass when | Evidence |
|---|---|---|---|---|---|
| TRK-01 | taxonomy | critical | Primary conversion defined and mapped to the business outcome | one named primary conversion with value or qualification rule; micro and macro events separated | conversion list export, operator definition |
| TRK-02 | taxonomy | high | Conversion counting and attribution settings match the sales cycle | counting type (one vs every) and window fit the cycle; secondary events not used for optimization by accident | conversion settings |
| TRK-03 | taxonomy | high | Conversion values assigned where value-based bidding or ROAS is used | values present, currency consistent, refunds or margin handled or disclosed | event payloads, value column |
| TRK-04 | collection | critical | Browser tags fire once on the intended action | test conversion observed once, with campaign parameters, in platform and analytics | tag debug capture, test order |
| TRK-05 | collection | high | Campaign parameters survive to the analytics and CRM source | click identifiers and UTM style parameters present on the landed session and stored on the lead | landing URL sample, CRM record |
| TRK-06 | server_side | high | Server-side events complement browser events where applicable | server events carry the same event name, ID, timestamp, value and consent state as the browser event | event logs, diagnostics |
| TRK-07 | dedup_consent | critical | Browser and server events are deduplicated | shared event ID; no double counting in platform vs source; replays and retries do not inflate counts | diagnostics, ID overlap sample |
| TRK-08 | dedup_consent | critical | Consent state gates collection and transmission | consent signal captured and forwarded; no firing before consent where required; hashing is not used to justify unnecessary data collection | consent tool config, tag order |
| TRK-09 | server_side | medium | Event match quality diagnostics healthy | platform diagnostic shows adequate match and parameter coverage (scale per registry claim `server-side-event-quality`) | diagnostics screenshot or export |
| TRK-10 | reconciliation | high | Platform-reported conversions reconcile with the source of truth | gap quantified and explained by window, modeled conversions or latency; no unexplained duplicate | platform vs analytics vs CRM table, same window |
| TRK-11 | reconciliation | medium | Attribution windows are comparable across platforms in reports | same window and definition, or reported side by side with labels | report definitions |
| TRK-12 | collection | medium | App installs and in-app events are reconciled between the store-level attribution interface and the measurement partner | counts and cohorts explained; privacy thresholds acknowledged | partner export, store interface export |
| TRK-13 | collection | medium | Data freshness: tags and feeds active within the audit window | last valid event inside window; no silent gaps | event timeline |

## Method
1. Map collection, consent, transport, transformation, destination, storage, observability.
2. Compare browser and server events at the level of ID, timestamp, value, currency, parameters and consent state.
3. Verify deduplication, replay handling, retries and latency from diagnostics and logs without exposing personal data.
4. Never retain raw identifiers or credentials in the result; quote counts and patterns.
5. Do not change production tracking from an audit; write the fix as a recommendation with owner and verification step.

## Stop rule
If TRK-01, TRK-04 or TRK-07 fails with high confidence, state in the observation that every scaling or efficiency recommendation downstream is unreliable until fixed.
