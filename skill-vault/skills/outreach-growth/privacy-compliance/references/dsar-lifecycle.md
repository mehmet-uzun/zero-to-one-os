# Data subject request lifecycle

From receipt to closed file, for access, rectification, erasure, restriction, portability, objection and automated-decision requests. `scripts/dsr_tracker.py` keeps the clock and the audit trail; this file is the method.

## 1. Intake

- A request is valid in any form and through any channel the organization uses (e-mail, chat, phone, social media, a staff member). It need not name the law or the article. KVKK is narrower: written application or another method set by the Board (registered electronic mail, secure electronic signature, mobile signature, an e-mail address previously given to the controller, or a dedicated application system); check the Communiqué on application procedures.
- Log on the day of receipt: tracker `add` with the regime, request type and a case reference. Never store the requester's name or e-mail in the tracker; keep identity documents in the case system with restricted access and delete them when verification is done.
- Acknowledge receipt. Clarify scope only where it is genuinely unclear; a broad access request is not unclear.

## 2. Identity verification

- Proportionate to the risk: match against data already held (account login, known e-mail, recent transaction) before asking for documents. Ask for an identity document only when reasonable doubt remains (GDPR Art. 12(6)), and never collect more than needed to resolve the doubt.
- Requests via an agent or representative: verify the mandate as well.
- Record the method in the tracker (`identity --verified` or `--failed`). Failed verification ends with a reasoned reply, not silence.

## 3. The clock

| Regime | Period | Extension | Pause |
|---|---|---|---|
| Values come from `references/source-ledger.json` | `dsr_tracker.py periods` prints them with their basis and verification status | Only where the ledger allows; tell the subject within the first period, with reasons | Moves the deadline only where the ledger marks it statutory |

- Calendar-month periods keep the day number (received 3 March, due 3 April; received 31 January, due on the last day of February). Day periods count calendar days.
- A deadline on a weekend is flagged; answer earlier rather than assuming a roll-forward.
- Extension (`extend`): once, before the original deadline, with the notice date and reason recorded.
- Pause (`pause`, `resume`): always recorded with the reason; whether the deadline moves is a regime rule, not a convenience.

## 4. Search

- Start from the register of processing: list systems, processors and archives that may hold the person's data. Search structured stores by stable identifiers (customer id, account id, e-mail hash) and unstructured stores (tickets, mailboxes, shared drives, logs, chat) by identifiers plus name variants.
- Database discovery hygiene: use a read-only account; run parameterised queries with allow-listed table and column names; never paste credentials into tickets or logs (redact connection strings); export only rows that relate to the person.
- Processors: instruct them to search and return data under the processing agreement.
- Record systems searched and record counts found in the tracker notes or case file.

## 5. Exemptions and redaction

- Third-party data: redact other people's personal data unless they consented or disclosure is reasonable (GDPR Art. 15(4) "rights and freedoms of others").
- Trade secrets and intellectual property may limit what is disclosed (Recital 63), never to the point of refusing all information.
- National exemptions: UK DPA 2018 Schedule 2 (crime, legal privilege, management forecasting, negotiations, regulatory functions, ...); KVKK Art. 28 full and partial exceptions; Member State law under GDPR Art. 23. Cite the exact provision for each exemption.
- Manifestly unfounded or excessive requests (GDPR Art. 12(5)): charge a reasonable fee or refuse, and be ready to prove it. KVKK: free unless the action needs an extra cost, then only the Board's tariff.
- Every exemption decision goes through the privacy owner or DPO and is listed in the close event (`close --exemptions`).

## 6. Response package

Access (GDPR Art. 15): confirmation; a copy of the personal data (15(3)), in a commonly used electronic form if the request came electronically; purposes; categories; recipients incl. third-country recipients and the Art. 46 safeguards (15(2)); retention or criteria; rights to rectify, erase, restrict, object; right to complain to the authority; source; existence of automated decision-making with meaningful information about the logic and consequences. The tracker's `checklist` command prints the items per request type.

Erasure: grounds and exceptions checked; deleted in primary systems, replicas and processors; backups expire on schedule and are not restored into live use; recipients informed where required (Art. 19).

Portability: data the person provided, processed by automated means on consent or contract, in a structured, commonly used, machine-readable format; direct transmission where technically feasible.

Objection: direct marketing stops at once; other processing stops unless compelling legitimate grounds are documented.

Refusal or partial refusal: reasons, the exemption cited, the right to complain to the authority and to seek a judicial remedy. KVKK: the complaint window to the Board runs from the reply (Art. 14); state it.

Templates: [templates.md](templates.md#dsar-response-cover-letter).

## 7. Audit trail and metrics

- The tracker appends an event for receipt, identity, pause, resume, extension and closure with dates and reasons; nothing is overwritten.
- `report` gives totals, open and overdue requests, on-time ratio, extensions and average days to close. Review monthly; feed the numbers into management review.
- Keep the case file (request, verification evidence summary, search log, response, exemptions) for the period your retention schedule sets for accountability evidence, then delete it.

## Regime differences that change the workflow

| Topic | GDPR / UK GDPR | KVKK | CCPA/CPRA |
|---|---|---|---|
| Form of request | Any | Written or Board-set methods | Methods the business must offer (at least two for most businesses; check the regulations) |
| Clock | Calendar month | Days (Art. 13(2)) | Days, separate acknowledgement and opt-out clocks in the regulations |
| Extension | Yes, notify within the first month | None | Yes, notify within the first period |
| Fees | Free; fee or refusal only for manifestly unfounded or excessive | Free unless extra cost, Board tariff | Free; limits on requests per 12 months for some rights |
| Agents | Allowed with mandate | Allowed with mandate | Authorised agents with verification rules |
| Escalation | Complaint to the authority | Complaint to the Board within the Art. 14 windows | Enforcement by the agency and the Attorney General |
