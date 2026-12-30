# SOP with 5W2H

A Standard Operating Procedure documents a recurring process (vendor offboarding, access provisioning, customer escalation, expense approval) so that any trained operator executes it the same way. 5W2H makes the sections that authors usually forget mandatory.

## Sections

| Section | Content |
|---|---|
| Who | RACI: accountable process owner (named), responsible executor role, consulted approver, informed parties |
| What | process name, inputs required before starting, outputs produced with their evidence |
| When | trigger (specific event, never "when needed"), frequency, time constraints, preconditions |
| Where | system of record, supporting tools, canonical location of the SOP |
| Why | purpose tied to a business outcome; regulatory basis (or an explicit "none" checked against the data classes touched) |
| How | numbered steps, each with the six runbook attributes (owner, duration, success and failure signals, rollback, escalation) |
| How much | time per execution, cost per execution (labor, licenses, fees), annual run rate |

Plus, for every SOP: document control (owner, last verified, review cadence, canonical location, monitored files) and "When it goes wrong" (the 2-3 most common failure modes, each with detection and recovery).

## Generator

```bash
python3 scripts/sop_generator.py --input sop.json --profile ops > sop.md
python3 scripts/sop_generator.py --input sop.json --profile regulated --out docs/sops/<name>.md
python3 scripts/sop_generator.py --sample           # complete vendor offboarding example
```

Unfilled values become `_(fill in: ...)_` placeholders. After filling them in:

```bash
grep -n "_(fill in" sop.md                                            # prints nothing when complete
python3 scripts/runbook_validator.py --input sop.md --min-score 80    # checks every How step
```

## Metadata JSON

| Field | Required | Notes |
|---|---|---|
| `sop_name` | yes | |
| `process_owner` | yes | named person or role with contact; "the team" is rejected |
| `triggering_event` | yes | specific event |
| `audience_role` | yes | who executes |
| `frequency` | yes | "daily", "on demand, about 3 per quarter" |
| `steps_outline` | yes | one short action phrase per step, not paragraphs |
| `inputs`, `outputs` | no | lists |
| `review_cadence`, `last_verified`, `canonical_location` | no | document control |
| `monitored_files` | no | files or systems whose change makes the SOP stale |
| `failure_modes` | no | list of the most common failure modes |
| `regulatory_overlay` | no | any of `SOC2`, `HIPAA`, `ISO13485`, `GDPR`, `SOX` |
| `estimated_minutes`, `estimated_cost_usd` | no | numbers |

Unknown fields are rejected so typos do not silently drop content.

## Profiles

| Profile | Adds |
|---|---|
| `ops` | nothing beyond the 5W2H core |
| `support` | customer impact category, external communication, escalation matrix with time limits |
| `finance` | control objective, segregation of duties (initiator, approver and payer differ), evidence, testing frequency |
| `hr` | data classes, lawful basis, retention period, need-to-know access |
| `it` | change type, change ticket, rollback plan, test evidence, communication plan |
| `regulated` | version, effective date, approval sign-off, change history table |

Use `regulated` whenever the process touches health data, financial controls, regulated devices or a certified management system. Missing version control on a regulated SOP is an audit finding.

## Overlays

Overlay lines remind the author of what each regime usually expects (evidence retention and change management for SOC 2, access logging and minimum necessary for HIPAA, controlled documents for ISO 13485, lawful basis and data-subject rights for GDPR, segregation of duties and evidence for SOX). They are not legal or compliance advice; the compliance owner confirms.

## Authoring checklist

- [ ] Owner is a named person who agreed to own it
- [ ] Trigger is a specific event
- [ ] Regulatory basis answered explicitly
- [ ] Every How step has all six attributes
- [ ] 2-3 failure modes with recovery
- [ ] How much filled in
- [ ] Document control filled in; SOP linked from at least two related pages
