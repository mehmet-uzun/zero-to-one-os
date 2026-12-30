---
name: customer-delivery-docs
description: "Documents that ship with a delivery to a customer or integrator: integration guide, acceptance test protocol, handover package, known limits. TR: kabul testi planı, entegrasyon kılavuzu, müşteriye teslim dokümanı. Not repo README."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Customer delivery docs

Write what a customer's engineer needs to connect, accept and run a delivered system (software, AI model or hardware) without the team that built it. A delivery document is read as a commitment, so every figure needs a source.

## When to use

- An integration guide for an outside team, an acceptance test plan or protocol, or a handover package at the end of a pilot or project.
- Deciding with a customer how "done" is measured, especially for an AI model.

## When not to use

- README, API reference, docstrings or how-to pages in the repository: `docs-from-code`. Link or export those instead of rewriting them.
- Release notes from commits: `changelog-release`. Decisions: `architecture-decision-records`. Architecture work: `system-design`.
- Internal runbook, SOP or incident report: `runbook-postmortem`. Proposal or questionnaire: `rfp-response`.

## Steps

1. **Reader and task.** Who reads it, what they know, what they must be able to do afterwards. A manager and an integrator get separate documents.
2. **Fact table first.** Each fact with value, source (code, schema, datasheet, test report, person) and status: measured, documented, verbal, unverified. Read endpoints, defaults and limits from the code or schema, not from memory. Unverified facts stay out of the document and go to the hand-off message.
3. **Write the type needed:**
   - *Integration guide:* prerequisites, shortest working path, one complete example, configuration, the three most common errors, support path. Run the example; if it cannot run here, say so in the hand-off message.
   - *Acceptance test:* [references/acceptance-test.md](references/acceptance-test.md).
   - *Handover package:* inventory with versions, access list (who holds what, never the secrets), start, stop, update, backup and restore, monitoring, known limits, open items, support path and dates.
4. **Every step is checkable:** action, expected result, what to do if it differs. Units, tolerances and test conditions sit next to each figure. Known limits are stated plainly.
5. **Leak check.** No other customer's name, supplier or internal cost, local paths, credentials, internal project names, unreleased plans, or design files the contract does not hand over. Check file metadata too.
6. **Reader test.** Read it with nothing else open and note every question. Fix, then have `doc-reviewer` or `simulated-reader-test` repeat it for a high-stakes delivery.

## Verification

- [ ] The main task can be completed with the document alone
- [ ] Every figure traces to the fact table; no unverified fact inside
- [ ] Acceptance criteria map one to one to agreed requirements
- [ ] Examples ran, or the hand-off message lists the ones that did not
- [ ] Leak check done on text and metadata; version and date on the first page

## Pitfalls

- Adding an acceptance criterion nobody agreed to. It becomes a new obligation.
- "90 percent accuracy" without dataset, metric and threshold. It can be neither accepted nor rejected.
- Copying a repository page to the customer with internal names in it.
- Hiding a limit. The customer finds it in week two and trusts nothing else in the document.
- Presenting a planned interface as delivered.

## References

- [references/acceptance-test.md](references/acceptance-test.md): protocol table, AI model rules, sample size, failure and sign-off
