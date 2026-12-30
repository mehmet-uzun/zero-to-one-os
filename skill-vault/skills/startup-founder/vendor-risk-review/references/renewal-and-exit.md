# Renewal decision and exit

## Renewal timing

Start the review 60-90 days before the notice deadline, not the contract end. `vendor_scorer.py` prints the notice deadline (contract end minus notice days) and marks URGENT within 30 days and MISSED after the deadline. A missed deadline on auto-renew means negotiating from a locked position: record it and plan the next exit window.

## Renewal decision brief

```markdown
# Renewal: <vendor> (<category>, <tier>)
Contract end: YYYY-MM-DD | Notice deadline: YYYY-MM-DD | Renewal terms: <auto/manual/...> | Annual spend: <amount>

**Recommendation:** KEEP / RENEGOTIATE / REPLACE (scorecard <score>, risk class <class>)

| Area | Finding | Evidence |
|---|---|---|
| Performance | <score by dimension, trend vs last review> | scorecard <date> |
| SLA | <breaches, credits claimed and received> | SLA report <date> |
| Risk | <class, open mitigations> | risk matrix <date> |
| AI features | <embedded? training on our data? notice?> | vendor answers <date> |
| Commercial | <price change, terms to change> | quote <date> |

Asks for the renewal: <shorter notice, SLA credits, incident notice, sub-processor list, no-training clause, price cap>
Alternatives checked: <names or "none yet">, switching cost <estimate>
Decision owner: <role> | Decision date: <date>
```

Contract wording changes go through the contract review method; spend consolidation across vendors goes to the spend audit method.

## Break-glass plan (tier-1)

A one-page plan per tier-1 vendor, tested at least once a year:

- What stops if the vendor disappears for 72 hours or for two weeks.
- Manual or alternate procedure, and who runs it.
- Data you can reach without the vendor (exports, backups, escrow) and how fresh they are.
- Pre-qualified alternative and the time to switch.
- Contacts on both sides and the escalation path.

## Offboarding checklist

Run it when a vendor is replaced, acquired, or its scope shrinks. Rehearse it on one vendor per quarter.

- [ ] Data returned in a usable format and verified complete.
- [ ] Data deletion requested, including backups, sub-processors and AI-derived artefacts (fine-tuned models, embeddings, logs of prompts); written deletion confirmation received.
- [ ] Accounts, SSO connections, API keys and service accounts the vendor used or issued: revoked.
- [ ] Credentials and secrets the vendor ever saw: rotated (shared passwords, tokens, keys, certificates).
- [ ] Network access, VPN, allow-lists, badges and physical access removed.
- [ ] Integrations, webhooks and scheduled jobs disabled and removed.
- [ ] Contract obligations that survive (confidentiality, audit, data return) noted with end dates.
- [ ] Vendor removed or marked inactive in the catalog, risk register and AI system inventory.
- [ ] Final invoice reconciled; auto-renew and payment methods cancelled.
