# Evidence-first outreach playbook

The default profile for B2B outreach run by a founder or a small team: few messages, each one tied to a sourced fact about the recipient, one question per message, and success measured by real human replies instead of sent volume. The `volume` profile (larger SDR-style lists, longer sequences from [follow-up-playbook.md](follow-up-playbook.md)) is chosen deliberately in the campaign profile.

The playbook has two kinds of content:

- **Fixed rules** (section 1): they hold for every brand, profile and channel. A campaign profile cannot switch them off.
- **Parameters** (section 2): each campaign or job sets them in its campaign profile ([campaign-profile.md](campaign-profile.md)). The defaults below are the evidence-first values; change them when the nature of the job calls for it and write the reason next to the value.

## 1. Fixed rules

Evidence and wording:

- No invented fact, customer, result, metric, mutual connection or prior conversation. A fact in a message has a source (official page, real message ID, user input) and a check date.
- A hypothetical shopper or customer question is labelled as an example ("One example could be..."), never quoted as a real customer's words.
- A pilot, a development partner or a logo on a website is not presented as a paying customer, a result or a reference unless current evidence and an agreed sharing scope exist.
- "I prepared" only when the thing exists. Offering a short written example is not a commitment to a free pilot, custom work or an integration.
- No outcome promise (revenue, conversion, time saved) without evidence the user can share.
- Internal procedure, verification notes and confidence labels never reach the message body.
- No fake `Re:`/`Fwd:`, no false urgency, no "did you see my last email".

Identity:

- The sender is a verified identity on the company domain. An AI assistant sender says it is an AI assistant, in the body and in the signature, and names the humans who read the reply. It is never presented as a person, and a message is never presented as hand-written by a person who did not write it.

Company and contact:

- One active contact route per company. Finding a second person at the same company does not create a second first touch.
- A new person at the same company does not reset the follow-up gap or the touch count.
- Being on a source list is not permission to send.
- A refusal or opt-out stops the company series; it is never worked around through another address or person.
- A company that already runs the same capability gets no standard first message. Find a concrete, different need first, or do not write.

Replies and outcomes:

- A human reply stops the automated series. The conversation continues in context, and the company is marked active in the send guard (`outreach-send-guard.py activate <domain>`, or the replying address on a free-mail domain). A reply that only postpones ("later") does not open a conversation: the series waits for the date.
- An auto-reply, out-of-office or "maybe later" is neither interest nor refusal.
- A redirect to the right person is progress, not buying interest.
- A sent label is not a delivery; a draft or reservation is not a send.
- An unclear send outcome is never retried blindly: read the sent folder first.

## 2. Parameters

| Parameter | Evidence-first default | Change it when | Guard key |
|---|---|---|---|
| `max_touches` | 3 per company (initial, follow-up, final) | Named high-value account, or a fresh dated trigger (use the trigger-based sequence) | `max_touches_per_domain` |
| `gap_business_days` | 5 between two real touches; the final comes at the earliest one gap after the follow-up (about 10 business days after the initial) | A dated trigger or an explicit evaluation window justifies front-loading | `domain_gap_business_days` |
| `follow_up_content` | Verified new detail on the same topic, or the asked-for sample; nothing new means no follow-up | Never loosened; only the source of new detail changes | none (review) |
| `proof_policy` | Only current, shareable, consented evidence; otherwise none | A signed reference or published case study exists | none (claim check) |
| `first_touch_attachment` | None on a cold first touch | The recipient asked for material (group A) | none (template) |
| `meeting_ask` | Never in a cold first touch; a 30-minute call only when the recipient asked | Inbound request for a call | none (template) |
| `body_words` | 45-75 words, about three short paragraphs (greeting, signature, opt-out line excluded) | A real question needs a longer answer, or identity and history must be stated | none (analyzer) |
| `send_hours` | Recipient's published working hours; otherwise weekdays 09:00-17:00 in the verified country time zone (record it as an assumption); sender-side window set in the profile | A market with different working days | `send_hours`, `weekdays_only`, `timezone` |
| `rolling_24h_cap`, `min_interval_seconds` | Set per sender and stage; unused quota does not roll over | Volume stage changes (section 11) | same names |
| `required_cc` | Set by the profile when a person must see every campaign message | Profile change | `required_cc` |
| `enforce` | `deny`: a violated guard rule blocks the send | A new campaign is being calibrated and violations should only warn | `enforce` |
| `recontact_after_final` | Never automatic; a new reason, the history and current authority are reviewed by a human | Never loosened | `max_touches_per_domain` |

