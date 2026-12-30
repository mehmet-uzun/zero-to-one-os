# Drafting outbound agreements

One template per agreement type, one JSON spec per counterparty, one reproducible build. Templates and specs are the tracked source; generated drafts are output and stay out of version control.

## Templates

| Need | Template |
|---|---|
| Fixed-price software or web development | [templates/software-development.md](templates/software-development.md) |
| Monthly consulting or advisory retainer | [templates/consulting-retainer.md](templates/consulting-retainer.md) |
| Referral, reseller, white-label or integration partnership | [templates/partnership.md](templates/partnership.md) |
| Mutual NDA | [templates/mutual-nda.md](templates/mutual-nda.md) |
| Data processing addendum (attach to any of the above) | [templates/data-processing-addendum.md](templates/data-processing-addendum.md) |
| Master agreement with rolling Schedule A (NDA, referral or sourcing fee, non-circumvention) for many counterparties | [templates/master-agreement.md](templates/master-agreement.md) |

Replace generic sentences with counsel-approved clauses before relying on any template. Bracketed text in a template is a drafting directive: a decision counsel or the owner must make, not a field.

## Intake questions (ask one at a time)

1. Document type? 2. Governing law and forum? 3. Engagement model (fixed price, hourly, retainer)? 4. Parties: legal names, registered addresses, signers and their authority? 5. Scope in 1-3 sentences? 6. Value or rate, currency? 7. Start, end or duration? 8. Special needs: IP assignment, white-label, subcontractors, personal data, exclusivity?

## Build

```bash
SKILL_DIR=<directory containing SKILL.md>
python3 "$SKILL_DIR/scripts/build_agreement.py" "$SKILL_DIR/references/templates/software-development.md" spec.json out/
python3 "$SKILL_DIR/scripts/build_agreement.py" template.md spec.json out/ --strict      # exit 3, nothing written, while open items remain
python3 "$SKILL_DIR/scripts/build_agreement.py" template.md spec.json out/ --docx        # also DOCX via pandoc
```

Rules the builder enforces:

- Output always starts with a DRAFT notice. There is no execution-copy mode.
- `{{KEY}}` fields come from `spec.fields`. A missing field becomes `[REQUIRED: KEY]` and is listed; fields named in `blank_at_signing` render as blank lines for the counterparty to complete. Spec fields the template never uses are listed too (typo check).
- Remaining bracketed directives are listed. `--strict` refuses to write while any REQUIRED marker or directive remains.
- `spec.file` must be a portable file name: no path separators, drive or device names, control characters, or trailing dot or space. It is rejected, never silently renamed.
- Output files must sit directly in the output directory; an existing symlink at either destination is rejected before anything is written.
- Schedule cells are plain text: pipes, backslashes, backticks, markup and line breaks are encoded so data cannot break the table or inject markup. Other fields are inserted as written, so specs must come from the operator, not from the counterparty.
- Each build removes any older DOCX. `--docx` requires pandoc and fails (exit 1, no partial file) if it is missing, times out after 10 s, or produces an empty file. Pandoc can read local or remote resources referenced by the document: convert reviewed templates only.

Example specs: [templates/software-development.spec.example.json](templates/software-development.spec.example.json), [templates/master-agreement.spec.example.json](templates/master-agreement.spec.example.json).

## Master agreement roles

`spec.role` selects the standing-arrangement clause, the fee title and the fee clause opener; unknown roles are rejected.

| Role | Who pays | Clause shape |
|---|---|---|
| buyer | Counterparty pays on transactions with parties We introduce | Counterparty appoints Us non-exclusively to source and introduce |
| supplier | Counterparty pays on transactions with buyers We introduce; when We buy as principal, We contract on the Schedule A terms | Counterparty offers capacity to Us and to buyers We introduce |
| mutual | The party that closes with the other's introduction pays | Each party may introduce |

## Schedule A additions after signature

1. Review economics and strategy in an internal channel; get commitment approval before any contractual text goes out. A channel shared with the counterparty is not internal.
2. Confirm the new entry (party or lot, role, terms, fee, effective date) falls within the executed agreement's express notice authority. Changes to standing terms need the amendment procedure; a notice cannot authorise itself.
3. Draft a dated notice for the recipient and channel the executed agreement names. Include the protected party or lot, role, terms and fee. Exclude internal margins, negotiation strategy, other parties' economics and system traces.
4. Get approval of the exact notice before sending. Approval is not proof of delivery.
5. Record delivery evidence, effective date and any objection under the agreement's actual periods. Keep the executed document unchanged; update the spec's schedule and rebuild a draft consolidated view for internal reference only.

## Key clause options

| Clause | Usual options |
|---|---|
| Payment | Net 30, milestone-based (preferred above roughly 10k), monthly retainer |
| IP | Assignment on payment, work made for hire where the law allows, licence back for pre-existing tools |
| Liability cap | 1x contract value (standard), up to 3x for high-risk work |
| Termination | For cause with 14-day cure; for convenience with 30/60/90-day notice |
| Confidentiality | 2-5 years, trade secrets for as long as secret |
| Warranty | Limited 30/90-day fix warranty, otherwise as is |
| Disputes | Institutional arbitration or named courts |

## Jurisdiction notes (verify current law with local counsel)

| Jurisdiction | Points to get right |
|---|---|
| United States (for example Delaware law) | Work-for-hire covers only some categories: add an express assignment. Non-compete enforceability varies widely by state. Institutional arbitration rules common. |
| EU | DPA required when processing personal data for the client. Some member states require a separate written IP transfer. |
| England and Wales | English law; IP under the Patents Act 1977 and CDPA 1988; UK GDPR for personal data; London-seated arbitration common. |
| Germany, Austria, Switzerland | Written-form requirements for some clauses (include a written-form clause). Authors keep moral rights; transfer of usage rights must be explicit and specific. Post-contractual non-competes for employees: max 2 years with compensation. Statutory notice periods apply. |
| Turkey | IP economic rights transfer requires written form and listing the transferred rights. Employee non-competes need written form, reasonable scope and generally max 2 years. Personal data under KVKK, including transfer rules. Stamp duty can apply to signed contracts, based on value. Courts or institutional arbitration. |

## Drafting pitfalls

1. Missing IP assignment: "work for hire" alone fails outside the US; name and transfer the rights.
2. Vague acceptance: define written sign-off and the rejection window.
3. No change-order process: scope creep kills fixed-price projects.
4. Governing law that does not match where the parties and assets are: enforcement becomes hard.
5. No limitation of liability.
6. Oral amendments: require signed writing.
7. Force majeure missing on engagements longer than 3 months.
8. Retainers without response-time commitments.
9. NDAs without return-or-destroy on termination.
