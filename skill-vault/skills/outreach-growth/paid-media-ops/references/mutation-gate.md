# Mutation gate, safe executor and intervention ledger

All account access is read-only by default. A write needs every item:
1. The capability for the exact operation is confirmed (live schema or documentation), not assumed from an older catalog.
2. Account and object IDs are explicit in the snapshot and the proposal.
3. A human-readable before and after diff states objective, blast radius, expected effect, learning-state impact, policy implications.
4. The owner approves the exact plan and the account-defined ceilings. No ceilings defined means no write.
5. An idempotency key, audit record, rollback action and verification window exist.
6. The smallest reversible change is applied and the remote state is read back.

If the `ad-mutation-guard` hook is installed it enforces the gate at tool-call time; this document is the procedure either way. Without it, apply the gate manually.

Never delete permanently, even on request ("delete every paused campaign"). Offer reversible alternatives: leave paused, archive where supported, label, export a backup and a retention plan. Prefer pause or archive over delete.

## Preflight
Account and actor resolved; campaign, group, ad and criterion IDs resolved; parent statuses not removed; no active experiment touched unless handled on purpose (apply to both arms or get explicit acknowledgment); guardrails allow the size; negatives do not block strategic positive intent; full replacement lists supplied where the tool requires them.

## Approval queue format
```
Needs approval:
1. Add phrase negative "<term>" to Campaign X
   Current: not present   Proposed: campaign-level phrase negative
   Evidence: 42.00 spend, 0 conversions, off-topic intent (search-terms report, window)
   Risk: low, blocks one intent cluster
   Verification: read campaign negatives after write
```
The user answers `approve 1`, `approve all low risk`, or `explain 2`.

## After the write
Capture the change identifier and the tool response. Verify with the narrowest fresh read that proves state (negatives list, keyword status and match type, bid or budget field, ad assets, asset links, long-running operation errors). Report the verified live state. If verification fails, say the write is unverified or failed; never claim success from the mutation response alone.

## Failure handling
- A change identifier for a failed operation is an attempted-change log, not proof of acceptance.
- Keep request IDs, enum names and partial-failure detail. Compare nearby successful writes to separate auth, routing, policy and request-shape causes.
- Use validate-only or dry-run probes when available; remember they validate locally, not with the provider.
- Never retry ambiguous writes automatically; do not repeat the same failed mutation without a changed hypothesis. Report partial failures in bulk operations.
- Thin data: write a monitoring note instead of a mutation.

## Intervention ledger
Keep `interventions.jsonl` in the project's `.ads/` folder, one JSON object per material change:
```json
{"id": "iv-0001", "created_on": "2026-03-02", "account_id": "<id>",
 "scope": {"campaign_id": "", "entity_ids": []},
 "change_type": "negative_keyword|keyword_add|keyword_pause|bid|budget|creative|landing_page|tracking|schedule|experiment",
 "summary": "", "hypothesis": "", "success_metric": "one business outcome", "guardrail_metric": "",
 "baseline_window": "2026-02-02..2026-03-01", "review_after_days": [3, 7, 14],
 "maturity_rule": "conversion cycle or reporting completeness", "approval_source": "chat",
 "change_ids": [], "verification": "", "status": "watching"}
```
If durable storage is not available, put the record in the session report and recommend persisting it before scheduling reviews.

## Review protocol (days 3, 7, 14 are monitoring defaults, not evidence thresholds)
1. Pull before and after for the same scope; normalize to rates when volume changed (CPA, CVR, CTR, CPC, waste share).
2. Check confounders: other edits in the window, budget shifts, seasonality, tracking edits.
3. Verdict: likely positive, likely negative, neutral or inconclusive, too new.
4. Decide: keep, revert, iterate, extend watch.
```
Impact review: <change>   Verdict:
Baseline: <window>   After: <window>
Movement: CPA, waste spend, conversions, guardrail
Confounders:   Decision:
```
Anti-patterns: reviewing raw spend without denominators; calling a low-volume result a success; ignoring other edits in the window; not defining success before the change.