## 3. Who to write to, in order

1. Real inbound request or open conversation: answer what was asked.
2. Follow-up that is due, based on the real last send and the company's reply status.
3. Existing candidate with strong product fit, a confirmed right-person link and a suitable local time.
4. Relevant company with an unclear person: a short right-person question.
5. Missing source, identity, fit or local time: a research record, not a message. Never cover a gap with sales copy.

Choose the role by purpose, and never assume budget or buying authority from a title:

| Purpose | Role to consider first | Assumption to avoid |
|---|---|---|
| Product choice or guidance in an online store | E-commerce, digital commerce, online experience | The person owns budget or purchasing |
| Use of product descriptions and brand knowledge | Product, brand, training or the relevant marketing owner | A group-company person owns every brand |
| A real request about a technical connection | Technical or integration owner | A general technology title runs this project |
| Owner unknown | Published business channel or a person with a supported link | A shared inbox is the decision maker |

## 4. Relationship groups

| Group or state | First job | Sender and approach |
|---|---|---|
| A: real request or meaningful past interaction | Answer the real question | Named human sender; longer than three sentences only if the request needs it |
| B: verified past contact | Open one concrete topic with a short reference to the past contact | Named human sender; never inflate the past contact into a meeting or interest |
| C: genuinely new contact | Say what we do and why this company | Human or disclosed AI sender, as the profile says |
| Relevant company, person unclear | Learn who the right person is | Keep the group's sender rule; assume no buying authority |
| Real positive reply | Give the asked-for example or answer | Continue in context; the automated series stops |
| Refusal or opt-out | Stop the company series | No retry through another address |
| Auto-reply, holiday, "later" | Set a review date | Count as neither interest nor refusal |

Existing series and earlier sends keep their own steps; a new template version does not start a new series for them.

## 5. Personalization card

Fill one card per company before drafting. The card is a writing and review aid; map its fields to the campaign's existing evidence records instead of treating it as a new contract for the executor.

```yaml
company_id: "canonical account id"
relationship: "A | B | C | live human reply"
single_purpose: "right_person | sample_permission | need_confirmation | answer_real_question"
observed_fact: "one relevant fact from an official source or a real message"
source: "URL or real message id"
source_checked_at: "real check time"
recipient_role: "verified role | provider claim | unknown"
role_uncertainty: "brand scope or responsibility unknown, stated plainly"
decision_in_focus: "which product choice or workflow at this company"
decision_basis: "customer said | official product information | clearly hypothetical example"
single_answerable_question: "one question the recipient can answer in one reply"
shareable_evidence: "verified proof, or empty"
new_value_for_follow_up: "verified extra detail on the same topic, or empty (then no follow-up)"
stop_condition: "reply | refusal | delivery failure | identity | existing relationship"
```

**Personalization test:** remove the company and product names. If the message would still fit a hundred companies, the link is weak. A real product name alone is not enough; the decision about that product and the question asked must matter to this recipient.

## 6. Evidence levels

| Source | Supports | Does not prove |
|---|---|---|
| Product listed on the official site | Choosing that product as an example | Sales volume, customer complaints, popularity |
| Data-provider role and "verified" work email | A provider's claim about role and address | A published address, current buying authority, delivery |
| Hypothetical shopper question | An example labelled as such | A real customer quote |
| Customer result or reference name | Use only with current evidence and an agreed sharing scope | A pilot as a paying customer or a commercial success |
| Not-yet-made sample | Offering to write one | "I prepared" |

## 7. First message standard

Three parts, in plain text:

