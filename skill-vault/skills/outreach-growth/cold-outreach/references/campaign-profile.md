# Campaign profile

A campaign profile holds everything brand-specific about one outreach campaign: the product line, senders and signatures, the parameters from [evidence-first-playbook.md](evidence-first-playbook.md), templates and the attachment matrix. The playbook stays brand-neutral; the profile makes it concrete.

## Where it lives

- In the campaign folder, outside version control (it sits next to prospect data and real message records). Suggested layout:

  ```
  <campaign>/
    policy.json        parameters and limits (source of truth for numbers)
    templates.json     message templates per step, language and variant
    GUIDE.md           human-readable guide generated from the two files
    cards/             one personalization card per company
    records/           real sends, read-backs, hashes (frozen once written)
    ledger.jsonl       the one campaign ledger: draft, approved, sent, reply events (scripts/campaign_ledger.py)
    runs/<date>/       one outreach-campaign run: APPROVAL.md, drafts.json, tracking.csv
    versions/vN/       earlier template and guide versions
  ```

- A workspace profile or brand entry only points to the folder; it does not copy the numbers.
- The send guard reads its own copy of the hard limits from `config.json` in the outreach data directory (`$MASTER_OUTREACH_DIR`, default `~/.claude/outreach/`). Generate that block from `policy.json` so the two never disagree.

## policy.json

```json
{
  "campaign": "acme-outreach",
  "version": "2.1",
  "profile": "evidence-first",
  "product_line": "Acme helps online shoppers choose between products with a short conversation.",
  "languages": ["en", "tr"],
  "senders": {
    "founder": {"address": "alex@acme.example", "groups": ["A", "B"], "ai": false},
    "assistant": {"address": "assistant@acme.example", "groups": ["C"], "ai": true,
                  "readers": ["Alex", "Sam"]}
  },
  "required_cc": ["sam@acme.example"],
  "parameters": {
    "max_touches": 3,
    "gap_business_days": 5,
    "follow_up_content": "verified_new_detail_or_requested_sample",
    "proof_policy": "current_shareable_consented_only",
    "first_touch_attachment": false,
    "meeting_ask": "only_when_requested",
    "body_words": [45, 75],
    "recontact_after_final": "human_decision"
  },
  "schedule": {
    "timezone": "Europe/Istanbul",
    "send_hours": "09:00-20:30",
    "weekdays_only": true,
    "recipient_default_hours": "09:00-17:00",
    "slot_minutes": 30
  },
  "capacity": {
    "stages": [100, 150, 225, 350, 500],
    "promote_when": "80% of current stage sent for real and a healthy day close",
    "rolling_24h_cap": 75,
    "per_run_max_messages": 75,
    "per_run_max_minutes": 25,
    "min_interval_seconds": 20
  },
  "attachments": {
    "proposal_pdf": {"file": "overview.pdf", "sha256": "<hash>", "steps": ["A_INITIAL", "B_FU1", "C_FU1"]}
  },
  "banned_phrases": ["industry leader", "revolutionary", "chatbot"],
  "opt_out_line": {
    "en": "If you prefer no further messages on this topic, just let us know.",
    "tr": "Bu konuda tekrar yazmamamızı isterseniz belirtmeniz yeterli."
  },
  "stop_conditions": ["human_reply", "refusal", "opt_out", "permanent_delivery_failure", "identity_mismatch",
                      "existing_relationship"],
  "overrides": [
    {"parameter": "gap_business_days", "value": 7, "scope": "one named series", "reason": "agreed earlier cadence"}
  ]
}
```

Every override names its scope and reason. A value outside the playbook's fixed rules is not an override; it is refused.

## templates.json

```json
{
  "version": "2.1",
  "templates": [
    {
      "id": "C_INITIAL",
      "group": "C",
      "step": "initial",
      "sender": "assistant",
      "attachment": null,
      "params": ["recipient_name", "brand_name", "verified_relevance_sentence"],
      "subject": {"en": "Product choices at {{brand_name}}"},
      "body": {"en": "Hi {{recipient_name}},\n\n..."}
    },
    {
      "id": "C_FU1",
      "group": "C",
      "step": "follow_up_1",
      "sender": "assistant",
      "attachment": "proposal_pdf",
      "params": ["recipient_name", "brand_name", "new_value_for_follow_up"],
      "variants": {
        "right_person": {"attachment": null, "select": "explicit, only when the initial purpose was right_person"}
      }
    }
  ]
}
```

Rules for templates:

- A template with an empty parameter is never sent.
- A follow-up template takes `new_value_for_follow_up` from the company card; a fixed sentence that every company receives does not count as new value.
- Variants are chosen explicitly during preparation; no automatic variant selection is assumed.
- Signatures, the opt-out line and the CC come from `policy.json`, never typed into the body.

## Campaign ledger (ledger.jsonl)

One append-only ledger per campaign, written only through `scripts/campaign_ledger.py`:

- `record-run --campaign-dir <dir> --run-dir runs/<date>`: the outreach-campaign run records each in-review draft (company, step, recipient, sha256 of subject plus body).
- `approve ... --by <person>` after the human approved that id in APPROVAL.md; `sent ... --ref <message id>` after the send and the sent-folder read-back (refused without an approved event for the same draft sha).
- `record-replies --from tracking-updates.csv` after the user approved the reply triage rows.
- `state --today <date> --json` (or `due`): per company touches, last touch, status (open, paused, stopped, done) and the next step and date. The next date is computed, never typed: last send + `parameters.gap_business_days` business days, at most `parameters.max_touches`; any reply stops the series except an auto-reply or `later` (paused until its date). outreach-campaign reads this before drafting, so a follow-up that is not due and a series that ended are skipped.

## Guard block (config.json)

Generated from `policy.json`; every key is optional and `null` turns a rule off:

```json
{
  "campaigns": [{
    "name": "acme-outreach",
    "senders": ["acme.example"],
    "timezone": "Europe/Istanbul",
    "send_hours": "09:00-20:30",
    "weekdays_only": true,
    "min_interval_seconds": 20,
    "rolling_24h_cap": 75,
    "domain_gap_business_days": 5,
    "max_touches_per_domain": 3,
    "touch_window_days": 365,
    "required_cc": ["sam@acme.example"],
    "enforce": "deny"
  }]
}
```

- The rules apply only to sends from the listed sender domains or addresses; other mail is untouched.
- A schedule key counts only when it has a value; a readable scheduled time (ISO 8601) is checked against the hours and weekdays instead of the current time.
- `enforce: "ask"` keeps the rules visible as warnings while a new campaign is calibrated.
- When a real human conversation starts, mark the company: `python3 outreach-send-guard.py activate brand.example --note "asked for a sample"`. The company gap and touch limit then stop applying to it (one active person exempts the whole company); hours, interval, cap and CC still do. On a free-mail domain activate the address: the guard refuses a bare free-mail domain. Extra free-mail domains go in a top-level `free_mail` list next to `campaigns`.
- A send whose tool input has no sending account is not matched to a campaign unless `apply_when_sender_unknown` is true; pass the `from` account in the tool input for campaign sends.
