# Consent records and privacy by design patterns

Implementation patterns for engineers. Language-neutral; adapt names to the stack.

## Valid consent

| Requirement | GDPR | KVKK (açık rıza) |
|---|---|---|
| Freely given | No imbalance, no bundling with a contract or service unless necessary (Art. 7(4)) | Free will; not a condition of an unrelated service |
| Specific | Separate consent per purpose | Tied to a specific subject |
| Informed | Identity, purposes, withdrawal right | Based on information; the notice (aydınlatma, Art. 10) is separate from the consent request |
| Unambiguous | Clear affirmative act; no pre-ticked boxes, no silence or inactivity | Explicit declaration |
| Withdrawable | As easy as giving; withdrawal stops future processing | Withdrawal possible at any time |
| Provable | Controller must demonstrate it (Art. 7(1)) | Burden of proof on the controller |

Consent is the wrong basis when processing would continue anyway on another ground, or when the person cannot refuse without detriment (employment is the common case).

## Consent record data model

Append-only events plus a derived current state. Never update a consent row in place.

```text
consent_event                       # append-only, retained for accountability
  event_id         uuid
  subject_ref      pseudonymous id (not e-mail)
  purpose          enum: marketing_email | analytics | personalisation | ...
  action           granted | withdrawn | expired
  occurred_at      UTC timestamp
  notice_version   id of the notice text shown
  consent_text_id  id of the exact wording shown
  channel          web_form | app | api | paper | call
  evidence_ref     pointer to evidence store (form submission id); avoid raw IP or user agent unless a documented need exists

consent_state                       # projection, rebuilt from events
  subject_ref, purpose -> latest action, occurred_at, notice_version
```

Flow:

1. Write the event in the same transaction as the user-facing change.
2. Publish `consent.changed {subject_ref, purpose, action, occurred_at}` to downstream systems (marketing, analytics, data warehouse, processors). Consumers are idempotent and apply the latest `occurred_at`.
3. Every processing job checks `consent_state` for its purpose at run time, not at enrolment time.
4. Withdrawal: stop new processing at once, propagate to processors, record completion.
5. Re-consent when the purpose or wording changes materially; the old consent does not cover a new purpose.

## Cookie and tracking consent

- Strictly necessary storage needs no consent; everything else (analytics, advertising, personalisation, social plugins) needs prior consent under the ePrivacy rules, and KVKK's cookie guidance takes the same line for non-essential cookies.
- Reject must be as easy as accept, on the first layer. No pre-ticked categories, no cookie walls for unrelated services, no consent inferred from scrolling.
- Do not load non-essential scripts before the choice; record the choice as a consent event; re-ask when purposes change or after a set period.
- `scripts/pii_code_scan.py` flags files that initialise tracking with no consent reference.

## Privacy by design (GDPR Art. 25)

| Pattern | Practice |
|---|---|
| Separate identity from behaviour | Identifiers and contact data in a restricted store; analytics and events keyed by a pseudonymous id; rotate pseudonyms where linkage is not needed |
| Minimise at collection | Per-purpose field allowlists in forms and APIs; drop unused fields at the edge |
| Generalise | Store country or region instead of exact location; age band instead of birth date where enough |
| Purpose tags | Tag datasets and columns with purpose and lawful basis; deny jobs whose purpose tag does not match |
| Default to least | Defaults that share least and keep shortest (Art. 25(2)) |
| Pseudonymisation vs anonymisation | Pseudonymised data stays personal data; anonymisation must withstand singling out, linkage and inference with reasonably likely means |
| Logs | No personal data in logs by default; masking helpers; short log retention |

## Retention enforcement job

```text
for each (dataset, policy) in retention_schedule:          # schedule maintained with the register
    assert dataset in ALLOWED_DATASETS                       # never interpolate names from input
    cutoff = today - policy.period
    count = query("SELECT count(*) FROM <dataset> WHERE <trigger_column> < :cutoff", cutoff)   # parameterised
    if dry_run: report(dataset, count); continue
    if policy.action == "anonymise": anonymise_rows(dataset, cutoff)   # null or generalise identifying columns
    else: delete_rows(dataset, cutoff)
    append_log(dataset, policy.basis, cutoff, count, run_id)  # deletion log, no personal data in it
```

Run in dry-run first and compare counts with expectations. Credentials come from a secret store, never from the script. Backups age out on their own schedule and are not restored into live systems without re-applying deletions. KVKK requires periodic destruction at the intervals set in the deletion regulation and the controller's retention and destruction policy; align the job schedule with them.