1. **What we do**: one function in the recipient's everyday words.
2. **Why this company**: one link through a real product, role or earlier request; add shareable evidence only if it serves the same purpose.
3. **What we ask**: one clear, low-effort question on its own line before the signature.

Do not shorten by chaining clauses with semicolons. Subject: short, accurate, about the content (a product name, "product guidance"); keep the subject in a real thread. Leave out: founder biography, company history, generic praise, "industry leader", "revolutionary", language coverage claims, unproven revenue or conversion lifts, architecture or features added only because they exist, and words the recipient's customers would not use. Identity, signature and opt-out line come from the campaign profile.

## 8. Follow-up and series

| Step | Job | Content rule |
|---|---|---|
| Initial | Open one relevant topic | What we do + why this company + one question |
| Follow-up | Make the same topic concrete | `new_value_for_follow_up` from the card or the asked-for sample; never a stock feature sentence that every company receives |
| Final | Close without pressure | Short close; say the topic can be picked up in this thread later |

- Overdue steps are never sent together on the same day.
- A purpose variant (for example `right_person`) is chosen explicitly when the initial message's purpose was finding the right person. It carries no attachment by default: asking who owns a topic and sending material are two purposes.
- Months after the final message there is no automatic re-enrolment.

## 9. Replies

Classify with `outreach-reply-triage`. Record these separately: redirect to the right person, sample request, price question, meeting request, postponement, refusal, opt-out. Temporary delivery delay, permanent delivery failure and unclear send outcome are three different states.

## 10. Measurement

| Metric | Definition | Wrong reading |
|---|---|---|
| Real campaign send | A message read back from the sent folder and recorded | Counting drafts or reservations |
| Human reply | A non-automatic, relevant real reply | Counting auto-replies as success |
| Meaningful progress | Sample request, stated need or a clear redirect; subtypes kept apart | Reading a redirect as buying interest |
| Meeting | A mutually accepted meeting | Counting our offer as accepted |
| Negative or opt-out | A real refusal or opt-out request | Reading silence as refusal |
| Delivery | A sourced delivery result, temporary delay or uncertainty | Reading the sent label as delivery |

Compare only within the same relationship group, a similar company and role, and the same observation window. Record the template version, the real body sent and the single purpose. For company-level rates, follow-ups to the same company are not new targets. The human reply rate's denominator is unique companies with a real send and a defined observation window; do not call it a delivered-company rate. Say a shorter message is expected to help; never claim a realized lift or causation without comparable data. Never send two different cold series to the same company to run a comparison.

## 11. Daily operation and capacity

- First check the mailbox and delivery status, then due follow-ups, then ready candidates inside their hours, then candidates whose gap can be closed by concrete research. A candidate that is not ready is never pushed to fill a target.
- Volume grows in stages (for example 100, 150, 225, 350, 500 first-touch companies). Moving up needs at least 80% of the current target completed with real sends and a healthy day close. Shared daily ceiling, the sender's rolling 24-hour limit and the lower effective executor limit all apply; unused quota does not accumulate. The numbers live in the campaign profile.
- Roles: one executor reserves and sends (reserve, native send, sent-folder read-back, record, in that order). Researchers work only on the companies assigned to them and write to staging. Research budget is shared; no new subscription or credit is bought for a campaign without the user.
- Reuse old drafts, source caches and completed checks; refresh volatile facts before each send.

## 12. Pre-send check

- One purpose and one answerable question?
- Does the first line say a job the recipient understands? Does a group A message answer the real request?
- Is the company-specific fact sourced? Has an assumption turned into a customer quote?
- Are role, past contact and sender identity right?
- Were unnecessary features, praise, jargon and unproven results removed?
- Did recipient, company history, stops, local hours, health, quota and attachment rules pass?
- Is the body that will be sent the same as the recorded body and hash?
- After a successful reserve: native send, real sent-folder read-back and record, in that order?

## 13. Versions

Prepare a new content version in its own folder; sent messages and frozen audit records are never edited. Point future sends to the new version; keep the old one as history. The user's current direct decision wins over an older guide or draft.
